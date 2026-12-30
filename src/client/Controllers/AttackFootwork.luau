--!strict
-- Full-body actions hide the movement tracks. While an attack allows free
-- footwork, sample the same seven R15 poses at the animator's shared stride
-- phase. No second animator, extra tracks, root motion or changes to hit timing.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local AnimationCore = require(ReplicatedStorage:WaitForChild("Luckbound").Core.AnimationCore)
local AttackFootwork = {}

type Joint = Motor6D | AnimationConstraint
type Layer = { Track: AnimationTrack, Weight: number }
type Frame = { CFrame }
type Gait = { Layer: Layer, Frames: { Frame }, Strike: number }
export type Rig = {
	Joints: { Joint },
	Waist: Joint,
	Neck: Joint?,
	ChestYaw: number?,
	WaistYaw: number?,
	Arm: { Joint },
	Floor: RaycastParams,
	HipMounts: { [number]: CFrame },
	Gaits: { Gait },
	Pose: Frame,
}

-- Order is shared by the transform cache and the bound joints.
local PARTS = {
	"LowerTorso",
	"LeftUpperLeg",
	"LeftLowerLeg",
	"LeftFoot",
	"RightUpperLeg",
	"RightLowerLeg",
	"RightFoot",
}
local JOINTS = { "Root", "LeftHip", "LeftKnee", "LeftAnkle", "RightHip", "RightKnee", "RightAnkle" }
local samples: { [string]: { Frame } } = {}

local function mount(joint: Joint, first: boolean): CFrame
	if joint:IsA("Motor6D") then
		return if first then joint.C0 else joint.C1
	end
	local attachment = if first then joint.Attachment0 else joint.Attachment1
	return if attachment then attachment.CFrame else CFrame.identity
end

local function framesOf(sequence: KeyframeSequence): { Frame }?
	local cached = samples[sequence.Name]
	if cached then
		return cached
	end
	local keys = sequence:GetKeyframes()
	if #keys < 2 then
		return nil
	end
	table.sort(keys, function(a, b)
		return a.Time < b.Time
	end)
	local frames: { Frame } = {}
	for i, key in keys do
		-- run_gait and mocap_locomotion export uniformly sampled loops,
		-- including the closing key. Never assume this of external overrides.
		local row: Frame = {}
		for j, name in PARTS do
			local pose = key:FindFirstChild(name, true)
			if not pose or not pose:IsA("Pose") then
				return nil
			end
			row[j] = pose.CFrame
		end
		frames[i] = row
	end
	samples[sequence.Name] = frames
	return frames
end

function AttackFootwork.bind(
	character: Model,
	folder: Instance?,
	layers: { [string]: Layer },
	contacts: { [string]: number },
	overrides: { [string]: string }
): Rig?
	local joints: { Joint } = {}
	for i, name in PARTS do
		local part = character:FindFirstChild(name)
		local joint = part and part:FindFirstChild(JOINTS[i])
		if not joint or not (joint:IsA("Motor6D") or joint:IsA("AnimationConstraint")) then
			return nil
		end
		joints[i] = joint
	end
	local upper = character:FindFirstChild("UpperTorso")
	local waist = upper and upper:FindFirstChild("Waist")
	if not waist or not (waist:IsA("Motor6D") or waist:IsA("AnimationConstraint")) then
		return nil
	end
	local gaits: { Gait } = {}
	for name, strike in contacts do
		local layer = layers[name]
		local sequence = folder and folder:FindFirstChild(name)
		if layer and not overrides[name] and sequence and sequence:IsA("KeyframeSequence") then
			local frames = framesOf(sequence)
			if frames then
				table.insert(gaits, { Layer = layer, Frames = frames, Strike = strike })
			end
		end
	end
	local head = character:FindFirstChild("Head")
	local neck = head and head:FindFirstChild("Neck")
	local arm: { Joint } = { joints[1], waist }
	for _, pair in
		{
			{ "RightUpperArm", "RightShoulder" },
			{ "RightLowerArm", "RightElbow" },
			{ "RightHand", "RightWrist" },
		}
	do
		local part = character:FindFirstChild(pair[1])
		local joint = part and part:FindFirstChild(pair[2])
		if not joint or not (joint:IsA("Motor6D") or joint:IsA("AnimationConstraint")) then
			table.clear(arm)
			break
		end
		table.insert(arm, joint)
	end
	local floor = RaycastParams.new()
	floor.FilterDescendantsInstances = { character }
	floor.RespectCanCollide = true
	local toPelvis = mount(joints[1], false):Inverse()
	local hips: { [number]: CFrame } = {}
	for i, name in PARTS do
		if name == "LeftUpperLeg" or name == "RightUpperLeg" then
			hips[i] = toPelvis * mount(joints[i], true)
		end
	end
	return {
		Joints = joints,
		Waist = waist,
		Neck = if neck and (neck:IsA("Motor6D") or neck:IsA("AnimationConstraint"))
			then neck
			else nil,
		HipMounts = hips,
		Arm = arm,
		Floor = floor,
		Gaits = gaits,
		Pose = {},
	}
