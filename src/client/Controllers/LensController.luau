--!strict
-- THE LENS LOOK: a crisp, lens-like finish over whatever world is drawn, and
-- the only owner of these effects. Numbers in GameConfig.Lens, rules in
-- LensCore, choice in the player's LensQuality setting.
--
--   OFF    nothing: no instances, nothing run each frame. The default.
--   LIGHT  a small, warm colour grade. Still nothing each frame.
--   FULL   the grade, slightly darker edges, glare when looking at the sun,
--          and only the far distance goes soft. A restrained bloom too, but
--          only where the world has none.
--
-- IT ADDS, IT NEVER EDITS. Each world has its own grade, bloom, atmosphere and
-- exposure in Lighting; this never writes to Lighting or to anything in it.
-- Its effects sit under the camera because AmbienceController sets aside every
-- effect in Lighting on entering a world. Roblox adds two grades together, and
-- two blooms, so bloom gives way to the world's own. What two depth-of-field
-- effects do together is not documented, so that gives way as well. So do the
-- sun's rays.
--
-- NOTHING MAY HIDE A FIGHT CUE: locked on or fighting, the far distance is
-- sharp (LensCore.farIntensity) and the sun's glare goes.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local GameConfig = require(Root.Core.GameConfig)
local LensCore = require(Root.Core.LensCore)

local StateController = require(script.Parent.StateController)
local ScreenEdges = require(script.Parent.Parent.UI.ScreenEdges)
local SunSpots = require(script.Parent.Parent.UI.SunSpots)

local LensController = {}

local STEP_NAME = "LuckboundLens"

local player = Players.LocalPlayer

-- Handed in by init, so this file needs neither movement nor lock-on.
local isFighting: () -> boolean = function()
	return false
end
local lockedPoint: () -> Vector3? = function()
	return nil
end

local started = false
local override: string? = nil
-- The level last drawn, so a state change that is not about this costs nothing.
local drawnLevel = "OFF"
-- Live tuning from /lens, laid over GameConfig.Lens.Look. Never saved.
local overrides: { [string]: number } = {}

local effects: { Instance } = {}
local depth: DepthOfFieldEffect? = nil
local fullFar = 0
local edges: ScreenEdges.Edges? = nil
local spots: SunSpots.Spots? = nil
local rays: SunRaysEffect? = nil
local fullSun = 0
local stepping = false
local lightingWatch: { RBXScriptConnection } = {}

-- What is on screen, eased; and what was last written, so an unchanged frame
-- writes nothing.
local far = 0
local focus = 0
local writtenFar = 0
local writtenFocus = 0
local sun = 0
local sunHidden = true
local nextSunCheck = 0
local sunParams = RaycastParams.new()
sunParams.FilterType = Enum.RaycastFilterType.Exclude

local function fightingNow(): boolean
	return isFighting() or lockedPoint() ~= nil
end

local function make(className: string, name: string, props: { [string]: any }, camera: Camera): any
	local effect = Instance.new(className) :: any
	effect.Name = name
	for key, value in props do
		effect[key] = value
	end
	effect.Parent = camera
	table.insert(effects, effect)
	return effect
end

--- Where the picture should be in focus now, in studs from the camera.
local function wantedFocus(camera: Camera): number
	local from = camera.CFrame.Position
	local target = lockedPoint()
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return LensCore.focusDistance(
		if target then (target - from).Magnitude else nil,
		if root and root:IsA("BasePart") then (root.Position - from).Magnitude else nil,
		focus
	)
end

local function stepDepth(camera: Camera, effect: DepthOfFieldEffect, dt: number)
	local tune = GameConfig.Lens
	far = LensCore.farIntensity(far, fullFar, fightingNow(), dt, tune)
	focus = LensCore.ease(focus, wantedFocus(camera), dt, tune.FocusSeconds, tune.FocusEpsilon)

	if LensCore.worthWriting(writtenFar, far, tune.IntensityEpsilon) then
		-- Switched off outright at zero: certain to be sharp, and free.
		if (far > 0) ~= (writtenFar > 0) then
			effect.Enabled = far > 0
		end
		effect.FarIntensity = far
		writtenFar = far
	end
	if LensCore.worthWriting(writtenFocus, focus, tune.FocusEpsilon) then
		effect.FocusDistance = focus
		writtenFocus = focus
	end
