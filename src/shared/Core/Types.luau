--!strict
-- LUCKBOUND canonical type definitions.
-- This file is the machine-readable copy of build spec §2 and is authoritative
-- over the prose if the two drift. Types only -- no runtime values live here.

export type RarityKey = "COMMON" | "UNCOMMON" | "RARE" | "EPIC" | "LEGENDARY" | "MYTHIC" | "UNKNOWN"

export type Rarity = {
	Key: RarityKey,
	Order: number,
	Display: string,
	Color: Color3,
	RevealDuration: number,
}

export type SlotName = "Weapon" | "Ability" | "Companion" | "Relic" | "Aura"
export type ItemType = SlotName

-- Extended for Biome Blueprint §1.2: each biome overrides the shared Lighting
-- baseline on expedition entry, which needs Brightness, FogStart and the
-- colour-shift pair that the original four fields could not express.
export type Environment = {
	-- RESERVED: see docs/RESERVED.md -- a per-world SKYBOX. Not the same as an
	-- event's `Sky` table, which is a temporary overlay SkyController reads.
	SkyId: string?,
	AmbientColor: Color3,
	OutdoorAmbientColor: Color3?,
	ColorShiftTop: Color3?,
	FogColor: Color3,
	FogStart: number,
	FogEnd: number,
	Brightness: number,
	ClockTime: number,
	-- AMBIENCE. Every block below is optional and read by AmbienceController on
	-- the client; AmbienceCore.validate checks them at boot. A world with none
	-- keeps plain Lighting. Where an Atmosphere is declared it OWNS the haze:
	-- Roblox ignores FogStart/FogEnd whenever an Atmosphere exists.
	ExposureCompensation: number?,
	ColorShiftBottom: Color3?,
	Atmosphere: {
		Density: number,
		Offset: number?,
		Color: Color3,
		Decay: Color3,
		Glare: number,
		Haze: number,
	}?,
	Sky: { SunAngularSize: number?, MoonAngularSize: number?, StarCount: number? }?,
	Bloom: { Intensity: number, Size: number, Threshold: number }?,
	SunRays: { Intensity: number, Spread: number }?,
	Grade: { Brightness: number, Contrast: number, Saturation: number, Tint: Color3 }?,
	-- Drifting layers of cloud under the map, wrapped around the camera so a
	-- few dozen puffs pave an endless sea. Counts scale with graphics quality.
	CloudSea: { CloudLayer }?,
	-- Studs below the walk plane no cloud may rise above. Required with a
	-- CloudSea; set it below the kit's deepest keel so clouds never touch the map.
	CloudCeiling: number?,
	-- Faint particles drifting past the camera. Rate scales with quality.
	Ribbons: {
		Count: number,
		HeightMin: number,
		HeightMax: number,
		Margin: number,
		LengthMin: number,
		LengthMax: number,
		WidthMin: number,
		WidthMax: number,
		PeriodMin: number,
		PeriodMax: number,
		ActiveFraction: number,
		FadeFraction: number,
		Opacity: number,
		Drift: number,
		Ripple: number,
		Color: Color3,
		Tip: Color3,
		Texture: string,
	}?,
	Motes: { Rate: number, Lifetime: number, Color: Color3, Size: number, Speed: number }?,
}

export type CloudLayer = {
	Meshes: { string }?, -- optional named mesh banks in LuckboundProps
	VerticalSpread: number?, -- independent vertical scatter, ceiling still enforced
	Wander: number?, -- bounded lateral drift variation in studs
	WanderPeriod: number?, -- seconds per wander cycle
	Depth: number, -- studs below the walk plane
	Count: number, -- puffs at full quality
	Radius: number, -- half-width of the square the layer paves around the camera
	Speed: number, -- drift, studs per second
	Heading: number, -- drift direction, degrees, 0 = -Z
	SizeMin: number,
	SizeMax: number,
	Thickness: number, -- height as a fraction of width
	Color: Color3, -- lit tops
	Shade: Color3?, -- undersides; defaults to Color
	Billows: number?, -- puffs heaped on a cumulus at full quality; 0 = flat clouds
	Tufts: number?, -- small puffs on each billow's top at full quality (the cauliflower texture)
	-- Surface finish, one of AmbienceCore.CLOUD_MATERIALS; defaults to SmoothPlastic.
	Material: string?,
	-- Relative weights of the three cloud kinds; defaults to mostly cumulus.
	Mix: { Cumulus: number?, Stratus: number?, Wisp: number? }?,
	-- Keep near 0. Softness comes from the Atmosphere's haze over distance;
	-- see-through clouds show their inner shapes and read as bubbles.
	Transparency: number,
}

