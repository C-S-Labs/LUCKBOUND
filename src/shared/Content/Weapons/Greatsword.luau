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

-- One hand: the original data, until the one-handed attacks are authored (it plays the two-handed clips).
local MOVESET_ONE = {
	-- LIGHT is a three-link CHOP chain (diagonal chop, rising reverse cut, overhead smash); HEAVY is a separate wide cleave.
	-- Commitment is the ABSENCE of Cancels plus a rooted movement policy and long recoveries: no cancel windows are declared.
	Entry = { GROUND = { LIGHT = "HEAVY_L1", HEAVY = "HEAVY_H1" } },
	Attacks = {
		HEAVY_L1 = {
			Id = "HEAVY_L1",
			Presentation = {
				Slot = "Attack",
				PreviewKey = "STANCE_ATK_HEAVY_L1",
				FadeInSeconds = 0.05,
				FadeOutSeconds = 0.16,
			},
			Timeline = {
				StartupSeconds = 0.38,
				ActiveSeconds = 0.2,
				RecoverySeconds = 0.58,
			},
			StaminaCost = 26,
			Damage = 3,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9.5,
				Height = 6.5,
				StartAngle = 96,
				EndAngle = -31,
				BladeWidthDegrees = 40,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 9,
				StepSeconds = 0.16,
				StepStartAt = 0.24,
			},
			Next = { LIGHT = "HEAVY_L2" },
			Combo = { OpenAt = 0.6, TransitionAt = 0.86 },
			Impact = { StaggerWeight = 4 },
		},
		HEAVY_L2 = {
			Id = "HEAVY_L2",
			Presentation = {
				Slot = "Attack",
				PreviewKey = "STANCE_ATK_HEAVY_L2",
				FadeOutSeconds = 0.16,
				ChainFadeInSeconds = 0.05,
			},
			Timeline = {
				StartupSeconds = 0.34,
				ActiveSeconds = 0.2,
				RecoverySeconds = 0.62,
			},
			StaminaCost = 26,
			Damage = 3.2,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9.5,
				Height = 6.5,
				StartAngle = -40,
				EndAngle = 48,
				BladeWidthDegrees = 40,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 7,
				StepSeconds = 0.14,
				StepStartAt = 0.2,
			},
			Next = { LIGHT = "HEAVY_L3" },
			Combo = { OpenAt = 0.58, TransitionAt = 0.84 },
			Impact = { StaggerWeight = 4 },
		},
		HEAVY_L3 = {
			Id = "HEAVY_L3",
			Presentation = {
				Slot = "Attack",
				PreviewKey = "STANCE_ATK_HEAVY_L3",
				FadeOutSeconds = 0.22,
				ChainFadeInSeconds = 0.05,
			},
			Timeline = {
				StartupSeconds = 0.4,
				ActiveSeconds = 0.22,
				RecoverySeconds = 0.68,
			},
			StaminaCost = 30,
			Damage = 3.8,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9.5,
				Height = 7,
				StartAngle = 4,
				EndAngle = -4,
				BladeWidthDegrees = 30,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 12,
				StepSeconds = 0.18,
				StepStartAt = 0.22,
			},
			Impact = { StaggerWeight = 5 },
		},
		HEAVY_H1 = {
			Id = "HEAVY_H1",
			Presentation = {
				Slot = "Attack",
				PreviewKey = "STANCE_ATK_HEAVY_H1",
				FadeInSeconds = 0.07,
				FadeOutSeconds = 0.24,
			},
			Timeline = {
				StartupSeconds = 0.64,
				ActiveSeconds = 0.22,
				RecoverySeconds = 0.8,
			},
			StaminaCost = 36,
			Damage = 4.5,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9.5,
				Height = 6.5,
				StartAngle = 89,
				EndAngle = -55,
				BladeWidthDegrees = 60,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 10,
				StepSeconds = 0.18,
				StepStartAt = 0.42,
			},
			Impact = { StaggerWeight = 6 },
		},
	},
}

