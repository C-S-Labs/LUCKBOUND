--!strict
-- The pure half of the lens look: which effects a quality level draws and with
-- what numbers, how much of the far distance is soft right now, and where the
-- picture is in focus. LensController is the Roblox half; it owns the effects
-- and applies this. Every number is in GameConfig.Lens.
--
-- PURE. No Roblox globals, no Instances, so every rule is tested headlessly.

local AnimationCore = require(script.Parent.AnimationCore)

local LensCore = {}

-- In order, plainest first. SettingsCore's LensQuality offers exactly these.
LensCore.LEVELS = { "OFF", "LIGHT", "FULL" }

export type Look = {
	Grade: { Contrast: number, Saturation: number, Brightness: number }?,
	Tint: { R: number, G: number, B: number }?,
	Edges: number?,
	Sun: number?,
	DepthOfField: { NearIntensity: number, FarIntensity: number, InFocusRadius: number }?,
	Bloom: { Intensity: number, Size: number, Threshold: number }?,
}

function LensCore.isLevel(level: any): boolean
	return type(level) == "string" and table.find(LensCore.LEVELS, level) ~= nil
end

--- The level in force: a local override first, then the player's setting, and
--- OFF for anything that is not a level.
function LensCore.level(override: any, setting: any): string
	if LensCore.isLevel(override) then
		return override
	end
	return if LensCore.isLevel(setting) then setting else "OFF"
end

--- The authored numbers with the live ones laid over them. Neither input is
--- changed; an unknown key is ignored.
function LensCore.numbers(config: any, overrides: { [string]: number }): { [string]: number }
	local out = {}
	for key, value in config.Look do
		out[key] = if overrides[key] ~= nil then overrides[key] else value
	end
	return out
end

--- White turned `warmth` of the way to `full`, each colour kept in range.
function LensCore.tint(full: any, warmth: number): { R: number, G: number, B: number }
	local function toward(value: number): number
		return math.clamp(1 + (value - 1) * warmth, 0, 1)
	end
	return { R = toward(full.R), G = toward(full.G), B = toward(full.B) }
end

--- How much glare the sun gives, 0 to 1, from where it is on screen (0 to 1
--- across and down). Full while well inside, gone a little past the edge.
function LensCore.glare(x: number, y: number, inFront: boolean, hidden: boolean): number
	if not inFront or hidden then
		return 0
	end
	local out = math.max(math.abs(x - 0.5), math.abs(y - 0.5)) * 2
	return math.clamp((1.15 - out) / 0.3, 0, 1)
end

--- What `level` draws, or nil for nothing at all.
function LensCore.resolve(config: any, level: string, overrides: { [string]: number }): Look?
	local parts = config.Levels[level]
	if not parts or next(parts) == nil then
		return nil
	end
	local n = LensCore.numbers(config, overrides)
	return {
		Grade = if parts.Grade
			then {
				Contrast = n.Contrast,
				Saturation = n.Saturation,
				Brightness = config.WarmBrightness * n.Warmth,
			}
			else nil,
		Tint = if parts.Grade then LensCore.tint(config.WarmTint, n.Warmth) else nil,
		Edges = if parts.Edges and n.Edges > 0 then n.Edges else nil,
		Sun = if parts.Sun and n.Sun > 0 then n.Sun else nil,
		DepthOfField = if parts.DepthOfField
			then {
				NearIntensity = n.NearIntensity,
				FarIntensity = n.FarIntensity,
				InFocusRadius = n.InFocusRadius,
			}
			else nil,
		Bloom = if parts.Bloom
			then {
				Intensity = n.BloomIntensity,
				Size = n.BloomSize,
				Threshold = n.BloomThreshold,
			}
			else nil,
	}
end

--- One live number, clamped to its allowed range. nil = not tunable.
function LensCore.tune(
	limits: { [string]: { Min: number, Max: number } },
	key: string,
	value: number
): number?
	local range = limits[key]
	if not range or value ~= value then
		return nil
	end
	return math.clamp(value, range.Min, range.Max)
end

--- Where the picture is sharpest, in studs from the camera: the locked target,
--- else the player. With neither, it stays where it was. Softness begins the
--- in-focus radius beyond this, so it is never negative: that would bring the
--- blur nearer than the radius.
function LensCore.focusDistance(target: number?, subject: number?, current: number): number
	return math.max(target or subject or current, 0)
end

--- One frame of easing that lands: within `epsilon` of the goal it IS the goal.
function LensCore.ease(
	current: number,
	goal: number,
	dt: number,
	seconds: number,
	epsilon: number
): number
	local eased = current + (goal - current) * AnimationCore.smoothAlpha(dt, seconds)
	return if math.abs(goal - eased) <= epsilon then goal else eased
end

--- How soft the far distance is this frame. NOTHING MAY HIDE A FIGHT CUE: a
--- fight clears it quickly and all the way to zero; afterwards it comes back
--- slowly.
function LensCore.farIntensity(
	current: number,
	full: number,
	fighting: boolean,
	dt: number,
	config: any
): number
	local goal = if fighting then 0 else full
	local seconds = if goal < current then config.ClearSeconds else config.ReturnSeconds
	return LensCore.ease(current, goal, dt, seconds, config.IntensityEpsilon)
end

--- Is `value` far enough from what was last written to be worth writing? Zero
--- always is: "nearly no blur" must never be left on screen.
function LensCore.worthWriting(written: number, value: number, epsilon: number): boolean
	return math.abs(value - written) > epsilon or (value == 0 and written ~= 0)
end

return LensCore
