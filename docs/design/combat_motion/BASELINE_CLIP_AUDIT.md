# Baseline clip audit (the before-picture)

Run on 2026-10-06 over the 53 `STANCE_*` clips in `assets/rbxm/animations/` as committed at `614f6fd`, with
`python tools/clip_check.py assets/rbxm/animations/STANCE_*.rbxmx`. The checker parses the baked `.rbxmx` (what the
game plays) and runs every frame through the exact R15 body (`tools/r15_body.py`). Thresholds are the constants at the
top of `tools/clip_check.py`.

## Result

* **6 of 53 clips pass.** 37 clips have at least one frame where the weapon or a forearm is inside the body (1038 of
  1765 baked frames, 59 percent).
* **Weapon through the body:** 21 clips (12 of the 17 attacks). The three spear attacks are the worst: THRUST_H1 28 of 32
  frames, THRUST_L1 19 of 25, THRUST_L3 23 of 29; the shaft passes through the torso (about 0.5 to 0.7 stud deep) or the
  right thigh. The greatsword and two-handed sword attacks (HEAVY_L1/L2/H1, SWEEP2H_L1/L2/H1) clip the thigh or torso in
  every frame of the swing.
* **Forearm through the torso, pelvis or thigh:** 36 clips. Every two-handed carry (SWORD2H, CASTMELEE, CASTER run) puts the
  left forearm 0.05 to 0.6 stud into the body.
* **Left hand off the weapon:** 38 clips have the left palm 1.0 to 4.0 studs from the point it should hold (limit 0.3).
  The fitter put the left hand on the weapon with an arm about 2.1 studs long; the real R15 arm reaches 1.57 and cannot
  straighten, so the fitted hands are out of reach in the real rig.
* **Weapon below the floor:** 8 clips (HEAVY_H1 -1.00 stud, CAST_S2 -0.36, CAST_H1 -0.14, CAST_L1 -0.12 and the CASTER idle,
  walk, equip and run carries -0.13 to 0). The
  planted-staff carries were fitted against a floor 2.8 below the pelvis; the real floor is 2.0 below it.
* **Edges:** 21 sword/greatsword clips have the edge axis more than 25 degrees from the vertical in the carries (up to 87
  degrees) or more than 45 degrees off the cutting direction in the attacks (SWEEP_L1 76, SWEEP_H1 73, HEAVY_L2 68).
  These were fitted with `Rotation.Y = 0`; the audit applies the new roll data (105 / 75, round 3), so they show how far
  the old fits are from an edges-up-and-down hold. They are not a regression of the roll change.
* **Sweep arcs (configured vs measured tip azimuth at Active start/end):** within the 25 degree tolerance in every sweep
  (largest miss: SWEEP2H_L1 end, -70 configured, -48 measured). The arcs themselves are fine; the poses that carry them
  are what clip.
* **Thrust reach:** the two spear thrusts (L1, L3) reach 9.4 studs at the tip against a configured 12 and 13 (the real arm is
  short); not flagged (the checker only warns below 60 percent).
* **Pelvis travel:** 0 for every clip (upper-body only). First and last pose equal the stance idle in all 17 attacks
  (0.0 to 0.1 degrees).

## Why (root causes, now measured)

1. The fitter's body was wrong: 2.1-stud arms (real: 0.728 + 0.76, with the elbow 0.5 outboard of the shoulder), floor at
   -2.8 (real -2.0), thighs and shins 1.25 each (real 0.82 and 0.93).
2. No body-collision term existed in the fit (it only kept the hand and elbow out of a crude box), so thrusts and
   two-handed holds could place the shaft through the torso.
3. Clips drove only UpperTorso and the arms: no pelvis, legs, or wrists, so a lunge or a counter-turn was impossible
   and the hand carried all the work.
4. The yaw range of the shoulder fit was capped at 100 degrees, so a blade-behind carry (needs about 165) could not
   be reached at all.

## Per clip

Weapon clearance = studs of air beyond (weapon radius + 0.05); negative = inside the body. "frames clipping" counts
frames where the weapon or a forearm is below -0.01. Floor margin = lowest weapon point above the floor (limit 0.05).
Edge = carries: worst angle of the edge axis from the vertical; attacks: mean angle between the edge and the blade's
motion over Active.

