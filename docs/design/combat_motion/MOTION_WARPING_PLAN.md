# Combat motion warping and procedural lower-body animation (planned)

Owner specification, 2026-10-08. **Status:** committed combat-foundation work, priority HIGH, to be done before the
four common weapon movesets are finalised and before the combat framework is called complete. Not implemented yet.

**Owner ruling:** "the player cannot move while attacking" is NOT final. Retargeting mid-swing (re-aiming / re-facing
an attack while it is in progress, within authored limits) must be designed and built in this iteration.

## 1. Problem

Attack clips leave the legs close together and the feet in their idle positions while the upper body swings and the
character is displaced (authored steps), so the character slides. Goal: every attack has lower-body motion that
supports its force, direction and actual displacement, without replacing the movement controller, WASD, lock-on or
the server-authoritative combat architecture.

## 2. Principles

Full-body action: anticipation and weight transfer, foot placement, hip and torso rotation, arms and weapon, controlled
displacement, follow-through, recovery, smooth return to locomotion. Not every attack advances (grounded, advancing,
lunges, pivots, aerial). Authored animation for choreography; procedural systems only to adapt it to gameplay.

## 3. Authored lower body (Blender control rig)

Each attack clip defines stance width, supporting leg, advancing/retreating leg, hip displacement and rotation, knee
flexion, foot lift/swing/landing, weight-transfer timing and the recovery stance. Example (sword L1): anticipation
widens the stance, weight to the rear leg, knees bend, hips counter-rotate; attack advances the lead foot and
transfers weight with the weapon's acceleration; contact is a stable support; follow-through rotates the hips without
foot sliding; recovery settles into the combat stance. Footwork differs per weapon. The rig needs animatable foot
controls (today `IK_Foot.L/R` are static in attacks).

## 4. Motion warping (constrained)

Adapt the spatial execution of an attack without destroying its choreography: scale forward displacement within
authored limits; adapt orientation to the permitted facing (and lock-on); keep displacement in sync with footwork;
per-weapon/per-attack displacement profiles; safe on collision and blocked movement; timing and damage windows
preserved; **mid-swing retargeting** within authored limits.

Constraints: visual warping never sets authoritative hit range; never extends reach beyond validated rules; never
bypasses collision; never distorts silhouette or timing beyond recognition; never a second competing movement system
(the existing LocomotionController / CombatCore step policy stays authoritative). Investigate HumanoidRootPart
displacement + pelvis/root-joint posing + procedural foot placement (Roblox has no built-in motion warping).

## 5. Procedural lower-body correction layer

Not generating attacks, only adapting authored footwork: foot planting (world-space contact during plant phases,
released on authored swing phases), two-bone leg IK (limb length, no knee inversion or snapping, keep silhouette),
terrain adaptation (slopes, moderate steps, no snapping, disable when no ground), stride adaptation to the permitted
displacement (no permanently closed legs, no overextension), weight transfer (pelvis over the support leg, authored
hip/torso rotation kept). Blended with, not replacing, the authored motion.

## 6. Layering and joint ownership

Layers: base locomotion (idle, walk, sprint, directional, stop/turn) -> authored combat (full-body choreography,
stance, footwork) -> procedural correction (foot IK, ground, warp, facing, balance). Attack clips own their joints
explicitly; Roblox priorities do not give upper/lower masking by themselves (current masks are weight-0 poses); no two
systems may drive the same leg or pelvis joint.

## 7. Weapon footwork

Sword: small advancing steps, lead-foot pivots, moderate hip rotation, fast recovery. Greatsword: wide stance, strong
weight transfer, deliberate steps, bracing, heavy recovery. Spear: forward lunges, rear-leg drive, stance extension,
stable thrust recovery. Staff: rotational footwork, stance switching, pivots, balanced two-handed movement. One shared
infrastructure, different choreography.

## 8. Attack data (one definition drives movement, animation and hits)

Per attack: anticipation interval, movement-enabled interval, displacement curve, foot plant/release intervals,
active hit interval, recovery, cancel windows, lock-on orientation constraints, retarget (re-facing) window and limit.
Damage stays server-authoritative; animation events are cues only.

## 9. Performance

Few ground probes, cached rig references, no per-attack creation of IK instances or tracks, corrections only when
needed, LOD for future NPCs, benchmark with many characters.

## 10. Validation

Clip checker additions: planted-foot sliding, knee hyperextension, unreachable IK targets, ankle/pelvis jumps, leg
intersection, displacement discontinuities, stance compression, invalid landings, foot below ground, timing drift.
Studio: stationary, walking in, sprinting in, strafing, lock-on, near a wall, uneven terrain, after a roll, combos,
interrupted by stagger; inspect pose and collision body.

## 11. Phases

A audit (why the legs stay still: missing leg keys, blending, ownership, overrides or unrepresented displacement; do
not assume). B full-body sword proof (one advancing slash, Studio-validated before runtime corrections). C procedural
foot planting and leg IK. D motion warping incl. mid-swing retargeting. E generalise to the sword set, then
greatsword, spear, staff.

## 12. Acceptance

Legs visibly participate; forward movement has believable steps; no planted-foot sliding in normal tests; hips drive
attacks; timing stays responsive; lock-on stable; locomotion not degraded; warping respects collision and combat
rules; one pipeline for all four classes; new attacks need no new infrastructure.

> The player's feet, hips, torso, arms and weapon must appear to belong to the same physical action.
