--!strict
-- Local movement test on the review continent. No live boot, saves, or hub.

local Players = game:GetService("Players")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local TextChatService = game:GetService("TextChatService")
local Workspace = game:GetService("Workspace")

local WorldFloor = require(ReplicatedStorage.WorldFloor) :: any
if not RunService:IsStudio() then
	return
end
Players.CharacterAutoLoads = false
local Root = ReplicatedStorage:WaitForChild("Luckbound")
local GameConfig = require(Root.Core.GameConfig)
local Net = require(Root.Core.Net)
local Schema = require(Root.Util.Schema)
local AvatarStandard = require(Root.Util.AvatarStandard)
local Worlds = require(Root.Content.Worlds)
local AssetManifest = require(Root.Content.AssetManifest)
local Chunks = require(Root.Content.Chunks)
local Props = require(Root.Content.Props)
local Fixtures = require(Root.Content.Fixtures)
local LootPools = require(Root.Content.LootPools)
local PlayerAnimations = require(Root.Content.Animations.Player)
local Crossroads = require(Root.Content.Hub.Crossroads)
local Menu = require(Root.Content.Hub.Menu)
local Cinematics = require(Root.Content.Hub.Cinematics)
local Codes = require(Root.Content.Codes)
local Palettes = require(Root.Content.Hub.Palettes)
local Events = require(Root.Content.Events)
local Scenarios = require(Root.Content.Scenarios)
local Weapons = require(Root.Content.Weapons)
local Stances = require(Root.Content.Animations.Stances)
Schema.validateAll({
	worlds = Worlds,
	config = GameConfig,
	hub = Crossroads,
	chunks = Chunks,
	manifest = AssetManifest,
	menu = Menu,
	codes = Codes,
	cinematics = Cinematics,
	palettes = Palettes,
	events = Events,
	scenarios = Scenarios,
	props = Props,
	fixtures = Fixtures,
	portals = require(Root.Content.Portals),
	lootPools = LootPools,
	skyCreatures = require(Root.Content.Hub.SkyCreatures),
	animations = PlayerAnimations,
	weapons = Weapons,
	stances = Stances,
})
Net.buildRemotes()
local systems = script.Parent.Systems
local Equipment = require(systems.EquipmentSystem)
Equipment.init()
require(systems.CombatSystem).init(Equipment)

local HOME = "East road"

local world = Workspace:FindFirstChild("World") :: any
if not world then
	warn("[WorldReview] The continent has not been built in this file. See docs/world/OPEN_WORLD.md.")
	return
end

-- What makes way for the outlines: today's towns, and trees and rocks inside the new town limits.
local plan = world:FindFirstChild("Plan")
local swapped: { [Instance]: Instance } = {}
local modelled: { Instance } = {} -- finished parts of the proposed towns, shown with the outlines
if plan then
	local towns = HttpService:JSONDecode(plan:GetAttribute("Towns"))
	for _, model in world.Props:GetChildren() do
		if string.sub(model.Name, 1, 5) == "town_" then
			swapped[model] = world.Props
		elseif string.sub(model.Name, 1, 5) == "city_" then
			table.insert(modelled, model)
		elseif string.sub(model.Name, 1, 6) == "cover_" then
			for _, part in model:GetChildren() do
				local at = (part :: BasePart).Position
				for _, town in towns do
					if math.sqrt((at.X - town.at[1]) ^ 2 + (at.Z - town.at[2]) ^ 2) < town.radius then
						swapped[part] = model
						break
					end
				end
			end
		end
	end
end
local function showPlan(on: boolean)
	if plan then
		plan.Parent = if on then world else ServerStorage
		for item, home in swapped do
			item.Parent = if on then ServerStorage else home
		end
		for _, model in modelled do
			model.Parent = if on then world.Props else ServerStorage
		end
	end
end
showPlan(true)

-- The wide road east of Wayhaven, from the survey of road HK.
local start = Instance.new("Part")
start.Name = HOME
start.Anchored, start.CanCollide, start.CanQuery, start.CanTouch = true, false, false, false
start.Transparency = 1
start.Position = Vector3.new(264, assert(WorldFloor.height(264, 562)), 562)
start.Parent = world

local function find(text: string): BasePart?
	local wanted = string.lower(text)
	for _, item in world:GetChildren() do
		if item:IsA("BasePart") and string.find(string.lower(item.Name), wanted, 1, true) then
			return item
		end
	end
	if plan and plan.Parent == world then
		for _, model in plan:GetChildren() do
			local name = string.lower(model.Name)
			if string.sub(name, 1, 7) == "outpost" and string.find(name, wanted, 1, true) then
				return model:FindFirstChildWhichIsA("BasePart")
			end
		end
	end
	return nil
end

