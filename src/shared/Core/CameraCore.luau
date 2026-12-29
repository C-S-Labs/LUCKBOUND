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

--- How far the camera may go when something was met `hit` studs along the way
--- (nil = nothing): `skin` short of it, never past `length`. The gap is what
--- lets the NEXT cast start in the clear instead of already touching the wall.
function CameraCore.clearance(hit: number?, length: number, skin: number): number
	return if hit then math.clamp(hit - skin, 0, length) else length
end

--- Stand straight behind the player instead of at the shoulder? Only when that
--- gives clearly more room (`takeAt` studs), and kept until the shoulder is
--- nearly as good (`giveBackAt`), so the view does not swap back and forth.
function CameraCore.centred(
	was: boolean,
	shoulder: number,
	centre: number,
	takeAt: number,
	giveBackAt: number
): boolean
	return centre - shoulder > (if was then giveBackAt else takeAt)
end

--- How far out to the shoulder the camera stands. A wall (`clear`) narrows it
--- at once; everything else, the swap to straight behind included, is eased.
function CameraCore.side(
	current: number,
	clear: number,
	centred: boolean,
	dt: number,
	seconds: number
): number
	local from = math.min(current, clear)
	local goal = if centred then 0 else clear
	return if seconds <= 0 then goal else from + (goal - from) * (1 - math.exp(-dt / seconds))
end

--- How near the camera is to a standing body: `flat` studs level from its
--- middle and `above` over it, the body reaching `half` up and down. Measured
--- to the body, not its middle, or a camera beside the head would seem far.
function CameraCore.bodyDistance(flat: number, above: number, half: number): number
	local past = math.max(math.abs(above) - half, 0)
	return math.sqrt(flat * flat + past * past)
end

--- How see-through the player's own body is with the camera this near: 0 from
--- `start` studs out, `most` by `finish`, eased at both ends.
function CameraCore.fade(distance: number, start: number, finish: number, most: number): number
	if start <= finish then
		return if distance < start then most else 0
	end
	local t = math.clamp((start - distance) / (start - finish), 0, 1)
	return most * t * t * (3 - 2 * t)
end

--- What a body part's transparency would be without our fade. `now` is what it
--- reads, `own` the last answer, `faded` the fade last laid over it. Reading
--- back anything but our own write means somebody else (Roblox's first-person
--- hiding) has written since, and theirs is what must be handed back.
function CameraCore.fadeOwn(now: number, own: number, faded: number): number
	-- Properties are stored as 32-bit floats, so never compare exactly.
	return if math.abs(now - math.max(own, faded)) < 1e-4 then own else now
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
