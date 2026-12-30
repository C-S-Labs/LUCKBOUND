--!strict
-- FIXTURE_SWEEP (build spec 7.9). One weapon per file: adding or changing a weapon is a content edit in its own file.
-- The conventions (Grip semantics, Rotation.Y roll, Timeline cap, SWEEP angles) are documented in
-- docs/COMBAT_FOUNDATION.md section 2 and 9b and apply unchanged to every weapon file in this folder.
--
-- Round 3: the clips come from tools/motion_specs/sword.py (docs/design/combat_motion/SWORD_AUTHORING_NOTES.md).
-- One grip: four looping lights with a branch to the overhead heavy at every link.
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

local STEEL = { R = 0.64, G = 0.708, B = 0.755 }
local EDGE = { R = 0.868, G = 0.902, B = 0.924 }
local FULLER = { R = 0.345, G = 0.435, B = 0.506 }
local IRON = { R = 0.244, G = 0.302, B = 0.354 }
local BRASS = { R = 0.762, G = 0.556, B = 0.281 }
local DARK = { R = 0.132, G = 0.084, B = 0.069 }
local LEATHER = { R = 0.28, G = 0.156, B = 0.101 }

return {
	{
		Id = "FIXTURE_SWEEP",
		Class = "SWORD",
		DisplayName = "Fixture Sweep",
		Model = {
			RootPartName = "Handle",
			LengthStuds = 5.8,
			Parts = {
				-- Existing grip origin and travel envelope, from the pommel at -0.55 to the tip at +5.
				part(
					"Handle",
					"Block",
					{ X = 0.274, Y = 0.84, Z = 0.274 },
					{ X = 0, Y = 0, Z = 0 },
					DARK,
					"Leather"
				),
				part(
					"Hilt",
					"Block",
					{ X = 0.274, Y = 0.3, Z = 0.274 },
					{ X = 0, Y = 0.56, Z = 0 },
					DARK,
					"Leather"
				),
				part(
					"Pommel",
					"Block",
					{ X = 0.374, Y = 0.15, Z = 0.34 },
					{ X = 0, Y = -0.475, Z = 0 },
					IRON,
					"Metal"
				),
				part(
					"PommelRing",
					"Block",
					{ X = 0.379, Y = 0.045, Z = 0.345 },
					{ X = 0, Y = -0.462, Z = 0 },
					BRASS,
					"Metal"
				),
				part(
					"ButtCollar",
					"Block",
					{ X = 0.312, Y = 0.063, Z = 0.309 },
					{ X = 0, Y = -0.38, Z = 0 },
					BRASS,
					"Metal"
				),
				part(
					"Wrap1",
					"Block",
					{ X = 0.297, Y = 0.137, Z = 0.297 },
					{ X = 0, Y = -0.265, Z = 0 },
					LEATHER,
					"Leather"
				),
				part(
					"Wrap2",
					"Block",
					{ X = 0.297, Y = 0.137, Z = 0.297 },
					{ X = 0, Y = -0.093, Z = 0 },
					LEATHER,
					"Leather"
				),
				part(
					"Wrap3",
					"Block",
					{ X = 0.297, Y = 0.137, Z = 0.297 },
					{ X = 0, Y = 0.079, Z = 0 },
					LEATHER,
					"Leather"
				),
				part(
					"Wrap4",
					"Block",
					{ X = 0.297, Y = 0.137, Z = 0.297 },
					{ X = 0, Y = 0.251, Z = 0 },
					LEATHER,
					"Leather"
				),
				part(
					"Wrap5",
					"Block",
					{ X = 0.297, Y = 0.137, Z = 0.297 },
					{ X = 0, Y = 0.423, Z = 0 },
					LEATHER,
					"Leather"
				),
				part(
					"Wrap6",
					"Block",
					{ X = 0.297, Y = 0.137, Z = 0.297 },
					{ X = 0, Y = 0.595, Z = 0 },
					LEATHER,
					"Leather"
				),
				part(
					"Ferrule",
					"Block",
					{ X = 0.335, Y = 0.113, Z = 0.323 },
					{ X = 0, Y = 0.716, Z = 0 },
					BRASS,
					"Metal"
				),
				-- Short steel quillons with a restrained brass binding on each end.
				part(
					"Guard",
					"Block",
					{ X = 1.314, Y = 0.15, Z = 0.256 },
					{ X = 0, Y = 0.857, Z = 0 },
					IRON,
					"Metal"
				),
				part(
					"LeftQuillon",
					"Block",
					{ X = 0.212, Y = 0.179, Z = 0.266 },
					{ X = -0.675, Y = 0.885, Z = 0 },
					IRON,
					"Metal"
				),
				part(
					"LeftBand",
					"Block",
					{ X = 0.07, Y = 0.188, Z = 0.279 },
					{ X = -0.66, Y = 0.885, Z = 0 },
					BRASS,
					"Metal"
				),
				part(
					"RightQuillon",
					"Block",
					{ X = 0.212, Y = 0.179, Z = 0.266 },
					{ X = 0.675, Y = 0.885, Z = 0 },
					IRON,
					"Metal"
				),
				part(
					"RightBand",
					"Block",
					{ X = 0.07, Y = 0.188, Z = 0.279 },
					{ X = 0.66, Y = 0.885, Z = 0 },
					BRASS,
					"Metal"
				),
				part(
					"GuardBlock",
					"Block",
					{ X = 0.57, Y = 0.24, Z = 0.316 },
					{ X = 0, Y = 0.886, Z = 0 },
					IRON,
					"Metal"
				),
				part(
					"GuardPin",
					"Block",
					{ X = 0.156, Y = 0.156, Z = 0.382 },
					{ X = 0, Y = 0.88, Z = 0 },
					BRASS,
					"Metal"
				),
				part(
					"BladeCollar",
					"Block",
					{ X = 0.513, Y = 0.065, Z = 0.223 },
					{ X = 0, Y = 1.031, Z = 0 },
					BRASS,
					"Metal"
				),
				-- The narrower, thicker steel faces leave a bright cutting edge on both sides.
				part(
					"Blade",
					"Block",
					{ X = 0.426, Y = 3.33, Z = 0.084 },
					{ X = 0, Y = 2.709, Z = 0 },
					EDGE,
					"Metal"
				),
				part(
					"BladeFlat",
					"Block",
					{ X = 0.318, Y = 3.325, Z = 0.113 },
					{ X = 0, Y = 2.7115, Z = 0 },
					STEEL,
					"Metal"
				),
				part(
					"Fuller",
					"Block",
					{ X = 0.102, Y = 2.465, Z = 0.124 },
					{ X = 0, Y = 2.4985, Z = 0 },
					FULLER,
					"Metal"
				),
				part(
					"Ricasso",
					"Block",
					{ X = 0.446, Y = 0.236, Z = 0.155 },
					{ X = 0, Y = 1.179, Z = 0 },
					STEEL,
					"Metal"
				),
				part(
					"FullerEnd",
					"Block",
					{ X = 0.056, Y = 0.151, Z = 0.12 },
					{ X = 0, Y = 3.7955, Z = 0 },
					FULLER,
					"Metal"
				),
				-- Taper the last fraction of the blade within the existing welded part format.
				part(
					"Point1",
					"Block",
					{ X = 0.383, Y = 0.12, Z = 0.083 },
					{ X = 0, Y = 4.434, Z = 0 },
					EDGE,
					"Metal"
				),
				part(
					"Point2",
					"Block",
					{ X = 0.328, Y = 0.104, Z = 0.083 },
					{ X = 0, Y = 4.546, Z = 0 },
					EDGE,
					"Metal"
				),
				part(
					"Point3",
					"Block",
					{ X = 0.274, Y = 0.097, Z = 0.083 },
					{ X = 0, Y = 4.6465, Z = 0 },
					EDGE,
					"Metal"
				),
				part(
					"Point4",
					"Block",
					{ X = 0.218, Y = 0.09, Z = 0.083 },
					{ X = 0, Y = 4.74, Z = 0 },
					EDGE,
					"Metal"
				),
				part(
					"Point5",
					"Block",
					{ X = 0.163, Y = 0.083, Z = 0.083 },
					{ X = 0, Y = 4.8265, Z = 0 },
					EDGE,
					"Metal"
				),
				part(
					"Point6",
					"Block",
					{ X = 0.109, Y = 0.074, Z = 0.064 },
					{ X = 0, Y = 4.905, Z = 0 },
					EDGE,
					"Metal"
				),
				part(
					"Point7",
					"Block",
					{ X = 0.055, Y = 0.058, Z = 0.064 },
					{ X = 0, Y = 4.971, Z = 0 },
					EDGE,
					"Metal"
				),
			},
		},
		GripId = "ONE",
		-- The R15 attachment sits on the bottom of the palm. Weapon X
		-- brings the wrap inside the hand, Y leaves the pommel exposed.
		Grip = { Offset = { X = 0.15, Y = 0.15, Z = 0 }, Rotation = { X = -15, Y = 90, Z = 0 } },
		StanceId = "FIXTURE_ONEHAND",
		DamageProfile = { Base = 20, Type = "PHYSICAL" },
		-- Left hip, hilt forward and up, blade down and back (§7.10). Seat values are a first fit: tune in Studio.
		-- Put away by evaporating tip to pommel (owner 2026-10-13: the dissolve suits every weapon; §7.10 DISSOLVE).
		Holster = {
			Style = "DISSOLVE",
			SheatheSwapSeconds = 0.6,
			DrawSwapSeconds = 0, -- forms in the hand where it hangs (owner 2026-12-22)
			DrawSeconds = 0.6, -- = Combat.DissolveSeconds: whole before it can swing
		},
		Moveset = {
			Entry = {
				GROUND = { LIGHT = "SWEEP_L1", HEAVY = "SWEEP_H1" },
				AIR = { LIGHT = "SWEEP_JL", HEAVY = "SWEEP_JH" },
				-- Both jump lights cut down. The running entry tucks the legs into the stride.
				AIR_RUN = { LIGHT = "SWEEP_JS" },
			},
			Attacks = {
				-- L1: a diagonal down-cut, up over the right shoulder and across to low left.
				SWEEP_L1 = {
					Id = "SWEEP_L1",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_L1",
						OnTheRun = { PreviewKey = "STANCE_ATK_SWEEP_L1_RUN" }, -- tools/run_lunge.py
						FadeInSeconds = 0.12, -- eases in from a run or a turn; the lift starts slow anyway
						-- Lights loop via L1R. A heavy can take over at every light handoff.
						ChainFadeInSeconds = 0.12,
						FadeOutSeconds = 0.2,
						ClipSeconds = 1.047,
					},
					Timeline = {
						StartupSeconds = 0.54,
						ActiveSeconds = 0.08,
						RecoverySeconds = 0.29,
					},
					StaminaCost = 12,
					Damage = 1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = 9,
						EndAngle = -6,
						BladeWidthDegrees = 28,
					},
					-- Ground swings keep their footwork in the clip. No forced travel or facing lock in either grip.
					Movement = { SpeedMultiplier = 0.65, Face = false },
					Next = { LIGHT = "SWEEP_L2", HEAVY = "SWEEP_H1" },
					Combo = { OpenAt = 0.36, TransitionAt = 0.691 },
					Cancels = {
						ROLL = { From = 0.61, To = 0.91 },
						MOVE = { From = 0.74, To = 0.91 },
						JUMP = { From = 0.74, To = 0.91 },
					},
					Impact = { StaggerWeight = 1 },
				},
				-- L2: the opposite-side return, a rising cut launched from L1's low-left finish.
				SWEEP_L2 = {
					Id = "SWEEP_L2",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_L2",
						FadeOutSeconds = 0.2,
						ClipSeconds = 0.875,
						ChainFadeInSeconds = 0.05,
					},
					Timeline = {
						StartupSeconds = 0.27,
						ActiveSeconds = 0.13,
						RecoverySeconds = 0.34,
					},
					StaminaCost = 12,
					Damage = 1.1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = -72,
						EndAngle = 67,
						BladeWidthDegrees = 28,
					},
					Movement = { SpeedMultiplier = 0.65, Face = false },
					Next = { LIGHT = "SWEEP_L3", HEAVY = "SWEEP_H1" },
					Combo = { OpenAt = 0.31, TransitionAt = 0.562 },
					Cancels = {
						ROLL = { From = 0.45, To = 0.74 },
						MOVE = { From = 0.57, To = 0.74 },
						JUMP = { From = 0.57, To = 0.74 },
					},
					Impact = { StaggerWeight = 1 },
				},
				-- L3: a stepping forehand horizontal cut that leads into the rising L4.
				SWEEP_L3 = {
					Id = "SWEEP_L3",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_L3",
						FadeOutSeconds = 0.2,
						ClipSeconds = 1.0,
						ChainFadeInSeconds = 0.05,
					},
					Timeline = {
						StartupSeconds = 0.4,
						ActiveSeconds = 0.13,
						RecoverySeconds = 0.32,
					},
					StaminaCost = 14,
					Damage = 1.4,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = 80,
						EndAngle = -56,
						BladeWidthDegrees = 30,
					},
					Movement = { SpeedMultiplier = 0.65, Face = false },
					Next = { LIGHT = "SWEEP_L4", HEAVY = "SWEEP_H1" },
					Combo = { OpenAt = 0.42, TransitionAt = 0.619 },
					Cancels = {
						ROLL = { From = 0.55, To = 0.85 },
						MOVE = { From = 0.66, To = 0.85 },
						JUMP = { From = 0.66, To = 0.85 },
					},
					Impact = { StaggerWeight = 2 },
				},
				-- L4: a rising diagonal, low-left to high-right, ending in L1's loaded wind-up (the string loops via L1R).
				SWEEP_L4 = {
					Id = "SWEEP_L4",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_L4",
						FadeOutSeconds = 0.2,
						ClipSeconds = 0.937,
						ChainFadeInSeconds = 0.05,
					},
					Timeline = {
						StartupSeconds = 0.27,
						ActiveSeconds = 0.1,
						RecoverySeconds = 0.43,
					},
					StaminaCost = 14,
					Damage = 1.4,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = -32,
						EndAngle = 46,
						BladeWidthDegrees = 30,
					},
					Movement = { SpeedMultiplier = 0.65, Face = false },
					Next = { LIGHT = "SWEEP_L1R", HEAVY = "SWEEP_H1" },
					Combo = { OpenAt = 0.35, TransitionAt = 0.581 },
					Cancels = {
						ROLL = { From = 0.45, To = 0.8 },
						MOVE = { From = 0.59, To = 0.8 },
						JUMP = { From = 0.59, To = 0.8 },
					},
					Impact = { StaggerWeight = 2 },
				},
				-- L1 re-entry: L1 from its loaded wind-up, used only when L1 follows L4 (no dip back to idle).
				SWEEP_L1R = {
					Id = "SWEEP_L1R",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_L1R",
						FadeOutSeconds = 0.2,
						ClipSeconds = 0.669,
						ChainFadeInSeconds = 0.05,
					},
					Timeline = {
						StartupSeconds = 0.15,
						ActiveSeconds = 0.1,
						RecoverySeconds = 0.33,
					},
					StaminaCost = 12,
					Damage = 1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = 20,
						EndAngle = -8,
						BladeWidthDegrees = 28,
					},
					Movement = { SpeedMultiplier = 0.65, Face = false },
					Next = { LIGHT = "SWEEP_L2", HEAVY = "SWEEP_H1" },
					Combo = { OpenAt = 0.15, TransitionAt = 0.312 },
					Cancels = {
						ROLL = { From = 0.25, To = 0.58 },
						MOVE = { From = 0.38, To = 0.58 },
						JUMP = { From = 0.38, To = 0.58 },
					},
					Impact = { StaggerWeight = 1 },
				},
				-- Only the overhead plants the point. Release it before the horizontal follow-up.
				SWEEP_H1 = {
					Id = "SWEEP_H1",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_H1",
						OnTheRun = { PreviewKey = "STANCE_ATK_SWEEP_H1_RUN" }, -- tools/run_lunge.py
						FadeInSeconds = 0.12,
						ChainFadeInSeconds = 0.24,
						FadeOutSeconds = 0.2,
						ClipSeconds = 1.23,
						GroundContact = {
							TipY = 5,
							From = 0.664,
							At = 0.73,
							Through = 0.835,
							Until = 0.95,
						},
					},
					Timeline = {
						StartupSeconds = 0.64,
						ActiveSeconds = 0.1,
						RecoverySeconds = 0.38,
					},
					StaminaCost = 26,
					Damage = 2.2,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = 20,
						EndAngle = 6,
						BladeWidthDegrees = 34,
					},
					Movement = { SpeedMultiplier = 0.5, Face = false },
					Next = { HEAVY = "SWEEP_H2" },
					Combo = { OpenAt = 0.75, TransitionAt = 0.956 },
					Cancels = {
						ROLL = { From = 0.85, To = 1.12 },
						MOVE = { From = 0.96, To = 1.12 },
						JUMP = { From = 0.96, To = 1.12 },
					},
					Impact = { StaggerWeight = 3 },
				},
				-- Heavy 2: from the chop's impact, up out to the right, a held beat, then a lunging heavy sweep right to left.
				SWEEP_H2 = {
					Id = "SWEEP_H2",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_H2",
						FadeOutSeconds = 0.2,
						ClipSeconds = 1.312,
						ChainFadeInSeconds = 0.05,
					},
					Timeline = {
						StartupSeconds = 0.57,
						ActiveSeconds = 0.17,
						RecoverySeconds = 0.38,
					},
					StaminaCost = 28,
					Damage = 2.4,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 6,
						StartAngle = 70,
						EndAngle = -74,
						BladeWidthDegrees = 34,
					},
					Movement = { SpeedMultiplier = 0.5, Face = false },
					Cancels = {
						ROLL = { From = 0.85, To = 1.12 },
						MOVE = { From = 0.9, To = 1.12 },
						JUMP = { From = 0.9, To = 1.12 },
					},
					Impact = { StaggerWeight = 3 },
				},
				-- Quick diagonal cut, independent of how much airtime remains.
				SWEEP_JL = {
					Id = "SWEEP_JL",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_JL",
						FadeInSeconds = 0.06,
						FadeOutSeconds = 0.2,
						ClipSeconds = 0.7,
					},
					Timeline = {
						StartupSeconds = 0.23,
						ActiveSeconds = 0.1,
						RecoverySeconds = 0.32,
					},
					StaminaCost = 16,
					Damage = 1.2,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 7,
						StartAngle = 24,
						EndAngle = -11,
						BladeWidthDegrees = 30,
					},
					Movement = { SpeedMultiplier = 0.65, Face = false, KeepMomentum = true },
					Next = { HEAVY = "SWEEP_H1" },
					Combo = { OpenAt = 0.28, TransitionAt = 0.45 },
					Cancels = { ROLL = { From = 0.4, To = 0.65 } },
					Impact = { StaggerWeight = 1 },
				},
				-- Hold overhead after the wind-up until the player lands, then drive the point down.
				SWEEP_JH = {
					Id = "SWEEP_JH",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_JH",
						FadeInSeconds = 0.06,
						FadeOutSeconds = 0.16,
						ClipSeconds = 0.78,
						GroundContact = {
							TipY = 5,
							From = 0.292,
							At = 0.333,
							Through = 0.434,
							Until = 0.53,
						},
					},
					Timeline = {
						StartupSeconds = 0.245,
						ActiveSeconds = 0.12,
						RecoverySeconds = 0.38,
						LandingWaitSeconds = 1.4,
					},
					StaminaCost = 30,
					Damage = 2.4,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 7,
						StartAngle = 14,
						EndAngle = 6,
						BladeWidthDegrees = 34,
					},
					Movement = { SpeedMultiplier = 0.5, Face = false, KeepMomentum = true },
					Cancels = { ROLL = { From = 0.57, To = 0.74 } },
					Impact = { StaggerWeight = 3 },
				},
				-- Running jump light shares the slash timing and has a longer reach.
				SWEEP_JS = {
					Id = "SWEEP_JS",
					Presentation = {
						Slot = "Attack",
						PreviewKey = "STANCE_ATK_SWEEP_JS",
						FadeInSeconds = 0.06,
						FadeOutSeconds = 0.2,
						ClipSeconds = 0.7,
					},
					Timeline = {
						StartupSeconds = 0.23,
						ActiveSeconds = 0.1,
						RecoverySeconds = 0.32,
					},
					StaminaCost = 16,
					Damage = 1.3,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7.5,
						Height = 7,
						StartAngle = 24,
						EndAngle = -11,
						BladeWidthDegrees = 30,
					},
					Movement = { SpeedMultiplier = 0.65, Face = false, KeepMomentum = true },
					Next = { HEAVY = "SWEEP_H1" },
					Combo = { OpenAt = 0.28, TransitionAt = 0.45 },
					Cancels = { ROLL = { From = 0.4, To = 0.65 } },
					Impact = { StaggerWeight = 1 },
				},
			},
		},
		AltGrips = {
			-- Both hands on the hilt: slower, heavier, wider.
			TWO = {
				Grip = { Offset = { X = 0, Y = 0.4, Z = 0 }, Rotation = { X = -25, Y = 75, Z = 0 } },
				StanceId = "FIXTURE_TWOHAND_SWORD",
				Moveset = {
					Entry = {
						GROUND = { LIGHT = "SWEEP2H_L1", HEAVY = "SWEEP2H_H1" },
						AIR = { LIGHT = "SWEEP2H_JL", HEAVY = "SWEEP2H_JH" },
						AIR_RUN = { LIGHT = "SWEEP2H_JS" },
					},
					Attacks = {
						-- 2H L1: a diagonal down-cut, body-driven.
						SWEEP2H_L1 = {
							Id = "SWEEP2H_L1",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_L1",
								OnTheRun = { PreviewKey = "STANCE_ATK_SWEEP2H_L1_RUN" }, -- tools/run_lunge.py
								FadeInSeconds = 0.12,
								FadeOutSeconds = 0.18,
								ClipSeconds = 1.047,
							},
							Timeline = {
								StartupSeconds = 0.54,
								ActiveSeconds = 0.11,
								RecoverySeconds = 0.26,
							},
							StaminaCost = 16,
							Damage = 1.5,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 6,
								StartAngle = 24,
								EndAngle = -36,
								BladeWidthDegrees = 30,
							},
							Movement = { SpeedMultiplier = 0.65, Face = false },
							Next = { LIGHT = "SWEEP2H_L2", HEAVY = "SWEEP2H_H1" },
							Combo = { OpenAt = 0.36, TransitionAt = 0.69 },
							Cancels = {
								ROLL = { From = 0.66, To = 0.91 },
								MOVE = { From = 0.77, To = 0.91 },
								JUMP = { From = 0.77, To = 0.91 },
							},
							Impact = { StaggerWeight = 2 },
						},
						-- 2H L2: the rising return cut.
						SWEEP2H_L2 = {
							Id = "SWEEP2H_L2",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_L2",
								FadeOutSeconds = 0.18,
								ClipSeconds = 0.937,
								ChainFadeInSeconds = 0.06,
							},
							Timeline = {
								StartupSeconds = 0.27,
								ActiveSeconds = 0.17,
								RecoverySeconds = 0.36,
							},
							StaminaCost = 16,
							Damage = 1.6,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 6,
								StartAngle = -26,
								EndAngle = 84,
								BladeWidthDegrees = 30,
							},
							Movement = { SpeedMultiplier = 0.65, Face = false },
							Next = { LIGHT = "SWEEP2H_L3", HEAVY = "SWEEP2H_H1" },
							Combo = { OpenAt = 0.3, TransitionAt = 0.581 },
							Cancels = {
								ROLL = { From = 0.45, To = 0.8 },
								MOVE = { From = 0.59, To = 0.8 },
								JUMP = { From = 0.59, To = 0.8 },
							},
							Impact = { StaggerWeight = 2 },
						},
						-- Two-hand L3: dip low right, scoop through the centre and rise over the right shoulder, then down to the guard.
						SWEEP2H_L3 = {
							Id = "SWEEP2H_L3",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_L3",
								FadeOutSeconds = 0.2,
								ClipSeconds = 0.984,
								ChainFadeInSeconds = 0.05,
							},
							Timeline = {
								StartupSeconds = 0.17,
								ActiveSeconds = 0.13,
								RecoverySeconds = 0.54,
							},
							StaminaCost = 16,
							Damage = 1.7,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 6,
								StartAngle = 60,
								EndAngle = -4,
								BladeWidthDegrees = 32,
							},
							Movement = { SpeedMultiplier = 0.65, Face = false },
							Next = { HEAVY = "SWEEP2H_H1" },
							Combo = { OpenAt = 0.31, TransitionAt = 0.51 },
							Cancels = {
								ROLL = { From = 0.4, To = 0.84 },
								MOVE = { From = 0.54, To = 0.84 },
								JUMP = { From = 0.54, To = 0.84 },
							},
							Impact = { StaggerWeight = 2 },
						},
						-- 2H heavy: a wide horizontal cut, right to left.
						SWEEP2H_H1 = {
							Id = "SWEEP2H_H1",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_H1",
								OnTheRun = { PreviewKey = "STANCE_ATK_SWEEP2H_H1_RUN" }, -- tools/run_lunge.py
								FadeInSeconds = 0.12,
								ChainFadeInSeconds = 0.28,
								FadeOutSeconds = 0.22,
								ClipSeconds = 1.312,
							},
							Timeline = {
								StartupSeconds = 0.61,
								ActiveSeconds = 0.1,
								RecoverySeconds = 0.4,
							},
							StaminaCost = 28,
							Damage = 2.6,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 4,
								StartAngle = 19,
								EndAngle = 2,
								BladeWidthDegrees = 36,
							},
							Movement = { SpeedMultiplier = 0.5, Face = false },
							Next = { HEAVY = "SWEEP2H_H2" },
							Combo = { OpenAt = 0.75, TransitionAt = 0.984 },
							Cancels = {
								ROLL = { From = 0.8, To = 1.11 },
								MOVE = { From = 0.99, To = 1.11 },
								JUMP = { From = 0.99, To = 1.11 },
							},
							Impact = { StaggerWeight = 3 },
						},
						-- Two-hand heavy 2: lift into the loaded high-right pose, a held beat, then a lunging vertical chop down the centre.
						SWEEP2H_H2 = {
							Id = "SWEEP2H_H2",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_H2",
								FadeOutSeconds = 0.2,
								ClipSeconds = 1.312,
								ChainFadeInSeconds = 0.05,
							},
							Timeline = {
								StartupSeconds = 0.61,
								ActiveSeconds = 0.1,
								RecoverySeconds = 0.41,
							},
							StaminaCost = 30,
							Damage = 2.8,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 6,
								StartAngle = 20,
								EndAngle = 1,
								BladeWidthDegrees = 36,
							},
							Movement = { SpeedMultiplier = 0.5, Face = false },
							Cancels = {
								ROLL = { From = 0.85, To = 1.12 },
								MOVE = { From = 0.88, To = 1.12 },
								JUMP = { From = 0.88, To = 1.12 },
							},
							Impact = { StaggerWeight = 3 },
						},
						-- Jump light, two hands: raised over the right shoulder, driven down diagonally on the landing.
						SWEEP2H_JL = {
							Id = "SWEEP2H_JL",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_JL",
								FadeInSeconds = 0.06,
								FadeOutSeconds = 0.2,
								ClipSeconds = 0.89,
							},
							Timeline = {
								StartupSeconds = 0.31,
								ActiveSeconds = 0.1,
								RecoverySeconds = 0.35,
							},
							StaminaCost = 20,
							Damage = 1.7,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 7,
								StartAngle = -6,
								EndAngle = -39,
								BladeWidthDegrees = 34,
							},
							-- Airborne (§7.10): no step; the jump's momentum carries on (KeepMomentum) and the attack runs through the landing.
							Movement = {
								SpeedMultiplier = 0.5,
								Face = true,
								KeepMomentum = true,
							},
							Next = { HEAVY = "SWEEP2H_H1" },
							Combo = { OpenAt = 0.35, TransitionAt = 0.56 },
							Cancels = { ROLL = { From = 0.5, To = 0.76 } },
							Impact = { StaggerWeight = 2 },
						},
						-- Jump heavy, two hands: high behind the head, slammed into the ground on a very low landing.
						SWEEP2H_JH = {
							Id = "SWEEP2H_JH",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_JH",
								FadeInSeconds = 0.06,
								FadeOutSeconds = 0.2,
								ClipSeconds = 1.172,
							},
							Timeline = {
								StartupSeconds = 0.47,
								ActiveSeconds = 0.1,
								RecoverySeconds = 0.43,
							},
							StaminaCost = 36,
							Damage = 3.0,
							Delivery = {
								Kind = "SWEEP",
								Reach = 7,
								Height = 7,
								StartAngle = 2,
								EndAngle = 0,
								BladeWidthDegrees = 38,
							},
							-- Airborne (§7.10): no step; the jump's momentum carries on (KeepMomentum) and the attack runs through the landing.
							Movement = {
								SpeedMultiplier = 0.5,
								Face = true,
								KeepMomentum = true,
							},
							Cancels = { ROLL = { From = 0.8, To = 1 } },
							Impact = { StaggerWeight = 3 },
						},
						-- Running jump light, two hands: both hands drive the point forward on the landing.
						SWEEP2H_JS = {
							Id = "SWEEP2H_JS",
							Presentation = {
								Slot = "Attack",
								PreviewKey = "STANCE_ATK_SWEEP2H_JS",
								FadeInSeconds = 0.06,
								FadeOutSeconds = 0.2,
								ClipSeconds = 0.937,
							},
							Timeline = {
								StartupSeconds = 0.27,
								ActiveSeconds = 0.1,
								RecoverySeconds = 0.42,
							},
							StaminaCost = 20,
							Damage = 1.8,
							Delivery = {
								Kind = "THRUST",
								Reach = 7.5,
								Radius = 1,
								TipLength = 2,
								TipStartFraction = 0.9,
								TipEndFraction = 1,
								Height = 4,
							},
							-- Running jump (§7.10): keeps the take-off momentum until it lands.
							Movement = {
								SpeedMultiplier = 0.5,
								Face = true,
								KeepMomentum = true,
							},
							Next = { HEAVY = "SWEEP2H_H1" },
							Combo = { OpenAt = 0.37, TransitionAt = 0.58 },
							Cancels = { ROLL = { From = 0.55, To = 0.79 } },
							Impact = { StaggerWeight = 2 },
						},
					},
				},
			},
		},
	},
}
