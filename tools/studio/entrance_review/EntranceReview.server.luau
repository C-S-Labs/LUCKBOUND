--!strict
-- Isolated owner test of discoverable entrances (build spec §7.12). Not part of the live game.
--
-- Real continent ground round three Verdant sites, one cliff-path passage at each, and a fresh procedural Verdant
-- dungeon behind it every time a player approaches. The client slides itself across the seam (EntranceSlide); this
-- script decides when a dungeon is ready and sends back anyone who arrives inside without having walked in.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local GameConfig = require(Root.Core.GameConfig) :: any
local EntranceCore = require(Root.Core.EntranceCore) :: any
local ExpeditionCore = require(Root.Core.ExpeditionCore) :: any
local AssetManifest = require(Root.Content.AssetManifest) :: any
local AssetPreparation = require(Root.Util.AssetPreparation) :: any
local ChunkCore = require(Root.Util.ChunkCore) :: any
local ChunkLoader = require(Root.Util.ChunkLoader) :: any
local Chunks = require(Root.Content.Chunks) :: any
local Worlds = require(Root.Content.Worlds) :: any
local WorldSites = require(Root.Content.WorldSites) :: any
local ReviewTerrain = require(ServerScriptService.ReviewTerrain) :: any

local cfg = GameConfig.WorldEntrance
local WORLD = "VERDANT_VALLEY"
local ORDER = { "V0", "V1", "V3" }
local VOXEL = 4
local STYLE: { [string]: { any } } = {
	FLOOR = { Color3.fromRGB(104, 142, 74), Enum.Material.Grass },
	TREAD = { Color3.fromRGB(201, 178, 134), Enum.Material.Ground },
	EDGE = { Color3.fromRGB(124, 164, 84), Enum.Material.Grass },
	WALL = { Color3.fromRGB(126, 121, 112), Enum.Material.Slate },
	OUTCROP = { Color3.fromRGB(112, 108, 101), Enum.Material.Rock },
	PLUG = { Color3.fromRGB(96, 92, 88), Enum.Material.Rock },
}

local seeds = Random.new()
-- The game's own fast loading path: shared templates, six workers.
local assets = AssetPreparation.new(AssetManifest, GameConfig.Expedition)
local world = Instance.new("Folder")
world.Name = "EntranceReview"
world.Parent = workspace
-- Clients read each site's numbers from here and rebuild the same passage.
local siteFolder = Instance.new("Folder")
siteFolder.Name = "EntranceSites"
siteFolder.Parent = ReplicatedStorage

local function part(
	name: string,
	size: Vector3,
	frame: CFrame,
	look: { any },
	solid: boolean,
	parent: Instance
): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = solid
	p.CanTouch = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.Size = size
	p.CFrame = frame
	p.Color = look[1]
	p.Material = look[2]
	p.Parent = parent
	return p
end

--- One copy of the passage. `plugAt` closes the end nobody should reach.
local function buildPassage(passage: any, origin: Vector3, plugAt: string, parent: Instance)
	local model = Instance.new("Model")
	model.Name = "Passage"
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local frame = CFrame.new(origin) * CFrame.Angles(0, ChunkCore.yawRadians(passage.Quarter), 0)
	for _, block in passage.Blocks do
		part(
			block.Kind,
			Vector3.new(block.SX, block.SY, block.SZ),
			frame * CFrame.new(block.X, block.Y, block.Z) * CFrame.Angles(0, block.Yaw, 0),
			STYLE[block.Kind],
			block.Solid,
			model
		)
	end
	local index = if plugAt == "EXIT" then #passage.Centre else 1
	local a, b = passage.Edges[-1][index], passage.Edges[1][index]
	local middle =
		Vector3.new((a.X + b.X) / 2, cfg.WallHeight / 2 - cfg.FloorThickness, (a.Z + b.Z) / 2)
	local width = Vector3.new(a.X - b.X, 0, a.Z - b.Z)
	part(
		"PLUG",
		Vector3.new(width.Magnitude + 8, cfg.WallHeight, 4),
		frame * CFrame.new(middle) * CFrame.Angles(0, math.atan2(-width.Z, width.X), 0),
		STYLE.PLUG,
		true,
		model
	)
	model.Parent = parent
