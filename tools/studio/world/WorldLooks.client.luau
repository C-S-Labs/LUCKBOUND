--!strict
-- Review place only: dresses the copies WorldLooks.server.luau sets out. One mesh can carry only one material, so each shape
-- is taken apart by face colour (wall, floor, roof, paint, gold, pane) and every group gets a surface of its own. The copy
-- itself stays as unseen collision. The fourth look adds glass, lights that cast shadows, and more motion.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local WorldMesh = require(ReplicatedStorage:WaitForChild("WorldMesh")) :: any

local M = Enum.Material
type Surface = { material: Enum.Material, clear: number? }
local SURFACES: { [number]: { [string]: Surface } } = {
	[2] = {
		Wall = { material = M.Plaster },
		Floor = { material = M.Limestone },
		Roof = { material = M.RoofShingles },
		Paint = { material = M.Wood },
		Gold = { material = M.Metal },
		Pane = { material = M.SmoothPlastic },
	},
	[3] = {
		Wall = { material = M.Slate },
		Floor = { material = M.Cobblestone },
		Roof = { material = M.ClayRoofTiles },
		Paint = { material = M.WoodPlanks },
		Gold = { material = M.CorrodedMetal },
		Pane = { material = M.SmoothPlastic },
	},
	[4] = {
		Wall = { material = M.Marble },
		Floor = { material = M.Marble },
		Roof = { material = M.CeramicTiles },
		Paint = { material = M.Wood },
		Gold = { material = M.Metal },
		Pane = { material = M.Glass, clear = 0.35 },
	},
}
local PANE = Color3.fromHex("E9AE5E")
local NEAR = 260 -- studs from the row within which metal and glass may reflect the sky
local WARM, COOL = Color3.fromRGB(255, 176, 92), Color3.fromRGB(96, 214, 255)

local function kindOf(color: Color3, name: string): string
	local hue, strength = color:ToHSV()
	if
		math.abs(color.R - PANE.R) + math.abs(color.G - PANE.G) + math.abs(color.B - PANE.B) < 0.03
	then
		return "Pane"
	elseif strength > 0.5 and hue > 0.08 and hue < 0.16 then
		return "Gold"
	elseif strength > 0.4 then
		return if string.find(name, "ROOF") or name == "WU_MAGES" then "Roof" else "Paint"
	end
	return if string.sub(name, -5) == "_BASE" then "Floor" else "Wall"
end

local CRYSTAL = {
	points = {
		Vector3.new(0, 2.4, 0),
		Vector3.new(0.9, 0, 0),
		Vector3.new(0, 0, 0.9),
		Vector3.new(-0.9, 0, 0),
		Vector3.new(0, 0, -0.9),
		Vector3.new(0, -2.4, 0),
	},
	faces = {
		{ 1, 3, 2 },
		{ 1, 4, 3 },
		{ 1, 5, 4 },
		{ 1, 2, 5 },
		{ 6, 2, 3 },
		{ 6, 3, 4 },
		{ 6, 4, 5 },
		{ 6, 5, 2 },
	},
	colors = table.create(8, Color3.new(1, 1, 1)),
}

type Group = { part: MeshPart, offset: Vector3, size: Vector3 }
local cut: { [string]: { [string]: Group } } = {}

