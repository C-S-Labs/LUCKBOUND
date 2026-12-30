--!strict
-- A detached local review camera. No server camera or character teleports.
local input = game:GetService("UserInputService")
local run = game:GetService("RunService")
local player = game:GetService("Players").LocalPlayer
local guiService = game:GetService("GuiService")
local Flight = {}
local speed = 62
local RADIANS_PER_PIXEL = 0.00335
local FOV_MIN, FOV_DEFAULT, FOV_MAX = 20, 70, 120
-- More resolution around the normal camera speed. This stays local to the
-- review camera and never writes to the player's mouse preferences.
local LOOK_STEPS =
	{ 0.25, 0.35, 0.5, 0.65, 0.8, 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 10, 12, 14, 16 }
local LOOK_DEFAULT = table.find(LOOK_STEPS, 1) :: number
local lookIndex = LOOK_DEFAULT
local pitchLimit = math.rad(89.5)
local name = "LocalStudioReviewFlight"
local moving = false
local captured = false
local dragging: InputObject? = nil
local focused = true
local eye, velocity = Vector3.zero, Vector3.zero
local pitch, yaw, wheel, lens = 0, 0, 0, FOV_DEFAULT
local oldMode, oldIcon = Enum.MouseBehavior.Default, true
local pilot: Humanoid? = nil
local oldTurn = true
local saved: CFrame? = nil
local savedLens = FOV_DEFAULT
local context = Instance.new("InputContext")
context.Name = "ReviewFlight"
context.Priority = 3100
context.Sink = true
context.Enabled = false
local actions: { [Enum.KeyCode]: InputAction } = {}
for _, key in
	{
		Enum.KeyCode.W,
		Enum.KeyCode.A,
		Enum.KeyCode.S,
		Enum.KeyCode.D,
		Enum.KeyCode.Q,
		Enum.KeyCode.E,
		Enum.KeyCode.Space,
		Enum.KeyCode.Up,
		Enum.KeyCode.Down,
		Enum.KeyCode.Left,
		Enum.KeyCode.Right,
		Enum.KeyCode.LeftShift,
		Enum.KeyCode.RightShift,
		Enum.KeyCode.LeftControl,
		Enum.KeyCode.RightControl,
	}
do
	local action = Instance.new("InputAction")
	action.Name = "Fly" .. key.Name
	action.Type = Enum.InputActionType.Bool
	local bind = Instance.new("InputBinding")
	bind.KeyCode = key
	bind.Parent = action
	action.Parent = context
	actions[key] = action
end
local function key(k: Enum.KeyCode): number
	return if actions[k]:GetState() or input:IsKeyDown(k) then 1 else 0
end
local function mouse(flag: boolean)
	if captured == flag then
		return
	end
	captured = flag
	input.MouseBehavior = if flag then Enum.MouseBehavior.LockCurrentPosition else Enum.MouseBehavior.Default
	input.MouseIconEnabled = not flag
end
local function clear()
	dragging = nil
	mouse(false)
	wheel = 0
	velocity = Vector3.zero
end
local function allowed(): boolean
	return focused and not guiService.MenuIsOpen and not input:GetFocusedTextBox()