--- Per-modifier palette overrides. Blueprint §3.5: modifiers re-tint a world
--- rather than building separate geometry.
export type ModifierOverride = {
	AmbientColor: Color3?,
	FogColor: Color3?,
	FogStart: number?,
	FogEnd: number?,
	Brightness: number?,
	ClockTime: number?,
	ParticleId: string?,
}

export type WorldDefinition = {
	Id: string,
	Name: string,
	Rarity: RarityKey,
	RollWeight: number, -- basis points of the full game; renormalised over the enabled pool
	EnabledInPhase: number,
	Environment: Environment,
	-- RESERVED: see docs/RESERVED.md -- per-world music, blocked on audio.
	MusicId: string?,
	Enemies: { string },
	Loot: any?, -- build spec §7.5; Schema.validateLoot owns its shape
	-- RESERVED: see docs/RESERVED.md -- the four below are blocked by build
	-- spec §7 (combat, items, discoveries) or by audio not existing yet.
	BossId: string?,
	LootTableId: string?,
	DiscoveryTableId: string?,
	-- RESERVED: see docs/RESERVED.md -- world modifiers, blocked by §7.
	Modifiers: { string },
	ModifierOverrides: { [string]: ModifierOverride }?,
	DurationSeconds: number,
	-- How many connective chunks sit between arrival and the boss arena for
	-- THIS world. nil falls back to GameConfig.Expedition.PathLength. It is
	-- content, not config: map size is a property of the world, and a world
	-- with a shorter expedition needs a shorter map or it becomes a corridor.
	MapPathLength: number?,
	-- Build spec §7.7 universal generation blueprint. nil keeps the legacy
	-- assembler path exactly (Sky Citadel, Verdant Valley).
	Generation: GenerationBlueprint?,
	RecommendedPower: number,
	Flavor: string,
}

--- Build spec §7.7. Every branch grows out of EVERY spare mouth up to
--- BranchLength pieces and then ends in a MINIBOSS arena, a SIDE pocket or a
--- CAP -- never an opening onto nothing, never an unfilled intersection.
export type GenerationBlueprint = {
	BranchLength: number?, -- max pieces a branch grows before it must end
	Minibosses: number?, -- MINIBOSS arenas required per layout (0 = none)
	MaxSides: number?, -- SIDE pockets allowed per layout
	Backdrop: number?, -- socketless BACKDROP scenery pieces ringed round the map
	CombatShare: number?, -- target share (0..1) of COMBAT among PATH + COMBAT pieces
}

export type EnemyDefinition = {
	Id: string,
	Name: string,
	Health: number,
	Damage: number,
	WalkSpeed: number,
	AttackRange: number,
	TelegraphSeconds: number,
	AttackCooldown: number,
	ModelId: string?,
	LootTableId: string?,
}

export type BossPhase = {
	HealthThreshold: number, -- fraction of max health at which this phase begins
	AttackIds: { string },
}

export type BossDefinition = {
	Id: string,
	Name: string,
	Health: number,
	Damage: number,
	Phases: { BossPhase },
	AttackIds: { string },
	ModelId: string?,
	LootTableId: string?,
	FateReward: number,
}

export type ItemDefinition = {
	Id: string,
	Name: string,
	Rarity: RarityKey,
	Type: ItemType,
	Damage: number?,
	AbilityId: string?,
	PassiveId: string?,
	Element: string?,
	VisualId: string?,
	WorldAffinity: string?,
	DiscoveryText: string,
}

export type DiscoveryDefinition = {
	Id: string,
	Name: string,
	Rarity: RarityKey,
	WorldAffinity: string?,
	FlavorText: string,
	IsSoulbound: boolean,
	IsHidden: boolean, -- true => Discovery Book shows "???" until first found
	FatebreakEventId: string?,
	OddsDenominator: number,
}

export type ModifierDefinition = {
	Id: string,
	Name: string,
	Description: string,
	EnemyHealthMultiplier: number,
	EnemyDamageMultiplier: number,
	LootQualityBonus: number,
	FateMultiplier: number,
}

