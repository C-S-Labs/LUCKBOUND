# Sword (two hands) — iteration log

Read `SWORD_ONEHAND.md` first: its rules apply here. Archive: `assets/source/animation/history/sword_twohand/`.
Two-hand plumbing: a clip carries `grip=GRIP_TWO` and `hands=two_hands(track)`; both hands come from the weapon's
pose (right fist at the grip, left 0.7 lower on the hilt) and the arm solver picks each hand's roll.

## Known limits (R15)

- The forearms cross in front of the torso for two hands on one hilt (2-stud torso, 0.32 forearm radius): the
  checker's forearm clearance reads -0.14..-0.46 on every 2H clip. Visual call, not a defect, unless the owner sees it.
- Lower (left) hand on an upright blade: wrist deviation 63-78; shoulder twist ~100.
- Sprint carry: until pass 05 the blade sat low outside the RIGHT leg, tilted back; the owner rejects backward blades, so it is now the
  guard tipped forward. The left hand cannot reach a hilt carried to the left hip.
- Pass 05 (2026-12-22, pending owner): wind-ups gather speed, carries nod with the stride, running footwork for L1 and H1.

## Passes

| # | Commit | Pass | Verdict | Owner notes | Lesson |
|---|---|---|---|---|---|
| 00 | 96b35b3 | first rig set: guard idle, carries, L1 down-cut, L2 low sweep, H1 rising drive | REJECTED (choppy) | "quite choppy, the same issues we tried to prevent with one hand" | see 01 |
| 01 | (next commit) | batch: L3, H2; arm smoothing (walk pops 21 -> 5 deg); taller guard | pending | 00 looked choppy: keys stop-start the blade and the arm solver popped between near-equal choices | smooth the solved arms; pass-through keys |
| 02 | (next commit) | fixes: L2 wind-up (right arm lift 42->89 deg in 3 frames, now <=52), L3 blade clear of the right shoulder, H2 even recovery | pending | owner: L2 right arm deformation ~0.10 s; L3 blade through the right shoulder at 0.43 s; H2 shoulders malformed from 0.84 s | solver guard on upper-arm elevation (torso-relative) |
| 03 | (next commit) | jump light (diagonal), jump heavy (two-handed overhead slam; hands above the forehead, blade up and back); sheathe / draw | pending | as 1H pass 13 | a loaded pose behind the head is out of the left arm's reach: keep both hands above the forehead |
| 04 | (next commit) | guard / walk / run / lock-on / sprint re-seated so the hilt clears the torso (was -0.2..-0.35 inside); all 2H attacks re-baked from the new guard; running jump stab | pending | owner: 2H idle hilt clips into the torso | measure the HILT (pommel to guard) against the body, not just the blade; reach <= 1.82 or the solver falls short |