end

local function buildGround(siteId: string, passage: any, origin: Vector3)
	local patch = ReviewTerrain[siteId]
	local rows, columns = #patch.Heights, #patch.Heights[1]
	local spanX, spanZ = (columns - 1) * patch.Cell, (rows - 1) * patch.Cell
	local function natural(x: number, z: number): number
		local u = math.clamp((x - patch.MinX) / patch.Cell, 0, columns - 1.001)
		local v = math.clamp((z - patch.MinZ) / patch.Cell, 0, rows - 1.001)
		local i, j = math.floor(u), math.floor(v)
		local fu, fv = u - i, v - j
		local top = patch.Heights[j + 1][i + 1] * (1 - fu) + patch.Heights[j + 1][i + 2] * fu
		local low = patch.Heights[j + 2][i + 1] * (1 - fu) + patch.Heights[j + 2][i + 2] * fu
		return top * (1 - fv) + low * fv
	end
	local minHeight, maxHeight = math.huge, -math.huge
	for _, row in patch.Heights do
		for _, h in row do
			minHeight, maxHeight = math.min(minHeight, h), math.max(maxHeight, h)
		end
	end
	local floorY = math.floor((minHeight - 24) / VOXEL) * VOXEL
	local topY = math.ceil((math.max(maxHeight, origin.Y + cfg.ShoulderHeight) + 8) / VOXEL) * VOXEL
	local layers = (topY - floorY) / VOXEL
	-- Written in tiles: one WriteVoxels call has a size limit.
	local TILE = 256
	for tileX = 0, spanX - 1, TILE do
		for tileZ = 0, spanZ - 1, TILE do
			local sizeX, sizeZ = math.min(TILE, spanX - tileX), math.min(TILE, spanZ - tileZ)
			local nx, nz = sizeX / VOXEL, sizeZ / VOXEL
			local materials, occupancy = {}, {}
			for ix = 1, nx do
				local ml, ol = {}, {}
				for iy = 1, layers do
					ml[iy], ol[iy] = table.create(nz, Enum.Material.Air), table.create(nz, 0)
				end
				for iz = 1, nz do
					local x = patch.MinX + tileX + (ix - 0.5) * VOXEL
					local z = patch.MinZ + tileZ + (iz - 0.5) * VOXEL
					local lx, lz = EntranceCore.toLocal(passage, x - origin.X, z - origin.Z)
					local base = natural(x, z)
					local h = EntranceCore.ground(passage, lx, lz, base - origin.Y, cfg) + origin.Y
					local trail = math.huge
					for t = 1, #patch.Trail - 1 do
						local a, b = patch.Trail[t], patch.Trail[t + 1]
						local dx, dz = b[1] - a[1], b[2] - a[2]
						local k = math.clamp(
							((x - a[1]) * dx + (z - a[2]) * dz) / (dx * dx + dz * dz),
							0,
							1
						)
						trail = math.min(
							trail,
							math.sqrt((x - a[1] - dx * k) ^ 2 + (z - a[2] - dz * k) ^ 2)
						)
					end
					local skin = if h > base + 6
						then Enum.Material.Rock
						elseif trail < 7 then Enum.Material.Ground
						else Enum.Material.Grass
					for iy = 1, layers do
						local fill = math.clamp((h - (floorY + (iy - 1) * VOXEL)) / VOXEL, 0, 1)
						if fill > 0 then
							ml[iy][iz], ol[iy][iz] = skin, fill
						end
					end
				end
				materials[ix], occupancy[ix] = ml, ol
			end
			local corner = Vector3.new(patch.MinX + tileX, floorY, patch.MinZ + tileZ)
			local region = Region3.new(corner, corner + Vector3.new(sizeX, topY - floorY, sizeZ))
			workspace.Terrain:WriteVoxels(region, VOXEL, materials, occupancy)
			task.wait()
		end
	end
