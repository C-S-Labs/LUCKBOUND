# Control-rig animation pipeline (option 2, proof stage)

Replaces the IK motion solver as the way combat clips are authored: keys are posed on an R15 control rig in
Blender, then exported to the game's `.rbxmx` clips. Owner decision 2026-10-08 (keyframe in Blender; Mixamo
dropped as a style source; Elden Ring frame data is the timing reference).

## Files

| File | Role |
|---|---|
| `tools/combat_rig.py` | shared authoring helpers, content geometry / grip selection, `build` / `export` commands |
| `tools/rig_clips/<class>.py` | class-owned keys and `register(core)` clip list; sword extracted unchanged, other classes start empty |
| `tools/combat_rig_blender.py` | Blender side: builds the rig and actions, dumps bone matrices on export |
| `tools/mocap_retarget.py` | bone dump -> R15 clip (`--rig r15` for this rig, default `mixamo`) |
| `tools/arm_model.py` | keeps each authored hand, re-chooses the arms anatomically (elbow hinge, pronation, shoulder twist) |
| `tools/mocap_extract_blender.py` | dumps a Mixamo FBX the same way (kept for reference clips) |
| `assets/source/animation/combat_rig_sword.blend` | the rig + the proof actions |

## Rig

Exact R15 skeleton (`r15_body.py`), studs as Blender metres. Animate these controls:

- `Weapon`: the sword. The right hand is parented to it at the real grip, so the hilt cannot leave the hand.
- `Hips`, `Spine2`, `Head`: rotate (FK). `root`: the whole character.
- `IK_Hand.L`, `IK_Foot.L/R`: left hand and feet. `Pole.*`, `Pole_Knee.*`: elbow / knee direction.

## Commands

```
python tools/combat_rig.py build     # rebuild the .blend from the keys in combat_rig.py (overwrites owner edits!)
python tools/combat_rig.py export    # .blend -> %TEMP%/luckbound_combat_rig/clips/*.rbxmx (check, then copy in)
python tools/clip_check.py <clip> --weapon FIXTURE_SWEEP --grip ONE --strict
```

After editing the .blend in Blender, save it and run `export` only.

## State (2026-10-08)

- Sword grip ONE: natural hammer grip Rotation (-15, 90, 0); hilt shortened (pommel 0.55 past the fist).
- Rig-owned, installed (`assets/source/animation/rig_clips.json`): STANCE_ONEHAND_IDLE/WALK/RUN/SPRINT/LOCKON/EQUIP and
  STANCE_ATK_SWEEP_L1/L2/L3/H1. `tools/gen_player_anims.py` leaves them alone.
- `export --install` copies the clips and rewrites the list; plain `export` only bakes to %TEMP% for checking.
- Arm model: the hand's roll about the blade is free (symmetric blade) except in strike frames (edge leads) and in
  carries / idle returns (fixed); anchors make chained starts and idle returns match.
- Residual strict-check numbers are in the WORKLOG (Session 252). Fix by eye in the viewport.

## Owner review of the sword set (2026-10-09)

- Better, but not yet true blade combat: the wrist rotates in strange directions in the wind-up and the finish.
  Cause: the arm model lets the hand's roll about the blade float freely outside strike frames. Fix: authored,
  deliberate wrist (roll limited near the authored hold outside strikes; a loaded wrist in wind-ups).
- The heavy reads as a horizontal sweep, not a vertical chop, and does not feel heavy. Build both forms (vertical
  chop and horizontal heavy sweep) for the owner to compare.
- Sprint tuck: the blade sits slightly inside the left leg. Move it out.
- Attacks commence slowly relative to the clip length (lengths are right). Weight the swing so the swipe through the
  damage window is clearly the fastest part: shorter acceleration, peak speed centred on the Active window,
  decelerate in the follow-through.

## Combined pass (2026-10-09): footwork, keyed wrists, weighted strikes, two heavies

- Phase A audit (MOTION_WARPING_PLAN.md): the feet were IK controls never keyed in attacks while the pelvis keys and
  the locomotion step moved the body, so the character slid. Now every attack keys `IK_Foot.L/R` per frame from
  `feet_track()`: steps authored in WORLD space (the character frame at t = 0) and offset by the attack's own step
  displacement (`STEPS`, which Sword.luau Movement mirrors), so a planted foot never slides. Lead foot steps into the
  cut; recovery steps square the stance; chained attacks start from the predecessor's feet.
- Wrist: the hand's roll is rate-limited (15 degrees per frame, strong preference to hold) and stays within 15 degrees
  of an edge-leading hold through strikes; strike edges are smoothed so the hand never snaps over at contact.