| clip | frames | frames clipping | worst weapon clearance (primitive @frame) | worst forearm | floor margin | edge deg | left-hand gap | az cfg -> meas |
|---|---|---|---|---|---|---|---|---|
| ATK_CAST_H1 | 43 | 16 | -0.59 (RightThigh @22) | -0.13 | -0.14 | - | 3.85 |  |
| ATK_CAST_L1 | 29 | 0 | 0.41 (RightThigh @21) | 0.29 | -0.12 | - | - |  |
| ATK_CAST_S1 | 28 | 22 | -0.65 (torso @6) | -0.49 | 0.52 | - | 1.66 | 90/-70 -> 91/-60 |
| ATK_CAST_S2 | 29 | 24 | -0.68 (torso @18) | -0.62 | -0.36 | - | 1.93 | 15/-15 -> 27/-5 |
| ATK_HEAVY_H1 | 59 | 45 | -0.60 (RightThigh @49) | -0.40 | -1.00 | 25 | 1.49 | 30/-30 -> 38/-27 |
| ATK_HEAVY_L1 | 39 | 31 | -0.61 (RightThigh @15) | -0.49 | 1.01 | 45 | 1.31 | 105/-85 -> 115/-77 |
| ATK_HEAVY_L2 | 39 | 36 | -0.83 (torso @13) | -0.49 | 1.52 | 68 | 1.55 | -85/100 -> -77/104 |
| ATK_SWEEP2H_H1 | 33 | 33 | -0.51 (RightThigh @16) | -0.59 | 1.69 | 56 | 1.50 | 90/-90 -> 93/-77 |
| ATK_SWEEP2H_L1 | 26 | 26 | -0.61 (RightThigh @20) | -0.62 | 1.68 | 53 | 1.47 | 90/-70 -> 101/-48 |
| ATK_SWEEP2H_L2 | 27 | 27 | -0.59 (torso @9) | -0.64 | 1.65 | 41 | 1.40 | -80/90 -> -62/95 |
| ATK_SWEEP_H1 | 29 | 8 | 0.20 (torso @16) | -0.07 | 1.92 | 73 | - | 100/-70 -> 94/-55 |
| ATK_SWEEP_L1 | 20 | 5 | 0.13 (pelvis @1) | -0.12 | 1.86 | 76 | - | 95/-75 -> 98/-74 |
| ATK_SWEEP_L2 | 21 | 0 | 0.66 (RightThigh @0) | 0.01 | 1.98 | 34 | - | -80/95 -> -88/82 |
| ATK_SWEEP_L3 | 24 | 0 | 0.34 (torso @11) | 0.07 | 1.94 | 41 | - | 55/-35 -> 61/-27 |
| ATK_THRUST_H1 | 32 | 28 | -0.66 (torso @23) | -0.68 | 0.36 | - | 3.39 | 85/-65 -> 91/-61 |
| ATK_THRUST_L1 | 25 | 19 | -0.68 (torso @5) | -0.64 | 0.36 | - | 3.40 | reach 12 -> 9.4 |
| ATK_THRUST_L3 | 29 | 23 | -0.48 (RightThigh @10) | -0.58 | 0.36 | - | 3.39 | reach 13 -> 9.4 |
| CASTER_EQUIP | 19 | 12 | 0.10 (RightThigh @0) | -0.51 | -0.13 | - | 3.85 |  |
| CASTER_IDLE | 61 | 0 | 0.49 (RightShin @15) | 0.29 | -0.13 | - | - |  |
| CASTER_LOCKON | 61 | 61 | 0.12 (RightThigh @15) | -0.36 | 0.21 | - | 1.51 |  |
| CASTER_RUN | 23 | 23 | 0.05 (RightThigh @4) | -0.48 | -0.00 | - | 1.50 |  |
| CASTER_SPRINT | 19 | 19 | 0.05 (RightThigh @2) | -0.49 | 0.19 | - | 1.51 |  |
| CASTER_WALK | 34 | 0 | 0.47 (RightShin @1) | 0.29 | -0.12 | - | - |  |
| CASTMELEE_EQUIP | 19 | 2 | 0.04 (RightThigh @5) | -0.05 | 0.40 | - | 4.00 |  |
| CASTMELEE_IDLE | 55 | 55 | 0.19 (torso @13) | -0.06 | 0.52 | - | 1.37 |  |
| CASTMELEE_LOCKON | 55 | 55 | 0.17 (torso @13) | -0.06 | 0.66 | - | 1.39 |  |
| CASTMELEE_RUN | 23 | 23 | 0.15 (torso @3) | -0.09 | 0.73 | - | 1.37 |  |
| CASTMELEE_SPRINT | 19 | 19 | 0.15 (torso @0) | -0.10 | 0.98 | - | 1.37 |  |
| CASTMELEE_WALK | 34 | 34 | 0.17 (torso @8) | -0.08 | 0.52 | - | 1.37 |  |
| HEAVY_EQUIP | 25 | 9 | 0.08 (torso @24) | -0.27 | 2.01 | 87 | 3.43 |  |
| HEAVY_IDLE | 61 | 0 | 0.07 (torso @15) | 0.03 | 2.45 | 65 | 1.20 |  |
| HEAVY_LOCKON | 61 | 61 | -0.36 (RightThigh @15) | -0.14 | 1.63 | 40 | 1.46 |  |
| HEAVY_RUN | 27 | 0 | 0.07 (torso @19) | 0.04 | 2.52 | 62 | 1.17 |  |
| HEAVY_SPRINT | 21 | 21 | -0.06 (head @0) | 0.12 | 3.00 | 50 | 0.98 |  |
| HEAVY_WALK | 37 | 0 | 0.06 (torso @27) | 0.00 | 2.32 | 70 | 1.20 |  |
| ONEHAND_EQUIP | 16 | 0 | 0.58 (torso @0) | 0.40 | 1.20 | 81 | - |  |
| ONEHAND_IDLE | 49 | 0 | 0.66 (RightThigh @12) | 0.40 | 1.97 | 16 | - |  |
| ONEHAND_LOCKON | 49 | 0 | 0.81 (torso @4) | 0.44 | 2.16 | 43 | - |  |
| ONEHAND_RUN | 22 | 0 | 0.64 (pelvis @5) | 0.40 | 1.89 | 29 | - |  |
| ONEHAND_SPRINT | 17 | 0 | 0.81 (torso @11) | 0.15 | 3.60 | 31 | - |  |
| ONEHAND_WALK | 31 | 0 | 0.66 (RightThigh @7) | 0.40 | 1.96 | 16 | - |  |
| POLEARM_EQUIP | 16 | 12 | -0.59 (RightThigh @5) | -0.16 | 0.22 | - | 3.39 |  |
| POLEARM_IDLE | 55 | 0 | 0.34 (RightThigh @0) | 0.26 | 0.36 | - | - |  |
| POLEARM_LOCKON | 55 | 55 | -0.36 (pelvis @11) | -0.10 | 1.39 | - | 1.60 |  |
| POLEARM_RUN | 22 | 22 | -0.36 (RightThigh @4) | -0.07 | 0.96 | - | 1.40 |  |
| POLEARM_SPRINT | 17 | 17 | -0.33 (RightThigh @3) | -0.16 | 1.33 | - | 1.31 |  |
| POLEARM_WALK | 31 | 0 | 0.34 (RightThigh @7) | 0.26 | 0.36 | - | - |  |
| SWORD2H_EQUIP | 19 | 15 | 0.12 (pelvis @18) | -0.56 | 0.92 | 74 | 3.37 |  |
| SWORD2H_IDLE | 55 | 55 | 0.05 (pelvis @13) | -0.56 | 1.83 | 49 | 1.20 |  |
| SWORD2H_LOCKON | 55 | 55 | -0.04 (pelvis @13) | -0.57 | 1.84 | 36 | 1.18 |  |
| SWORD2H_RUN | 22 | 22 | -0.09 (pelvis @6) | -0.57 | 1.71 | 39 | 1.18 |  |
| SWORD2H_SPRINT | 17 | 17 | 0.14 (pelvis @12) | -0.49 | 1.61 | 57 | 1.07 |  |
| SWORD2H_WALK | 31 | 31 | -0.03 (pelvis @22) | -0.56 | 1.79 | 49 | 1.20 |  |
