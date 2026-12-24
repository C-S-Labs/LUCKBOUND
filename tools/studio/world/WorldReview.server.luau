--!strict
-- Isolated owner walk of the continent. Not part of the live game: no saves, no rolls, no dungeons.
-- Players start at Wayhaven. Chat "/go <place>" moves to a town or landmark, "/fast" and "/walk" change speed. "/props off",
-- "/props on", "/grass off" and "/grass on" switch the moving parts and the grass for everyone.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")
local Workspace = game:GetService("Workspace")

local GameConfig = require(ReplicatedStorage.Luckbound.Core.GameConfig) :: any
local HOME = "Wayhaven"

local world = Workspace:FindFirstChild("World") :: any
if not world then
	warn(
		"[WorldReview] The continent has not been built in this file. See docs/world/OPEN_WORLD.md."
	)
	return
end

local function find(text: string): BasePart?
	local wanted = string.lower(text)
	for _, item in world:GetChildren() do
		if item:IsA("BasePart") and string.find(string.lower(item.Name), wanted, 1, true) then
			return item
		end
	end
	return nil
end

-- Open ground near a marker: straight down onto the land with no building over it or beside it.
local function clearSpot(marker: BasePart): Vector3
	local props = world:FindFirstChild("Props")
	local down = RaycastParams.new()
	down.FilterType = Enum.RaycastFilterType.Include
	down.FilterDescendantsInstances = { world.Floor, Workspace.Terrain, props }
	local near = OverlapParams.new()
	near.FilterType = Enum.RaycastFilterType.Include
	near.FilterDescendantsInstances = { props }
	for radius = 14, 134, 12 do
		for turn = 0, 330, 30 do
			local angle = math.rad(turn)
			local from = marker.Position
				+ Vector3.new(math.cos(angle) * radius, 400, math.sin(angle) * radius)
			local hit = Workspace:Raycast(from, Vector3.new(0, -900, 0), down)
			if
				hit
				and hit.Instance:IsDescendantOf(world.Floor)
				and hit.Normal.Y > 0.9
				and #Workspace:GetPartBoundsInRadius(hit.Position, 7, near) == 0
			then
				return hit.Position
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
	local spot = clearSpot(marker)
	pcall(function()
		player:RequestStreamAroundAsync(spot, 8)
	end)
	local to = Vector3.new(marker.Position.X, spot.Y, marker.Position.Z)
	character:PivotTo(CFrame.lookAt(spot, to) + Vector3.new(0, 5, 0))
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

local function onPlayer(player: Player)
	player.CharacterAdded:Connect(function(character)
		local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
		if not humanoid or not character:WaitForChild("HumanoidRootPart", 10) then
			return
		end
		humanoid.WalkSpeed = GameConfig.Scale.WalkSpeed
		local home = find(HOME)
		if home then
			go(player, home)
		end
		humanoid.Died:Once(function()
			task.wait(3)
			if player.Parent then
				player:LoadCharacterAsync()
			end
		end)
	end)
	player:LoadCharacterAsync()
end
Players.PlayerAdded:Connect(onPlayer)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayer, player)
end
print("[WorldReview] continent ready")
