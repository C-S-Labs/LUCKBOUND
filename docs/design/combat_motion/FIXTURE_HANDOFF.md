# Fixture handoff: author the greatsword, spear and staff the way the sword was done

**For:** the next animation agent (Codex or Claude). **From:** Claude, 2026-10-10, after ~a week of owner-reviewed
passes on the sword fixture and the base movement. **Branch:** `claude/luckbound-combat-weapon-foundation-b80071`
(local; head at the commit that adds this file). **Tests:** 1,555 passing.

The owner considers the **sword fixture (FIXTURE_SWEEP, one- and two-handed) and the base movement done** for this
first pass. This document is everything needed to produce the other fixtures to the same standard with the same
system. Read it top to bottom once; then work the per-class checklist (section 7) in order.

---

## 0. Ground rules (non-negotiable)

1. Follow `AGENTS.md` (read `INDEX.md` first; WORKLOG top entry; STATUS). Never create `_v2` / `_new` copies; fix in place.
2. **Never push, open a PR, merge `main` or publish the Roblox place without the owner's explicit permission.** Commit
   locally only. `git add` new files explicitly.
3. Every Blender job goes through `tools/run_blender.py` (exit 78 = script error; see `docs/TOOLCHAIN_ACCESS.md` §3.1).
4. **Every animation pass ships motion previews** (MP4 + GIF via `tools/preview_motion.py`, plus a `_slow2x` MP4 when
   timing matters) and is **archived** with the owner's verdict (section 6). The owner reviews on a phone: send MP4s.
5. Content is data (`AGENTS.md` prime directive): weapons, stances and attacks are edited in `src/shared/Content/`
   only. If a weapon seems to need a System change, stop and say so.
6. Work iteratively with the owner: implement -> cheap checks -> previews -> owner Studio test -> targeted fix. Do not
   run large validation campaigns the owner is about to do by hand (`AGENTS.md`, "Rapid iteration").
7. After every pass: `stylua src tests` (twice), `python tests/build_suite.py && luau tests/generated_suite.luau`,
   `python tools/gen_index.py`, WORKLOG entry, STATUS line, and recommend leftover cleanup.

---

## 1. What exists (the backbone you build on)

### 1.1 Runtime (done; do not redesign)

| Piece | Where | What it gives you |
|---|---|---|
| Weapon data | `src/shared/Content/Weapons/<Weapon>.luau` | one file per weapon: model, grip(s), stance id, moveset(s), holster |
| Stances | `src/shared/Content/Animations/Stances/Fixtures.luau` | `carry(prefix, sheathes)`: slots Idle, Walk, Run, Sprint, LockOn, Equip (draw), Unequip (sheathe, only when `sheathes`) |
| Attack lifecycle | `Core/CombatCore.luau` | Timeline phases, chains (`Next`, `Combo`), buffer, cancels, entry by mode |
| Entry modes | `Moveset.Entry` | `GROUND`, `AIR` (jump attack), `AIR_RUN` (running jump; falls back to AIR per input) |
| Movement policy | attack `Movement` | `SpeedMultiplier`, `Face`, authored `Step*` (lunge), `KeepMomentum` (air attacks hold take-off velocity) |
| Animation layering | `client/Controllers/CharacterAnimator.luau` | base gait (Movement priority) < transitions < stance carry (Action, upper body) < attack (Action3, full body) |
| Carry phase lock | CharacterAnimator + `Content/Animations/GaitContacts.luau` | a carry's phase 0 lands on the gait's LEFT-foot strike (`CarryPhaseOffset` per slot, default 0) |
| Sheathing | `EquipmentSystem.setSheathed`, `Weapon.Holster` | H toggles; holster seat + swap timings are weapon data |
| Head | clips + neck counter-lean | the head stays level and forward (owner); turns only toward a lock-on target |
| Base movement | `docs/design/locomotion/LOCOMOTION_V3.md` | motion-capture unarmed gait, starts / stops / pivot plant / air dashes / jumps; speeds expedition run 10 sprint 17, hub 13 / 24 |

### 1.2 Authoring tools

