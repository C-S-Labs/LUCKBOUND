# Sword (two hands) — iteration log

Read `SWORD_ONEHAND.md` first: its rules apply here. Archive: `assets/source/animation/history/sword_twohand/`.
Two-hand plumbing: a clip carries `grip=GRIP_TWO` and `hands=two_hands(track)`; both hands come from the weapon's
pose (right fist at the grip, left 0.7 lower on the hilt) and the arm solver picks each hand's roll.

## Known limits (R15)

- The forearms cross in front of the torso for two hands on one hilt (2-stud torso, 0.32 forearm radius): the
  checker's forearm clearance reads -0.14..-0.46 on every 2H clip. Visual call, not a defect, unless the owner sees it.
- Lower (left) hand on an upright blade: wrist deviation 63-78; shoulder twist ~100.
- Sprint carry: blade low outside the RIGHT leg (the left hand cannot reach a hilt carried to the left hip).

## Passes

| # | Commit | Pass | Verdict | Owner notes | Lesson |
|---|---|---|---|---|---|
| 00 | 96b35b3 | first rig set: guard idle, carries, L1 down-cut, L2 low sweep, H1 rising drive | REJECTED (choppy) | "quite choppy, the same issues we tried to prevent with one hand" | see 01 |
| 01 | (next commit) | batch: L3, H2; arm smoothing (walk pops 21 -> 5 deg); taller guard | pending | 00 looked choppy: keys stop-start the blade and the arm solver popped between near-equal choices | smooth the solved arms; pass-through keys |
