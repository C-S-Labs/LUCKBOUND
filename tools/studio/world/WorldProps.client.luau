--!strict
-- Review place only: moves the props that have moving parts and plays their effects, near the camera. The motions are the
-- game's own (PropCore.motion with GameConfig.Ambience.Props), in the order PropController composes them, but turning and
-- rocking about each part's pivot. WorldBuilder tags the parts "WorldProp" and sets the attributes read here.

local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ENABLED = true -- the one switch. In a running game: chat "/props off" and "/props on"
local EFFECT_DISTANCE = 220 -- studs from the camera within which effects play
local MAX_EFFECTS = 64 -- the nearest ones win
local FOLIAGE_DISTANCE = 180 -- tree crowns farther than this hold still; everything else follows AnimateRadius
local LOOK_EVERY = 0.25 -- seconds between looking for what is near
local FLICKER, FLICKER_SPEED = 0.25, 7 -- how far a flame's colour dips, and how fast
local STROBE_SECONDS = 1.2
local BY_DAY = 0.3 -- how bright lights are in daylight, next to 1 at night
local LIGHTNING_PAUSE = NumberRange.new(5, 16) -- seconds between flashes

local Core = ReplicatedStorage:WaitForChild("Luckbound"):WaitForChild("Core")
local PropCore = require(Core:WaitForChild("PropCore")) :: any
local cfg = (require(Core:WaitForChild("GameConfig")) :: any).Ambience.Props

type Prop = {
	id: number,
	part: BasePart,
	rest: CFrame,
	anim: string,
	pivot: Vector3, -- from the middle of the part, in its own axes
	phase: number,
	color: Color3,
	host: number?, -- the moving prop this one rides on
	radius: number, -- birds: distance from the point they circle
	effect: string?,
	pose: CFrame?, -- this frame's
	playing: Playing?,
}
type Playing = { made: { Instance }, step: ((t: number) -> ())? }

local props: { [BasePart]: Prop } = {}
local byId: { [number]: Prop } = {}

-- ------------------------------------------------------------------ motion
local function raw(p: Prop, m: any, host: Prop?): CFrame
	local rest = p.rest
	local ride = if host and host.pose then host.pose * host.rest:Inverse() else CFrame.identity
	local at = rest * p.pivot -- the pivot at rest, in the world
	if p.anim == "Wing" then
		-- Flaps about its hinge on the bird's own nose axis; the bird's side decides which way is up.
		local side = if host then (host.rest:PointToObjectSpace(rest.Position)).Z else p.pivot.Z
		return ride
			* rest
			* CFrame.new(p.pivot)
			* CFrame.Angles(PropCore.wingAngle(m.flap, side), 0, 0)
			* CFrame.new(-p.pivot)
	end
	if p.anim == "Bird" or p.anim == "Glide" then
		-- Circles the vertical line through its pivot, nose (+X) along the way it flies.
		local out = rest.Position - at
		local reach, heading = 1, PropCore.birdHeading(out.X, out.Z)
		if p.anim == "Glide" and p.radius > 1 then
			reach = math.max(1 + m.reach, 0.2)
			heading = PropCore.glideHeading(
				out.X,
				out.Z,
				p.radius * reach,
				m.reachRate * p.radius,
				m.orbitRate
			)
		end
		return ride
			* CFrame.new(at)
			* CFrame.Angles(0, m.orbit, 0)
			* CFrame.new(out.X * reach, out.Y + m.lift, out.Z * reach)
			* CFrame.Angles(0, heading, 0)
			* CFrame.Angles(-m.bank, 0, 0)
	end
	return ride
		* CFrame.new(at + Vector3.new(m.driftX, m.lift, m.driftZ))
		* CFrame.Angles(0, m.turn, 0)
		* rest.Rotation
		* CFrame.Angles(m.tiltX, 0, m.tiltZ)
		* CFrame.new(-p.pivot)
end

local function tint(p: Prop, value: number)
	p.part.Color = Color3.new(p.color.R * value, p.color.G * value, p.color.B * value)
end

-- ------------------------------------------------------------------ effects, from Roblox's own particle pictures only
local PICTURE = "rbxasset://textures/particles/%s_main.dds"
local function fades(from: number, middle: number): NumberSequence
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.15, from),
		NumberSequenceKeypoint.new(0.6, middle),
		NumberSequenceKeypoint.new(1, 1),
	})
