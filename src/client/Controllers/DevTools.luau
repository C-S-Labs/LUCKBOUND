--!strict
-- What the developer tools DO on this client: flight, no clip, the free
-- camera, teleports, and the view switches. Testing tooling, not a feature.
--
-- Everything is a named TOGGLE (on or off) or a named VALUE (a number), so the
-- panel's tiles and sliders, the chips beside the DEV button, the chat
-- commands and the shortcut keys all read and change the same thing and can
-- never disagree. DebugCommands decides which command touches which; UI only
-- listens (DevTools.onChanged).
--
-- All of it is this client's own business: its character's movement (Roblox
-- gives the client ownership of its own rig), its camera and what it draws.
-- Anything the server must own stays in Systems/DebugSystem.

local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local Constants = require(Root.Core.Constants)
local GameConfig = require(Root.Core.GameConfig)
local UITheme = require(Root.Core.UITheme)

local DEBUG = GameConfig.Debug

local DevTools = {}

local player = Players.LocalPlayer

-- === who is listening ================================================

local listeners: { () -> () } = {}

--- Called after any toggle or value changes.
function DevTools.onChanged(fn: () -> ()): ()
	table.insert(listeners, fn)
end

local function changed()
	for _, fn in listeners do
		task.spawn(fn)
	end
end

-- === the character ===================================================

