--!strict
-- TEST PLACE ONLY. The server half of the open world test place: the game's
-- remotes, weapons, combat and developer commands, and a respawn for the valley study, which
-- has none of its own. Systems/ is mounted beneath this script from
-- src/server/Systems by build.py; nothing here is a copy of game code.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local Constants = require(Root.Core.Constants)
local GameConfig = require(Root.Core.GameConfig)
local Net = require(Root.Core.Net)
local AvatarStandard = require(Root.Util.AvatarStandard)
local EquipmentSystem = require(script.Systems.EquipmentSystem)
local CombatSystem = require(script.Systems.CombatSystem)
local DebugSystem = require(script.Systems.DebugSystem)

local PLACE = "the open world test place"
local START_WEAPON = "FIXTURE_SWEEP" -- the sword; everybody starts with it put away
local RESPAWN_SECONDS = 2
-- The land's walking surface is made on the player's computer round the
-- character, so a respawned one is held this long before it is let go.
local SETTLE_SECONDS = 1.5
local SIZED_TIMEOUT_SECONDS = 20

Net.buildRemotes()
-- valley.server resizes every character and marks it when done; the movement
-- controller waits for the mark.
Workspace:SetAttribute(Constants.NAMES.SIZING_ATTRIBUTE, true)

EquipmentSystem.init()
CombatSystem.init(EquipmentSystem)

-- The systems behind the other developer commands are stand-ins that answer
-- "not available".
local absent = DebugSystem.unavailable(PLACE)
DebugSystem.init(absent, absent, absent, absent, absent, absent, EquipmentSystem, CombatSystem)

-- === the edge of the online map =======================================

-- build.py --online leaves the close-up land out beyond a circle, so there is
-- nothing to stand on there. The value is its middle (X, Z) and radius (Y).
local EDGE_PIECES, EDGE_HEIGHT, EDGE_THICK = 64, 2000, 12
local edge = ReplicatedStorage:FindFirstChild("OnlineEdge")
if edge and edge:IsA("Vector3Value") then
	local round = edge.Value.Y
	local middle = CFrame.new(edge.Value.X, 0, edge.Value.Z)
	local wide = 2 * (round + EDGE_THICK) * math.tan(math.pi / EDGE_PIECES) + 1
	local ring = Instance.new("Folder")
	ring.Name = "OnlineEdge"
	for i = 1, EDGE_PIECES do
		local wall = Instance.new("Part")
		wall.Name = "Edge"
		wall.Anchored, wall.Transparency = true, 1
		wall.CanQuery, wall.CanTouch, wall.CastShadow = false, false, false -- the camera looks through it
		wall.Size = Vector3.new(wide, EDGE_HEIGHT, EDGE_THICK)
		wall.CFrame = middle
			* CFrame.Angles(0, i / EDGE_PIECES * math.pi * 2, 0)
			* CFrame.new(0, 0, round + EDGE_THICK / 2)
		wall.Parent = ring
	end
	ring.Parent = Workspace
end

-- === respawn ==========================================================

-- Where the valley put each player down, once their world was ready.
local starts: { [Player]: CFrame } = {}

local ready = ReplicatedStorage:WaitForChild("Ready") :: RemoteEvent
ready.OnServerEvent:Connect(function(player)
	local character = player.Character
	if character and starts[player] == nil then
		starts[player] = character:GetPivot()
	end
end)

--- Puts a second or later character where the first one started.
local function settle(player: Player, character: Model, start: CFrame)
	local waited = 0
	while not character:GetAttribute(Constants.NAMES.SIZED_ATTRIBUTE) do
		waited += task.wait()
		if waited > SIZED_TIMEOUT_SECONDS or player.Character ~= character then
			return
		end
	end
	character:PivotTo(start)
	task.wait(SETTLE_SECONDS)
	local root = character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") and character:IsDescendantOf(Workspace) then
		root.Anchored = false
		root:SetNetworkOwner(player)
	end
end

--- The weapon stays with the player from then on, respawns included.
local function arm(player: Player, character: Model)
	character:WaitForChild(GameConfig.Combat.GripHandPartName, SIZED_TIMEOUT_SECONDS)
	if EquipmentSystem.getEquippedWeapon(player).Weapon then
		return
	end
	local given = EquipmentSystem.equipWeapon(player, START_WEAPON)
	if given.ok then
		given = EquipmentSystem.setSheathed(player, true)
	end
	if not given.ok then
		warn(`[OpenWorldTest] no weapon for {player.Name}: {given.err}`)
	end
end

local function watch(player: Player)
	local function onCharacter(character: Model)
		task.spawn(arm, player, character)
		local start = starts[player]
		if start then
			task.spawn(settle, player, character, start)
		end

		local gone = false
		local function again()
			if gone then
				return
			end
			gone = true
			task.wait(RESPAWN_SECONDS)
			-- /respawn may already have replaced it.
			if player.Parent and player.Character == character then
				AvatarStandard.load(player)
			end
		end
		local humanoid = character:WaitForChild("Humanoid", 10)
		if humanoid and humanoid:IsA("Humanoid") then
			humanoid.Died:Connect(again)
		end
		-- Falling out of the world removes the root without a death.
		local root = character:WaitForChild("HumanoidRootPart", 10)
		if root then
			root.AncestryChanged:Connect(function(_, parent)
				if parent == nil and player.Character == character then
					again()
				end
			end)
		end
	end
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		onCharacter(player.Character)
	end
end

Players.PlayerAdded:Connect(watch)
for _, player in Players:GetPlayers() do
	task.spawn(watch, player)
end
Players.PlayerRemoving:Connect(function(player)
	starts[player] = nil
end)

print("[OpenWorldTest] server ready")
