# Straight sword frame study (Elden Ring reference, owner-supplied, 2026-10-09)

Source: "Elden Ring Attack Animations [Straight Sword Attacks]" (Video Game Animation References, YouTube
1WO0ynl4EpI). Frames sampled every 0.2 s from the one-handed chapters (idle 0:00, light 5-hit combo 0:23, heavy
1:40) plus the owner's screenshots. Observation only: no footage or animation is copied; this records body language.

## What reads as "refined combat" there (and why ours read as fencing)

| Aspect | Reference | Ours (2026-10-09 set) |
|---|---|---|
| Idle | loose but ready: sword hangs low and AWAY from the thigh, arm nearly straight, tip down-forward near the ground; off arm hangs free a little out from the body; feet about shoulder width, knees soft, shoulders slightly rounded | sword held up and close, off hand on the hip, feet together: "fencer about to spar" |
| Wind-up | big and fast (~0.2-0.3 s): sword high over the right shoulder, elbow up, torso coiled right, weight on the rear leg, off arm reaching forward | small, near the body |
| Strike | a deep LUNGE: front knee well bent, rear leg near straight, pelvis dropped, torso pitched ~35-45 deg over the front knee; the sword arm reaches FULL extension at contact; forehand cuts lunge on the LEFT foot | small step, arm bent, torso upright |
| Off arm | flung back / out for counterbalance during the strike, forward during wind-ups | static |
| Light 2 | a real second cut: from the lunge the blade comes up and sweeps left-to-right at shoulder height, arm fully extended, the body unwinding, finishing extended out to the right | a backhand "slap" across the body |
| Light 3+ | alternates: wind high again, lunge-cut down/across again | |
| Heavy (one hand) | crouch with the blade drawn back low by the hip, then a very deep lunge with a straight THRUST at full extension | our vertical chop / horizontal sweep variants (owner comparing) |
| Recovery | draws back up out of the lunge into the loose stance | |
| Timing | wind-up short, travel into contact fast, long readable recovery | improving (owner) |

## Proportion problem found while re-keying

The fixture sword (FIXTURE_SWEEP) is 5.8 studs long (blade 4.0 + guard + 1.1 hilt) on a ~5 stud R15. The reference
straight sword is about 0.55 of body height (~2.9 studs here). At realistic hangs and wide arcs the fixture's tip
goes through the floor and its arc crosses the head. Either the fixture shrinks (content data, owner call) or poses
must compensate (tip higher at rest, arcs wider).

## Reach limits on R15 used for lunges

Leg 0.822 + 0.926 = 1.748 studs hip-to-ankle. With the pelvis dropped d, the farthest a foot can be from the hip
horizontally is sqrt(1.748^2 - (1.748 - d)^2): d = 0.6 gives 1.32. A full lunge is therefore about 1.05 ahead of
the pelvis (front) and 1.25-1.3 behind (rear), stride ~2.4, pelvis drop 0.55-0.65. Arm: shoulder to grip at most
~1.8 at full stretch.

## Two-handed (same video: idle 8:40, light combo 9:26, heavy 10:48; sampled 2026-10-09)

- Guard / idle: the sword is held UPRIGHT in front of the right side, both hands together on the hilt at waist to
  low-chest height, blade tip up and slightly forward; knees soft, feet apart, a little staggered.
- Light attacks: from the upright guard the sword is raised and driven DOWN diagonally across to low-left with both
  hands, out of a very wide, low stance (deeper than one-handed); the body turns through; the next light comes back
  across from the low position (low wide sweep), then the sword returns to the upright guard. Both hands stay on the
  hilt throughout; the reach comes from the lunge and torso, not a single extended arm.
- Heavy: crouch with the blade drawn back, then a big lunge with a two-handed drive at full stretch (blade level,
  forward), held in a deep wide stance before rising back into the upright guard.
- Rules from the one-hand log still apply (edge leads; the damage window is fastest; a cut finishes, then retracts;
  loaded wind-ups; clean transitions).
