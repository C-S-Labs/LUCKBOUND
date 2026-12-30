--!strict
-- Client half of the entrance test (build spec §7.12): slides the local player across the seam in one frame.
--
-- Done here rather than on the server because the server sees the player a few studs late; moving them from there
-- would tug them backwards. The server still decides when a dungeon is ready and checks every arrival.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local GameConfig = require(Root:WaitForChild("Core"):WaitForChild("GameConfig")) :: any
local EntranceCore = require(Root.Core:WaitForChild("EntranceCore")) :: any
local ChunkLoader = require(Root:WaitForChild("Util"):WaitForChild("ChunkLoader")) :: any
local Worlds = require(Root:WaitForChild("Content"):WaitForChild("Worlds")) :: any

local cfg = GameConfig.WorldEntrance
local player = Players.LocalPlayer
local openZoom = player.CameraMaxZoomDistance

-- One look on both sides of the seam, or the light itself gives the join away.
ChunkLoader.applyEnvironment(Lighting, Worlds.VERDANT_VALLEY.Environment)

type Site = { Info: Instance, Passage: any, Surface: Vector3, Dungeon: Vector3 }
local sites: { Site } = {}
local function add(info: Instance)
	table.insert(sites, {
		Info = info,
		Passage = EntranceCore.passage(info:GetAttribute("Yaw"), cfg),
		Surface = info:GetAttribute("Surface") :: any,
		Dungeon = info:GetAttribute("Dungeon") :: any,
	})
end
local folder = ReplicatedStorage:WaitForChild("EntranceSites")
folder.ChildAdded:Connect(add)
for _, info in folder:GetChildren() do
	add(info)
end

RunService:BindToRenderStep("EntranceSlide", Enum.RenderPriority.Camera.Value - 1, function()
	local character = player.Character
	local root = character and character.PrimaryPart
	local camera = workspace.CurrentCamera
	if not character or not root or not camera then
		return
	end
	local zoom = openZoom
	for _, site in sites do
		for _, inDungeon in { false, true } do
			local origin = if inDungeon then site.Dungeon else site.Surface
			local offset = root.Position - origin
			local x, z = EntranceCore.toLocal(site.Passage, offset.X, offset.Z)
			local along = x * site.Passage.Side - cfg.CrossStuds / 2
			if math.abs(offset.Y) > cfg.WallHeight then
				continue
			end
			-- Ease the camera in before the seam and out again after it.
			local away = math.sqrt(along * along + z * z)
			local ease = math.clamp((away - cfg.SeamReach) / cfg.CameraEaseStuds, 0, 1)
			zoom = math.min(zoom, cfg.CameraReach + (openZoom - cfg.CameraReach) * ease * ease)
			if site.Info:GetAttribute("Ready") ~= true then
				continue
			end
			local move = EntranceCore.crossing(site.Passage, inDungeon, x, offset.Y, z, cfg)
			if move then
				local shift = if move == "ENTER"
					then site.Dungeon - site.Surface
					else site.Surface - site.Dungeon
				local linear, angular = root.AssemblyLinearVelocity, root.AssemblyAngularVelocity
				character:PivotTo(character:GetPivot() + shift)
				root.AssemblyLinearVelocity, root.AssemblyAngularVelocity = linear, angular
				camera.CFrame += shift
				camera.Focus += shift
				return
			end
		end
	end
	player.CameraMaxZoomDistance = math.max(zoom, player.CameraMinZoomDistance)
end)
