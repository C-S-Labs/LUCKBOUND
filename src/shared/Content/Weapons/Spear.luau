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

-- Shared by both grips until the one-handed attacks are authored.
local MOVESET = {
	-- LIGHT chain of three (a long thrust, a sweeping beat, a butt strike) and a heavy passing lunge.
	Entry = { GROUND = { LIGHT = "THRUST_L1", HEAVY = "THRUST_H1" } },
	Attacks = {
		-- Drive Thrust: the rear leg drives, the shaft slides through the lead hand, a sharp pluck back.
		THRUST_L1 = {
			Id = "THRUST_L1",
			Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_THRUST_L1" },
			Timeline = {
				StartupSeconds = 0.2,
				ActiveSeconds = 0.14,
				RecoverySeconds = 0.4,
			},
			StaminaCost = 14,
			Damage = 1.2,
			Delivery = {
				Kind = "THRUST",
				Reach = 10.2,
				Radius = 0.9,
				TipLength = 2.5,
				TipStartFraction = 0.91,
				TipEndFraction = 1,
				Height = 4,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 18,
				StepSeconds = 0.1,
				StepStartAt = 0.12,
			},
			Next = { LIGHT = "THRUST_L2" },
			Combo = { OpenAt = 0.24, TransitionAt = 0.44 },
			Cancels = { ROLL = { From = 0.34, To = 0.62 } },
			Impact = { StaggerWeight = 1 },
		},
		-- Sweeping Beat: a spine-driven horizontal sweep from the coil L1 leaves.
		THRUST_L2 = {
			Id = "THRUST_L2",
			Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_THRUST_L2" },
			Timeline = {
				StartupSeconds = 0.17,
				ActiveSeconds = 0.14,
				RecoverySeconds = 0.46,
			},
			StaminaCost = 16,
			Damage = 1.5,
			Delivery = {
				Kind = "SWEEP",
				Reach = 9,
				Height = 4,
				StartAngle = 3,
				EndAngle = -29,
				BladeWidthDegrees = 12,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 10,
				StepSeconds = 0.1,
				StepStartAt = 0.1,
			},
			Next = { LIGHT = "THRUST_L3" },
			Combo = { OpenAt = 0.24, TransitionAt = 0.46 },
			Cancels = { ROLL = { From = 0.34, To = 0.66 } },
			Impact = { StaggerWeight = 1 },
		},
		-- Shuttle Butt-Rise: the left hand pivots, the butt swings up and round, the tip drops behind.
		THRUST_L3 = {
			Id = "THRUST_L3",
			Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_THRUST_L3" },
			Timeline = {
				StartupSeconds = 0.24,
				ActiveSeconds = 0.16,
				RecoverySeconds = 0.36,
			},
			StaminaCost = 18,
			Damage = 1.7,
			Delivery = {
				Kind = "SWEEP",
				-- The butt end, measured: radius about 2.2 from the root, azimuth 88 to 75 (the right flank).
				Reach = 3.4,
				Height = 4,
				StartAngle = 88,
				EndAngle = 75,
				BladeWidthDegrees = 50,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 8,
				StepSeconds = 0.1,
				StepStartAt = 0.14,
			},
			Cancels = { ROLL = { From = 0.4, To = 0.74 } },
			Impact = { StaggerWeight = 2 },
		},
		-- Passing Lunge: the lead hand releases, the rear leg passes through, the right arm drives alone.
		THRUST_H1 = {
			Id = "THRUST_H1",
			Presentation = { Slot = "Attack", PreviewKey = "STANCE_ATK_THRUST_H1" },
			Timeline = {
				StartupSeconds = 0.4,
				ActiveSeconds = 0.16,
				RecoverySeconds = 0.43,
			},
			StaminaCost = 22,
			Damage = 1.8,
			Delivery = {
				Kind = "THRUST",
				Reach = 10.6,
				Radius = 1,
				TipLength = 2.5,
				TipStartFraction = 0.89,
				TipEndFraction = 1,
				Height = 4,
			},
			Movement = {
				SpeedMultiplier = 0,
				Face = true,
				StepSpeed = 20,
				StepSeconds = 0.15,
				StepStartAt = 0.3,
			},
			Cancels = { ROLL = { From = 0.58, To = 0.9 } },
			Impact = { StaggerWeight = 2 },
		},
	},
}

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
		-- The RIGHT fist is the REAR hand, 1.9 studs from the butt (Offset Y -2.6); the LEFT is the lead hand that
		-- slides along the shaft (tools/grip_table.py left_slide). The grip Rotation.Y stays 0: the head's flats face up/down.
		GripId = "TWO",
		Grip = { Offset = { X = 0, Y = -2.6, Z = 0 }, Rotation = { X = -40, Y = 0, Z = 0 } },
		StanceId = "FIXTURE_POLEARM",
		-- Diagonal back seat: the long shaft crosses behind the shoulders, with its butt outside the right arm.
		-- No sheathe (owner 2026-10-13): too long to holster, it evaporates tip to pommel (§7.10 DISSOLVE).
		Holster = {
			Style = "DISSOLVE",
			SheatheSwapSeconds = 0.6,
			DrawSwapSeconds = 0.35,
			DrawSeconds = 0.9,
		},
		DamageProfile = { Base = 20, Type = "PHYSICAL" },
		Moveset = MOVESET,
		AltGrips = {
			-- One hand (owner 2026-10-13). Same hold on the hilt as two hands; until the attack pass it reuses the
			-- two-handed attacks.
			ONE = {
				Grip = { Offset = { X = 0, Y = -2.6, Z = 0 }, Rotation = { X = -40, Y = 0, Z = 0 } },
				StanceId = "FIXTURE_ONEHAND_POLEARM",
				Moveset = MOVESET,
			},
		},
	},
}
