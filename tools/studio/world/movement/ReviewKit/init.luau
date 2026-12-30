--!strict
-- Shared local Studio review controls. All place-specific work is supplied by the calling viewer.
local run = game:GetService("RunService")
local input = game:GetService("UserInputService")
local guiService = game:GetService("GuiService")
local player = game:GetService("Players").LocalPlayer
local Flight = require(script:WaitForChild("FreeCamera") :: ModuleScript)
local MAP_KEY = Enum.KeyCode.K
local MAP_LABEL = "Map   " .. MAP_KEY.Name
local BOOKMARK_STEP = "LocalStudioReviewBookmark"
local Review = {}
local dark = Color3.fromRGB(14, 22, 31)
local panel = Color3.fromRGB(30, 44, 54)
local ink = Color3.fromRGB(231, 237, 236)
local sun = Color3.fromRGB(255, 183, 99)
local tide = Color3.fromRGB(154, 207, 206)
local function round(obj: GuiObject, r: number)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, r)
	corner.Parent = obj
end
local function box(parent: Instance, x: number, y: number, w: number, h: number): Frame
	local obj = Instance.new("Frame")
	obj.BackgroundColor3 = dark
	obj.BackgroundTransparency = 0.06
	obj.Size = UDim2.fromOffset(w, h)
	obj.Position = UDim2.fromOffset(x, y)
	obj.BorderSizePixel = 0
	round(obj, 9)
	obj.Parent = parent
	return obj
end
local function word(
	parent: GuiObject,
	value: string,
	x: number,
	y: number,
	w: number,
	h: number,
	color: Color3,
	size: number
): TextLabel
	local obj = Instance.new("TextLabel")
	obj.Size = UDim2.fromOffset(w, h)
	obj.Position = UDim2.fromOffset(x, y)
	obj.TextColor3 = color
	obj.Font = Enum.Font.GothamMedium
	obj.TextSize = size
	obj.BackgroundTransparency = 1
	obj.Text = value
	obj.Parent = parent
	return obj
end
local function button(
	parent: GuiObject,
	value: string,
	x: number,
	y: number,
	w: number,
	h: number,
	color: Color3
): TextButton
	local obj = Instance.new("TextButton")
	obj.BackgroundColor3 = panel
	obj.Size = UDim2.fromOffset(w, h)
	obj.Position = UDim2.fromOffset(x, y)
	obj.TextColor3 = color
	obj.Font = Enum.Font.GothamMedium
	obj.TextSize = 13
	obj.Text = value
	obj.BorderSizePixel = 0
	round(obj, 5)
	obj.Parent = parent
	return obj
end
Review.button = button
Review.word = word
Review.round = round
Review.colors = { dark = dark, ink = ink, sun = sun, tide = tide }
Review.mapKey = MAP_KEY
local function body()
	local c = player.Character
	return c, c and c:FindFirstChild("HumanoidRootPart") :: BasePart?, c and c:FindFirstChildOfClass("Humanoid")
end

