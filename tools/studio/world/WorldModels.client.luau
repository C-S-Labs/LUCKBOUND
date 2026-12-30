--!strict
-- Review place only: gives every model its shape again on this player's side, nearest first. Studio stops handing out mesh
-- content saved in a place after the first few hundred, so most buildings never drew in play (2026-12-23). Uploaded meshes
-- load by themselves, and this script goes away with them.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local WorldMesh = require(ReplicatedStorage:WaitForChild("WorldMesh")) :: any

local AT_ONCE = 6 -- Studio allows a player eight unfinished meshes
local LAND_FIRST = 3 -- land counts as this many times nearer than it is

type Model = { waiting: { MeshPart }, made: MeshPart?, busy: boolean }
local models: { [string]: Model } = {}
local pending: { [string]: Model } = {}
local working = 0
local requested, drawn = 0, 0

local function dress(part: MeshPart, made: MeshPart)
	local size = part.Size
	part:ApplyMesh(made)
	part.Size = size
	part:SetAttribute("Drawn", true)
end

local function onPart(part: Instance)
	local key = part:GetAttribute("Mesh") :: string?
	if not key or part:GetAttribute("Drawn") or not part:IsA("MeshPart") then
		return
	end
	local model = models[key]
	if not model then
		model = { waiting = {}, busy = false }
		models[key] = model
		requested += 1
		script:SetAttribute("Requested", requested)
	end
	if model.made then
		dress(part, model.made)
	else
		table.insert(model.waiting, part)
		pending[key] = model
	end
end

local function build(key: string, model: Model)
	local folder: Instance = ReplicatedStorage
	for _, name in string.split(key, "/") do
		folder = folder:WaitForChild(name)
	end
	local made = WorldMesh.make(WorldMesh.editable(WorldMesh.read(folder)), model.waiting[1].CollisionFidelity)
	model.made = made
	drawn += 1
	script:SetAttribute("Drawn", drawn)
	for _, part in model.waiting do
		dress(part, made)
	end
	table.clear(model.waiting)
end

-- The shape most wanted: the one whose closest part is closest to the camera.
local function nearest(): string?
	local eye = Workspace.CurrentCamera.CFrame.Position
	local best, least = nil :: string?, math.huge
	for key, model in pending do
		if model.busy then
			continue
		end
		for i = #model.waiting, 1, -1 do
			local part = model.waiting[i]
			if not part:IsDescendantOf(Workspace) then
				table.remove(model.waiting, i) -- streamed out again
				continue
			end
			local far = (part.Position - eye).Magnitude - part.Size.Magnitude / 2
			if string.sub(key, 1, 9) == "WorldLand" then
				far /= LAND_FIRST
			elseif part:GetAttribute("Middle") then
				far = 0 -- the patterns grass is copied from
			end
			if far < least then
				best, least = key, far
			end
		end
		if #model.waiting == 0 then
			pending[key] = nil
		end
	end
	return best
end

local world = Workspace:WaitForChild("World")
world.DescendantAdded:Connect(onPart)
for _, part in world:GetDescendants() do
	onPart(part)
end
RunService.Heartbeat:Connect(function()
	while working < AT_ONCE do
		local key = nearest()
		if not key then
			return
		end
		local model = pending[key]
		model.busy = true
		working += 1
		task.spawn(function()
			local ok, problem = pcall(build, key, model)
			if not ok then
				warn(`[WorldModels] {key}: {problem}`)
			end
			pending[key] = nil
			working -= 1
		end)
	end
end)
