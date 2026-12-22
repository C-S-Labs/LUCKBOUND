# Prompt for Codex (paste after `$orchestrate`)

```
LUCKBOUND weapon fixtures, rig pass: author the GREATSWORD, SPEAR and STAFF fixtures to the standard the sword reached.

BASE: branch claude/luckbound-combat-weapon-foundation-b80071 at its current head (NOT main; it is unmerged). Create
your task branches/worktrees from that head. Never push, open a PR, merge main or publish the place without my
explicit permission. Commit locally only.

READ FIRST, IN ORDER: INDEX.md, AGENTS.md, the top WORKLOG entry, STATUS, then
docs/design/combat_motion/FIXTURE_HANDOFF.md (the complete spec: tools, rules, data contract, per-class checklist,
pitfalls) and docs/design/combat_motion/history/SWORD_ONEHAND.md (rules + every owner verdict). Per class, read its
Elden Ring frame study: GREATSWORD_FRAME_STUDY.md, SPEAR_FRAME_STUDY.md, STAFF_FRAME_STUDY.md (same folder). Study the
finished sword clips and preview MP4s listed in FIXTURE_HANDOFF.md section 1.3 before keying anything.

PLAN (respect the order; FIXTURE_HANDOFF.md sections 5-7):
1. One worker, serial: make tools/combat_rig.py weapon-generic (handoff section 5): per-weapon blend, grips from
   tools/grip_table.py, parts from content, per-class clip modules, no duplicated functions. Acceptance: re-exporting
   every sword clip reproduces the committed .rbxmx files; export --only / --install / --tune still work. Tests green.
2. Then one worker per class (greatsword, spear, staff), each in its own worktree, each touching only its class
   module, its weapon content file, its blend, its history log/archive folder and its previews. Shared files
   (assets/source/animation/rig_clips.json, Stances/Fixtures.luau, tests/cases.luau, GroundSpeeds/GaitContacts,
   INDEX/INDEX_MAP, WORKLOG/STATUS) are integrated by you, the orchestrator, one class at a time.
3. Per class, follow the handoff checklist in order: stance set (idle, walk, run, sprint, lock-on, draw, sheathe)
   -> lights (figure-eight chains) -> heavies (H1, H2) -> jump light/heavy + running jump -> holster -> measured data
   -> tests -> previews (MP4 + GIF, slow2x where timing matters) -> archive with a verdict row.

STOP POINTS (report to me and wait):
- After each class's STANCE SET previews (carries over the new gait) and again after its ATTACK SET previews: I review
  MP4s and test in Studio before you continue that class.
- BEFORE keying any class: the weapon-length decision (handoff section 2.1: all three fixtures are ~1.5-2x the
  reference proportion; shorten in content or keep and flatten poses). Ask me first.
- The open design questions in the handoff (holster seats, chain lengths, greatsword sprint carry, spear sweeps vs
  thrusts, staff casting while walking / air casts, the missing staff casting reference): ask me, do not guess.
- Any change that seems to need a System (not content/tool) change, any protected path, two failed correction
  rounds, or a usage-limit failure.

QUALITY BARS (handoff section 3 rules 1-21 and section 6): no arm joint step over ~25 deg per frame outside strikes,
blade/shaft turn under ~45 deg per frame except at contact, clearance >= 0 on every frame of carries, draws and
sheathes (tools/rig_diag.py blade and hilt), shoulder elevation <= ~95 deg, shoulder-to-hand reach <= 1.82 studs,
chains start from chain_start of the previous attack, carries keep one weapon-direction family, head level and
forward, all timings from the frame studies (Elden Ring tempo, slightly snappy), ClipSeconds on every attack, StyLua
clean, tests green, INDEX_MAP regenerated, WORKLOG + STATUS updated on every commit.

REPORT at each stop: what changed, the preview MP4 paths, rig_diag/clip_check numbers that miss a bar (with why), and
leftover-cleanup recommendations.
```