-- The shape's groups, each a mesh round its own middle.
local function groupsOf(key: string, name: string): { [string]: Group }
	if cut[key] then
		return cut[key]
	end
	local folder: Instance = ReplicatedStorage
	for _, step in string.split(key, "/") do
		folder = folder:WaitForChild(step)
	end
	local shape = WorldMesh.read(folder)
	local kinds: { [string]: any } = {}
	for i, face in shape.faces do
		local kind = kindOf(shape.colors[i], name)
		local group = kinds[kind]
		if not group then
			group = {
				points = {},
				faces = {},
				colors = {},
				index = {},
				low = Vector3.one * math.huge,
				high = Vector3.one * -math.huge,
			}
			kinds[kind] = group
		end
		local corners = {}
		for c, number in face do
			local index = group.index[number]
			if not index then
				local point = shape.points[number]
				table.insert(group.points, point)
				index = #group.points
				group.index[number] = index
				group.low, group.high = group.low:Min(point), group.high:Max(point)
			end
			corners[c] = index
		end
		table.insert(group.faces, corners)
		table.insert(group.colors, shape.colors[i])
	end
	local out: { [string]: Group } = {}
	for kind, group in kinds do
		local middle = (group.low + group.high) / 2
		for i, point in group.points do
			group.points[i] = point - middle
		end
		local part = WorldMesh.make(WorldMesh.editable(group), Enum.CollisionFidelity.Box)
		part.CanCollide, part.CanQuery = false, false
		out[kind] = { part = part, offset = middle, size = part.Size }
	end
	cut[key] = out
	return out
end

local function dress(part: MeshPart, look: number)
	local key = part:GetAttribute("Mesh") :: string?
	if not key then
		return
	end
	-- Whole-mesh pieces that move keep one surface, which the server chose.
	if
		part:GetAttribute("Anim")
		or string.sub(part.Name, -5) == "_GLOW"
		or string.find(part.Name, "AWNING") -- cloth
		or part.Material ~= M.SmoothPlastic
	then
		return
	end
	local name = part.Name
	local groups = groupsOf(key, name)
	if not part.Parent then
		return -- streamed out again
	end
	local all, least = Vector3.zero, Vector3.one * math.huge
	for _, group in groups do
		all = all:Max(group.offset + group.size / 2)
		least = least:Min(group.offset - group.size / 2)
	end
	local scale = part.Size.Y / (all.Y - least.Y)
	for kind, group in groups do
		local surface = SURFACES[look][kind]
		local piece = group.part:Clone()
		piece.Name = kind
		piece.Material, piece.MaterialVariant = surface.material, ""
		piece.Transparency = surface.clear or 0
		piece.Size = group.size * scale
		piece.CFrame = part.CFrame * CFrame.new(group.offset * scale)
		piece.CastShadow = part.CastShadow
		piece.Parent = part
	end
	part.Transparency = 1
	part.CastShadow = false
end

-- ------------------------------------------------------------------ the fourth look
local function lamp(
	at: Vector3,
	color: Color3,
	bright: number,
	range: number,
	parent: Instance
): PointLight
	local post = Instance.new("Attachment")
	post.Name = "Lamp"
	post.WorldPosition = at
	local light = Instance.new("PointLight")
	light.Color, light.Brightness, light.Range, light.Shadows = color, bright, range, true
	light.Parent = post
	post.Parent = parent
	return light
end
local function sparks(at: Instance, look: { [string]: any })
	local e = Instance.new("ParticleEmitter")
	e.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	e.LightEmission = 1
	for key, value in look do
		(e :: any)[key] = value
	end
	e.Parent = at
end