| Tool | Role |
|---|---|
| `tools/combat_rig.py` | **the weapon animation source**: keys in character space for every sword clip; `build` / `export --only=... --install` |
| `tools/combat_rig_blender.py` | builds the Blender control rig + actions; dumps bone matrices on export |
| `tools/mocap_retarget.py` + `tools/arm_model.py` | rig dump -> R15 clip; the arm model re-chooses the arms anatomically (elbow swivel, pronation, hand roll), smooths them (`SMOOTH_SIGMA_FRAMES`) and penalises shoulder elevation above 95 deg (`ELEV_SOFT/ELEV_MAX`) |
| `tools/clip_check.py` | per-clip report: clearance, forearm, floor, edge-lead, idle match, measured sweep azimuths, wrist / twist limits |
| `tools/rig_diag.py` | per-frame: `arms` (elevation, pronation, wrist, joint steps), `blade` (turn per frame, clearance incl. hilt), `choppy`, `hilt` |
| `tools/preview_motion.py` / `tools/preview_render.py` | MP4/GIF and still sheets (`--weapon NONE` for unarmed) |
| `tools/mocap_locomotion.py` | the unarmed movement set from motion capture (you should not need to touch it) |
| `tools/gen_player_anims.py` | generator for non-rig clips + `GroundSpeeds.luau` / `GaitContacts.luau` (slow, ~10 min; it also rewrites unrelated generated stance clips: revert those with `git checkout` before committing) |

`assets/source/animation/rig_clips.json` lists clips the rig / mocap tools own; the generator leaves them alone.

### 1.3 Clips and videos to study before you start

- **Sword one hand, final:** `assets/rbxm/animations/STANCE_ONEHAND_*.rbxmx`, `STANCE_ATK_SWEEP_*.rbxmx`
  (L1 L2 L3 L4 L1R H1 H2 JL JH JS).
- **Sword two hands, final:** `STANCE_SWORD2H_*.rbxmx`, `STANCE_ATK_SWEEP2H_*.rbxmx` (L1 L2 L3 H1 H2 JL JH JS).
- **Every pass with its verdict:** `docs/design/combat_motion/history/SWORD_ONEHAND.md`, `SWORD_TWOHAND.md`; clips and
  MP4s per pass in `assets/source/animation/history/sword_onehand/<NN>_<slug>/` and `sword_twohand/`.
- **Motion previews** (`docs/design/combat_motion/previews/motion/`): `sword_chain_1h`, `sword_chain_2h`,
  `sword_heavy_chains`, `sword_fix_heavies`, `sword_air_sheathe_onehand/twohand`, `sword_round2_onehand/twohand`,
  `sword_draw_onehand/twohand_slow2x`, `sword_walk_to_run_slow2x`, `loco_v2_expedition`, `air_dash_and_stop`.

---

## 2. References (Elden Ring frame studies)

| Class | Study (measured, frame by frame) | Source video |
|---|---|---|
| Base movement (done) | `docs/design/locomotion/ELDEN_RING_LOCOMOTION_STUDY.md` | youtube.com/watch?v=PVVQSZ6Lk44 |
| Straight sword (done) | `docs/design/combat_motion/SWORD_FRAME_STUDY.md` | youtube.com/watch?v=1WO0ynl4EpI |
| Greatsword | `docs/design/combat_motion/GREATSWORD_FRAME_STUDY.md` | youtube.com/watch?v=V6O_sMDWxDQ |
| Spear | `docs/design/combat_motion/SPEAR_FRAME_STUDY.md` | youtube.com/watch?v=aIDj9VnsEJs |
| Staff | `docs/design/combat_motion/STAFF_FRAME_STUDY.md` | youtube.com/watch?v=MKyQBJ4xd5A |

**Gaps:** the staff video shows only the staff's MELEE set (no spell casting); its cast section is a labelled
placeholder until the owner supplies the "Elden Ring Sorceries Animations" reference. The spear video's standard
spear chain is all thrusts (the sweep reference is from the cross-headed spear in the same video).

### 2.1 Owner decision before keying: weapon length

All three fixtures are ~1.5-2x longer relative to the body than the references; at reference angles their tips go
several studs into the floor (the sword hit the same problem; rule 13 accepted slight clipping). Ask the owner
first: shorten the fixture (content data) or keep the length and flatten / choke the poses.

| Fixture | In game | Reference proportion on our ~5-stud R15 |
|---|---|---|
| Greatsword | 8.2 studs | ~4.5-5.5 studs (ER ~0.9-1.0 H) |
| Spear | 11 studs | ~7.5 studs (ER ~1.5 H) |
| Staff | 7.5 studs | ~4-4.5 studs (ER ~0.8 H) |