end
local function particles(
	parent: Instance,
	picture: string,
	look: { [string]: any }
): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Texture = string.format(PICTURE, picture)
	e.LightInfluence = 0.6
	e.Rotation = NumberRange.new(0, 360)
	for key, value in look do
		(e :: any)[key] = value
	end
	e.Parent = parent
	return e
end
local function light(parent: Instance, color: number, brightness: number, range: number): PointLight
	local l = Instance.new("PointLight")
	l.Color = Color3.fromRGB(color // 65536, color // 256 % 256, color % 256)
	l.Brightness, l.Range, l.Shadows = brightness, range, false
	l.Parent = parent
	return l
end
local function wobble(t: number, seed: number): number
	return math.noise(t * FLICKER_SPEED, seed, 0.5) -- about -0.5 to 0.5
end
local function strength(): number
	local hour = Lighting.ClockTime
	return if hour < 6.5 or hour > 17.5 then 1 else BY_DAY
end
local function growing(from: number, to: number): NumberSequence
	return NumberSequence.new(from, to)
end
local WHITE = ColorSequence.new(Color3.new(1, 1, 1))
local UP, ANY = Vector2.new(12, 12), Vector2.new(180, 180)

-- p, where to play (an attachment at the emit point), and k: how big the part is, 1 for about four studs across.
local EFFECTS: { [string]: (p: Prop, at: Attachment, k: number) -> ((t: number) -> ())? } = {
	Fire = function(p, at, k)
		particles(at, "fire", {
			Rate = 12,
			Lifetime = NumberRange.new(0.5, 0.9),
			Speed = NumberRange.new(2 * k, 4 * k),
			SpreadAngle = UP,
			Size = growing(1.3 * k, 0.3 * k),
			Transparency = fades(0.35, 0.55),
			LightEmission = 0.8,
			LightInfluence = 0,
		})
		local l = light(at, 0xFF9A48, 1.6, math.min(14 + 8 * k, 40))
		return function(t)
			l.Brightness = (1.6 + wobble(t, p.phase * 97) * 1.2) * strength()
		end
	end,
	Embers = function(_, at, k)
		particles(at, "fire_sparks", {
			Rate = 5,
			Lifetime = NumberRange.new(1.4, 2.8),
			Speed = NumberRange.new(2, 5),
			SpreadAngle = Vector2.new(35, 35),
			Acceleration = Vector3.new(0.6, 1.2, 0),
			Size = growing(0.35 * k, 0),
			LightEmission = 1,
			LightInfluence = 0,
		})
		return nil
	end,
	Smoke = function(_, at, k)
		particles(at, "smoke", {
			Rate = 2.5,
			Lifetime = NumberRange.new(5, 8),
			Speed = NumberRange.new(2.5, 3.5),
			SpreadAngle = UP,
			Acceleration = Vector3.new(0.5, 0, 0.2),
			RotSpeed = NumberRange.new(-12, 12),
			Size = growing(1.2 * k, 5 * k),
			Color = ColorSequence.new(Color3.fromRGB(150, 150, 156)),
			Transparency = fades(0.62, 0.82),
		})
		return nil
	end,
	Steam = function(_, at, k)
		particles(at, "smoke", {
			Rate = 4,
			Lifetime = NumberRange.new(1.2, 2.2),
			Speed = NumberRange.new(2, 3),
			SpreadAngle = Vector2.new(20, 20),
			Size = growing(0.6 * k, 2.4 * k),
			Color = WHITE,
			Transparency = fades(0.6, 0.85),
		})
		return nil
	end,
	Lamp = function(_, at, k)
		local l = light(at, 0xFFCF87, 1, math.min(16 + 4 * k, 36))
		return function()
			l.Brightness = 2 * strength()
		end
	end,
	Glow = function(p, at, k)
		local l = light(at, 0xFFFFFF, 1, math.min(12 + 6 * k, 40))
		return function(t)
			l.Brightness = (0.9 + 0.5 * math.sin(t * 1.4 + p.phase * 6.28)) * strength()
		end
	end,
	Water = function(p, _, k)
		particles(p.part, "sparkles", {
			Rate = math.min(2 + p.part.Size.X * p.part.Size.Z / 60, 14),
			Lifetime = NumberRange.new(0.8, 1.6),
			Speed = NumberRange.new(0, 0.05),
			EmissionDirection = Enum.NormalId.Top,
			Size = growing(0.25 * math.min(k, 2), 0),
			Transparency = fades(0.5, 0.7),
			LightEmission = 0.4,
		})
		return nil
	end,
	Flow = function(p, _, k)
		particles(p.part, "smoke", {
			Rate = 8,
			Lifetime = NumberRange.new(0.7, 1.3),
			Speed = NumberRange.new(0.2, 0.6),
			EmissionDirection = Enum.NormalId.Top,
			Size = growing(0.4 * math.min(k, 2), 0.9 * math.min(k, 2)),
			Color = WHITE,
			Transparency = fades(0.6, 0.8),
		})
		return nil
	end,
	Fall = function(p, at, k)
		local foot = Instance.new("Attachment")
		foot.Position = Vector3.new(at.Position.X, -p.part.Size.Y / 2, at.Position.Z)
		foot.Parent = p.part
		particles(foot, "smoke", {
			Rate = 9,
			Lifetime = NumberRange.new(0.8, 1.6),
			Speed = NumberRange.new(2, 4),
			SpreadAngle = Vector2.new(70, 70),
			Acceleration = Vector3.new(0, -3, 0),
			Size = growing(0.7 * k, 2 * k),
			Color = WHITE,
			Transparency = fades(0.55, 0.8),
		})
		return nil
	end,
	Mist = function(_, at, k)
		particles(at, "smoke", {
			Rate = 1.5,
			Lifetime = NumberRange.new(6, 10),
			Speed = NumberRange.new(0.5, 1.2),
			SpreadAngle = Vector2.new(180, 8),
			EmissionDirection = Enum.NormalId.Front,
			Size = growing(3 * k, 6 * k),
			Color = ColorSequence.new(Color3.fromRGB(225, 232, 240)),
			Transparency = fades(0.85, 0.9),
		})
		return nil
	end,
	Motes = function(_, at, k)
		particles(at, "sparkles", {
			Rate = 5,
			Lifetime = NumberRange.new(3, 6),
			Speed = NumberRange.new(0.4, 1.4 * k),
			SpreadAngle = ANY,
			Size = growing(0.3, 0.1),
			Color = ColorSequence.new(Color3.fromRGB(255, 240, 170)),
			Transparency = fades(0.2, 0.4),
			LightEmission = 0.8,
			LightInfluence = 0,
		})
		return nil
	end,
	Snow = function(_, at, k)
		particles(at, "smoke", {
			Rate = 5,
			Lifetime = NumberRange.new(1.5, 3),
			Speed = NumberRange.new(2, 4),
			SpreadAngle = Vector2.new(30, 30),
			Acceleration = Vector3.new(2, -2, 0.5),
			Size = growing(0.4 * k, 1.6 * k),
			Color = WHITE,
			Transparency = fades(0.65, 0.85),
		})
		return nil
	end,
	Lightning = function(p, at, k)
		local l = light(at, 0xCFE0FF, 0, 60)
		local spark = particles(at, "sparkles", {
			Rate = 0,
			Lifetime = NumberRange.new(0.1, 0.3),
			Speed = NumberRange.new(10, 24),
			SpreadAngle = ANY,
			Size = growing(0.6 * k, 0),
			LightEmission = 1,
			LightInfluence = 0,
		})
		local random = Random.new(math.floor(p.phase * 1e6))
		local pause = LIGHTNING_PAUSE
		local nextAt = 0
		return function(t)
			if nextAt == 0 then
				nextAt = t + random:NextNumber(0, pause.Max)
			elseif t > nextAt then
				nextAt = t + random:NextNumber(pause.Min, pause.Max)
				l.Brightness = 6
				spark:Emit(14)
			else
				l.Brightness *= 0.8
			end
		end
	end,
}

local function play(p: Prop)
	local start = p.effect and EFFECTS[p.effect]
	if p.playing or not start then
		return
	end
	local at = Instance.new("Attachment")
	at.Name = "Effect"
	at.Position = p.part:GetAttribute("Emit") or Vector3.zero
	at.Parent = p.part
	local before: { [Instance]: boolean } = {}
	for _, child in p.part:GetChildren() do
		before[child] = true
	end
	local k = math.clamp(math.max(p.part.Size.X, p.part.Size.Z) / 4, 0.4, 4)
	local step = start(p, at, k)
	local made: { Instance } = { at }
	for _, child in p.part:GetChildren() do
		if not before[child] then
			table.insert(made, child)
		end
	end
	p.playing = { made = made, step = step }
end
local function quiet(p: Prop)
	if p.playing then
		for _, thing in p.playing.made do
			thing:Destroy()
		end
		p.playing = nil
	end
end

-- ------------------------------------------------------------------ what is near
local function added(part: Instance)
	if not part:IsA("BasePart") or props[part] then
		return
	end
	local id = part:GetAttribute("Id") :: number
	local pivot = part:GetAttribute("Pivot") or Vector3.zero
	local rest = part:GetAttribute("Rest") or part.CFrame
	local flat = pivot * Vector3.new(1, 0, 1)
	local p: Prop = {
		id = id,
		part = part,
		rest = rest,
		anim = part:GetAttribute("Anim") or "Static",
		pivot = pivot,
		phase = PropCore.phase(id),
		color = part.Color,
		host = part:GetAttribute("Of"),
		radius = flat.Magnitude,
		effect = part:GetAttribute("Effect"),
	}
	props[part] = p
	byId[id] = p
end
local function removed(part: Instance)
	local p = props[part :: BasePart]
	if p then
		quiet(p)
		props[part :: BasePart] = nil
		byId[part:GetAttribute("Id") :: number] = nil
	end
end
CollectionService:GetInstanceAddedSignal("WorldProp"):Connect(added)
CollectionService:GetInstanceRemovedSignal("WorldProp"):Connect(removed)
for _, part in CollectionService:GetTagged("WorldProp") do
	added(part)
end

local COLORS = { Pulse = true, Flicker = true, Strobe = true }
local moving: { Prop } = {} -- hosts before what rides on them
local playing: { Prop } = {}
local function look(focus: Vector3)
	local firsts, riders = {}, {}
	local heard: { { p: Prop, d: number } } = {}
	for _, p in props do
		local d = (p.rest.Position - focus).Magnitude
		local reach = if p.anim == "Foliage" then FOLIAGE_DISTANCE else cfg.AnimateRadius
		if d < reach and (p.anim ~= "Static" or p.host) then
			table.insert(if p.host then riders else firsts, p)
		else
			p.pose = nil
		end
		if p.effect then
			if d < EFFECT_DISTANCE then
				table.insert(heard, { p = p, d = d })
			else
				quiet(p)
			end
		end
	end
	table.sort(riders, function(a, b)
		return a.id < b.id
	end)
	table.sort(heard, function(a, b)
		return a.d < b.d
	end)
	table.clear(playing)
	for i, item in heard do
		if i <= MAX_EFFECTS then
			play(item.p)
			table.insert(playing, item.p)
		else
			quiet(item.p)
		end
	end
	moving = table.move(riders, 1, #riders, #firsts + 1, firsts)
end

local function settle()
	for _, p in props do
		quiet(p)
		p.pose = nil
		p.part.CFrame = p.rest
		p.part.Color = p.color
	end
	table.clear(moving)
	table.clear(playing)
end

local on, looked = false, 0
RunService.RenderStepped:Connect(function()
	local wanted = ENABLED and Workspace:GetAttribute("Props") ~= false
	if not wanted then
		if on then
			settle()
			on = false
		end
		return
	end
	on = true
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	-- The server's clock, so every player sees the same sail at the same angle.
	local t, now = Workspace:GetServerTimeNow() % 86400, os.clock()
	if now - looked > LOOK_EVERY then
		looked = now
		look(camera.CFrame.Position)
	end
	local parts, frames = {}, {}
	for _, p in moving do
		local host = p.host and byId[p.host]
		if COLORS[p.anim] then
			if p.anim == "Pulse" then
				local low = cfg.Pulse.MinimumBrightness
				tint(
					p,
					low
						+ (1 - low)
							* (0.5 + 0.5 * math.sin((t / cfg.Pulse.Period + p.phase) * 2 * math.pi))
				)
			elseif p.anim == "Flicker" then
				tint(p, 1 - FLICKER * math.clamp(0.5 + wobble(t, p.phase * 97), 0, 1))
			else
				tint(p, if (t / STROBE_SECONDS + p.phase) % 1 < 0.5 then 1 else 0.35)
			end
			if not host then
				continue
			end
		end
		-- Two wings of one bird beat together.
		local phase = if p.anim == "Wing" and host then host.phase else p.phase
		local pose = raw(p, PropCore.motion(p.anim, t, phase, cfg, p.radius), host)
		p.pose = pose
		table.insert(parts, p.part)
		table.insert(frames, pose)
	end
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
	for _, p in playing do
		local step = p.playing and p.playing.step
		if step then
			step(t)
		end
	end
end)
