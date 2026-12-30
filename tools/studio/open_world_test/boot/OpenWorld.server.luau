--!strict
-- TEST PLACE ONLY. The server half of the open world test place: the game's
-- remotes and developer commands, and a respawn for the valley study, which
-- has none of its own. Systems/ is mounted beneath this script from
-- src/server/Systems by build.py; nothing here is a copy of game code.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local Constants = require(Root.Core.Constants)
local Net = require(Root.Core.Net)
local DebugSystem = require(script.Systems.DebugSystem)

local PLACE = "the open world test place"
local RESPAWN_SECONDS = 2
-- The land's walking surface is made on the player's computer round the
-- character, so a respawned one is held this long before it is let go.
local SETTLE_SECONDS = 1.5
local SIZED_TIMEOUT_SECONDS = 20

Net.buildRemotes()
-- valley.server resizes every character and marks it when done; the movement
-- controller waits for the mark.
Workspace:SetAttribute(Constants.NAMES.SIZING_ATTRIBUTE, true)

-- Only the developer commands exist here. The systems behind the others are
-- stand-ins that answer "not available".
local absent = DebugSystem.unavailable(PLACE)
DebugSystem.init(absent, absent, absent, absent, absent, absent)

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

local function watch(player: Player)
	local function onCharacter(character: Model)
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
				player:LoadCharacterAsync()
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