- Weighting: strike speed profile snaps up in the first 22% and holds top speed through the hit window, then a long
  bleed-off. Hit windows re-measured on the fast frames.
- Heavy: VERTICAL chop on the right-shoulder line (default). The horizontal heavy sweep is kept for comparison:
  `LUCKBOUND_HEAVY=sweep python tools/combat_rig.py build` + `export`, baked copy in
  `assets/source/animation/alt/STANCE_ATK_SWEEP_H1.horizontal.rbxmx` (its Luau timings differ; ask before swapping).
- Sprint tuck moved further out from the left leg.
- Strict residuals: L1 torso graze 0.29; L2 wrist flex 78 / dev 42; L3 left-arm graze, dev 62, shoulder 119;
  H1 dev 71, twist 104; sprint dev 63, shoulder 110.

## Owner review of the frame-study set (2026-10-09, Studio)

- "Most promising iteration yet"; blade direction and form are right ("the exact motion of an actual sword fighter").
- Keep the fixture sword length (blade lengths will vary with progression). Small blade-tip floor clipping is
  acceptable; idea for later: a sparking "cleaving into the floor" reaction (VFX hook, not built).
- Wider sweeps are liked; they may go wider still at points.
- To fix: idle arms slightly flared out (Elden Ring stand); the off arm needs real momentum (it springs in and stays
  near-stationary); the whole swing slightly faster, and the end of an attack must not hold movement too long.
  Speed: baked attacks now play 10% faster (`ATTACK_SPEED` in combat_rig.py; game timings are divided by it) and each
  attack's Timeline ends before its clip does, so movement returns while the clip blends out.

## Pass 2026-10-09 (late): idle stagger, lead arm, walking arm swing, speed trim, early release, head look

- Attacks play at `ATTACK_SPEED` 1.067 (3% slower than 1.1, owner). Each attack names `Presentation.ClipSeconds` (its
  baked length) and its Timeline ends at ~85% of it, so control returns while the clip blends out (previously the
  animator stretched the clip to the Timeline, which only sped it up).
- Idle: feet staggered (off-hand foot 0.3 forward, sword-side foot 0.22 back), hips turned 3 deg and torso 5 deg so
  the off arm leads and the sword shoulder sits level; the sword arm hangs further back. Recovery steps land on the
  staggered stance.
- Walk/run carries: both arms swing opposite each other (sword arm 0.35 / 0.5 studs fore-aft, off arm 0.45 / 0.7),
  hands rising at the ends, shoulders turning with the arms; phase-locked to the gait by CharacterAnimator.
- Head look (existing, camera-driven): 70 deg yaw / 40 deg pitch; looking back holds the head over the nearer shoulder
  instead of snapping forward (`HeadLookBehindCentre`).
- Strict residuals: L1 forearm roll 89 deg in one frame at the strike (fast, not a flip), twist ~85-92 on L1-L3,
  wrist dev 44-49 on L2/L3/H1.

## Motion previews are part of every pass (owner, 2026-10-09)

