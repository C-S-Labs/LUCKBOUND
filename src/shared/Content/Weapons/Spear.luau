--!strict
-- FIXTURE_THRUST (build spec 7.9). One weapon per file: adding or changing a weapon is a content edit in its own file.
-- The conventions (Grip semantics, Rotation.Y roll, Timeline cap, SWEEP angles) are documented in
-- docs/COMBAT_FOUNDATION.md section 2 and 9b and apply unchanged to every weapon file in this folder.

local function part(
	name: string,
	shape: string,
	size: any,
	offset: any,
	color: any,
	material: string?
)
	return {
		Name = name,
		Shape = shape,
		Size = size,
		Offset = offset,
		Color = color,
		Material = material,
	}
end

local STEEL = { R = 0.78, G = 0.8, B = 0.84 }
local WOOD = { R = 0.45, G = 0.31, B = 0.18 }

return {
	{
		Id = "FIXTURE_THRUST",
		Class = "SPEAR",
		DisplayName = "Fixture Thrust",
		Model = {
			RootPartName = "Shaft",
			LengthStuds = 11,
			Parts = {
				part("Shaft", "Block", { X = 0.3, Y = 9, Z = 0.3 }, { X = 0, Y = 0, Z = 0 }, WOOD),
				part(
					"Head",
					"Block",
					{ X = 0.6, Y = 2, Z = 0.15 },
					{ X = 0, Y = 5.5, Z = 0 },
					STEEL,
					"Metal"
				),
			},
		},
		-- Held 3.5 studs from the butt: the shaft passes through the fist.
		GripId = "TWO",
		Grip = { Offset = { X = 0, Y = -1, Z = 0 }, Rotation = { X = -40, Y = 0, Z = 0 } },
		StanceId = "FIXTURE_POLEARM",
		DamageProfile = { Base = 20, Type = "PHYSICAL" },
		Moveset = {
			-- LIGHT = jabs, HEAVY = a wide slash with its own clip.
			Entry = { GROUND = { LIGHT = "THRUST_L1", HEAVY = "THRUST_H1" } },
			Attacks = {
				THRUST_L1 = {
					Id = "THRUST_L1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_THRUST_L1" },
					Timeline = {
						StartupSeconds = 0.22,
						ActiveSeconds = 0.12,
						RecoverySeconds = 0.46,
					},
					StaminaCost = 14,
					Damage = 1.2,
					Delivery = {
						Kind = "THRUST",
						Reach = 12,
						Radius = 1.2,
						TipLength = 3,
						TipStartFraction = 0.35,
						TipEndFraction = 1,
						Height = 4,
					},
					-- The drive: forward, into the thrust.
					Movement = {
						SpeedMultiplier = 0,
						Face = true,
						StepSpeed = 26,
						StepSeconds = 0.16,
						StepStartAt = 0.18,
					},
					Next = { LIGHT = "THRUST_L3" },
					Combo = { OpenAt = 0.3, TransitionAt = 0.5 },
					Cancels = { ROLL = { From = 0.55, To = 0.8 } },
					Impact = { StaggerWeight = 1 },
				},
				-- The lunge: a longer, faster step into a deeper jab.
				THRUST_L3 = {
					Id = "THRUST_L3",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_THRUST_L3" },
					Timeline = {
						StartupSeconds = 0.26,
						ActiveSeconds = 0.14,
						RecoverySeconds = 0.55,
					},
					StaminaCost = 18,
					Damage = 1.6,
					Delivery = {
						Kind = "THRUST",
						Reach = 13,
						Radius = 1.2,
						TipLength = 3,
						TipStartFraction = 0.35,
						TipEndFraction = 1,
						Height = 4,
					},
					Movement = {
						SpeedMultiplier = 0,
						Face = true,
						StepSpeed = 30,
						StepSeconds = 0.18,
						StepStartAt = 0.18,
					},
					Cancels = { ROLL = { From = 0.6, To = 0.95 } },
					Impact = { StaggerWeight = 2 },
				},
				-- The wide slash: a heavy of its own.
				THRUST_H1 = {
					Id = "THRUST_H1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_THRUST_H1" },
					Timeline = {
						StartupSeconds = 0.34,
						ActiveSeconds = 0.18,
						RecoverySeconds = 0.5,
					},
					StaminaCost = 22,
					Damage = 1.8,
					Delivery = {
						Kind = "SWEEP",
						Reach = 9,
						Height = 4.5,
						StartAngle = 85,
						EndAngle = -65,
						BladeWidthDegrees = 14,
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Cancels = { ROLL = { From = 0.7, To = 1.02 } },
					Impact = { StaggerWeight = 2 },
				},
			},
		},
	},
}
