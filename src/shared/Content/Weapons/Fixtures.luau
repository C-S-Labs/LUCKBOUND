--!strict
-- FOUNDATION FIXTURE WEAPONS (build spec §7.9, docs/COMBAT_FOUNDATION.md).
--
-- Four DELIBERATELY different weapons that exist to expose architectural
-- flaws, NOT the final playtest weapons. Each is one definition: a model
-- (placeholder parts as data), a grip, a stance, a moveset of attacks. They
-- prove, through data alone and with no System changes, that one CombatCore
-- carries:
--
--   FIXTURE_SWEEP   a balanced chain of sweeps with a stepping slash, late
--                   roll cancels                                    (sword-like)
--   FIXTURE_HEAVY   rooted, large-arc, high stamina, NO cancels: real
--                   commitment, not a slowed sword                  (greatsword-like)
--   FIXTURE_THRUST  a long narrow capsule thrust with a forward drive step
--                                                                   (spear-like)
--   FIXTURE_CAST    a rooted-ish cast that releases a server projectile at
--                   the active window, aimed freely                 (staff-like)
--
-- `Class` is descriptive only. Times are seconds; angles degrees; distances
-- studs. A Timeline's total must not exceed GameConfig.Locomotion.MaxLockSeconds.
-- Final weapons are authored the same way, one file each (docs/COMBAT_FOUNDATION.md §10).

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

-- The weapon models are authored with the BLADE ALONG +Y of the root part;
-- Grip.Rotation turns the root so that points out of a fist held forward.
local GRIP = { Offset = { X = 0, Y = 0, Z = 0 }, Rotation = { X = -90, Y = 0, Z = 0 } }

