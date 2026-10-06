# SWORD (1H + 2H grip) and GREATSWORD: Motion Spec

Status: research-derived DESIGN SPEC (not yet implemented). Sections D are DRAFT and outside current scope.
Scope: Roblox R15, Luau. Replaces the rejected "flat straight-across slash" sword light and the unweighted greatsword.

Legend for evidence: **[OBS]** = observed in a cited source. **[INF]** = my inference/recommendation. Every numeric
waypoint, degree and stud value below is **[INF]** (authored target values built on the [OBS] principles); sources
only support the principles, the frame figures quoted from DS3, and the HEMA technique shapes.

---

## 0. Conventions

- **Character space**: origin = pelvis (HumanoidRootPart centre, about 3.0 studs above ground on R15 default; ground = y -3.0 approx).
  x = right, y = up, -z = forward. Studs.
- **Reference body (R15 approx, [INF])**: shoulder joints at (+-0.9, +1.3, 0); head top about y +2.6; shoulder to hand
  max reach about 2.0 studs (shoulder 3-DOF, elbow 1-DOF, wrist 3-DOF, no fingers: hands are rigid, the weapon is welded to the hand).
- **Weapon lengths used**: Sword hilt(grip point) to tip = **3.2 studs**. Greatsword grip point (lower hand) to tip = **6.4 studs**
  (upper hand about 0.9 stud above the lower hand, on the grip/ricasso; the "hilt" waypoint below is the lower hand / main hand).
  Scale all waypoints by (actual length / assumed length) when the real mesh differs.
- **Azimuth**: degrees of the sweep from the aim direction (camera/aim ray projected on the ground), **+ = toward the aimer's right**.
  A sweep is given as `start -> end`. Server Active window sweeps that arc.
- **Yaw**: + = pelvis/torso turning to the aimer's right (clockwise from above). Pitch: + = leaning forward/down.
- **Phases** (percent of total clip = Startup + Active + Recovery; "clip contact" is inside Active):
  Anticipation / Acceleration / Contact / Follow-through / Recovery. Targets are given per attack, adjusted for weight.
- **Timeline S/A/R** = Startup / Active / Recovery seconds for the server timeline (content data). Clip contact time
  is the single frame the blade crosses the target line in the clip. Server Active is wider than the visual strike
  so the swept hit has tolerance. Hard rule: S + A + R <= 2.5 s (all moves here are 0.7 to 1.8 s).
- **Pelvis travel budget**: <= 1.0 stud inside any clip. Forward steps below are "lean/foot" displacements; real travel
  (a lunge of 2 to 4 studs) is a separate authored root-motion step (named "Travel" in each table, not part of the clip).
- Legs are driven only in attack clips (by design). **Carry poses are upper-body only** and are specified here
  with no leg change; legs stay on the locomotion layer.

---

## A. Principles distilled

### A1. From Souls-likes

1. **Attacks are authored as pose-to-pose with very uneven timing.** [OBS] Dark Souls 3 attack animations break into
   opening pose, attack signal (hitbox off), attack (hitbox on, typically only 2 to 4 frames), end pose, return;
   openings borrow Kabuki-style poses to read weight by silhouette
   (Game Developer, "Anatomy of an Enemy Attack in Dark Souls 3": https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3).
   [INF] Our "clip contact" is a few frames; the server Active window is wider so the sweep is forgiving.
2. **Readability floor for things the player must react to**: signal + attack >= about 340 ms for familiar enemies
   [OBS, same article; perception about 100 ms, cognition about 70 ms, motor about 70 ms]. [INF] Applies to enemy attacks that use
   these weapons; for player lights we deliberately go below it (responsiveness), for heavies we stay above it.
