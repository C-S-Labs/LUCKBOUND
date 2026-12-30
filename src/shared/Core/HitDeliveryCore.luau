--!strict
-- HIT DELIVERY GEOMETRY: how an attack reaches a target. Pure numbers, no
-- Roblox types, no weapon classes -- a delivery is a Kind plus data, and
-- every Kind answers the same question for a target: "did it touch?"
--
--   SWEEP       a yaw band swept across the ACTIVE window (sword, greatsword)
--   THRUST      a capsule whose tip advances along the aim (spear)
--   PROJECTILE  a point that travels and is tested per segment (staff cast)
--
-- A TARGET is a vertical cylinder: { X, Y, Z (its centre), Radius, Height }.
-- The server keeps a registry of them (CombatSystem.registerTarget); nothing
-- here searches the world. Positions and directions are flat numbers so the
-- tests can run without Roblox's Vector3.
--
-- Angles are degrees, measured from the aim toward the aimer's RIGHT:
-- facing -Z, +X is right. The aim passed in is a FLAT unit direction (fx, fz).

local HitDeliveryCore = {}

local DEG = math.pi / 180

local function lerp(a: number, b: number, t: number): number
	return a + (b - a) * t
end

--- How far through the ACTIVE window an attack is, 0..1.
function HitDeliveryCore.progress(attack: any, elapsed: number): number
	local t = attack.Timeline
	if t.ActiveSeconds <= 0 then
		return 1
	end
	return math.clamp((elapsed - t.StartupSeconds) / t.ActiveSeconds, 0, 1)
end

--- Does the vertical span [centre - h/2, centre + h/2] of a delivery at
--- `oy` (with its own `height`) overlap the target's?
local function heightOverlaps(oy: number, height: number, target: any): boolean
	local halfT = target.Height / 2
	local halfD = height / 2
	return math.abs(oy - target.Y) <= halfT + halfD
end

--- SWEEP: is the target inside the yaw band swept between `prevProgress` and
--- `nowProgress`? Returns (hit, hitX, hitY, hitZ).
function HitDeliveryCore.sweepHit(
	delivery: any,
	ox: number,
	oy: number,
	oz: number,
	fx: number,
	fz: number,
	prevProgress: number,
	nowProgress: number,
	target: any
): (boolean, number, number, number)
	local dx, dz = target.X - ox, target.Z - oz
	local dist = math.sqrt(dx * dx + dz * dz)
	if dist > delivery.Reach + target.Radius then
		return false, 0, 0, 0
	end
	if not heightOverlaps(oy, delivery.Height or 4, target) then
		return false, 0, 0, 0
	end
	local contact = math.max(dist - target.Radius, 0)
	local hx = ox + (if dist > 1e-6 then dx / dist else 0) * contact
	local hz = oz + (if dist > 1e-6 then dz / dist else 0) * contact
	if dist <= target.Radius then
		-- The origin is inside the target: no direction to speak of.
		return true, hx, target.Y, hz
	end
	local rx, rz = -fz, fx
	local angle = math.atan2(dx * rx + dz * rz, dx * fx + dz * fz) / DEG
	local a0 = lerp(delivery.StartAngle, delivery.EndAngle, prevProgress)
	local a1 = lerp(delivery.StartAngle, delivery.EndAngle, nowProgress)
	local blade = (delivery.BladeWidthDegrees or 0) / 2
	local targetHalf = math.asin(math.min(1, target.Radius / dist)) / DEG
	local lo = math.min(a0, a1) - blade - targetHalf
	local hi = math.max(a0, a1) + blade + targetHalf
	if angle >= lo and angle <= hi then
		return true, hx, target.Y, hz
	end
	return false, 0, 0, 0
end

--- Squared-free distance from point (px, pz) to the segment (ax,az)-(bx,bz).
local function pointSegmentDistance(
	px: number,
	pz: number,
	ax: number,
	az: number,
	bx: number,
	bz: number
): number
	local abx, abz = bx - ax, bz - az
	local lengthSq = abx * abx + abz * abz
	local s = 0
	if lengthSq > 1e-9 then
		s = math.clamp(((px - ax) * abx + (pz - az) * abz) / lengthSq, 0, 1)
	end
	local cx, cz = ax + abx * s, az + abz * s
	local ex, ez = px - cx, pz - cz
	return math.sqrt(ex * ex + ez * ez)
