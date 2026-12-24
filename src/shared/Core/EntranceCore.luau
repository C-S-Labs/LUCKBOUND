--!strict
-- Pure geometry for discoverable dungeon entrances. Build spec §7.12.
--
-- One PASSAGE is built twice from the same numbers: once on the continent and
-- once at the head of a generated dungeon. A player who walks round its first
-- bend is slid from one copy to the other at the SEAM. Because the copies share
-- a heading, the slide is a pure translation: sun, shadows, camera and velocity
-- are unchanged, so there is nothing to fade.
--
-- Local frame: the first bend is the origin, the dungeon lies toward -Z, and
-- +Y is up from the walk plane. World headings of the exit are always a quarter
-- turn (chunks only turn in quarters); the LEAD leg absorbs what is left of the
-- site's own facing.

local EntranceCore = {}

export type Point = { X: number, Z: number }
export type Block = {
	Kind: string,
	X: number,
	Y: number,
	Z: number,
	Yaw: number, -- radians, for CFrame.Angles(0, Yaw, 0)
	Pitch: number, -- then CFrame.Angles(Pitch, 0, 0); 0 but for a stair flight
	SX: number,
	SY: number,
	SZ: number,
	Solid: boolean,
}

local function norm(degrees: number): number
	return ((degrees % 360) + 360) % 360
end

--- Rotates a local offset by a layout quarter turn (clockwise from above, the
--- same convention as ChunkCore).
function EntranceCore.rotate(x: number, z: number, quarter: number): (number, number)
	if quarter == 0 then
		return x, z
	elseif quarter == 90 then
		return -z, x
	elseif quarter == 180 then
		return -x, -z
	end
	return z, -x
end

--- Splits a site's facing (radians, CFrame.Angles convention) into the nearest
--- quarter turn in LAYOUT degrees and the leftover radians the lead leg takes.
function EntranceCore.heading(yaw: number): (number, number)
	local quarters = math.floor(yaw / (math.pi / 2) + 0.5)
	return norm(-quarters * 90), yaw - quarters * (math.pi / 2)
end

local function direction(a: Point, b: Point): (number, number, number)
	local dx, dz = b.X - a.X, b.Z - a.Z
	local length = math.sqrt(dx * dx + dz * dz)
	return dx / length, dz / length, length
end

--- How far a catalogue entry's passage climbs (positive) or drops.
function EntranceCore.riseFor(entry: any, cfg: any): number
	if entry.Family ~= "STAIR" then
		return 0
	end
	return if entry.Climb == "UP" then cfg.StairRise else -cfg.StairRise
end

