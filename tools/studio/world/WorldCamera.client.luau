--!strict
-- Keeps the camera above the land in the world review place. Roblox's own camera ignores unseen parts, and the walking
-- surface is unseen, so without this it dips under the ground when a player looks up.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CLEAR = 1 -- studs kept between the camera and the ground

local floor = Workspace:WaitForChild("World"):WaitForChild("Floor")
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { floor }

RunService:BindToRenderStep("WorldCamera", Enum.RenderPriority.Camera.Value + 1, function()
	local camera = Workspace.CurrentCamera
	local character = Players.LocalPlayer.Character
	local head = character and character:FindFirstChild("Head") :: BasePart?
	if not camera or not head or camera.CameraType ~= Enum.CameraType.Custom then
		return
	end
	local away = camera.CFrame.Position - head.Position
	if away.Magnitude < CLEAR then
		return
	end
	local hit = Workspace:Raycast(head.Position, away + away.Unit * CLEAR, params)
	if hit then
		local reach = math.max(hit.Distance - CLEAR, 0)
		camera.CFrame = camera.CFrame.Rotation + head.Position + away.Unit * reach
	end
end)