return {
	{
		Id = "FIXTURE_SWEEP",
		Class = "SWORD",
		DisplayName = "Fixture Sweep",
		Model = {
			RootPartName = "Handle",
			LengthStuds = 5.2,
			Parts = {
				part(
					"Handle",
					"Block",
					{ X = 0.35, Y = 1.1, Z = 0.35 },
					{ X = 0, Y = 0, Z = 0 },
					DARK
				),
				part(
					"Guard",
					"Block",
					{ X = 1.5, Y = 0.25, Z = 0.4 },
					{ X = 0, Y = 0.65, Z = 0 },
					STEEL,
					"Metal"
				),
				part(
					"Blade",
					"Block",
					{ X = 0.4, Y = 4, Z = 0.12 },
					{ X = 0, Y = 2.75, Z = 0 },
					STEEL,
					"Metal"
				),
			},
		},
		Grip = GRIP,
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
						ActiveSeconds = 0.14,
						RecoverySeconds = 0.3,
					},
					StaminaCost = 12,
					Damage = 1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 5,
						StartAngle = 70,
						EndAngle = -70,
						BladeWidthDegrees = 20,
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
						ActiveSeconds = 0.14,
						RecoverySeconds = 0.36,
					},
					StaminaCost = 12,
					Damage = 1.1,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7,
						Height = 5,
						StartAngle = -70,
						EndAngle = 70,
						BladeWidthDegrees = 20,
					},
					Movement = { SpeedMultiplier = 0.1, Face = true },
					Next = { LIGHT = "SWEEP_L1" },
					Combo = { OpenAt = 0.2, TransitionAt = 0.44 },
					Cancels = { ROLL = { From = 0.3, To = 0.64 } },
					Impact = { StaggerWeight = 1 },
				},
				SWEEP_H1 = {
					Id = "SWEEP_H1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_SWEEP_H1" },
					Timeline = {
						StartupSeconds = 0.28,
						ActiveSeconds = 0.16,
						RecoverySeconds = 0.4,
					},
					StaminaCost = 22,
					Damage = 1.8,
					Delivery = {
						Kind = "SWEEP",
						Reach = 7.5,
						Height = 5,
						StartAngle = 50,
						EndAngle = -50,
						BladeWidthDegrees = 30,
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Cancels = { ROLL = { From = 0.6, To = 0.84 } },
					Impact = { StaggerWeight = 2 },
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
			LengthStuds = 8,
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
		Grip = GRIP,
		StanceId = "FIXTURE_TWOHAND_HEAVY",
		DamageProfile = { Base = 28, Type = "PHYSICAL" },
		Moveset = {
			Entry = { GROUND = { LIGHT = "HEAVY_L1", HEAVY = "HEAVY_H1" } },
			Attacks = {
				-- Commitment is the ABSENCE of Cancels plus a rooted movement
				-- policy and a long recovery: no cancel windows are declared.
				HEAVY_L1 = {
					Id = "HEAVY_L1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_HEAVY_L1" },
					Timeline = {
						StartupSeconds = 0.55,
						ActiveSeconds = 0.2,
						RecoverySeconds = 0.75,
					},
					StaminaCost = 28,
					Damage = 3,
					Delivery = {
						Kind = "SWEEP",
						Reach = 9.5,
						Height = 6,
						StartAngle = 40,
						EndAngle = -40,
						BladeWidthDegrees = 40,
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Impact = { StaggerWeight = 4 },
				},
				HEAVY_H1 = {
					Id = "HEAVY_H1",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_HEAVY_H1" },
					Timeline = {
						StartupSeconds = 0.9,
						ActiveSeconds = 0.25,
						RecoverySeconds = 0.95,
					},
					StaminaCost = 38,
					Damage = 4.5,
					Delivery = {
						Kind = "SWEEP",
						Reach = 10,
						Height = 6,
						StartAngle = 110,
						EndAngle = -110,
						BladeWidthDegrees = 40,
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
				part("Shaft", "Block", { X = 0.3, Y = 9, Z = 0.3 }, { X = 0, Y = 3, Z = 0 }, WOOD),
				part(
					"Head",
					"Block",
					{ X = 0.6, Y = 2, Z = 0.15 },
					{ X = 0, Y = 8.5, Z = 0 },
					STEEL,
					"Metal"
				),
			},
		},
		-- A spear is held a third of the way down its shaft.
		Grip = { Offset = { X = 0, Y = 1.2, Z = 0 }, Rotation = { X = -90, Y = 0, Z = 0 } },
		StanceId = "FIXTURE_POLEARM",
		DamageProfile = { Base = 20, Type = "PHYSICAL" },
		Moveset = {
			Entry = { GROUND = { LIGHT = "THRUST_L1" } },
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
					Next = { LIGHT = "THRUST_L2" },
					Combo = { OpenAt = 0.3, TransitionAt = 0.5 },
					Cancels = { ROLL = { From = 0.55, To = 0.8 } },
					Impact = { StaggerWeight = 1 },
				},
				THRUST_L2 = {
					Id = "THRUST_L2",
					Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_THRUST_L2" },
					Timeline = {
						StartupSeconds = 0.2,
						ActiveSeconds = 0.12,
						RecoverySeconds = 0.48,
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
					Movement = {
						SpeedMultiplier = 0,
						Face = true,
						StepSpeed = 26,
						StepSeconds = 0.16,
						StepStartAt = 0.16,
					},
					Cancels = { ROLL = { From = 0.55, To = 0.8 } },
					Impact = { StaggerWeight = 1 },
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
			LengthStuds = 7,
			Parts = {
				part(
					"Shaft",
					"Block",
					{ X = 0.3, Y = 6.5, Z = 0.3 },
					{ X = 0, Y = 2, Z = 0 },
					WOOD
				),
				part(
					"Orb",
					"Ball",
					{ X = 1.3, Y = 1.3, Z = 1.3 },
					{ X = 0, Y = 5.6, Z = 0 },
					ARCANE,
					"Neon"
				),
			},
		},
		Grip = { Offset = { X = 0, Y = 0.6, Z = 0 }, Rotation = { X = -90, Y = 0, Z = 0 } },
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
						OriginOffset = { X = 0, Y = 1.5, Z = -2 },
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
						OriginOffset = { X = 0, Y = 1.5, Z = -2 },
					},
					Movement = { SpeedMultiplier = 0, Face = true },
					Impact = { StaggerWeight = 3 },
				},
			},
		},
	},
}
