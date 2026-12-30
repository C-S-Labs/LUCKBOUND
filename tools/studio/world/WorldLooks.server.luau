--!strict
-- Review place only: an experiment, not the game's style. Chat "/looks" to stand in front of two Wayhaven buildings, each
-- shown four times with different surfaces, glass, light and motion; "/looks night" and "/looks day" change the hour for
-- everyone. The copies are made the first time somebody asks, so the city pays nothing for them. WorldLooks.client.luau
-- puts the surfaces on. Only Roblox's own materials are used: nothing is uploaded.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local TextChatService = game:GetService("TextChatService")
local Workspace = game:GetService("Workspace")

local WorldFloor = require(ReplicatedStorage.WorldFloor) :: any

local SITE = Vector2.new(-760, 1360) -- the middle of the first row; open meadow west of the castle
local FACING = math.rad(180) -- fronts look north, towards the visitor
local APART = { 40, 54 } -- between copies of each building
local STAND = Vector3.new(236, 14, 176) -- paved, so that no grass stands in the way
local BEHIND = 74 -- the second row stands this far behind the first
local FIRST_ID = 10_000_000 -- clear of every number WorldBuilder gives out
local DAY, NIGHT = 15, 21

-- Where each building stands in the city: its lot in continent/wayhaven.json, and how far back its own pieces reach.
local BUILDINGS = {
	{
		name = "Potions shop",
		at = Vector2.new(-566.23, 673.96),
		yaw = 17.15,
		floor = 260.9,
		wide = 14.5,
		back = 9.6,
	},
	{
		name = "Mages' guild",
		at = Vector2.new(-175.81, 957.03),
		yaw = -161.34,
		floor = 276.9,
		wide = 21,
		back = 14,
	},
}
local LOOKS = {
	"1  Today: flat colour",
	"2  Plaster and shingles",
	"3  Slate and clay tiles",
	"4  Marble, glass, live light, motion",
}

local world = Workspace:WaitForChild("World") :: any

