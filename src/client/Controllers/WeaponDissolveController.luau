--!strict
-- WEAPON DISSOLVE, CLIENT SIDE (build spec §7.10, Holster.Style = "DISSOLVE"): weapons too long to sheathe
-- (owner 2026-10-13) stay in the hand when put away, and every client draws them evaporating. A front runs from the
-- blade tip down to the pommel; everything past it is gone, and embers drift up off it and fade. A draw runs the same
-- front back up, re-forming the weapon pommel to tip. Purely visual: the server only flips the sheathed attribute.
--
-- Keep the welded parts hidden locally. Revealing all of them at the end of
-- the first draw can briefly drop the moving avatar from the rendered scene.
-- The completed effect follows the real grip as a single rigid visual.
-- Pieces are clipped along the weapon root's +Y,
-- the axis every weapon part sits on (Content/Weapons Model.Parts offsets).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local GameConfig = require(Root.Core.GameConfig)
local Weapons = require(Root.Content.Weapons)

local WeaponDissolveController = {}

type Piece = {
	Real: BasePart,
	Proxy: BasePart,
	Ball: boolean,
	Centre: number, -- root-space Y of the part's centre
	Half: number, -- half its extent along the root's Y
}

type Run = {
	Model: Model,
	Visual: Model,
	Drawn: boolean,
	Hidden: boolean, -- true: evaporating; false: re-forming
	Start: number,
	Pieces: { Piece },
	Lo: number,
	Hi: number,
	Embers: number, -- fractional ember budget carried between frames
}

local rng = Random.new()
local runs: { [Player]: Run } = {}
local hidden: { [Model]: boolean } = {} -- models currently put away (real parts hidden locally)
-- Each part's own transparency, kept until its weapon is gone. Weak keys lost
-- it while a weapon was put away: the part was then taken for invisible, and a
-- drawn weapon stayed hidden, mostly other players' (2026-12-30).
local authored: { [Model]: { [BasePart]: number } } = {}
local folder: Folder? = nil

local function holsterOf(model: Model): any
	local id = model:GetAttribute("WeaponId")
	local definition = if type(id) == "string" then (Weapons :: any)[id] else nil
	local holster = if definition then definition.Holster else nil
	if holster and holster.Style == "DISSOLVE" then
		return holster
	end
	return nil
end

local function weaponOf(player: Player): Model?
	local character = player.Character
	local model = if character
		then character:FindFirstChild(GameConfig.Combat.WeaponModelName)
		else nil
	if model and model:IsA("Model") and model.PrimaryPart and holsterOf(model) then
		return model
	end
	return nil
end

local function parts(model: Model): { BasePart }
	local out = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(out, d)
		end
	end
	return out
end

local function hideReal(model: Model)
	local own = authored[model] or {}
	authored[model] = own
	for _, part in parts(model) do
		if own[part] == nil then
			own[part] = part.Transparency
		end
		part.Transparency = 1
	end
end

local function endRun(player: Player)
	local run = runs[player]
	if not run then
		return
	end
	runs[player] = nil
	run.Visual:Destroy()
end

local function begin(player: Player, model: Model, hide: boolean)
	endRun(player)
	local holster = holsterOf(model)
	local root = model.PrimaryPart
	if not holster or not root or not folder then
		return
	end
	local seconds = GameConfig.Combat.DissolveSeconds
	local delay = if hide
		then math.max(0, holster.SheatheSwapSeconds - seconds)
		else holster.DrawSwapSeconds
	local visual = Instance.new("Model")
	visual.Name = model.Name
	local run: Run = {
		Model = model,
		Visual = visual,
		Drawn = false,
		Hidden = hide,
		Start = os.clock() + delay,
		Pieces = {},
		Lo = math.huge,
		Hi = -math.huge,
		Embers = 0,
	}
	local own = authored[model] or {}
	for _, part in parts(model) do
		local ball = part:IsA("Part") and part.Shape == Enum.PartType.Ball
		local centre = root.CFrame:PointToObjectSpace(part.Position).Y
		local half = if ball then part.Size.X / 2 else part.Size.Y / 2
		run.Lo = math.min(run.Lo, centre - half)
		run.Hi = math.max(run.Hi, centre + half)
		local proxy = part:Clone()
		proxy:ClearAllChildren()
		proxy.Anchored = true
		proxy.CanCollide, proxy.CanQuery, proxy.CanTouch = false, false, false
		proxy.Transparency = own[part] or part.Transparency
		proxy.Parent = visual
		if part == root then
			visual.PrimaryPart = proxy
		end
		table.insert(
			run.Pieces,
			{ Real = part, Proxy = proxy, Ball = ball, Centre = centre, Half = half }
		)
	end
	hidden[model] = if hide then true else nil
	hideReal(model)
	visual.Parent = folder
	runs[player] = run
end

