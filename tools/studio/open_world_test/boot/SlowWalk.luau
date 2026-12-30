--!strict
-- TEST PLACE ONLY. Hold B to stroll: a preview of a slow walk, until the game
-- has a control of its own for it. Normal pace comes back the moment the key,
-- the ground or the window is lost.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local LocomotionCore = require(ReplicatedStorage:WaitForChild("Luckbound").Core.LocomotionCore)

local SlowWalk = {}

local KEY = Enum.KeyCode.B -- X, C and V are kept for abilities
local SHARE = 0.2 -- of the normal pace

local player = Players.LocalPlayer
local walking: Humanoid? = nil
local priorSpeed = 0
local focused = true

local function release()
	local humanoid = walking
	walking = nil
	-- Unless something else has set the speed meanwhile.
	if
		humanoid
		and humanoid.Parent
		and math.abs(humanoid.WalkSpeed - priorSpeed * SHARE) < 1e-3
	then
		humanoid.WalkSpeed = priorSpeed
	end
end

function SlowWalk.init(movement: any): ()
	UserInputService.WindowFocusReleased:Connect(function()
		focused = false
		release()
	end)
	UserInputService.WindowFocused:Connect(function()
		focused = true
	end)
	player.CharacterRemoving:Connect(release)
	RunService.PreSimulation:Connect(function()
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if
			not humanoid
			or not focused
			or not UserInputService:IsKeyDown(KEY)
			or UserInputService:IsKeyDown(Enum.KeyCode.LeftShift)
			or UserInputService:GetFocusedTextBox()
			or LocomotionCore.motionMode(movement.get(), os.clock()) ~= "GROUND"
		then
			release()
		elseif walking ~= humanoid then
			release()
			walking, priorSpeed = humanoid, humanoid.WalkSpeed
			humanoid.WalkSpeed = priorSpeed * SHARE
		end
	end)
end

return SlowWalk