end

--- Is the sun set, not drawn in this sky, or behind something?
local function sunBlocked(camera: Camera, toward: Vector3): boolean
	local sky = Lighting:FindFirstChildOfClass("Sky")
	if toward.Y < GameConfig.Lens.Sun.LeastHeight or (sky and not sky.CelestialBodiesShown) then
		return true
	end
	sunParams.FilterDescendantsInstances = if player.Character then { player.Character } else {}
	local reach = toward * GameConfig.Lens.Sun.CheckStuds
	return Workspace:Raycast(camera.CFrame.Position, reach, sunParams) ~= nil
end

local function stepSun(camera: Camera, drawn: SunSpots.Spots, dt: number)
	local tune = GameConfig.Lens.Sun
	local toward = Lighting:GetSunDirection()
	local at = camera:WorldToViewportPoint(camera.CFrame.Position + toward * 1000)
	local size = camera.ViewportSize
	local x, y = at.X / size.X, at.Y / size.Y
	local goal = 0
	if not fightingNow() then
		goal = LensCore.glare(x, y, at.Z > 0, false)
		local now = os.clock()
		-- Asked only while the sun is in view, and not every frame.
		if goal > 0 and now >= nextSunCheck then
			nextSunCheck = now + tune.CheckSeconds
			sunHidden = sunBlocked(camera, toward)
		end
		if sunHidden then
			goal = 0
		end
	end
	local before = sun
	sun = LensCore.ease(sun, goal * fullSun, dt, tune.FadeSeconds, 0.005)
	if sun > 0 or before > 0 then
		drawn.set(sun, x, y)
		if rays then
			rays.Intensity = tune.RaysIntensity * sun
			rays.Enabled = sun > 0
		end
	end
end

local function step(dt: number)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	if depth then
		stepDepth(camera, depth, dt)
	end
	if spots then
		stepSun(camera, spots, dt)
	end
end

local function clear()
	if stepping then
		RunService:UnbindFromRenderStep(STEP_NAME)
		stepping = false
	end
	for _, effect in effects do
		effect:Destroy()
	end
	table.clear(effects)
	depth, rays = nil, nil
	if edges then
		edges.destroy()
		edges = nil
	end
	if spots then
		spots.destroy()
		spots = nil
	end
end

local rebuild: (keepBlur: boolean) -> ()