3. **Real frame figures for weight** (Dark Souls 3 Claymore, 60 fps units, Fextralife frame table
   https://darksouls3.wiki.fextralife.com/Claymore) [OBS]: first R1 startup 32 f (0.53 s), first R2 thrust 44 f (0.73 s),
   rolling R1 thrust 36 f, running R1 36 f with 18 f recovery, jumping attack 60 f (1.0 s) with 38 f recovery,
   charged R2 30 f release. Greatswords gain **hyper armor** on 2H R1/R2, rolling, running and jump attacks. [OBS]
   Note the pattern: heavier weapons have long startup and **near-zero recovery on chain-continuing hits** (R1 recovery 2 f,
   R2 0 f): the cost is paid at the front of the swing, and the chain flows. [INF] That is momentum inheritance: the
   end pose of N is chosen so N+1 starts from it.
4. **Elden Ring moveset shapes** [OBS] (wiki.gg Greatswords https://eldenring.wiki.gg/wiki/Greatswords,
   Colossal Swords https://eldenring.wiki.gg/wiki/Colossal_Swords, Fextralife Longsword https://eldenring.wiki.fextralife.com/Longsword):
   - Longsword 1H light: 5-hit combo of diagonal and horizontal strikes ending in a diagonal downward slash right to left;
     2H light: diagonal and vertical strikes with the same finish; 1H heavy = thrust then uppercut slash; 2H heavy = horizontal slash then
     rising diagonal slash; rolling attack = thrust; jump heavy = downward slam; running light = horizontal (1H) / downward (2H).
   - Greatsword: 1H lights are wide horizontal swings, 2H lights are mostly vertical; 1H heavies are overhead slams, 2H heavies are
     horizontal sweeps; hyper armor and high poise damage on 2H; class "trades attack speed and mobility for damage and reach";
     colossal rolling attack and crouch attack are thrusts; 2H colossal is unparryable.
   - [INF] Takeaway for us: sword = diagonal/rising/thrust vocabulary, 2H sword = same shapes with more body and vertical;
     greatsword = chop and overhead vocabulary with a wide sweep as the heavy. Matches the owner's decisions.
5. **Weight by deceleration and follow-through, not slow anticipation.** [OBS] (MoCap Online sword guide
   https://mocaponline.com/blogs/mocap-news/sword-melee-animation-guide): power comes from the body for two-handers, full trunk rotation drives heavy
   swings, peak blade velocity about 60 to 70 percent through the swing, follow-through deceleration communicates weight better than slow anticipation,
   light swing 6 to 12 f / full light 20 to 35 f / heavy swing 12 to 24 f / full heavy 45 to 80 f at 30 fps (guidance, not Souls-exact).
   [INF] Responsiveness first: our sword anticipation is short (0.14 to 0.20 s), weight is shown by deceleration and settle.
6. **Hit stop** [OBS] (research summary via search: 3D action optimum about 0.1 to 0.2 s freeze for strong hits; fighting games freeze only
   attacker and target; heavy hits freeze longer; https://ken.ieice.org/ken/paper/20230315OCSt/eng/ and
   https://bugnet.io/blog/how-to-fix-hitstop-or-freeze-frame-feeling-off). [INF] Recommend 0.05 s sword light, 0.08 s sword heavy / greatsword light,
   0.12 s greatsword heavy; attacker animation speed set to about 0 for that time, target only reacts. Do not freeze the camera.
7. **Predictability over raw speed.** [OBS] For Honor motion matching talk summary: "the goal is not to be as responsive as possible, the goal is to be as
   predictable as possible"; impact events are marked at the contact moment, and displacement is decoupled from animation
   (https://www.gameanim.com/?p=13538). [INF] Matches our design: clip contact marks the event; travel is a separate authored step.

### A2. From historical European martial arts (HEMA)

1. **Sword leads, body follows, then lands together.** [OBS] ARMA forum thread on cutting: with a passing step the sword moves first, the body
   follows, and the blade lands as the foot lands (https://thearma.org/forum/viewtopic.php?p=40274 and https://www.thearma.org/forum/viewtopic.php?p=40268).
   "All cuts generate power from the hips" combined with moving the feet; stepping is also distance management.
   [INF] Our kinematic order is the inverse of the owner's chain only at the very start: the hands move first (extending point forward) for
   0.04 to 0.06 s while the foot is still loading, then the chain pelvis, torso, shoulders, hands, weapon accelerates in order and the weapon is last (inertia lag).
2. **Zornhau (Wrath cut)** [OBS] (Wiktenauer https://wiktenauer.com/wiki/Zornhau; Scholar Victoria https://scholarvictoria.com/2016/02/25/back-to-basics-2-guards-and-cuts/):
   diagonal descending cut about 45 degrees from the right shoulder (from Zornhut), step passes forward and to the right, ends via Long Point in
   Wechsel (the "changer", blade low on the opposite side) so the next action is immediate. Simultaneously a block and strike.
3. **Oberhau / Scheitelhau**: vertical descending cut from Vom Tag; casts the point out and forward with the lead hand as pivot while the rear hand
   draws the pommel; passing step lands as the blade reaches Long Point; ends in Alber (point down). Max reach but predictable line. [OBS] same sources.
4. **Unterhau**: rising diagonal cut from Nebenhut toward Einhorn; "cuts under the arms," doubles as a rising parry; slightly shorter effective reach. [OBS]
5. **Mittelhau / Zwerchhau**: horizontal cut across the front; Zwerchhau is the "helicopter" cross cut with thumb on the flat and short edge from the
   right; stepping off-line while the crossguard covers the head. Flat paths are easily deflected up or down. [OBS] (Scholar Victoria; swordfight.uk reversed cuts https://swordfight.uk/?p=1054;
   Meyer summary https://science-and-fiction.org/swordfighting/meyer.html). [INF] That is why our "flat straight-across" sword slash felt wrong: the real family of cuts is diagonal, vertical and rising; the horizontal cut is the minor one and travels short.
6. **Guards (blade carried / held)** [OBS] (ARMA https://thearma.org/essays/StancesIntro.htm; swordfight.uk https://swordfight.uk/principal-guards-of-the-longsword/;
   Pedersore HEMA guards PDF https://mi.pedersore.fi/assets/courses/attachments/HEMAGuards.pdf):
   Vom Tag = blade raised about 45 degrees over the shoulder or head, "easily lowers to any other stance"; Ochs = hilt beside the head, point at the face, ideal for
   thrusts and diagonal cuts; Pflug = hilt at the hip, point at chest/face; Alber = point down, arms forward; Nebenhut (Tail) = blade rotated down and to the side, "lifts to the roof or rises
   into an ox on the opposite side", strong rising cuts. [INF] These supply our end poses: after L1 = Wechsel/Nebenhut-left (low left); after L2 = Ochs-right (high right);
   Ochs right is the natural launch for the thrust finisher and for Vom Tag overhead. This IS the momentum-inheritance chain.
7. **Footwork** [OBS] (Scholar Victoria Meyer footwork https://scholarvictoria.com/2016/02/25/back-to-basics-1-footwork-in-meyer; academieduello glossary
   https://www.academieduello.com/learn/resources/wiki/glossary/): passing step (rear foot passes the lead, large pace, swaps lead), gathering step (rear to front then lead steps again; compact advance),
   triangle step (off-line pass plus compass step; changes the lead leg while going off-line). Movement smooth, no bouncing, no stamping, head level.
   [INF] Mapping: L1 = passing step with the right foot (pass forward-right, matching Zornhau), L2 = small gather/compass (rear foot closes, hips reset left-to-right),
   L3 thrust = full passing/lunge step (separate Travel), heavy = long passing step plus torso fall.
8. **Greatsword (Zweihander) specifics** [OBS] (Wikipedia https://en.wikipedia.org/wiki/Zweih%C3%A4nder): up to about 2.1 m long, 2 to 4 kg (practical examples about 1.4 m+, about 2 kg),
   "not carried in a sheath, but across the shoulder like a pike or halberd," handling "like a polearm rather than a sword," used by Doppelsoldner against pike blocks. [INF] Consequences:
   greatsword motion is long-lever polearm motion (sweeping, rotating around the body, momentum carrying through), its carry is over/behind the shoulder, and its real mass is modest, so the
   "heavy" feel is from lever length and commitment, not slow limbs. Do not animate it as a slowed sword: it needs a wider body rotation, a bigger step, both hands apart, and a delayed settle.
9. **Running with a drawn blade** [OBS-weak] Searches found no HEMA source for sprinting with a drawn sword; back scabbards are for transport and a Portuguese master (Godinho) advised against carrying the montante on the back if trouble is expected
   (https://bladeforums.com/threads/carrying-a-sword-across-the-back.262341). [INF] The sprint carry is therefore a game convention (sword trails behind to the side, as in a low trailing carry), with the shoulder carry as the historical, justified greatsword option.
   Souls games: I found no sourced description of sprint pose (search returned nothing specific); treat any claim about FromSoftware sprint poses as unverified.

### A3. Owner principles applied (checklist every clip must pass)

- Chain order: feet, knees, pelvis/root, torso, shoulders, arms, hands, weapon (weapon last; add 0.02 to 0.04 s lag per link).
- Timing is not evenly spaced: slow-ish prep, rapid acceleration, tiny strike window, continued momentum, readable recovery.
- Heavy attacks start from foot pressure + weight transfer + pelvis/torso rotation, not shoulders.
- Preserve asymmetry (right-handed; lead foot differs per move; do not mirror left to right cuts).
- Momentum inheritance: end pose and velocity of N = start condition of N+1. No reset to idle between chained hits.
- Responsiveness beats realism: sword anticipation <= 0.20 s on lights; greatsword <= 0.34 s on lights.
- Pelvis travel in clip <= 1 stud; real travel separate.

### A4. Light-to-weight ladder (relative, [INF])

| Property | Sword 1H | Sword 2H | Greatsword |
|---|---|---|---|
| Light startup | 0.18 to 0.22 s | 0.22 to 0.26 s | 0.32 to 0.36 s |
| Light total | 0.66 to 0.72 s | 0.72 to 0.80 s | 1.00 to 1.10 s |
| Heavy total | 1.1 to 1.3 s | 1.2 to 1.4 s | 1.7 to 2.0 s |
| Hit stop | 0.05 s | 0.06 s | 0.08 s (heavy 0.12 s) |
| Body share of motion | arm 55 / body 45 | arm 40 / body 60 | arm 25 / body 75 |
| Late cancel | roll (late recovery) | roll (late recovery) | none |
| Armor | none | none | hyper armor from Startup 60 percent to end of Active |
| Stamina (relative) | 1.0 | 1.15 | 1.6 (light), 2.2 (heavy) |
| Damage (relative) | 1.0 | 1.2 | 1.7 (light), 2.4 (heavy) |

(All stamina/damage are relationships; actual numbers belong in GameConfig / content, not here.)

---

## B. Attack specs

Common to every attack table:
- **Chain order of motion** is listed Feet, Knees, Pelvis, Torso, Shoulders, Arms, Hands, Weapon.
- Waypoints are `hilt(x,y,z) / tip(x,y,z)`; "edge" = which edge leads (L = long/true edge, S = short/false edge, F = flat). Neutral carry has edges up/down (flats left/right).
- "Contact" waypoint = clip contact frame. "Server arc" = the swept arc during the Active window.

### B1. SWORD, ONE-HAND GRIP (right hand; left hand free: balancing arm counter-rotating)

Right-hand chain. Free left arm counter-swings (opposite the blade) at 40 percent of right arm amplitude, a visible asymmetry.

#### B1.1 L1: Diagonal down-cut (Oberhau-diagonal / Zornhau), high right to low left

| Item | Value |
|---|---|
| Technique | Zornhau/diagonal Oberhau from Vom Tag-right, ending Wechsel low-left [OBS shape, INF numbers] |
| Timeline S/A/R | **0.20 / 0.14 / 0.34** = 0.68 s |
| Clip contact | **t = 0.25 s** (Active window opens 0.20, closes 0.34; contact is 0.05 s in) |
| Phase % | Antic 0 to 18 (0 to 0.12 s) / Accel 18 to 36 (0.12 to 0.25) / Contact 36 to 41 (0.25 to 0.28) / Follow 41 to 50 (to 0.34) / Recovery 50 to 100 (0.34 to 0.68) |
| Acceleration curve | Anticipation ease-out (fast raise decelerates into the cocked pose, 0.12 s), hold 0.02 s, then ease-in strong (cubic) to peak at 65 percent of the swing, hard stop-ish ease-out after contact |
| Root displacement in clip | 0.5 stud forward, 0.15 stud right-to-left drift. Travel step: 1.2 studs forward (separate) |
| Feet | Weight on rear (left) foot in Antic, right foot passes forward-right about 0.9 stud as the blade passes shoulder level, lands near contact (OBS: pass lands as the blade reaches long point). Right foot toes point 15 deg right of aim |
| Knees | Rear knee loads 10 deg flex in Antic; front knee extends then absorbs at landing |
| Pelvis yaw | pelvis rotates right to load, **+14** at cocked; sweeps to **-22** at end (through aim). Yaw peaks velocity at 0.20 to 0.24 s |
| Torso | Yaw +22 at cocked (leads from the pelvis by 0.02 s lag), sweeps to -30 at end; pitch 0 to +14 (forward fold) through contact; lateral lean left 6 deg at end |
| Shoulders | Right shoulder abducts/raises to about 150 deg at cocked, then adducts across the chest; left shoulder pulls back for balance |
| Arms | Right elbow bent about 110 deg at cocked (hilt over shoulder), extends to 25 deg at contact, 15 deg at end |
| Hands | Wrist cocked back 25 deg at W1, snaps forward through contact (adds 10 to 15 deg of tip speed in the last 0.04 s) |
| Weapon path | W0 ready (from idle) hilt (0.8, 1.0, -0.9) / tip (0.7, -0.4, -3.6) edges up/down. **W1 cocked (Vom Tag right)** hilt (1.2, 2.3, -0.2) / tip (1.0, 4.8, 1.6) [blade up and behind the head, tip behind the head], edge L facing forward. **W2 mid** hilt (0.9, 2.0, -1.3) / tip (0.7, 3.0, -4.2). **W3 contact** hilt (0.2, 1.6, -1.7) / tip (-0.9, 0.9, -4.7), long edge down-left. **W4 end (Wechsel low-left)** hilt (-0.5, 0.7, -1.0) / tip (-2.2, -0.7, -3.6) |
| Server SWEEP | azimuth **+55 -> -45** (starts upper right, crosses to left), reach **5.0 studs** from pelvis, vertical band y +2.4 down to y -0.4 (diagonal), width as per the hitbox shape |
| Recovery endpoint | Wechsel / Nebenhut-left: blade low left, weight 60 percent on the front (right) foot, torso angled -22 |
| Cancel windows | Chain input accepted from contact+0.04 s to end; **early chain** (L2) at 0.34 (start of recovery) preferred; **roll cancel** from 0.46 s (late recovery 60 percent) |
| Next | L2 (rising return, continues from low-left, start velocity inherited), roll, heavy |
| Stamina/damage | 1.0 / 1.0 |

Satisfying: the raise is the readable telegraph (0.12 s, clearly over the head), the cut is the "whoosh", the hitstop lands on the shoulder/head line. Effective: diagonal covers both a high-left and a low-right opponent; 5.0 reach is just beyond the first-contact distance, the pass-step keeps closing.

#### B1.2 L2: Rising return cut (Unterhau from Nebenhut-left), low left to high right

| Item | Value |
|---|---|
| Technique | Unterhau (rising diagonal), starts from the L1 end pose |
| Timeline S/A/R | **0.16 / 0.14 / 0.34** = 0.64 s (shorter S because the pose is inherited) |
| Clip contact | t = 0.21 |
| Phase % | Antic 0 to 8 (0.05 s, tiny "cross load", mostly the inherited pose) / Accel 8 to 33 / Contact 33 to 38 / Follow 38 to 50 / Recovery 50 to 100 |
| Curve | No re-anticipation: ease-in from the L1 follow-through; peak velocity 60 percent through; ends fast ease-out into a high stop |
| Root in clip | 0.4 stud forward; travel step 0.8 stud (gather step) |
| Feet | Left (rear) foot gathers toward the right foot (gathering/compass step), weight moves from front to centre, then onto the new rear foot at end |
| Knees | Both extend 8 deg through contact (rising motion) |
| Pelvis | Yaw -22 (inherited) to **+26**, sweeping right; slight rise 0.1 stud |
| Torso | Yaw -30 to +34, pitch +14 to -4 (extends upright, mild lean back at end) |
| Shoulders / arms | Right shoulder drives up and across, elbow 25 deg at contact, 70 deg at end (hand to temple, Ochs) |
| Hands | Wrist curls up (radial to ulnar) 20 deg through contact, thumb side leading, short edge/back edge rising [Unterhau uses the long edge in HEMA; keep L edge] |
| Weapon path | W0 = L1 end hilt (-0.5, 0.7, -1.0)/tip (-2.2, -0.7, -3.6). W1 small load hilt (-0.7, 0.6, -0.6)/tip (-2.4, -0.4, -3.1) (only 0.04 s). **W3 contact** hilt (0.3, 1.2, -1.6)/tip (1.3, 2.0, -4.6). **W4 end (Ochs-right)** hilt (1.1, 2.0, -0.9)/tip (1.6, 3.5, -3.4), blade angled up-forward, point toward the target's face |
| Server SWEEP | azimuth **-45 -> +55**, reach 4.8 studs, band y -0.4 to y +2.6 (rising) |
| Recovery endpoint | Ochs-right: hilt at the right temple, point forward-up; weight on the right foot ready for a thrust or a Vom Tag raise |
| Cancel windows | Chain to L3 from 0.34; roll cancel from 0.46 |
| Next | L3 (thrust from Ochs, or overhead variant), heavy |
| Stamina/damage | 0.9 / 0.9 (cheaper, faster) |

Alternate L2b (variety, [INF]): **horizontal Mittelhau** (right to left across the chest from the L1 end is a "second diagonal", so use a left-to-right horizontal returning from low-left). Use L2 rising as default; L2b if the content wants a flatter cleave. Mittelhau is deflectable (flat path), so keep reach 4.4 and sweep +50 -> -50.

#### B1.3 L3: Committed finisher, lunge thrust (Stoss from Ochs)

| Item | Value |
|---|---|
| Technique | Passing-step thrust from Ochs-right (Longpoint) [OBS shape; Fiore/Liechtenauer thrust from Ochs] |
| Timeline S/A/R | **0.26 / 0.16 / 0.46** = 0.88 s |
| Clip contact | t = 0.34 (mid Active, point at full extension) |
| Phase % | Antic 0 to 20 (draw back 0.18 s) / Accel 20 to 38 / Contact 38 to 45 / Follow 45 to 60 / Recovery 60 to 100 |
| Curve | Anticipation draw eases in slow (0.18), 0.02 s hold (the "tell"), then linear-to-sharp acceleration, thrust peak velocity at 0.32; slow settle on recovery (committed) |
| Root in clip | 0.9 stud forward lean/step (limit 1.0). **Travel step: 2.5 studs lunge** (authored separately, starts at 0.22, ends 0.34) |
| Feet | Rear (left) foot loads (heel down, 12 deg knee flex), right foot drives forward in a long passing/lunge step, knee ahead of toes; rear foot slides, rear leg extends straight |
| Knees | Right knee flexes 40 deg at landing; left leg extends |
| Pelvis | Yaw +10 (loaded back) to -6, pitch drops 6 deg forward; pelvis lowered 0.25 stud |
| Torso | Yaw +16 to -8; pitch +20 forward; lateral lean right 4 deg |
| Shoulders / arms | Right shoulder protracts, elbow 100 deg to 8 deg (full extension at contact); left arm sweeps back for counter-balance |
| Hands | Wrist neutral; thumb on top of the hilt; edges L/S horizontal at contact |
| Weapon path | W0 = L2 end. **W1 drawn** hilt (1.0, 2.0, -0.3)/tip (0.8, 2.5, -3.4) (hilt at the right ear, point toward the target). **W3 contact** hilt (0.3, 1.6, -2.6)/tip (0.1, 1.7, -5.8) (full extension, point at upper chest height). **W4 end** hilt (0.3, 1.2, -2.4)/tip (0.0, 0.2, -5.6) (point drops 0.5 stud: weight carried through) |
| Server SWEEP | azimuth **+8 -> -8** (narrow), reach **6.2 studs**, thin capsule, y +0.8 to +2.0 |
| Recovery endpoint | Deep lunge; the wind-down is the slowest part (0.30 s hold, then shoulders rise). Vulnerable, deliberately |
| Cancel windows | Roll cancel from 0.62 (late, 50 percent of recovery). No chain beyond L3; returns to idle blend at 0.88 |
| Next | Roll (late), backstep, idle |
| Stamina/damage | 1.3 / 1.4 (finisher) |

L3 variant **L3b: overhead (Scheitelhau) finisher** for variety [INF]: S 0.28 / A 0.14 / R 0.48; W1 hilt (1.0, 2.8, -0.1)/tip (0.9, 5.4, 1.6) (from Ochs raise, Vom Tag centred), contact hilt (0.2, 1.3, -1.8)/tip (0.1, 0.0, -4.9) (vertical), W4 hilt (0.2, 0.9, -1.4)/tip (0.1, -1.0, -4.5) (Alber, point down); sweep **+10 -> -10**, reach 5.0, y +3 to -1 (vertical band). Same chain slot as L3; the content picks by data.

#### B1.4 Heavy: Lunging overhead cleave (gathered Scheitelhau)

| Item | Value |
|---|---|
| Technique | Scheitelhau with a gathering then passing step; "Oberhau, maximum reach, predictable line" [OBS] |
| Timeline S/A/R | **0.42 / 0.18 / 0.62** = 1.22 s |
| Clip contact | t = 0.52 |
| Phases | Antic 0 to 30 (0.37 s: sword rises overhead, rear foot loads) / Accel 30 to 40 (0.12 s, very fast) / Contact 40 to 45 / Follow 45 to 60 / Recovery 60 to 100 |
| Curve | Slow ease-in raise (0.30 s), 0.05 s hold at the apex (clear telegraph), cubic acceleration 0.12 s, hard stop; slow recovery |
| Root in clip | 0.8 stud; **Travel 2.0 studs** (0.40 to 0.52) |
| Feet/knees | Gather (rear to front) in Antic with a 15 deg knee flex; right foot lunges at 0.40; rear leg locks at contact |
| Pelvis | Yaw +8 to -4; pitch drop 10 deg; lowered 0.3 stud |
| Torso | Pitch -12 (lean back) at the apex to +32 (fold forward) at contact; yaw +10 to -6 |
| Shoulders/arms | Both shoulders flex to about 170 deg at the apex; elbows 90 deg to 15 deg; left hand joins (grasps the pommel) for the downstroke at 0.38 (visible transition 1H to 2H "commit") |
| Weapon path | W1 apex hilt (0.6, 3.2, -0.1)/tip (0.5, 5.6, 2.4) (blade nearly vertical-back); W3 contact hilt (0.1, 1.4, -1.9)/tip (0.0, -0.2, -5.0); W4 hilt (0.1, 0.8, -1.5)/tip (0.0, -1.1, -4.6) |
| Server SWEEP | azimuth **+12 -> -12**, reach **6.0**, tall vertical band y +3.2 to -1.2 (narrow, high damage) |
| Recovery | Alber low; 0.25 s stuck pose, then rise |
| Cancel | Roll from 0.95 s (late recovery only) |
| Stamina/damage | 2.0 / 2.0 |

### B2. SWORD, TWO-HAND GRIP (Z toggles grip; more body, same vocabulary, slightly slower, heavier)

Both hands on the hilt: left hand 0.5 stud behind the right along the grip (the left hand is at the pommel). Hilt waypoint = right (upper) hand; center line closer to x=+0.4.
Light differences vs 1H: S +0.04, the pelvis/torso yaw amplitudes x1.3, arm share lower, the blade path more vertical (Elden Ring 2H lights are "diagonal and vertical" [OBS]), damage x1.2, stamina x1.15.

| Move | S/A/R | Technique | Key waypoints (hilt / tip) and sweep |
|---|---|---|---|
| **2H-L1 Diagonal** | 0.24 / 0.14 / 0.36 = 0.74 | Zornhau, full-body | W1 hilt (0.9, 2.4, -0.1)/tip (0.8, 4.9, 1.5); W3 hilt (0.1, 1.5, -1.7)/tip (-1.0, 0.6, -4.7); W4 hilt (-0.4, 0.8, -1.1)/tip (-2.0, -0.8, -3.7). Sweep +50 -> -45, reach 5.0. Pelvis yaw +18 -> -26, torso +28 -> -36 |
| **2H-L2 Rising reverse** | 0.20 / 0.14 / 0.36 = 0.70 | Unterhau, both hands | W0 low-left; W3 hilt (0.3, 1.2, -1.6)/tip (1.3, 2.0, -4.6); W4 hilt (0.9, 2.1, -0.9)/tip (1.3, 3.8, -3.3). Sweep -45 -> +50, reach 4.8 |
| **2H-L3 Vertical chop finisher** | 0.30 / 0.16 / 0.52 = 0.98 | Oberhau/Scheitelhau (vertical) with passing step, ends Alber | W1 hilt (0.7, 2.9, -0.1)/tip (0.6, 5.5, 1.6); W3 hilt (0.2, 1.4, -1.8)/tip (0.1, -0.1, -4.9); sweep +10 -> -10, reach 5.1. Travel 1.5 studs |
| **2H-Heavy Zwerchhau (horizontal)** | 0.46 / 0.22 / 0.64 = 1.32 | Wide horizontal cut right to left, thumb-on-flat "helicopter" [OBS name, INF motion], then the rising diagonal return as an optional second input (Elden Ring 2H heavy = horizontal then rising diagonal [OBS]) | W1 hilt (1.2, 1.5, 0.5)/tip (2.6, 1.7, 3.5) (blade horizontal behind the right); W3 hilt (0.1, 1.6, -1.4)/tip (0.0, 1.6, -4.6); W4 hilt (-1.0, 1.5, -0.5)/tip (-3.1, 1.4, -2.9). Sweep **+75 -> -75**, reach 5.2, band y +0.8 to +2.2. Pelvis yaw +30 -> -45, torso +38 -> -55 |

Each 2H move follows the same chain rules as 1H; the sword carry in 2H is Ochs/Pflug (see C). Cancel: roll from 60 percent of recovery. Next compatible: any 2H light, heavy, roll. Grip toggle (Z) is allowed only in idle/walk; a mid-chain toggle is not allowed.

### B3. GREATSWORD (two hands, lever length 6.4; lower (main) hand = hilt waypoint)

Greatsword principles: (1) Long lever: tip speed comes from pelvis/torso rotation and a big step, hands are far apart (upper hand about 0.9 stud above lower) and act as a fulcrum pair. (2) Anticipation is a **wind-up with the whole body** (back foot loads), not a sword raise only. (3) Strike window is extremely short (Active clip contact about 3 frames), but the heavy follow-through is long (blade slows over 0.25 s). (4) Hyper armor from 60 percent of startup to the end of Active; there is no cancel except the very last recovery frames (final 10 percent) which blend to locomotion only (no roll). (5) Blade carries momentum: the end pose is **not** a pose the blade rests in; it is a pose the blade is still travelling through, which the next move picks up (momentum inheritance).

#### B3.1 L1: Diagonal chop (Zornhau, right shoulder to low left)

| Item | Value |
|---|---|
| Timeline S/A/R | **0.34 / 0.20 / 0.52** = 1.06 s |
| Clip contact | **t = 0.41** (Active window 0.34 to 0.54; contact 0.07 in) |
| Phase % | Antic 0 to 22 (0 to 0.23 s) / Accel 22 to 38 (to 0.40) / Contact 38 to 42 / Follow 42 to 57 / Recovery 57 to 100 |
| Curve | Wind-up ease-out into the cocked pose (0.20 s) with a 0.05 s settle; acceleration cubic ease-in 0.14 s; contact; follow-through decelerates over 0.20 s (blade drags the torso: the blade appears heavier than the body) |
| Root in clip | 0.6 stud; **Travel 1.5 studs** (0.24 to 0.40) |
| Feet | Weight onto the rear (left) foot at wind-up, heel down; right foot steps forward-right 1.0 stud, lands at contact; front toe 20 deg right |
| Knees | Both flex 20 deg (wind-up), then extend and the front knee absorbs landing 25 deg flex |
| Pelvis | Yaw +24 (loaded) to **-36** at end; pelvis drops 0.2 stud at landing |
| Torso | Yaw +34 to -48; pitch +8 to +24; lateral lean left 10 deg at end |
| Shoulders | Both flex/abduct to about 160 deg at cocked, drive down and across with the torso; the upper hand leads the lower by 0.03 s in the first phase of the swing |
| Arms | Elbows 100 deg at cocked, 30 deg at contact (both), 20 deg at end |
| Hands | Hands apart 0.9 stud on the grip; the wrist roll is delayed: the blade arrives at contact 0.03 s after the hands |
| Weapon path | W0 idle carry (see C); **W1 cocked** hilt (1.0, 2.2, 0.2)/tip (0.4, 7.0, 4.0) (blade raised high behind the right shoulder, long edge forward). **W2** hilt (0.8, 2.1, -1.2)/tip (0.6, 4.6, -6.6). **W3 contact** hilt (0.1, 1.5, -1.6)/tip (-1.6, 0.3, -7.5). **W4 end** hilt (-0.9, 0.6, -0.9)/tip (-4.3, -1.0, -5.8) |
| Server SWEEP | azimuth **+60 -> -55**, reach **7.3 studs** (tip), mean band y +3 to -1 |
| Recovery endpoint | Blade low-left (Nebenhut-left), body turned -36, blade still travelling slightly (0.1 stud/frame decay) |
| Cancels | Chain input window opens at contact+0.08 s; the chain to L2 happens at 0.54 (start of recovery) if input was buffered; **no roll cancel**; locomotion blend from 0.95 s |
| Next | L2 (inherits the blade velocity, no raise), Heavy |
| Stamina/damage | 1.6 / 1.7 |

#### B3.2 L2: Rising reverse chop (low-left to high-right Unterhau)

| Item | Value |
|---|---|
| Timeline S/A/R | **0.30 / 0.20 / 0.50** = 1.00 s (S shorter than L1: blade is already moving) |
| Clip contact | t = 0.36 |
| Phase % | Antic 0 to 14 (0.14 s, a small hip counter-load + the blade settling down further) / Accel 14 to 36 / Contact 36 to 40 / Follow 40 to 58 / Recovery 58 to 100 |
| Curve | The blade first drops 0.4 stud (preload) and then rises (ease-in); strong deceleration on the high end |
| Root in clip | 0.5 stud; Travel 1.0 stud; rear foot passes (the left foot) forward 0.7 stud (a passing step that reverses the stance) |
| Pelvis | Yaw -36 to **+40**; torso -48 to +52, pitch +24 to -8 (lifts the chest) |
| Arms / shoulders | Shoulders extend up and across; elbows 25 to 60 deg |
| Weapon path | W0 = L1 end. W1 preload hilt (-1.1, 0.5, -0.7)/tip (-4.5, -1.4, -5.5). **W3 contact** hilt (0.4, 1.1, -1.5)/tip (2.0, 1.6, -7.4). **W4 end** hilt (1.4, 2.2, -0.4)/tip (2.6, 7.2, -3.3) (blade vertical high on the right side, "up and over the shoulder": primed for L3 overhead) |
| Server SWEEP | azimuth **-55 -> +60**, reach 7.2, rising band y -1 to +3 |
| Cancels | Chain to L3 at 0.50; none else; locomotion blend 0.90 |
| Next | L3 overhead smash, Heavy |
| Stamina/damage | 1.5 / 1.6 |

#### B3.3 L3: Overhead smash (Scheitelhau, finisher)

| Item | Value |
|---|---|
| Timeline S/A/R | **0.50 / 0.20 / 0.70** = 1.40 s |
| Clip contact | t = 0.60 (ground strike) |
| Phase % | Antic 0 to 25 (0 to 0.35 s: blade rises to above the head, rear foot loads) / Accel 25 to 40 (to 0.56, cubic, very fast last 0.10 s) / Contact 40 to 44 / Follow 44 to 50 / Recovery 50 to 100 |
| Curve | Slow ease-in raise (0.30 s), 0.06 s hold at the apex (the tell and the hyper-armor start), fast fall, hard stop at the ground (hit stop), long settle (blade wedged: 0.30 s) then a slow lift |
| Root | 0.9 stud in clip; **Travel 2.2 studs** (0.40 to 0.56) |
| Feet | Gather step (rear foot to the front) in the Antic, right foot drives forward at 0.44, both feet planted at contact; heels light at the apex (rising on toes, 0.1 stud) |
| Knees | Flex 25 deg at the apex (load); extend and absorb 35 deg at contact |
| Pelvis | Yaw +6 to -6; pitch drop 12 deg, lowered 0.4 stud |
| Torso | Pitch -14 (lean back at the apex) to +38 (fold forward); no yaw (symmetrical commit) |
| Shoulders/arms | Both shoulders flex to 175 deg (arms vertical) at the apex; elbows 80 deg to 12 deg |
| Hands | Hands apart 0.9 stud; the lower hand drives down, the upper hand pulls the pommel back 0.2 stud at 0.50 to snap the blade |
| Weapon path | W1 apex hilt (0.5, 3.2, 0.6)/tip (0.3, 7.4, 4.6). **W3 contact** hilt (0.0, 1.0, -2.0)/tip (0.0, -0.8, -8.2) (tip at ground level, 6.2 to 8.2 studs ahead; scale reach by the ground). **W4** hilt (0.0, 0.6, -1.8)/tip (0.0, -1.0, -8.0) |
| Server SWEEP | azimuth **+14 -> -14** vertical plane, reach **8.0**, ground effect (a small radial 2.0 stud shock optional, content-driven) |
| Recovery | The blade is lodged; long, readable window (0.30 s) is the punish window. |
| Cancels | No cancel; locomotion blend from 1.25 s. Slow forward stumble not permitted |
| Next | Idle, locomotion only |
| Stamina/damage | 2.0 / 2.4 |

#### B3.4 Heavy: Wide cleave (horizontal sweep; Elden Ring 2H greatsword heavy = horizontal sweep [OBS])

| Item | Value |
|---|---|
| Timeline S/A/R | **0.62 / 0.26 / 0.84** = 1.72 s |
| Clip contact | t = 0.78 (centre of the swing, Active window 0.62 to 0.88) |
| Phase % | Antic 0 to 30 (0 to 0.52 s) / Accel 30 to 44 (to 0.76) / Contact 44 to 50 / Follow 50 to 62 / Recovery 62 to 100 |
| Curve | Torso corkscrews back (0.45 s, ease-out), the 0.07 s hold (the fully loaded, readable telegraph), then the whole body unwinds (feet first) with cubic ease-in; the blade lags 0.05 s behind the torso; deceleration is long (0.24 s), 15 to 20 deg of overswing |
| Root | 0.9 stud in clip; **Travel 1.8 studs** (0.56 to 0.78) with a pivot of 70 degrees about the right foot |
| Feet | Rear foot loaded and turned (heel pivot), the front foot steps right-back to set the base, pivot on the ball of the right foot during the sweep, left foot steps through to the end: a full "unwind", the feet are the first links to move at 0.56 |
| Knees | Right knee 30 deg flex at load, extends at 0.62; left knee dips at end |
| Pelvis | Yaw **+55 -> -75** (130 deg unwind) |
| Torso | Yaw **+75 -> -100** (175 deg), pitch +10 constant; lean left 12 deg at end |
| Shoulders/arms | Arms extended nearly straight (elbows 25 deg) through the sweep: the arms are the stiff link, the torso drives them |
| Hands | Hands apart 0.9 stud; the wrists lag (hands lead, blade trails by 15 deg until 0.72, then catches up) |
| Weapon path | W1 loaded hilt (1.4, 1.4, 0.9)/tip (3.6, 1.8, 6.0) (blade horizontal behind and to the right, flats up/down). **W2** hilt (0.8, 1.5, 0.0)/tip (2.8, 1.5, -5.6). **W3 contact** hilt (0.0, 1.5, -1.4)/tip (0.0, 1.5, -7.8) (blade crossing straight ahead). **W4 end** hilt (-1.2, 1.5, -0.3)/tip (-6.0, 1.3, -3.2) (blade to the left, still moving) |
| Server SWEEP | azimuth **+100 -> -100** (200 deg), reach **7.6**, band y +0.6 to +2.4. Hits everything in the arc; poise damage high |
| Recovery | Long. The overswing settles to a low guard over 0.35 s; the vulnerable window is the last 0.4 s |
| Cancels | None. Locomotion blend from 1.60 s |
| Stamina/damage | 2.2 / 2.4 poise high |

**Heavy variant H2: Slam** (the "one-hand heavy" in Elden Ring = overhead slam [OBS]) for variety: S 0.70 / A 0.16 / R 0.90 = 1.76. A leaping-feel overhead with ground shock radius; shares the L3 waypoints with a rear-foot step. Use this as the **charged heavy** (hold to increase S hold, release, then the same Active; charged hold is in the Antic apex, not in the clip).

### B4. Cancel/next matrix (summary)

| From | Chain | Roll cancel | Heavy | Locomotion |
|---|---|---|---|---|
| Sword L1/L2 | next light | from 60 percent of recovery | yes (after L1, L2) | at 100 percent (0.68 s) |
| Sword L3 | none | from 50 percent of recovery | none | at 100 percent |
| Sword heavy | none | from 75 percent of recovery | none | at 100 percent |
| Greatsword L1/L2 | next light, heavy | none | yes | from 90 percent |
| Greatsword L3 | none | none | none | from 90 percent |
| Greatsword heavy | none | none | none | from 93 percent |

---

## C. Weapon-aware locomotion (upper-body only; no leg changes)

All carries are upper-body poses driven on the arm/torso layer on top of the existing locomotion legs. Allowed motion: torso lean, shoulder, elbow, wrist. Blade velocity should never be instant: spring-damp the blade (stiffness lag about 0.06 s) so the weapon "has mass" [INF]. Neutral carry: **edges point at head and feet; flats face left and right**.

Weapon-aware principle [INF]: locomotion is the "carry" layer; weight shows as secondary lag, not as slower arms.

### C1. SWORD

| State | Pose / behaviour (hilt / tip), edge | Notes |
|---|---|---|
| **Idle (1H)** | hilt (0.8, 0.8, -0.6)/tip (0.7, -0.6, -3.5) (Pflug-low: point forward-down), edges up/down, left hand relaxed at the hip. Breath bob 0.04 stud, 3.2 s cycle | Right shoulder 8 deg forward |
| **Idle (2H)** | hilt (0.5, 1.2, -0.9)/tip (0.4, 3.0, -3.7) (Ochs/Pflug mid: point forward-up 30 deg), both hands on the grip (left hand 0.5 stud behind the right) | |
| **Walk** | Idle pose with a counter-sway: the tip arcs 0.25 stud laterally against the stride, torso lag 0.05 s; left arm swings freely 20 deg | |
| **Backward** | Blade point rises 0.3 stud (guarded): hilt (0.8, 1.0, -0.8) | slight lean 4 deg |
| **Strafe** | Blade shifts toward the strafe side by 0.2 stud and the blade yaws 6 deg into the direction | |
| **Run** | Hilt (0.9, 0.9, -0.3)/tip (1.3, 0.2, 2.6): blade points back and slightly out (back-low carry), edges up/down, the right arm held back with a 30 deg elbow bend, left arm pumps. Bob 0.06 stud | |
| **Sprint (flipped, blade behind to the side)** | hilt (1.0, 0.9, 0.1)/tip (1.9, 0.4, 3.1) (trailing back-right and 10 deg down), **flipped**: edge up, blade extended behind like a flag; torso lean forward 14 deg; left arm pumps fully; trailing tip streams 0.15 stud lag, small lateral flutter 0.1 stud at stride rate. [INF game convention; OBS-weak historically] | the "sprint carry" |
| **Sprint stop** | Over 0.18 s: the blade swings forward and settles into the idle pose with an overshoot of 0.3 stud (inertia), torso lean 14 to 0; the left arm drops | |
| **Turn** | Hilt follows the hip; the tip leads by 0.06 s (the blade trails the turn: the "tip drag") | |
| **Jump start** | Both arms lift 15 deg (counter), blade tip swings back 0.3 stud | |
| **Fall** | Hilt (0.9, 1.4, -0.5)/tip (0.9, 3.2, -2.6) (blade up in front, guard), left arm out 20 deg | |
| **Landing** | Torso drops 0.15 stud, blade **settles after the body**: the tip dips 0.6 stud 0.06 s later, rebounds, settles by 0.22 s | weapon follows the body |
| **Roll** | Blade tucked: hilt (0.7, 0.8, -0.3)/tip (0.4, 0.2, 2.4) (point back, flats), then to idle with a 0.15 s settle at the exit | |
| **Backstep** | Blade raised in guard hilt (0.8, 1.2, -0.9)/tip (0.7, 2.6, -3.8); arms contract 0.2 stud | |
| **Equip** | From a hip/back sheath slot: hand to the hilt 0.12 s, draw along the scabbard line 0.14 s, a 0.08 s flourish to idle pose (total 0.34 s) | Draw tip path ends in W0 so the first attack can go from it |
| **Unequip** | Reverse, 0.30 s; the blade at the hilt, the point guided to the scabbard mouth, then in | |

### C2. GREATSWORD

| State | Pose / behaviour | Notes |
|---|---|---|
| **Idle** | Two hands, **over-shoulder rest**: hilt (0.9, 1.3, -0.4)/tip (0.8, 5.0, 4.7) (blade resting on the right shoulder rising behind), edges up/down, left hand 0.9 stud above the right on the grip. [OBS: carried across the shoulder; INF numbers] Alternative idle: low guard hilt (0.6, 0.9, -0.7)/tip (0.4, -0.9, -6.5), chosen when locked on | Breath bob 0.05 stud, 4 s cycle |
| **Walk** | Shoulder rest with a 0.35 stud tip sway against the stride; shoulders 4 deg roll | |
| **Backward** | Blade guards: the tip lowers to hilt (0.7, 1.1, -0.9)/tip (0.5, 0.6, -6.4) 0.2 s ramp | |
| **Strafe** | Tip yaws 8 deg to the strafe side | |
| **Run** | Over shoulder: hilt (0.9, 1.2, -0.2)/tip (1.0, 4.0, 5.2); the weight appears via a 0.08 s tip lag on each footfall | |
| **Sprint (behind or over the shoulder)** | Option **A, behind low**: hilt (1.0, 1.0, 0.2)/tip (2.0, 0.6, 6.2) (blade streamed behind to the right, point down 5 deg); Option **B, over the shoulder**: hilt (0.9, 1.2, 0.0)/tip (1.2, 3.2, 5.6). Recommended A for the sprint (steady camera, flag silhouette), B for walk/run. Torso lean 18 deg; both hands remain on the grip | |
| **Sprint stop** | 0.28 s: blade carried forward, the tip overshoots the shoulder rest by 0.8 stud and settles in 0.35 s: the stop is not instant (heaviness) | |
| **Turn** | Lag 0.10 s: the blade trails 12 deg behind the torso | |
| **Jump start** | Blade lifts 0.5 stud with the shoulders, then trails | |
| **Fall** | Blade rises above/behind: hilt (0.9, 1.5, 0.0)/tip (0.8, 5.2, 4.0); the arms hold | |
| **Landing** | Torso drops 0.25 stud, the blade settles later: tip dips 1.2 studs 0.08 s after the body, rebounds, settle 0.35 s; no input-lock | |
| **Roll** | Blade tucked behind the shoulder: hilt (0.8, 0.9, -0.2)/tip (0.6, 2.4, 6.0) | |
| **Backstep** | Blade rises to guard, tip 2.0 studs ahead and up | |
| **Equip** | Unsling over the shoulder: hand to the grip 0.14 s, pull out 0.2 s, hoist to the shoulder rest 0.2 s (total 0.54 s) | |
| **Unequip** | Hoist to the back sling, 0.5 s | |

---

## D. DRAFT specs (not in current scope)

All are design intents [INF]; none are implemented and none need approval now.

1. **Running attack (sword)**: Trigger from sprint with L (light). Inherit the sprint momentum: the blade carried behind swings **forward-up over the shoulder** into a diagonal cut (no stop): S 0.26, A 0.14, R 0.46. Travel 3.0 studs carried by the sprint speed; waypoints: sprint carry -> W1 (1.2, 2.2, 0.1)/(1.1, 4.6, 1.4) -> contact (0.2, 1.5, -1.7)/(-0.9, 0.8, -4.7); sweep +45 -> -40. (ER running light: horizontal 1H, downward 2H [OBS].) Recovery is a skid stop.
   **Running attack (greatsword)**: from sprint, an overhead-rising cleave: Dark Souls 3 running R1 is 36 f startup, 18 f recovery with hyper armor [OBS]; S 0.40, A 0.20, R 0.60; the blade from "behind-low" arcs up and over, contact hilt (0.1, 1.3, -1.8)/tip (0.0, 0.2, -7.8). Sweep +25 -> -25.
2. **Jump attack**: Dark Souls 3 jumping attack 60 f startup, 38 f recovery [OBS]; ER jump heavy = downward slam [OBS]. [INF] Sword: S 0.26 A 0.12 R 0.40; blade raised at the jump apex, an overhead cut as the fall begins, contact at the lower 40 percent of the descent; landing absorbs. Greatsword: S 0.50 A 0.14 R 0.70 slam, with a landing shock radius.
3. **Jump-dash attack**: forward dash at the apex (travel 4 studs) with a lunge thrust (sword) or low sweeping cleave (greatsword); only for sword.
4. **Rolling attack**: ER rolling attack = thrust [OBS], DS3 Claymore rolling R1 thrust 36 f startup, 24 f recovery [OBS]. [INF] Sword: exit of the roll into a rising Unterhau (blade tucked low, then rising). Greatsword: a thrust (roll exit, travel 2 studs) or a low sweep.
5. **Weapon-specific roll style**: Sword: **compact tuck-roll** (0.5 s, i-frames 0.04 to 0.28, blade tucked behind). Greatsword: **long, slower, lower roll** (0.6 s, i-frames 0.06 to 0.30, travel -0.5 studs shorter, the blade carried over the shoulder), no cancel out of attacks. The sword can roll-cancel its late recoveries; the greatsword cannot.

---

## E. Satisfying vs effective

| Attack | Satisfying (feel) | Effective (spacing, commitment, counterplay) |
|---|---|---|
| Sword L1 diagonal | Raise-and-cut read in the silhouette; "whoosh" on the strongest part of the arc; 0.05 s hit stop | Reach 5.0; covers high-left to low-right; reduced commitment (0.34 recovery) so the player can chain; counter: back off or sidestep (diagonal sweep leaves the centre line) |
| Sword L2 rising | Flows out of L1; the hit "lifts" the target | The tight, cheaper cut; can be rolled out of late; counter: roll through |
| Sword L3 thrust | A visible "tell" (draw to the ear), then the lunge | Longest reach (6.2), narrowest arc; punishable (R 0.46): the big commitment; counter: sidestep (arc is 16 degrees) |
| Sword heavy overhead | Longest telegraph: highest raise | Narrow, high damage; counter: sidestep; baited by the player |
| 2H sword | Body-driven, heavier; the Zwerchhau heavy is a wide, scary cut | Wider arc than 1H; no shield; slower to roll |
| Greatsword L1/L2 | Heavy lever, the blade drags; contact "thud" | Reach 7.3; hyper armor; recovery cannot be rolled out of: the commitment is what balances; counter: backstep beyond the blade 7.4 studs, or roll through at the right moment |
| Greatsword L3 smash | The apex "tell", ground strike with the hit stop 0.12 s, debris | Longest recovery (0.70): punish window 0.30 s; narrow lateral arc |
| Greatsword heavy cleave | A 200 deg sweep, the whole body unwinds; screen shake small | Punishes surrounding enemies; 0.62 s telegraph; roll through at the last 0.1 s of startup (counter), the recovery 0.84 s is the cost |

Readability rule [INF]: every attack has a still frame of at least 0.04 to 0.06 s at the apex; the silhouette (blade overhead, blade behind-right horizontal, blade drawn at the ear) uniquely identifies the attack type 0.15 s or more before the Active window.

---

## F. Open questions

1. Real weapon mesh lengths for the sword and the greatsword (waypoints assume 3.2 and 6.4 studs). Confirm and rescale.
2. Do 1H and 2H sword share one chain (a toggle mid-chain not allowed) or must the 2H chain have its own content ids? This spec assumes separate content with the same slots.
3. Server arc shapes: is a swept capsule/cone enough, or does it need the vertical band (y limits) for the diagonal and rising cuts? The spec gives bands; the server must either honour them or ignore them (flat arcs would reintroduce "flat slash" hit logic).
4. Greatsword hyper armor: is it available in the current damage system? If not, use a damage reduction instead. Not in scope here.
5. Does the sword roll cancel mean the roll i-frames start at the cancel or are the recoveries' remaining frames skipped? Assumed: skipped.
6. Stamina and damage ratios are relationships only; absolute numbers need the balance pass in GameConfig.
7. Is hit stop allowed to freeze the attacker's animation (needs an animation speed channel)? Assumed yes.
8. No sourced data on how Souls games pose the sprint carry; the blade-behind carry is a design choice, not an observation. The owner may prefer a different sprint look after the first in-game review.
9. Left-handed support (mirror) not specified; the asymmetry rules assume a right-handed wielder.

---

## G. Sources (all fetched or returned by search; evidence marked in text)

- Game Developer, Anatomy of an Enemy Attack in Dark Souls 3: https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3
- DS3 Claymore frame data (Fextralife): https://darksouls3.wiki.fextralife.com/Claymore
- Elden Ring wiki.gg Greatswords: https://eldenring.wiki.gg/wiki/Greatswords ; Colossal Swords: https://eldenring.wiki.gg/wiki/Colossal_Swords
- Elden Ring Fextralife Longsword: https://eldenring.wiki.fextralife.com/Longsword
- MoCap Online sword animation guide: https://mocaponline.com/blogs/mocap-news/sword-melee-animation-guide
- GameAnim, For Honor motion matching: https://www.gameanim.com/?p=13538
- Hit stop: https://ken.ieice.org/ken/paper/20230315OCSt/eng/ ; https://bugnet.io/blog/how-to-fix-hitstop-or-freeze-frame-feeling-off
- Wiktenauer Zornhau: https://wiktenauer.com/wiki/Zornhau
- ARMA guards: https://thearma.org/essays/StancesIntro.htm ; ARMA cutting threads: https://www.thearma.org/forum/viewtopic.php?p=40268 , https://thearma.org/forum/viewtopic.php?p=40274
- swordfight.uk principal guards: https://swordfight.uk/principal-guards-of-the-longsword/ ; reversed cuts: https://swordfight.uk/?p=1054
- Scholar Victoria, guards and cuts: https://scholarvictoria.com/2016/02/25/back-to-basics-2-guards-and-cuts/ ; Meyer footwork: https://scholarvictoria.com/2016/02/25/back-to-basics-1-footwork-in-meyer
- Meyer tactics summary: https://science-and-fiction.org/swordfighting/meyer.html
- Academie Duello glossary (steps): https://www.academieduello.com/learn/resources/wiki/glossary/
- Zweihander (Wikipedia): https://en.wikipedia.org/wiki/Zweih%C3%A4nder
- Blade carry on the back (Godinho note): https://bladeforums.com/threads/carrying-a-sword-across-the-back.262341
- Not retrievable as text: Ochs master-cuts PDF https://www.schwertkampf-ochs.de/essays/script_different_mastercuts.pdf (binary); no usable sources were found for Fiore one-handed mechanics, GDC weighty-melee talks, or Souls sprint carry poses (searches returned only general results).
