--!strict
-- Isolated owner walk of the continent. Not part of the live game: no saves, no rolls, no dungeons.
-- Players start at Wayhaven. Chat "/go <place>" moves to a town or landmark, "/fast" and "/walk" change speed.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")
local Workspace = game:GetService("Workspace")

local GameConfig = require(ReplicatedStorage.Luckbound.Core.GameConfig) :: any
local HOME = "Wayhaven"

local world = Workspace:FindFirstChild("World")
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

local function go(player: Player, marker: BasePart)
	local character = player.Character
	if not character then
		return
	end
	local from = marker.Position + Vector3.new(14, 200, 14)
	pcall(function()
		player:RequestStreamAroundAsync(marker.Position, 8)
	end)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	local hit = Workspace:Raycast(from, Vector3.new(0, -600, 0), params)
	character:PivotTo(
		CFrame.new((if hit then hit.Position else marker.Position) + Vector3.new(0, 5, 0))
	)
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
