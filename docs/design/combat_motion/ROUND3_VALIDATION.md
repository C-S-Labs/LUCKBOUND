# Round 3 current baked validation — 2026-10-07

14/55 fixture clips; 1/19 attacks pass strict checks.

**Studio gate: CLOSED.** Author waivers remain unaccepted. Results measure current XML after endpoint blending; parked draft metrics are separate historical probes.

| Weapon | Fixtures passing | Attacks passing |
|---|---|---|
| FIXTURE_SWEEP | 5/19 | 0/7 |
| FIXTURE_HEAVY | 1/10 | 0/4 |
| FIXTURE_THRUST | 5/10 | 1/4 |
| FIXTURE_CAST | 3/16 | 0/4 |

## Current failures

| Clip | Strict failures |
|---|---|
| STANCE_ATK_CAST_H1 | clear -0.59@22 (RightThigh); fore -0.13@21; floor -0.14@38; lgap 3.85; idle 73.8deg |
| STANCE_ATK_CAST_L1 | idle 41.8deg; wrist dev 39 |
| STANCE_ATK_CAST_S1 | clear -0.65@6 (torso); fore -0.49@3; lgap 1.66; idle 59.7deg |
| STANCE_ATK_CAST_S2 | clear -0.68@18 (torso); fore -0.62@20; floor -0.36@20; lgap 1.93; idle 59.7deg |
| STANCE_ATK_HEAVY_H1 | clear -0.47@33 (torso); fore -0.32@6; wrist dev 49; shoulder twist 104; joint step 86 |
| STANCE_ATK_HEAVY_L1 | clear -0.36@26 (torso); fore -0.25@30; floor -1.20@3; lgap 2.81; wrist flex 89; wrist dev 93; twist 89; shoulder twist 96; joint step 161; twist step 158 |
| STANCE_ATK_HEAVY_L2 | clear -0.39@3 (torso); fore -0.74@12; wrist flex 85; wrist dev 70; twist 104; shoulder twist 132 |
| STANCE_ATK_HEAVY_L3 | clear -0.37@20 (head); fore -0.57@15; wrist flex 89; wrist dev 94; twist 165; shoulder twist 116; joint step 124 |
| STANCE_ATK_SWEEP2H_H1 | clear -0.56@19 (torso); fore -0.58@20; lgap 1.45; az start 104 vs 75; wrist dev 171; twist 155; shoulder twist 165; joint step 155; twist step 171 |
| STANCE_ATK_SWEEP2H_L1 | clear -0.58@14 (head); fore -0.79@16; lgap 0.71; edge-first 37/65deg; az end 61 vs -40; wrist dev 172; twist 178; shoulder twist 179; joint step 153; twist step 175 |
| STANCE_ATK_SWEEP2H_L2 | clear -0.66@9 (torso); fore -0.80@1; lgap 1.77; edge-first 36/38deg; edge 47deg; wrist dev 166; twist 160; joint step 163 |
| STANCE_ATK_SWEEP_H1 | edge-first 38/51deg; wrist dev 75; joint step 138 |
| STANCE_ATK_SWEEP_L1 | clear -0.12@14 (torso); fore -0.19@13; edge-first 42/66deg; wrist dev 57; joint step 168; twist step 84 |
| STANCE_ATK_SWEEP_L2 | floor -0.32@2; wrist dev 39; joint step 92 |
| STANCE_ATK_SWEEP_L3 | wrist dev 41 |
| STANCE_ATK_THRUST_H1 | clear -0.28@21 (LeftForearm); wrist dev 40 |
| STANCE_ATK_THRUST_L2 | lgap 0.44; wrist dev 64; joint step 93 |
| STANCE_ATK_THRUST_L3 | clear -0.07@6 (LeftUpperArm); fore -0.52@7; lgap 0.36; wrist dev 81; shoulder twist 93; joint step 83 |
| STANCE_CASTER_EQUIP | fore -0.51@12; floor -0.13@8; lgap 3.85 |
| STANCE_CASTER_LOCKON | fore -0.36@15; lgap 1.51 |
| STANCE_CASTER_RUN | fore -0.48@13; floor -0.00@0; lgap 1.50 |
| STANCE_CASTER_SPRINT | fore -0.49@13; lgap 1.51 |
| STANCE_CASTMELEE_EQUIP | fore -0.05@18; lgap 4.00 |
| STANCE_CASTMELEE_LOCKON | fore -0.06@13; lgap 1.39 |
| STANCE_CASTMELEE_RUN | fore -0.09@16; lgap 1.37 |
| STANCE_CASTMELEE_SPRINT | fore -0.10@13; lgap 1.37 |
| STANCE_CASTMELEE_WALK | fore -0.08@25; lgap 1.37 |
| STANCE_HEAVY_EQUIP | clear -0.15@22 (torso); fore -0.09@24; wrist dev 63; twist 98; shoulder twist 167; joint step 113; twist step 83 |
| STANCE_HEAVY_IDLE | fore -0.11@14; wrist dev 43 |
| STANCE_HEAVY_LOCKON | fore -0.09@28; wrist flex 88; wrist dev 40 |
| STANCE_HEAVY_RUN | fore -0.09@18; shoulder twist 115 |
| STANCE_HEAVY_WALK | fore -0.12@26; wrist dev 40 |
| STANCE_ONEHAND_EQUIP | clear -0.06@6 (torso); fore -0.34@1; edge 30deg; twist 90; shoulder twist 95 |
| STANCE_POLEARM_EQUIP | clear -0.29@17 (LeftForearm) |
| STANCE_POLEARM_WALK | clear -0.15@16 (torso); wrist dev 42; joint step 81 |
| STANCE_SWORD2H_EQUIP | fore -0.39@0; lgap 0.53; edge 79deg; wrist dev 173; twist 103 |
| STANCE_SWORD2H_IDLE | edge 79deg; wrist dev 136 |
| STANCE_SWORD2H_LOCKON | fore -0.29@27; edge 74deg; wrist dev 133; twist 100 |
| STANCE_SWORD2H_RUN | fore -0.42@5; edge 72deg; wrist dev 142; twist 103 |
| STANCE_SWORD2H_SPRINT | clear -0.27@4 (torso); fore -0.11@4; edge 68deg; wrist flex 78; wrist dev 132; shoulder twist 102; sprint blade does not trail behind |
| STANCE_SWORD2H_WALK | edge 79deg; wrist dev 136 |