-- Open ground near a marker: straight down onto the land with no building over it or beside it.
local function clearSpot(marker: BasePart): Vector3
	local props = OverlapParams.new()
	props.FilterType = Enum.RaycastFilterType.Include
	props.FilterDescendantsInstances = { world:FindFirstChild("Props"), world:FindFirstChild("Plan") }
	for radius = 14, 134, 12 do
		for turn = 0, 330, 30 do
			local angle = math.rad(turn)
			local x = marker.Position.X + math.cos(angle) * radius
			local z = marker.Position.Z + math.sin(angle) * radius
			local height, normal = WorldFloor.height(x, z)
			if height and height > 2 and normal.Y > 0.9 then
				local above = CFrame.new(x, height + 100, z)
				if #Workspace:GetPartBoundsInBox(above, Vector3.new(12, 199, 12), props) == 0 then
					return Vector3.new(x, height, z)
				end
			end
		end
	end
	return marker.Position
end

local function go(player: Player, marker: BasePart)
	local character = player.Character
	if not character then
		return
	end
	local spot = if marker == start then start.Position else clearSpot(marker)
	pcall(function()
		player:RequestStreamAroundAsync(spot, 8)
	end)
	local to = Vector3.new(marker.Position.X, spot.Y, marker.Position.Z)
	if marker == start then
		to = spot + Vector3.new(-156, 0, 26)
	elseif (spot - to).Magnitude < 0.01 then
		to = spot - Vector3.zAxis
	end
	if character.Parent then
		character:PivotTo(CFrame.lookAt(spot, to) + Vector3.new(0, 4, 0))
		if character.PrimaryPart then
			character.PrimaryPart.AssemblyLinearVelocity = Vector3.zero
		end
	end
end

local function command(name: string, action: (Player, string) -> ())
	local item = Instance.new("TextChatCommand")
	item.Name = name
	item.PrimaryAlias = "/" .. name
	item.Triggered:Connect(function(source, text)
		local player = Players:GetPlayerByUserId(source.UserId)
		if player then
			action(player, string.match(text, "^%S+%s+(.+)$") or "")
		end
	end)
	item.Parent = TextChatService
end
command("go", function(player, text)
	local marker = text ~= "" and find(text)
	if marker then
		go(player, marker)
	end
end)
local function speed(player: Player, value: number)
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.WalkSpeed = value
	end
end
command("fast", function(player)
	speed(player, 150)
end)
command("walk", function(player)
	speed(player, GameConfig.Scale.WalkSpeed)
end)
for _, name in { "Props", "Grass" } do
	command(string.lower(name), function(_, text)
		Workspace:SetAttribute(name, string.lower(text) ~= "off")
	end)
end

command("plan", function(_, text)
	showPlan(string.lower(text) ~= "off")
	-- Whoever stands where a building has just appeared goes back to that town's middle.
	for _, player in if plan then Players:GetPlayers() else {} do
		local at = player.Character and player.Character:GetPivot().Position
		for _, town in HttpService:JSONDecode((plan :: any):GetAttribute("Towns")) do
			local marker = find(town.name)
			if at and marker and (Vector3.new(town.at[1], at.Y, town.at[2]) - at).Magnitude < town.radius then
				go(player, marker)
			end
		end
	end
end)

-- The two light lifts of Wayhaven's outline: hold the prompt on one to arrive at the other.
local lifts: { BasePart } = {}
local wayhaven = plan and plan:FindFirstChild("Wayhaven")
for _, name in if wayhaven then { "Light lift: castle", "Light lift: city" } else {} do
	table.insert(lifts, wayhaven[name])
end
for index, lift in lifts do
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText, prompt.ObjectText = "Travel", lift.Name
	prompt.RequiresLineOfSight = false
	prompt.Parent = lift
	prompt.Triggered:Connect(function(player)
		local character = player.Character
		if character then
			character:PivotTo(lifts[3 - index].CFrame + Vector3.yAxis * 6)
		end
	end)
end

local function onPlayer(player: Player)
	player.CharacterAdded:Connect(function(character)
		local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
		if not humanoid or not character:WaitForChild("HumanoidRootPart", 10) then
			return
		end
		humanoid.WalkSpeed = GameConfig.Scale.WalkSpeed
		if not Equipment.getEquippedWeapon(player).Weapon then
			local result = Equipment.equipWeapon(player, "FIXTURE_SWEEP")
			assert(result.ok, result.err)
			local sheath = Equipment.setSheathed(player, true)
			assert(sheath.ok, sheath.err)
		end
		local home = find(HOME)
		if home then
			go(player, home)
		end
		humanoid.Died:Once(function()
			task.wait(3)
			if player.Parent then
				AvatarStandard.load(player)
			end
		end)
	end)
	AvatarStandard.load(player)
end
Players.PlayerAdded:Connect(onPlayer)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayer, player)
end
print("[WorldReview] continent ready")

-- The server needs ground under characters too, until their players take them over. A Camera's children stay on the server.
local hidden = Instance.new("Camera")
hidden.Name = "ServerFloor"
hidden.Parent = Workspace
local update = WorldFloor.follow(hidden)
RunService.PreSimulation:Connect(function()
	local places = {}
	for _, player in Players:GetPlayers() do
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		if root then
			table.insert(places, (root :: BasePart).Position)
		end
	end
	update(places)
end)
