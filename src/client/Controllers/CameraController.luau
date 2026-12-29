--!strict
-- THE ONE OWNER OF THE CAMERA during play. Anything that wants to move it,
-- widen it or capture the mouse asks here; nothing else writes to it.
-- (The loading tour still drives its own camera before play begins.)
--
-- TWO VIEWS, numbers in GameConfig.Camera:
--   DEFAULT   Roblox's own camera, exactly as it was, with the Left Ctrl
--             shoulder offset on top.
--   SHOULDER  over the right shoulder, further in and lower. Roblox's camera
--             still does the turning, the zoom and the touch and gamepad
--             input; this reads its rotation and zoom each frame and only
--             decides where the camera STANDS.
--
-- WHAT OTHERS ASK FOR:
--   drive / release   take the whole camera (lock-on), and give it back
--   kick              degrees of field of view on top (a roll)
--   setShoulder       the Left Ctrl shoulder camera
--   holdCursor        free the mouse while something clickable is open
--
-- Runs one step after lock-on, which runs one step after Roblox's camera.

local CollectionService = game:GetService("CollectionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local CameraCore = require(Root.Core.CameraCore)
local Constants = require(Root.Core.Constants)
local GameConfig = require(Root.Core.GameConfig)

local CameraController = {}

local player = Players.LocalPlayer

local viewName = "DEFAULT"
-- Live tuning from /camera, laid over the view's numbers. Never saved.
local overrides: { [string]: number } = {}
local settings: { [string]: any } = CameraCore.resolve(GameConfig.Camera.Views.SHOULDER, overrides)

-- The current driver (lock-on) and where it wants the camera.
local driver: string? = nil
local driverCFrame: CFrame? = nil
-- A framing being left: where the camera was, when, and over how long.
local blendFrom: CFrame? = nil
local blendStartedAt = 0
local blendSeconds = 0

local kicks: { [string]: number } = {}
local cursorHolders: { [string]: boolean } = {}
local shoulder = false
local mouseCaptured = false

-- The field of view to hand back: the place's own, taken the first frame this
-- file changes it.
local savedFov: number? = nil

-- SHOULDER view state, live only while that view is applied.
local applied = false
local savedZoom: { Min: number, Max: number }? = nil
local settleFrames = 0
local wantPitch = false
local followedY: number? = nil
local reach = 0
local sideReach = 0

local castParams = RaycastParams.new()
castParams.FilterType = Enum.RaycastFilterType.Exclude
castParams.RespectCanCollide = true
local nextFilterAt = 0

-- === asking ==========================================================

--- The current view's name.
function CameraController.view(): string
	return viewName
end

--- The SHOULDER view's numbers as they stand, live tuning included.
function CameraController.settings(): { [string]: any }
	return settings
end

--- Where the camera looks, flat and unit length; nil if there is no camera.
function CameraController.flatLook(): Vector3?
	local camera = Workspace.CurrentCamera
	if not camera then
		return nil
	end
	-- From the right vector, which stays flat even looking straight down.
	local right = camera.CFrame.RightVector
	local flat = Vector3.new(right.Z, 0, -right.X)
	return if flat.Magnitude > 1e-3 then flat.Unit else nil
end

--- Extra degrees of field of view under one name; 0 clears it.
function CameraController.kick(id: string, degrees: number): ()
	kicks[id] = if degrees ~= 0 then degrees else nil
end

--- While anyone holds the cursor the mouse is free to click with.
function CameraController.holdCursor(id: string, held: boolean): ()
	cursorHolders[id] = if held then true else nil
end

--- The Left Ctrl shoulder camera: captures the mouse and, in the DEFAULT
--- view, shifts the camera to the right.
function CameraController.setShoulder(on: boolean): ()
	shoulder = on
end

--- Takes the whole camera for this frame and until `release`.
function CameraController.drive(owner: string, cframe: CFrame): ()
	driver = owner
	driverCFrame = cframe
	blendFrom = nil
end

--- Gives the camera back, easing over `seconds` (0 or nil snaps). Ignored
--- from anyone who is not driving.
function CameraController.release(owner: string, seconds: number?): ()
	if driver ~= owner then
		return
	end
	driver = nil
	driverCFrame = nil
	local camera = Workspace.CurrentCamera
	if camera then
		if seconds and seconds > 0 then
			blendFrom = camera.CFrame
			blendStartedAt = os.clock()
			blendSeconds = seconds
		end
		if camera.CameraType == Enum.CameraType.Scriptable then
			camera.CameraType = Enum.CameraType.Custom
		end
	end
end

-- === the SHOULDER view ===============================================

local function applyZoomLimits()
	local low, high = CameraCore.zoomRange(settings)
	-- Pinned to the view's own distance for a few frames first: that is the
	-- only way to tell Roblox's camera where to START.
	if settleFrames > 0 then
		low, high = settings.Distance, settings.Distance
	end
	-- Widened before narrowed, so the pair is never the wrong way round.
	player.CameraMaxZoomDistance = math.max(high, player.CameraMinZoomDistance)
	player.CameraMinZoomDistance = low
	player.CameraMaxZoomDistance = high
end

local function enterShoulder(camera: Camera)
	applied = true
	savedZoom = { Min = player.CameraMinZoomDistance, Max = player.CameraMaxZoomDistance }
	savedFov = savedFov or camera.FieldOfView
	settleFrames = GameConfig.Camera.ZoomSettleFrames
	wantPitch = true
	followedY = nil
	reach, sideReach = settings.Distance, settings.Side
	applyZoomLimits()
end

local function leaveShoulder()
	applied = false
	local zoom = savedZoom
	if zoom then
		player.CameraMinZoomDistance = math.min(zoom.Min, player.CameraMaxZoomDistance)
		player.CameraMaxZoomDistance = zoom.Max
		player.CameraMinZoomDistance = zoom.Min
	end
	savedZoom = nil
end

--- "DEFAULT" or "SHOULDER". False for a name that is not a view.
function CameraController.setView(name: string): boolean
	if name ~= "DEFAULT" and name ~= "SHOULDER" then
		return false
	end
	if name ~= viewName then
		viewName = name
		if name == "DEFAULT" and applied then
			leaveShoulder()
		end
	end
	return true
end

--- Live tuning (/camera). Returns the value in force, or nil if `key` is not
--- a tunable. A nil value puts the authored number back.
function CameraController.tune(key: string, value: number?): number?
	if value == nil then
		overrides[key] = nil
	else
		local allowed = CameraCore.tune(GameConfig.Camera.TuneLimits, key, value)
		if not allowed then
			return nil
		end
		overrides[key] = allowed
	end
	settings = CameraCore.resolve(GameConfig.Camera.Views.SHOULDER, overrides)
	if applied and (key == "Distance" or value == nil) then
		settleFrames = GameConfig.Camera.ZoomSettleFrames
		applyZoomLimits()
	end
	return settings[key]
end

--- Puts every live-tuned number back.
function CameraController.resetTuning(): ()
	for key in table.clone(overrides) do
		CameraController.tune(key, nil)
	end
end

--- What the camera passes through: every player (a rival must not shove your
--- view about) and the unseen expedition boundaries. Rebuilt now and then, not
--- every frame.
local function refreshFilter(now: number)
	if now < nextFilterAt then
		return
	end
	nextFilterAt = now + GameConfig.Camera.FilterRefreshSeconds
	local ignore: { Instance } = {}
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	for _, boundary in CollectionService:GetTagged(Constants.NAMES.CHUNK_BOUNDARY_TAG) do
		table.insert(ignore, boundary)
	end
	castParams.FilterDescendantsInstances = ignore
end

--- How far a camera-sized ball gets from `from` along `offset`.
local function clearAlong(from: Vector3, offset: Vector3): number
	local length = offset.Magnitude
	if length < 1e-3 then
		return 0
	end
	local hit = Workspace:Spherecast(from, GameConfig.Camera.CastRadius, offset, castParams)
	return if hit then math.min(hit.Distance, length) else length
end

--- Where the SHOULDER view stands this frame, or nil with nobody to follow.
local function shoulderPose(camera: Camera, dt: number): (CFrame?, CFrame?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil, nil
	end
	local tune = GameConfig.Camera
	refreshFilter(os.clock())

	local rotation = camera.CFrame.Rotation
	if wantPitch then
		wantPitch = false
		local _, yaw = rotation:ToOrientation()
		rotation = CFrame.fromOrientation(math.rad(settings.StartPitchDegrees), yaw, 0)
	end

	local target = root.Position
	followedY = CameraCore.followHeight(
		followedY or target.Y,
		target.Y,
		dt,
		tune.HeightSmoothSeconds,
		tune.HeightMaxLag
	)
	local pivot = Vector3.new(target.X, (followedY :: number) + settings.Height, target.Z)

	-- Out to the shoulder, then back: a wall beside the player narrows the
	-- shoulder, a wall behind shortens the reach.
	local right = rotation.RightVector * settings.Side
	local sideClear = clearAlong(pivot, right)
	sideReach = CameraCore.reach(sideReach, sideClear, dt, tune.ReturnSeconds)
	local at = if right.Magnitude > 1e-3 then pivot + right.Unit * sideReach else pivot

	local _, high = CameraCore.zoomRange(settings)
	local zoom = (camera.CFrame.Position - camera.Focus.Position).Magnitude
	local wanted = if settleFrames > 0 then settings.Distance else math.min(zoom, high)
	local back = -rotation.LookVector
	reach = CameraCore.reach(reach, clearAlong(at, back * wanted), dt, tune.ReturnSeconds)

	return CFrame.new(at + back * reach) * rotation, CFrame.new(at)
end

-- === each frame ======================================================

local function stepMouse()
	local menuOpen = GuiService.MenuIsOpen or UserInputService:GetFocusedTextBox() ~= nil
	local free = next(cursorHolders) ~= nil
	local want: boolean
	if driver then
		want = true
	elseif viewName == "SHOULDER" then
		want = UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse
			and not menuOpen
			and not UserInputService:IsKeyDown(Enum.KeyCode.LeftAlt)
	else
		want = shoulder
	end
	want = want and not free
	if want then
		-- Every frame: Roblox's camera resets it whenever it likes.
		UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter
	elseif mouseCaptured then
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
	end
	mouseCaptured = want
end

local function stepShoulderOffset()
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return
	end
	local offset = if shoulder
			and not driver
			and viewName == "DEFAULT"
		then Vector3.new(GameConfig.Locomotion.ShoulderCameraOffset, 0, 0)
		else Vector3.zero
	if humanoid.CameraOffset ~= offset then
		humanoid.CameraOffset = offset
	end
end

local function stepFieldOfView(camera: Camera)
	local kicked = next(kicks) ~= nil
	if not applied and not kicked then
		if savedFov then
			camera.FieldOfView = savedFov
			savedFov = nil
		end
		return
	end
	local own = savedFov or camera.FieldOfView
	savedFov = own
	camera.FieldOfView = CameraCore.fieldOfView(if applied then settings.Fov else own, kicks)
end

local function step(dt: number)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	stepMouse()
	stepShoulderOffset()

	if driver and driverCFrame then
		camera.CameraType = Enum.CameraType.Scriptable
		camera.CFrame = driverCFrame
		stepFieldOfView(camera)
		return
	end
	-- Somebody else's shot (a cutscene, the loading tour): hands off.
	if camera.CameraType ~= Enum.CameraType.Custom then
		return
	end

	if viewName == "SHOULDER" then
		if not applied then
			enterShoulder(camera)
		end
		local pose, focus = shoulderPose(camera, dt)
		if pose and focus then
			camera.CFrame = pose
			camera.Focus = focus
		end
		if settleFrames > 0 then
			settleFrames -= 1
			if settleFrames == 0 then
				applyZoomLimits()
			end
		end
	end

	-- THE EASE BACK from a driver. The view underneath has already been placed
	-- this frame; it reads its own last rotation next frame, so the blend
	-- converges instead of fighting it.
	local from = blendFrom
	if from then
		local t = CameraCore.blend(os.clock() - blendStartedAt, blendSeconds)
		if t >= 1 then
			blendFrom = nil
		else
			camera.CFrame = from:Lerp(camera.CFrame, t)
		end
	end
	stepFieldOfView(camera)
end

--- Called once play begins, before movement and lock-on.
function CameraController.init(): ()
	CameraController.setView(GameConfig.Camera.DefaultView)
	-- A new body starts fresh: no easing in from where the last one fell.
	player.CharacterAdded:Connect(function()
		followedY = nil
		nextFilterAt = 0
	end)
	RunService:BindToRenderStep("LuckboundCamera", Enum.RenderPriority.Camera.Value + 2, step)
end

return CameraController