-- Two hands: L1-L3 re-authored 2026-10-15 (Claude); timings measured from the baked clips.
local MOVESET = {
	-- LIGHT is a three-link CHOP chain (diagonal chop, rising reverse cut, overhead smash); HEAVY is a separate wide cleave.
	-- Commitment is the ABSENCE of Cancels plus a rooted movement policy and long recoveries: no cancel windows are declared.
	Entry = { GROUND = { LIGHT = "HEAVY_L1", HEAVY = "HEAVY_H1" } },
	Attacks = {
		HEAVY_L1 = {
			Id = "HEAVY_L1",
			Presentation = {
				Slot = "Attack",
				PreviewKey = "STANCE_ATK_HEAVY_L1",
				ClipSeconds = 2.156,
				FadeInSeconds = 0.05,
				FadeOutSeconds = 0.16,
			},
			Timeline = {
				StartupSeconds = 0.47,
				ActiveSeconds = 0.15,
				RecoverySeconds = 1.21,
			},
			StaminaCost = 26,
			Damage = 3,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9.5,
				Height = 6.5,
				StartAngle = 96,
				EndAngle = -31,
				BladeWidthDegrees = 40,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 4.71,
				StepSeconds = 0.244,
				StepStartAt = 0.337,
			},
			Next = { LIGHT = "HEAVY_L2" },
			Combo = { OpenAt = 0.65, TransitionAt = 0.968 },
			Impact = { StaggerWeight = 4 },
		},
		HEAVY_L2 = {
			Id = "HEAVY_L2",
			Presentation = {
				Slot = "Attack",
				PreviewKey = "STANCE_ATK_HEAVY_L2",
				ClipSeconds = 2.484,
				FadeOutSeconds = 0.16,
				ChainFadeInSeconds = 0.05,
			},
			Timeline = {
				StartupSeconds = 0.656,
				ActiveSeconds = 0.17,
				RecoverySeconds = 1.28,
			},
			StaminaCost = 26,
			Damage = 3.2,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9.5,
				Height = 6.5,
				StartAngle = -40,
				EndAngle = 48,
				BladeWidthDegrees = 40,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 4.44,
				StepSeconds = 0.225,
				StepStartAt = 0.525,
			},
			Next = { LIGHT = "HEAVY_L3" },
			Combo = { OpenAt = 0.85, TransitionAt = 1.156 },
			Impact = { StaggerWeight = 4 },
		},
		HEAVY_L3 = {
			Id = "HEAVY_L3",
			Presentation = {
				Slot = "Attack",
				PreviewKey = "STANCE_ATK_HEAVY_L3",
				ClipSeconds = 2.39,
				FadeOutSeconds = 0.22,
				ChainFadeInSeconds = 0.05,
			},
			Timeline = {
				StartupSeconds = 0.73,
				ActiveSeconds = 0.15,
				RecoverySeconds = 1.15,
			},
			StaminaCost = 30,
			Damage = 3.8,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9.5,
				Height = 7,
				StartAngle = 4,
				EndAngle = -4,
				BladeWidthDegrees = 30,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 4.51,
				StepSeconds = 0.244,
				StepStartAt = 0.544,
			},
			Impact = { StaggerWeight = 5 },
		},
		HEAVY_H1 = {
			Id = "HEAVY_H1",
			Presentation = {
				Slot = "Attack",
				PreviewKey = "STANCE_ATK_HEAVY_H1",
				FadeInSeconds = 0.07,
				FadeOutSeconds = 0.24,
			},
			Timeline = {
				StartupSeconds = 0.64,
				ActiveSeconds = 0.22,
				RecoverySeconds = 0.8,
			},
			StaminaCost = 36,
			Damage = 4.5,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9.5,
				Height = 6.5,
				StartAngle = 89,
				EndAngle = -55,
				BladeWidthDegrees = 60,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 10,
				StepSeconds = 0.18,
				StepStartAt = 0.42,
			},
			Impact = { StaggerWeight = 6 },
		},
	},
}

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
					{ X = 1.0, Y = 0.35, Z = 0.55 },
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
		-- No sheathe (owner 2026-10-13): too long to holster, it evaporates tip to pommel (§7.10 DISSOLVE).
		Holster = {
			Style = "DISSOLVE",
			SheatheSwapSeconds = 0.6,
			DrawSwapSeconds = 0.35,
			DrawSeconds = 0.9,
		},
		DamageProfile = { Base = 28, Type = "PHYSICAL" },
		Moveset = MOVESET,
		AltGrips = {
			-- One hand (owner 2026-10-13). Same hold on the hilt as two hands; until the attack pass it reuses the
			-- two-handed attacks.
			ONE = {
				Grip = {
					Offset = { X = 0, Y = 0.35, Z = 0 },
					Rotation = { X = -20, Y = 75, Z = 0 },
				},
				StanceId = "FIXTURE_ONEHAND_HEAVY",
				Moveset = MOVESET_ONE,
			},
		},
	},
}