end

-- Called only in PreSimulation after a fresh animation evaluation.
function AttackFootwork.apply(rig: Rig, phase: number, alpha: number, minimum: number)
	local weight = 0
	local pose = rig.Pose
	for _, gait in rig.Gaits do
		local layer = gait.Layer
		local w = layer.Weight
		if w <= minimum or layer.Track.Length <= 0 then
			continue
		end
		local frames = gait.Frames
		local sample = ((phase + gait.Strike) % 1) * (#frames - 1)
		local i = math.floor(sample)
		local a, b = frames[i + 1], frames[i + 2]
		for j = 1, #PARTS do
			local value = a[j]:Lerp(b[j], sample - i)
			pose[j] = if weight == 0 then value else pose[j]:Lerp(value, w / (weight + w))
		end
		weight += w
	end
	if weight == 0 then
		return
	end
	local root = rig.Joints[1]
	local attack = root.Transform.Rotation
	for i, joint in rig.Joints do
		joint.Transform = joint.Transform:Lerp(pose[i], alpha)
	end
	-- Restore the swing before limiting the finished pose, including any
	-- opposing yaw from an angled stride.
	rig.Waist.Transform = root.Transform.Rotation:Inverse() * attack * rig.Waist.Transform
end

local function heading(frame: CFrame): number
	local forward = frame.LookVector
	return math.atan2(-forward.X, -forward.Z)
end

--- Bound chest heading even when stationary. If a sideways gait would wind
--- the waist too far, share the remaining turn with the pelvis. Conjugating
--- the inverse turn through each hip mount keeps the whole leg in place.
function AttackFootwork.limitTwist(rig: Rig, tune: any, dt: number, swing: number)
	local root, waist = rig.Joints[1], rig.Waist
	local base = root.Transform.Rotation
	local chest = base * waist.Transform.Rotation
	local ease = tune.CombatYawEaseDegrees
	local yaw = heading(chest)
	local drive = 1 - (1 - tune.CombatSwingYawScale) * swing
	local goal = AnimationCore.limitYaw(yaw * drive, tune.CombatChestYawDegrees, ease)
	local chestYaw = AnimationCore.followCombatYaw(rig.ChestYaw, goal, dt, tune)
	-- Filter the two targets in parallel. Deriving the waist target from the
	-- filtered chest would add a second delay and jerk the hips on a reversal.
	local wanted = base:Inverse() * CFrame.Angles(0, goal - yaw, 0) * chest
	local waistGoal = AnimationCore.limitYaw(heading(wanted), tune.CombatWaistYawDegrees, ease)
	local waistYaw = AnimationCore.followCombatYaw(rig.WaistYaw, waistGoal, dt, tune)
	rig.ChestYaw, rig.WaistYaw = chestYaw, waistYaw
	local bounded = CFrame.Angles(0, chestYaw - yaw, 0) * chest
	local relative = base:Inverse() * bounded
	local share = heading(relative) - waistYaw
	if math.abs(share) > 1e-5 then
		local pelvis = CFrame.Angles(0, share, 0)
		root.Transform *= pelvis
		local undo = pelvis:Inverse()
		for index, offset in rig.HipMounts do
			local hip = rig.Joints[index]
			hip.Transform = offset:Inverse() * undo * offset * hip.Transform
		end
		relative = undo * relative
	end
	waist.Transform = relative + waist.Transform.Position
	-- Keep the gaze near the authored direction without transferring the
	-- removed twist to the neck. Both hands move with the chest as a unit.
	local neck = rig.Neck
	if neck then
		local gaze = bounded:Inverse() * chest * neck.Transform.Rotation
		local angle = heading(gaze)
		local trim = angle - AnimationCore.limitYaw(angle, tune.CombatNeckYawDegrees, ease)
		neck.Transform = CFrame.Angles(0, -trim, 0) * gaze + neck.Transform.Position
	end
end

--- Follow the freshly evaluated pose down to the wrist. World part positions
--- still describe the previous physics step, which is too late on a fast cut.
local function wristFrame(arm: { Joint }, base: CFrame): CFrame
	local frame = base
	for i, joint in arm do
		frame = frame * mount(joint, true) * joint.Transform
		if i < #arm then
			frame *= mount(joint, false):Inverse()
		end
	end
	return frame
end

--- Cancel the sideways carry's residual yaw about character up, preserving
--- the blade's pitch and the full motion of the torso and sword arm.
function AttackFootwork.turnCarry(rig: Rig, angle: number)
	local arm = rig.Arm
	if #arm == 0 then
		return
	end
	local frame = wristFrame(arm, CFrame.identity)
	local wrist = arm[#arm]
	wrist.Transform *= CFrame.fromAxisAngle(frame:VectorToObjectSpace(Vector3.yAxis), angle)
end

function AttackFootwork.touchGround(
	rig: Rig,
	root: BasePart,
	hipHeight: number,
	grip: Motor6D,
	tipY: number,
	weight: number,
	tune: any
)
	local arm = rig.Arm
	if #arm == 0 then
		return
	end
	local frame = wristFrame(arm, root.CFrame)
	local wrist = arm[#arm]
	local weapon = frame
		* mount(wrist, false):Inverse()
		* grip.C0
		* grip.Transform
		* grip.C1:Inverse()
	local offset = weapon * (Vector3.yAxis * tipY) - frame.Position
	local flat = Vector3.new(offset.X, 0, offset.Z)
	if flat.Magnitude < 1e-4 then
		return
	end
	local ground = root.Position.Y - hipHeight - root.Size.Y / 2
	local axis = flat.Unit
	local reach = offset.Magnitude
	local goal = 0
	-- Intersect the tip's circular arc with the local floor plane. Re-projecting
	-- height alone oscillates between near and far on a steep downhill cut.
	-- Sample halfway out first so the initial probe cannot overshoot a
	-- descending bank. Then check the predicted contact across terrain seams.
	for probe = 1, 2 do
		local run = if probe == 1 then reach / 2 else reach * math.cos(goal)
		local point = frame.Position + axis * run
		local from = Vector3.new(point.X, ground + tune.ContactProbeHeight, point.Z)
		local hit = workspace:Raycast(
			from,
			-Vector3.yAxis * (tune.ContactProbeHeight + tune.ContactProbeDepth),
			rig.Floor
		)
		if not hit or hit.Normal.Y <= 0 then
			return
		end
		local normal = Vector2.new(hit.Normal:Dot(axis), hit.Normal.Y).Unit
		local rise = hit.Position.Y + tune.ContactTipClearance - frame.Position.Y
		local distance = normal:Dot(Vector2.new(run, rise))
		if math.abs(distance) >= reach then
			return
		end
		goal = math.asin(distance / reach) - math.atan2(normal.X, normal.Y)
		if math.abs(goal) > math.pi / 2 then
			return
		end
	end
	local pitch = math.atan2(offset.Y, flat.Magnitude)
	local limit = math.rad(tune.ContactWristDegrees)
	local turn = frame:VectorToObjectSpace(axis:Cross(Vector3.yAxis))
	wrist.Transform *= CFrame.fromAxisAngle(turn, math.clamp(goal - pitch, -limit, limit) * weight)
end

return AttackFootwork