--- The passage for one site facing. `cfg` is GameConfig.WorldEntrance.
--- `Rise` puts a flight of stairs in the cross leg, so the seam is halfway up
--- it; `ExitWidth` matches the kit's own opening. Both are optional.
function EntranceCore.passage(
	yaw: number,
	cfg: any,
	options: { Rise: number?, ExitWidth: number? }?
): any
	local quarter, residual = EntranceCore.heading(yaw)
	local rise = if options and options.Rise then options.Rise else 0
	local exitWidth = if options and options.ExitWidth then options.ExitWidth else cfg.ExitWidth
	-- Floor height at each centre point: level, one flight, level.
	local level = { 0, 0, rise, rise, rise }
	-- Every wall reaches the same top, so none is lower than a camera on the
	-- high side and the plan view still decides every sightline.
	local top = math.max(0, rise) + cfg.WallHeight - cfg.FloorThickness
	-- Bend toward the side that makes the first turn 90 degrees or MORE. A
	-- shallower turn would open a sightline from the seam to the outside.
	local side = if residual < 0 then -1 else 1
	local contact = {
		X = math.sin(residual) * cfg.LeadStuds,
		Z = math.cos(residual) * cfg.LeadStuds,
	}
	local centre: { Point } = {
		contact,
		{ X = 0, Z = 0 },
		{ X = side * cfg.CrossStuds, Z = 0 },
		{ X = side * cfg.CrossStuds, Z = -cfg.FlareStuds },
		{ X = side * cfg.CrossStuds, Z = -cfg.ExitStuds },
	}
	local half = {
		cfg.MouthWidth / 2,
		cfg.PathWidth / 2,
		cfg.PathWidth / 2,
		cfg.PathWidth / 2,
		exitWidth / 2,
	}

	-- Mitred edges. Side -1 is the walker's left, +1 the walker's right.
	local edges: { [number]: { Point } } = { [-1] = {}, [1] = {} }
	local turns: { number } = {}
	for i, point in centre do
		local ax, az, bx, bz
		if i > 1 then
			ax, az = direction(centre[i - 1], point)
		end
		if i < #centre then
			bx, bz = direction(point, centre[i + 1])
		end
		ax, az = ax or bx, az or bz
		bx, bz = bx or ax, bz or az
		-- positive when the walker turns right (seen from above, Z down)
		turns[i] = math.atan2(ax * bz - az * bx, ax * bx + az * bz)
		local mx, mz = ax + bx, az + bz
		local length = math.sqrt(mx * mx + mz * mz)
		mx, mz = mx / length, mz / length
		local reach = half[i] / math.cos(turns[i] / 2)
		for _, hand in { -1, 1 } do
			edges[hand][i] = { X = point.X - mz * reach * hand, Z = point.Z + mx * reach * hand }
		end
	end

	local blocks: { Block } = {}
	local walls: { { A: Point, B: Point } } = {}
	local minX, maxX, minZ, maxZ = math.huge, -math.huge, math.huge, -math.huge
	local thick = cfg.WallThickness

	local function box(kind, x, y, z, turn, sx, sy, sz, solid, pitch: number?)
		table.insert(blocks, {
			Kind = kind,
			X = x,
			Y = y,
			Z = z,
			Yaw = turn,
			Pitch = pitch or 0,
			SX = sx,
			SY = sy,
			SZ = sz,
			Solid = solid,
		})
	end

	for _, hand in { -1, 1 } do
		local line = edges[hand]
		for i = 1, #line - 1 do
			local a, b = line[i], line[i + 1]
			local dx, dz, length = direction(a, b)
			table.insert(walls, { A = a, B = b })
			-- Only OUTER corners are extended: lengthening an inner one would
			-- push rock into the path.
			local function extension(index: number): number
				local turn = turns[index] * hand
				return if turn < -0.01 then thick * math.tan(-turn / 2) else 0
			end
			local before, after = extension(i), extension(i + 1)
			local along = (length + after - before) / 2
			local ox, oz = -dz * hand, dx * hand -- outward
			local turn = math.atan2(-dx, -dz)
			local base = math.min(level[i], level[i + 1]) - cfg.FloorThickness
			box(
				"WALL",
				a.X + dx * along + ox * thick / 2,
				(base + top) / 2,
				a.Z + dz * along + oz * thick / 2,
				turn,
				thick,
				top - base,
				length + before + after,
				true
			)
			if level[i] == level[i + 1] then
				box(
					"EDGE",
					a.X + dx * length / 2 - ox * cfg.EdgeWidth / 2,
					level[i] + cfg.EdgeRise / 2,
					a.Z + dz * length / 2 - oz * cfg.EdgeWidth / 2,
					turn,
					cfg.EdgeWidth,
					cfg.EdgeRise,
					length,
					false
				)
			end
		end
		for _, point in line do
			minX, maxX = math.min(minX, point.X), math.max(maxX, point.X)
			minZ, maxZ = math.min(minZ, point.Z), math.max(maxZ, point.Z)
		end
	end

	for i = 1, #centre - 1 do
		local a, b = centre[i], centre[i + 1]
		local dx, dz, length = direction(a, b)
		if level[i] == level[i + 1] then
			box(
				"TREAD",
				a.X + dx * length / 2,
				level[i] + 0.03 + i * 0.01, -- stacked a hair apart so corners do not z-fight
				a.Z + dz * length / 2,
				math.atan2(-dx, -dz),
				cfg.TreadWidth,
				0.1,
				length + cfg.TreadWidth * 0.8,
				false
			)
		end
		-- The outcrop inside each bend is what hides the world behind it.
		if i > 1 and math.abs(turns[i]) > 0.5 then
			local hand = if turns[i] > 0 then 1 else -1
			local corner = edges[hand][i]
			local ox, oz, _ = direction(a, corner)
			local span = cfg.OutcropStuds / 2
			local depth = span / math.tan((math.pi - math.abs(turns[i])) / 2) + span
			local base = level[i] - cfg.FloorThickness
			local peak = top + cfg.OutcropHeight - cfg.WallHeight
			box(
				"OUTCROP",
				corner.X + ox * depth,
				(base + peak) / 2,
				corner.Z + oz * depth,
				math.atan2(-ox, -oz),
				cfg.OutcropStuds,
				peak - base,
				cfg.OutcropStuds,
				true
			)
		end
	end

	-- ONE floor under the whole passage, so the join has one collision surface.
	-- It stops flush at both mouths and runs under the walls everywhere else.
	minX -= thick
	maxX += thick
	local cosine, tangent = math.cos(residual), math.abs(math.tan(residual))
	-- The flight starts clear of the lead leg, however sharply that comes in.
	local flight = {
		From = cfg.MouthWidth / 2 / cosine + cfg.PathWidth / 2 * tangent,
		To = cfg.CrossStuds - cfg.PathWidth / 2,
	}
	if rise == 0 then
		box(
			"FLOOR",
			(minX + maxX) / 2,
			-cfg.FloorThickness / 2,
			(minZ + maxZ) / 2,
			0,
			maxX - minX,
			cfg.FloorThickness,
			maxZ - minZ,
			true
		)
	else
		-- Stairs: level floors at each end and ONE ramp between them. The seam is
		-- on the ramp, so it too is crossed on a single surface.
		local function slab(x0, x1, z0, z1, y)
			box(
				"FLOOR",
				side * (x0 + x1) / 2,
				y - cfg.FloorThickness / 2,
				(z0 + z1) / 2,
				0,
				x1 - x0,
				cfg.FloorThickness,
				z1 - z0,
				true
			)
		end
		local half2, cross = cfg.PathWidth / 2, cfg.CrossStuds
		box(
			"FLOOR",
			contact.X / 2,
			-cfg.FloorThickness / 2,
			contact.Z / 2,
			residual,
			cfg.MouthWidth,
			cfg.FloorThickness,
			cfg.LeadStuds,
			true
		)
		slab(-(half2 / cosine + half2 * tangent), flight.From, -half2, half2, 0)
		slab(cross - half2, cross + half2, -cfg.FlareStuds, half2, rise)
		slab(cross - exitWidth / 2, cross + exitWidth / 2, -cfg.ExitStuds, -cfg.FlareStuds, rise)

		local run = flight.To - flight.From
		local pitch = math.atan2(rise, run)
		local turn = math.atan2(-side, 0)
		box(
			"RAMP",
			side * ((flight.From + flight.To) / 2 + math.sin(pitch) * cfg.FloorThickness / 2),
			rise / 2 - math.cos(pitch) * cfg.FloorThickness / 2,
			0,
			turn,
			cfg.PathWidth,
			cfg.FloorThickness,
			math.sqrt(run * run + rise * rise),
			true,
			pitch
		)
		-- Steps are looks only. Feet follow the ramp through their middles.
		local count = math.max(1, math.floor(math.abs(rise) / cfg.StepRise + 0.5))
		for step = 1, count do
			local k = (step - 0.5) / count
			box(
				"STEP",
				side * (flight.From + run * k),
				rise * k - cfg.FloorThickness / 2,
				0,
				turn,
				cfg.PathWidth,
				cfg.FloorThickness,
				run / count,
				false
			)
		end
	end

	return {
		Quarter = quarter,
		Residual = residual,
		Side = side,
		Rise = rise,
		Top = top,
		Flight = flight,
		ExitWidth = exitWidth,
		Level = level,
		Centre = centre,
		Edges = edges,
		Walls = walls,
		Blocks = blocks,
		Contact = contact,
		Exit = centre[#centre],
		Bounds = { MinX = minX, MaxX = maxX, MinZ = minZ, MaxZ = maxZ },
	}
end

--- Floor height at a local point, studs above the mouth. Beyond the corridor
--- it is the height of the part of the passage alongside.
function EntranceCore.height(passage: any, x: number, z: number, cfg: any): number
	if passage.Rise == 0 or z > cfg.PathWidth / 2 then
		return 0
	end
	local along = x * passage.Side
	local last = passage.Flight.To
	if z < -cfg.PathWidth / 2 then
		last = math.min(last, cfg.CrossStuds - passage.ExitWidth / 2)
	end
	local k = (along - passage.Flight.From) / (last - passage.Flight.From)
	return passage.Rise * math.clamp(k, 0, 1)
end

--- Local passage point -> offset from the passage's world origin.
function EntranceCore.toWorld(passage: any, x: number, z: number): (number, number)
	return EntranceCore.rotate(x, z, passage.Quarter)
end

--- Offset from the passage's world origin -> local passage point.
function EntranceCore.toLocal(passage: any, x: number, z: number): (number, number)
	return EntranceCore.rotate(x, z, norm(-passage.Quarter))
end

--- Where a local point sits against the seam: studs past it (toward the
--- dungeon is positive), and whether it is inside the cross leg at all.
function EntranceCore.seam(
	passage: any,
	x: number,
	y: number,
	z: number,
	cfg: any
): (number, boolean)
	local along = x * passage.Side - cfg.CrossStuds / 2
	local above = y - EntranceCore.height(passage, x, z, cfg)
	local inside = math.abs(along) <= cfg.SeamReach
		and math.abs(z) <= cfg.PathWidth / 2 + 2
		and above > -8
		and above < cfg.WallHeight
	return along, inside
end

--- "ENTER", "LEAVE" or nil for a walker at a local point. The dead band
--- between the two stops someone standing on the seam from flickering.
function EntranceCore.crossing(
	passage: any,
	inDungeon: boolean,
	x: number,
	y: number,
	z: number,
	cfg: any
): string?
	local along, inside = EntranceCore.seam(passage, x, y, z, cfg)
	if not inside then
		return nil
	end
	if not inDungeon and along > cfg.SeamDeadBand then
		return "ENTER"
	elseif inDungeon and along < -cfg.SeamDeadBand then
		return "LEAVE"
	end
	return nil
end

local function crosses(p: Point, q: Point, a: Point, b: Point): boolean
	local function cross(o: Point, u: Point, v: Point): number
		return (u.X - o.X) * (v.Z - o.Z) - (u.Z - o.Z) * (v.X - o.X)
	end
	return cross(p, q, a) * cross(p, q, b) < 0 and cross(a, b, p) * cross(a, b, q) < 0
end

--- Sightlines from anywhere the camera can sit during a slide to either mouth.
--- Returns how many are open; a passage may only ship at 0. The walls are far
--- taller than CameraReach, so the plan view decides it, and a camera that could
--- see over them counts as open.
function EntranceCore.openSightlines(passage: any, cfg: any): number
	local open = 0
	local mouths = {
		{ passage.Edges[-1][1], passage.Edges[1][1] },
		{ passage.Edges[-1][#passage.Centre], passage.Edges[1][#passage.Centre] },
	}
	local reach = cfg.CameraReach + cfg.SeamDeadBand
	for s = -10, 10 do
		for w = -4, 4 do
			local eye = {
				X = passage.Side * (cfg.CrossStuds / 2 + reach * s / 10),
				Z = (cfg.PathWidth / 2 - 0.5) * w / 4,
			}
			if EntranceCore.height(passage, eye.X, eye.Z, cfg) + reach > passage.Top then
				open += 1
			end
			for _, mouth in mouths do
				for t = 0, 10 do
					-- a hair inside the edge, so a ray never grazes a wall end
					local k = 0.02 + 0.96 * t / 10
					local target = {
						X = mouth[1].X + (mouth[2].X - mouth[1].X) * k,
						Z = mouth[1].Z + (mouth[2].Z - mouth[1].Z) * k,
					}
					local blocked = false
					for _, wall in passage.Walls do
						if crosses(eye, target, wall.A, wall.B) then
							blocked = true
							break
						end
					end
					if not blocked then
						open += 1
					end
				end
			end
		end
	end
	return open
end

--- Re-homes a generated layout onto a passage. The passage IS the first fixed
--- landing, so the ENTRY piece is dropped and the piece after it meets the
--- passage's exit, turned to the passage's heading. Seeds pick the same map
--- they always did; only its position and heading change. Returns a new layout
--- in offsets from the passage origin, or nil plus a reason.
function EntranceCore.rebase(
	layout: any,
	chunks: { [string]: any },
	passage: any,
	worldSocket: (any, any, any) -> any
): (any?, string?)
	local entry
	for _, placed in layout.Chunks do
		if placed.Role == "ENTRY" then
			entry = placed
		end
	end
	if not entry then
		return nil, "layout has no ENTRY piece"
	end
	local definition = chunks[entry.ChunkId]
	if #definition.Sockets ~= 1 then
		return nil,
			`{entry.ChunkId} has {#definition.Sockets} mouths; the passage can replace only one`
	end
	local mouth = worldSocket(entry, definition, definition.Sockets[1])
	local turn = norm(passage.Quarter - mouth.Facing)
	local exitX, exitZ = EntranceCore.toWorld(passage, passage.Exit.X, passage.Exit.Z)

	local rebased = table.clone(layout)
	rebased.Chunks = {}
	for _, placed in layout.Chunks do
		if placed ~= entry then
			local row = table.clone(placed)
			local x, z = EntranceCore.rotate(placed.X - mouth.X, placed.Z - mouth.Z, turn)
			row.X, row.Y, row.Z = x + exitX, placed.Y - mouth.Y + passage.Rise, z + exitZ
			row.Yaw = norm(placed.Yaw + turn)
			table.insert(rebased.Chunks, row)
		end
	end
	return rebased, nil
end

--- How far a local point is outside the walked corridor: 0 on the path, else
--- studs to the nearest wall line.
function EntranceCore.outside(passage: any, x: number, z: number): number
	local nearest = math.huge
	for _, wall in passage.Walls do
		local dx, dz = wall.B.X - wall.A.X, wall.B.Z - wall.A.Z
		local k = ((x - wall.A.X) * dx + (z - wall.A.Z) * dz) / (dx * dx + dz * dz)
		k = math.clamp(k, 0, 1)
		local ox, oz = x - wall.A.X - dx * k, z - wall.A.Z - dz * k
		nearest = math.min(nearest, math.sqrt(ox * ox + oz * oz))
	end
	-- Even-odd test on the corridor outline: down one edge, back up the other.
	local outline = {}
	for _, point in passage.Edges[-1] do
		table.insert(outline, point)
	end
	for i = #passage.Edges[1], 1, -1 do
		table.insert(outline, passage.Edges[1][i])
	end
	local within = false
	for i, q in outline do
		local r = outline[i % #outline + 1]
		if (q.Z > z) ~= (r.Z > z) and x < (r.X - q.X) * (z - q.Z) / (r.Z - q.Z) + q.X then
			within = not within
		end
	end
	return if within then 0 else nearest
end

--- Ground height for the surface copy: a rocky shoulder that rises out of the
--- existing terrain, hugs the passage walls and fades back out. `natural` and
--- the result are studs above the passage's walk plane.
function EntranceCore.ground(passage: any, x: number, z: number, natural: number, cfg: any): number
	local away = EntranceCore.outside(passage, x, z)
	if away < cfg.WallThickness - 1 then
		-- Under the slab. The walls stand on it and hide this edge.
		local floor = EntranceCore.height(passage, x, z, cfg)
		return math.min(natural, floor - cfg.FloorThickness - 1)
	end
	local fade = 1 - math.min(1, away / cfg.ShoulderStuds)
	-- No shoulder in front of the mouth: the trail has to reach it.
	local length = cfg.LeadStuds
	local along = (x * passage.Contact.X + z * passage.Contact.Z) / length - length
	local across = math.abs(x * passage.Contact.Z - z * passage.Contact.X) / length
	if along > -4 then
		fade *= math.clamp((across - cfg.MouthWidth / 2 - 4) / 40, 0, 1)
	end
	local smooth = fade * fade * (3 - 2 * fade)
	local shoulder = cfg.ShoulderHeight + math.max(0, passage.Rise)
	return natural + math.max(0, shoulder - natural) * smooth
end

--- Content check for the dungeon catalogue against the surveyed sites.
function EntranceCore.validate(
	entrances: { [string]: any },
	sites: { [string]: any }
): (boolean, { string })
	local errors = {}
	for id, entry in entrances do
		if #entry.Candidates == 0 then
			table.insert(errors, `{id} has no candidate sites`)
		end
		for _, field in { "Approach", "SharedView", "Occlusion", "FirstLanding" } do
			if type(entry[field]) ~= "string" or entry[field] == "" then
				table.insert(errors, `{id} is missing {field}`)
			end
		end
		if (entry.Family == "STAIR") ~= (entry.Climb == "UP" or entry.Climb == "DOWN") then
			table.insert(errors, `{id} must say UP or DOWN exactly when it is a STAIR`)
		end
		for _, siteId in entry.Candidates do
			local site = sites[siteId]
			if not site then
				table.insert(errors, `{id} names unknown site {siteId}`)
			elseif (entry.Access == "ASTRAL_REALM") ~= (site.Scene == "ASTRAL_REALM") then
				table.insert(
					errors,
					`{id} is reached from {entry.Access} but {siteId} is not there`
				)
			end
		end
	end
	return #errors == 0, errors
end

return EntranceCore