Every animation pass, for every weapon class, ships real-time motion previews, not only still sheets:
`python tools/preview_motion.py NAME SEGMENT... [--compare BASELINE_DIR] [--slow 2]` writes
`previews/motion/NAME.gif` and `.mp4` (MP4 for phones; encoded by Blender's FFmpeg). Chain attacks as the game does
(each until its Combo.TransitionAt). Archive every pass in `assets/source/animation/history/<class>/<NN>_<slug>/` (clips + motion video) and log the
owner's verdict in `docs/design/combat_motion/history/<CLASS>.md`; compare against the previous pass with `--compare`.
Iterate fast with `python tools/combat_rig.py export --only=CLIP,CLIP` (re-bakes just those; seconds, not minutes).


## Weapon-generic foundation (2026-10-11)

Base: `de424c7` on the unmerged combat branch. The shared core selects `--weapon FIXTURE_SWEEP|FIXTURE_HEAVY|FIXTURE_THRUST|FIXTURE_CAST`.
Default remains sword. Each registry exposes `register(core) -> ordered list of clip functions`: idle and chain
predecessors must precede clips that use their arm anchors. Model parts / tip extent come from weapon content through
`grip_table.parse_models`; hand seats / rotations come from `grip_table.GRIPS`. Each class uses
`assets/source/animation/combat_rig_<class>.blend` and its own scratch folder. The unauthored class registries are
empty; selecting one fails clearly until its worker supplies keys. No runtime System was changed.

Shared helpers include `twohand_clip`; `two_hands(..., left_offsets=[...])` accepts one weapon-local shaft coordinate
per frame for a sliding spear support hand. `draw_clip` / `sheathe_clip` accept **both** `weapon_keys` and `body_keys`
plus `length` for class-authored routes; supplying only one list is an error. `holster_clip` bakes a direct declarative
route. `holster_key` accepts `part`, `position`, `rotation`, `sheathe_swap`, `draw_swap`; non-LowerTorso seats use the
rest FK part frame, so moving-body seating must still be authored and measured against that frame.

```
python tools/combat_rig.py build --weapon FIXTURE_HEAVY
python tools/combat_rig.py export --weapon FIXTURE_HEAVY --only=STANCE_HEAVY_IDLE --install
```

Disposable validation overrides: `--blend`, `--work`, `--rolls`, `--install-dir`, `--owned`. `--tune --only=...`
updates only selected key rolls. Workers use disposable rolls / ownership outputs; the orchestrator integrates
shared ownership and installs accepted clips. Build before export after every key edit.

`rig_diag` now uses content butt/tip bounds for blade, hilt and tip-speed reports; hilt includes sword furniture or
the butt-to-front-hand shaft segment. Its weapon root no longer subtracts Grip.Offset twice. `clip_check` also
uses current content extents. Part cross-section radii in `rig_diag` are **conservative capsule approximations**:
wide thin blades / guards and orb endpoints may report proxy overlap before actual mesh contact. Report those
numbers and the geometric limitation; they do not certify exact mesh clearance. Longer variants must be rebuilt
and checked, not assumed clear because their dimensions are parsed.

Validation: 1,555 Luau tests; 11 mechanism probes; Python syntax; Selene 0 errors / 25 inherited warnings.
StyLua 2.0.2 passed after line-ending-only normalization in the isolated worktree; no tracked Luau change resulted.
All 32 sword XML structures match: 19 numeric-exact, 13 differ by <= 0.000001 at six-decimal serialization boundaries.
Unmodified original-pipeline idle / H1 rebuilds match refactored outputs exactly, and all pre-refactor authored
tracks / body / feet / parts match. This is inherited regeneration rounding, not a changed sword pose. The
committed sword XML and original blend remain unchanged. Compact lead-verified evidence:
`fixture_foundation_validation.json`; disposable raw outputs: `build/fixture_foundation/` in the foundation worktree.

### Stance draft stop and rest-hand correction (2026-10-11)

`rest_key` now returns the actual palm for nonzero grip offsets (weapon root + rotated grip offset).
The original sword draw/sheathe routes explicitly request `legacy_root=True` to preserve their approved
authored motion. All 32 sword weapon/body/feet tracks still match the original baseline; a targeted probe
checks the actual rest palm for every fixture/grip. New class routes use the corrected default.

First stance drafts are not install-ready. The spear hit the two-failed-correction gate: persistent
forearm clearance -0.06118 stud, worsened wrist deviation about 60–61 degrees; first holster bakes
also have large arm steps. All class key edits are frozen pending the owner's direction; only in-flight
bakes, measurements and draft previews finish. No class clips or holster content are promoted to the task
integration branch. Draft work stays in isolated class worktrees. Keep previous production fixtures.

### Mixed-grip holster limitation discovered at the stop gate

The Blender builder uses global default-grip rest binding; custom staffTWO holster clips lack the hand overrides
that compensate in two-hand carries. Archived authored/baked axes depart55.0001degrees only in EQUIP/UNEQUIP.
This mechanism is not yet corrected; owner direction is required before further work. See FIXTURE_HANDOFF
section6 and the isolated staff history. All32 sword authored motion tracks remain preserved.

### Per-clip binding correction for resumed staff pass

Custom holster_clip routes now carry grip-specific binding metadata: the builder keys the actual weapon root
and right-wrist target for that grip. carry(...,bind_grip=True,weapon_grip=...) opts into the same shared factor.
Use it for nonzero-offset ONE carries; frozen staff carries without it displaced palms0.664–0.677stud.
Holster keys use Roblox part centers; original sword fallback routes explicitly retain legacy_joint/legacy_bind
coordinates. Mixed actions pin legacy right-control channels against action-switch leakage.
All32 sword exports remain numerically identical to pre-repair. Corrected staff custom holster axes agree within
0.000104degree; caster carry palm error0.00000131stud. Remaining frozen holster palm errors up to0.178ONE/0.351TWO
require pose correction; exact control binding alone does not certify reach/clearance. Full evidence in
fixture_mixed_grip_validation.json. No runtime System change or production asset install.

## Opt-in lifecycle arm continuity (2026-10-12)

Class lifecycle clips may set `arm_continuity=True`; combat_rig export passes `--arm-continuity` to mocap_retarget, which uses actual local UpperArm/LowerArm/Hand quaternion transitions. The selected candidates are retained rather than re-filtering swivel angles across decomposition branches. A feasible candidate graph enforces a 25-degree edge bound; disconnected graphs report the minimum peak and export a diagnostic fallback, not an accepted pose.

The default solver path remains unchanged: all 32 sword re-exports match the inherited 19 exact / 13 within 0.000001 baseline. This mode is used for lifecycle clips only; loop seam behavior has not been validated. It fixes continuity, not unreachable targets, wrist conflicts or collisions. See arm_continuity_validation.json and REFINEMENT_HANDOFF.md.


## Exact attack joins — 2026-10-13
New attack clips may opt into `exact_join=True`. The exporter samples the final baked predecessor at
chain_from authored time / ATTACK_SPEED, or committed idle frame zero for idle endpoints. Retargeting applies
full local-pose constraints before serialization and preserves source/outgoing transition keys instead of the
ordinary Catmull-Rom resampling. Default False leaves accepted sword and stance export behavior unchanged.
Use the actual baked playback transition when measuring joins, not an authored source-frame index. Exact joins
do not guarantee neighboring joint steps, palm contact, head clearance or valid choreography; measure those separately.
Initial generic proof: build/attack_join_diag/exact_join_proof.json (six joins <=1e-6 matrix component,
0.0000597 degree normalized rotation, zero translation); default_path_probe.json proves representative SWEEP_L1
G.build byte-equivalence. Original three attack drafts still fail physical bars; no production attack promoted.

### Wrist feasibility and hard DP anchors — 2026-10-14
In joint_continuity mode, actual shoulder-to-wrist bounds are checked before candidate selection. A palm within
1.82 studs is insufficient if the wrist target is unreachable for its hand orientation. Unreachable candidates
are rejected rather than clamped; an empty frame reports side/time-index and attempted reach bounds.
Supplied anchors become literal validated FK states in the same25-degree transition graph. A disconnected
anchored graph raises instead of exporting a large adjacent step. Existing unanchored diagnostic fallback and
defaultFalse behavior remain unchanged. Inherited committed-idle authored-palm residual.0486117 is reported
separately, not claimed zero. Proof is in exact_join_validation.json; physical attack acceptance remains pending.

## Opt-in supporting-hand grip planning — 2026-10-14
New two-hand clips may declare support_grip={min,max,preferred?}, with physical weapon-local shaft-Y bounds,
plus arm_continuity=True. The exporter copies per-frame hands metadata into LeftGrip={origin,axis,min,max,preferred};
origin/axis describe the hilt line and preferred defaults to the authored supporting-hand seat. All values must be
finite, axis unit-length and preferred inside bounds. Full supporting-hand contact is required; partial/missing
metadata and use without strict joint continuity are errors. No weapon-class exceptions are part of this tool.

The Right arm is solved first. The supporting-hand interval follows its actual FK weapon transform; Left seat,
elbow swivel and hand roll are then selected together through the strict temporal graph. Contact targets stay
on the physical line; selected seats/targets are reported in arm sidecars and diagnostics. Supplied anchors remain
literal FK poses. Existing anchor shaft/target residuals are reported explicitly, not silently corrected.

joint_step_limit is optional and defaults to25 degrees per source frame; a smaller limit may provide playback
retiming margin. Candidate sampling/pruning is finite and deterministic. Failure certifies only the retained
graph, not physical impossibility. No anchored fallback exports an invalid path. Actual baked playback still
needs contact, anatomy, clearance, edge-plane and retimed continuity checks.

Absent support_grip/LeftGrip metadata preserves the old path. Initial generic proof shows exact default
poses/report/arms JSON equivalence for representative committed SwordL1 and reviewed HeavyIdle inputs;
synthetic contact/bounds/anchor/input-preservation checks pass. Full L1 demonstration remains in progress:
final refined retained coupled graph still fails at29.067886deg, so no new actual clip or visual acceptance exists.

Repeat the focused mechanism/default checks with python tools/test_arm_model.py --baseline 8af734c.
Without --baseline the same contact/bounds/anchor checks run without needing historical Git objects.
Stable proof and the remaining class contact-state diagnosis are in support_grip_validation.json.

Anchored non-support continuity failures also attach ValueError.joint_diagnostic with the retained minimax
path, first disconnect, bottleneck, joint steps and actual FK states. This failure-only evidence preserves the
original exception text and successful/default output. It does not export a failing pose or relax the bound.


## Join easing (2026-10-15)

`c["ease_joins"] = K` (with `exact_join`) blends the K solved frames next to a pinned start/end join into the
baked pose (smoothstep), instead of snapping the last frame onto it (25-35 deg arm pops). Default 0: existing clips
unchanged. Recovery keys should also carry the BAKED idle hand's roll (`attack_idle_endpoint`), or the arms unwind
half a turn in the last frames.
