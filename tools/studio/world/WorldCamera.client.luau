--!strict
-- The movement review has invisible terrain collision. Start the clearance
-- ray at the default camera's stable subject, after the shoulder offset.
-- A forward roll can put the animated head below the surface for a frame.
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")
if not RunService:IsStudio() then
	return
end

local CLEAR = 1
local floor = Workspace:WaitForChild("World"):WaitForChild("Floor")
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { floor }

RunService:BindToRenderStep("WorldCamera", Enum.RenderPriority.Camera.Value + 3, function()
	local camera = Workspace.CurrentCamera
	if not camera or camera.CameraType ~= Enum.CameraType.Custom then
		return
	end
	local focus = camera.Focus.Position
	local away = camera.CFrame.Position - focus
	if away.Magnitude < CLEAR then
		return
	end
	local hit = Workspace:Raycast(focus, away + away.Unit * CLEAR, params)
	if hit then
		local reach = math.max(hit.Distance - CLEAR, 0)
		camera.CFrame = camera.CFrame.Rotation + focus + away.Unit * reach
	end
end)
