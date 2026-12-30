--!strict
-- The pure half of the camera's feel: how it reacts to steps, landings, hits,
-- fights and new places. FeelController is the Roblox half; CameraController
-- applies the result. Every number is in GameConfig.Camera.Feel.
--
-- PURE. No Roblox globals, no Instances, so every rule is tested headlessly.

local AnimationCore = require(script.Parent.AnimationCore)

local FeelCore = {}

local TAU = math.pi * 2

local function smooth(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * (3 - 2 * x)
end

--- 0 to 1 over `rise` seconds, held for `hold`, back to 0 over `fall`.
function FeelCore.envelope(elapsed: number, rise: number, hold: number, fall: number): number
	if elapsed < 0 then
		return 0
	elseif elapsed < rise then
		return smooth(elapsed / rise)
	elseif elapsed < rise + hold then
		return 1
	elseif fall <= 0 then
		return 0
	end
	return 1 - smooth((elapsed - rise - hold) / fall)
end

--- One frame of easing toward `goal`, landing on it exactly.
function FeelCore.ease(current: number, goal: number, dt: number, seconds: number): number
	local eased = current + (goal - current) * AnimationCore.smoothAlpha(dt, seconds)
	return if math.abs(goal - eased) < 1e-3 then goal else eased
end

--- One frame of a damped spring back to 0. Returns where it is and its speed.
--- Stepped finely, so a slow frame cannot throw the camera.
function FeelCore.spring(at: number, speed: number, dt: number, config: any): (number, number)
	local left = math.min(dt, 0.1)
	while left > 0 do
		local h = math.min(left, 1 / 120)
		speed += (-at * config.Stiffness - speed * config.Damping) * h
		at += speed * h
		left -= h
	end
	if math.abs(at) < 1e-3 and math.abs(speed) < 1e-2 then
		return 0, 0
	end
	return at, speed
end

--- How fast a landing pushes the camera down, in studs a second (negative).
--- Harder falls push more, up to `MostTimes`.
function FeelCore.landing(fallSpeed: number, config: any): number
	if fallSpeed < config.LeastFallSpeed then
		return 0
	end
	return -config.Push * math.min(fallSpeed / config.UsualFallSpeed, config.MostTimes)
end

--- The camera's step: side and up in studs, roll in radians. `phase` is one
--- full turn for two steps; `weight` is 0 standing, 1 at a run.
function FeelCore.steps(phase: number, weight: number, config: any): (number, number, number)
	return math.sin(phase) * config.Side * weight,
		math.cos(phase * 2) * config.Up * weight,
		math.sin(phase) * math.rad(config.RollDegrees) * weight
end

--- The phase after moving `studs` further, kept small.
function FeelCore.stride(phase: number, studs: number, config: any): number
	return (phase + studs / config.StudsPerStride * TAU) % TAU
end

--- A shake of size 1 at `now`: side, up and roll, each -1 to 1.
function FeelCore.shake(now: number): (number, number, number)
	return (math.sin(now * 83) + math.sin(now * 57 + 1)) / 2,
		(math.sin(now * 91 + 2) + math.sin(now * 63)) / 2,
		math.sin(now * 71)
end

--- The gentle drift of standing still, `elapsed` seconds in: side and up.
function FeelCore.drift(elapsed: number, config: any): (number, number)
	return math.sin(elapsed * TAU / config.SideSeconds) * config.Side,
		math.sin(elapsed * TAU / config.UpSeconds) * config.Up
end

--- The followed spot on one axis: eased, never further behind than `most`.
function FeelCore.trail(
	current: number,
	target: number,
	dt: number,
	seconds: number,
	most: number
): number
	if seconds <= 0 then
		return target
	end
	local eased = current + (target - current) * AnimationCore.smoothAlpha(dt, seconds)
	return math.clamp(eased, target - most, target + most)
end

-- === the choices still open ==========================================

--- The numbers of one option, or nil for a choice or option that is not real.
function FeelCore.option(config: any, choice: string, id: string): any?
	local entry = config.Choices[choice]
	if not entry then
		return nil
	end
	for _, option in entry.Options do
		if option.Id == id then
			return option
		end
	end
	return nil
end

--- The option after `id`, round to the first again.
function FeelCore.nextOption(config: any, choice: string, id: string): string?
	local entry = config.Choices[choice]
	if not entry then
		return nil
	end
	for i, option in entry.Options do
		if option.Id == id then
			return entry.Options[i % #entry.Options + 1].Id
		end
	end
	return entry.Default
end

-- === new places ======================================================

export type Place = { Id: string, X: number, Z: number, Radius: number }

--- The first place not `seen` yet that the player has come within reach of AND
--- is looking toward, so the shot always shows it.
function FeelCore.arrival(
	places: { Place },
	seen: { [string]: boolean },
	x: number,
	z: number,
	lookX: number,
	lookZ: number,
	config: any
): string?
	for _, place in places do
		if not seen[place.Id] then
			local dx, dz = place.X - x, place.Z - z
			local distance = math.sqrt(dx * dx + dz * dz)
			if distance <= place.Radius then
				local toward = if distance > 1 then (dx * lookX + dz * lookZ) / distance else 1
				if toward >= math.cos(math.rad(config.FacingDegrees)) then
					return place.Id
				end
			end
		end
	end
	return nil
end

return FeelCore
