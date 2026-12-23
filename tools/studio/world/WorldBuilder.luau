--!strict
--!native
-- Turns the surveyed continent into Roblox terrain, once, in Studio's edit mode. Not part of the live game.
--
--     require(game.ServerStorage.WorldBuilder).run()
--
-- 16,384 studs square on a 32-stud height grid, sea level at Y = 0. Every biome has its own tinted material slots, so
-- the borders are painted rather than special-cased. Roads are cut into the ground; bridges, docks and tree cover are
-- simple parts standing in for art.

local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local WorldSites = require(game:GetService("ReplicatedStorage").Luckbound.Content.WorldSites) :: any

local WorldBuilder = {}

local GRID, CELL, HALF = 513, 32, 8192
local VOXEL, TILE = 4, 128
local COLUMNS = TILE / VOXEL
local THICK = 64 -- solid ground kept under every surface: thinner terrain can vanish when streamed
local DEEPEST = -160 -- open sea floor; the study's own is far below anything a player sees
local HORIZON = 4096 -- plain sea past the surveyed square, so no edge shows from shore
local BAND = 38 -- height of one rock ledge, and of one colour layer in a cliff
local BLEND = 56 -- how raggedly biome borders wander, studs

local function rgb(hex: number): Color3
	return Color3.fromRGB(
		bit32.rshift(hex, 16),
		bit32.band(bit32.rshift(hex, 8), 255),
		bit32.band(hex, 255)
	)
end

-- Slots 23 to 63 are free for custom materials. Per biome: open ground, its second tone, and two rock bands.
local M = Enum.Material
local BIOMES = {
	{
		{ M.Grass, 0x8EB356 },
		{ M.LeafyGrass, 0x84AA50 },
		{ M.Rock, 0x8D877A },
		{ M.Slate, 0x6F6A62 },
	}, -- Verdant Valley
	{
		{ M.Grass, 0x94B7A3 },
		{ M.LeafyGrass, 0x9DBEAC },
		{ M.Limestone, 0x928DA2 },
		{ M.Slate, 0x77718C },
	}, -- Ethereal Scape
	{
		{ M.Snow, 0xDCE9F0 },
		{ M.Glacier, 0xB9D8E8 },
		{ M.Slate, 0x74809A },
		{ M.Glacier, 0x9DB9CE },
	}, -- Frostveil
	{
		{ M.Grass, 0x809865 },
		{ M.LeafyGrass, 0x778F5E },
		{ M.Slate, 0x6A7180 },
		{ M.Rock, 0x868A8E },
	}, -- Stormreach
	{
		{ M.Ground, 0x814737 },
		{ M.Basalt, 0x74423A },
		{ M.Basalt, 0x5A5055 },
		{ M.Slate, 0x7A5A52 },
	}, -- Emberfall
	{
		{ M.Sand, 0xC48A46 },
		{ M.Sand, 0xCD9652 },
		{ M.Sandstone, 0xA8683E },
		{ M.Sandstone, 0xC98F5C },
	}, -- Sunscar
	{
		{ M.Grass, 0x7DAF68 },
		{ M.LeafyGrass, 0x75A763 },
		{ M.Limestone, 0x9FA08C },
		{ M.Slate, 0x74796E },
	}, -- Azure Coast
	{
		{ M.Grass, 0x497C58 },
		{ M.LeafyGrass, 0x527F58 },
		{ M.Slate, 0x586860 },
		{ M.Rock, 0x475048 },
	}, -- Hollowfen
}
local SHARED = {
	BEACH = { M.Sand, 0xD2B47C },
	SEABED = { M.Sand, 0xC9BE94 },
	SUMMIT = { M.Snow, 0xEDF6FF },
	CRAG = { M.Slate, 0x6D7889 },
	LAVA = { M.CrackedLava, 0xFF6A2A },
	ROAD = { M.Ground, 0xC9A970 },
	DEEP = { M.Rock, 0x6B665E },
}
local COVER = { -- trunk colour, crown colours, shape
	{ 0x56332D, { 0x29663D, 0x45823C, 0x5D933B, 0xB99129 }, "Ball" },
	{ 0x5A4A60, { 0x4B8278, 0x7188AC, 0xAD86C4, 0xF7B6CD }, "Ball" },
	{ 0x4A3A3A, { 0x285661, 0x33717A, 0xC2E4ED }, "Cone" },
	{ 0x4A3A30, { 0x1C5050, 0x2B6452, 0x407960 }, "Cone" },
	{ 0x382F40, { 0x382F40, 0x482831 }, "Rock" },
	{ 0xB65C31, { 0xB65C31, 0xC87840 }, "Rock" },
	{ 0x56332D, { 0x358052, 0x438A48, 0x567E34 }, "Ball" },
	{ 0x2E3A30, { 0x144E49, 0x226146, 0x3A6D3F }, "Ball" },
}