-- Modular map chunks --------------------------------------------------------
-- Addendum §A4: procedural COMPOSITION, not procedural terrain. Variety comes
-- from arranging a bounded library of authored, pre-validated pieces rather
-- than generating unbounded landscape.

export type ChunkRole =
	"ENTRY" -- exactly one per layout; where the player arrives
	| "PATH" -- connective tissue
	| "COMBAT" -- encounter space
	| "SIDE" -- optional branch, off the critical path
	| "CAP" -- a dead end authored as one, closing an opening the path left unused
	| "BOSS" -- exactly one per layout; the destination
	| "MINIBOSS"
	| "BACKDROP"

--- A connection point on a chunk. Two sockets may join only if their Kind
--- matches -- that is what stops a 4-stud footpath opening onto a cliff face.
--- Offset and Facing are LOCAL to the chunk, before it is rotated into place.
export type ChunkSocket = {
	Id: string,
	Kind: string, -- "PATH" | "WIDE" | "WATER" | ...
	-- Studs across the opening. Optional; when set, ChunkLoader's facing probe
	-- also checks the mouth is this wide, which is what tells two openings of
	-- different Kinds apart.
	Width: number?,
	OffsetX: number,
	OffsetY: number,
	OffsetZ: number,
	Facing: number, -- degrees: 0 = -Z (north), 90 = +X, 180 = +Z, 270 = -X
}

export type ChunkMeshPart = {
	AssetKey: string,
	CanCollide: boolean?, -- absent means solid; small foliage may opt out
	SizeX: number,
	SizeY: number,
	SizeZ: number,
	OffsetX: number,
	OffsetY: number,
	OffsetZ: number,
}

export type ChunkDefinition = {
	Boundary: ChunkBoundary?,
	Motion: "Float"?, -- decorative BACKDROP only
	AttachedRooms: { AttachedChunkRoom }?,
	Id: string,
	WorldId: string,
	Role: ChunkRole,
	AssetKey: string, -- key into Content/AssetManifest
	MeshParts: { ChunkMeshPart }?, -- complete assembly; offsets from its bounds centre in mesh space
	SizeX: number, -- axis-aligned bounds, used for overlap rejection
	SizeY: number,
	SizeZ: number,
	Sockets: { ChunkSocket },
	Weight: number, -- selection weight within its Role
	MaxPerLayout: number?, -- nil = unlimited
	-- Chance (0..1] this piece is in a layout's library at all; nil = always.
	-- One seeded draw per layout (build spec §7.5). The Sky Citadel treasury.
	SpawnChance: number?,
	-- Studs from the BOTTOM of the piece's bounding box up to its walking
	-- surface. ChunkLoader lifts the mesh by (SizeY/2 - GroundOffsetY) so the
	-- ground lands on the layout plane; nil means "the walk plane is the box
	-- centre", which is what every chunk meant before the field existed.
	GroundOffsetY: number?,
	-- Degrees, a quarter turn, applied to the MESH ONLY when it is placed.
	-- Corrects a kit whose authored "north" is not the layout's north; nil
	-- means the art already agrees. Never touches sockets or collision.
	MeshYawOffset: number?,
	-- Optional server-side model of small walk colliders, positioned at the
	-- chunk walk-plane origin. Only active after its imported model is present.
	CollisionTemplate: string?,
	-- Scenario compatibility (build spec §7.3): what can HAPPEN here, keyed by
	-- a scenario's Requires. Deliberately not universal -- a traversal
	-- challenge in a flat meadow is not a challenge. Required on PATH,
	-- COMBAT and SIDE; ENTRY and BOSS are never assigned a scenario.
	Supports: { [string]: boolean }?,
	-- RESERVED: see docs/RESERVED.md -- which spawn pools this chunk accepts,
	-- blocked by §7 (enemies). Declared per piece so a kit authored now does
	-- not need revisiting when population lands.
	EnemyTags: { string }?,
	-- AUTHORING ONLY, deliberately unread: free-text notes that make a kit
	-- legible to a human. Reading them from code would turn authoring notes
	-- into behaviour, which is exactly what Supports exists to prevent.
	Tags: { string }?,
}

export type ChunkBoundary = {
	Height: number,
	Thickness: number,
	Segments: { { A: { number }, B: { number } } }, -- layout frame; socket mouths stay open
}