end

type Site = {
	Id: string,
	Passage: any,
	Surface: Vector3, -- world origin of the surface copy
	Dungeon: Vector3, -- world origin of the dungeon copy
	Start: CFrame,
	Info: Configuration,
	Stage: Instance?,
	Building: boolean,
	EmptySince: number?,
	Run: number,
}
local sites: { [string]: Site } = {}
-- Server's own record of who is inside which dungeon.
local inside: { [Player]: string } = {}
local lastSurface: { [Player]: Vector3 } = {}
-- Being moved by this script. Checks wait until the client's own position has caught up.
local moving: { [Player]: boolean } = {}
-- When an arrival was first seen. The server sees a slide as a blur of in-between points, not one jump, so an arrival
-- is judged only once it has had time to settle.
local arriving: { [Player]: number } = {}

local function send(player: Player, frame: CFrame)
	if moving[player] then
		return
	end
	moving[player] = true
	pcall(function()
		player:RequestStreamAroundAsync(frame.Position, 5)
	end)
	local character = player.Character
	if character and character.PrimaryPart then
		character.PrimaryPart.AssemblyLinearVelocity = Vector3.zero
		character:PivotTo(frame)
	end
	inside[player] = nil
	arriving[player] = nil
	task.wait(cfg.SettleSeconds)
	lastSurface[player] = nil
	moving[player] = nil
end

local function prompt(parent: BasePart, text: string, action: (Player) -> ())
	local p = Instance.new("ProximityPrompt")
	p.ActionText = text
	p.ObjectText = "Entrance review"
	p.RequiresLineOfSight = false
	p.MaxActivationDistance = 12
	p.Parent = parent
	p.Triggered:Connect(action)
end

local function sign(position: Vector3, text: string, parent: Instance): Part
	local post = part(
		"Sign",
		Vector3.new(3, 6, 1),
		CFrame.new(position),
		{ Color3.fromRGB(94, 68, 44), Enum.Material.Wood },
		true,
		parent
	)
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(260, 60)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 5, 0)
	gui.MaxDistance = 90
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 0.35
	label.BackgroundColor3 = Color3.new(0, 0, 0)
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextScaled = true
	label.Text = text
	label.Parent = gui
	gui.Parent = post
	return post
end

local function goHome(player: Player, site: Site)
	send(player, site.Start)
end

local function buildDungeon(site: Site)
	site.Building = true
	local started = os.clock()
	local seed = seeds:NextInteger(1, 2147483646)
	local definition = Worlds[WORLD]
	local ok, layout = ChunkCore.assembleWithRetry(Chunks, {
		WorldId = WORLD,
		PathLength = ExpeditionCore.pathLengthFor(definition, GameConfig),
		IncludeSide = GameConfig.Expedition.IncludeSide,
		BranchLength = GameConfig.Expedition.BranchLength,
		MaxRepeats = GameConfig.Expedition.MaxRepeats,
		Generation = definition.Generation,
	}, function(attempt)
		return ExpeditionCore.streamFor(seed, attempt)
	end, GameConfig.Expedition.AssemblyAttempts)
	local rebased, reason
	if ok then
		rebased, reason = EntranceCore.rebase(layout, Chunks, site.Passage, ChunkCore.worldSocket)
	else
		reason = tostring(layout)
	end
	if not rebased then
		warn(`[EntranceReview] {site.Id} seed {seed} failed: {reason}`)
		site.Building = false
		return
	end
	rebased.Seed = seed
	site.Run += 1
	ChunkLoader.prepare(rebased, Chunks, assets)
	local result =
		ChunkLoader.build(rebased, Chunks, site.Dungeon, world, `{site.Id}_Dungeon`, assets)
	buildPassage(site.Passage, site.Dungeon, "MOUTH", result.Model)
	for _, folder in result.Model:GetChildren() do
		if folder:GetAttribute("Role") == "BOSS" then
			local centre = folder:GetAttribute("Centre") :: Vector3
			local ray = workspace:Raycast(centre + Vector3.new(0, 60, 0), Vector3.new(0, -120, 0))
			local post = sign(
				(if ray then ray.Position else centre) + Vector3.new(0, 3, 0),
				"End of the dungeon",
				result.Model
			)
			prompt(post, `Return to {site.Id}`, function(player)
				goHome(player, site)
			end)
		end
	end
	site.Stage = result.Model
	site.EmptySince = nil
	site.Building = false
	site.Info:SetAttribute("Seed", seed)
	site.Info:SetAttribute("Ready", true)
	print(
		string.format(
			"[EntranceReview] %s run %d seed %d: %d pieces, %d mesh, %d blockout, %.2fs",
			site.Id,
			site.Run,
			seed,
			#rebased.Chunks,
			result.UsedMeshes,
			result.FloorCount,
			os.clock() - started
		)
	)
