--!strict
-- The pure half of the camera: which numbers a view uses, how far back the
-- camera may sit, and how one framing blends into the next.
-- CameraController is the Roblox half; it reads the world and applies this.
--
-- PURE. No Roblox globals, no Instances, so every rule is tested headlessly.

local CameraCore = {}

--- A view's numbers with the live overrides laid over them. Neither input is
--- changed; an unknown override key is ignored.
function CameraCore.resolve(
	view: { [string]: any },
	overrides: { [string]: number }
): { [string]: any }
	local out = {}
	for key, value in view do
		out[key] = if overrides[key] ~= nil then overrides[key] else value
	end
	return out
end

--- One live override, clamped to its allowed range. nil = not tunable.
function CameraCore.tune(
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

--- How close and how far the player may zoom: a small band around the view's
--- own distance.
function CameraCore.zoomRange(view: { [string]: any }): (number, number)
	return math.max(view.Distance - view.ZoomIn, view.MinDistance), view.Distance + view.ZoomOut
end

--- The field of view with every kick added on top, kept inside Roblox's range.
function CameraCore.fieldOfView(base: number, kicks: { [string]: number }): number
	local total = base
	for _, degrees in kicks do
		total += degrees
	end
	return math.clamp(total, 1, 120)
end

--- How much of the new framing shows `elapsed` seconds after a hand-over:
--- 0 = still the old one, 1 = done. Quick to leave, gentle to settle.
function CameraCore.blend(elapsed: number, seconds: number): number
	if seconds <= 0 then
		return 1
	end
	return 1 - (1 - math.clamp(elapsed / seconds, 0, 1)) ^ 3
end

--- The camera's reach this frame. Something in the way shortens it at once;
--- a way that clears lets it back out smoothly, so passing a post is no pop.
function CameraCore.reach(current: number, clear: number, dt: number, returnSeconds: number): number
	if clear <= current or returnSeconds <= 0 then
		return clear
	end
	return current + (clear - current) * (1 - math.exp(-dt / returnSeconds))
end

--- The followed height: small steps and bumps are smoothed, but the camera
--- never trails the player by more than `maxLag` studs in a fall or a jump.
function CameraCore.followHeight(
	current: number,
	target: number,
	dt: number,
	seconds: number,
	maxLag: number
): number
	if seconds <= 0 then
		return target
	end
	local eased = current + (target - current) * (1 - math.exp(-dt / seconds))
	return math.clamp(eased, target - maxLag, target + maxLag)
end

return CameraCore
