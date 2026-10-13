--!strict
-- FIXTURE_CAST (build spec 7.9). One weapon per file: adding or changing a weapon is a content edit in its own file.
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

local WOOD = { R = 0.45, G = 0.31, B = 0.18 }
local ARCANE = { R = 0.45, G = 0.7, B = 1 }

return {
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
		-- Both grip modes share this diagonal back seat and authored swap holds.
		Holster = {
			Part = "LowerTorso",
			Position = { X = 0, Y = 1.25, Z = 0.95 },
			Rotation = { X = 0, Y = 180, Z = -20 },
			DrawSwapSeconds = 0.5,
			SheatheSwapSeconds = 1.5,
			DrawSeconds = 2,
		},
		DamageProfile = { Base = 18, Type = "ARCANE" },
		Moveset = {
			Entry = { GROUND = { LIGHT = "CAST_L1", HEAVY = "CAST_H1" } },
			Attacks = {
				CAST_L1 = {
					Id = "CAST_L1",
					Presentation = { Slot = "Cast", PreviewKey = "STANCE_ATK_CAST_L1" },
					Timeline = {
						StartupSeconds = 0.3,
						ActiveSeconds = 0.04,
						RecoverySeconds = 0.4,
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
						-- The orb's position in the clip at the release frame (0.30 s), root-local.
						OriginOffset = { X = 1.5, Y = 3.2, Z = -5.2 },
					},
					Movement = { SpeedMultiplier = 0.2, Face = true },
					Cancels = { ROLL = { From = 0.5, To = 0.72 } },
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