end

local function dropDungeon(site: Site)
	site.Info:SetAttribute("Ready", false)
	if site.Stage then
		site.Stage:Destroy()
		site.Stage = nil
	end
	site.EmptySince = nil
end

local spawnPad = Instance.new("SpawnLocation")
spawnPad.Anchored = true
spawnPad.Size = Vector3.new(12, 1, 12)
spawnPad.Neutral = true
spawnPad.Transparency = 0.6
spawnPad.CanCollide = false

for slot, id in ORDER do
	local row = WorldSites[id]
	local passage = EntranceCore.passage(row.Yaw, cfg)
	-- The survey point is the mouth; the passage's own origin is its first bend.
	local cx, cz = EntranceCore.toWorld(passage, passage.Contact.X, passage.Contact.Z)
	local surface = Vector3.new(row.X - cx, row.Y, row.Z - cz)
	local e = GameConfig.Expedition
	local dungeon = e.StageOrigin + Vector3.new((slot - 1) * e.StageSpacing, 0, 0)
	buildGround(id, passage, surface)
	buildPassage(passage, surface, "EXIT", world)

	local info = Instance.new("Configuration")
	info.Name = id
	info:SetAttribute("Yaw", row.Yaw)
	info:SetAttribute("Surface", surface)
	info:SetAttribute("Dungeon", dungeon)
	info:SetAttribute("Ready", false)
	info.Parent = siteFolder

	-- Start back along the surveyed trail, facing the mouth.
	local trail = ReviewTerrain[id].Trail
	local mouth = Vector3.new(row.X, row.Y, row.Z)
	local from = mouth - Vector3.new(-math.sin(row.Yaw), 0, -math.cos(row.Yaw)) * 90
	for _, point in trail do
		local p = Vector3.new(point[1], row.Y, point[2])
		local away = (p - mouth).Magnitude
		if away > 90 and away < 220 then
			from = p
		end
	end
	local hit = workspace:Raycast(from + Vector3.new(0, 300, 0), Vector3.new(0, -900, 0))
	local ground = if hit then hit.Position else from
	local start =
		CFrame.lookAt(ground + Vector3.new(0, 4, 0), Vector3.new(mouth.X, ground.Y + 4, mouth.Z))
	sites[id] = {
		Id = id,
		Passage = passage,
		Surface = surface,
		Dungeon = dungeon,
		Start = start,
		Info = info,
		Building = false,
		Run = 0,
	}
