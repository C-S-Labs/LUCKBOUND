--!strict
-- Keeps the floor under this player (WorldFloor). Everyone else's character is moved by their own computer.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local WorldFloor = require(ReplicatedStorage:WaitForChild("WorldFloor")) :: any
local update = WorldFloor.follow(Workspace:WaitForChild("World"):WaitForChild("Floor"))

-- Before physics, so a character that has just been moved lands on something.
RunService.PreSimulation:Connect(function()
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root then
		update({ root.Position })
	end
end)