end
local function step(dt: number)
	local cam = workspace.CurrentCamera
	if not moving or not cam then
		return
	end
	dt = math.min(dt, 0.08)
	local use = allowed()
	if not use then
		clear()
	end
	if captured then
		if not input:IsMouseButtonPressed(Enum.UserInputType.MouseButton2) then
			mouse(false)
		else
			-- Read exactly one relative displacement per frame for the entire drag.
			-- It already includes all device samples and the player's sensitivity.
			if input.MouseBehavior ~= Enum.MouseBehavior.LockCurrentPosition then
				input.MouseBehavior = Enum.MouseBehavior.LockCurrentPosition
			end
			local d = input:GetMouseDelta() * (RADIANS_PER_PIXEL * LOOK_STEPS[lookIndex])
			pitch = math.clamp(pitch - d.Y, -pitchLimit, pitchLimit)
			yaw -= d.X
		end
	end
	if use then
		yaw += dt * 1.28 * (key(Enum.KeyCode.Left) - key(Enum.KeyCode.Right))
		pitch = math.clamp(pitch + dt * 1.28 * (key(Enum.KeyCode.Up) - key(Enum.KeyCode.Down)), -pitchLimit, pitchLimit)
	end
	local look = CFrame.fromOrientation(pitch, yaw, 0)
	local direction = Vector3.zero
	local pace = speed
	if use then
		if key(Enum.KeyCode.LeftShift) + key(Enum.KeyCode.RightShift) > 0 then
			pace *= 3.7
		end
		if key(Enum.KeyCode.LeftControl) + key(Enum.KeyCode.RightControl) > 0 then
			pace *= 0.225
		end
		direction = look.RightVector * (key(Enum.KeyCode.D) - key(Enum.KeyCode.A))
			+ look.LookVector * (key(Enum.KeyCode.W) - key(Enum.KeyCode.S))
			+ Vector3.yAxis * (math.max(key(Enum.KeyCode.E), key(Enum.KeyCode.Space)) - key(Enum.KeyCode.Q))
		if direction.Magnitude > 1 then
			direction = direction.Unit
		end
	end
	velocity = velocity:Lerp(direction * pace, 1 - math.exp(-dt * 19))
	local dolly = wheel * (1 - math.exp(-dt * 20))
	wheel -= dolly
	eye += velocity * dt + look.LookVector * dolly
	local pose = CFrame.new(eye) * look
	cam.CameraType = Enum.CameraType.Scriptable
	cam.CFrame = pose
	cam.Focus = pose * CFrame.new(0, 0, -40)
	cam.FieldOfView = lens
end
function Flight.begin(from: CFrame, fov: number, h: Humanoid, resume: boolean)
	if moving then
		return
	end
	local camera = workspace.CurrentCamera :: Camera
	if resume and saved then
		from = saved
		fov = savedLens
	end
	eye = from.Position
	lens = fov
	pitch, yaw = from:ToOrientation()
	pitch = math.clamp(pitch, -pitchLimit, pitchLimit)
	oldMode, oldIcon = input.MouseBehavior, input.MouseIconEnabled
	input.MouseBehavior = Enum.MouseBehavior.Default
	input.MouseIconEnabled = true
	pilot = h
	oldTurn = h.AutoRotate
	h.AutoRotate = false
	h:Move(Vector3.zero, false)
	h.Jump = false
	moving = true
	context.Enabled = true
	clear()
	camera.CameraType = Enum.CameraType.Scriptable
	step(0)
	run:BindToRenderStep(name, Enum.RenderPriority.Camera.Value + 3, step)
	player:SetAttribute("FreeCamera", true)
end
function Flight.finish()
	if not moving then
		return
	end
	moving = false
	run:UnbindFromRenderStep(name)
	clear()
	context.Enabled = false
	input.MouseBehavior = oldMode
	input.MouseIconEnabled = oldIcon
	if pilot and pilot.Parent then
		pilot.AutoRotate = oldTurn
	end
	pilot = nil
	saved = CFrame.new(eye) * CFrame.fromOrientation(pitch, yaw, 0)
	savedLens = lens
	player:SetAttribute("FreeCamera", false)
end
function Flight.forget()
	saved = nil
end
type Slider = {
	track: TextButton,
	thumb: Frame,
	fill: Frame,
	readout: TextLabel,
	reset: TextButton,
}
type Controls = { canvas: Frame, strip: Frame, fov: Slider, look: Slider }