local function rootPart(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function humanoid(): Humanoid?
	return player.Character and player.Character:FindFirstChildOfClass("Humanoid")
end

local function down(key: Enum.KeyCode): boolean
	return UserInputService:IsKeyDown(key)
end

-- Set by the on-screen up and down buttons on a phone: -1, 0 or 1.
local touchLift = 0

--- Which way the keys (or a thumbstick) ask to go, seen from `cf`. Zero while
--- somebody is typing: WASD in a text box is not a direction.
local function heading(cf: CFrame): Vector3
	if UserInputService:GetFocusedTextBox() then
		return Vector3.zero
	end
	local move = Vector3.zero
	if down(Enum.KeyCode.W) then
		move += cf.LookVector
	end
	if down(Enum.KeyCode.S) then
		move -= cf.LookVector
	end
	if down(Enum.KeyCode.D) then
		move += cf.RightVector
	end
	if down(Enum.KeyCode.A) then
		move -= cf.RightVector
	end
	if move == Vector3.zero then
		-- A thumbstick or touch pad: MoveDirection is flat, so split it into
		-- forward and sideways and send forward along the camera's own tilt.
		local hum = humanoid()
		local want = if hum then hum.MoveDirection else Vector3.zero
		local flat = Vector3.new(cf.LookVector.X, 0, cf.LookVector.Z)
		if want.Magnitude > 0.1 and flat.Magnitude > 1e-3 then
			move = cf.LookVector * want:Dot(flat.Unit) + cf.RightVector * want:Dot(cf.RightVector)
		end
	end
	local lift = touchLift
	if down(Enum.KeyCode.Space) then
		lift += 1
	end
	if down(Enum.KeyCode.LeftShift) then
		lift -= 1
	end
	move += Vector3.yAxis * lift
	return if move.Magnitude > 1 then move.Unit else move
end

local function boost(): number
	return if not UserInputService:GetFocusedTextBox()
			and down((Enum.KeyCode :: any)[DEBUG.FlyBoostKey])
		then DEBUG.FlyBoost
		else 1
end

local function eased(dt: number): number
	return 1 - math.exp(-DEBUG.FlyResponse * dt)
end

--- For the touch buttons: 1 up, -1 down, 0 neither.
function DevTools.setLift(way: number): ()
	touchLift = way
end

-- === flight ==========================================================

local flySpeed: number = DEBUG.FlySpeed
local flight: { Velocity: LinearVelocity, Attachment: Attachment, Step: RBXScriptConnection }? = nil

local function stopFlying()
	local held = flight
	flight = nil
	if held then
		held.Step:Disconnect()
		held.Velocity:Destroy()
		held.Attachment:Destroy()
	end
end

--- The lowest anything may go: a margin above where parts are destroyed.
local function worldFloor(): number
	return Workspace.FallenPartsDestroyHeight + DEBUG.VoidMargin
end

local function startFlying(): (boolean, string)
	local hrp = rootPart()
	if not hrp or not humanoid() then
		return false, "cannot fly: no character yet"
	end

	-- NO PlatformStand. The obvious way to stop the humanoid fighting the
	-- constraint is to set it, but PlatformStand makes the rig go limp and
	-- tip over -- you fly face-down. A LinearVelocity with an effectively
	-- infinite MaxForce already wins against gravity and against the
	-- humanoid's own movement force, so the humanoid can be left alone: it
	-- stays upright, keeps AutoRotate, and just plays its falling animation.
	local attachment = Instance.new("Attachment")
	attachment.Name = "LuckboundFlyAttachment"
	attachment.Parent = hrp

	-- LinearVelocity, not the deprecated BodyVelocity. A zero vector holds
	-- position against gravity, which is what makes hovering free.
	local velocity = Instance.new("LinearVelocity")
	velocity.Name = "LuckboundFly"
	velocity.Attachment0 = attachment
	velocity.MaxForce = math.huge
	velocity.RelativeTo = Enum.ActuatorRelativeTo.World
	velocity.VectorVelocity = hrp.AssemblyLinearVelocity
	velocity.Parent = hrp

	local step = RunService.RenderStepped:Connect(function(dt)
		local camera = Workspace.CurrentCamera
		if not velocity.Parent then
			DevTools.set("fly", false) -- the body it was holding is gone
			return
		end
		if not camera then
			return
		end
		-- In the free camera the same keys move the camera; the body waits.
		local want = if DevTools.on("freecam")
			then Vector3.zero
			else heading(camera.CFrame) * flySpeed * boost()
		local now = velocity.VectorVelocity:Lerp(want, eased(dt))
		-- Level out above the height the engine destroys everything at.
		if hrp.Position.Y + now.Y * DEBUG.VoidLookAhead < worldFloor() then
			now = Vector3.new(now.X, math.max(now.Y, 0), now.Z)
		end
		velocity.VectorVelocity = now
	end)
	flight = { Velocity = velocity, Attachment = attachment, Step = step }
	return true, `flight ON -- WASD, Space up, Shift down, hold {DEBUG.FlyBoostKey} to boost`
end

-- === no clip ============================================================

local noclip: RBXScriptConnection? = nil

local function setNoclip(on: boolean): (boolean, string)
	if noclip then
		noclip:Disconnect()
		noclip = nil
		local root = rootPart()
		if root then
			root.CanCollide = true
		end
	end
	if on then
		-- Stepped runs before physics: the humanoid re-enables collision on
		-- its parts, so it has to be switched off every frame.
		noclip = RunService.Stepped:Connect(function()
			local character = player.Character
			if not character then
				return
			end
			for _, part in character:GetDescendants() do
				if part:IsA("BasePart") and part.CanCollide then
					part.CanCollide = false
				end
			end
		end)
	end
	return true, `noclip {if on then "ON" else "OFF"}`
end

-- === the free camera ====================================================

local FREECAM_STEP = "LuckboundFreecam"
local freecam: { Type: Enum.CameraType, Subject: any, Held: BasePart?, Look: { RBXScriptConnection } }? =
	nil
local freeFrame = CFrame.identity
local freePitch, freeYaw = 0, 0

--- Puts the free camera somewhere, looking the way `frame` looks.
local function aimFreecam(frame: CFrame)
	freeFrame = frame
	freePitch, freeYaw = frame:ToEulerAnglesYXZ()
end

local function stopFreecam()
	local held = freecam
	freecam = nil
	if not held then
		return
	end
	RunService:UnbindFromRenderStep(FREECAM_STEP)
	for _, connection in held.Look do
		connection:Disconnect()
	end
	UserInputService.MouseBehavior = Enum.MouseBehavior.Default
	if held.Held then
		held.Held.Anchored = false
	end
	local camera = Workspace.CurrentCamera
	if camera then
		camera.CameraType = held.Type
		camera.CameraSubject = humanoid() or held.Subject
	end
end

local function startFreecam(): (boolean, string)
	local camera = Workspace.CurrentCamera
	if not camera then
		return false, "no camera yet"
	end
	local root = rootPart()
	-- Held still, so the body does not run off with the same keys. Only a part
	-- that was free is held, and only that one is let go again.
	local held = if root and not root.Anchored then root else nil
	if held then
		held.Anchored = true
	end
	aimFreecam(camera.CFrame)
	local velocity = Vector3.zero
	local turn = Vector2.zero

	local look = {
		UserInputService.TouchMoved:Connect(function(touch, processed)
			if not processed then
				turn += Vector2.new(touch.Delta.X, touch.Delta.Y)
			end
		end),
	}
	freecam = { Type = camera.CameraType, Subject = camera.CameraSubject, Held = held, Look = look }
	camera.CameraType = Enum.CameraType.Scriptable

	RunService:BindToRenderStep(FREECAM_STEP, Enum.RenderPriority.Last.Value, function(dt)
		local view = Workspace.CurrentCamera
		if not view then
			return
		end
		local looking = UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2)
		UserInputService.MouseBehavior = if looking
			then Enum.MouseBehavior.LockCurrentPosition
			else Enum.MouseBehavior.Default
		if looking then
			turn += UserInputService:GetMouseDelta()
		end
		freeYaw -= turn.X * DEBUG.FreecamLookSpeed
		freePitch = math.clamp(
			freePitch - turn.Y * DEBUG.FreecamLookSpeed,
			-DEBUG.FreecamPitchLimit,
			DEBUG.FreecamPitchLimit
		)
		turn = Vector2.zero
		local facing = CFrame.fromEulerAnglesYXZ(freePitch, freeYaw, 0)
		-- The fly speed slider drives the camera too, in proportion.
		local speed = DEBUG.FreecamSpeed * flySpeed / DEBUG.FlySpeed * boost()
		velocity = velocity:Lerp(heading(facing) * speed, eased(dt))
		freeFrame = facing + freeFrame.Position + velocity * dt
		view.CameraType = Enum.CameraType.Scriptable
		view.CFrame = freeFrame
	end)
	return true, "free camera ON -- WASD, right mouse to look; /drop puts you where it is"
