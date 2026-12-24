--!strict
--!native
-- Review place only: spreads each biome's low growth thickly round the player, from a pool of parts that is used again and
-- again. Every spot always gets the same clump, so the ground looks the same when you come back. Where grass may grow was
-- worked out by tools/build_world.py: each biome's own open ground, off roads, out of buildings, no steep rock.

local EncodingService = game:GetService("EncodingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ENABLED = true -- the one switch. In a running game: chat "/grass off" and "/grass on"
local SPACING = 3.6 -- studs between clumps: smaller is thicker, and the count goes up with its square
local RADIUS, EDGE = 100, 45 -- how far it reaches, and how much of that thins out gradually
local STEEPEST = 40 -- degrees
local PER_FRAME = 120 -- clumps placed in one frame at most
local SIZE = NumberRange.new(0.8, 1.35)
local PATCH = 26 -- studs over which one kind of clump tends to go on
local SINK = 0.15 -- studs
local SWAY_DISTANCE = 45 -- clumps nearer than this move in the wind; 0 for none
local HALF, PLOT = 8192, 8 -- as in tools/build_world.py

local Core = ReplicatedStorage:WaitForChild("Luckbound"):WaitForChild("Core")
local PropCore = require(Core:WaitForChild("PropCore")) :: any
local cfg = (require(Core:WaitForChild("GameConfig")) :: any).Ambience.Props

local source = Workspace:WaitForChild("World"):WaitForChild("GrassKinds", 30)
if not source then
	return
end
-- The children of one of its folders, once all of them have arrived.
local function all(name: string): { Instance }
	local folder = source:WaitForChild(name)
	while #folder:GetChildren() < (folder:GetAttribute("Count") or 0) do
		task.wait()
	end
	return folder:GetChildren()
end
local kinds: { { MeshPart } } = {}
local any = false
for number = 1, 8 do
	local list = {}
	for _, part in all(tostring(number)) do
		table.insert(list, part :: MeshPart)
	end
	table.sort(list, function(a, b)
		return a.Name < b.Name
	end)
	kinds[number] = list
	any = any or #list > 0
end
if not any then
	return
end

-- Which biome's growth belongs on each plot: pairs of bytes, value then how many.
local plots = buffer.create((HALF * 2 / PLOT) ^ 2)
do
	local pieces = all("Map")
	table.sort(pieces, function(a, b)
		return a.Name < b.Name
	end)
	local text = {}
	for _, piece in pieces do
		table.insert(text, (piece :: StringValue).Value)
	end
	local runs = EncodingService:Base64Decode(buffer.fromstring(table.concat(text)))
	local at = 0
	for i = 0, buffer.len(runs) - 2, 2 do
		local count = buffer.readu8(runs, i + 1)
		buffer.fill(plots, at, buffer.readu8(runs, i), count)
		at += count
	end
end
local function growsAt(x: number, z: number): number
	local i, j = (x + HALF) // PLOT, (z + HALF) // PLOT
	local wide = HALF * 2 / PLOT
	return if i < 0
			or j < 0
			or i >= wide
			or j >= wide
		then 0
		else buffer.readu8(plots, j * wide + i)
end

-- A spot's own numbers from 0 to 1, always the same.
local function chance(i: number, j: number, which: number): number
	return PropCore.phase(i * 0.7319 + j * 41.137 + which * 7.77)
end

type Clump = { part: MeshPart, kind: MeshPart, rest: CFrame, pivot: number, phase: number }
local folder = Instance.new("Folder")
folder.Name = "Grass"
folder.Parent = Workspace
local pool: { [MeshPart]: { MeshPart } } = {}
local clumps: { [number]: Clump | false } = {} -- false: looked, and nothing grows there
local AWAY = CFrame.new(0, -1500, 0)
local FLAT = math.cos(math.rad(STEEPEST))

-- Every spot within reach, nearest first, as steps from the player's own spot.
local steps: { { number } } = {}
do
	local reach = math.ceil(RADIUS / SPACING)
	for i = -reach, reach do
		for j = -reach, reach do
			local d = math.sqrt(i * i + j * j) * SPACING
			if d <= RADIUS then
				table.insert(steps, { i, j, d })
			end
		end
	end
	table.sort(steps, function(a, b)
		return a[3] < b[3]
	end)
end
local WIDE = 65536
local function keyOf(i: number, j: number): number
	return (i + WIDE / 2) * WIDE + j + WIDE / 2
end
-- Spots far from the player are filled only by some of the clumps, so the edge has no line.
local function reachOf(i: number, j: number): number
	return RADIUS - EDGE * chance(i, j, 1)
end

local moved: { BasePart } = {}
local frames: { CFrame } = {}
local ray = RaycastParams.new()
ray.FilterType = Enum.RaycastFilterType.Include
ray.FilterDescendantsInstances = { Workspace:WaitForChild("World"):WaitForChild("Floor") }

local function drop(key: number)
	local clump = clumps[key]
	clumps[key] = nil
	if clump then
		table.insert(pool[clump.kind], clump.part)
		table.insert(moved, clump.part)
		table.insert(frames, AWAY)
	end
end

local function plant(i: number, j: number, level: number): boolean
	local x = (i + chance(i, j, 2)) * SPACING
	local z = (j + chance(i, j, 3)) * SPACING
	local list = kinds[growsAt(x, z)]
	local key = keyOf(i, j)
	if not list or #list == 0 then
		clumps[key] = false
		return false
	end
	local hit = Workspace:Raycast(Vector3.new(x, level + 150, z), Vector3.new(0, -400, 0), ray)
	if not hit then
		return true -- the ground has not streamed in yet: look again later
	end
	if hit.Normal.Y < FLAT then
		clumps[key] = false
		return true
	end
	-- Neighbours tend to be the same kind.
	local drift = math.noise(x / PATCH, z / PATCH, 3.7) + 0.5 + (chance(i, j, 4) - 0.5) * 0.7
	local kind = list[math.clamp(math.floor(drift * #list) + 1, 1, #list)]
	pool[kind] = pool[kind] or {}
	local part = table.remove(pool[kind])
	local scale = SIZE.Min + (SIZE.Max - SIZE.Min) * chance(i, j, 5)
	if not part then
		part = kind:Clone()
		part.Parent = folder
	end
	part.Size = kind.Size * scale
	local middle = (kind:GetAttribute("Middle") :: Vector3) * scale
	-- Stands on the slope, turned any way round.
	local yaw = chance(i, j, 6) * math.pi * 2
	local ahead = Vector3.new(math.cos(yaw), 0, math.sin(yaw))
	local right = ahead:Cross(hit.Normal).Unit
	local rest = CFrame.fromMatrix(hit.Position - hit.Normal * SINK, right, hit.Normal)
		* CFrame.new(middle)
	clumps[key] = {
		part = part,
		kind = kind,
		rest = rest,
		pivot = middle.Y,
		phase = chance(i, j, 7),
	}
	table.insert(moved, part)
	table.insert(frames, rest)
	return true
end

local homeI, homeJ = math.huge, math.huge
local cursor, unfinished = 1, false
local on = false
RunService.Heartbeat:Connect(function()
	local wanted = ENABLED and Workspace:GetAttribute("Grass") ~= false
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not wanted then
		if on then
			for key in clumps do
				drop(key)
			end
			homeI = math.huge
			on = false
			Workspace:BulkMoveTo(moved, frames, Enum.BulkMoveMode.FireCFrameChanged)
			table.clear(moved)
			table.clear(frames)
		end
		return
	end
	if not root then
		return
	end
	on = true
	local at = root.Position
	local i0, j0 = at.X // SPACING, at.Z // SPACING
	if i0 ~= homeI or j0 ~= homeJ then
		homeI, homeJ, cursor = i0, j0, 1
		for key in clumps do
			local i, j = key // WIDE - WIDE / 2, key % WIDE - WIDE / 2
			-- Two spots of slack, so walking to and fro does not swap clumps in and out.
			if math.sqrt((i - i0) ^ 2 + (j - j0) ^ 2) * SPACING > reachOf(i, j) + 2 * SPACING then
				drop(key)
			end
		end
	end
	local left = PER_FRAME
	while cursor <= #steps and left > 0 do
		local step = steps[cursor]
		local i, j = i0 + step[1], j0 + step[2]
		if clumps[keyOf(i, j)] == nil and step[3] <= reachOf(i, j) then
			left -= 1
			plant(i, j, at.Y)
			unfinished = unfinished or clumps[keyOf(i, j)] == nil
		end
		cursor += 1
	end
	if cursor > #steps and unfinished then
		cursor, unfinished = 1, false
	end

	if SWAY_DISTANCE > 0 then
		local t = Workspace:GetServerTimeNow() % 86400
		for _, step in steps do
			if step[3] > SWAY_DISTANCE then
				break
			end
			local clump = clumps[keyOf(i0 + step[1], j0 + step[2])]
			if clump then
				local m = PropCore.motion("Foliage", t, clump.phase, cfg)
				table.insert(moved, clump.part)
				table.insert(
					frames,
					clump.rest
						* CFrame.new(0, -clump.pivot, 0)
						* CFrame.Angles(m.tiltX, 0, m.tiltZ)
						* CFrame.new(0, clump.pivot, 0)
				)
			end
		end
	end
	if #moved > 0 then
		Workspace:BulkMoveTo(moved, frames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moved)
		table.clear(frames)
	end
end)