Older design specs still worth reading for intent (they predate the rig; their poses were solver-made and rejected):
`SWORD_GREATSWORD.md`, `SPEAR_STAFF.md`, `TIMING_TRANSITIONS_FEEL.md`, `GREATSWORD_AUTHORING_NOTES.md` (owner notes
at the end), `SPEAR_AUTHORING_NOTES.md`, `STAFF_AUTHORING_NOTES.md`. **Where they disagree with the frame studies or
the rules below, the studies and rules win.**

---

## 3. The rules the owner taught on the sword (apply to every class)

From `history/SWORD_ONEHAND.md` ("Rules learned"), condensed, plus later passes:

1. Keyframe on the control rig; never solve motion offline.
2. **Power, not fencing**: strikes are deep lunges (front knee bent, rear leg near straight, pelvis dropped, torso
   pitched over the front knee), the weapon arm at full extension at contact, the off arm flung back for balance.
3. The edge leads every cut; the wrist turns the blade with the cut; the hilt never leaves the hand; no wrist flips.
4. The damage window is the fastest part of the swing (trapezoid speed: snap up, full speed through contact, bleed off).
5. A cut finishes, THEN the arm retracts (or the next attack's wind-up is the retraction).
6. Loaded wind-ups: the weapon goes well back before a downward cut; downward cuts travel near-vertical.
7. Loose but ready at rest: feet apart and staggered, weapon low and away from the body, near-upright torso.
8. Wide arcs; sweep at chest height, not shoulder height (no clavicle).
9. The off arm carries momentum (counter-swing with overshoot), never a stiff hand.
10. Elden Ring frame-data timing, then slightly snappy; control returns before the clip ends (the clip blends out).
11. Walking arms swing, phase-locked to the legs.
12. Chain transitions stay clean.
13. Weapon length stays; slight tip-floor clipping is acceptable.
14. **Chains flow: each attack ENDS where the next BEGINS; the weapon never crosses the body except while cutting.** A
    crossfade blends joint angles, not the weapon's path.
15. **No shoulder hikes**: upper-arm elevation (torso-relative) <= ~95 deg except briefly at a wind-up peak; never jerk an
    arm 30+ deg per frame.
16. **Carries share one weapon direction family** (pass 18): idle, walk and run must hold the weapon pointing the same
    general way, or the walk-to-run blend sweeps it through the body. Check every carry with `rig_diag.py blade`.
17. **Measure clearance on every frame of carries, draws and sheathes, not only attacks** (passes 16-17). A
    near-opposite orientation change (e.g. sheath -> guard) must be keyed as an arc that swings the weapon OUTSIDE and
    away from the body, with the roll pinned along the arc (searched, see `draw_clip`).
18. **Hilt clearance**: the pommel and grip go into the torso first in two-handed guards; keep the hands far enough
    out (`rig_diag.py hilt` >= 0 for every carry) with both shoulder-to-hand reaches <= ~1.82 studs.
19. **The head stays level and forward** (owner); carries and attacks must not tilt it (the pose helper's head
    counter-rotation keeps it on target).
20. Jump attacks start airborne (legs tucked, `air_feet`), land ON the strike (a default jump lasts ~0.5 s), crouch on
    impact, no step; data `Movement = { SpeedMultiplier = 0.5, Face = true, KeepMomentum = true }`.
21. Heavies and jump attacks cost more stamina than lights; heavy chains (H1 -> H2) and running jump attacks exist for
    every melee class (stamina differentiation itself waits for server-side stamina).

---

## 4. How a clip is authored (the `combat_rig.py` vocabulary)

Character space: x right, y up, **forward = -z**; yaw + = turn LEFT. Times are authored seconds; attack clips are
baked `ATTACK_SPEED = 1.067` times faster (game data uses baked seconds).

**Weapon keys** (`weapon_track(keys, length)`): `dict(t, grip=(x,y,z), blade=(dir), edge=(dir)|None, seg=..., ...)`
- `grip`: where the hand (grip point) is; `blade`: the weapon's long axis; `edge`: the leading edge direction (None =
  derived; in a `strike` segment it is derived from the tip's travel so the edge leads).
- `seg` (easing of the segment ENDING at this key): `inout` (default), `in`, `out`, `linear`, `strike` (trapezoid;
  `decel` = bleed-off fraction, e.g. 0.35-0.5). A strike key may carry `via=[...]` intermediate path points.
- `free=True`: skip the hold rule (blade 70-125 deg to the forearm, reach <= 1.8 from the shoulder) for that key.
- `exact=True`: the key's edge sign is kept (no nearest-sign flip) — use for keys that must match a seat or a guard.
- `rolled(name, keys)`: attaches the tuned hand roll per key from `assets/source/animation/rig_key_rolls.json`
  (`export --tune` writes it after a free-roll pass).
- `held(keys, body)`: applies the hold rule against the body keys.

**Body keys** (`pose(t, hips, torso, hip_t, lhand, head=None)`): hips / torso = (yaw, pitch, roll) deg (pitch - =
forward lean), `hip_t` = pelvis offset (x, y drop, z), `lhand` = off-hand target; the head defaults to counter the body.

**Feet**: `feet_track(length, step, steps, start)` — `step = (start s, seconds, distance)` must equal the attack's
data `Movement.Step*` (authored seconds; data = authored / 1.067). `steps` = `(foot, t_lift, t_land, (x, z) world,
lift)`. Airborne: `air_feet(length, land_t, start, land, recover)`.

**Two hands**: `sw2_clip(...)` / `two_hands(track, grip)` put the off hand on the hilt from the weapon pose
(`GRIP_TWO`: `left` = off-hand offset along the hilt). Carries: `carry(...)` (one hand) / `carry2h(...)`.

**Chains**: `chain_start(fn, t)` returns the exact weapon / body / feet state of clip `fn` at time `t` to start the
next attack from; set `chain_from=(name, t)` on the clip so the arm model anchors it.

**Sheathe / draw**: `holster_key`, `sheathe_clip`, `draw_clip` (arc keys with searched edges; see pass 17).

**Commands**:
```
python tools/combat_rig.py build                                   # rebuild the .blend from the keys
python tools/combat_rig.py export --only=CLIP,CLIP --install       # bake + install those clips (~17 s each)
python tools/combat_rig.py export --only=... --tune                # free-roll pass: writes rig_key_rolls.json
python tools/clip_check.py assets/rbxm/animations/CLIP.rbxmx --weapon FIXTURE_X --grip ONE|TWO [--two]
python tools/rig_diag.py blade|arms|hilt|choppy CLIP ... --weapon FIXTURE_X --grip ONE|TWO
python tools/preview_motion.py NAME "CLIP_A*2" CLIP_B --weapon FIXTURE_X --grip TWO --title "..." --slow 2
```
**Always `build` before `export` after editing keys** (export reads the .blend; forgetting this re-bakes old keys).

**Data from a baked clip**: `ClipSeconds` = authored length / 1.067; `Timeline` (Startup / Active / Recovery, baked
seconds; total <= ClipSeconds, ends ~85 % into the clip for early control return); `Delivery` SWEEP angles =
`clip_check`'s measured azimuths over the Active window; THRUST = reach / radius / tip; `Combo.TransitionAt` = the
chain point in baked seconds; `Cancels.ROLL.To` <= Timeline total (schema enforces it); `Movement.Step*` from STEPS.
Pinned lifecycle tests in `tests/cases.luau` reference some timings: update them when timings change.

---

## 5. One engineering step first: make the rig tool weapon-generic

`combat_rig.py` is sword-specific in three constants: `BLEND` (`combat_rig_sword.blend`), `SWORD_GRIP`, `SWORD_PARTS`
(and `R_REL`, `GRIP_TWO` derived from them). Before authoring another class:

1. Make the weapon a parameter (e.g. `--weapon FIXTURE_HEAVY` / an env var), giving per-weapon `BLEND`
   (`combat_rig_<class>.blend`), grip(s) from `tools/grip_table.py` `GRIPS[(weapon, grip)]`, and the model parts
   from the weapon's content file (the same source `preview_render.py` uses), plus a per-weapon `CLIPS` list.
2. Move each class's clip functions into their own module (e.g. `tools/rig_clips/sword.py`, `greatsword.py`, ...)
   with the shared helpers (weapon_track, held, pose, feet_track, carry, chain_start, holster/draw, air_feet) in the
   core. **Do not leave a copied second version of any function** (`AGENTS.md` rule 1).
3. Acceptance: re-exporting every sword clip after the refactor reproduces the committed `.rbxmx` files (diff empty or
   numerically identical), and `export --only` / `--install` / `--tune` still work.

---

## 6. The pass loop (how every change is delivered)

1. Author or fix keys -> `build` -> `export --only=<changed> --install`.
2. Cheap checks: `clip_check.py`, `rig_diag.py blade/arms/hilt/choppy` on the changed clips. Targets: no arm joint
   step > ~25 deg/frame outside strikes, blade turn < ~45 deg/frame except at contact, clearance >= 0 (small brushes OK
   during cuts), shoulder elevation <= ~95, reaches <= 1.82, idle / chain ends matching (anchors).
3. Measure and wire data (section 4), run tests, StyLua.
4. Previews: one MP4 per change (chains as the game plays them: each attack until its `Combo.TransitionAt`, the last
   whole), `--slow 2` when timing matters. Send them to the owner.
5. Archive: copy the pass's clips + MP4 to `assets/source/animation/history/<class>/<NN>_<slug>/` and add a row to
   `docs/design/combat_motion/history/<CLASS>.md` (pass | commit | change | verdict | owner notes | lesson). Create the
   class log on the first pass with the rules header pointing back to `SWORD_ONEHAND.md`.
6. Commit locally (no push). WORKLOG + STATUS + `gen_index.py`.
7. Owner tests in Studio; iterate on their verdicts. Owner Studio clips are analysed frame by frame (extract with
   Blender's FFmpeg; brighten dark footage) — ask for daytime map, side camera, lighter outfit when footage is dark.

---

## 7. Per-class work, in order (repeat for each class)

Order the sword followed, which the owner approved: **stance set -> lights -> heavies -> jump / running attacks ->
holster (sheathe / draw) -> data -> previews -> owner test**. Suggested class order: **greatsword, spear, staff**.

For every class:

- [ ] Read its frame study; list its attacks and timings; decide the light chain length and the heavy chain from the
      study (the sword: 1H 4 lights looping L4 -> L1R, 2H 3 lights, both 2-hit heavies).
- [ ] **Stance set** (`carry` / `carry2h`): Idle, Walk, Run, Sprint, LockOn, Equip (draw), Unequip (sheathe, if it
      has a holster). Carries ride the motion-capture gait (walk 1.2 s ER tempo, run 0.68 s, sprint 0.53 s in game) and
      are phase-locked from the left-foot strike; one weapon-direction family (rule 16); hilt clear (rule 18).
- [ ] **Lights**: figure-eight chain (rule 14), lunges with `STEPS`, chain starts via `chain_start`.
- [ ] **Heavies**: H1, H2 (chained on a second heavy press), bigger wind-up, deeper drop, impact hold.
- [ ] **Air**: jump light, jump heavy (`Entry.AIR`), running jump light (`Entry.AIR_RUN`, thrust/lunge; heavy falls
      back to AIR), all `KeepMomentum`.
- [ ] **Holster** (if any): `Weapon.Holster` seat on the body (`Part`, `Position`, `Rotation`, swap times,
      `DrawSeconds`), `carry(prefix, true)` for the Unequip slot, sheathe / draw clips that keep the weapon outside the
      body (rule 17), blade width axis (X) decides which way edges face in the seat (pass 14).
- [ ] Data in the weapon file, measured (section 4); `Presentation.ClipSeconds` on every attack.
- [ ] Tests green; previews; archive; WORKLOG / STATUS; owner verdict.

### 7.1 Greatsword (`FIXTURE_HEAVY`, `Greatsword.luau`, stance `FIXTURE_TWOHAND_HEAVY`)

- Two-handed (`GripId = "TWO"`, Grip Offset (0, 0.35, 0), Rotation (-20, 75, 0)); 8.2 studs on a ~5 stud R15.
- Existing attacks: HEAVY_L1, L2, L3, H1 (solver-era clips, to be re-keyed on the rig).
- **Owner design (2026-10-08):** idle and run carry **rest the blade on the shoulder of the equipping arm** (right
  shoulder, blade back over it) — not a trailing underhand hold. Heavy = a **slam**, more accentuated than the sword's
  (bigger wind-up, deeper drop, longer impact hold). Jump attack = a slam. Heavier stamina than lights.
- **Frame study (key numbers):** two-handed idle already rests the blade on the right shoulder (25-35 deg up-back,
  hands at ~0.70 H in front of the right chest) and that rest is the first pose of L1's wind-up. Light chain (R1 x4):
  **slam, sweep (R->L, waist/chest), slam, 360-turn spin-slam**; L1 startup 0.50-0.55 s (wind-up 0.40, strike 3-4
  frames), a **low still hold 0.45-0.55 s after every slam**, contact-to-contact ~1.0 s (L3->L4 1.2), whole chain
  ~5.3 s; contact pose: feet 1.6-1.8 L apart, front knee 90-100, pelvis -0.18-0.22 H, torso 35-45 deg forward, tip in
  the ground, both hands on the grip. Heavy: a coil (back ~90 deg to the target) then a horizontal R->L sweep,
  startup 0.85-0.9 s (wind-up:strike ~7:1 vs 3.3:1 for lights); second heavy ~0.4 s after the first's end pose.
  Jump light lands on contact ~1.0 s after take-off; jump heavy 0.8-0.9 s into a near-kneel held ~1 s. Running light:
  a long-lunge slam (~0.55 s). Sprint in the reference: blade in front of the right shoulder, tip up-forward 55-70 deg,
  torso 20-25 deg forward (the study sketches a running shoulder rest at 40-50 deg). R15: overhead via grip pitch +
  10-15 deg waist lean-back (arms <= 95); coils <= ~60 deg waist yaw, the rest at the root with re-planted feet.
- Timing summary: R1 hit ~0.50-0.55 s, next ~1.0 s, free ~1.4-1.9 s (the hold is the weight).
- Shoulder-rest carry vs walk/run/sprint blends: keep the rest-family direction in all carries (rule 16); check the
  blade against the head and the off arm every frame.
- **Ask the owner**: holster seat (back diagonal is the natural choice for 8.2 studs; the hip does not fit), light
  chain length, whether the sprint keeps the shoulder rest.

### 7.2 Spear (`FIXTURE_THRUST`, `Spear.luau`, stance `FIXTURE_POLEARM`)

- Two-handed (`GripId = "TWO"`, Grip Offset (0, -2.6, 0), Rotation (-40, 0, 0)); 11 studs. Delivery THRUST (L1, H1)
  and SWEEP (L2, L3) — keep the Delivery kinds the data already proves.
- Identity: reach and directional commitment; thrusts drive along the body line with a lunge, the shaft sliding
  through the front hand; quick retraction; sweeps are beats, not big swings. `SPEAR_STAFF.md` B.1-B.5 has the
  earlier technique choices (drive thrust, sweeping beat, shuttle butt-rise, passing lunge) — keep what the frame study
  confirms.
- Two hands on a long shaft: use `GRIP_TWO`-style off-hand placement along the shaft (`left` = offset along the
  weapon axis), check both reaches (<= 1.82) and the rear butt against the torso / legs every frame (the butt end is
  2.6 studs behind the hands).
- Running jump = a lunging thrust (it is the spear's natural running attack).
- **Frame study (key numbers):** idle: spear ~40 deg up, tip at head height, butt by the right foot, rear (right)
  hand at the hip, front (left) hand at the sternum, left foot leads. Light chain (R1 x4) = **lunging thrusts**:
  contacts at +0.40 (no turn; 0.54 with a turn), +0.81, +0.79, +1.00 s; each thrust goes out in **2 frames
  (0.07 s)**, holds 0.17-0.23 s, retracts in 0.13-0.17 s; the chamber steps up hip -> shoulder -> head (finisher holds
  0.25 s); the retraction IS the next draw-back (the chain never returns to idle). Mechanics: rear hand travels ~1.0 H
  relative to the chest, front hand ~0.35 H, hand spacing 0.45 -> 0.15 H (~20 % of the shaft slides through the front
  hand); lunge 0.4-0.6 H on the left foot; pelvis -0.15-0.2 H; torso 35-60 deg forward, turning from side-on to
  square at contact; tip ~1.3 H past the lead foot. Heavy: twirl upright, tip dips, lunge thrust at +0.85 s, frozen
  hold 0.75 s (2.3 s total); second heavy an overhead chamber into a low lunge. Running light: one-step lunge thrust,
  contact ~0.25 s. Jump light: thrust ~35 deg down; jump heavy: straight-down plunge held ~0.6 s. R15 suggestion: weld
  the spear to the right (rear) hand; slide the left-hand target along the shaft (~2.3 studs ahead in the chamber to
  ~0.7 at contact).
- **Ask the owner**: the standard spear has no sweep; keep the data's SWEEP L2/L3 (from the cross-headed spear) or
  make them thrusts too.
- **Ask the owner**: holster seat (back), chain length.

### 7.3 Staff (`FIXTURE_CAST`, `Staff.luau`, stances `FIXTURE_CASTER` / `FIXTURE_CASTER_MELEE`)

- Caster grip ONE (Offset (0, -0.9, 0), Rotation (30, 0, 0)), 7.5 studs: CAST_L1 (projectile; `Presentation.Slot =
  "Cast"`, `Aim = "FREE"`, `Delivery.OriginOffset` = the orb's root-local position AT the release frame — re-measure
  it from the new clip), CAST_H1. Alt grip TWO (quarterstaff): CAST_S1, CAST_S2 melee SWEEPs.
- Identity: planted, deliberate casts; the staff points / thrusts toward the aim at release; the off hand gestures;
  casts may allow slow movement (check the study and `Movement.SpeedMultiplier`).
- The cast release time is the Timeline's Active start: keep the projectile origin in sync with the clip.
- `STAFF_AUTHORING_NOTES.md` explains why the previous staff round stopped (reach / regrip problems): avoid two-hand
  regrips mid-clip; keep hands on fixed shaft positions per grip.
- Jump / running attacks for the melee grip only, unless the owner wants air casts (ask).
- **Frame study (melee only; casts are placeholders):** one-hand rest: staff head-down ~35 deg from vertical, crystal on
  the ground ~0.3 H ahead, hand at hip. Two-hand rest: staff upright in front, tilted 15-20 deg. One-hand R1 = the same
  overhead slam every hit: contact 0.56 s (downswing 0.10-0.12 s), hits ~0.93 s apart, recovery 1.05-1.45 s; peak
  staff vertical, arm ~170 deg (R15: cap at 95-100 + staff tilt + ~10 deg lean-back); contact staff ~35 deg below
  horizontal, torso 40-45 forward, front knee ~85, stride ~0.8 H. Two-hand R1: same slam, wind-up 45-60 deg behind the
  head, startup 0.45 s, hits ~0.97 s apart. Jump attacks: contact ~0.07 s after landing, squat hold ~0.7 s.
- **Ask the owner**: holster seat, whether casts allow walking, air casts.

---

## 8. Pitfalls already paid for (do not repeat)

- **`build` before `export`** after changing keys, or the old keys bake again.
- **Edge sign / roll**: a symmetric blade's edge sign is arbitrary; `exact` keys keep it, free keys take the nearest
  sign. A seat or guard key whose roll disagrees with the arc before it makes the hand flip half a turn on one frame:
  search the arc keys' edges (`draw_clip` does it) and pin them.
- **Reach**: shoulder to grip <= ~1.8 studs (R15 arm ~1.85); beyond it the arm model falls short and the weapon drifts.
- **Shoulders**: elevation > 95 deg deforms the R15 shoulder; the arm model penalises it but keys must not demand it.
- **Clearance**: check carries, draws and sheathes frame by frame, including the hilt (two-handed guards first).
- **Same-blade-family carries** or the gait blend sweeps the weapon through the body (pass 18).
- **Pelvis over the root**: a clip whose pelvis drifts horizontally slides the body away from the camera and snaps
  back (locomotion iteration 6).
- **Chains**: start each next attack from `chain_start` of the previous at its transition time, or the blend pops.
- **Timeline vs clip**: game data is baked seconds (authored / 1.067); `ClipSeconds` must be set or the animator
  stretches the clip to the Timeline.
- **Generator side effects**: `gen_player_anims.py` rewrites other classes' generated stance clips; revert unrelated
  files before committing. Its stance-name check (`grip_table.expected_clip_names`) must know every new PreviewKey
  (`carry(prefix, true)` adds `_UNEQUIP`).
- **Video analysis**: Blender's FFmpeg decodes MP4s (`vidframes`-style VSE render); a 1 MB / 26 s recording was
  solid black — ask for a re-record.

---

## 9. Out of scope for this handoff (owner decisions pending)

Server-side stamina and light/heavy cost differentiation; motion warping (`MOTION_WARPING_PLAN.md`); lock-on strafe
clips; turn-on-the-spot clips; a tucked fall pose; the sword's sprint "tuck" carry (may sweep on run -> sprint; fix in
the forward family if the owner reports it).