export type AttachedChunkRoom = {
	Id: string,
	WorldId: string,
	Role: "MINIBOSS",
	Offset: { number },
	AssetKey: string,
	MeshParts: { ChunkMeshPart },
	SizeX: number,
	SizeY: number,
	SizeZ: number,
	GroundOffsetY: number,
	MeshYawOffset: number,
	Sockets: { ChunkSocket },
	Boundary: ChunkBoundary?,
	Portal: {
		SourceP: { number },
		SourceS: { number },
		SourceArrival: { number },
		RoomP: { number },
		RoomS: { number },
		RoomArrival: { number },
	},
	Gate: { Mesh: string, P: { number }, S: { number }, TravelY: number, RequiredStageState: string }?,
}

--- A SCENARIO -- what happens inside a chunk, as opposed to what the chunk is.
--- Build spec §7.3. Centralised here with every other content shape rather
--- than typed locally in Content/Scenarios: Types.luau is the canonical
--- description of content, and one kind typing itself privately is how that
--- stops being true.
export type ScenarioBand = "ORDINARY" | "UNCOMMON" | "RARE"

export type ScenarioDefinition = {
	Id: string,
	Name: string,
	Band: ScenarioBand,
	Weight: number, -- relative within its band, not a percentage
	Requires: string, -- the Supports key a chunk must declare
	Roles: { string }?, -- nil = any role the assigner offers
	Notes: string?,
}

--- One room's assignment, as ScenarioCore returns it. ENTRY and BOSS carry no
--- scenario, so the scenario fields are optional by design rather than by
--- accident.
export type ScenarioStep = {
	Index: number,
	ChunkId: string,
	Role: ChunkRole,
	ScenarioId: string?,
	Band: ScenarioBand?,
	FateTouched: boolean,
}

export type ScenarioPlan = {
	WorldId: string,
	Seed: number?,
	Steps: { ScenarioStep },
}

--- One placed chunk in an assembled layout. Plain numbers, no Roblox types,
--- so assembly stays pure and unit-testable; the loader converts to CFrame.
export type PlacedChunk = {
	ChunkId: string,
	Role: ChunkRole,
	X: number,
	Y: number,
	Z: number,
	Yaw: number, -- 0 | 90 | 180 | 270
	Index: number, -- order along the critical path; 0 for side branches
}

export type Layout = {
	WorldId: string,
	Seed: number,
	Chunks: { PlacedChunk },
}

-- Player data ---------------------------------------------------------------

export type RollHistoryEntry = {
	WorldId: string,
	Rarity: RarityKey,
	Timestamp: number,
}

export type DiscoveryRecord = {
	FirstFoundAt: number,
	Count: number,
}

export type ItemInstance = {
	Uid: string,
	ItemId: string,
	RolledStats: { [string]: number }?,
}

-- Combat, weapons, stances (build spec §7.9, docs/COMBAT_FOUNDATION.md) -------
-- Authored CONTENT (Content/Weapons, Content/Animations/Stances) plus the
-- runtime shapes the pure cores pass around. WeaponDefinition is authored
-- content; a future owned weapon (ItemInstance) resolves into the same
-- ResolvedWeapon through EquipmentCore.resolveWeapon.

export type AttackInput = "LIGHT" | "HEAVY"
export type CancelAction = "ROLL" | "AIRDASH" | "JUMP" | "SPRINT"

export type TimeWindow = { From: number, To: number }

export type HitDelivery = {
	Kind: "SWEEP" | "THRUST" | "PROJECTILE",
	OriginOffset: { X: number, Y: number, Z: number }?, -- root-local studs
	-- SWEEP: a yaw band swept from StartAngle to EndAngle (degrees, relative to
	-- aim) across the ACTIVE window, BladeWidthDegrees wide.
	Reach: number?,
	Height: number?,
	StartAngle: number?,
	EndAngle: number?,
	BladeWidthDegrees: number?,
	-- THRUST: a capsule TipLength long ending at a tip that advances from
	-- TipStartFraction to TipEndFraction of Reach.
	Radius: number?,
	TipLength: number?,
	TipStartFraction: number?,
	TipEndFraction: number?,
	-- PROJECTILE
	Speed: number?,
	LifetimeSeconds: number?,
	Pierce: boolean?,
}

export type AttackMovement = {
	SpeedMultiplier: number?,
	Face: boolean?, -- true holds press aim. Explicit false lets flat melee aim from the body at strike time.
	StepSpeed: number?,
	StepSeconds: number?,
	StepStartAt: number?,
	-- §7.10: carry takeoff momentum. Face=false gives direction back to movement input.
	KeepMomentum: boolean?,
	-- Grounded entry attacks: begun on the run or walk, the speed carries into the swing and bleeds off (needs Face).
	CarryIn: boolean?,
}