end
for index, id in ORDER do
	local site = sites[id]
	local nextSite = sites[ORDER[index % #ORDER + 1]]
	local beside = (site.Start * CFrame.new(10, -1, -6)).Position
	local post = sign(beside, `Site {id}. Follow the trail into the rocks.`, world)
	prompt(post, `Go to site {nextSite.Id}`, function(player)
		goHome(player, nextSite)
	end)
end
spawnPad.CFrame = sites[ORDER[1]].Start * CFrame.new(0, -3.5, 0)
spawnPad.Parent = world

local function onCharacter(player: Player, character: Model)
	inside[player] = nil
	lastSurface[player] = nil
	moving[player] = nil
	local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
	if not humanoid or not character:WaitForChild("HumanoidRootPart", 10) then
		return
	end
	humanoid.WalkSpeed = GameConfig.Scale.WalkSpeed
	humanoid.Died:Once(function()
		task.wait(3)
		if player.Parent then
			player:LoadCharacter()
		end
	end)
	send(player, sites[ORDER[1]].Start)
end
-- The place has CharacterAutoLoads off: nobody spawns until the ground is there.
local function onPlayer(player: Player)
	player.CharacterAdded:Connect(function(character)
		onCharacter(player, character)
	end)
	player:LoadCharacter()
end
Players.PlayerAdded:Connect(onPlayer)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayer, player)
end
Players.PlayerRemoving:Connect(function(player)
	inside[player] = nil
	lastSurface[player] = nil
	moving[player] = nil
	arriving[player] = nil
end)

RunService.Heartbeat:Connect(function()
	local near: { [string]: boolean } = {}
	for _, player in Players:GetPlayers() do
		local root = player.Character and player.Character.PrimaryPart
		if not root or moving[player] then
			continue
		end
		local position = root.Position
		local current = inside[player]
		if position.Y < -200 then
			task.spawn(goHome, player, sites[current or ORDER[1]])
			continue
		end
		-- Which dungeon the player is standing in, by position alone.
		local at: Site? = nil
		for _, site in sites do
			if
				position.Y > site.Dungeon.Y - 2000
				and math.abs(position.X - site.Dungeon.X)
					< GameConfig.Expedition.StageSpacing / 2
			then
				at = site
			end
			if (position - site.Surface).Magnitude < cfg.PrepareStuds then
				near[site.Id] = true
			end
		end
		if at then
			local site = at :: Site
			if current ~= site.Id then
				-- Newly inside: only believable from just the other side of this seam.
				local last = lastSurface[player]
				local expected = position - site.Dungeon + site.Surface
				local walked = site.Info:GetAttribute("Ready") == true
					and last ~= nil
					and (last - expected).Magnitude < cfg.SlideSlackStuds
				arriving[player] = arriving[player] or os.clock()
				if walked then
					inside[player] = site.Id
					arriving[player] = nil
				elseif os.clock() - arriving[player] > cfg.SettleSeconds then
					arriving[player] = nil
					warn(
						`[EntranceReview] {player.Name} appeared in {site.Id} without walking in; sent back`
					)
					task.spawn(goHome, player, site)
				end
			elseif position.Y < site.Dungeon.Y - cfg.FallStuds then
				-- Leaving also passes through here for a moment while it is smoothed; a real fall lasts.
				arriving[player] = arriving[player] or os.clock()
				if os.clock() - arriving[player] > cfg.SettleSeconds then
					task.spawn(goHome, player, site)
				end
			else
				arriving[player] = nil
			end
		else
			-- A step no walker could take is a slide being smoothed, not a place they stood, unless they stay there.
			local last = lastSurface[player]
			local stepped = last ~= nil and (position - last).Magnitude >= cfg.SlideSlackStuds
			if stepped then
				arriving[player] = arriving[player] or os.clock()
			end
			if not stepped or os.clock() - arriving[player] > cfg.SettleSeconds then
				lastSurface[player] = position
				arriving[player] = nil
				inside[player] = nil
			end
		end
	end
	for _, site in sites do
		local occupied = false
		for _, id in inside do
			occupied = occupied or id == site.Id
		end
		if occupied or near[site.Id] then
			site.EmptySince = nil
			if near[site.Id] and not site.Stage and not site.Building then
				site.Building = true
				task.spawn(function()
					local ok, err = pcall(buildDungeon, site)
					if not ok then
						warn(`[EntranceReview] {site.Id} failed to build: {err}`)
						dropDungeon(site)
						site.Building = false
					end
				end)
			end
		elseif site.Stage then
			site.EmptySince = site.EmptySince or os.clock()
			if os.clock() - (site.EmptySince :: number) > cfg.EmptySeconds then
				dropDungeon(site)
			end
		end
	end
end)

print("[EntranceReview] three Verdant sites ready")