end

--- THRUST: a capsule `TipLength` long ending at the advancing tip. Only the
--- tip hurts -- never the shaft behind it. Tested over the whole segment the
--- tip travelled this tick so a fast thrust cannot skip a target.
function HitDeliveryCore.thrustHit(
	delivery: any,
	ox: number,
	oy: number,
	oz: number,
	fx: number,
	fz: number,
	prevProgress: number,
	nowProgress: number,
	target: any
): (boolean, number, number, number)
	if not heightOverlaps(oy, delivery.Height or 4, target) then
		return false, 0, 0, 0
	end
	local tipA = delivery.Reach
		* lerp(delivery.TipStartFraction, delivery.TipEndFraction, prevProgress)
	local tipB = delivery.Reach
		* lerp(delivery.TipStartFraction, delivery.TipEndFraction, nowProgress)
	local far = math.max(tipA, tipB)
	local near = math.max(math.min(tipA, tipB) - delivery.TipLength, 0)
	local distance = pointSegmentDistance(
		target.X,
		target.Z,
		ox + fx * near,
		oz + fz * near,
		ox + fx * far,
		oz + fz * far
	)
	if distance <= delivery.Radius + target.Radius then
		-- The contact is where the tip's axis passes the target.
		local along = math.clamp((target.X - ox) * fx + (target.Z - oz) * fz, near, far)
		return true, ox + fx * along, target.Y, oz + fz * along
	end
	return false, 0, 0, 0
end

--- Where along a travelled segment does it first touch a target cylinder?
--- The segment runs from (x0,y0,z0) by (dx,dy,dz) (s in 0..1); `radius` is
--- the moving sphere's. Returns the fraction s, or nil. A segment that
--- starts inside the target reports 0.
function HitDeliveryCore.segmentTargetFraction(
	x0: number,
	y0: number,
	z0: number,
	dx: number,
	dy: number,
	dz: number,
	radius: number,
	target: any
): number?
	-- The segment is inside the cylinder where it is inside the circle (a
	-- horizontal interval) AND inside the height band (a vertical interval):
	-- the first touch is the start of their intersection.
	local reach = radius + target.Radius
	local px, pz = x0 - target.X, z0 - target.Z
	local a = dx * dx + dz * dz
	local c = px * px + pz * pz - reach * reach

	local h0, h1 -- horizontal interval, clipped to 0..1
	if a < 1e-9 then
		if c > 0 then
			return nil
		end
		h0, h1 = 0, 1
	else
		local b = 2 * (px * dx + pz * dz)
		local disc = b * b - 4 * a * c
		if disc < 0 then
			return nil
		end
		local root = math.sqrt(disc)
		local s0, s1 = (-b - root) / (2 * a), (-b + root) / (2 * a)
		if s1 < 0 or s0 > 1 then
			return nil
		end
		h0, h1 = math.max(s0, 0), math.min(s1, 1)
	end

	local halfY = target.Height / 2 + radius
	local lo, hi = target.Y - halfY, target.Y + halfY
	local v0, v1
	if math.abs(dy) < 1e-9 then
		if y0 < lo or y0 > hi then
			return nil
		end
		v0, v1 = 0, 1
	else
		local t0, t1 = (lo - y0) / dy, (hi - y0) / dy
		if t0 > t1 then
			t0, t1 = t1, t0
		end
		if t1 < 0 or t0 > 1 then
			return nil
		end
		v0, v1 = math.max(t0, 0), math.min(t1, 1)
	end

	local first = math.max(h0, v0)
	if first <= math.min(h1, v1) then
		return first
	end
	return nil
end