local function ramp(value: number): number
	local t = math.clamp(value, 0, 1)
	return t * t * (3 - 2 * t)
end
-- 1 along a sharp crest, 0 in the gully between crests.
local function crest(x: number, z: number, size: number, seed: number): number
	return 1 - math.min(1, math.abs(math.noise(x / size, z / size, seed)) * 2.6)
end

local function joined(name: string): string
	local parts = ServerStorage.WorldData[name]:GetChildren()
	table.sort(parts, function(a, b)
		return a.Name < b.Name
	end)
	local text = {}
	for _, part in parts do
		table.insert(text, (part :: StringValue).Value)
	end
	return table.concat(text)
end
local function unpackGrid(name: string): buffer
	return EncodingService:Base64Decode(buffer.fromstring(joined(name)))
end

local function setSlots(): ({ { number } }, { [string]: number })
	local terrain = Workspace.Terrain
	local slot = 23
	local biomes, shared = {}, {}
	local function claim(look: { any }): number
		terrain:SetMaterialSlot(slot, look[1], "", rgb(look[2]))
		slot += 1
		return slot - 1
	end
	for i, looks in BIOMES do
		biomes[i] = { claim(looks[1]), claim(looks[2]), claim(looks[3]), claim(looks[4]) }
	end
	for name, look in SHARED do
		shared[name] = claim(look)
	end
	return biomes, shared
end

