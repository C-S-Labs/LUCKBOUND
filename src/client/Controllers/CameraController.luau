--!strict
-- THE ONE OWNER OF THE CAMERA, from the first frame. Anything that wants to
-- move it, widen it or capture the mouse asks here; nothing else writes to it.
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
--   drive / release   take the whole camera (lock-on, the loading tour), and
--                     give it back
--   kick              degrees of field of view on top (a roll)
--   setShoulder       the Left Ctrl shoulder camera
--   holdCursor        free the mouse while something clickable is open
--   setFeel           who says, each frame, how the SHOULDER view reacts to
--                     the player (FeelController). Never in the DEFAULT view.
--
-- PUSHED AGAINST A WALL, the SHOULDER view and lock-on fade the player's own
-- body so it does not fill the picture. Never in the DEFAULT view, where
-- Roblox does its own hiding.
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
local FeelCore = require(Root.Core.FeelCore)
local GameConfig = require(Root.Core.GameConfig)

local CameraController = {}

local player = Players.LocalPlayer

-- The name the feel's field of view goes under.
local FEEL_KICK = "FEEL"

local viewName = "DEFAULT"
-- Live tuning from /camera, laid over the view's numbers. Never saved.
local overrides: { [string]: number } = {}
local settings: { [string]: any } = CameraCore.resolve(GameConfig.Camera.Views.SHOULDER, overrides)

-- The current driver and where it wants the camera. One that brings its own
-- field of view is showing A SHOT (the loading tour): there is no play under
-- it, so none of the play camera acts and the mouse stays free to click with.
local driver: string? = nil
local driverCFrame: CFrame? = nil
local driverFov: number? = nil
-- Since when Roblox's camera has been owed a body to follow; nil = it has one.
local followSince: number? = nil
local followWarned = false
-- A framing being left: where the camera was, when, and over how long.
local blendFrom: CFrame? = nil
local blendStartedAt = 0
local blendSeconds = 0

local kicks: { [string]: number } = {}

--- How the view is moved off its resting place this frame: studs, radians, and
--- degrees of field of view. `Frame...` is where the camera goes to stand (a
--- fight, a new place); the rest is laid over the finished picture.
export type Feel = {
	Side: number,
	Up: number,
	Roll: number,
	Fov: number,
	FrameUp: number,
	FrameBack: number,
	FramePitch: number,
	TrailSeconds: number,
}
local askFeel: ((dt: number, on: boolean) -> Feel)? = nil
local feel: Feel? = nil
-- The camera's rotation without our tilt, for Roblox's camera to carry on from.
local untilted: CFrame? = nil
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
local followedX, followedZ = 0, 0
-- How much of the small movements to show: less where a wall is close.
local room = 1
local reach = 0
local sideReach = 0
-- Straight behind the player: there is a wall behind the shoulder.
local centred = false

-- The local body being watched for the fade, what each piece of it would show
-- without us, and the fade laid over them now.
local FADE_CLASSES = { "BasePart", "Decal", "ParticleEmitter", "Beam", "Trail" }
local fadeBody: Model? = nil
local fadeParts: { [Instance]: number } = {}
local fadeConnections: { RBXScriptConnection } = {}
local faded = 0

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

--- Who answers, every frame, how the SHOULDER view reacts to the player.
function CameraController.setFeel(ask: (dt: number, on: boolean) -> Feel): ()
	askFeel = ask
end

--- How much further back and up a fight has the camera stand, for a driver
--- that frames the fight itself (lock-on). 0, 0 in the DEFAULT view.
function CameraController.fightFrame(): (number, number)
	local now = feel
	if viewName ~= "SHOULDER" or not now then
		return 0, 0
	end
	return now.FrameBack, now.FrameUp
end

--- Takes the whole camera for this frame and until `release`. With a
--- `fieldOfView` it is a shot, not play (see `driverFov`).
function CameraController.drive(owner: string, cframe: CFrame, fieldOfView: number?): ()
	driver = owner
	driverCFrame = cframe
	driverFov = fieldOfView
	blendFrom = nil
end

