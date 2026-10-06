--!strict
-- FOUNDATION FIXTURE WEAPONS (build spec §7.9, docs/COMBAT_FOUNDATION.md).
--
-- Four DELIBERATELY different weapons that exist to expose architectural
-- flaws, NOT the final playtest weapons. Each is one definition: a model
-- (placeholder parts as data), a grip, a stance, a moveset of attacks. They
-- prove, through data alone and with no System changes, that one CombatCore
-- carries:
--
--   FIXTURE_SWEEP   a wide light chain (slash, backhand, diagonal chop) plus a
--                   heavy chop, late roll cancels; a key switches it to a
--                   two-handed grip with its own slower moveset   (sword-like)
--   FIXTURE_HEAVY   rooted, large-arc, high stamina, NO cancels: a real chop
--                   chain and a separate overhead slam              (greatsword-like)
--   FIXTURE_THRUST  jabs and a lunge as the light chain, a wide slash as the
--                   heavy                                           (spear-like)
--   FIXTURE_CAST    a planted staff that casts; a key switches it to a
--                   two-handed melee grip (quarterstaff)            (staff-like)
--
-- GRIPS. The weapon root part W is welded to the right hand as
--   W = A * R * T(-g), A = hand * RightGripAttachment, R = CFrame.Angles(Grip.Rotation),
-- g = Grip.Offset = the WEAPON-LOCAL point (root-part axes, studs) that sits in the
-- fist. The attachment's +Y is the hand's thumb side, so Rotation X = -phi points the
-- weapon's +Y out of the thumb side tilted phi degrees toward the fingers. The model's
-- root part Offset is always (0,0,0): the root sits at the weapon-local origin.
-- Rotation.Y is a pure ROLL of the weapon about its own blade axis (the order is Rx * Ry * Rz,
-- so a Y-only rotation turns the weapon about its +Y). It decides where the sharp edges point:
-- a blade's edges are its local +-X sides, its flat faces +-Z. Rotation.Y = 105 (sword, one
-- hand) and 75 (sword and greatsword, two hands) put the edges at the head and the feet in the
-- carry; the spear and staff stay at 0.
-- tools/grip_fk.py holds the same numbers and fails the generator if they drift.
--
-- Each weapon's top-level Grip / StanceId / Moveset are its DEFAULT grip (GripId names it).
-- AltGrips = { TWO = { StanceId, Moveset, Grip? } } adds the toggle (a missing Grip
-- inherits the default's); a weapon without AltGrips has no toggle.
--
-- `Class` is descriptive only. Times are seconds; angles degrees (from the aim, positive
-- toward the aimer's right); distances studs. A Timeline's total must not exceed
-- GameConfig.Locomotion.MaxLockSeconds. Final weapons are authored the same way, one
-- file each (docs/COMBAT_FOUNDATION.md §10).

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
local WOOD = { R = 0.45, G = 0.31, B = 0.18 }
local ARCANE = { R = 0.45, G = 0.7, B = 1 }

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

	{
		Id = "FIXTURE_CAST",
		Class = "STAFF",
		DisplayName = "Fixture Cast",
		Model = {
			RootPartName = "Shaft",
			LengthStuds = 7.5,
			Parts = {
				part(
					"Shaft",
					"Block",
					{ X = 0.3, Y = 6.5, Z = 0.3 },
					{ X = 0, Y = 0, Z = 0 },
					WOOD
				),
				part(
					"Orb",
					"Ball",
					{ X = 1.3, Y = 1.3, Z = 1.3 },
					{ X = 0, Y = 3.6, Z = 0 },
					ARCANE,
					"Neon"
				),
			},
		},
		-- Planted upright beside the body at rest (the staff leans up out of the fist).
		GripId = "ONE",
		Grip = { Offset = { X = 0, Y = -0.9, Z = 0 }, Rotation = { X = 30, Y = 0, Z = 0 } },
		StanceId = "FIXTURE_CASTER",
		DamageProfile = { Base = 18, Type = "ARCANE" },
		Moveset = {
			Entry = { GROUND = { LIGHT = "CAST_L1", HEAVY = "CAST_H1" } },
			Attacks = {
				CAST_L1 = {
					Id = "CAST_L1",
					Presentation = { Slot = "Cast", PreviewKey = "STANCE_ATK_CAST_L1" },
					Timeline = {
						StartupSeconds = 0.35,
						ActiveSeconds = 0.08,
						RecoverySeconds = 0.5,
					},
					StaminaCost = 10,
					Damage = 1,
					Aim = "FREE",
					-- Released at the ACTIVE window's opening; one Heartbeat then owns it.
					Delivery = {
						Kind = "PROJECTILE",
						Speed = 60,
						Radius = 0.8,
						LifetimeSeconds = 1.6,
						OriginOffset = { X = 1, Y = 3, Z = -4.3 },
					},
					Movement = { SpeedMultiplier = 0.2, Face = true },
					Cancels = { ROLL = { From = 0.5, To = 0.93 } },
					Impact = { StaggerWeight = 1 },
				},
				CAST_H1 = {
					Id = "CAST_H1",
					Presentation = { Slot = "Cast", PreviewKey = "STANCE_ATK_CAST_H1" },
					Timeline = { StartupSeconds = 0.6, ActiveSeconds = 0.1, RecoverySeconds = 0.7 },
					StaminaCost = 20,
					Damage = 2.4,
					Aim = "FREE",
					Delivery = {
						Kind = "PROJECTILE",
						Speed = 40,
						Radius = 1.4,
						LifetimeSeconds = 2,
						OriginOffset = { X = 1, Y = 3, Z = -4.3 },
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Impact = { StaggerWeight = 3 },
				},
			},
		},
		AltGrips = {
			-- Both hands on the shaft: a quarterstaff. (A legendary staff may mix melee
			-- and cast attacks in one moveset; any attack can hold any delivery.)
			TWO = {
				Grip = { Offset = { X = 0, Y = -0.5, Z = 0 }, Rotation = { X = -25, Y = 0, Z = 0 } },
				StanceId = "FIXTURE_CASTER_MELEE",
				Moveset = {
					Entry = { GROUND = { LIGHT = "CAST_S1", HEAVY = "CAST_S2" } },
					Attacks = {
						CAST_S1 = {
							Id = "CAST_S1",
							Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_CAST_S1" },
							Timeline = {
								StartupSeconds = 0.26,
								ActiveSeconds = 0.18,
								RecoverySeconds = 0.46,
							},
							StaminaCost = 12,
							Damage = 1.2,
							Delivery = {
								Kind = "SWEEP",
								Reach = 6.5,
								Height = 5,
								StartAngle = 90,
								EndAngle = -70,
								BladeWidthDegrees = 26,
							},
							Movement = { SpeedMultiplier = 0, Face = true },
							Cancels = { ROLL = { From = 0.46, To = 0.9 } },
							Impact = { StaggerWeight = 1 },
						},
						CAST_S2 = {
							Id = "CAST_S2",
							Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_CAST_S2" },
							Timeline = {
								StartupSeconds = 0.3,
								ActiveSeconds = 0.14,
								RecoverySeconds = 0.5,
							},
							StaminaCost = 18,
							Damage = 1.8,
							Delivery = {
								Kind = "SWEEP",
								Reach = 6.5,
								Height = 5,
								StartAngle = 15,
								EndAngle = -15,
								BladeWidthDegrees = 50,
							},
							Movement = { SpeedMultiplier = 0, Face = true },
							Cancels = { ROLL = { From = 0.5, To = 0.94 } },
							Impact = { StaggerWeight = 2 },
						},
					},
				},
			},
		},
	},
}
