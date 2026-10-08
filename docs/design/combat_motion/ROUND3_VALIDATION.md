# Round 3 current baked validation — 2026-10-07

21/55 fixture clips; 6/19 attacks pass strict checks.

**Studio gate: CLOSED.** Author waivers remain unaccepted. Results measure current XML after endpoint blending; parked draft metrics are separate historical probes.

Shared source subsequently advanced to `67b00b3` (safe final-geometry shaft/elbow selection, Python 44/44).
The table and sheets remain the measured `6874dc8` XML snapshot until replacement clips are validated.
A TEMP-only combined L2 contact/geometry prototype passes strict checks; its reusable implementation and control checks are pending.

| Weapon | Fixtures passing | Attacks passing |
|---|---|---|
| FIXTURE_SWEEP | 7/19 | 2/7 |
| FIXTURE_HEAVY | 2/10 | 0/4 |
| FIXTURE_THRUST | 8/10 | 3/4 |
| FIXTURE_CAST | 4/16 | 1/4 |

## Current failures

| Clip | Strict failures |
|---|---|
| STANCE_ATK_CAST_H1 | clear -0.59@22 (RightThigh); fore -0.13@21; floor -0.14@38; lgap 3.85; idle 73.8deg |
| STANCE_ATK_CAST_S1 | clear -0.65@6 (torso); fore -0.49@3; lgap 1.66; idle 59.7deg |
| STANCE_ATK_CAST_S2 | clear -0.68@18 (torso); fore -0.62@20; floor -0.36@20; lgap 1.93; idle 59.7deg |
| STANCE_ATK_HEAVY_H1 | clear -0.77@35 (torso); fore -0.53@33; wrist flex 83; wrist dev 127; twist 143; shoulder twist 155; joint step 147; twist step 104 |
| STANCE_ATK_HEAVY_L1 | clear -0.85@4 (torso); fore -0.52@25; lgap 2.07; wrist dev 59; twist 125; shoulder twist 163; joint step 158 |
| STANCE_ATK_HEAVY_L2 | clear -0.61@2 (torso); fore -0.60@3; lgap 0.73; wrist flex 80; wrist dev 137; twist 166; shoulder twist 172; joint step 117; twist step 77 |
| STANCE_ATK_HEAVY_L3 | clear -0.77@33 (torso); fore -0.44@14; lgap 3.11; wrist flex 78; wrist dev 57; twist 123; shoulder twist 117; joint step 146 |
| STANCE_ATK_SWEEP2H_H1 | clear -0.61@6 (torso); fore -0.64@5; lgap 0.86; az start 106 vs 75; wrist flex 81; wrist dev 168; twist 127; shoulder twist 175; joint step 179 |
| STANCE_ATK_SWEEP2H_L1 | clear -0.44@16 (torso); fore -0.67@16; lgap 0.49; edge-first 36/62deg; az end 59 vs -40; wrist flex 78; wrist dev 152; twist 150; shoulder twist 170; joint step 179; twist step 179 |
| STANCE_ATK_SWEEP2H_L2 | clear -0.62@1 (torso); fore -0.81@5; lgap 0.41; edge-first 40/45deg; wrist flex 79; wrist dev 83; twist 177; joint step 90 |
| STANCE_ATK_SWEEP_L1 | clear -0.09@14 (torso); fore -0.08@13; edge-first 38/53deg; joint step 163; twist step 86 |
| STANCE_ATK_SWEEP_L2 | floor -0.19@2; wrist dev 39; joint step 97 |
| STANCE_ATK_THRUST_L2 | lgap 0.41; joint step 111 |
| STANCE_CASTER_EQUIP | fore -0.51@12; floor -0.13@8; lgap 3.85 |
| STANCE_CASTER_LOCKON | fore -0.36@15; lgap 1.51 |
| STANCE_CASTER_RUN | fore -0.48@13; floor -0.00@0; lgap 1.50 |
| STANCE_CASTER_SPRINT | fore -0.49@13; lgap 1.51 |
| STANCE_CASTMELEE_EQUIP | fore -0.05@18; lgap 4.00 |
| STANCE_CASTMELEE_LOCKON | fore -0.06@13; lgap 1.39 |
| STANCE_CASTMELEE_RUN | fore -0.09@16; lgap 1.37 |
| STANCE_CASTMELEE_SPRINT | fore -0.10@13; lgap 1.37 |
| STANCE_CASTMELEE_WALK | fore -0.08@25; lgap 1.37 |
| STANCE_HEAVY_EQUIP | fore -0.18@14; twist 147; joint step 136; twist step 81 |
| STANCE_HEAVY_LOCKON | fore -0.09@19; wrist flex 79; wrist dev 43; joint step 98; twist step 98 |
| STANCE_HEAVY_RUN | fore -0.09@18 |
| STANCE_HEAVY_WALK | fore -0.12@26 |
| STANCE_ONEHAND_EQUIP | clear -0.06@6 (torso); fore -0.13@3; edge 30deg; joint step 146; twist step 148 |
| STANCE_POLEARM_EQUIP | clear -0.27@10 (LeftForearm) |
| STANCE_SWORD2H_EQUIP | clear -0.07@3 (torso); fore -0.06@16; edge 79deg; wrist flex 89; wrist dev 50; twist 82 |
| STANCE_SWORD2H_IDLE | fore -0.09@27; edge 79deg; wrist flex 81 |
| STANCE_SWORD2H_LOCKON | fore -0.09@46; edge 74deg; wrist flex 89; wrist dev 68; twist 124 |
| STANCE_SWORD2H_RUN | clear -0.16@5 (torso); fore -0.08@14; edge 72deg; wrist flex 90; wrist dev 63; twist 84 |
| STANCE_SWORD2H_SPRINT | clear -0.24@4 (torso); fore -0.10@10; edge 68deg; wrist flex 90; wrist dev 65; twist 119; shoulder twist 97; sprint blade does not trail behind |
| STANCE_SWORD2H_WALK | fore -0.07@11; edge 79deg; wrist flex 81 |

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