--- Puts Roblox's camera on the player's body. False while there is none.
---
--- `Custom` IS ASSERTED, NEVER RESTORED. On a first join anything read before
--- Roblox's camera has started says `Fixed`, and putting that back left a
--- camera that followed nobody until the first respawn (third Studio walk).
---
--- The subject has to be named too: while a shot held the camera as Scriptable
--- Roblox's script never pointed it at anybody, and `Custom` with no subject
--- sits where it was left. So the type changes only once there is a body.
local function follow(): boolean
	local camera = Workspace.CurrentCamera
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not camera or not humanoid then
		return false
	end
	camera.CameraSubject = humanoid
	camera.CameraType = Enum.CameraType.Custom
	followSince = nil
	return true
end

--- From now on the camera owes itself a body: tried every frame until one is
--- there, because the character is usually still loading when this is asked.
local function wantFollow()
	followSince = os.clock()
	followWarned = false
end

local function stepFollow()
	local since = followSince
	if not since or driver or follow() then
		return
	end
	if not followWarned and os.clock() - since > GameConfig.Camera.FollowWarnSeconds then
		followWarned = true
		warn("[Camera] still waiting for a body to follow")
	end
end

local function stepFieldOfView(camera: Camera)
	local shot = driverFov
	if shot then
		-- Every frame, because the engine can replace the camera object when a
		-- character spawns and the new one has a field of view of its own.
		savedFov = savedFov or camera.FieldOfView
		camera.FieldOfView = shot
		return
	end
	local kicked = next(kicks) ~= nil
	if not applied and not kicked then
		if savedFov then
			camera.FieldOfView = savedFov
			-- Kept until there is a body, for the same reason: the camera that
			-- follows it may not be the one the shot was filmed with.
			if not followSince then
				savedFov = nil
			end
		end
		return
	end
	local own = savedFov or camera.FieldOfView
	savedFov = own
	camera.FieldOfView = CameraCore.fieldOfView(if applied then settings.Fov else own, kicks)
end

--- Gives the camera back, easing over `seconds` (0 or nil snaps). Ignored
--- from anyone who is not driving.
function CameraController.release(owner: string, seconds: number?): ()
	if driver ~= owner then
		return
	end
	local shot = driverFov ~= nil
	driver = nil
	driverCFrame = nil
	driverFov = nil
	local camera = Workspace.CurrentCamera
	if camera then
		if seconds and seconds > 0 then
			blendFrom = camera.CFrame
			blendStartedAt = os.clock()
			blendSeconds = seconds
		end
		if not shot and camera.CameraType == Enum.CameraType.Scriptable then
			camera.CameraType = Enum.CameraType.Custom
		end
	end
	if shot then
		-- Now if there is a body; if not, the last frame of the shot holds
		-- (still Scriptable) until stepFollow finds one.
		wantFollow()
		follow()
		if camera then
			stepFieldOfView(camera)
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
	reach, sideReach = settings.Distance, math.abs(settings.Side)
	centred = false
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

--- How far a camera-sized ball gets from `from` along `offset`, stopping a
--- skin short of whatever it meets. Looks a skin further than it goes, so a
--- wall just past the end keeps its gap too.
local function clearAlong(from: Vector3, offset: Vector3): number
	local tune = GameConfig.Camera
	local length = offset.Magnitude
	if length < 1e-3 then
		return 0
	end
	local cast = offset.Unit * (length + tune.WallSkin)
	local hit = Workspace:Spherecast(from, tune.CastRadius, cast, castParams)
	return CameraCore.clearance(if hit then hit.Distance else nil, length, tune.WallSkin)
end