end

-- === teleports ==========================================================

--- Short aliases for the hub anchors. Typing GLOBAL_OBSERVATORY to check a
--- sightline is the sort of friction that stops you checking it.
local HUB: { [string]: string } = {
	engine = "FATE_ENGINE",
	fate = "FATE_ENGINE",
	gate = "EXPEDITION_GATE",
	hall = "HALL_OF_LEGENDS",
	archive = "DISCOVERY_ARCHIVE",
	training = "TRAINING_GROUNDS",
	spawn = "SPAWN",
}

export type Place = { Id: string, Label: string, Position: Vector3 }

local function titled(id: string): string
	return (
		string.gsub(string.lower(string.gsub(id, "_", " ")), "(%a)(%w*)", function(first, rest)
			return string.upper(first) .. rest
		end)
	)
end

--- Every named place that exists here: the hub's landmarks when the hub is
--- built, and anything in the world tagged GameConfig.Debug.PlaceTag.
function DevTools.places(): { Place }
	local out: { Place } = {}
	if Workspace:FindFirstChild(Constants.NAMES.CROSSROADS) then
		local seen = {}
		for alias, key in HUB do
			-- Two aliases for one landmark: list the longer, clearer key once.
			if key ~= "SPAWN" and not seen[key] then
				seen[key] = true
				local at = GameConfig.HubLayout.Anchors[key]
				if at then
					table.insert(out, {
						Id = if key == "FATE_ENGINE" then "engine" else alias,
						Label = titled(key),
						Position = at,
					})
				end
			end
		end
		-- The spawn is a ring now, so this aims at its southern pad -- the one
		-- a player walking in from the processional would have used.
		local ring = GameConfig.HubLayout.SpawnRing
		table.insert(
			out,
			{ Id = "spawn", Label = "Spawn", Position = Vector3.new(0, ring.Height, ring.Radius) }
		)
	end
	for _, thing in CollectionService:GetTagged(DEBUG.PlaceTag) do
		if thing:IsA("PVInstance") and thing:IsDescendantOf(Workspace) then
			local id = string.lower((string.gsub(thing.Name, "%s+", "_")))
			local label = thing:GetAttribute("Label")
			table.insert(out, {
				Id = id,
				Label = if type(label) == "string" then label else titled(thing.Name),
				Position = thing:GetPivot().Position,
			})
		end
	end
	table.sort(out, function(a, b)
		return a.Label < b.Label
	end)
	return out
