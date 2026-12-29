--!strict
-- The pure half of a world's ambient scenery (CHUNK_AUTHORING.md convention
-- 6): which props a device draws, and how each kind of prop moves. The
-- client's PropController turns this into MeshParts and CFrames.
--
-- PURE: no Roblox types, so the motion is testable headlessly.
--
-- THE RULES EVERY MOTION KEEPS:
--   * Nothing ever changes size. A prop's Size is set once, at placement.
--   * Bobbing is along true vertical and spinning is about true vertical,
--     whatever the prop's own tilt -- a tilted crystal must not wander.
--   * Tilting (rock, roll) is about the prop's OWN axes, so a ring rolls in
--     its own plane and a skiff rocks along its keel.
--   * Every motion is small, slow and periodic: scenery, not spectacle.
--     Strike, Grind and Slam are the exception: Wayhaven's great works, which
--     stand still and then all move at once, hard (owner, 2026-12-28: motion
--     must be "purposeful and carry impact").

local PropCore = {}

-- Every animation class a placement may name. Kept here, not in content,
-- because each is behaviour -- adding one means writing its motion below.
PropCore.ANIMS = {
	Static = true, -- never moves
	Float = true, -- a slow bob up and down (beacons, a drifting lintel)
	Hover = true, -- a gentle bob while turning slowly about vertical (crystals, tomes)
	Spin = true, -- turns slowly about vertical, nothing else (rings round a keel)
	Roll = true, -- turns slowly in its own plane, about its own Z (hoops over a path)
	Moored = true, -- a boat at a dock: a small bob and a slight rock along its keel
	Tumble = true, -- debris adrift: a bob, a mild rock, a slow turn
	Bird = true, -- the flock circles its piece's centre, nose along the path
	-- A glider that roams the WHOLE map (Ethereal Scape's skyrays, owner
	-- 2026-09-27): it circles the generated map's centre above every crown,
	-- its radius breathing in and out so its path sweeps across every chunk.
	Glide = true,
	-- A bird's wing: rides on the Bird row it names (Attach) and flaps about
	-- its Hinge. Never on its own.
	Wing = true,
	-- Banners and hanging cloth: a slight rock in the wind about its centre.
	Sway = true,
	Foliage = true, -- crown wind about its trunk attachment
	Drift = true, -- bounded, independently phased cloud wander
	-- The city's works. All of them keep ONE beat, so they ignore phase.
	Strike = true, -- a wheel that turns one notch per beat, about its own Z
	Grind = true, -- the same about vertical
	Slam = true, -- a hammer: hauled up slowly, let fall on the beat
	-- Light classes: they do not MOVE. Named so a later light pass can find
	-- them -- a brazier or lamp (Flicker), aether (Pulse), an alarm (Strobe).
	Pulse = true,
	Flicker = true,
	Strobe = true,
}

--- Whether a placement of this detail tier is drawn at this quality scale
--- (0..1, AmbienceCore.qualityScale). Tier 1 is always drawn.
function PropCore.tierShown(tier: number, scale: number, cfg: any): boolean
	local need = cfg.TierMinQuality[tier]
	return need ~= nil and scale >= need
end

--- A stable 0..1 number per placement, so every prop moves out of step with
--- its neighbours and the same prop moves the same way on every device.
function PropCore.phase(index: number): number
	local x = math.sin(index * 12.9898) * 43758.5453
	return x - math.floor(x)
end

--- How many notches a wheel has turned at time t. It stands still, draws back
--- a little, then jumps a whole notch, overshoots and rings out.
local function notches(t: number, c: any): number
	local beat = math.floor(t / c.Period)
	local since = t - beat * c.Period
	if since < c.Fall then
		return beat - 1 - c.Back + (1 + c.Back) * (since / c.Fall) ^ 3
	end
	local drawn = math.clamp((since - c.Period + c.Draw) / c.Draw, 0, 1)
	local rung = since - c.Fall
	local ring = c.Ring * math.exp(-c.RingFade * rung) * math.sin(math.pi * 2 * rung / c.RingPeriod)
	return beat + ring - c.Back * drawn * drawn * (3 - 2 * drawn)
end

--- A hammer's height over what it strikes: never below 0, and 0 on the beat.
local function hauled(t: number, c: any): number
	local since = t % c.Period
	if since < c.Fall then
		return c.Height * (1 - (since / c.Fall) ^ 2)
	end
	local up = math.clamp((since - c.Rest) / (c.Period - c.Rest - c.Hang), 0, 1)
	return c.Height * up * up * (3 - 2 * up)
end