export type AttackDefinition = {
	Id: string,
	Presentation: {
		Slot: string,
		PreviewKey: string?,
		AnimationId: string?,
		-- The same attack begun on the run: a clip with the same timings and blade path, and running footwork.
		OnTheRun: StanceClip?,
		FadeInSeconds: number?, -- overrides CharacterAnimation.CombatFadeInSeconds
		FadeOutSeconds: number?, -- overrides CombatFadeOutSeconds
		ChainFadeInSeconds: number?, -- overrides CombatChainFadeInSeconds
		-- The clip's own playback length. Without it the clip is stretched to the Timeline; with it the clip
		-- plays at this pace and the Timeline may end first (control returns while the clip blends out).
		ClipSeconds: number?,
		GroundContact: { TipY: number, From: number, At: number, Through: number, Until: number }?,
	},
	Timeline: {
		StartupSeconds: number,
		ActiveSeconds: number,
		RecoverySeconds: number,
		LandingWaitSeconds: number?,
	},
	StaminaCost: number,
	Damage: number, -- multiplier on the weapon's DamageProfile.Base
	Aim: "FLAT" | "FREE"?,
	Delivery: HitDelivery,
	Movement: AttackMovement?,
	Next: { [string]: string }?,
	Combo: { OpenAt: number, TransitionAt: number }?,
	-- ROLL / AIRDASH / JUMP / SPRINT end the attack; MOVE hands movement back early while the combo stays open.
	Cancels: { [string]: TimeWindow }?,
	Impact: { StaggerWeight: number, ReactionId: string? }?,
}

export type MovesetDefinition = {
	-- AIR_RUN: a running jump (§7.10); an input it lacks falls back to AIR.
	Entry: {
		GROUND: { [string]: string }?,
		AIR: { [string]: string }?,
		AIR_RUN: { [string]: string }?,
	},
	Attacks: { [string]: AttackDefinition },
}

export type StanceClip = { AnimationId: string?, PreviewKey: string? }

export type StanceSet = {
	Id: string,
	Slots: { [string]: StanceClip }?,
	SlotOverrides: { [string]: StanceClip }?,
	-- At rest the arm hangs as it does unarmed, the weapon in the hand; the ready carry shows only around a fight.
	RelaxedIdle: boolean?,
	-- Yaw the sword hand on a right strafe. A left strafe mirrors the angle.
	StrafeWristDegrees: number?,
}

export type WeaponModelPart = {
	Name: string,
	Shape: string,
	Size: { X: number, Y: number, Z: number },
	Offset: { X: number, Y: number, Z: number },
	Color: { R: number, G: number, B: number },
	Material: string?,
}

export type WeaponDefinition = {
	Id: string,
	Class: string, -- descriptive metadata only; no generic module branches on it
	DisplayName: string,
	Model: { Parts: { WeaponModelPart }, RootPartName: string, LengthStuds: number },
	Grip: { HandPartName: string?, C0: { [string]: number }?, C1: { [string]: number }? },
	StanceId: string,
	Moveset: MovesetDefinition,
	DamageProfile: { Base: number, Type: string },
	-- §7.10 sheathing: where the weapon rides when put away. Absent = the weapon cannot be sheathed.
	Holster: WeaponHolster?,
}

--- Where a sheathed weapon rides (§7.10). Style "SEAT" (default): Position / Rotation (degrees) place the weapon's
--- root part in the body part's frame, and the weapon changes hands SheatheSwapSeconds into the Unequip clip and
--- DrawSwapSeconds into the Equip clip. Style "DISSOLVE" (weapons too long to sheathe, owner 2026-10-13): the weapon
--- stays in the hand and evaporates tip to pommel, finishing SheatheSwapSeconds into the Unequip clip; a draw
--- re-forms it pommel to tip from DrawSwapSeconds. Attacks wait DrawSeconds after a draw.
export type WeaponHolster = {
	Style: ("SEAT" | "DISSOLVE")?,
	Part: string?,
	Position: { X: number, Y: number, Z: number }?,
	Rotation: { X: number, Y: number, Z: number }?,
	SheatheSwapSeconds: number,
	DrawSwapSeconds: number,
	DrawSeconds: number,
}

