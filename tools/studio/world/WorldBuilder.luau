--!strict
--!native
-- Builds the continent once, in Studio's edit mode, for owner review. Not part of the live game; nothing is uploaded.
--
--     require(game.ServerStorage.WorldBuilder).run()
--
-- Takes about eleven minutes; Workspace's WorldBuild attribute shows progress. The visible land and props are the Blender
-- meshes, made here from the packed data (tools/build_world.py) and kept in the saved place as DataModel content. Players
-- walk on unseen patches of the same mesh. Roblox terrain is only the sea and its floor: Roblox simplifies distant
-- terrain, so terrain close under the mesh breaks through it from a few hundred studs away (seen 2026-12-23).
-- 16,384 studs square, sea level at Y = 0.

local AssetService = game:GetService("AssetService")
local CollectionService = game:GetService("CollectionService")
local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local MaterialService = game:GetService("MaterialService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local WorldSites = require(ReplicatedStorage.Luckbound.Content.WorldSites) :: any

local WorldBuilder = {}

local HALF, SQUARE = 8192, 1024 -- half the continent, and one land tile
local VOXEL, BLOCK = 4, 128 -- terrain is written one block at a time
local COLUMNS = BLOCK / VOXEL
local BED, DRY = 16, 0 -- studs between stored sea floor heights, and the value for ground with no sea near it
local THICK = 64 -- solid ground kept under every surface: thinner terrain can vanish when streamed
local DEEPEST = -160 -- open sea floor
local HORIZON = 4096 -- plain sea past the surveyed square, so no edge shows from shore
local SEABED_LOOK = { Enum.Material.Sand, 0xC9BE94 }
local MATT = "Matt" -- SmoothPlastic with no shine
-- Walking patches: collision on a large mesh is coarse, so the land is cut into squares, and a square whose collision
-- strays from walkable ground is cut again.
local PATCH, SMALLEST = 256, 32
local STRAY = 0.75 -- studs, at the middle of any face; most are far closer
local AT_ONCE = 6 -- land tiles in work together
local FOOTING = 1 -- studs of solid under a face that needs wedges
local WALKABLE = 0.6 -- upward part of a face's normal
local FAR = 90 -- props at least this big in any direction are never streamed out

local function rgb(hex: number): Color3
	return Color3.fromRGB(
		bit32.rshift(hex, 16),
		bit32.band(bit32.rshift(hex, 8), 255),
		bit32.band(hex, 255)
	)
end

-- ------------------------------------------------------------------ packed data
local function joined(folder: Instance): string
	local parts = folder:GetChildren()
	table.sort(parts, function(a, b)
		return a.Name < b.Name
	end)
	local text = {}
	for _, part in parts do
		table.insert(text, (part :: StringValue).Value)
	end
	return table.concat(text)
end
local function unpackBytes(folder: Instance): buffer
	return EncodingService:Base64Decode(buffer.fromstring(joined(folder)))
end

local clock = os.clock()
local function breathe(note: string)
	if os.clock() - clock > 0.25 then
		Workspace:SetAttribute("WorldBuild", note)
		task.wait()
		clock = os.clock()
	end
end

-- ------------------------------------------------------------------ meshes
type Shape = {
	centre: Vector3, -- where the middle belongs in the mesh's own space
	points: { Vector3 }, -- round that middle
	faces: { { number } }, -- three point numbers, counter-clockwise from outside
	colors: { Color3 }?,
}

local function read(folder: Instance): Shape
	local data = unpackBytes(folder)
	local function f32(i: number): number
		return buffer.readf32(data, i * 4)
	end
	local centre, half, step =
		Vector3.new(f32(0), f32(1), f32(2)), Vector3.new(f32(3), f32(4), f32(5)), f32(6)
	local corners, count = buffer.readu32(data, 28), buffer.readu32(data, 32)
	local at = 36
	local points = table.create(corners)
	for i = 1, corners do
		points[i] = Vector3.new(
			buffer.readu16(data, at),
			buffer.readu16(data, at + 2),
			buffer.readu16(data, at + 4)
		) * step - half
		at += 6
	end
	local faces, colors = table.create(count), table.create(count)
	local paint = at + count * 6
	for i = 1, count do
		faces[i] = {
			buffer.readu16(data, at) + 1,
			buffer.readu16(data, at + 2) + 1,
			buffer.readu16(data, at + 4) + 1,
		}
		at += 6
		colors[i] = Color3.fromRGB(
			buffer.readu8(data, paint),
			buffer.readu8(data, paint + 1),
			buffer.readu8(data, paint + 2)
		)
		paint += 3
	end
	return { centre = centre, points = points, faces = faces, colors = colors }
end

local function normalOf(shape: Shape, face: { number }): Vector3
	local a, b, c = shape.points[face[1]], shape.points[face[2]], shape.points[face[3]]
	local normal = (b - a):Cross(c - a)
	return if normal.Magnitude > 0 then normal.Unit else Vector3.yAxis
end

local function editable(shape: Shape): EditableMesh
	local mesh = AssetService:CreateEditableMesh()
	local ids = mesh:BatchAdd(Enum.MeshAttribute.Vertex, shape.points)
	local count = #shape.faces
	local corners = table.create(count)
	for i, face in shape.faces do
		corners[i] = { ids[face[1]], ids[face[2]], ids[face[3]] }
	end
	local faceIds = mesh:BatchAdd(Enum.MeshAttribute.Face, corners)
	if shape.colors then
		-- Every corner of a face shares that face's own normal and colour: that is what makes it flat.
		local normals = table.create(count)
		for i, face in shape.faces do
			normals[i] = normalOf(shape, face)
		end
		local normalIds = mesh:BatchAdd(Enum.MeshAttribute.Normal, normals)
		local colorIds =
			mesh:BatchAdd(Enum.MeshAttribute.Color, shape.colors, table.create(count, 1))
		local flat, paint = table.create(count), table.create(count)
		for i = 1, count do
			flat[i] = { normalIds[i], normalIds[i], normalIds[i] }
			paint[i] = { colorIds[i], colorIds[i], colorIds[i] }
		end
		mesh:BatchSetFaceAttributes(faceIds, flat)
		mesh:BatchSetFaceAttributes(faceIds, paint)
		mesh:RemoveUnused()
	end
	return mesh
end

local function partOf(content: Content, collision: Enum.CollisionFidelity): MeshPart
	local part = AssetService:CreateMeshPartAsync(content, {
		CollisionFidelity = collision,
		RenderFidelity = Enum.RenderFidelity.Precise,
	})
	part.Anchored = true
	part.CanTouch = false
	part.Material = Enum.Material.SmoothPlastic
	part.MaterialVariant = MATT
	part.Color = Color3.new(1, 1, 1)
	return part
end

-- Converted content is saved inside the place file; the editable copy is not. Studio converts one mesh a frame, which is
-- most of the time a build takes.
local function make(mesh: EditableMesh, collision: Enum.CollisionFidelity): MeshPart
	local result, content = AssetService:CreateDataModelContentAsync(Content.fromObject(mesh))
	mesh:Destroy()
	if result ~= Enum.CreateContentResult.Success then
		error(`mesh content: {result.Name}`)
	end
	return partOf(content, collision)
end

-- SmoothPlastic has a bright sun spot that Lighting cannot turn off. A plain white roughness map does: flat colour, no
-- pattern, no shine. The live game needs the same map as one small uploaded image.
local function setMatt()
	local old = MaterialService:FindFirstChild(MATT)
	if old then
		old:Destroy()
	end
	local image = AssetService:CreateEditableImage({ Size = Vector2.new(4, 4) })
	image:DrawRectangle(
		Vector2.zero,
		image.Size,
		Color3.new(1, 1, 1),
		0,
		Enum.ImageCombineType.Overwrite
	)
	local result, content = AssetService:CreateDataModelContentAsync(Content.fromObject(image))
	image:Destroy()
	if result ~= Enum.CreateContentResult.Success then
		error(`roughness map: {result.Name}`)
	end
	local variant = Instance.new("MaterialVariant")
	variant.Name = MATT
	variant.BaseMaterial = Enum.Material.SmoothPlastic;
	(variant :: any).RoughnessMapContent = content
	variant.Parent = MaterialService
end

local function group(name: string, stays: boolean): Model
	local model = Instance.new("Model")
	model.Name = name
	model.ModelStreamingMode = if stays
		then Enum.ModelStreamingMode.Persistent
		else Enum.ModelStreamingMode.Default
	return model
end

-- An exact footing for one face: two unseen wedges whose upper sides are the face itself.
local function footing(a: Vector3, b: Vector3, c: Vector3, parent: Instance)
	-- The longest side is the base, so both halves are right-angled.
	local ab, bc, ca = (b - a).Magnitude, (c - b).Magnitude, (a - c).Magnitude
	if ab >= bc and ab >= ca then
		a, b, c = c, a, b
	elseif ca >= bc then
		a, b, c = b, c, a
	end
	local across = (c - a):Cross(b - a)
	if across.Magnitude < 0.01 then
		return
	end
	local right = across.Unit
	local down = if right.Y > 0 then -right else right
	local back = (c - b).Unit
	local up = back:Cross(right)
	for side, edge in { b, c } do
		local wedge = Instance.new("WedgePart")
		local turn = if side == 1 then 1 else -1
		wedge.Size = Vector3.new(
			FOOTING,
			math.max(math.abs((edge - a):Dot(up)), 0.05),
			math.max(math.abs((edge - a):Dot(back)), 0.05)
		)
		wedge.CFrame = CFrame.fromMatrix((a + edge) / 2, right * turn, up, back * turn)
			+ down * (FOOTING / 2)
		wedge.Name = "Footing"
		wedge.Anchored, wedge.CanTouch, wedge.CastShadow = true, false, false
		wedge.Material = Enum.Material.SmoothPlastic
		wedge.Transparency = 1
		wedge.Parent = parent
	end
end

-- Unseen solid pieces of one land tile, each as large as its collision stays true. Also returns how many faces no patch
-- fitted, which stand on wedges instead.
local function buildPatches(shape: Shape, name: string, parent: Instance): (number, number)
	local middles, up = {}, {}
	local all = {}
	for i, face in shape.faces do
		local normal = normalOf(shape, face)
		if math.abs(normal.Y) > 1e-3 then -- the border skirts hang straight down
			middles[i] = (shape.points[face[1]] + shape.points[face[2]] + shape.points[face[3]]) / 3
			up[i] = normal.Y
			table.insert(all, i)
		end
	end
	local model = group(name, false)
	model.Parent = parent
	local running, made, wedged, failure = 0, 0, 0, nil :: string?
	local solid = Enum.CollisionFidelity.PreciseConvexDecomposition
	local cut: ({ number }, number) -> ()
	-- Whether a patch's collision lies on its walkable faces.
	local function fits(
		mesh: EditableMesh,
		list: { number },
		low: Vector3,
		high: Vector3,
		middle: Vector3
	): boolean
		local ok, draft = pcall(partOf, Content.fromObject(mesh), solid)
		if not ok then
			return false -- too thin for Studio to make solid
		end
		draft.Position = shape.centre + middle
		draft.Parent = model
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Include
		params.FilterDescendantsInstances = { draft }
		local good = true
		for _, i in list do
			if up[i] > WALKABLE then
				local at = shape.centre + middles[i]
				local from = Vector3.new(at.X, shape.centre.Y + high.Y + 10, at.Z)
				local down = Vector3.new(0, low.Y - high.Y - 20, 0)
				local hit = Workspace:Raycast(from, down, params)
				if not hit or math.abs(hit.Position.Y - at.Y) > STRAY then
					good = false
					break
				end
			end
		end
		draft:Destroy()
		return good
	end
	local function patch(list: { number }, size: number)
		running += 1
		task.spawn(function()
			local ok, problem = pcall(function()
				local number, points, faces = {}, {}, {}
				local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
				for _, i in list do
					local face = {}
					for k, corner in shape.faces[i] do
						if not number[corner] then
							table.insert(points, shape.points[corner])
							number[corner] = #points
							low, high =
								low:Min(shape.points[corner]), high:Max(shape.points[corner])
						end
						face[k] = number[corner]
					end
					table.insert(faces, face)
				end
				local middle = (low + high) / 2
				for i, point in points do
					points[i] = point - middle
				end
				local mesh = editable({ centre = middle, points = points, faces = faces })
				if not fits(mesh, list, low, high, middle) then
					mesh:Destroy()
					if size > SMALLEST and #list > 1 then
						cut(list, size / 2)
						return
					end
					for _, i in list do
						local corners = {}
						for k, corner in shape.faces[i] do
							corners[k] = shape.centre + shape.points[corner]
						end
						footing(corners[1], corners[2], corners[3], model)
					end
					wedged += #list
					return
				end
				local part = make(mesh, solid)
				part.Name = "Floor"
				part.Transparency = 1
				part.CastShadow = false
				part.Position = shape.centre + middle
				part.Parent = model
				made += 1
			end)
			if not ok then
				failure = tostring(problem)
			end
			running -= 1
		end)
	end
	cut = function(list: { number }, size: number)
		local squares: { [number]: { number } } = {}
		for _, i in list do
			local key = (middles[i].X // size) * 4096 + middles[i].Z // size
			squares[key] = squares[key] or {}
			table.insert(squares[key], i)
		end
		for _, square in squares do
			patch(square, size)
		end
	end
	cut(all, PATCH)
	while running > 0 do
		task.wait()
	end
	if failure then
		error(failure)
	end
	return made, wedged
end

local function buildLand(world: Instance, source: Instance): (number, number, number)
	local land, floor = group("Land", true), Instance.new("Folder")
	floor.Name = "Floor"
	land.Parent, floor.Parent = world, world
	local triangles, patches, footings = 0, 0, 0
	local tiles = source:GetChildren()
	local started, finished, failure = 0, 0, nil :: string?
	for _, folder in tiles do
		while started - finished >= AT_ONCE do
			task.wait()
		end
		started += 1
		task.spawn(function()
			local ok, problem = pcall(function()
				local shape = read(folder)
				local part = make(editable(shape), Enum.CollisionFidelity.Box)
				part.Name = folder.Name
				part.CanCollide, part.CanQuery = false, false -- players stand on the patches
				part.Position = shape.centre
				part.Parent = land
				triangles += #shape.faces
				local made, wedged = buildPatches(shape, folder.Name, floor)
				patches += made
				footings += wedged
			end)
			if not ok then
				failure = `{folder.Name}: {problem}`
			end
			finished += 1
			Workspace:SetAttribute("WorldBuild", `land {finished}/{#tiles}`)
		end)
	end
	while finished < #tiles do
		task.wait()
	end
	if failure then
		error(failure)
	end
	return triangles, patches, footings
end

-- Motions that change a part's light and not its place (PropCore.ANIMS).
local STILL = { Static = true, Pulse = true, Flicker = true, Strobe = true }

local function vector(list: { number }?): Vector3?
	return if list then Vector3.new(list[1], list[2], list[3]) else nil
end

-- What WorldProps.client.luau needs to move a part and play its effect. Pivot and Emit are kept from the part's middle.
local function setMoving(part: BasePart, mesh: any, host: number?, middle: Vector3, scale: number)
	if not (mesh.anim or mesh.effect or host) then
		return
	end
	part:SetAttribute("Of", host)
	part:SetAttribute("Rest", part.CFrame)
	part:SetAttribute("Anim", mesh.anim)
	part:SetAttribute("Effect", mesh.effect)
	part:SetAttribute("Pivot", ((vector(mesh.pivot) or middle) - middle) * scale)
	part:SetAttribute("Emit", ((vector(mesh.emit) or middle) - middle) * scale)
	CollectionService:AddTag(part, "WorldProp")
end

-- Where goods can stand on a stall, shelf or pedestal: an Attachment each, named after its slot.
local function setSlots(part: BasePart, slots: any, middle: Vector3, scale: number)
	for name, slot in slots do
		local spot = Instance.new("Attachment")
		spot.Name = name
		spot.CFrame = CFrame.new((vector(slot.at) :: Vector3 - middle) * scale)
			* CFrame.Angles(0, math.rad(slot.yaw or 0), 0)
		spot:SetAttribute("Size", vector(slot.size) :: Vector3 * scale)
		spot:SetAttribute("Kind", slot.kind)
		CollectionService:AddTag(spot, "DisplaySpot")
		spot.Parent = part
	end
end

local function buildProps(
	world: Instance,
	source: Instance
): (number, number, { [string]: boolean })
	local props = Instance.new("Folder")
	props.Name = "Props"
	local groups: { [string]: Model } = {}
	local placed, triangles, sets = 0, 0, {}
	for _, set in source:GetChildren() do
		sets[set.Name] = true
		local plan = HttpService:JSONDecode(joined((set :: any).Placements))
		local made: { [string]: { any } } = {}
		local first = placed -- numbers run on from set to set
		-- A part stays with the piece it was fitted to: in its streaming group, and with its motion if that piece moves.
		local function carrier(place: any, wanted: (any) -> boolean): number?
			local of = place.of
			while of do
				local host = plan.placements[of + 1]
				if wanted(host) then
					return of
				end
				of = host.of
			end
			return nil
		end
		local function moves(place: any): boolean
			local anim = plan.meshes[place.mesh].anim
			return anim ~= nil and not STILL[anim]
		end
		for number, place in plan.placements do
			local entry = made[place.mesh]
			if not entry then
				local solid = plan.meshes[place.mesh].solid
				local shape = read((set :: any)[place.mesh])
				local part = make(
					editable(shape),
					if solid
						then Enum.CollisionFidelity.PreciseConvexDecomposition
						else Enum.CollisionFidelity.Box
				)
				part.Name = place.mesh
				if string.sub(place.mesh, -5) == "_GLOW" then
					part.Material, part.MaterialVariant = Enum.Material.Neon, ""
				end
				part.CanCollide, part.CanQuery = solid, solid
				entry = { part, shape.centre, #shape.faces }
				made[place.mesh] = entry
				breathe(`props {set.Name} {place.mesh}`)
			end
			local part = (entry[1] :: MeshPart):Clone()
			local scale = place.scale or 1
			part.Size *= scale
			part.CFrame = CFrame.new(place.at[1], place.at[2], place.at[3])
				* CFrame.Angles(0, math.rad(place.yaw), 0)
				* CFrame.new(entry[2] * scale)
			local big = math.max(part.Size.X, part.Size.Y, part.Size.Z) >= FAR
			part.CastShadow = part.Size.Magnitude > 6
			-- Grouped by quarter tile, so a group streams in and out together.
			local root = carrier(place, function(host)
				return host.of == nil
			end)
			local home = if root then plan.placements[root + 1].at else place.at
			local host = carrier(place, moves)
			local mesh = plan.meshes[place.mesh]
			part:SetAttribute("Id", first + number)
			if mesh.slots then
				setSlots(part, mesh.slots, entry[2], scale)
			end
			if mesh.stand_in then
				-- Hide or replace these when real goods exist: Slot names the Attachment on the part whose Id is Host.
				CollectionService:AddTag(part, "StandIn")
				part:SetAttribute("Slot", place.slot)
				part:SetAttribute("Host", if place.of then first + place.of + 1 else nil)
			end
			setMoving(part, mesh, if host then first + host + 1 else nil, entry[2], scale)
			local key = if big
				then `{set.Name}_far`
				else `{set.Name}_{home[1] // 512}_{home[3] // 512}`
			local model = groups[key]
			if not model then
				model = group(key, big)
				groups[key] = model
			end
			part.Parent = model
			placed += 1
			triangles += entry[3]
			breathe(`props {set.Name} {placed}`)
		end
	end
	for _, model in groups do
		model.Parent = props
	end
	props.Parent = world
	return placed, triangles, sets
end

-- Low growth is never placed: WorldGrass.client.luau spreads these clumps round the player. Folders are numbered as the
-- biomes are in the map of where grass grows. The patterns wait far below the sea: saved mesh content draws in play only
-- when it was in Workspace (from ReplicatedStorage every clone stayed invisible, seen 2026-12-23).
local function buildGrass(
	world: Instance,
	source: Instance,
	map: Instance,
	zones: { string }
): number
	local grass = group("GrassKinds", true)
	local count = 0
	for number, zone in zones do
		local folder = Instance.new("Folder")
		folder.Name = tostring(number)
		folder.Parent = grass
		local set =
			source:FindFirstChild("cover_" .. string.gsub(string.lower(zone), " ", "_")) :: any
		if not set then
			continue
		end
		for name, mesh in HttpService:JSONDecode(joined(set.Placements)).meshes do
			if mesh.blades then
				local shape = read(set[name])
				local part = make(editable(shape), Enum.CollisionFidelity.Box)
				part.Name = name
				part.CanCollide, part.CanQuery, part.CastShadow = false, false, false
				part:SetAttribute("Middle", shape.centre)
				part.Position = Vector3.new(count * 10, -1500, 0)
				part.Parent = folder
				count += 1
			end
		end
		folder:SetAttribute("Count", #folder:GetChildren())
	end
	map.Name = "Map"
	map:SetAttribute("Count", #map:GetChildren())
	map.Parent = grass
	grass.Parent = world
	return count
end

-- ------------------------------------------------------------------ the sea
local function sea(x: number, z: number, size: number)
	local terrain = Workspace.Terrain
	terrain:FillBlock(
		CFrame.new(x + size / 2, DEEPEST - THICK / 2, z + size / 2),
		Vector3.new(size, THICK, size),
		Enum.Material.Sand
	)
	terrain:FillBlock(
		CFrame.new(x + size / 2, DEEPEST / 2, z + size / 2),
		Vector3.new(size, -DEEPEST, size),
		Enum.Material.Water
	)
end

local function buildSea(source: Instance)
	local terrain = Workspace.Terrain
	terrain:Clear()
	terrain.Decoration = false
	terrain.WaterColor = Color3.fromRGB(18, 92, 118)
	terrain.WaterTransparency = 0.4
	terrain.WaterReflectance = 0.25
	terrain.WaterWaveSize = 0.12
	local slot = 23 -- 23 to 63 are free for custom looks
	terrain:SetMaterialSlot(slot, SEABED_LOOK[1], "", rgb(SEABED_LOOK[2]))
	-- Studio draws custom slots in their base material's default tint until some default material's colour has been
	-- changed as well (seen 2026-12-23). Asphalt is not used anywhere on the continent.
	terrain:SetMaterialColor(Enum.Material.Asphalt, Color3.fromRGB(90, 96, 88))

	local bed, wide = unpackBytes(source), HALF * 2 / BED
	local function stored(i: number, j: number): number
		local at = math.clamp(j, 0, wide - 1) * wide + math.clamp(i, 0, wide - 1)
		return buffer.readi16(bed, at * 2)
	end
	local per = BLOCK / BED
	for bz = 0, HALF * 2 / BLOCK - 1 do
		for bx = 0, HALF * 2 / BLOCK - 1 do
			local x0, z0 = bx * BLOCK - HALF, bz * BLOCK - HALF
			local dry, open, low = true, true, 0
			for i = bx * per - 1, bx * per + per do
				for j = bz * per - 1, bz * per + per do
					local h = stored(i, j)
					dry = dry and h == DRY
					open = open and h == DEEPEST
					low = math.min(low, h)
				end
			end
			if dry then
				continue
			end
			if open then
				sea(x0, z0, BLOCK)
				continue
			end
			-- The shell is written voxel by voxel; a block fills everything under it.
			local base = math.floor(low / VOXEL - 1) * VOXEL
			local layers = -base / VOXEL
			local index, solid, liquid =
				table.create(COLUMNS), table.create(COLUMNS), table.create(COLUMNS)
			for ix = 1, COLUMNS do
				local a, b, c = table.create(layers), table.create(layers), table.create(layers)
				for iy = 1, layers do
					a[iy] = table.create(COLUMNS, 0)
					b[iy] = table.create(COLUMNS, 0)
					c[iy] = table.create(COLUMNS, 0)
				end
				for iz = 1, COLUMNS do
					local u = (bx * BLOCK + (ix - 0.5) * VOXEL) / BED - 0.5
					local v = (bz * BLOCK + (iz - 0.5) * VOXEL) / BED - 0.5
					local i, j = math.floor(u), math.floor(v)
					local p, q = u - i, v - j
					local top = (stored(i, j) * (1 - p) + stored(i + 1, j) * p) * (1 - q)
						+ (stored(i, j + 1) * (1 - p) + stored(i + 1, j + 1) * p) * q
					local wet = stored(math.round(u), math.round(v)) ~= DRY
					for iy = 1, layers do
						local fill = (top - base) / VOXEL - iy + 1
						if fill > 0 then
							a[iy][iz] = slot
							b[iy][iz] = math.min(fill, 1)
						end
						if fill < 1 and wet then
							c[iy][iz] = 1
						end
					end
				end
				index[ix], solid[ix], liquid[ix] = a, b, c
			end
			local corner = Vector3.new(x0, base, z0)
			terrain:WriteVoxelChannels(
				Region3.new(corner, corner + Vector3.new(BLOCK, -base, BLOCK)),
				VOXEL,
				{ SolidMaterialIndex = index, SolidOccupancy = solid, LiquidOccupancy = liquid }
			)
			terrain:FillBlock(
				CFrame.new(x0 + BLOCK / 2, base - THICK / 2, z0 + BLOCK / 2),
				Vector3.new(BLOCK, THICK, BLOCK),
				Enum.Material.Sand
			)
			breathe(`sea {bz}/{HALF * 2 / BLOCK}`)
		end
	end
	for ring = 1, HORIZON / SQUARE do
		local r = HALF + ring * SQUARE
		for along = -r, r - SQUARE, SQUARE do
			sea(along, -r, SQUARE)
			sea(along, r - SQUARE, SQUARE)
			sea(-r, along, SQUARE)
			sea(r - SQUARE, along, SQUARE)
		end
		breathe("open sea")
	end
end

-- ------------------------------------------------------------------ stand-in bridges, markers and light
local function floorAt(x: number, z: number): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { (Workspace :: any).World.Floor, Workspace.Terrain }
	params.IgnoreWater = true
	local hit = Workspace:Raycast(Vector3.new(x, 3000, z), Vector3.new(0, -4000, 0), params)
	return if hit then hit.Position.Y else DEEPEST
end

local function buildDecks(world: Instance, places: any): number
	local groups: { [string]: Model } = {}
	local count = 0
	local function part(size: Vector3, frame: CFrame, color: number)
		local p = Instance.new("Part")
		p.Anchored = true
		p.CanTouch = false
		p.Size, p.CFrame, p.Color = size, frame, rgb(color)
		p.Material = Enum.Material.SmoothPlastic
		local key = `Bridges_{frame.X // SQUARE}_{frame.Z // SQUARE}`
		groups[key] = groups[key] or group(key, false)
		p.Parent = groups[key]
		count += 1
	end
	local function deck(a: { number }, b: { number }, width: number)
		local p, q = Vector3.new(a[1], a[2], a[3]), Vector3.new(b[1], b[2], b[3])
		local run = (q - p).Magnitude
		if run < 1 then
			return
		end
		part(
			Vector3.new(width, 2, run + 1),
			CFrame.lookAt((p + q) / 2, q) * CFrame.new(0, -1, 0),
			0xAD6639
		)
		local ground = floorAt(q.X, q.Z)
		if ground < q.Y - 8 then
			for _, side in { -1, 1 } do
				local foot = CFrame.lookAt(p, q) * CFrame.new(side * (width / 2 - 1), 0, 0)
				local tall = math.min(q.Y - ground + 6, 120)
				part(Vector3.new(3, tall, 3), CFrame.new(foot.X, q.Y - tall / 2, foot.Z), 0x56332D)
			end
		end
	end
	for _, road in places.roads do
		local points, i = road.points, 1
		while i < #points do
			local j = math.min(i + 3, #points)
			local spans = false
			for k = i, j do
				spans = spans or points[k][4] == 1
			end
			if spans then
				deck(points[i], points[j], road.width - 4)
			end
			i = j
		end
	end
	for _, dock in places.docks do
		for i = 1, #dock - 3, 3 do
			deck(dock[i], dock[i + 3], 22)
		end
	end
	for _, model in groups do
		model.Parent = world
	end
	return count
end

local function buildMarkers(world: Instance, places: any)
	local function marker(kind: string, place: any, color: number, tall: number, seenFrom: number)
		local x, y, z = place.at[1], place.at[2], place.at[3]
		y = math.max(y, floorAt(x, z))
		local post = Instance.new("Part")
		post.Name = place.name
		post.Anchored = true
		post.Size = Vector3.new(4, tall, 4)
		post.CFrame = CFrame.new(x, y + tall / 2, z)
		post.Color = rgb(color)
		post.Material = Enum.Material.SmoothPlastic
		-- Towns and landmarks are modelled: only their name floats there. A post still marks an entrance site.
		local modelled = kind ~= "Entrance"
		post.Transparency = if modelled then 1 else 0
		post.CanCollide, post.CanQuery, post.CanTouch = false, false, false -- never in a player's way
		post.CastShadow = not modelled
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
			local place = { name = `Site {site.Id}`, at = { site.X, site.Y, site.Z } }
			marker("Entrance", place, 0xE4E4F4, 16, 600)
		end
	end
end

-- Plain daylight, saved with the place, until each biome has its own. Kept dim enough that the facets of sunlit snow
-- still differ from each other instead of all reaching white.
function WorldBuilder.light()
	Lighting.ClockTime = 15
	Lighting.GeographicLatitude = 28
	Lighting.GlobalShadows = true
	Lighting.Brightness = 1.7
	Lighting.Ambient = Color3.fromRGB(70, 76, 90)
	Lighting.OutdoorAmbient = Color3.fromRGB(88, 96, 112)
	Lighting.ColorShift_Top = Color3.fromRGB(12, 8, 0)
	Lighting.EnvironmentDiffuseScale = 0.4
	Lighting.EnvironmentSpecularScale = 0
	Lighting:ClearAllChildren()
	local air = Instance.new("Atmosphere")
	air.Density = 0.22
	air.Offset = 0.1
	air.Haze = 1
	air.Color = Color3.fromRGB(205, 222, 236)
	air.Decay = Color3.fromRGB(110, 140, 180)
	air.Parent = Lighting
end

function WorldBuilder.run(): string
	local data = ServerStorage:FindFirstChild("WorldData") :: any
	assert(data, "no packed data in this file: rebuild it (docs/world/OPEN_WORLD.md)")
	local started = os.clock()
	local old = Workspace:FindFirstChild("World")
	if old then
		old:Destroy()
	end
	local world = Instance.new("Folder")
	world.Name = "World"
	world.Parent = Workspace

	setMatt()
	buildSea(data.Seabed)
	local landTriangles, patches, footings = buildLand(world, data.Land)
	local placed, propTriangles, sets = 0, 0, {} :: { [string]: boolean }
	local places = HttpService:JSONDecode(joined(data.Places))
	local decks, clumps = 0, 0
	if data:FindFirstChild("Props") then
		placed, propTriangles, sets = buildProps(world, data.Props)
		clumps = buildGrass(world, data.Props, data.Grass, places.zones)
	end
	if not sets.bridges then
		decks = buildDecks(world, places)
	end
	buildMarkers(world, places)
	WorldBuilder.light()
	-- The packed copy has done its job, and the place opens and plays faster without it.
	data:Destroy()
	local note = string.format(
		"done in %.0fs: %d land triangles, %d floor patches, %d faces on wedges, %d props with %d triangles, %d kinds of grass, %d stand-in bridge parts",
		os.clock() - started,
		landTriangles,
		patches,
		footings,
		placed,
		propTriangles,
		clumps,
		decks
	)
	Workspace:SetAttribute("WorldBuild", note)
	return note
end

return WorldBuilder