## Current preview sheets

All sheets below use the same current XML snapshot as the JSON manifest. PASS/FAIL labels denote numeric pass/failure, not owner acceptance. The staff sheet includes live legacy attacks; the parked draft is excluded.

- [sword attacks](previews/round3/sword_attacks.png)
- [sword hands](previews/round3/sword_hands.png)
- [sword carries](previews/round3/sword_carries.png)
- [greatsword attacks](previews/round3/greatsword_attacks.png)
- [greatsword hands](previews/round3/greatsword_hands.png)
- [greatsword carries](previews/round3/greatsword_carries.png)
- [spear attacks](previews/round3/spear_attacks.png)
- [spear hands](previews/round3/spear_hands.png)
- [spear carries](previews/round3/spear_carries.png)
- [staff attacks](previews/round3/staff_attacks.png)
- [staff hands](previews/round3/staff_hands.png)
- [staff carries](previews/round3/staff_carries.png)

## Validation and provenance

The final generator completed all 75 clips. Python regressions pass 32/32; Luau passes 1,537/1,537. StyLua (two passes and check), grip drift, and the final Rojo build pass. Source Selene reports 0 errors, 23 warnings and 0 parse errors. The generated standalone test harness has separate lint failures (92 errors/197 warnings); no unrelated cleanup was attempted. Remote CI and owner Studio acceptance remain pending.

[Current JSON evidence](round3_validation.json) records source/clip SHA256 hashes, strict checker output and actual post-blend Active-window blade, wrist and forearm turns. Solver diagnostics precede endpoint blending; current XML checks govern acceptance. [Parked staff probe](round3_staff_draft_probe.json) is a separate memory-only, pre-final-floor-repair/pre-blend snapshot. It is not a current bake or acceptance result.

## Owner decisions and conditional Studio checklist

Review the offline attack and hand sheets first. Sword 2H needs a decision on high guard, grip or support-hand release; its current live set contains two lights plus heavy, leaving the requested third light unfinished. Staff live roles/timings differ from its parked draft and require an explicit moveset choice. The required greatsword slam variant remains unauthored. These choices must precede another content iteration.

Studio is blocked until all current attacks pass the strict checker or the owner explicitly accepts named failures/waivers. No waiver has been accepted. Once that gate opens, use [TESTING.md Test U](../../TESTING.md): inspect each weapon/grip at the actual runtime timeline; check wrist-led motion, both-hand contact/release, body/floor clearance, equip/idle transitions and locomotion/sprint behavior. Record clip-specific acceptance or failures and preserve the baseline movement comparison. A numeric pass alone does not establish visual quality.

Keep legacy stance modules, demo specs, historical author notes/previews and the parked staff draft. Replacement CI and owner Studio acceptance are still pending; no cleanup deletion is approved.