--- What combat and stance see: the single effective-stat resolution result.
export type ResolvedWeapon = {
	DefinitionId: string,
	Definition: WeaponDefinition,
	Stance: StanceSet?,
	Moveset: MovesetDefinition,
	DamageBase: number,
	DamageType: string,
	Revision: number,
}

export type DamageEvent = {
	SourceId: number,
	AttackInstanceId: string,
	WeaponId: string?,
	AttackId: string,
	DeliveryKind: string,
	Amount: number,
	DamageType: string,
	HitPosition: { X: number, Y: number, Z: number },
	Direction: { X: number, Y: number, Z: number },
	Impact: { StaggerWeight: number, ReactionId: string? },
	ModifierContext: { [string]: any },
}

export type DamageReceipt = {
	TargetId: string,
	Outcome: "HIT" | "KILLED" | "IGNORED",
	AppliedAmount: number,
	HealthRemaining: number,
	Killed: boolean,
}

export type ProfileStats = {
	ExpeditionsCompleted: number,
	BossesDefeated: number,
	DeepestRarity: RarityKey,
}

export type PlayerProfile = {
	SchemaVersion: number,
	FatePoints: number,
	FateLevel: number,
	TotalRolls: number,
	RollHistory: { RollHistoryEntry },
	Discoveries: { [string]: DiscoveryRecord },
	Inventory: { ItemInstance },
	EquippedSlots: { [string]: string },
	Stats: ProfileStats,
	LastSeenAt: number,
	CreatedAt: number,
}

-- Network payloads ----------------------------------------------------------

export type RollPayload = {
	WorldId: string,
	Name: string,
	Rarity: RarityKey,
	Flavor: string,
	IsTutorialRoll: boolean,
	RollNumber: number,
}

--- Sent on Expedition_Started. Carries everything the client needs to dress
--- the world locally: Environment is applied to Lighting BY THE CLIENT, so one
--- player's biome never bleeds onto another's screen (§6 checklist).
---
--- RemainingSeconds, never an absolute end time -- build spec §4.1 rule 4: a
--- client with a skewed clock still counts down correctly.
export type AtmosphereAnchors = {
	Tips: { Vector3 },
	Path: { Vector3 },
	Min: Vector3,
	Max: Vector3,
	Pending: boolean?,
}

export type ExpeditionPayload = {
	WorldId: string,
	Name: string,
	Rarity: RarityKey,
	Flavor: string,
	Environment: Environment,
	-- The scenario atmosphere this run drew (Content/Atmospheres), nil for the world's own.
	Atmosphere: string?,
	DurationSeconds: number,
	RemainingSeconds: number,
	ServerNow: number,
	Seed: number,
	-- How the map was produced, in one human-readable line -- "6 chunks (0
	-- mesh, 6 blockout) attempt 1" or "prebuilt ES_ENVIRONMENT_FULL, 699 parts
	-- at 0.10 scale". A string rather than a chunk count because a prebuilt
	-- world has no chunks, and a field that means nothing for half the worlds
	-- is a field that gets misread.
	MapSummary: string,
	-- The map's walk plane, in world Y. What the client's ambience hangs its
	-- cloud sea below; on an expedition server there is nothing else to
	-- measure it from.
	FloorY: number,
	-- The map model's name under Workspace's expedition stage folder.
	StageName: string,
	-- Identifies this stage lifetime for cancellable, presentation-only updates.
	GenerationToken: string?,
	Anchors: AtmosphereAnchors?,
}

export type ExpeditionEndPayload = {
	WorldId: string?,
	-- EXITED is the exit rift (build spec §7.8); RETURNED is the entrance.
	Reason: "COMPLETED" | "RETURNED" | "EXITED" | "DIED" | "ABORTED",
	-- CLEARED | EARLY | NONE: how the run ended (ExpeditionCore.outcomeFor).
	Outcome: string?,
	FateAwarded: number,
	-- Set only for the two refusals a legitimate player can hit -- no
	-- destination, or a world with no map at all. Every other refusal is an
	-- exploit guard and stays silent, per build spec §3.4.3.
	Message: string?,
}

export type AnnouncePayload = {
	Kind: "ROLL" | "FATEBREAK" | "WORLD_FIRST",
	Text: string,
	Rarity: RarityKey,
	PlayerName: string,
}

-- Result convention ---------------------------------------------------------

export type Result<T> = { ok: true, value: T } | { ok: false, err: string }

return {}