end

local history: { CFrame } = {}
export type Spot = { Name: string, Frame: CFrame }
local spots: { Spot } = {}

--- Moves your character (or, in the free camera, the camera) to `frame`,
--- remembering where you were for /back.
function DevTools.travel(frame: CFrame, label: string): (boolean, string)
	if freecam then
		freeFrame = CFrame.new(frame.Position)
		return true, `camera at {label}`
	end
	if frame.Position.Y < worldFloor() then
		return false, `{label} is below the bottom of the world: you would not survive it`
	end
	local character = player.Character
	local root = rootPart()
	if not character or not root then
		return false, "no character yet"
	end
	table.insert(history, character:GetPivot())
	if #history > DEBUG.TeleportHistory then
		table.remove(history, 1)
	end
	root.AssemblyLinearVelocity = Vector3.zero
	character:PivotTo(frame)
	changed()
	return true, `teleported to {label}`
end

--- To a floor-level point: arrive ABOVE it and drop. Materialising inside a
--- platform is how the spawn bug started. You keep facing the way you were.
function DevTools.travelAbove(point: Vector3, label: string, lift: number?): (boolean, string)
	local root = rootPart()
	local facing = if root then root.CFrame.Rotation else CFrame.identity
	return DevTools.travel(facing + point + Vector3.yAxis * (lift or DEBUG.TeleportLift), label)
end

function DevTools.travelToPlace(id: string): (boolean, string)
	local want = string.lower(id)
	local key = HUB[want]
	for _, place in DevTools.places() do
		if place.Id == want or (key == "FATE_ENGINE" and place.Id == "engine") then
			return DevTools.travelAbove(place.Position, place.Label)
		end
	end
	return false, `no place called '{id}' here`
end

function DevTools.travelToPlayer(name: string): (boolean, string)
	for _, other in Players:GetPlayers() do
		if string.lower(other.Name) == string.lower(name) and other ~= player then
			local theirs = other.Character
			if not theirs then
				return false, `{other.Name} has no character yet`
			end
			return DevTools.travel(
				theirs:GetPivot() * CFrame.new(0, 0, DEBUG.BringDistance),
				other.DisplayName
			)
		end
	end
	return false, `no other player named '{name}' here`
end

function DevTools.back(): (boolean, string)
	local frame = table.remove(history)
	local character = player.Character
	if not frame then
		return false, "nowhere to go back to yet"
	end
	if not character then
		return false, "no character yet"
	end
	character:PivotTo(frame)
	changed()
	return true, "went back"
end
function DevTools.canGoBack(): boolean
	return #history > 0
end

--- Where you are now: the camera when it is free, else your character.
function DevTools.position(): Vector3?
	if freecam then
		return freeFrame.Position
	end
	local root = rootPart()
	return if root then root.Position else nil
end

function DevTools.spots(): { Spot }
	return spots
end
function DevTools.saveSpot(name: string?): (boolean, string)
	local root = rootPart()
	if not root then
		return false, "no character yet"
	end
	local label = if name and name ~= "" then name else `Spot {#spots + 1}`
	table.insert(spots, { Name = label, Frame = root.CFrame })
	changed()
	return true, `saved '{label}'`
end
function DevTools.forgetSpot(spot: Spot): ()
	local at = table.find(spots, spot)
	if at then
		table.remove(spots, at)
		changed()
	end
end

-- === pointing at the world ==============================================