local steps: { (t: number) -> () } = {}
local function liven(model: Model)
	local at = model:GetAttribute("At") :: CFrame
	local shop = model:GetAttribute("Row") == 1
	local anchor = Instance.new("Part")
	anchor.Name = "Live"
	anchor.Anchored, anchor.CanCollide, anchor.CanQuery, anchor.Transparency = true, false, false, 1
	anchor.Size, anchor.CFrame = Vector3.one, at
	anchor.Parent = model

	local warm = lamp(
		at * Vector3.new(0, 9.5, if shop then 2 else 0),
		WARM,
		2.2,
		if shop then 26 else 34,
		anchor
	)
	table.insert(steps, function(t)
		warm.Brightness = 2.2 + 0.5 * math.noise(t * 3, 0.5, if shop then 1 else 9)
	end)
	if shop then
		-- Each shelf of flasks bubbles, and two of the flasks rise off their pedestals.
		for _, part in model:GetChildren() do
			if part.Name == "WT_SHELF" then
				sparks(part, {
					Color = ColorSequence.new(Color3.fromRGB(255, 120, 190)),
					Size = NumberSequence.new(0.18, 0),
					Lifetime = NumberRange.new(1, 2),
					Rate = 7,
					Speed = NumberRange.new(0.4, 1.1),
					EmissionDirection = Enum.NormalId.Top,
				})
			end
		end
		return
	end
	-- A curtain of light in the doorway: walk through it.
	local veil = Instance.new("Part")
	veil.Name = "Veil"
	veil.Anchored, veil.CanCollide, veil.CanQuery, veil.CastShadow = true, false, false, false
	veil.Material, veil.Color = M.Glass, COOL
	veil.Size = Vector3.new(11, 13, 0.15)
	veil.CFrame = at * CFrame.new(0, 6.5, 9.6)
	veil.Parent = anchor
	sparks(veil, {
		Color = ColorSequence.new(COOL),
		Size = NumberSequence.new(0.3, 0),
		Lifetime = NumberRange.new(1, 2.4),
		Rate = 22,
		Speed = NumberRange.new(0.5, 1.6),
		EmissionDirection = Enum.NormalId.Top,
	})
	local cool = lamp(at * Vector3.new(0, 7, 13), COOL, 1.4, 20, anchor)
	table.insert(steps, function(t)
		local wave = 0.5 + 0.5 * math.sin(t * 1.3)
		veil.Transparency = 0.55 + 0.2 * wave
		cool.Brightness = 1 + 0.8 * (1 - wave)
	end)
	-- Glass crystals that circle the tower.
	local crystal = WorldMesh.make(WorldMesh.editable(CRYSTAL), Enum.CollisionFidelity.Box)
	for k = 1, 6 do
		local shard = crystal:Clone()
		shard.Name = "Shard"
		shard.CanCollide, shard.CanQuery = false, false
		shard.Material, shard.MaterialVariant = M.Glass, ""
		shard.Color, shard.Transparency = COOL, 0.25
		shard.Parent = anchor
		table.insert(steps, function(t)
			local turn = t * 0.45 + k * math.pi / 3
			shard.CFrame = at
				* CFrame.Angles(0, turn, 0)
				* CFrame.new(0, 48 + math.sin(t + k * 2) * 1.6, 13)
				* CFrame.Angles(0.3, t * 0.9, 0.35)
		end)
	end
end

-- ------------------------------------------------------------------ as copies arrive
local queue: { MeshPart } = {}
local function onModel(model: Instance)
	local look = model:GetAttribute("Look") :: number?
	if not model:IsA("Model") or not look or look < 2 then
		return
	end
	for _, part in model:GetChildren() do
		if part:IsA("MeshPart") then
			table.insert(queue, part)
		end
	end
	if look == 4 then
		liven(model)
	end
end

local folder = Workspace:WaitForChild("World"):WaitForChild("Looks", math.huge)
folder.ChildAdded:Connect(function(model)
	task.defer(onModel, model)
end)
for _, model in folder:GetChildren() do
	onModel(model)
end

local usual = Lighting.EnvironmentSpecularScale
RunService.Heartbeat:Connect(function()
	local first = folder:FindFirstChildWhichIsA("Model")
	local camera = Workspace.CurrentCamera
	local close = first
		and camera
		and ((first:GetAttribute("At") :: CFrame).Position - camera.CFrame.Position).Magnitude
			< NEAR
	Lighting.EnvironmentSpecularScale = if close then 1 else usual
	local t = Workspace:GetServerTimeNow() % 86400
	if close then
		for _, step in steps do
			step(t)
		end
	end
end)
-- One mesh at a time: Studio allows a player eight unfinished ones, and WorldModels uses six.
while true do
	local part = table.remove(queue, 1)
	if part and part.Parent then
		local ok, problem = pcall(dress, part, part:GetAttribute("Look") :: number)
		if not ok then
			warn(`[WorldLooks] {part.Name}: {problem}`)
		end
	else
		task.wait(0.2)
	end
end
