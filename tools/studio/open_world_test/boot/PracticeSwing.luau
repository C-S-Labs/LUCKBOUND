--!strict
-- TEST PLACE ONLY. A swing that hits nothing: it exists so the owner can feel
-- where an attack would go. The direction is taken once, when the swing
-- starts, and a flat marker stays on the ground along it, so turning the
-- screen mid-swing shows that the direction does not move. No damage, no hit
-- detection. Combat itself is closed (build spec §7).

local ContextActionService = game:GetService("ContextActionService")
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local PracticeSwing = {}

local SWING = {
	DurationSeconds = 0.45,
	SpeedMultiplier = 0.35, -- the feet slow, they do not stop
	AllowRoll = false,
	AllowJump = false,
	AllowSprint = false,
	Source = "PRACTICE_SWING",
}
-- Roblox's stock R15 tool slash; the character's own Animate script is asked first.
local SLASH = "rbxassetid://522635514"
local MARKER_SIZE = Vector3.new(0.5, 0.08, 7) -- studs
local MARKER_AHEAD = 1.5 -- studs from the player to the near end
local MARKER_SECONDS = 1
local MARKER_COLOR = Color3.fromRGB(236, 232, 220)
local GROUND_REACH = 12 -- studs down from the root

local player = Players.LocalPlayer
local locomotion: any = nil
local busyUntil = 0
local track: AnimationTrack? = nil
local trackOwner: Model? = nil

local function slashTrack(character: Model): AnimationTrack?
	if trackOwner == character then
		return track
	end
	trackOwner, track = character, nil
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
	if not animator then
		return nil
	end
	local animate = character:FindFirstChild("Animate")
	local holder = animate and animate:FindFirstChild("toolslash")
	local stock = holder and holder:FindFirstChildOfClass("Animation")
	local animation = Instance.new("Animation")
	animation.AnimationId = if stock and stock.AnimationId ~= "" then stock.AnimationId else SLASH
	local ok, loaded = pcall(function()
		return animator:LoadAnimation(animation)
	end)
	if ok then
		loaded.Priority = Enum.AnimationPriority.Action3
		loaded.Looped = false
		track = loaded
	else
		warn(`[PracticeSwing] no slash animation: {loaded}`)
	end
	return track
end

local function showMarker(character: Model, root: BasePart, direction: Vector3)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { character }
	params.RespectCanCollide = true
	local hit = Workspace:Raycast(root.Position, Vector3.new(0, -GROUND_REACH, 0), params)
	if not hit then
		return -- in the air: nothing to lie on
	end
	-- Laid along the slope, pointing the way the swing goes.
	local up = hit.Normal
	local along = (direction - up * direction:Dot(up)).Unit
	local marker = Instance.new("Part")
	marker.Name = "PracticeSwingMarker"
	marker.Anchored = true
	marker.CanCollide, marker.CanQuery, marker.CanTouch = false, false, false
	marker.CastShadow = false
	marker.Material = Enum.Material.SmoothPlastic
	marker.Color = MARKER_COLOR
	marker.Transparency = 0.2
	marker.Size = MARKER_SIZE
	local at = hit.Position + along * (MARKER_AHEAD + MARKER_SIZE.Z / 2) + up * 0.1
	marker.CFrame = CFrame.lookAt(at, at + along, up)
	marker.Parent = Workspace
	Debris:AddItem(marker, MARKER_SECONDS)
end

local function swing()
	local now = os.clock()
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if now < busyUntil or not character or not root or not root:IsA("BasePart") then
		return
	end
	local direction = locomotion.strike(SWING)
	if typeof(direction) ~= "Vector3" or direction.Magnitude < 1e-3 then
		return
	end
	busyUntil = now + SWING.DurationSeconds
	local slash = slashTrack(character)
	if slash then
		slash:Play(0.05)
		-- The whole clip fits the swing, once its length is known.
		if slash.Length > 0 then
			slash:AdjustSpeed(slash.Length / SWING.DurationSeconds)
		end
	end
	showMarker(character, root, direction.Unit)
end

function PracticeSwing.init(movement: any): ()
	locomotion = movement
	-- A click on a button or panel never arrives here: the interface takes it.
	ContextActionService:BindAction("LuckboundPracticeSwing", function(_, inputState)
		if inputState == Enum.UserInputState.Begin then
			swing()
		end
		return Enum.ContextActionResult.Pass
	end, true, Enum.UserInputType.MouseButton1, Enum.KeyCode.ButtonR2)
	ContextActionService:SetTitle("LuckboundPracticeSwing", "Swing")
end

return PracticeSwing