local function pointed(range: number): RaycastResult?
	local camera = Workspace.CurrentCamera
	if not camera then
		return nil
	end
	local mouse = UserInputService:GetMouseLocation()
	local ray = camera:ViewportPointToRay(mouse.X, mouse.Y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { player.Character :: any }
	return Workspace:Raycast(ray.Origin, ray.Direction * range, params)
end

local function pressed(input: InputObject): boolean
	return input.UserInputType == Enum.UserInputType.MouseButton1
		or input.UserInputType == Enum.UserInputType.Touch
end

local clickTravel: RBXScriptConnection? = nil
local report: (boolean, string) -> () = function(_ok: boolean, _text: string) end

--- Where messages go when something happens with nobody waiting for an answer
--- (a click in the world). DebugCommands points this at its own output.
function DevTools.reportTo(fn: (boolean, string) -> ()): ()
	report = fn
end

local picking: { Stop: (Instance?) -> () }? = nil

local function setClickTravel(on: boolean): (boolean, string)
	if clickTravel then
		clickTravel:Disconnect()
		clickTravel = nil
	end
	if on then
		clickTravel = UserInputService.InputBegan:Connect(function(input, processed)
			if processed or picking or not pressed(input) then
				return
			end
			local hit = pointed(DEBUG.TeleportClickRange)
			if hit then
				report(
					DevTools.travelAbove(hit.Position, hit.Instance.Name, DEBUG.TeleportClickLift)
				)
			end
		end)
	end
	return true, `click to teleport {if on then "ON" else "OFF"}`
end

--- Waits for one click in the world and hands over what was clicked, or nil if
--- it was called off (Escape, right mouse, or picking again).
function DevTools.pick(done: (Instance?) -> ()): ()
	if picking then
		picking.Stop(nil)
	end
	local glow = Instance.new("Highlight")
	glow.Name = "LuckboundDevPick"
	glow.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
	glow.FillTransparency = 0.88
	glow.FillColor, glow.OutlineColor = UITheme.AccentCool, UITheme.AccentCool
	glow.Parent = player:WaitForChild("PlayerGui")
	local connections: { RBXScriptConnection } = {}
	local function stop(found: Instance?)
		picking = nil
		for _, connection in connections do
			connection:Disconnect()
		end
		glow:Destroy()
		changed()
		done(found)
	end
	picking = { Stop = stop }
	table.insert(
		connections,
		RunService.RenderStepped:Connect(function()
			local hit = pointed(DEBUG.TeleportClickRange)
			glow.Adornee = if hit then hit.Instance else nil
		end)
	)
	table.insert(
		connections,
		UserInputService.InputBegan:Connect(function(input, processed)
			if input.UserInputType == Enum.UserInputType.MouseButton2 then
				stop(nil)
			elseif not processed and pressed(input) then
				local hit = pointed(DEBUG.TeleportClickRange)
				stop(if hit then hit.Instance else nil)
			end
		end)
	)
	changed()
end
function DevTools.picking(): boolean
	return picking ~= nil
end
function DevTools.stopPicking(): ()
	if picking then
		picking.Stop(nil)
	end
end

-- === the view ============================================================

-- A view switch remembers what it replaces, keeps its own values on top while
-- it is on (the sky and the rooms go on writing theirs), and puts the last
-- real ones back.
type Held = { Was: { [string]: any }, Sent: { [string]: any }, Read: { [string]: any } }
local function holder(want: () -> { { Object: any, Props: { [string]: any } } })
	local connection: RBXScriptConnection? = nil
	local held: { [any]: Held } = {}
	return function(on: boolean)
		if connection then
			connection:Disconnect()
			connection = nil
			for object, h in held do
				for name, value in h.Was do
					object[name] = value
				end
			end
			held = {}
		end
		if on then
			connection = RunService.RenderStepped:Connect(function()
				for _, item in want() do
					local h = held[item.Object]
					if not h then
						h = { Was = {}, Sent = {}, Read = {} }
						held[item.Object] = h
					end
					for name, value in item.Props do
						-- Compared with what was READ BACK, not what was sent:
						-- the engine rounds, and a rounded value must not be
						-- mistaken for somebody else's.
						local now = item.Object[name]
						local theirs = now ~= h.Read[name]
						if theirs then
							h.Was[name] = now
						end
						if theirs or h.Sent[name] ~= value then
							item.Object[name] = value
							h.Sent[name], h.Read[name] = value, item.Object[name]
						end
					end
				end
			end)
		end
	end
end

local brightHolder = holder(function()
	return {
		{
			Object = Lighting,
			Props = {
				Ambient = Color3.new(1, 1, 1),
				OutdoorAmbient = Color3.new(1, 1, 1),
				Brightness = DEBUG.FullbrightBrightness,
				GlobalShadows = false,
				ExposureCompensation = 0,
			},
		},
	}
end)
local fogHolder = holder(function()
	local out: { any } = { { Object = Lighting, Props = { FogEnd = 1e6 } } }
	for _, child in Lighting:GetChildren() do
		if child:IsA("Atmosphere") then
			table.insert(out, { Object = child, Props = { Density = 0, Haze = 0 } })
		end
	end
	return out
end)
local clockAt = 12
local clockHolder = holder(function()
	return { { Object = Lighting, Props = { ClockTime = clockAt } } }
end)

local CORE = { "PlayerList", "Health", "Backpack", "Chat", "EmotesMenu" }
local hidden: { Screens: { ScreenGui }, Core: { [string]: boolean } }? = nil
local function setHidden(on: boolean): (boolean, string)
	if hidden then
		for _, screen in hidden.Screens do
			screen.Enabled = true
		end
		for name, was in hidden.Core do
			pcall(StarterGui.SetCoreGuiEnabled, StarterGui, (Enum.CoreGuiType :: any)[name], was)
		end
		hidden = nil
	end
	if on then
		local record = { Screens = {}, Core = {} }
		for _, screen in player:WaitForChild("PlayerGui"):GetChildren() do
			-- The panel looks after itself: it hides with the rest but must be
			-- able to come back when its key is pressed.
			if
				screen:IsA("ScreenGui")
				and screen.Enabled
				and not screen:GetAttribute("DevPanel")
			then
				screen.Enabled = false
				table.insert(record.Screens, screen)
			end
		end
		for _, name in CORE do
			local kind = (Enum.CoreGuiType :: any)[name]
			record.Core[name] = StarterGui:GetCoreGuiEnabled(kind)
			pcall(StarterGui.SetCoreGuiEnabled, StarterGui, kind, false)
		end
		hidden = record
	end
	return true, `interface {if on then "hidden -- open this panel to bring it back" else "shown"}`
end

local endurance: RBXScriptConnection? = nil

-- === the named toggles and values ========================================

type Toggle = { Get: () -> boolean, Set: (boolean) -> (boolean, string) }
type Value = { Get: () -> number, Set: (number) -> () }

local simple: { [string]: boolean } = {}
local function viewSwitch(id: string, label: string, set: (boolean) -> ()): Toggle
	return {
		Get = function()
			return simple[id] == true
		end,
		Set = function(on)
			set(on)
			simple[id] = on
			return true, `{label} {if on then "ON" else "OFF"}`
		end,
	}
end

local toggles: { [string]: Toggle } = {
	fly = {
		Get = function()
			return flight ~= nil
		end,
		Set = function(on)
			stopFlying()
			if on then
				return startFlying()
			end
			return true, "flight OFF"
		end,
	},
	noclip = {
		Get = function()
			return noclip ~= nil
		end,
		Set = setNoclip,
	},
	freecam = {
		Get = function()
			return freecam ~= nil
		end,
		Set = function(on)
			stopFreecam()
			if on then
				return startFreecam()
			end
			return true, "free camera OFF"
		end,
	},
	clicktp = {
		Get = function()
			return clickTravel ~= nil
		end,
		Set = setClickTravel,
	},
	hideui = {
		Get = function()
			return hidden ~= nil
		end,
		Set = setHidden,
	},
	fullbright = viewSwitch("fullbright", "full bright", brightHolder),
	nofog = viewSwitch("nofog", "no fog", fogHolder),
	holdclock = viewSwitch("holdclock", "hold time of day", function(on)
		if on then
			clockAt = Lighting.ClockTime
		end
		clockHolder(on)
	end),
	-- Required late, so developer tooling never becomes load-bearing for movement.
	endurance = {
		Get = function()
			return endurance ~= nil
		end,
		Set = function(on)
			if endurance then
				endurance:Disconnect()
				endurance = nil
			end
			if on then
				local Locomotion = require(script.Parent.LocomotionController) :: any
				endurance = RunService.Heartbeat:Connect(function()
					Locomotion.setStamina(1)
				end)
			end
			return true, `endless stamina {if on then "ON" else "OFF"}`
		end,
	},
	-- Owned by the server (Systems/DebugSystem); this only shows it.
	god = {
		Get = function()
			return player:GetAttribute(Constants.NAMES.DEV_GOD_ATTRIBUTE) == true
		end,
		Set = function()
			return false, "invulnerability is the server's to change -- /god"
		end,
	},
}

local values: { [string]: Value } = {
	flyspeed = {
		Get = function()
			return flySpeed
		end,
		Set = function(n)
			flySpeed = math.clamp(n, DEBUG.FlyMinSpeed, DEBUG.FlyMaxSpeed)
		end,
	},
	walkspeed = {
		Get = function()
			local hum = humanoid()
			return if hum then hum.WalkSpeed else GameConfig.Scale.WalkSpeed
		end,
		Set = function(n)
			local hum = humanoid()
			if hum then
				-- Clamped rather than rejected: a typo should not need a rejoin.
				hum.WalkSpeed = math.clamp(n, DEBUG.MinWalkSpeed, DEBUG.MaxWalkSpeed)
			end
		end,
	},
	gravity = {
		Get = function()
			return Workspace.Gravity
		end,
		Set = function(n)
			Workspace.Gravity = math.clamp(n, 0, DEBUG.MaxGravity)
		end,
	},
	fov = {
		Get = function()
			local camera = Workspace.CurrentCamera
			return if camera then camera.FieldOfView else 70
		end,
		Set = function(n)
			local camera = Workspace.CurrentCamera
			if camera then
				camera.FieldOfView = math.clamp(n, DEBUG.MinFieldOfView, DEBUG.MaxFieldOfView)
			end
		end,
	},
	clock = {
		Get = function()
			return if simple.holdclock then clockAt else Lighting.ClockTime
		end,
		Set = function(n)
			if not simple.holdclock then
				toggles.holdclock.Set(true)
			end
			clockAt = math.clamp(n, 0, 24)
		end,
	},
}

--- Another controller's own switch, listed here so a tile can show it.
function DevTools.addToggle(id: string, toggle: Toggle): ()
	toggles[id] = toggle
end

function DevTools.on(id: string): boolean
	local toggle = toggles[id]
	return toggle ~= nil and toggle.Get()
end

function DevTools.set(id: string, on: boolean): (boolean, string)
	local toggle = toggles[id]
	if not toggle then
		return false, `no switch called '{id}'`
	end
	local ok, text = toggle.Set(on)
	changed()
	return ok, text
end

function DevTools.value(id: string): number
	local value = values[id]
	return if value then value.Get() else 0
end

function DevTools.setValue(id: string, n: number): ()
	local value = values[id]
	if value then
		value.Set(n)
		changed()
	end
end

--- Whether a registry entry's Toggle and Slider ids exist, for the boot check.
function DevTools.knows(toggle: string?, value: string?): boolean
	return (toggle == nil or toggles[toggle] ~= nil) and (value == nil or values[value] ~= nil)
end

--- Swings the free camera round to face a point from `reach` studs of clearance.
function DevTools.lookAt(point: Vector3, reach: number, label: string): (boolean, string)
	if not freecam then
		local ok, text = DevTools.set("freecam", true)
		if not ok then
			return ok, text
		end
	end
	local offset = freeFrame.Position - point
	local flat = Vector3.new(offset.X, 0, offset.Z)
	local way = if flat.Magnitude > 1 then flat.Unit else Vector3.zAxis
	local away = math.max(reach, 2) * DEBUG.LookDistance
	aimFreecam(CFrame.lookAt(point + (way + Vector3.yAxis * 0.5).Unit * away, point))
	return true, `looking at {label} -- /freecam to come back`
end

--- Leaves the free camera with your character standing where it was.
function DevTools.drop(): (boolean, string)
	if not freecam then
		return false, "the free camera is not on"
	end
	local frame = freeFrame
	DevTools.set("freecam", false)
	local _, yaw = frame:ToEulerAnglesYXZ()
	return DevTools.travel(CFrame.new(frame.Position) * CFrame.Angles(0, yaw, 0), "the camera")
end

function DevTools.init(): ()
	-- Flight constraints live on the character, so a respawn destroys them and
	-- would otherwise leave flight "on" with nothing driving it.
	player.CharacterRemoving:Connect(function()
		if flight then
			DevTools.set("fly", false)
			report(true, "flight OFF (respawned)")
		end
		if freecam then
			DevTools.set("freecam", false)
		end
	end)
	player:GetAttributeChangedSignal(Constants.NAMES.DEV_GOD_ATTRIBUTE):Connect(changed)
end

return DevTools