function WorldBuilder.run()
	local started = os.clock()
	local terrain = Workspace.Terrain
	terrain:Clear()
	local old = Workspace:FindFirstChild("World")
	if old then
		old:Destroy()
	end
	local biomeSlots, shared = setSlots()
	terrain.WaterColor = Color3.fromRGB(18, 92, 118)
	terrain.WaterTransparency = 0.4
	terrain.WaterReflectance = 0.25
	terrain.WaterWaveSize = 0.12

	local heights, biome = unpackGrid("Heights"), unpackGrid("Biome")
	local cover, lava, freedom = unpackGrid("Cover"), unpackGrid("Lava"), unpackGrid("Freedom")
	local places = HttpService:JSONDecode(joined("Places"))

	local function cellHeight(i: number, j: number): number -- 0-based column, row
		return buffer.readi16(heights, (j * GRID + i) * 2) * 0.16
	end
	-- The same two triangles per cell the study was surveyed on.
	local function heightAt(x: number, z: number): number
		local u = math.clamp((x + HALF) / CELL, 0, GRID - 1.001)
		local v = math.clamp((z + HALF) / CELL, 0, GRID - 1.001)
		local i, j = math.floor(u), math.floor(v)
		local a, b = u - i, 1 - (v - j) -- b runs north, as the survey does
		return (1 - math.max(a, b)) * cellHeight(i, j + 1)
			+ math.min(a, b) * cellHeight(i + 1, j)
			+ math.max(a - b, 0) * cellHeight(i + 1, j + 1)
			+ math.max(b - a, 0) * cellHeight(i, j)
	end
	local function nearest(grid: buffer, x: number, z: number): number
		local i = math.clamp(math.floor((x + HALF) / CELL + 0.5), 0, GRID - 1)
		local j = math.clamp(math.floor((z + HALF) / CELL + 0.5), 0, GRID - 1)
		return buffer.readu8(grid, j * GRID + i)
	end
	local function freeAt(x: number, z: number): number
		local u = math.clamp((x + HALF) / CELL, 0, GRID - 1.001)
		local v = math.clamp((z + HALF) / CELL, 0, GRID - 1.001)
		local i, j = math.floor(u), math.floor(v)
		local a, b = u - i, v - j
		local function read(ii: number, jj: number): number
			return buffer.readu8(freedom, jj * GRID + ii)
		end
		return (
			(read(i, j) * (1 - a) + read(i + 1, j) * a) * (1 - b)
			+ (read(i, j + 1) * (1 - a) + read(i + 1, j + 1) * a) * b
		) / 255
	end

	-- The survey is a height every 32 studs, so on its own every slope is smooth. This adds what falls between the
	-- samples: crests and gullies, rock ledges, and each biome's own open ground. The largest shapes are over 100
	-- studs because Roblox simplifies distant terrain and anything finer is gone by then. Roads, towns and entrance
	-- approaches keep the surveyed height.
	local function shapeAt(x: number, z: number): number
		local base = heightAt(x, z)
		if base < 6 then
			return base
		end
		local free = freeAt(x, z) * ramp((base - 6) / 34)
		if free <= 0 or nearest(lava, x, z) == 1 then
			return base
		end
		local gx = (heightAt(x + 24, z) - heightAt(x - 24, z)) / 48
		local gz = (heightAt(x, z + 24) - heightAt(x, z - 24)) / 48
		local slope = math.sqrt(gx * gx + gz * gz)
		local steep = ramp((slope - 0.38) / 0.45)
		local rocky = math.max(steep, ramp((base - 420) / 420) * 0.7)
		local kind = nearest(biome, x, z) + 1
		local wx = x + math.noise(x / 240, z / 240, 2.2) * 90
		local wz = z + math.noise(x / 240, z / 240, 6.6) * 90

		local h = base
		if rocky > 0 then
			local tall = 0.55 + 0.45 * ramp(base / 700)
			h += rocky * tall * ((crest(wx, wz, 340, 11.3) - 0.55) * 96 + (crest(wx, wz, 150, 4.9) - 0.5) * 46 + (crest(
				x,
				z,
				62,
				8.1
			) - 0.5) * 20)
			-- Ledges: each band of rock is a face, then a shelf.
			local f = ((h + math.noise(x / 130, z / 130, 12.4) * 26) / BAND) % 1
			h += (ramp((f - 0.42) / 0.58) - f) * BAND * steep * 0.85
		end
		local open = 1 - rocky
		if open > 0 then
			local roll = math.noise(x / 170, z / 170, 14.2) * 13
				+ math.noise(x / 58, z / 58, 3.3) * 4
			if kind == 6 or kind == 3 then
				-- Dunes and snow drifts: a long back and a short lee side.
				local f = ((x * 0.62 + z * 0.78 + math.noise(x / 300, z / 300, 5.1) * 230) / 170)
					% 1
				local rise = if f < 0.7 then f / 0.7 else (1 - f) / 0.3
				local size = 0.55 + math.noise(x / 420, z / 420, 9.9)
				roll = roll * 0.5
					+ (ramp(rise) - 0.5) * (if kind == 6 then 20 else 11) * math.max(0, size)
			elseif kind == 5 then
				-- Cooled lava: raised plates with cracks between them.
				roll = roll * 0.6 - crest(wx, wz, 120, 7.2) ^ 3 * 13
			elseif kind == 2 then
				-- Cloud terraces.
				local f = ((h + roll) / 16) % 1
				roll += (ramp((f - 0.5) / 0.5) - f) * 13
			elseif kind == 8 then
				roll = roll * 0.45 + (crest(x, z, 90, 1.7) - 0.5) * 6
			end
			h += roll * open
		end
		return math.max(base + (h - base) * free, 4)
	end
	WorldBuilder.heightAt = shapeAt

	-- Road samples by tile, so a column only looks at the few that could reach it.
	local roadTiles: { [number]: { { number } } } = {}
	local function tileKey(tx: number, tz: number): number
		return tz * 1000 + tx
	end
	for _, road in places.roads do
		local half = road.width / 2
		for _, p in road.points do
			if p[4] == 0 then
				local reach = half + 24
				for tx = math.floor((p[1] - reach + HALF) / TILE), math.floor((p[1] + reach + HALF) / TILE) do
					for tz = math.floor((p[3] - reach + HALF) / TILE), math.floor((p[3] + reach + HALF) / TILE) do
						local key = tileKey(tx, tz)
						roadTiles[key] = roadTiles[key] or {}
						table.insert(roadTiles[key], { p[1], p[3], p[2], half })
					end
				end
			end
		end
	end

	local counts = { Tiles = 0, Sea = 0, Voxels = 0 }
	local tiles = HALF * 2 / TILE
	local steps = TILE / CELL
	local clock = os.clock()

	for tz = 0, tiles - 1 do
		local seaFrom: number? = nil
		local function flushSea(untilTile: number)
			if seaFrom then
				local x0, x1 = seaFrom * TILE - HALF, untilTile * TILE - HALF
				local z = tz * TILE - HALF + TILE / 2
				local size = x1 - x0
				terrain:FillBlock(
					CFrame.new((x0 + x1) / 2, DEEPEST - THICK / 2, z),
					Vector3.new(size, THICK, TILE),
					Enum.Material.Sand
				)
				terrain:FillBlock(
					CFrame.new((x0 + x1) / 2, DEEPEST / 2, z),
					Vector3.new(size, -DEEPEST, TILE),
					Enum.Material.Water
				)
				seaFrom = nil
			end
		end
		for tx = 0, tiles - 1 do
			local low, high = math.huge, -math.huge
			for i = tx * steps, (tx + 1) * steps do
				for j = tz * steps, (tz + 1) * steps do
					local h = cellHeight(i, j)
					low, high = math.min(low, h), math.max(high, h)
				end
			end
			-- Only the inland sea keeps its real depth: buried entrances will use it.
			local x0, z0 = tx * TILE - HALF, tz * TILE - HALF
			local inland = x0 > -600 and x0 < 2000 and z0 > -2016 and z0 < -160
			local bottom = if inland then -512 else DEEPEST
			if high <= bottom then
				seaFrom = seaFrom or tx
				counts.Sea += 1
				continue
			end
			flushSea(tx)
			counts.Tiles += 1

			local roads = roadTiles[tileKey(tx, tz)]
			local tops, skins =
				table.create(COLUMNS * COLUMNS, 0), table.create(COLUMNS * COLUMNS, 0)
			low, high = math.huge, -math.huge
			-- One column of border on every side, so slopes come from the finished ground.
			local wide = COLUMNS + 2
			local finished, nearRoad = table.create(wide * wide, 0), table.create(wide * wide, 0)
			for ix = 0, wide - 1 do
				local x = x0 + (ix - 0.5) * VOXEL
				for iz = 0, wide - 1 do
					local z = z0 + (iz - 0.5) * VOXEL
					local h = math.max(shapeAt(x, z), bottom)
					local near, level, half = math.huge, 0, 0
					if roads then
						for _, r in roads do
							local d = (x - r[1]) ^ 2 + (z - r[2]) ^ 2
							if d < near then
								near, level, half = d, r[3], r[4]
							end
						end
						near = math.sqrt(near)
						if near < half + 20 then
							h = level + (h - level) * ramp((near - half) / 20)
						end
					end
					finished[ix * wide + iz + 1] = h
					nearRoad[ix * wide + iz + 1] = near - half
				end
			end
			for ix = 0, COLUMNS - 1 do
				local x = x0 + (ix + 0.5) * VOXEL
				for iz = 0, COLUMNS - 1 do
					local z = z0 + (iz + 0.5) * VOXEL
					local at = (ix + 1) * wide + iz + 2
					local h = finished[at]
					local gx = (finished[at + wide] - finished[at - wide]) / (2 * VOXEL)
					local gz = (finished[at + 1] - finished[at - 1]) / (2 * VOXEL)
					local slope = math.sqrt(gx * gx + gz * gz)
					local rough = math.noise(x / 46, z / 46, 3.1)
					local kind = nearest(
						biome,
						x + math.noise(x / 90, z / 90, 1.3) * BLEND * 2,
						z + math.noise(x / 90, z / 90, 9.4) * BLEND * 2
					) + 1
					local skin
					if nearRoad[at] < -3 + rough * 6 then
						skin = shared.ROAD
					elseif nearest(lava, x, z) == 1 then
						skin = shared.LAVA
					elseif h < -6 then
						skin = shared.SEABED
					elseif slope > 0.74 + rough * 0.2 then
						-- Bands run level through the rock, so cliffs read as layers from far away.
						local band =
							math.floor((h + math.noise(x / 130, z / 130, 12.4) * 26) / BAND)
						local dark = band % 3 == 0
						skin = if dark
							then biomeSlots[kind][4]
							elseif h > 760 and kind ~= 5 then shared.CRAG
							else biomeSlots[kind][3]
					elseif h < 30 + rough * 14 then
						skin = shared.BEACH
					elseif h > 860 + rough * 200 and kind ~= 5 then
						skin = shared.SUMMIT
					elseif kind == 5 and h > 520 then
						skin = biomeSlots[5][if math.noise(x / 110, z / 110, 5.5) > 0 then 4 else 3]
					else
						skin = biomeSlots[kind][if math.noise(x / 170, z / 170, 5.5) > 0.16
							then 2
							else 1]
					end
					local index = ix * COLUMNS + iz + 1
					tops[index], skins[index] = h, skin
					low, high = math.min(low, h), math.max(high, h)
				end
			end

			-- The shell is written voxel by voxel; a block fills everything under it.
			local base = math.floor(low / VOXEL - 2) * VOXEL
			local peak = math.ceil(math.max(high, 0) / VOXEL + 1) * VOXEL
			local layers = (peak - base) / VOXEL
			local index, solid, liquid =
				table.create(COLUMNS), table.create(COLUMNS), table.create(COLUMNS)
			for ix = 1, COLUMNS do
				local a, b, c = table.create(layers), table.create(layers), table.create(layers)
				for iy = 1, layers do
					local bottomY = base + (iy - 1) * VOXEL
					local ra, rb, rc =
						table.create(COLUMNS, 0), table.create(COLUMNS, 0), table.create(COLUMNS, 0)
					for iz = 1, COLUMNS do
						local at = (ix - 1) * COLUMNS + iz
						local fill = (tops[at] - bottomY) / VOXEL
						if fill > 0 then
							ra[iz] = skins[at]
							rb[iz] = if fill > 1 then 1 else fill
						end
						if fill < 1 and bottomY < 0 then
							rc[iz] = 1
						end
					end
					a[iy], b[iy], c[iy] = ra, rb, rc
				end
				index[ix], solid[ix], liquid[ix] = a, b, c
			end
			counts.Voxels += layers * COLUMNS * COLUMNS
			local corner = Vector3.new(x0, base, z0)
			terrain:WriteVoxelChannels(
				Region3.new(corner, corner + Vector3.new(TILE, peak - base, TILE)),
				VOXEL,
				{ SolidMaterialIndex = index, SolidOccupancy = solid, LiquidOccupancy = liquid }
			)
			terrain:FillBlock(
				CFrame.new(x0 + TILE / 2, base - THICK / 2, z0 + TILE / 2),
				Vector3.new(TILE, THICK, TILE),
				Enum.Material.Rock
			)
			if os.clock() - clock > 0.25 then
				Workspace:SetAttribute(
					"WorldBuild",
					string.format("terrain row %d/%d", tz + 1, tiles)
				)
				task.wait()
				clock = os.clock()
			end
		end
		flushSea(tiles)
	end

	for ring = 1, HORIZON / 1024 do
		local r = HALF + ring * 1024 - 512
		for along = -r, r, 1024 do
			for _, at in { { along, -r }, { along, r }, { -r, along }, { r, along } } do
				terrain:FillBlock(
					CFrame.new(at[1], DEEPEST - THICK / 2, at[2]),
					Vector3.new(1024, THICK, 1024),
					Enum.Material.Sand
				)
				terrain:FillBlock(
					CFrame.new(at[1], DEEPEST / 2, at[2]),
					Vector3.new(1024, -DEEPEST, 1024),
					Enum.Material.Water
				)
			end
		end
		task.wait()
	end
	-- Parts: grouped by 1,024-stud square so they stream in and out together.
	local world = Instance.new("Folder")
	world.Name = "World"
	world.Parent = Workspace
	local groups: { [string]: Model } = {}
	local function groupFor(kind: string, x: number, z: number): Model
		local key = `{kind}_{math.floor((x + HALF) / 1024)}_{math.floor((z + HALF) / 1024)}`
		local model = groups[key]
		if not model then
			model = Instance.new("Model")
			model.Name = key
			groups[key] = model
		end
		return model
	end
	local parts = 0
	local function part(
		kind: string,
		size: Vector3,
		frame: CFrame,
		color: number,
		material: Enum.Material,
		solid: boolean
	): Part
		local p = Instance.new("Part")
		p.Anchored = true
		p.CanCollide = solid
		p.CanTouch = false
		p.CastShadow = size.Magnitude > 12
		p.Size, p.CFrame, p.Color, p.Material = size, frame, rgb(color), material
		p.Parent = groupFor(kind, frame.X, frame.Z)
		parts += 1
		return p
	end

	local function deck(a: { number }, b: { number }, width: number, color: number)
		local p, q = Vector3.new(a[1], a[2], a[3]), Vector3.new(b[1], b[2], b[3])
		if (q - p).Magnitude < 1 then
			return
		end
		part(
			"Bridges",
			Vector3.new(width, 2, (q - p).Magnitude + 1),
			CFrame.lookAt((p + q) / 2, q) * CFrame.new(0, -1, 0),
			color,
			Enum.Material.WoodPlanks,
			true
		)
		local ground = heightAt(q.X, q.Z)
		if ground < q.Y - 8 then
			for _, side in { -1, 1 } do
				local foot = CFrame.lookAt(p, q) * CFrame.new(side * (width / 2 - 1), 0, 0)
				local tall = math.min(q.Y - ground + 6, 120)
				part(
					"Bridges",
					Vector3.new(3, tall, 3),
					CFrame.new(foot.X, q.Y - tall / 2, foot.Z),
					0x56332D,
					Enum.Material.Wood,
					true
				)
			end
		end
	end
	for _, road in places.roads do
		local points = road.points
		local i = 1
		while i < #points do
			local j = math.min(i + 3, #points)
			local spans = false
			for k = i, j do
				spans = spans or points[k][4] == 1
			end
			if spans then
				deck(points[i], points[j], road.width - 4, 0xAD6639)
			end
			i = j
		end
	end
	for _, dock in places.docks do
		for i = 1, #dock - 3, 3 do
			deck(dock[i], dock[i + 3], 22, 0xAD6639)
		end
	end

	-- One tree or rock in every survey cell the study marked as cover.
	local random = Random.new(440)
	for j = 0, GRID - 1 do
		for i = 0, GRID - 1 do
			if buffer.readu8(cover, j * GRID + i) ~= 2 then
				continue
			end
			local x = i * CELL - HALF + random:NextNumber(-9, 9)
			local z = j * CELL - HALF + random:NextNumber(-9, 9)
			local y = shapeAt(x, z)
			local gx = (shapeAt(x + 8, z) - shapeAt(x - 8, z)) / 16
			local gz = (shapeAt(x, z + 8) - shapeAt(x, z - 8)) / 16
			if gx * gx + gz * gz > 1.2 then
				continue -- nothing grows out of a cliff face
			end
			local look = COVER[buffer.readu8(biome, j * GRID + i) + 1]
			local size = random:NextNumber(0.8, 1.5)
			local tint = look[2][random:NextInteger(1, #look[2])]
			local turn = CFrame.new(x, y, z) * CFrame.Angles(0, random:NextNumber(0, 6.28), 0)
			if look[3] == "Rock" then
				part(
					"Cover",
					Vector3.new(20, 30, 17) * size,
					turn * CFrame.new(0, 7 * size, 0) * CFrame.Angles(0.25, 0, 0.18),
					tint,
					Enum.Material.Slate,
					true
				)
				continue
			end
			part(
				"Cover",
				Vector3.new(4, 26, 4) * size,
				turn * CFrame.new(0, 9 * size, 0),
				look[1],
				Enum.Material.Wood,
				true
			)
			if look[3] == "Ball" then
				part(
					"Cover",
					Vector3.new(26, 26, 26) * size,
					turn * CFrame.new(0, 29 * size, 0),
					tint,
					Enum.Material.LeafyGrass,
					false
				).Shape =
					Enum.PartType.Ball
			else
				for tier = 0, 2 do
					local wide = (22 - tier * 6) * size
					part(
						"Cover",
						Vector3.new(wide, 13 * size, wide),
						turn
							* CFrame.new(0, (16 + tier * 11) * size, 0)
							* CFrame.Angles(0, tier * 0.8, 0),
						tint,
						Enum.Material.LeafyGrass,
						false
					)
				end
			end
		end
		if j % 16 == 0 then
			Workspace:SetAttribute("WorldBuild", `cover row {j}/{GRID}`)
			task.wait()
		end
	end
	for _, model in groups do
		model.Parent = world
		task.wait()
	end

	local function marker(kind: string, place: any, color: number, tall: number, seenFrom: number)
		local x, y, z = place.at[1], place.at[2], place.at[3]
		y = math.max(y, shapeAt(x, z))
		local post = Instance.new("Part")
		post.Name = place.name
		post.Anchored = true
		post.Size = Vector3.new(4, tall, 4)
		post.CFrame = CFrame.new(x, y + tall / 2, z)
		post.Color = rgb(color)
		post.Material = Enum.Material.SmoothPlastic
		post:SetAttribute("Kind", kind)
		local gui = Instance.new("BillboardGui")
		gui.Size = UDim2.fromOffset(200, 40)
		gui.StudsOffsetWorldSpace = Vector3.new(0, tall / 2 + 6, 0)
		gui.MaxDistance = seenFrom
		gui.AlwaysOnTop = true
		local label = Instance.new("TextLabel")
		label.Size = UDim2.fromScale(1, 1)
		label.BackgroundTransparency = 1
		label.TextColor3 = Color3.new(1, 1, 1)
		label.TextStrokeTransparency = 0.2
		label.TextScaled = true
		label.Text = place.name
		label.Parent = gui
		gui.Parent = post
		post.Parent = world
	end
	for _, town in places.towns do
		marker("Town", town, 0xF4B64C, 60, 2500)
	end
	for _, place in places.landmarks do
		marker("Landmark", place, 0x62EEE0, 40, 1500)
	end

	-- Every surveyed entrance site. A marker is a proposal, not an approval.
	for _, site in WorldSites do
		if site.Scene == "SURFACE" then
			marker(
				"Entrance",
				{ name = `Site {site.Id}`, at = { site.X, site.Y, site.Z } },
				0xE4E4F4,
				16,
				600
			)
		end
	end
	-- Plain daylight, saved with the place, until each biome has its own.
	Lighting.ClockTime = 14
	Lighting.GeographicLatitude = 28
	Lighting.Brightness = 2.4
	Lighting.Ambient = Color3.fromRGB(96, 104, 120)
	Lighting.OutdoorAmbient = Color3.fromRGB(124, 132, 148)
	Lighting.EnvironmentDiffuseScale = 0.6
	Lighting.EnvironmentSpecularScale = 0.4
	Lighting:ClearAllChildren()
	local air = Instance.new("Atmosphere")
	air.Density = 0.22
	air.Offset = 0.1
	air.Haze = 1
	air.Color = Color3.fromRGB(205, 222, 236)
	air.Decay = Color3.fromRGB(110, 140, 180)
	air.Parent = Lighting
	-- Studio draws custom slots in their base material's default tint until some default material's colour has been
	-- changed as well (seen 2026-12-23). Asphalt is not used anywhere on the continent.
	terrain:SetMaterialColor(Enum.Material.Asphalt, Color3.fromRGB(90, 96, 88))

	local note = string.format(
		"done in %.0fs: %d land and shore tiles, %d open sea tiles, %.1fM voxels written, %d parts",
		os.clock() - started,
		counts.Tiles,
		counts.Sea,
		counts.Voxels / 1e6,
		parts
	)
	Workspace:SetAttribute("WorldBuild", note)
	return note
end

return WorldBuilder
