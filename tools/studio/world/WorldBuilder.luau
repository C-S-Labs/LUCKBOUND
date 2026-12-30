--!strict
--!native
-- Builds the continent once, in Studio's edit mode, for owner review. Not part of the live game; nothing is uploaded.
--
--     require(game.ServerStorage.WorldBuilder).run()
--
-- Takes about five minutes; Workspace's WorldBuild attribute shows progress. The visible land and props are the Blender
-- meshes, made here from the packed data (tools/build_world.py) and kept in the saved place as DataModel content. Players
-- walk on wedges laid under them in play (WorldFloor.luau). Roblox terrain is only the sea and its floor: Roblox simplifies distant
-- terrain, so terrain close under the mesh breaks through it from a few hundred studs away (seen 2026-12-23).
-- 16,384 studs square, sea level at Y = 0.

local AssetService = game:GetService("AssetService")
local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local MaterialService = game:GetService("MaterialService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local EntranceCatalogue = require(ReplicatedStorage.Luckbound.Content.Entrances) :: any
local WorldSites = require(ReplicatedStorage.Luckbound.Content.WorldSites) :: any

local WorldMesh = require(ReplicatedStorage.WorldMesh)

local joined, unpackBytes = WorldMesh.joined, WorldMesh.unpackBytes
local read, editable, partOf, make =
	WorldMesh.read, WorldMesh.editable, WorldMesh.partOf, WorldMesh.make
local MATT = WorldMesh.MATT

local WorldBuilder = {}

local HALF, SQUARE = 8192, 1024 -- half the continent, and one land tile
local VOXEL, BLOCK = 4, 128 -- terrain is written one block at a time
local COLUMNS = BLOCK / VOXEL
local BED, DRY = 16, 0 -- studs between stored sea floor heights, and the value for ground with no sea near it
local THICK = 64 -- solid ground kept under every surface: thinner terrain can vanish when streamed
local DEEPEST = -160 -- open sea floor
local HORIZON = 4096 -- plain sea past the surveyed square, so no edge shows from shore
local SEABED_LOOK = { Enum.Material.Sand, 0xC9BE94 }
local GUARD = 6 -- studs of unseen wall along a bridge or dock, one of them below the deck
local AT_ONCE = 6 -- land tiles in work together
local FAR = 90 -- props at least this big in any direction are never streamed out

local function rgb(hex: number): Color3
	return Color3.fromRGB(
		bit32.rshift(hex, 16),
		bit32.band(bit32.rshift(hex, 8), 255),
		bit32.band(hex, 255)
	)
end

-- ------------------------------------------------------------------ packed data

local clock = os.clock()
local function breathe(note: string)
	if os.clock() - clock > 0.25 then
		Workspace:SetAttribute("WorldBuild", note)
		task.wait()
		clock = os.clock()
	end
end

-- ------------------------------------------------------------------ meshes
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

local function buildLand(world: Instance, source: Instance): number
	local land, floor = group("Land", true), Instance.new("Folder")
	floor.Name = "Floor" -- filled round each player in play, from the tiles kept in WorldLand (WorldFloor)
	land.Parent, floor.Parent = world, world
	local kept = ReplicatedStorage:FindFirstChild("WorldLand")
	if kept then
		kept:Destroy()
	end
	kept = Instance.new("Folder")
	kept.Name = "WorldLand"
	kept.Parent = ReplicatedStorage
	local triangles = 0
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
				part.CanCollide, part.CanQuery = false, false -- players stand on WorldFloor
				part.Position = shape.centre
				part.Parent = land
				triangles += #shape.faces
				local i, j = string.match(folder.Name, "^land_x(%d+)_z(%d+)$")
				folder.Name = `{tonumber(i) :: number - 8}_{tonumber(j) :: number - 8}`
				folder.Parent = kept
				part:SetAttribute("Mesh", `WorldLand/{folder.Name}`)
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
	return triangles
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
				local solid, look = plan.meshes[place.mesh].solid, plan.meshes[place.mesh]
				local folder = (set :: any)[place.mesh]
				folder:SetAttribute("Smooth", look.smooth) -- the player's side reads it too
				local shape = read(folder)
				local part = make(
					editable(shape),
					if solid
						then Enum.CollisionFidelity.PreciseConvexDecomposition
						else Enum.CollisionFidelity.Box
				)
				part.Name = place.mesh
				part:SetAttribute("Mesh", `WorldModels/{set.Name}/{place.mesh}`)
				if string.sub(place.mesh, -5) == "_GLOW" then
					part.Material, part.MaterialVariant = Enum.Material.Neon, ""
				elseif look.surface then
					part.Material, part.MaterialVariant = (Enum.Material :: any)[look.surface], ""
				end
				part.Transparency = look.clear or 0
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
			for _, wall in mesh.walls or {} do
				local from = part.CFrame * (Vector3.new(wall[1], wall[2], wall[3]) - entry[2])
				local to = part.CFrame * (Vector3.new(wall[4], wall[5], wall[6]) - entry[2])
				local guard = Instance.new("Part")
				guard.Name = "Guard"
				guard.Anchored, guard.CanTouch, guard.CastShadow = true, false, false
				guard.Transparency = 1
				guard.Size = Vector3.new(1, GUARD, (to - from).Magnitude + 0.5)
				guard.CFrame = CFrame.lookAt((from + to) / 2, to) * CFrame.new(0, GUARD / 2 - 1, 0)
				guard.Parent = model
			end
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
				part:SetAttribute("Mesh", `WorldModels/{set.Name}/{name}`)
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

-- Plain outlines of the towns proposed in docs/world/WORLD_FRAMEWORK.md (tools/build_world_plan.py). WorldReview swaps them
-- with today's towns.
local function buildPlan(world: Instance, plan: any)
	local folder = Instance.new("Folder")
	folder.Name = "Plan"
	local groups: { [string]: Model } = {}
	for _, item in plan.items do
		local model = groups[item.g]
		if not model then
			model = group(item.g, false)
			model.Parent = folder
			groups[item.g] = model
		end
		local part = Instance.new("Part")
		part.Name = if item.n ~= "" then item.n else item.k
		part.Anchored, part.CanTouch = true, false
		part.Size = Vector3.new(item.s[1], item.s[2], item.s[3])
		part.CFrame = CFrame.new(item.at[1], item.at[2], item.at[3])
			* CFrame.Angles(0, math.rad(item.yaw), 0)
		part.Color = Color3.fromHex(plan.colors[item.k])
		part.Material = Enum.Material.SmoothPlastic
		local glow = plan.glow[item.k]
		if glow then
			part.Material, part.Transparency, part.CastShadow = Enum.Material.Neon, glow, false
		end
		part.CanCollide = item.k ~= "water" and item.k ~= "mouth" and item.k ~= "beam"
		if item.see > 0 then
			local gui = Instance.new("BillboardGui")
			gui.Size = UDim2.fromOffset(150, 26)
			gui.StudsOffsetWorldSpace = Vector3.new(0, item.s[2] / 2 + 5, 0)
			gui.MaxDistance = item.see
			gui.AlwaysOnTop = item.see > 500
			local label = Instance.new("TextLabel")
			label.Size = UDim2.fromScale(1, 1)
			label.BackgroundTransparency = 1
			label.TextColor3 = Color3.new(1, 1, 1)
			label.TextStrokeTransparency = 0.2
			label.TextScaled = true
			label.Text = item.n
			label.Parent = gui
			gui.Parent = part
		end
		part.Parent = model
	end
	folder:SetAttribute("Towns", HttpService:JSONEncode(plan.towns))
	folder.Parent = world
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
		gui.Size = if modelled then UDim2.fromOffset(200, 40) else UDim2.fromOffset(300, 70)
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
			local list = {}
			for _, entrance in EntranceCatalogue do
				if table.find(entrance.Candidates, site.Id) then
					table.insert(list, entrance.Name)
				end
			end
			local choices = if #list == 0
				then "spare spot"
				else `one of: {table.concat(list, ", ")}`
			local place = { name = `Site {site.Id}: {choices}`, at = { site.X, site.Y, site.Z } }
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

-- Review tool, run before run() while the packed data is still here: solid models whose collision, as Studio works it out,
-- blocks open space a player would try to walk through. Level rays at walking height are compared with the real shape.
function WorldBuilder.strays(): string
	local random = Random.new(7)
	local found, tested = {}, 0
	for _, set in (ServerStorage :: any).WorldData.Props:GetChildren() do
		local plan = HttpService:JSONDecode(joined(set.Placements))
		for name, about in plan.meshes do
			if not about.solid or about.blades or about.stand_in then
				continue
			end
			local shape = read(set[name])
			local mesh = editable(shape)
			local part =
				partOf(Content.fromObject(mesh), Enum.CollisionFidelity.PreciseConvexDecomposition)
			part.Position = Vector3.new(0, 5000, 0)
			part.Parent = Workspace
			local params = RaycastParams.new()
			params.FilterType = Enum.RaycastFilterType.Include
			params.FilterDescendantsInstances = { part }
			local size = part.Size
			local hits, wrong, worst = 0, 0, 0
			for _ = 1, math.clamp(math.floor(math.max(size.X, size.Z) * 2), 30, 240) do
				local from = Vector3.new(
					random:NextNumber(-0.5, 0.5) * size.X,
					-size.Y / 2 + random:NextNumber(0.1, 0.9) * math.min(size.Y, 14),
					random:NextNumber(-0.5, 0.5) * size.Z
				)
				local turn = random:NextNumber(0, 2 * math.pi)
				local way = Vector3.new(math.cos(turn), 0, math.sin(turn)) * 80
				local hit = Workspace:Raycast(part.Position + from, way, params)
				if hit then
					hits += 1
					local _, at = mesh:RaycastLocal(from, way)
					local seen = if at then (at - from).Magnitude else 80
					if seen - hit.Distance > 2.5 then
						wrong += 1
						worst = math.max(worst, seen - hit.Distance)
					end
				end
			end
			part:Destroy()
			mesh:Destroy()
			tested += 1
			if hits > 5 and wrong / hits > 0.15 then
				table.insert(found, { name, wrong / hits, worst, math.max(size.X, size.Z) })
			end
			breathe(`strays {set.Name} {name}`)
		end
	end
	table.sort(found, function(a, b)
		return a[2] * a[4] > b[2] * b[4]
	end)
	local lines = { `{#found} of {tested} solid models` }
	for _, row in found do
		table.insert(
			lines,
			string.format("%s %.0f%% worst %.0f size %.0f", row[1], row[2] * 100, row[3], row[4])
		)
	end
	return table.concat(lines, "\n")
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
	local landTriangles = buildLand(world, data.Land)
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
	if data:FindFirstChild("Plan") then
		buildPlan(world, HttpService:JSONDecode(joined(data.Plan)))
	end
	WorldBuilder.light()
	-- The shapes stay for WorldModels.client.luau; the rest of the packed copy has done its job.
	local models = ReplicatedStorage:FindFirstChild("WorldModels")
	if models then
		models:Destroy()
	end
	if data:FindFirstChild("Props") then
		for _, set in data.Props:GetChildren() do
			set.Placements:Destroy()
		end
		data.Props.Name = "WorldModels"
		data.WorldModels.Parent = ReplicatedStorage
	end
	data:Destroy()
	local note = string.format(
		"done in %.0fs: %d land triangles, %d props with %d triangles, %d kinds of grass, %d stand-in bridge parts",
		os.clock() - started,
		landTriangles,
		placed,
		propTriangles,
		clumps,
		decks
	)
	Workspace:SetAttribute("WorldBuild", note)
	return note
end

return WorldBuilder
