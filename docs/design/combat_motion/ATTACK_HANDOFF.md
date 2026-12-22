# Attack handoff: greatsword, spear and staff attacks + the charged heavy (2026-10-13)

From Claude to Codex. The stances for all three weapons are seated and owner-reviewed; this hands over the ATTACKS.
Read this whole file, then `FIXTURE_HANDOFF.md` §3 (the rules the owner taught on the sword), §4 (rig vocabulary) and
§8 (pitfalls), then the frame study of the class you are on (sections named below). Do not read other docs whole.

## 0. Ground rules (owner, non-negotiable)

- **No push, no PR, no merge to main, no place publish** without the owner saying so in the conversation.
- **Do not change the seated stances** (idle / walk / run / sprint / lock-on / equip / unequip) unless an attack cannot
  start or end on them; then say so and ask. The owner accepted them in Studio after many passes.
- **Seamless chaining** (the rule the sword was built on): every attack clip STARTS on the exact pose it is entered from
  and ENDS on the exact pose it hands back to. A chain link starts on its predecessor's frame at the combo transition
  time (`chain_from = (prev, t)` + `chain_start(prev_fn, t)`), the last link and every single attack end on the stance
  idle (`anchor` "end" -> the idle's first frame), a looping chain returns into its loop link. No snaps, no pops: joint
  step <= 25 deg/frame, weapon turn <= 45 deg/frame.
- **Attack counts match the sword** (`Content/Weapons/Sword.luau`, `tools/rig_clips/sword.py`):
  - ONE-handed grip: **4 lights** L1 -> L2 -> L3 -> L4, then a loop link **L1R** (L4's end -> L1R -> L2 ...),
    **2 heavies** H1 -> H2, **jump light JL**, **jump heavy JH**, **running jump JS** (AIR_RUN, keeps momentum).
  - TWO-handed grip: **3 lights** L1 -> L2 -> L3 (L3 ends on the idle), **2 heavies** H1 -> H2, **JL**, **JH**, **JS**.
  - PLUS, new for every weapon and grip: **one charged heavy HC** (section 3). The staff's caster grip casts instead
    (section 2.3).
- **Media for the owner**: label each weapon, send actual inline images / GIFs (one per change; a contact sheet when
  comparing). Never paths or MP4 placeholders.
- Implement -> cheap checks -> owner Studio test -> targeted iteration (AGENTS.md "Rapid iteration"). Do not run
  exhaustive validation the owner is about to do by eye.
- Before finishing: WORKLOG entry, STATUS, `python tools/gen_index.py`, StyLua, `./tests/run.sh` (or the two commands
  in it), and the leftover-cleanup list (AGENTS.md).

## 1. What is seated (build on it; numbers are in the class modules)

| Weapon (content id) | Grips -> stance ids | Seat (character space: x right, y up, -z forward) | Module |
|---|---|---|---|
| Greatsword `FIXTURE_HEAVY` 8.2 studs, guard 1.0 wide | TWO (default) `FIXTURE_TWOHAND_HEAVY` (prefix `HEAVY`), ONE `FIXTURE_ONEHAND_HEAVY` (`HEAVY1H`) | 2H: ANGLED shoulder rest (owner's choice: both hands on): hands centred (0.3, 1.65, -1.2), blade up ~58 deg toward the right shoulder, off hand just under the main (`LEFT = -0.15`, NOT the grip table's -0.75: out of reach); chest turned -20 idle / -12 moving. 1H: blade straight back over the right shoulder, edge down on it (1.05, 1.75, -1.25) | `tools/rig_clips/greatsword.py` |
| Spear `FIXTURE_THRUST` 11 studs | TWO `FIXTURE_POLEARM` (`POLEARM`), ONE `FIXTURE_ONEHAND_POLEARM` (`POLEARM1H`) | 2H low guard: rear (right) hand at elbow height (1.2, 0.95, -0.85), shaft ~40 deg up, tip forward-left, front hand 1.0 up the shaft. 1H: right hand by the hip, tip ahead and LOW (-20 deg: the grip's own tilt; level made the wrist flip). Same hand roll in both grips | `tools/rig_clips/spear.py` |
| Staff `FIXTURE_CAST` 7.5 studs | ONE caster `FIXTURE_CASTER` (`CASTER`), TWO melee `FIXTURE_CASTER_MELEE` (`CASTMELEE`) | Codex's stance draft (upright staff at the side / two-handed melee); owner has not objected | `tools/rig_clips/staff.py` |

Runtime facts you must respect:
- **H = dissolve** (§7.10 `Holster.Style = "DISSOLVE"`, every weapon incl. the sword). No sheathe clips; Equip/Unequip
  are `core.dissolve_clip`. Attacks refuse while sheathed; a press draws first (client sequencing, unchanged).
- **One-handed carries use mask `carry_main`** (chest + weapon arm only) so the free arm swings with the gait. Attack
  clips stay mask `full`.
- **The off hand on two-handed clips**: `core.two_hands(track, grip, left_offsets=[...])`; when the off hand lets go
  or re-grips mid-clip, set per-frame `LeftWeight` in `c["hands"]` (0..1) and blend `Left` toward the rest palm, as
  `core.dissolve_clip` does; without it `arm_model` wrings the free wrist around a grip it is not holding.
- **Leg twist is removed at export** (`mocap_retarget.untwist_legs`). If you see a thigh yaw > 30 deg vs the pelvis
  in a baked clip, something bypassed it.
- **A stop / pivot keeps the weapon carry** (CharacterAnimator gives the transition's share to the idle carry), and the
  gait pelvis is level (`stride_warp(level=True)`), so carries no longer lean. Do not put torso roll in carries.
- **Spear grip rotation** stays `(-40, 0, 0)` (an experiment with +40 was reverted). Existing `THRUST_*` attack clips
  were made before the new guard and will not chain from it: re-author them, do not patch.

## 2. The attack sets to author (names follow the sword: `STANCE_ATK_<KEY>_<ID>`, ids in the weapon file)

All ground lights / heavies, chain links and timings come from the class frame study; jump attacks from its movement
section. Keep the moveset data shape exactly as `Sword.luau` (Presentation / Timeline / StaminaCost / Damage / Delivery
/ Movement / Next / Combo / Cancels / Impact; `Entry.GROUND / AIR / AIR_RUN`). The shared moveset `MOVESET` local in
`Greatsword.luau` and `Spear.luau` is temporary: give each grip its own moveset as you author it.

### 2.1 Greatsword (`GREATSWORD_FRAME_STUDY.md` §2 lights, §3 heavies, §4 movement, §5 weight, "WHAT MAKES IT READ")
- TWO (`HEAVY_*`): L1-L3 (study's R1 x4 -> keep 3 per the 2H count; drop the weakest link, say which), H1 -> H2,
  JL / JH (study §4 jump light / heavy: cocked behind the head, slam on landing), JS (running light: overhead slam into
  a very long lunge, keeps momentum), **HC** (section 3).
- ONE (`HEAVY1H_*`): L1-L4 + L1R, H1 -> H2, JL, JH, JS, HC. The study's 1H set (0:21, §"One-handed set") is low
  horizontal sweeps out of wide lunges.
- Every swing starts from / returns to the SHOULDER REST: the blade comes off the shoulder (it does not teleport to a
  guard). Deliberate startup, committed recovery: greatsword is not the sword slowed down.

### 2.2 Spear (`SPEAR_FRAME_STUDY.md` §2 thrust chain, §4 heavy AND charge, §5 movement, §6 identity)
- TWO (`THRUST_*`): L1-L3 thrusts (the shaft slides through the front hand: `left_slide` / `left_offsets` per frame),
  H1 -> H2, JL (downward-forward thrust), JH (vertical plunge), JS (running light: big step lunge), **HC** = the study's
  "Charge 1" (§4, 20:25) — measured, use it.
- ONE (`THRUST1H_*` or similar; add a stance key to `grip_table.STANCE_GRIP` if you add a prefix): L1-L4 + L1R, H1-H2,
  JL, JH, JS, HC. Study §2 "1H light, for comparison".
- Delivery stays `THRUST` (narrow, long); reach from the legs and torso, not a stretched arm (reach <= 1.82 studs).

### 2.3 Staff (`STAFF_FRAME_STUDY.md`: melee chains §"R1 chain" 1H and 2H, jump attacks; NO casting in the source)
- Melee grip TWO (`CASTMELEE`): L1-L3, H1-H2, JL, JH, JS, HC (overhead slams; study key poses).
- Caster grip ONE (`CASTER`): the existing `CAST_*` attacks are PROJECTILE delivery. Keep the counts: LIGHT = a quick
  cast chain of 4 + loop link (or ask the owner if a 4-cast chain reads wrong), HEAVY = 2 heavier casts, jump casts,
  and HC = a charged cast (bigger projectile). The cast poses are provisional (study "Caster grip: provisional") —
  show the owner the cast pose before keying the chain.

## 3. The charged heavy (owner 2026-10-13) — spec amendment FIRST

Hold HEAVY to charge, release to strike; more damage, more stagger, **more stamina**. Elden Ring's spear "Charge 1"
(SPEAR_FRAME_STUDY §4) is the timing model: the heavy's wind-up pauses at its chamber and holds while charging.

Write **§7.11 "Charged heavy attacks"** in `docs/PROTOTYPE_BUILD_SPEC.md` and add its row to the §7 index in the
same change (AGENTS.md: two branches once claimed the same number). Proposed design (owner to approve the amendment):

- **Content**: a heavy attack may declare
  `Charge = { HoldAt = <s into Startup where the wind-up pauses>, MinSeconds, MaxSeconds, Into = "<charged attack id>" }`.
  The charged attack is a normal attack entry (its own clip, Timeline, Damage, Delivery, Impact) with a larger
  `StaminaCost` (guide: ~1.5x the heavy's; e.g. greatsword heavy 36 -> charged 54) and damage / stagger above the heavy.
  Validated by `Schema` (Into exists, HoldAt < Startup, Min <= Max).
- **Input / net (server-authoritative timing)**: the press sends `Combat_RequestAttack { Input = "HEAVY" }` as now; the
  RELEASE sends a release notice for that RequestId. Prefer extending `Combat_RequestAttack` with
  `Input = "RELEASE"` (+ the held attack's RequestId) over a new remote; whichever you choose, update the §4 remote table
  in the same change (hard rule 2). The server measures the hold on ITS clock: released before `MinSeconds` -> the
  normal heavy continues; at or after -> it switches to `Into` from the hold pose; no release by `MaxSeconds` -> it
  releases charged automatically. The client never sends a duration.
- **CombatCore**: a `CHARGING` phase between Startup and Active (pure, tested): stamina for the charged version is
  taken at the switch (refuse -> the normal heavy continues). Cancels during the hold follow the heavy's Cancels.
- **Free camera**: `HeavyFreeCameraMode = "CLICK"` fires heavy on release today. A held right button in the free
  camera must become a charge (hold past `HeavyClickMaxSeconds` without moving the mouse more than
  `HeavyClickMaxPixels`); a drag is still a camera drag. Put the rule in GameConfig, not code.
- **Animation**: the heavy clip's chamber pose at `HoldAt` loops (a small tremble / breath, CHARGE slot or a looping
  section), and the charged clip STARTS on that exact pose (seamless rule). Add a subtle charge cue hook (VFX hook
  name only; WeaponFX already has a lightning charge you can reuse).
- Tests: the hold / release / auto-release / stamina-refusal cases in the suite.

## 4. How each clip is built and checked (tools)

- Author keys in the class module with the `combat_rig` vocabulary (`weapon_track` keys, `pose()`, `feet_track` /
  STEPS, `two_hands`, `chain_start`, `strike` segments, `locked` strike frames). Copy the sword's structure
  (`tools/rig_clips/sword.py` L1-L4, L1R, H1-H2, JL/JH/JS) — that is the template the owner accepted.
- Build/export per class: `python tools/combat_rig.py build --weapon FIXTURE_HEAVY --work <dir>` then
  `export --weapon ... --work <dir> [--only A,B] [--install]`. Always build before export. Install only when ready
  for the owner.
- Checks (cheap; run per changed clip):
  - `python tools/rig_diag.py arms|blade|choppy|hilt CLIP --weapon W --grip G` — shoulder elevation <= 95 (brief
    exceptions), joint step <= 25, weapon turn <= 45, blade stutters 0.
  - `rig_diag` clearance CIRCUMSCRIBES block parts (a 1.0-wide guard reads as a 0.5 ball): it over-reports. For real
    clearance sample the part BOXES (Claude used a scratch `exact.py` doing exactly `rig_diag.geometry_samples` with
    a box grid and radius 0) and check the HEAD against the true 1x1x1 head box (the rig's head primitive is smaller:
    that is how a blade "cleared" the head while the owner saw it inside).
  - Reach: the left (off) hand on 2H clips must actually arrive at its hilt point (`grip_fk.grip_point(fr,"Left")` vs
    `root + R @ (0, left, 0)`); when it is short by > 0.05 the hand floats beside the handle (owner saw this).
  - Leg twist: thigh yaw vs pelvis < 30 deg.
- Previews: `python tools/preview_render.py CLIP --weapon W --grip G --times ... --out x.png` (front/side/top/persp);
  `preview_motion.py` for GIFs. Label the weapon.

## 5. Pitfalls paid for this session (do not repeat)

- Hand-picked weapon rolls make the forearm twist 150+ deg: when a hand flips, try the hold that follows the grip's own
  tilt (move the HAND, e.g. bend the elbow) before changing the grip rotation.
- A chest turn to help the off hand reach reads as a LEAN while moving: keep moving carries within ~5-12 deg; in
  attacks the torso turns with the swing, then comes back.
- Free-arm swings on short cycles whip (> 25 deg/frame): scale swing with cycle length.
- `gen_player_anims.py` (the old generator) can hang for an hour; you do not need it for rig clips (the game finds
  clips by name). Check stance names with `grip_table.check_clip_names`.
- Studio test players load user id 1's avatar (no real id); AvatarStandard keeps the player's own head.

## 6. Order and delivery

1. §7.11 amendment text -> owner approval.
2. Per class, in order greatsword -> spear -> staff: 2H lights -> 2H heavies -> 1H lights -> 1H heavies -> jump set ->
   charged heavy runtime + clips. One owner check per step (labelled media), Studio after each class.
3. Moveset data, Schema validation, tests, WORKLOG / STATUS / index per step.


## 7. Current attack gate — 2026-10-14
Greatsword TWO L1-L3 remain unaccepted and uninstalled. After the two-correction stop, the owner explicitly renewed
orchestration and route attempts. L1-only route3 aligned its entry with actual reviewed idle FK and reduced the
strict minimum from36.017491 to25.815099deg/frame, still above25. Archive06 preserves that failed export; no XML or
new baked preview exists. Focused diagnosis locates the remaining limit on exit56→57, where the elbow snaps from
25.814826deg to straight. Route4 exported L1 with strict guards but FAILED actual quality:30Hz armstep25.244104deg,
shoulder elevation112.165deg and Left shoulder twist120.285deg, Handle/UpperTorso intersection−1.050795stud, and new deeper RightLowerArm
intersections at0.0624805s (Guard−.470104, Blade−.255567stud). Two renewed corrections failed: STOP for owner direction,
earlier failures retained. Latest actual FAILED L1 media: previews/motion/greatsword_2h_L1_route04.gif/.mp4,
_slow2x.mp4 and_contact.png. Archive07 preserves exact evidence. L2/L3 and production attacks remain untouched.
Opt-in exact_join and wrist/anchor guards are built and default-preservation proofs retained in
exact_join_validation.json. Reviewed stances remain unchanged. Progressive charge §7.11 direction approved,
runtime unimplemented; all later attack steps pending. Do not resume from the older binary-charge proposal.

### Route5 renewed owner direction — 2026-10-14
Owner explicitly approved another route after archive07. L1-only route5 is active; prior failures remain counted.
Owner also rejected the visible paddle-like blade motion despite the old edge-first check passing. Actual Blade
geometry has broad faceXY and thicknessZ, cutting edges±X. Check the visible cutting plane throughout downstroke
and follow-through, not only thresholded fast Active samples. Aim near5deg alignment during the fast cut; existing
mean30/max45 checker thresholds alone do not establish owner acceptance. Preserve reviewed stances and content.

Focused archive07 review found source0.4/baked0.374883s motion78.34deg off cutting edge (97.94% face-normal),
excluded just before the measured Active window. Fast-stroke frames still11–23deg off edge with solver roll+15deg.
This explains the visible paddle motion; no axis-convention90deg correction is warranted.

Route5 source geometry finally cleared UpperTorso by+.085353stud, with legal wrist targets and maxweaponturn38.195deg;
strict export nevertheless rejected Right graph at36.223607deg. Archive08 retains source and failedpreflights.
Exact consumed-flags diagnosis: load8→9 (source.266667→.3s), LowerArm34.106/Hand36.224deg; first hardgraph break6→7.
Route6 now spreads the76.39deg cutting-plane entry over more wind-up frames and removes the palmZ reversal,
preserving the cleared strike/hold/recovery. Current renewed window has one failed export; no new actual media yet.

Route6 worker stopped on a usage-limit failure during source correction. Partial source is preserved but final
checks/build/export are unverified; do not restart worker without explicit owner confirmation of availability
(resume skill). No new actual GIF/MP4 exists after archive07. Archive08 preserves failed route5; never relabel old media.

### Current stop after route6 — 2026-10-14
Owner confirmed usage reset; route6 resumed. Narrow load correction changed only weapon7–11, keeping body/feet/
fixed/offhand offsets and weapon0–6/13+ unchanged. Source torso+.085353, inherited-only head−.001505, weaponturn31.514794deg.
The single strict export passed Right continuity but rejected Left continuity at33.540917deg versus25.
Second failed correction in current renewed window: STOP for owner direction, no automatic route7. Archive09
records exact source/build/log/scope/protection evidence. No new XML/GIF/MP4 exists; source cutting-plane fixes
remain unaccepted in actual motion. Reviewed stances unchanged; nothing installed. Keep earlier archives/media
until replacement passes Studio/tests. Next route must solve Left loading continuity without losing blade-plane/clearance gains.

### Route7 owner renewal — 2026-10-14
Owner explicitly authorized continuing after route6. Focused Left graph diagnosis reproduced33.540917deg,
peak15→16, with hilt-seat jumps−.365374→−.652369→−.9 at15/16/17 and first25deg disconnect6→7.
Route7 changes only supporting-hand seat progression: start earlier and distribute over more wind-up frames,
replace the concentrated14–16 seat patch; preserve passed Right weapon/body/feet/cutting-plane data.
No new actual clip yet; earlier failures remain retained.

### Current stop after route8 — 2026-10-14
Owner renewed Left-only correction after route6. Route7 reachable slide failedLeft38.564664deg (archive10).
Focused exact replay found early6–7 elbow/reach jump and near-straight14/17; route8 analytic seat conditioning
improved strictLeftminimum to32.508080deg but still fails25 (archive11). Rightgraph completed both attempts;
weapon/body/feet/flags and reviewed stances preserved. No final XML, new actual media or installation.
STOP after two failed corrections in this renewed window, source frozen pending owner direction.
Possible next approach: generic opt-in coupled supporting-hand hilt-seat/arm-pose selection; proposal only.
Keep archives03–11 and earlier media until accepted Studio/tests replacement; do not substitute older GIFs.

### Owner override and coupled tool direction — 2026-10-14
Owner explicitly approved tool-level supporting-hand grip/arm planning and waived repeated two-failure approval
pauses in this conversation: Just keep going. Continue routine corrections autonomously; retain failure evidence.
This does not waive Studio/media verdicts, usage-failure availability confirmation, protected reviewed stances,
System/spec boundaries, or the no push/PR/merge/publish restrictions. Do not edit global skills based on this.
Generic opt-in tool foundation active: choose actual supporting-hand position within a physical hilt interval
together with arm pose over time; preserve literal joins and strict mechanical/contact/continuity constraints.
Absent metadata must preserve default exports. Class source remains frozen until the generic path is proven.

Coupled tool foundation is now frozen and proven: support_grip={min,max,preferred?} plus arm_continuity=True,
optional joint_step_limit (default25). See RIG_PIPELINE and support_grip_validation.json; repeat targeted probes
with tools/test_arm_model.py --baseline 8af734c. Old L1 early-load failure is resolved in the finite graph;
contact16→17 still fails29.067886deg. Class author should adjust that marginal contact pose using the actual
selected wrist/seat/shoulder states, then export. No new actual clip exists; keep iterating under owner override.