--- Where the SHOULDER view stands this frame, or nil with nobody to follow.
local function shoulderPose(camera: Camera, dt: number): (CFrame?, CFrame?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil, nil
	end
	local tune = GameConfig.Camera
	local now = feel
	refreshFilter(os.clock())

	local rotation = camera.CFrame.Rotation
	if wantPitch then
		wantPitch = false
		local _, yaw = rotation:ToOrientation()
		rotation = CFrame.fromOrientation(math.rad(settings.StartPitchDegrees), yaw, 0)
	end

	local target = root.Position
	local trail = if now and followedY then now.TrailSeconds else 0
	followedX = FeelCore.trail(followedX, target.X, dt, trail, tune.Feel.TrailMaxStuds)
	followedZ = FeelCore.trail(followedZ, target.Z, dt, trail, tune.Feel.TrailMaxStuds)
	followedY = CameraCore.followHeight(
		followedY or target.Y,
		target.Y,
		dt,
		tune.HeightSmoothSeconds,
		tune.HeightMaxLag
	)
	local pivot = Vector3.new(followedX, (followedY :: number) + settings.Height, followedZ)
	if now and now.FrameUp > 0 then
		-- Up only as far as a ceiling allows.
		pivot += Vector3.yAxis * clearAlong(pivot, Vector3.yAxis * now.FrameUp)
	elseif now then
		pivot += Vector3.yAxis * now.FrameUp
	end

	-- Out to the shoulder, then back: a wall beside the player narrows the
	-- shoulder, a wall behind shortens the reach.
	local right = rotation.RightVector * settings.Side
	local sideClear = clearAlong(pivot, right)
	sideReach = CameraCore.side(sideReach, sideClear, centred, dt, tune.ReturnSeconds)
	local out = if right.Magnitude > 1e-3 then right.Unit else Vector3.zero
	local at = pivot + out * sideReach

	local _, high = CameraCore.zoomRange(settings)
	local zoom = (camera.CFrame.Position - camera.Focus.Position).Magnitude
	local wanted = if settleFrames > 0 then settings.Distance else math.min(zoom, high)
	if now then
		wanted = math.max(wanted + now.FrameBack, settings.MinDistance)
	end
	local back = -rotation.LookVector
	local clear = clearAlong(at, back * wanted)
	reach = CameraCore.reach(reach, clear, dt, tune.ReturnSeconds)

	-- A WALL BEHIND THE SHOULDER: is there more room straight behind the
	-- player? Asked of the full shoulder, not of wherever the camera has eased
	-- to, or going to the centre would change the question. Decides the side
	-- for the next frame on; the extra casts happen only while blocked.
	if clear < wanted or centred then
		centred = CameraCore.centred(
			centred,
			clearAlong(pivot + out * sideClear, back * wanted),
			clearAlong(pivot, back * wanted),
			tune.CentreTakeAt,
			tune.CentreGiveBack
		)
	end

	-- Pushed in by a wall, the small movements shrink so none of them reaches it.
	local blocked = clear < wanted - 0.05 or sideClear < math.abs(settings.Side) - 0.05
	room = FeelCore.ease(room, if blocked then tune.Feel.RoomByWall else 1, dt, tune.ReturnSeconds)

	return CFrame.new(at + back * reach) * rotation, CFrame.new(at)
end

--- The small movements, laid over a finished picture.
local function withFeel(pose: CFrame, now: Feel, share: number, pitch: number): CFrame
	return pose
		* CFrame.new(now.Side * share, now.Up * share, 0)
		* CFrame.Angles(pitch, 0, now.Roll)
end

-- === seeing through the player ========================================
-- Roblox's TransparencyController writes the same property, one step before
-- this: on every piece of the body but held tools, and only when its own answer
-- changes (its camera within 2 studs, a new subject, a piece added). So ours is
-- laid over whatever each piece last read, checked every frame WHILE FADED, and
-- that is what goes back afterwards. Whichever hides more wins.

--- Fades the watched body by `amount`; 0 puts every piece back.
local function fadeTo(amount: number)
	for piece, own in fadeParts do
		local item = piece :: any
		local now = item.LocalTransparencyModifier
		own = CameraCore.fadeOwn(now, own, faded)
		fadeParts[piece] = own
		local want = math.max(own, amount)
		if now ~= want then
			item.LocalTransparencyModifier = want
		end
	end
	faded = amount
end

local function forgetBody()
	if faded > 0 then
		fadeTo(0)
	end
	for _, connection in fadeConnections do
		connection:Disconnect()
	end
	table.clear(fadeConnections)
	table.clear(fadeParts)
	fadeBody = nil
end

local function addPiece(item: Instance)
	for _, class in FADE_CLASSES do
		if item:IsA(class) then
			fadeParts[item] = (item :: any).LocalTransparencyModifier
			return
		end
	end
end

--- Lists the body once, the first time it needs fading, then keeps the list by
--- event: hair that loads late, a sword drawn, a hat taken off.
local function watchBody(character: Model)
	fadeBody = character
	for _, item in character:GetDescendants() do
		addPiece(item)
	end
	table.insert(fadeConnections, character.DescendantAdded:Connect(addPiece))
	table.insert(
		fadeConnections,
		character.DescendantRemoving:Connect(function(item)
			local own = fadeParts[item]
			if own then
				fadeParts[item] = nil
				-- A dropped tool must not stay see-through on the ground.
				if faded > 0 then
					(item :: any).LocalTransparencyModifier = own
				end
			end
		end)
	)
end

--- `allowed` is false in any view that must not fade; then it only restores.
local function stepFade(camera: Camera, allowed: boolean)
	local character = player.Character
	if fadeBody and fadeBody ~= character then
		forgetBody()
	end
	local amount = 0
	local root = allowed and character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		local tune = GameConfig.Camera.Fade
		local away = camera.CFrame.Position - root.Position
		local flat = Vector3.new(away.X, 0, away.Z).Magnitude
		amount = CameraCore.fade(
			CameraCore.bodyDistance(flat, away.Y, tune.BodyHalfHeight),
			tune.StartDistance,
			tune.EndDistance,
			tune.Most
		)
	end
	if amount <= 0 and faded <= 0 then
		return
	end
	if character and not fadeBody then
		watchBody(character)
	end
	fadeTo(amount)
end

-- === each frame ======================================================

local function stepMouse()
	local menuOpen = GuiService.MenuIsOpen or UserInputService:GetFocusedTextBox() ~= nil
	local free = next(cursorHolders) ~= nil
	local want: boolean
	if driverFov then
		-- A shot has buttons over it (the loading screen's BEGIN).
		want = false
	elseif driver then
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

local function step(dt: number)
	stepFollow()
	-- Read afresh every frame, never kept: the engine can replace the camera
	-- object when a character spawns, and a kept one is an orphan nobody sees.
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	stepMouse()
	stepShoulderOffset()
	untilted = nil
	if askFeel then
		feel = askFeel(dt, viewName == "SHOULDER" and driverFov == nil)
		CameraController.kick(FEEL_KICK, (feel :: Feel).Fov)
	end

	if driver and driverCFrame then
		if driverFov and applied then
			leaveShoulder()
		end
		-- Every frame: when a character spawns, Roblox's own camera script sets
		-- the type back to Custom and starts following it. That is what once
		-- "locked" the tour partway through loading.
		camera.CameraType = Enum.CameraType.Scriptable
		local now = feel
		camera.CFrame = if now and driverFov == nil
			then withFeel(driverCFrame, now, GameConfig.Camera.Feel.RoomByWall, 0)
			else driverCFrame
		stepFieldOfView(camera)
		stepFade(camera, driverFov == nil)
		return
	end
	-- A shot waiting for its body, or something from outside: hands off.
	if camera.CameraType ~= Enum.CameraType.Custom then
		stepFade(camera, false)
		return
	end

	if viewName == "SHOULDER" then
		if not applied then
			enterShoulder(camera)
		end
		local pose, focus = shoulderPose(camera, dt)
		if pose and focus then
			local now = feel
			if now then
				-- Roblox's camera carries on from where the last frame looked,
				-- so a tilt left in would add up. It is taken out again just
				-- before that camera runs.
				untilted = if now.FramePitch ~= 0 then pose else nil
				pose = withFeel(pose, now, room, now.FramePitch)
			end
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
	stepFade(camera, viewName == "SHOULDER")
end

--- Called first of everything: the loading tour drives through this before
--- there is any play. Until somebody drives, or a body arrives, it does nothing.
function CameraController.init(): ()
	CameraController.setView(GameConfig.Camera.DefaultView)
	-- A new body starts fresh: no easing in from where the last one fell. And
	-- the camera is pointed at it by name, every time: a body that arrives after
	-- BEGIN, or a respawn on the way in, was once left unfollowed.
	player.CharacterAdded:Connect(function()
		followedY = nil
		nextFilterAt = 0
		wantFollow()
	end)
	RunService:BindToRenderStep(
		"LuckboundCameraUntilt",
		Enum.RenderPriority.Camera.Value - 1,
		function()
			local camera = Workspace.CurrentCamera
			if untilted and camera then
				camera.CFrame = untilted
			end
		end
	)
	RunService:BindToRenderStep("LuckboundCamera", Enum.RenderPriority.Camera.Value + 2, step)
end

return CameraController
