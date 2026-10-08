--!strict
-- FIXTURE_SWEEP (build spec 7.9). One weapon per file: adding or changing a weapon is a content edit in its own file.
-- The conventions (Grip semantics, Rotation.Y roll, Timeline cap, SWEEP angles) are documented in
-- docs/COMBAT_FOUNDATION.md section 2 and 9b and apply unchanged to every weapon file in this folder.
--
-- Round 3: the clips come from tools/motion_specs/sword.py (docs/design/combat_motion/SWORD_AUTHORING_NOTES.md).
-- One grip: a 3-hit light chain (diagonal down-cut, rising return cut, lunging thrust) and a lunging overhead heavy.
-- Two grip (Z): slower, wider and heavier: a diagonal cut, a rising cut and a wide horizontal heavy.
-- Every Start/EndAngle is the MEASURED tip azimuth of the baked clip over its Active window (tools/clip_check.py).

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
		Grip = { Offset = { X = 0, Y = 0, Z = 0 }, Rotation = { X = -15, Y = 90, Z = 0 } },
		StanceId = "FIXTURE_ONEHAND",
		DamageProfile = { Base = 20, Type = "PHYSICAL" },
		Moveset = {
			Entry = { GROUND = { LIGHT = "SWEEP_L1", HEAVY = "SWEEP_H1" } },
			Attacks = {
				-- L1: a diagonal down-cut, up over the right shoulder and across to low left.
				SWEEP_L1 = {
					Id = "SWEEP_L1",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_L1",
						FadeInSeconds = 0.05,
						FadeOutSeconds = 0.16,
					},
					Timeline = {
						StartupSeconds = 0.47,
						ActiveSeconds = 0.1,
						RecoverySeconds = 0.43,
					},
					StaminaCost = 12,
					Damage = 1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = -1,
						EndAngle = -22,
						BladeWidthDegrees = 28,
					},
					-- Rig proof (tools/combat_rig.py): Elden Ring straight-sword timing, the step lands with the strike.
					Movement = {
						SpeedMultiplier = 0,
						Face = true,
						StepSpeed = 12,
						StepSeconds = 0.14,
						StepStartAt = 0.38,
					},
					Next = { LIGHT = "SWEEP_L2" },
					Combo = { OpenAt = 0.35, TransitionAt = 0.62 },
					Cancels = { ROLL = { From = 0.65, To = 1 } },
					Impact = { StaggerWeight = 1 },
				},
				-- L2: the opposite-side return, a rising cut launched from L1's low-left finish.
				SWEEP_L2 = {
					Id = "SWEEP_L2",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_L2",
						FadeOutSeconds = 0.16,
						ChainFadeInSeconds = 0.05,
					},
					Timeline = {
						StartupSeconds = 0.13,
						ActiveSeconds = 0.15,
						RecoverySeconds = 0.33,
					},
					StaminaCost = 12,
					Damage = 1.1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = -34,
						EndAngle = 56,
						BladeWidthDegrees = 28,
					},
					Movement = {
						SpeedMultiplier = 0.1,
						Face = true,
						StepSpeed = 9,
						StepSeconds = 0.12,
						StepStartAt = 0.08,
					},
					Next = { LIGHT = "SWEEP_L3" },
					Combo = { OpenAt = 0.16, TransitionAt = 0.38 },
					Cancels = { ROLL = { From = 0.28, To = 0.58 } },
					Impact = { StaggerWeight = 1 },
				},
				-- L3: the committed finisher, a lunging thrust (the lunge is the authored step).
				SWEEP_L3 = {
					Id = "SWEEP_L3",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_L3",
						FadeOutSeconds = 0.18,
						ChainFadeInSeconds = 0.05,
					},
					Timeline = {
						StartupSeconds = 0.22,
						ActiveSeconds = 0.16,
						RecoverySeconds = 0.4,
					},
					StaminaCost = 14,
					Damage = 1.4,
					Delivery = {
						Kind = "THRUST",
						Reach = 7.5,
						Radius = 1,
						TipLength = 3,
						TipStartFraction = 0.35,
						TipEndFraction = 1,
						Height = 4,
					},
					Movement = {
						SpeedMultiplier = 0,
						Face = true,
						StepSpeed = 20,
						StepSeconds = 0.14,
						StepStartAt = 0.16,
					},
					Cancels = { ROLL = { From = 0.4, To = 0.74 } },
					Impact = { StaggerWeight = 2 },
				},
				-- Heavy: a lunging overhead chop.
				SWEEP_H1 = {
					Id = "SWEEP_H1",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_H1",
						FadeInSeconds = 0.07,
						FadeOutSeconds = 0.2,
					},
					Timeline = {
						StartupSeconds = 0.3,
						ActiveSeconds = 0.18,
						RecoverySeconds = 0.42,
					},
					StaminaCost = 22,
					Damage = 1.8,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = 15,
						EndAngle = 5,
						BladeWidthDegrees = 34,
					},
					Movement = {
						SpeedMultiplier = 0,
						Face = true,
						StepSpeed = 14,
						StepSeconds = 0.16,
						StepStartAt = 0.26,
					},
					Cancels = { ROLL = { From = 0.62, To = 0.9 } },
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
						-- 2H L1: a diagonal down-cut, body-driven.
						SWEEP2H_L1 = {
							Id = "SWEEP2H_L1",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_L1",
								FadeInSeconds = 0.06,
								FadeOutSeconds = 0.18,
							},
							Timeline = {
								StartupSeconds = 0.22,
								ActiveSeconds = 0.16,
								RecoverySeconds = 0.4,
							},
							StaminaCost = 16,
							Damage = 1.5,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 6,
								StartAngle = 45,
								EndAngle = -40,
								BladeWidthDegrees = 30,
							},
							Movement = {
								SpeedMultiplier = 0,
								Face = true,
								StepSpeed = 10,
								StepSeconds = 0.14,
								StepStartAt = 0.14,
							},
							Next = { LIGHT = "SWEEP2H_L2" },
							Combo = { OpenAt = 0.28, TransitionAt = 0.54 },
							Cancels = { ROLL = { From = 0.5, To = 0.78 } },
							Impact = { StaggerWeight = 2 },
						},
						-- 2H L2: the rising return cut.
						SWEEP2H_L2 = {
							Id = "SWEEP2H_L2",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_L2",
								FadeOutSeconds = 0.18,
								ChainFadeInSeconds = 0.06,
							},
							Timeline = {
								StartupSeconds = 0.2,
								ActiveSeconds = 0.16,
								RecoverySeconds = 0.44,
							},
							StaminaCost = 16,
							Damage = 1.6,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 6,
								StartAngle = -40,
								EndAngle = 45,
								BladeWidthDegrees = 30,
							},
							Movement = {
								SpeedMultiplier = 0,
								Face = true,
								StepSpeed = 8,
								StepSeconds = 0.12,
								StepStartAt = 0.12,
							},
							Cancels = { ROLL = { From = 0.5, To = 0.8 } },
							Impact = { StaggerWeight = 2 },
						},
						-- 2H heavy: a wide horizontal cut, right to left.
						SWEEP2H_H1 = {
							Id = "SWEEP2H_H1",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_H1",
								FadeInSeconds = 0.07,
								FadeOutSeconds = 0.22,
							},
							Timeline = {
								StartupSeconds = 0.34,
								ActiveSeconds = 0.2,
								RecoverySeconds = 0.48,
							},
							StaminaCost = 28,
							Damage = 2.6,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 4,
								StartAngle = 75,
								EndAngle = -75,
								BladeWidthDegrees = 36,
							},
							Movement = {
								SpeedMultiplier = 0,
								Face = true,
								StepSpeed = 12,
								StepSeconds = 0.16,
								StepStartAt = 0.26,
							},
							Cancels = { ROLL = { From = 0.7, To = 0.98 } },
							Impact = { StaggerWeight = 3 },
						},
					},
				},
			},
		},
	},
}