local function bindSliders(ui: Controls, hooks: { RBXScriptConnection })
	local active = ui.fov
	local function draw(slider: Slider, fraction: number, label: string)
		local u = math.clamp(fraction, 0, 1)
		slider.fill.Size = UDim2.fromScale(u, 1)
		slider.thumb.Position = UDim2.fromScale(u, 0.5)
		slider.readout.Text = label
	end
	local function show()
		draw(ui.fov, (lens - FOV_MIN) / (FOV_MAX - FOV_MIN), string.format("%d°", math.round(lens)))
		draw(ui.look, (lookIndex - 1) / (#LOOK_STEPS - 1), tostring(LOOK_STEPS[lookIndex]) .. "×")
	end
	local function enabled(): boolean
		return moving and not captured and ui.canvas.Visible and ui.strip.Visible and allowed()
	end
	local function seek(x: number)
		if not enabled() then
			dragging = nil
			return
		end
		-- Track the scaled hit region even when dragging outside the bar.
		local track = active.track
		local u = math.clamp((x - track.AbsolutePosition.X) / math.max(1, track.AbsoluteSize.X), 0, 1)
		if active == ui.fov then
			local nextLens = math.round(FOV_MIN + u * (FOV_MAX - FOV_MIN))
			if lens == nextLens then
				return
			end
			lens = nextLens
		else
			local index = 1 + math.round(u * (#LOOK_STEPS - 1))
			if index == lookIndex then
				return
			end
			lookIndex = index
		end
		show()
	end
	table.insert(
		hooks,
		ui.strip:GetPropertyChangedSignal("Visible"):Connect(function()
			dragging = nil
			if ui.strip.Visible then
				show()
			end
		end)
	)
	for _, slider in { ui.fov, ui.look } do
		table.insert(
			hooks,
			slider.reset.Activated:Connect(function()
				if enabled() then
					dragging = nil
					if slider == ui.fov then
						lens = FOV_DEFAULT
					else
						lookIndex = LOOK_DEFAULT
					end
					show()
				end
			end)
		)
		table.insert(
			hooks,
			slider.track.InputBegan:Connect(function(e)
				if
					not dragging
					and enabled()
					and (
						e.UserInputType == Enum.UserInputType.MouseButton1
						or e.UserInputType == Enum.UserInputType.Touch
					)
				then
					active = slider
					dragging = e
					seek(e.Position.X)
				end
			end)
		)
	end
	table.insert(
		hooks,
		input.InputChanged:Connect(function(e)
			local origin = dragging
			if not origin then
				return
			end
			if
				e == origin
				or (
					origin.UserInputType == Enum.UserInputType.MouseButton1
					and e.UserInputType == Enum.UserInputType.MouseMovement
				)
			then
				seek(e.Position.X)
			end
		end)
	)
	table.insert(
		hooks,
		input.InputEnded:Connect(function(e)
			local origin = dragging
			if
				origin
				and (
					origin == e
					or (e.UserInputType == Enum.UserInputType.MouseButton1 and origin.UserInputType == e.UserInputType)
				)
			then
				dragging = nil
			end
		end)
	)
end

function Flight.start(gui: ScreenGui, ui: Controls)
	context.Parent = gui
	local hooks: { RBXScriptConnection } = {}
	bindSliders(ui, hooks)
	table.insert(
		hooks,
		input.InputBegan:Connect(function(e, processed)
			if
				moving
				and not dragging
				and allowed()
				and not processed
				and e.UserInputType == Enum.UserInputType.MouseButton2
			then
				mouse(true)
			end
		end)
	)
	table.insert(
		hooks,
		input.InputEnded:Connect(function(e)
			if moving and e.UserInputType == Enum.UserInputType.MouseButton2 then
				mouse(false)
			end
		end)
	)
	table.insert(
		hooks,
		input.InputChanged:Connect(function(e, processed)
			if
				moving
				and not dragging
				and not processed
				and allowed()
				and e.UserInputType == Enum.UserInputType.MouseWheel
			then
				wheel = math.clamp(
					wheel + e.Position.Z * (if input:IsKeyDown(Enum.KeyCode.LeftShift) then 32 else 8),
					-150,
					150
				)
			end
		end)
	)
	table.insert(
		hooks,
		input.WindowFocusReleased:Connect(function()
			focused = false
			if moving then
				clear()
			end
		end)
	)
	table.insert(
		hooks,
		input.WindowFocused:Connect(function()
			focused = true
		end)
	)
	gui.Destroying:Connect(function()
		Flight.finish()
		for _, link in hooks do
			link:Disconnect()
		end
	end)
end
return Flight
