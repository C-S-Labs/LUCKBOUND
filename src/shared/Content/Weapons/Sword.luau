--!strict
-- FIXTURE_SWEEP (build spec 7.9). One weapon per file: adding or changing a weapon is a content edit in its own file.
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
		Id = "FIXTURE_SWEEP",
		Class = "SWORD",
		DisplayName = "Fixture Sweep",
		Model = {
			RootPartName = "Handle",
			LengthStuds = 5.8,
			Parts = {
				part(
					"Handle",
					"Block",
					{ X = 0.35, Y = 1.6, Z = 0.35 },
					{ X = 0, Y = 0, Z = 0 },
					DARK
				),
				part(
					"Guard",
					"Block",
					{ X = 1.5, Y = 0.25, Z = 0.4 },
					{ X = 0, Y = 0.9, Z = 0 },
					STEEL,
					"Metal"
				),
				part(
					"Blade",
					"Block",
					{ X = 0.4, Y = 4, Z = 0.12 },
					{ X = 0, Y = 3, Z = 0 },
					STEEL,
					"Metal"
				),
			},
		},
		GripId = "ONE",
		Grip = { Offset = { X = 0, Y = 0, Z = 0 }, Rotation = { X = -25, Y = 105, Z = 0 } },
		StanceId = "FIXTURE_ONEHAND",
		DamageProfile = { Base = 20, Type = "PHYSICAL" },
		Moveset = {
			Entry = { GROUND = { LIGHT = "SWEEP_L1", HEAVY = "SWEEP_H1" } },
			Attacks = {
				SWEEP_L1 = {
					Id = "SWEEP_L1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_SWEEP_L1" },
					Timeline = {
						StartupSeconds = 0.16,
						ActiveSeconds = 0.16,
						RecoverySeconds = 0.3,
					},
					StaminaCost = 12,
					Damage = 1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 8,
						Height = 5,
						StartAngle = 95,
						EndAngle = -75,
						BladeWidthDegrees = 24,
					},
					-- A short stepping slash: the step is this attack's own.
					Movement = {
						SpeedMultiplier = 0,
						Face = true,
						StepSpeed = 14,
						StepSeconds = 0.14,
						StepStartAt = 0.1,
					},
					Next = { LIGHT = "SWEEP_L2" },
					Combo = { OpenAt = 0.2, TransitionAt = 0.42 },
					Cancels = { ROLL = { From = 0.3, To = 0.6 } },
					Impact = { StaggerWeight = 1 },
				},
				SWEEP_L2 = {
					Id = "SWEEP_L2",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_SWEEP_L2" },
					Timeline = {
						StartupSeconds = 0.14,
						ActiveSeconds = 0.18,
						RecoverySeconds = 0.36,
					},
					StaminaCost = 12,
					Damage = 1.1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 8,
						Height = 5,
						StartAngle = -80,
						EndAngle = 95,
						BladeWidthDegrees = 24,
					},
					Movement = { SpeedMultiplier = 0.1, Face = true },
					Next = { LIGHT = "SWEEP_L3" },
					Combo = { OpenAt = 0.2, TransitionAt = 0.44 },
					Cancels = { ROLL = { From = 0.3, To = 0.64 } },
					Impact = { StaggerWeight = 1 },
				},
				-- The finisher: a diagonal overhead chop.
				SWEEP_L3 = {
					Id = "SWEEP_L3",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_SWEEP_L3" },
					Timeline = {
						StartupSeconds = 0.2,
						ActiveSeconds = 0.18,
						RecoverySeconds = 0.4,
					},
					StaminaCost = 14,
					Damage = 1.4,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7.5,
						Height = 5,
						StartAngle = 55,
						EndAngle = -35,
						BladeWidthDegrees = 30,
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Cancels = { ROLL = { From = 0.4, To = 0.78 } },
					Impact = { StaggerWeight = 2 },
				},
				SWEEP_H1 = {
					Id = "SWEEP_H1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_SWEEP_H1" },
					Timeline = {
						StartupSeconds = 0.32,
						ActiveSeconds = 0.2,
						RecoverySeconds = 0.42,
					},
					StaminaCost = 22,
					Damage = 1.8,
					Delivery = {
						Kind = "SWEEP",
						Reach = 8,
						Height = 5,
						StartAngle = 100,
						EndAngle = -70,
						BladeWidthDegrees = 34,
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Cancels = { ROLL = { From = 0.66, To = 0.94 } },
					Impact = { StaggerWeight = 2 },
				},
			},
		},
		AltGrips = {
			-- Both hands on the hilt: slower, heavier, wider.
			TWO = {
				Grip = { Offset = { X = 0, Y = 0.4, Z = 0 }, Rotation = { X = -25, Y = 75, Z = 0 } },
				StanceId = "FIXTURE_TWOHAND_SWORD",
				Moveset = {
					Entry = { GROUND = { LIGHT = "SWEEP2H_L1", HEAVY = "SWEEP2H_H1" } },
					Attacks = {
						SWEEP2H_L1 = {
							Id = "SWEEP2H_L1",
							Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_SWEEP2H_L1" },
							Timeline = {
								StartupSeconds = 0.24,
								ActiveSeconds = 0.18,
								RecoverySeconds = 0.42,
							},
							StaminaCost = 16,
							Damage = 1.5,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7.5,
								Height = 5,
								StartAngle = 90,
								EndAngle = -70,
								BladeWidthDegrees = 26,
							},
							Movement = { SpeedMultiplier = 0, Face = true },
							Next = { LIGHT = "SWEEP2H_L2" },
							Combo = { OpenAt = 0.3, TransitionAt = 0.62 },
							Cancels = { ROLL = { From = 0.5, To = 0.84 } },
							Impact = { StaggerWeight = 2 },
						},
						SWEEP2H_L2 = {
							Id = "SWEEP2H_L2",
							Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_SWEEP2H_L2" },
							Timeline = {
								StartupSeconds = 0.22,
								ActiveSeconds = 0.18,
								RecoverySeconds = 0.46,
							},
							StaminaCost = 16,
							Damage = 1.6,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7.5,
								Height = 5,
								StartAngle = -80,
								EndAngle = 90,
								BladeWidthDegrees = 26,
							},
							Movement = { SpeedMultiplier = 0, Face = true },
							Cancels = { ROLL = { From = 0.52, To = 0.86 } },
							Impact = { StaggerWeight = 2 },
						},
						SWEEP2H_H1 = {
							Id = "SWEEP2H_H1",
							Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_SWEEP2H_H1" },
							Timeline = {
								StartupSeconds = 0.36,
								ActiveSeconds = 0.22,
								RecoverySeconds = 0.5,
							},
							StaminaCost = 28,
							Damage = 2.6,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7.5,
								Height = 5,
								StartAngle = 90,
								EndAngle = -90,
								BladeWidthDegrees = 36,
							},
							Movement = { SpeedMultiplier = 0, Face = true },
							Cancels = { ROLL = { From = 0.76, To = 1.08 } },
							Impact = { StaggerWeight = 3 },
						},
					},
				},
			},
		},
	},
}