--- How a prop is displaced at time t, as the controller composes it:
---
---   layout * [orbit about the piece's vertical axis]
---          * translate(P + (0, lift, 0))
---          * turnAbout(vertical, turn) * R * Angles(tiltX, 0, tiltZ)
---
--- A Wing row instead rides on its bird's pose (see PropCore.wingAngle).
---
--- lift is studs; every angle is radians. `orbit` is only non-zero for
--- birds, whose own rotation R is replaced by `heading`/`bank` (see
--- PropCore.birdHeading). There is deliberately no scale term.
function PropCore.motion(anim: string, t: number, phase: number, cfg: any, radius: number?)
	local m = {
		lift = 0,
		turn = 0,
		tiltX = 0,
		tiltZ = 0,
		orbit = 0,
		bank = 0,
		flap = 0,
		reach = 0,
		driftX = 0,
		driftZ = 0,
		orbitRate = 0,
		reachRate = 0,
	}
	local tau = math.pi * 2
	local c = cfg[anim]
	if anim == "Static" or c == nil then
		return m
	end
	local offset = phase * tau
	if
		anim == "Float"
		or anim == "Hover"
		or anim == "Tumble"
		or anim == "Moored"
		or anim == "Bird"
		or anim == "Glide"
	then
		m.lift = (c.Amplitude or c.Bob) * math.sin(tau * t / c.Period + offset)
	end
	if anim == "Hover" then
		m.turn = tau * t / c.SpinPeriod + offset
	elseif anim == "Spin" then
		m.turn = tau * t / c.Period + offset
	elseif anim == "Roll" then
		m.tiltZ = tau * t / c.Period + offset
	elseif anim == "Strike" then
		m.tiltZ = notches(t, c) * c.Step
	elseif anim == "Grind" then
		m.turn = notches(t, c) * c.Step
	elseif anim == "Slam" then
		m.lift = hauled(t, c)
	elseif anim == "Moored" then
		m.tiltX = c.Rock * math.sin(tau * t / (c.Period * 1.4) + offset)
		m.tiltZ = c.Rock * 0.4 * math.sin(tau * t / (c.Period * 1.9) + offset * 2)
	elseif anim == "Tumble" then
		m.tiltX = c.Rock * math.sin(tau * t / (c.Period * 1.3) + offset)
		m.tiltZ = c.Rock * math.cos(tau * t / (c.Period * 0.9) + offset * 2)
		m.turn = tau * t / (c.Period * 4) + offset
	elseif anim == "Bird" then
		-- Every bird flies at the SAME travel speed (studs/s), so its turn rate
		-- is Speed / radius: inner birds no longer crawl (owner, 2026-09-24).
		-- Birds sit on concentric circles, which never cross; the generator
		-- proves that birds on near circles are separated in height
		-- (bird_flock_clear), so differing turn rates can never bring two
		-- together. Without a radius (tests, rest pose) it falls back to Period.
		if radius and radius > 1 and c.Speed then
			m.orbit = t * c.Speed / radius
		else
			m.orbit = tau * t / c.Period
		end
		m.bank = c.Bank
	elseif anim == "Glide" then
		-- Same constant travel speed as a bird, but round the MAP's centre;
		-- `reach` (a fraction of the map's radius) swings the circle in and
		-- out so one glider crosses the inner and outer chunks alike instead
		-- of tracing one ring. Each glider breathes out of step (phase).
		if radius and radius > 1 and c.Speed then
			m.orbit = t * c.Speed / radius
		else
			m.orbit = tau * t / c.Period
		end
		m.reach = c.Reach * math.sin(tau * t / c.ReachPeriod + offset)
		m.reachRate = c.Reach * tau / c.ReachPeriod * math.cos(tau * t / c.ReachPeriod + offset)
		m.orbitRate = if radius and radius > 1 and c.Speed then c.Speed / radius else tau / c.Period
		m.bank = c.Bank
	elseif anim == "Drift" then
		m.lift = c.Amplitude * math.sin(tau * t / c.Period + offset)
		m.driftX = c.Reach * math.sin(tau * t / (c.Period * (1 + phase)) + offset)
		m.driftZ = c.Reach * math.cos(tau * t / (c.Period * (1.4 + phase)) + offset * 2)
	elseif anim == "Foliage" then
		-- Integrated varying pace: smooth acceleration, no abrupt phase jumps.
		local pace = tau * t / (c.Period * (0.8 + phase * 0.4)) + offset
		pace += 0.35 * math.sin(tau * t / (c.Period * 4) + offset)
		local strength = 0.75 + phase * 0.5
		local gust = c.GustAngle
			* math.sin(tau * t / (c.GustPeriod * (0.9 + phase * 0.3)) + offset * 3)
		m.tiltX = c.Angle * strength * math.sin(pace) + gust
		m.tiltZ = c.Angle * strength * 0.6 * math.sin(pace / 1.7 + offset)
	elseif anim == "Sway" then
		m.tiltX = c.Angle * math.sin(tau * t / c.Period + offset)
		m.tiltZ = c.Angle * 0.6 * math.sin(tau * t / (c.Period * 1.7) + offset * 2)
	elseif anim == "Wing" then
		-- Up and down about the hinge. The controller passes the BODY's phase,
		-- so a bird's two wings beat together, and mirrors it per side.
		m.flap = c.Amplitude * math.sin(tau * t / c.Period + offset)
	end
	return m
end

--- The yaw (radians, CFrame.Angles convention about vertical) that points a
--- bird's nose -- its own +X -- along its circle, for a bird at (x, z) in its
--- piece's layout frame circling the vertical axis through the origin with
--- a growing orbit angle. Added to the orbit angle itself at draw time.
function PropCore.birdHeading(x: number, z: number): number
	-- d/dθ of Ry(θ)·(x, 0, z) at θ = 0 is (z, 0, -x); Ry(h)·(1, 0, 0) is
	-- (cos h, 0, -sin h). Equal when cos h = z/r and sin h = x/r.
	return math.atan2(x, z)
end

--- The angle to turn a wing about its hinge (radians, about the bird's own
--- X, its nose axis) for a flap value and the wing's side. A wing on the -Z
--- side rises for a positive turn about X; one on +Z for a negative one --
--- so this makes both rise together.
function PropCore.wingAngle(flap: number, wingZ: number): number
	return if wingZ < 0 then flap else -flap
end

--- Heading along the actual tangent, including radial travel (pre-orbit frame).
function PropCore.glideHeading(
	x: number,
	z: number,
	radius: number,
	radialSpeed: number,
	orbitRate: number
): number
	local length = math.sqrt(x * x + z * z)
	if length < 1 then
		return 0
	end
	local ux, uz = x / length, z / length
	local vx = ux * radialSpeed + uz * radius * orbitRate
	local vz = uz * radialSpeed - ux * radius * orbitRate
	return math.atan2(-vz, vx)
end

return PropCore
