--!strict
--!native
-- Turns the shapes packed by tools/build_world.py into mesh parts, without uploading anything. Used in edit mode by
-- WorldBuilder and in play by WorldModels.client.luau.

local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")

local WorldMesh = {}

WorldMesh.MATT = "Matt" -- SmoothPlastic with no shine (WorldBuilder makes it)

local LONGEST_WAIT = 90 -- seconds a shape waits for room before it gives up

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

export type Shape = {
	centre: Vector3, -- where the middle belongs in the mesh's own space
	points: { Vector3 }, -- round that middle
	faces: { { number } }, -- three point numbers, counter-clockwise from outside
	colors: { Color3 }?,
	smooth: number?, -- edges flatter than this many degrees look round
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
	return {
		centre = centre,
		points = points,
		faces = faces,
		colors = colors,
		smooth = folder:GetAttribute("Smooth") :: number?,
	}
end

local function normalOf(shape: Shape, face: { number }): Vector3
	local a, b, c = shape.points[face[1]], shape.points[face[2]], shape.points[face[3]]
	local normal = (b - a):Cross(c - a)
	return if normal.Magnitude > 0 then normal.Unit else Vector3.yAxis
end

-- One normal for each corner of each face: the mean of the faces round that point which lean less than the limit away.
local function rounded(shape: Shape, flat: { Vector3 }, limit: number): { { Vector3 } }
	local least = math.cos(math.rad(limit))
	local around: { [Vector3]: { number } } = {}
	local sizes = table.create(#shape.faces) :: { number }
	for i, face in shape.faces do
		local a, b, c = shape.points[face[1]], shape.points[face[2]], shape.points[face[3]]
		sizes[i] = (b - a):Cross(c - a).Magnitude
		for _, number in face do
			local point = shape.points[number]
			local list = around[point]
			if list then
				table.insert(list, i)
			else
				around[point] = { i }
			end
		end
	end
	local out = table.create(#shape.faces)
	for i, face in shape.faces do
		local corners = {}
		for c, number in face do
			local sum = Vector3.zero
			for _, other in around[shape.points[number]] do
				if flat[other]:Dot(flat[i]) > least then
					sum += flat[other] * sizes[other]
				end
			end
			corners[c] = if sum.Magnitude > 0 then sum.Unit else flat[i]
		end
		out[i] = corners
	end
	return out
end

-- A player's computer allows only a few unfinished meshes at once: eight on a strong one, fewer on others. Each gives its
-- room back when it is finished, so a refused shape waits. Giving up at once left white boxes (2026-12-30).
local function blank(): EditableMesh
	local since = os.clock()
	local mesh = AssetService:CreateEditableMesh() :: EditableMesh?
	while not mesh do
		if os.clock() - since > LONGEST_WAIT then
			error(`no room for a new mesh in {LONGEST_WAIT} seconds`)
		end
		task.wait(0.1)
		mesh = AssetService:CreateEditableMesh() :: EditableMesh?
	end
	return mesh :: EditableMesh
end

local function fill(mesh: EditableMesh, shape: Shape)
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
		local round = if shape.smooth then rounded(shape, normals, shape.smooth) else nil
		if round then
			normals = table.create(count * 3)
			for i, corners in round do
				for c = 1, 3 do
					normals[i * 3 - 3 + c] = corners[c]
				end
			end
		end
		local normalIds = mesh:BatchAdd(Enum.MeshAttribute.Normal, normals)
		local colorIds =
			mesh:BatchAdd(Enum.MeshAttribute.Color, shape.colors, table.create(count, 1))
		local flat, paint = table.create(count), table.create(count)
		for i = 1, count do
			flat[i] = if round
				then { normalIds[i * 3 - 2], normalIds[i * 3 - 1], normalIds[i * 3] }
				else { normalIds[i], normalIds[i], normalIds[i] }
			paint[i] = { colorIds[i], colorIds[i], colorIds[i] }
		end
		mesh:BatchSetFaceAttributes(faceIds, flat)
		mesh:BatchSetFaceAttributes(faceIds, paint)
		mesh:RemoveUnused()
	end
end

local function editable(shape: Shape): EditableMesh
	local mesh = blank()
	local ok, problem = pcall(fill, mesh, shape)
	if not ok then
		mesh:Destroy() -- or its room is lost until the player leaves
		error(problem)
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
	part.MaterialVariant = WorldMesh.MATT
	part.Color = Color3.new(1, 1, 1)
	return part
end

-- Converted content is saved inside the place file; the editable copy is not. Studio converts one mesh a frame, which is
-- most of the time a build takes.
local function make(mesh: EditableMesh, collision: Enum.CollisionFidelity): MeshPart
	local ok, result, content = pcall(function()
		return AssetService:CreateDataModelContentAsync(Content.fromObject(mesh))
	end)
	mesh:Destroy()
	if not ok then
		error(`mesh content: {result}`)
	end
	if result ~= Enum.CreateContentResult.Success then
		error(`mesh content: {result.Name}`)
	end
	return partOf(content, collision)
end

WorldMesh.joined, WorldMesh.unpackBytes = joined, unpackBytes
WorldMesh.read, WorldMesh.editable, WorldMesh.partOf, WorldMesh.make = read, editable, partOf, make

return WorldMesh