-- A plain viewer can mount just the camera. A route viewer supplies the optional
-- stop list, map targets, authored shots and loader actions through bind().
function Review.mount(gui: ScreenGui, route: boolean?)
	assert(run:IsClient() and run:IsStudio(), "Only mount review controls on a Studio Play client")
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	local canvas = box(gui, 0, 0, 714, 69)
	canvas.ZIndex = 2
	canvas.AnchorPoint = Vector2.new(0.5, 1)
	canvas.Position = UDim2.new(0.5, 0, 1, -14)
	local scale = Instance.new("UIScale")
	scale.Parent = canvas
	local function resize()
		local v = (workspace.CurrentCamera :: Camera).ViewportSize
		scale.Scale = math.min(1.07, (v.X - 15) / 716, (v.Y - 26) / 411)
	end
	resize()
	canvas.Name = "ReviewToolbar"
	local resizeConnection = (workspace.CurrentCamera :: Camera)
		:GetPropertyChangedSignal("ViewportSize")
		:Connect(resize)
	-- Keep everything, including progress and errors, inside the bottom toolbar.
	local progressPanel = box(canvas, 0, 0, 714, 69)
	progressPanel.Name = "Progress"
	progressPanel.BackgroundTransparency = 1
	local stage = word(progressPanel, "Preparing the scene", 17, 5, 457, 37, ink, 14)
	stage.Name = "Status"
	stage.TextXAlignment = Enum.TextXAlignment.Left
	stage.TextWrapped = true
	local counter = word(progressPanel, "", 477, 5, 219, 37, sun, 14)
	counter.Name = "Count"
	counter.TextXAlignment = Enum.TextXAlignment.Right
	local rail = box(progressPanel, 17, 47, 680, 6)
	rail.Name = "Rail"
	rail.BackgroundColor3 = Color3.fromRGB(51, 72, 84)
	local bar = box(rail, 0, 0, 0, 6)
	bar.Name = "Fill"
	bar.BackgroundTransparency = 0
	bar.BackgroundColor3 = sun
	local controls = box(canvas, 0, 0, 714, 69)
	controls.BackgroundTransparency = 1
	controls.Visible = false
	local status = word(controls, "", 12, 2, 513, 25, tide, 12)
	local wideButton = button(controls, "Wide   X", 532, 3, 78, 22, tide)
	local hints = box(canvas, 0, -69, 714, 65)
	hints.Name = "Freecam"
	hints.Visible = false
	local function cameraSlider(x: number, id: string, title: string, label: string, accent: Color3)
		word(hints, title, x, 2, 42, 38, ink, 13)
		local readout = word(hints, "", x + 43, 2, 51, 38, accent, 15)
		readout.Name = label
		local track = button(hints, "", x + 105, 2, 151, 38, ink)
		track.Name = id .. "Slider"
		track.BackgroundTransparency = 1
		track.AutoButtonColor = false
		local rail = box(track, 0, 17, 151, 4)
		rail.BackgroundColor3 = Color3.fromRGB(69, 90, 99)
		local fill = box(rail, 0, 0, 0, 4)
		fill.BackgroundColor3 = accent
		fill.BackgroundTransparency = 0
		local thumb = box(rail, 0, 0, 14, 14)
		thumb.Name = "Thumb"
		thumb.AnchorPoint = Vector2.new(0.5, 0.5)
		thumb.BackgroundTransparency = 0
		thumb.BackgroundColor3 = ink
		local reset = button(hints, "Reset", x + 272, 7, 58, 28, tide)
		reset.Name = "Reset" .. id
		return { track = track, thumb = thumb, fill = fill, readout = readout, reset = reset }
	end
	box(hints, 357, 7, 1, 28).BackgroundColor3 = panel
	word(
		hints,
		"Right-drag  Look       WASD  Fly       Q / E  Height       Shift  Fast       Ctrl  Slow       Scroll  Dolly",
		4,
		39,
		706,
		22,
		tide,
		12
	)
	Flight.start(gui, {
		canvas = canvas,
		strip = hints,
		fov = cameraSlider(11, "Fov", "FOV", "Degrees", sun),
		look = cameraSlider(369, "Look", "Look", "Multiplier", tide),
	})
	local detailButton = button(controls, "Detail   C", 615, 3, 90, 22, tide)
	status.TextXAlignment = Enum.TextXAlignment.Left
	local prev = button(controls, "[", 8, 28, 30, 33, ink)
	local jump = button(controls, "Jump   M", 43, 28, 200, 33, sun)
	local nextStop = button(controls, "]", 248, 28, 30, 33, ink)
	local viewButton = button(controls, "Fly   V", 285, 28, 72, 33, tide)
	local overview = button(controls, MAP_LABEL, 362, 28, 72, 33, tide)
	overview.Name = "Map"
	local roll = button(controls, "New seed   R", 440, 28, 104, 33, sun)
	local compare = button(controls, "Blender   B", 550, 28, 94, 33, ink)
	local hide = button(controls, "Hide H", 650, 28, 56, 33, ink)
	local menu = box(controls, 49, -384, 616, 375)
	menu.Visible = false
	if not route then
		-- Standalone projects do not show inactive seed, stop or comparison buttons.
		for _, obj in { prev, jump, nextStop, roll, compare } do
			obj.Visible = false
		end
		local hint = word(
			controls,
			"Right-drag to look in flight     /     Shift + V starts at the player",
			12,
			28,
			441,
			33,
			ink,
			12
		)
		hint.TextXAlignment = Enum.TextXAlignment.Left
		viewButton.Position = UDim2.fromOffset(497, 28)
		overview.Position = UDim2.fromOffset(574, 28)
	end
	local ready = false
	local viewing = ""
	local speed = 16
	local backFov = 70
	local back: CFrame? = nil
	local backFocus: CFrame? = nil
	local lockedPose: CFrame? = nil
	local lockedTarget: CFrame? = nil
	local lockedLens = 70
	local stamps: { GuiObject } = {}
	local onReset: (() -> ())? = nil
	local showWorld = false
	local oldType: Enum.CameraType? = nil
	local released: Camera? = nil
	local releaseDeadline = 0
	local function snapshot(camera: Camera)
		released = nil
		back, backFocus, backFov = camera.CFrame, camera.Focus, camera.FieldOfView
		oldType = camera.CameraType
	end
	local function resetCam()
		Flight.finish()
		hints.Visible = false
		wideButton.Text = "Wide   X"
		lockedPose, lockedTarget = nil, nil
		local camera = workspace.CurrentCamera :: Camera
		if showWorld and route then
			released = camera
			releaseDeadline = os.clock() + 2
		end
		showWorld = false
		local _, _, h = body()
		if onReset then
			onReset()
		end
		for _, lbl in stamps do
			lbl:Destroy()
		end
		table.clear(stamps)
		if h then
			if viewing ~= "" then
				h.WalkSpeed = speed
			end
			camera.CameraSubject = h
		end
		camera.CameraType = if route then Enum.CameraType.Custom else (oldType or Enum.CameraType.Custom)
		oldType = nil
		if back then
			camera.FieldOfView = backFov
			camera.CFrame = back
			if backFocus then
				camera.Focus = backFocus
			end
			back, backFocus = nil, nil
		end
		viewing = ""
		viewButton.Text = "Fly   V"
		detailButton.Text = "Detail   C"
		overview.Text = MAP_LABEL
		player:SetAttribute("View", "Walk")
	end
	local function look(key: string, eye: Vector3, focus: Vector3, fov: number)
		if not ready then
			return
		end
		local _, _, h = body()
		if not h then
			return
		end
		if viewing == key then
			resetCam()
			return
		end
		if viewing ~= "" then
			resetCam()
		end
		menu.Visible = false
		local camera = workspace.CurrentCamera :: Camera
		snapshot(camera)
		speed = h.WalkSpeed
		h.WalkSpeed = 0
		camera.CameraType = Enum.CameraType.Scriptable
		camera.FieldOfView = fov
		camera.CFrame = if key == "Map" then CFrame.lookAt(eye, focus, -Vector3.zAxis) else CFrame.lookAt(eye, focus)
		camera.Focus = CFrame.new(focus)
		lockedPose, lockedTarget, lockedLens = camera.CFrame, camera.Focus, fov
		viewing = key
		player:SetAttribute("View", key)
		if key == "Map" then
			overview.Text = "Walk " .. MAP_KEY.Name
		elseif key == "Detail" then
			detailButton.Text = "Walk   C"
		else
			wideButton.Text = "Walk X"
		end
	end
	-- Fly straight out of a preset, or resume the inspection point for this room.
	local function freeCamera()
		if not ready then
			return
		end
		if viewing == "Fly" then
			resetCam()
			return
		end
		local _, _, h = body()
		local camera = workspace.CurrentCamera
		if not h or not camera then
			return
		end
		local old = viewing
		local from = camera.CFrame
		local lens = camera.FieldOfView
		if old ~= "" then
			resetCam()
		end
		if old == "Map" then
			from = camera.CFrame
			lens = camera.FieldOfView
		end
		snapshot(camera)
		speed = h.WalkSpeed
		h.WalkSpeed = 0
		viewing = "Fly"
		Flight.begin(from, lens, h, old == "" and not input:IsKeyDown(Enum.KeyCode.LeftShift))
		menu.Visible = false
		hints.Visible = true
		viewButton.Text = "Walk V"
		player:SetAttribute("View", "Fly")
	end
	-- Hold a bookmarked view only until the player returns to walking.
	run:BindToRenderStep(BOOKMARK_STEP, Enum.RenderPriority.Camera.Value + 1, function()
		-- A Studio query that spans the load can reinstate Scriptable after the
		-- player has control. Only correct that stale mode on the released camera,
		-- once, just after a cutaway. Taking any new shot cancels the check.
		local previous = released
		if previous then
			if previous ~= workspace.CurrentCamera or os.clock() >= releaseDeadline then
				released = nil
			elseif viewing == "" and previous.CameraType == Enum.CameraType.Scriptable then
				local _, _, hum = body()
				if hum and previous.CameraSubject == hum then
					previous.CameraType = Enum.CameraType.Custom
					released = nil
				end
			end
		end
		if (viewing == "" and not showWorld) or not lockedPose or not lockedTarget or not gui.Parent then
			return
		end
		local camera = workspace.CurrentCamera
		if camera then
			if camera.CameraType ~= Enum.CameraType.Scriptable then
				camera.CameraType = Enum.CameraType.Scriptable
			end
			camera.CFrame = lockedPose
			camera.Focus = lockedTarget
			camera.FieldOfView = lockedLens
		end
	end)
	local function toggleMenu()
		if not ready then
			return
		end
		if viewing == "Map" then
			resetCam()
		end
		canvas.Visible = true
		menu.Visible = not menu.Visible
		hints.Visible = viewing == "Fly" and not menu.Visible
	end
	local function hideUI()
		menu.Visible = false
		canvas.Visible = not canvas.Visible
		hints.Visible = viewing == "Fly" and canvas.Visible
		for _, stamp in stamps do
			stamp.Visible = canvas.Visible
		end
	end

	local keyboard: RBXScriptConnection? = nil
	local function bind(actions: { [string]: () -> () })
		assert(not keyboard, "Bind one control set per viewer")
		onReset = actions.reset
		local shortcuts: { [Enum.KeyCode]: () -> () } = {}
		local function attach(key: Enum.KeyCode, widget: TextButton?, action: (() -> ())?)
			if action then
				shortcuts[key] = action
				if widget then
					widget.Activated:Connect(action)
				end
			elseif widget then
				widget.Visible = false
			end
		end
		attach(Enum.KeyCode.V, viewButton, freeCamera)
		attach(MAP_KEY, overview, actions.map)
		attach(Enum.KeyCode.H, hide, hideUI)
		attach(Enum.KeyCode.X, wideButton, actions.wide)
		attach(Enum.KeyCode.C, detailButton, actions.detail)
		attach(Enum.KeyCode.M, jump, if route then toggleMenu else nil)
		attach(Enum.KeyCode.LeftBracket, prev, actions.previous)
		attach(Enum.KeyCode.RightBracket, nextStop, actions.next)
		attach(Enum.KeyCode.R, roll, actions.roll)
		attach(Enum.KeyCode.B, compare, actions.compare)
		attach(Enum.KeyCode.L, nil, actions.basin)
		attach(Enum.KeyCode.T, nil, actions.feature)
		attach(Enum.KeyCode.F, nil, actions.effects)
		attach(Enum.KeyCode.G, nil, actions.lighting)
		keyboard = input.InputBegan:Connect(function(key, handled)
			if handled or input:GetFocusedTextBox() or guiService.MenuIsOpen then
				return
			end
			local k = key.KeyCode
			if not ready and k ~= Enum.KeyCode.R and k ~= Enum.KeyCode.B then
				return
			end
			local fn = shortcuts[k]
			if fn then
				fn()
			end
		end)
	end

	local function progress(label: string, done: number?, total: number?)
		if viewing ~= "" then
			resetCam()
		end
		ready = false
		canvas.Visible = true
		controls.Visible, hints.Visible, menu.Visible = false, false, false
		progressPanel.Visible = true
		stage.Text, stage.TextColor3 = label, ink
		rail.Visible = true
		if done and total and total > 0 then
			local n = math.clamp(done, 0, total)
			local fraction = n / total
			bar.Size = UDim2.fromScale(fraction, 1)
			counter.Text = string.format("%d / %d     ·     %d%%", n, total, math.floor(fraction * 100))
		else
			bar.Size = UDim2.fromScale(0, 1)
			counter.Text = ""
		end
	end
	local function preview(eye: Vector3, target: Vector3, fov: number)
		local camera = workspace.CurrentCamera :: Camera
		if not showWorld then
			snapshot(camera)
		end
		showWorld = true
		lockedPose, lockedTarget, lockedLens = CFrame.lookAt(eye, target), CFrame.new(target), fov
	end
	local function finish(label: string?)
		if showWorld then
			resetCam()
		end
		if label then
			status.Text = label
		end
		status.TextColor3 = tide
		progressPanel.Visible = false
		controls.Visible = true
		ready = true
	end
	local function failure(message: string, allowReturn: boolean)
		if showWorld then
			resetCam()
		end
		canvas.Visible = true
		if allowReturn then
			finish(string.sub(message, 1, 80) .. "   /   R to retry")
			status.TextColor3 = sun
		else
			progress(string.sub(message, 1, 112))
			stage.TextColor3 = sun
			rail.Visible = false
			counter.Text = "R to retry"
		end
	end

	gui.Destroying:Connect(function()
		run:UnbindFromRenderStep(BOOKMARK_STEP)
		resizeConnection:Disconnect()
		if keyboard then
			keyboard:Disconnect()
		end
		if (showWorld or viewing ~= "") and workspace.CurrentCamera then
			resetCam()
		end
	end)
	return {
		bind = bind,
		progress = progress,
		preview = preview,
		finish = finish,
		failure = failure,
		fly = freeCamera,
		hide = hideUI,
		look = look,
		reset = resetCam,
		forget = Flight.forget,
		view = function(): string
			return viewing
		end,
		menu = menu,
		toggleMenu = toggleMenu,
		stamps = stamps,
		jump = jump,
		compare = compare,
		status = status,
	}
end
return Review