--- A new projectile. `dir` (dx, dy, dz) need not be unit.
function HitDeliveryCore.newProjectile(
	x: number,
	y: number,
	z: number,
	dx: number,
	dy: number,
	dz: number,
	delivery: any
): any
	local length = math.sqrt(dx * dx + dy * dy + dz * dz)
	if length < 1e-6 then
		dx, dy, dz, length = 0, 0, -1, 1
	end
	return {
		X = x,
		Y = y,
		Z = z,
		DX = dx / length,
		DY = dy / length,
		DZ = dz / length,
		Speed = delivery.Speed,
		Radius = delivery.Radius or 0.5,
		Age = 0,
		Lifetime = delivery.LifetimeSeconds,
		Pierce = delivery.Pierce == true,
	}
end

--- The segment a projectile travels in `dt` (clamped to its remaining
--- life). Returns (dx, dy, dz, usedDt, expiresAfter).
function HitDeliveryCore.projectileSegment(
	p: any,
	dt: number
): (number, number, number, number, boolean)
	local remaining = math.max(p.Lifetime - p.Age, 0)
	local used = math.min(dt, remaining)
	local distance = p.Speed * used
	return p.DX * distance, p.DY * distance, p.DZ * distance, used, used >= remaining
end

--- Moves the projectile to the END of `fraction` (0..1) of its segment and
--- advances its age. Returns the updated projectile.
function HitDeliveryCore.advanceProjectile(
	p: any,
	sx: number,
	sy: number,
	sz: number,
	used: number,
	fraction: number
): any
	local updated = table.clone(p)
	updated.X += sx * fraction
	updated.Y += sy * fraction
	updated.Z += sz * fraction
	updated.Age += used * fraction
	return updated
end

local function positive(v: any): boolean
	return type(v) == "number" and v > 0
end

--- Content check for one delivery. Returns a list of error strings.
function HitDeliveryCore.validate(delivery: any, label: string): { string }
	local errors: { string } = {}
	local function bad(message: string)
		table.insert(errors, `{label}: {message}`)
	end
	if type(delivery) ~= "table" then
		bad("Delivery must be a table")
		return errors
	end
	local kind = delivery.Kind
	if kind == "SWEEP" then
		if not positive(delivery.Reach) then
			bad("SWEEP needs Reach > 0")
		end
		if type(delivery.StartAngle) ~= "number" or type(delivery.EndAngle) ~= "number" then
			bad("SWEEP needs StartAngle and EndAngle")
		end
		if
			delivery.BladeWidthDegrees ~= nil
			and (type(delivery.BladeWidthDegrees) ~= "number" or delivery.BladeWidthDegrees < 0)
		then
			bad("SWEEP BladeWidthDegrees must be >= 0")
		end
	elseif kind == "THRUST" then
		if
			not positive(delivery.Reach)
			or not positive(delivery.Radius)
			or not positive(delivery.TipLength)
		then
			bad("THRUST needs Reach, Radius and TipLength > 0")
		end
		local s, e = delivery.TipStartFraction, delivery.TipEndFraction
		if type(s) ~= "number" or type(e) ~= "number" or s < 0 or e > 1 or e < s then
			bad("THRUST needs 0 <= TipStartFraction <= TipEndFraction <= 1")
		end
	elseif kind == "PROJECTILE" then
		if not positive(delivery.Speed) or not positive(delivery.LifetimeSeconds) then
			bad("PROJECTILE needs Speed and LifetimeSeconds > 0")
		end
		if delivery.Radius ~= nil and not positive(delivery.Radius) then
			bad("PROJECTILE Radius must be > 0")
		end
	else
		bad(`unknown Kind {tostring(kind)}`)
	end
	if delivery.Height ~= nil and not positive(delivery.Height) then
		bad("Height must be > 0")
	end
	local o = delivery.OriginOffset
	if
		o ~= nil
		and (
			type(o) ~= "table"
			or type(o.X) ~= "number"
			or type(o.Y) ~= "number"
			or type(o.Z) ~= "number"
		)
	then
		bad("OriginOffset must be { X, Y, Z }")
	end
	return errors
end

return HitDeliveryCore