Current strict checking at primary HEAD `6874dc8` measures **21/55 fixtures and 6/19 attacks passing**. This is a mixed bake snapshot: baseline clips were generated at `5811ac5`; sword overhead XML came from `231e223`; the ten spear clips were generated and integrated at `6874dc8` against shared repair boundary `7167071`. The JSON source hashes identify the current validation inputs, not a claim that every clip was regenerated from those inputs. Python regressions pass 38/38; Luau 1,537/1,537 and StyLua/grip/Rojo remain the prior validated boundary, with no semantic runtime changes integrated since. Source Selene previously reported 0 errors/23 warnings; generated harness lint failures remain separate. Remote CI and owner Studio acceptance are pending.

[Current JSON evidence](round3_validation.json) records source/clip SHA256 hashes, strict checker output and actual post-blend Active-window blade, wrist and forearm turns. Solver diagnostics precede endpoint blending; current XML checks govern acceptance. [Parked staff probe](round3_staff_draft_probe.json) is a separate historical memory-only snapshot. [Draft review](STAFF_DRAFT_REVIEW.md) has separate fresh draft geometry evidence and sheets; neither is current runtime acceptance.

## Owner decisions and conditional Studio checklist

Owner approved developing the hybrid staff draft three-light chain plus separate heavy. Magic-only staffs need no melee or alternate grip. S3's multiple-hit request remains a separate generic-contract decision. Preserve the parked draft source. Owner retains sword 2H high guard for now: ask again during the Studio walkthrough, when it may change. That choice does not waive any failing attack check. The third sword 2H light and required greatsword slam remain unfinished.

Defense proceeds as primary-weapon contracts and separate animations first, then shared server-authoritative stamina before combat finalization. Physical perfect parries can stagger ordinary attackers and contribute to future boss pressure; eligible projectile parries never stagger their caster. Future optional offhand items and inventory slot are documentation only.

Studio is blocked until all current attacks pass the strict checker or the owner explicitly accepts named failures/waivers. No attack waiver has been accepted. Once that gate opens, use [TESTING.md Test U](../../TESTING.md):

- Inspect each weapon/grip at its actual runtime timeline, including all light links and separate heavy.
- Check wrist-led motion, edge-leading cuts, both-hand contact/release, body/floor clearance and equip/idle transitions.
- Compare locomotion and sprint against the accepted movement baseline.
- Revisit sword 2H high guard with the owner; record the resulting design decision and any named carry exception explicitly.
- Inspect every primary weapon's parry/block presentation after its offline checks; input/stamina runtime acceptance follows the authority migration.
- Record clip-specific acceptance or failures. A numeric pass alone does not establish visual quality.

Keep legacy stance modules, demo specs, historical author notes/previews and the parked staff draft. Replacement CI and owner Studio acceptance are still pending; no cleanup deletion is approved.