--- FULL gives way when the world gains a bloom, rays or depth of its own,
--- and fills in again when it loses one.
local function watchLighting(on: boolean)
	if on == (#lightingWatch > 0) then
		return
	end
	if not on then
		for _, connection in lightingWatch do
			connection:Disconnect()
		end
		table.clear(lightingWatch)
		return
	end
	local function changed(child: Instance)
		if
			child:IsA("BloomEffect")
			or child:IsA("DepthOfFieldEffect")
			or child:IsA("SunRaysEffect")
		then
			rebuild(true)
		end
	end
	table.insert(lightingWatch, Lighting.ChildAdded:Connect(changed))
	table.insert(lightingWatch, Lighting.ChildRemoved:Connect(changed))
end

--- Draws the level in force from nothing. `keepBlur` carries the blur on from
--- where it was; otherwise it starts at once where it belongs.
function rebuild(keepBlur: boolean)
	local carried = if keepBlur and depth then far else nil
	clear()
	drawnLevel = LensController.quality()
	local look = LensCore.resolve(GameConfig.Lens, drawnLevel, overrides)
	watchLighting(
		look ~= nil and (look.Bloom ~= nil or look.DepthOfField ~= nil or look.Sun ~= nil)
	)
	local camera = Workspace.CurrentCamera
	if not look or not camera then
		return
	end

	if look.Grade then
		local grade = make("ColorCorrectionEffect", "LuckboundLensGrade", look.Grade :: any, camera)
		if look.Tint then
			grade.TintColor = Color3.new(look.Tint.R, look.Tint.G, look.Tint.B)
		end
	end
	if look.Edges then
		local drawn = ScreenEdges.new("LuckboundLensEdges", Color3.new(0, 0, 0), -6)
		drawn.set(look.Edges)
		edges = drawn
	end
	if look.Sun then
		fullSun, sun, nextSunCheck, sunHidden = look.Sun, 0, 0, true
		spots = SunSpots.new("LuckboundLensSun", GameConfig.Lens.Sun.Spots)
		if not Lighting:FindFirstChildOfClass("SunRaysEffect") then
			rays = make("SunRaysEffect", "LuckboundLensRays", {
				Intensity = 0,
				Spread = GameConfig.Lens.Sun.RaysSpread,
				Enabled = false,
			}, camera)
		end
	end
	if look.Bloom and not Lighting:FindFirstChildOfClass("BloomEffect") then
		make("BloomEffect", "LuckboundLensBloom", look.Bloom :: any, camera)
	end
	if look.DepthOfField and not Lighting:FindFirstChildOfClass("DepthOfFieldEffect") then
		fullFar = look.DepthOfField.FarIntensity
		far = carried or (if fightingNow() then 0 else fullFar)
		focus = wantedFocus(camera)
		writtenFar, writtenFocus = far, focus
		depth = make("DepthOfFieldEffect", "LuckboundLensDepth", {
			NearIntensity = look.DepthOfField.NearIntensity,
			InFocusRadius = look.DepthOfField.InFocusRadius,
			FarIntensity = far,
			FocusDistance = focus,
			Enabled = far > 0,
		}, camera)
	end
	if depth or spots then
		-- After CameraController has placed the camera.
		RunService:BindToRenderStep(STEP_NAME, Enum.RenderPriority.Camera.Value + 3, step)
		stepping = true
	end
end

-- === asking ==========================================================

--- The level in force: the local override, or the player's setting.
function LensController.quality(): string
	return LensCore.level(override, StateController.setting("LensQuality"))
end

--- A local override (the test place, /lens); nil goes back to the player's
--- setting. Never saved. False for a name that is not a level.
function LensController.setQuality(level: string?): boolean
	if level ~= nil and not LensCore.isLevel(level) then
		return false
	end
	override = level
	if started then
		rebuild(false)
	end
	return true
end

--- The look's numbers as they stand, live tuning included, whatever the level.
function LensController.settings(): { [string]: number }
	return LensCore.numbers(GameConfig.Lens, overrides)
end

--- Live tuning (/lens). Returns the value in force, or nil if `key` is not a
--- tunable. A nil value puts the authored number back.
function LensController.tune(key: string, value: number?): number?
	if value == nil then
		overrides[key] = nil
	else
		local allowed = LensCore.tune(GameConfig.Lens.TuneLimits, key, value)
		if not allowed then
			return nil
		end
		overrides[key] = allowed
	end
	if started then
		rebuild(false)
	end
	return LensController.settings()[key]
end

--- Puts every live-tuned number back.
function LensController.resetTuning(): ()
	table.clear(overrides)
	if started then
		rebuild(false)
	end
end

--- `deps` = { Fighting: () -> boolean, Target: (() -> Vector3?)? }. Target is
--- the locked-on point, or nil; having one counts as fighting. Called once play
--- begins, after movement and lock-on.
function LensController.init(deps: any): ()
	isFighting = deps.Fighting
	lockedPoint = deps.Target or lockedPoint
	started = true

	-- A replaced camera takes its children with it, so ours are built again.
	Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(function()
		rebuild(true)
	end)
	-- Every state change arrives here (a roll, fate points), so only a change
	-- of level does any work.
	StateController.onChanged(function()
		if LensController.quality() ~= drawnLevel then
			rebuild(false)
		end
	end)
	rebuild(false)
end

return LensController