local function piecesOf(lot: any): (CFrame, { BasePart })
	local home = CFrame.new(lot.at.X, lot.floor, lot.at.Y) * CFrame.Angles(0, math.rad(lot.yaw), 0)
	local found = {}
	local sets = world.Props:GetChildren()
	table.move(ServerStorage:GetChildren(), 1, #ServerStorage:GetChildren(), #sets + 1, sets) -- "/plan off" keeps the city there
	for _, model in sets do
		if string.sub(model.Name, 1, 14) == "city_wayhaven_" then
			for _, part in model:GetChildren() do
				local p = home:PointToObjectSpace((part :: BasePart).Position)
				if math.abs(p.X) < lot.wide and p.Z > -lot.back and p.Z < 16 then
					table.insert(found, part)
				end
			end
		end
	end
	return home, found
end

local function label(text: string, at: Vector3, reach: number, parent: Instance)
	local post = Instance.new("Part")
	post.Name = "Label"
	post.Anchored, post.CanCollide, post.CanQuery, post.Transparency = true, false, false, 1
	post.Size, post.Position = Vector3.one, at
	local gui = Instance.new("BillboardGui")
	gui.Size, gui.MaxDistance = UDim2.fromScale(30, 4), reach
	local line = Instance.new("TextLabel")
	line.Size, line.BackgroundTransparency = UDim2.fromScale(1, 1), 0.35
	line.BackgroundColor3, line.TextColor3 = Color3.fromRGB(30, 26, 60), Color3.new(1, 1, 1)
	line.TextScaled, line.Font, line.Text = true, Enum.Font.GothamBold, text
	line.Parent = gui
	gui.Parent = post
	post.Parent = parent
end

local serial = FIRST_ID
local function copy(lot: any, look: number, to: CFrame, parent: Instance)
	local home, pieces = piecesOf(lot)
	local numbers: { [number]: number } = {}
	local copies = {}
	for _, piece in pieces do
		local part = piece:Clone()
		part.CFrame = to * home:ToObjectSpace(piece.CFrame)
		serial += 1
		numbers[piece:GetAttribute("Id") :: number] = serial
		part:SetAttribute("Id", serial)
		part:SetAttribute("Look", look)
		if part:GetAttribute("Rest") then
			part:SetAttribute("Rest", part.CFrame)
		end
		if look == 4 and part.Name == "WT_GOOD_FLASK" then
			part.Material, part.MaterialVariant, part.Transparency = Enum.Material.Glass, "", 0.3
		elseif look == 4 and part.Name == "WU_HALL_GLOW" then
			part.Material, part.Transparency = Enum.Material.Glass, 0.3 -- windows to see through
		elseif look > 1 and string.sub(part.Name, 1, 8) == "WT_SIGN_" then
			part.Material, part.MaterialVariant =
				if look == 4 then Enum.Material.Metal else Enum.Material.Wood, ""
		end
		table.insert(copies, part)
	end
	for _, part in copies do
		local host = part:GetAttribute("Of")
		part:SetAttribute("Of", if host then numbers[host :: number] else nil)
		part.Parent = parent
	end
end

local made: Folder?
local function build(): Folder
	if made then
		return made
	end
	local folder = Instance.new("Folder")
	folder.Name = "Looks"
	local middle = SITE + Vector2.new(0, 14)
	local top = -math.huge
	for dx = -STAND.X / 2, STAND.X / 2, STAND.X / 8 do
		for dz = -STAND.Z / 2, STAND.Z / 2, STAND.Z / 8 do
			top = math.max(top, WorldFloor.height(middle.X + dx, middle.Y + dz) or -math.huge)
		end
	end
	top += 4 -- higher than the meadow grass
	local stand = Instance.new("Part")
	stand.Name = "Stand"
	stand.Anchored, stand.Size = true, STAND
	stand.Position = Vector3.new(middle.X, top - STAND.Y / 2, middle.Y)
	stand.Material, stand.Color = Enum.Material.SmoothPlastic, Color3.fromRGB(150, 146, 172)
	stand:SetAttribute("Top", top)
	stand.Parent = folder
	for row, lot in BUILDINGS do
		for look = 1, #LOOKS do
			-- Seen from the front the first look is on the left.
			local x = SITE.X + (#LOOKS / 2 + 0.5 - look) * APART[row]
			local z = SITE.Y + (row - 1) * BEHIND
			local model = Instance.new("Model")
			model.Name = `{lot.name} {look}`
			model:SetAttribute("Look", look)
			model:SetAttribute("Row", row)
			model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
			local to = CFrame.new(x, top + 0.15, z) * CFrame.Angles(0, FACING, 0)
			model:SetAttribute("At", to)
			copy(lot, look, to, model)
			label(
				LOOKS[look],
				to * Vector3.new(0, if row == 1 then 44 else 74, 4),
				if row == 1 then 260 else 100, -- the far row's names would lie over the near row's
				model
			)
			model.Parent = folder
		end
	end
	folder.Parent = world
	made = folder
	return folder
end

local function visit(player: Player, text: string)
	local wish = string.lower(text)
	if wish == "night" or wish == "day" then
		Lighting.ClockTime = if wish == "night" then NIGHT else DAY
	end
	local top = (build() :: any).Stand:GetAttribute("Top")
	local character = player.Character
	if character then
		local z = SITE.Y - 62
		local spot = Vector3.new(SITE.X, top + 4, z)
		pcall(function()
			player:RequestStreamAroundAsync(spot, 8)
		end)
		character:PivotTo(CFrame.lookAt(spot, Vector3.new(SITE.X, spot.Y, SITE.Y)))
	end
end

local command = Instance.new("TextChatCommand")
command.Name, command.PrimaryAlias = "looks", "/looks"
command.Triggered:Connect(function(source, text)
	local player = Players:GetPlayerByUserId(source.UserId)
	if player then
		visit(player, string.match(text, "^%S+%s+(.+)$") or "")
	end
end)
command.Parent = TextChatService
