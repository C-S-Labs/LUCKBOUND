--!strict
--!native
-- The ground players stand on, built round them as they move: two unseen wedges for every triangle of the land nearby,
-- so feet meet exactly the surface that is drawn. No mesh is involved. One collision mesh for the whole land strays from
-- it by many studs, and cutting it small enough to be true took 30,000 meshes, more than Studio will load (2026-12-23).
-- The triangles come from ReplicatedStorage.WorldLand, one folder per tile, packed by tools/build_world.py.

local EncodingService = game:GetService("EncodingService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local WorldFloor = {}

local TILE, CELL = 1024, 64 -- studs across a land tile and a square of floor
local SPILL = 96 -- studs a tile's wandering border may reach into its neighbour
local REACH = 128 -- floor is kept this far round each place asked for
local THICK = 2 -- studs of solid under a triangle
local FORGET = 2600 -- a tile this far from everybody is dropped from memory

type Tile = {
	points: { Vector3 },
	faces: { number }, -- three point numbers each
	cells: { [number]: { number } }, -- square of floor -> the faces that touch it
}

local tiles: { [string]: Tile | false } = {}

local function cellKey(i: number, j: number): number
	return (i + 4096) * 8192 + j + 4096
end

local function parse(folder: Instance): Tile
	local parts = folder:GetChildren()
	table.sort(parts, function(a, b)
		return a.Name < b.Name
	end)
	local text = {}
	for _, part in parts do
		table.insert(text, (part :: StringValue).Value)
	end
	local data = EncodingService:Base64Decode(buffer.fromstring(table.concat(text)))
	local function vector(i: number): Vector3
		return Vector3.new(
			buffer.readf32(data, i),
			buffer.readf32(data, i + 4),
			buffer.readf32(data, i + 8)
		)
	end
	local base, step = vector(0) - vector(12), buffer.readf32(data, 24)
	local corners, count = buffer.readu32(data, 28), buffer.readu32(data, 32)
	local at = 36
	local points = table.create(corners)
	for i = 1, corners do
		points[i] = base
			+ Vector3.new(
					buffer.readu16(data, at),
					buffer.readu16(data, at + 2),
					buffer.readu16(data, at + 4)
				)
				* step
		at += 6
	end
	local faces, cells = table.create(count * 3), {}
	for i = 1, count do
		local a = buffer.readu16(data, at) + 1
		local b = buffer.readu16(data, at + 2) + 1
		local c = buffer.readu16(data, at + 4) + 1
		at += 6
		faces[i * 3 - 2], faces[i * 3 - 1], faces[i * 3] = a, b, c
		local pa, pb, pc = points[a], points[b], points[c]
		-- The skirts round a tile hang straight down and hold nobody up.
		if math.abs((pb - pa):Cross(pc - pa).Y) > 1e-3 then
			local low, high = pa:Min(pb):Min(pc), pa:Max(pb):Max(pc)
			for x = low.X // CELL, high.X // CELL do
				for z = low.Z // CELL, high.Z // CELL do
					local key = cellKey(x, z)
					cells[key] = cells[key] or {}
					table.insert(cells[key], i)
				end
			end
		end
	end
	return { points = points, faces = faces, cells = cells }
end

local function tileAt(i: number, j: number): Tile?
	local name = `{i}_{j}`
	if tiles[name] == nil then
		local land = ReplicatedStorage:FindFirstChild("WorldLand")
		local folder = land and land:FindFirstChild(name)
		tiles[name] = if folder then parse(folder) else false
	end
	return tiles[name] or nil
end

-- Every tile that may hold ground inside a square of floor.
local function eachTile(i: number, j: number, visit: (Tile, string) -> ())
	local x0, z0 = i * CELL, j * CELL
	for a = (x0 - SPILL) // TILE, (x0 + CELL + SPILL) // TILE do
		for b = (z0 - SPILL) // TILE, (z0 + CELL + SPILL) // TILE do
			local tile = tileAt(a, b)
			if tile then
				visit(tile, `{a}_{b}`)
			end
		end
	end
end

-- Height and upward direction of the land at a point, or nil over open sea.
function WorldFloor.height(x: number, z: number): (number?, Vector3?)
	local best: number?, normal: Vector3? = nil, nil
	local key = cellKey(x // CELL, z // CELL)
	eachTile(x // CELL, z // CELL, function(tile)
		for _, face in tile.cells[key] or {} do
			local a = tile.points[tile.faces[face * 3 - 2]]
			local b = tile.points[tile.faces[face * 3 - 1]]
			local c = tile.points[tile.faces[face * 3]]
			local area = (b.X - a.X) * (c.Z - a.Z) - (c.X - a.X) * (b.Z - a.Z)
			local u = ((x - a.X) * (c.Z - a.Z) - (c.X - a.X) * (z - a.Z)) / area
			local v = ((b.X - a.X) * (z - a.Z) - (x - a.X) * (b.Z - a.Z)) / area
			if u >= -1e-4 and v >= -1e-4 and u + v <= 1.0001 then
				local y = a.Y + u * (b.Y - a.Y) + v * (c.Y - a.Y)
				if not best or y > best then
					local up = (b - a):Cross(c - a).Unit
					best, normal = y, if up.Y < 0 then -up else up
				end
			end
		end
	end)
	return best, normal
end

-- A floor that follows the places given to update(). Its wedges go under parent and are used again and again.
function WorldFloor.follow(parent: Instance): (places: { Vector3 }) -> ()
	local spare: { WedgePart } = {}
	local standing: { [string]: { uses: number, wedges: { WedgePart } } } = {}
	local squares: { [number]: { string } } = {}
	local before = ""

	local function wedge(size: Vector3, frame: CFrame): WedgePart
		local part = table.remove(spare)
		if not part then
			part = Instance.new("WedgePart")
			part.Name = "Floor"
			part.Anchored, part.CanTouch, part.CastShadow = true, false, false
			part.Transparency = 1
		end
		part.Size, part.CFrame = size, frame
		part.Parent = parent
		return part
	end
	-- The upper sides of the two wedges are the face itself.
	local function raise(a: Vector3, b: Vector3, c: Vector3): { WedgePart }
		-- The longest side is the base, so both halves are right-angled.
		local ab, bc, ca = (b - a).Magnitude, (c - b).Magnitude, (a - c).Magnitude
		if ab >= bc and ab >= ca then
			a, b, c = c, a, b
		elseif ca >= bc then
			a, b, c = b, c, a
		end
		local across = (c - a):Cross(b - a)
		if across.Magnitude < 0.01 then
			return {}
		end
		local right = across.Unit
		local down = if right.Y > 0 then -right else right
		local back = (c - b).Unit
		local up = back:Cross(right)
		local made = {}
		for side, edge in { b, c } do
			local turn = if side == 1 then 1 else -1
			local size = Vector3.new(
				THICK,
				math.max(math.abs((edge - a):Dot(up)), 0.05),
				math.max(math.abs((edge - a):Dot(back)), 0.05)
			)
			local frame = CFrame.fromMatrix((a + edge) / 2, right * turn, up, back * turn)
			table.insert(made, wedge(size, frame + down * (THICK / 2)))
		end
		return made
	end

	return function(places: { Vector3 })
		local wanted: { [number]: { number } } = {}
		local where = {}
		for _, place in places do
			local x, z = place.X // CELL, place.Z // CELL
			table.insert(where, `{x},{z}`)
			for i = (place.X - REACH) // CELL, (place.X + REACH) // CELL do
				for j = (place.Z - REACH) // CELL, (place.Z + REACH) // CELL do
					wanted[cellKey(i, j)] = { i, j }
				end
			end
		end
		local now = table.concat(where, " ")
		if now == before then
			return
		end
		before = now
		for key, square in wanted do
			if not squares[key] then
				local names = {}
				eachTile(square[1], square[2], function(tile, tileName)
					for _, face in tile.cells[key] or {} do
						local name = `{tileName}_{face}`
						local entry = standing[name]
						if entry then
							entry.uses += 1
						else
							standing[name] = {
								uses = 1,
								wedges = raise(
									tile.points[tile.faces[face * 3 - 2]],
									tile.points[tile.faces[face * 3 - 1]],
									tile.points[tile.faces[face * 3]]
								),
							}
						end
						table.insert(names, name)
					end
				end)
				squares[key] = names
			end
		end
		for key, names in squares do
			if not wanted[key] then
				for _, name in names do
					local entry = standing[name]
					entry.uses -= 1
					if entry.uses == 0 then
						for _, part in entry.wedges do
							part.Parent = nil
							table.insert(spare, part)
						end
						standing[name] = nil
					end
				end
				squares[key] = nil
			end
		end
		for name in tiles do
			local i, j = string.match(name, "^(%-?%d+)_(%-?%d+)$")
			local middle = Vector3.new(
				(tonumber(i) :: number + 0.5) * TILE,
				0,
				(tonumber(j) :: number + 0.5) * TILE
			)
			local close = false
			for _, place in places do
				close = close or ((place - middle) * Vector3.new(1, 0, 1)).Magnitude < FORGET
			end
			if not close then
				tiles[name] = nil
			end
		end
	end
end

return WorldFloor