local function ember(position: Vector3, color: Color3)
	local cfg = GameConfig.Combat
	local size = cfg.DissolveEmberSize * (0.6 + rng:NextNumber() * 0.8)
	local e = Instance.new("Part")
	e.Anchored, e.CanCollide, e.CanQuery, e.CanTouch = true, false, false, false
	e.Material = Enum.Material.Neon
	e.Color = color:Lerp(Color3.new(1, 1, 1), 0.35)
	e.Size = Vector3.new(size, size, size)
	local spread = cfg.DissolveEmberSpreadStuds
	e.CFrame = CFrame.new(position)
		* CFrame.Angles(rng:NextNumber() * 6.28, rng:NextNumber() * 6.28, rng:NextNumber() * 6.28)
	e.Parent = folder
	local drift = Vector3.new(
		rng:NextNumber(-spread, spread),
		cfg.DissolveEmberRiseStuds * (0.5 + rng:NextNumber()),
		rng:NextNumber(-spread, spread)
	)
	local tween = TweenService:Create(
		e,
		TweenInfo.new(cfg.DissolveEmberSeconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
		{ CFrame = e.CFrame + drift, Transparency = 1, Size = Vector3.new(0.02, 0.02, 0.02) }
	)
	tween.Completed:Once(function()
		e:Destroy()
	end)
	tween:Play()
end

local function step(dt: number)
	local cfg = GameConfig.Combat
	local now = os.clock()
	for player, run in runs do
		local model = run.Model
		local root = model.PrimaryPart
		if not model.Parent or model.Parent ~= player.Character or not root then
			endRun(player)
			continue
		end
		if run.Drawn then
			run.Visual:PivotTo(root:GetPivot())
			continue
		end
		local u = math.clamp((now - run.Start) / cfg.DissolveSeconds, 0, 1)
		-- The front: everything above it along the weapon is gone. Evaporating it falls tip -> pommel; re-forming it
		-- rises pommel -> tip.
		local front = if run.Hidden
			then run.Hi + (run.Lo - run.Hi) * u
			else run.Lo + (run.Hi - run.Lo) * u
		local frontColor: Color3? = nil
		local frontWidth = 0
		local own = authored[model] or {}
		for _, piece in run.Pieces do
			local real, proxy = piece.Real, piece.Proxy
			local lo, hi = piece.Centre - piece.Half, piece.Centre + piece.Half
			local top = math.min(hi, front)
			if top <= lo then
				proxy.Transparency = 1
				continue
			end
			proxy.Transparency = own[real] or 0
			if piece.Ball then
				local f = (top - lo) / (hi - lo)
				proxy.Size = real.Size * f
				proxy.CFrame = real.CFrame * CFrame.new(0, (top + lo) / 2 - piece.Centre, 0)
			else
				proxy.Size = Vector3.new(real.Size.X, top - lo, real.Size.Z)
				proxy.CFrame = real.CFrame * CFrame.new(0, (top + lo) / 2 - piece.Centre, 0)
			end
			if front > lo and front < hi and math.max(real.Size.X, real.Size.Z) > frontWidth then
				frontColor, frontWidth = real.Color, math.max(real.Size.X, real.Size.Z)
			end
		end
		-- Embers shed off the front while it is inside the weapon.
		if u > 0 and u < 1 and frontColor then
			run.Embers += cfg.DissolveEmbersPerSecond * dt
			while run.Embers >= 1 do
				run.Embers -= 1
				local across = rng:NextNumber(-frontWidth / 2, frontWidth / 2)
				ember((root.CFrame * CFrame.new(across, front, 0)).Position, frontColor)
			end
		end
		if u >= 1 and run.Hidden then
			endRun(player)
		elseif u >= 1 then
			-- No more per-part clipping, particles or changes to the avatar.
			run.Drawn = true
			table.clear(run.Pieces)
		end
	end
	-- A put-away weapon stays hidden: a respawn or a grip change rebuilds the model while sheathed.
	for _, player in Players:GetPlayers() do
		local model = weaponOf(player)
		if
			model
			and runs[player] == nil
			and player:GetAttribute(cfg.EquipmentSheathedAttribute) == true
			and not hidden[model]
		then
			hidden[model] = true
			hideReal(model)
		end
	end
	for model in authored do
		if not model.Parent then
			authored[model], hidden[model] = nil, nil
		end
	end
end

local function watch(player: Player)
	local attribute = GameConfig.Combat.EquipmentSheathedAttribute
	player:GetAttributeChangedSignal(attribute):Connect(function()
		local model = weaponOf(player)
		if not model then
			return
		end
		local sheathed = player:GetAttribute(attribute) == true
		if sheathed ~= (hidden[model] == true) then
			begin(player, model, sheathed)
		end
	end)
end

function WeaponDissolveController.init(): ()
	local f = Instance.new("Folder")
	f.Name = "LuckboundWeaponDissolve"
	f.Parent = Workspace
	folder = f
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	Players.PlayerAdded:Connect(watch)
	Players.PlayerRemoving:Connect(endRun)
	RunService.RenderStepped:Connect(step)
end

return WeaponDissolveController
