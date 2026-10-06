--!strict
-- FIXTURE_HEAVY (build spec 7.9). One weapon per file: adding or changing a weapon is a content edit in its own file.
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
local DARK = { R = 0.22, G = 0.18, B = 0.16 }

return {
	{
		Id = "FIXTURE_HEAVY",
		Class = "GREATSWORD",
		DisplayName = "Fixture Heavy",
		Model = {
			RootPartName = "Handle",
			LengthStuds = 8.2,
			Parts = {
				part(
					"Handle",
					"Block",
					{ X = 0.45, Y = 1.8, Z = 0.45 },
					{ X = 0, Y = 0, Z = 0 },
					DARK
				),
				part(
					"Guard",
					"Block",
					{ X = 2.2, Y = 0.35, Z = 0.55 },
					{ X = 0, Y = 1, Z = 0 },
					STEEL,
					"Metal"
				),
				part(
					"Blade",
					"Block",
					{ X = 0.9, Y = 6.2, Z = 0.2 },
					{ X = 0, Y = 4.2, Z = 0 },
					STEEL,
					"Metal"
				),
			},
		},
		GripId = "TWO",
		Grip = { Offset = { X = 0, Y = 0.35, Z = 0 }, Rotation = { X = -20, Y = 75, Z = 0 } },
		StanceId = "FIXTURE_TWOHAND_HEAVY",
		DamageProfile = { Base = 28, Type = "PHYSICAL" },
		Moveset = {
			-- LIGHT is a CHOP chain, HEAVY a separate overhead SLAM.
			Entry = { GROUND = { LIGHT = "HEAVY_L1", HEAVY = "HEAVY_H1" } },
			Attacks = {
				-- Commitment is the ABSENCE of Cancels plus a rooted movement
				-- policy and a long recovery: no cancel windows are declared.
				HEAVY_L1 = {
					Id = "HEAVY_L1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_HEAVY_L1" },
					Timeline = {
						StartupSeconds = 0.45,
						ActiveSeconds = 0.22,
						RecoverySeconds = 0.6,
					},
					StaminaCost = 28,
					Damage = 3,
					Delivery = {
						Kind = "SWEEP",
						Reach = 9.5,
						Height = 6,
						StartAngle = 105,
						EndAngle = -85,
						BladeWidthDegrees = 40,
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Next = { LIGHT = "HEAVY_L2" },
					Combo = { OpenAt = 0.7, TransitionAt = 1.0 },
					Impact = { StaggerWeight = 4 },
				},
				HEAVY_L2 = {
					Id = "HEAVY_L2",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_HEAVY_L2" },
					Timeline = {
						StartupSeconds = 0.4,
						ActiveSeconds = 0.22,
						RecoverySeconds = 0.65,
					},
					StaminaCost = 28,
					Damage = 3.2,
					Delivery = {
						Kind = "SWEEP",
						Reach = 9.5,
						Height = 6,
						StartAngle = -85,
						EndAngle = 100,
						BladeWidthDegrees = 40,
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Impact = { StaggerWeight = 4 },
				},
				-- The slam: a radial fan in front, long wind-up.
				HEAVY_H1 = {
					Id = "HEAVY_H1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_HEAVY_H1" },
					Timeline = {
						StartupSeconds = 0.8,
						ActiveSeconds = 0.22,
						RecoverySeconds = 0.9,
					},
					StaminaCost = 38,
					Damage = 4.5,
					Delivery = {
						Kind = "SWEEP",
						Reach = 9.5,
						Height = 6,
						StartAngle = 30,
						EndAngle = -30,
						BladeWidthDegrees = 70,
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Impact = { StaggerWeight = 6 },
				},
			},
		},
	},
}
