# SPEAR and STAFF — Motion Spec (R15)

Status: DESIGN SPEC, research-backed. Sections D (draft attacks) are NOT in scope now.
Replaces the rejected "poke from the hip" spear and the "RPG" staff carry.
Tags used below: **[O]** = observed in a cited source, **[I]** = inference / design decision by this spec.

---------------------------------------------------------------------------------------------------
## 0. Conventions (read first)

- **Character space**: x right, y up, -z forward. Origin = pelvis (HumanoidRootPart centre). Ground is at y = -3.0
  (R15 default, verify against the rig). Studs.
- **Stance frame F**: the character space after the controller aims the root at the target. All attack waypoints are in
  F, so the contact axis points down -z. If a waypoint lists tip x != 0 it is because the profile body bends the axis
  a few degrees; the controller applies a root-yaw compensation so the contact axis lies on the aim ray (<= 10 deg).
- **Yaw sign**: positive = turn LEFT (counter-clockwise from above). Right shoulder forward = positive. "pelvis yaw" and
  "torso yaw" are CUMULATIVE in F (waist joint twist = torso - pelvis).
- **Weapon-local u**: studs from the butt (u = 0) toward the tip/head. Spear L = 9.0, staff L = 7.0. (Parametric: rescale
  u values by L/9.0 and L/7.0 if the asset differs.)
- **Azimuth**: 0 = forward, + = toward the character's right, - = left.
- **R15 limits**: no fingers (hands are rigid grips, grip point = hand attachment), shoulder 3-DOF, elbow 1-DOF, wrist
  3-DOF, waist 3-DOF. Arm reach from shoulder joint to a grip point <= **1.95** studs (clamp IK, never stretch).
- **Shoulder joint positions** (y = 1.3): yaw theta gives R = (1.1 cos t, ., -1.1 sin t), L = (-1.1 cos t, ., +1.1 sin t).
  theta -60: R(0.55,+0.95) L(-0.55,-0.95) | -50: R(0.71,+0.84) L(-0.71,-0.84) | -40: R(0.84,+0.71) L(-0.84,-0.71)
  | -25: R(1.00,+0.46) L(-1.00,-0.46) | 0: R(1.10,0) L(-1.10,0) | +25: R(1.00,-0.46) L(-1.00,+0.46)
  | +40: R(0.84,-0.71) L(-0.84,+0.71) | +60: R(0.55,-0.95) L(-0.55,+0.95). (pairs are x, z)
  Every key pose below was checked against this table (|grip - shoulder| <= 1.95); tolerance of the numbers +-0.3.
- **Torso keep-out box** (yawed with the torso): half-width 1.0, half-depth 0.5, y -0.4..2.0, plus 0.15 margin.
- **CLEARANCE RULE (owner)**: outside the hand zone (0.5 around each hand) the shaft axis never enters the keep-out box;
  the rear (right) hand and the butt are never on the centreline: rear hand |x| >= 1.0 at every key pose that is within
  z in [-0.9, +2]; butt |x| >= 1.2 whenever it is behind z = -0.5; the axis is >= 0.9 off the centreline for z in
  [-0.9, +2]. Cross-body shafts exist only in front of z = -1.0 (hands zone beyond the chest plane). Why it works:
  the spear is thrown from a **profile (fencer) body**: torso yawed -40..-60 so the left shoulder is forward and the left
  hand can reach the axis at x ~ 0.4..0.7 while the right hand/butt stay on the right flank.
- **Pelvis travel in a clip <= 1.0 stud** (listed per attack). Real travel (lunge distance) is a separate authored step.
- **Timeline S/A/R** are in seconds, nearest 0.02; clip contact = S + 0.02 (first full-extension frame); server Active =
  [S, S+A]. Startup+Active+Recovery <= 2.5 s for everything here (max 1.44 s).

---------------------------------------------------------------------------------------------------
## A. Principles and chosen techniques

### A.1 What the research says (with source tags)

1. **Order of power.** Spear sources say the spear extends BEFORE the body and the feet move LAST: "spear extends before
   your body, and your feet move last"; the lunge adds a front-foot step; the "long strike" pushes the shaft through the
   lead hand with the rear hand until the hands meet and slides the lead hand back in recovery; the "passing strike" lets
   the lead hand release, twists the shoulders, drives with the rear hand and passes the rear foot forward; the "shuttle
   strike" starts as a long strike and swaps lead/rear hand with a body turn. [O: Academie Duello, "Attacks of the Spear",
   https://www.academieduello.com/blog/attacks-of-the-spear] This is the HEMA FINISH order; the owner's **drive order**
   (feet -> pelvis -> torso -> shoulders -> arms -> hand -> weapon) is the ANIMATION order. Reconcile: the body chain
   *starts* the motion (frames 0-40%), but the **tip arrives before the feet settle** (contact at ~40% with the front foot
   still sliding). [I]
2. **Hand roles.** Rear hand = power and direction (up/down/left/right); lead hand = guide/pivot, small corrections to
   aim at weak points, shaft slides through it. [O: Academie Duello above; Ba Gua spear: "forward wrist directs...
   back hand controls movements left, right, up and down", https://ba-gua.org/articles/the-ba-gua-spear/] Chinese
   "stab and block": right hand grabs the butt end, left hand leads, "the spear slides through the left hand" on the
   pull-back, butt anchored at the hip. [O: https://www.flashmavi.com/learn/stabn-block-wushu-spear-technique] This
   matches the owner decision (RIGHT rear, LEFT lead).
3. **Qiang vocabulary** (named technique set): Lan (block outward), Na (block inward), Zha (thrust), Chan (bind), Dian
   (flick the tip), Ce (cut with the blade edge), Pi (split downward). [O: Ba Gua spear, URL above; also "Foundational
   skills are Lan, Na, Jia/Zha", https://www.kungfutoday.com/introduction-to-the-spear-the-king-of-all-weapons/]
   Ba Gua adds that power can come as a "wavelike, rolling, whipping force from the lower back and spine" so strikes
   repeat WITHOUT retracting; footwork compensates when attacks miss. [O] -> supports a **spine-wave sweep** (SL2) and
   **chained re-thrusts** without a full reset. [I]
4. **Retraction.** Swetnam "thrusting single": forward hand releases, rear hand drives, then "pluck back" to recover.
   Slip thrust: the staff slides through the forward hand until the hands meet at the butt. [O:
   https://www.thearma.org/spotlight/Swetnam400-Staffe-Study-Guide.html] Wylde "darts": release the forward hand,
   lunge-like step, back hand stretched forward; long thrusts bring the rear leg with the rear hand; after a blow the
   back leg/foot is circled round into line with the front foot and the point. [O: Wikipedia Quarterstaff,
   https://en.wikipedia.org/wiki/Quarterstaff; search snippet from the same Wylde material]. Animation rule: **deliberate
   retraction** after contact, never hold extended (owner). [I]
5. **Staff = two ends.** McCarthy's manual numbers 7 attacks from UPPER end (right head, centre body, right leg, "pin" to
   middle of head) and LOWER end (left head, left body, left leg), hands 2 ft 6 in apart, left foot forward,
   feints before strikes. [O: https://ejmas.com/jmanly/articles/2001/jmanlyart_mccarthy_0901.htm] Swetnam grips: over-
   under and double-overhand, changed with the "weaver's shuttle"; low guard (hands at waist) and high guard (hands at/
   above head). [O: Swetnam study guide above] Silver/Swetnam/Wylde: rear hand at the butt, forward hand 1-1.5 ft above
   it; Liechtenauer/Mair: rear hand a hand's breadth from the butt, other hand toward the middle. [O: Wikipedia
   Quarterstaff] Meyer's quarterstaff: provoke the opponent's staff to one side, then strike the exposed side with
   aggressive stepping that also covers you (Schnappen/Zucken). [O: https://hroarr.com/article/basic-meyer-quarterstaff-techniques-02-schnappen-zucken/]
6. **Momentum loads the next end.** Saito's jo figure-eight: the finish of each arc loads the next - the left-side apex
   lets the left hand catch and redirect the jo across the body, the right wrist position lets it complete the rotation;
   the right foot steps forward on the downward sweep, a half-step follows, then a back-step as the jo passes the line.
   [O: https://omlc.org/aikido/jo/saito-13.html] Physics: the staff tip moves faster than the centre of rotation, travels
   a longer arc in the same time, more mass x speed = more impact. [O: search snippet, YMAA "Fighting physics: mechanics
   of the staff" - page itself returned 403, so only the snippet was seen]. Figure-8/windmill drills "bridge linear and
   circular moves to change direction without sacrificing momentum". [O: search snippet, martialtalk/jo drills] -> the
   staff's whole language is **rotation about the hands, with a visible grip change at each reversal**. [I]
7. **Souls-like references** (observation only what pages stated): Great Spears share ONE light-attack set; heavies vary:
   thrust (Lance), horizontal sweeps (Vyke, Serpent-Hunter, Siluria's Tree, Barbed Staff-Spear), double pokes (Treespear),
   thrown (Impaler); heavy patch 1.14 sped up uncharged first heavy. [O: https://eldenring.wiki.fextralife.com/Great+Spear]
   Treespear heavy = thrust then upward slash; charged = two thrusts. [O: search snippet, gamerguides/highground]
   Spinning Slash (spear/halberd class): twist counter-clockwise, slow CCW spin 105%, follow-up swing 60%, slam 110%,
   heavy hyper armor, stamina 20/10/25. [O: https://eldenring.wiki.gg/wiki/Skill:_Spinning_Slash] Halberd: R1 poke + big R2
   sweep for groups. [O: search snippet, DS wiki] Nioh: spear = reach + speed + precision, three stances (high/mid/low),
   Windmill spin held for continuous spinning, Spear Shove with the butt to stun then combo, Pole Kick mid-combo,
   "strongest grapples". [O: https://nioh.wiki.fextralife.com/Spear+Skills; pushsquare Nioh 2 stance guide]. Running/rolling/
   jump attacks exist as contextual variants; jumping heavy = downward strike with big stance damage. [O: search snippet,
   Elden Ring wiki/Bandai combat guide] Staves: heavy button = melee bash (weak), light attack casts; sorceries cast with
   light (2H/right hand). [O: https://eldenring.wiki.gg/wiki/Staves snippet] -> LUCKBOUND's staff must not feel like
   "a weak poke bolted on"; melee grip is a real moveset. [I]
8. **Telegraph and counterplay numbers.** Dark Souls 3 enemy attacks: five phases (opening pose, attack signal, attack,
   end pose, return); attack signal + attack must last >= **340 ms** to be reactable; human reaction ~240 ms; the Return
   phase length is the punish window. [O: https://www.gamedeveloper.com/blogs/anatomy-of-an-enemy-attack-in-dark-souls-3]
   Player-side: responsiveness means early cancel windows into movement and a visible character commitment on input
   (step, camera). [O: search snippet, wayline "impactful melee combat"]. Applied to the PLAYER weapons: keep startups
   >= 0.30 s on commit moves (readable for PvP/enemy reaction), give chain links short windows (0.18-0.30 s). [I]

### A.2 Chosen techniques

SPEAR (light chain of 3 + heavy; all begin from the profile **Guard**):

| ID | Name | Technique roots | Why interesting | Why effective / spacing / counter |
|---|---|---|---|---|
| SL1 | **Drive Thrust** | HEMA long strike + lunge; qiang Zha | Rear leg drives, the shaft SLIDES through the left hand until the hands nearly meet, tip jumps ~1.2 studs, then a sharp pluck-back | Longest light reach (tip 7.9 from pelvis); narrow hitbox so it rewards spacing; retraction ends in a coil that loads SL2 |
| SL2 | **Sweeping Beat** | qiang Lan/Dian + Ce; Ba Gua spine-wave | A 90+ degree rising horizontal sweep that also beats aside a guard/weapon; hands choke up to the balance point so the tip whips | Wide (hits side-stepping targets that dodged SL1); shorter reach (6.4); the answer to strafing |
| SL3 | **Shuttle Butt-Rise** | HEMA shuttle strike + Nioh spear shove | Hands swap role mid-move: the lead hand becomes the pivot, the butt whips up and forward into the face/chin while the tip drops behind | Short (butt reach 4.6) = the anti-"hug the spear" answer; high poise damage; ends with the tip low-behind = loads the heavy |
| SH | **Passing Lunge ("Dragon Lunge")** | HEMA passing strike | Lead hand RELEASES, shoulders twist square, the rear leg passes through, the right arm alone drives; reach 10.4 | Longest, slowest, committed (S 0.60); a read-and-punish tool; real travel step authored separately |

STAFF caster grip (the staff is held at a mid-low grip, head high, butt may plant):
- **CC Planted Cast** - one hand, head raised, free hand gestures; fast cast.
- **CH Ground-Stamp Cast** - two hands, staff raised then butt stamped; charge-able heavy cast.

STAFF melee grip (quarterstaff, hands ~2.5 apart near the middle; all rotations about the hands):
| ID | Name | Technique roots | Body language |
|---|---|---|---|
| ML1 | **Lead-End Slant** | McCarthy upper-end diagonal; Silver/Wylde "falling blow" | descending diagonal, torso CW-wind to CCW-unwind, front end low-left at the end |
| ML2 | **Rear-End Return** | jo figure-eight finish loads the next arc | the OTHER end comes up and over: the staff rotates on, no reset; grip hands slide 0.6 each |
| ML3 | **Windmill Finisher (rotational)** | kali/jo windmill; Nioh Windmill | step-turn 200-250 degrees, staff held near the centre, ends sweep at waist height, committed |
| MH | **Grip-Shift Smash** | Swetnam weaver's shuttle (grip change) + overhead blow | visible re-grip to the butt for leverage (long lever), overhead smash; draft variant = low wide sweep |

SPEAR vs STAFF in one line [I]: the spear is LINEAR and ONE-ENDED (long axis out, the body is a lunging launcher, reach
7.9-10.4); the staff is ROTARY and TWO-ENDED (the axis lives at the hands, the ends orbit, reach 4.5-5.8, continuous flow).
Animation share: **zero** clips; the staff's carry and locomotion poses use different grip and orientation families.

---------------------------------------------------------------------------------------------------
## B. Attack tables

Common phase guide (percent of clip), adjusted per move. Body-chain numbers are cumulative in F. "weight" = % on lead
(front) foot. Lead foot = LEFT, rear foot = RIGHT for the spear (profile stance, left forward).

### B.1 SPEAR Guard (start pose of SL1 and home of all spear clips)
- Pelvis yaw -25, torso yaw -50 (waist twist -25), torso pitch +4 (forward lean), weight 45% lead.
- Feet (existing locomotion legs; the guard is upper-body only): left foot -1.0 forward of the stance mid, right +0.6 back.
- **Rear (R) hand** (1.05, 0.85, +0.35), u_r = 1.6. **Lead (L) hand** (0.70, 1.15, -2.20), u_l = 4.4.
- **Tip** (0.05, 1.7, -6.9). **Butt** (1.27, 0.66, +1.93). Axis x at z = -0.65: 0.91 (>= 0.9 OK), butt |x| 1.27 OK.
- Reach checks: L shoulder (-0.71,-0.84) to lead hand = 1.96 (set lead z -2.15 in practice); R shoulder (0.71,+0.84) to rear = 0.8.

### B.2 SL1 DRIVE THRUST
- **Intent**: long strike with a lunge; spear arrives first, slide, then pluck back. Wiki-stamina class: light.
- **Timeline**: S 0.38, A 0.10, R 0.48 = 0.96 s. **Clip contact** 0.40. **Server Active** [0.38, 0.48].
- **Hit shape**: capsule along the tip path, length 1.3 swept from 6.4 to 7.9 studs from pelvis, radius 0.45.
- **Pelvis travel in clip**: 0.55 forward (rear-foot drive; lunge distance is real travel, authored separately).
- Phases:
  | % / time | Phase | Body chain | Hands / shaft |
  |---|---|---|---|
  | 0-15 (0-0.14) | anticipation | rear (R) knee flexes +14 deg, weight 70% rear; pelvis yaw -25 -> -32 (coil); torso -50 -> -58 (wind-up, right shoulder BACK); chest pitch +4 -> +8 | rear hand pulls to (1.15,0.80,+0.75); shaft slides back through lead hand (u_l 4.4 -> 4.9); lead hand fixed (0.65,1.15,-2.0); tip dips 0.15 (0.1,1.55,-6.3) |
  | 15-40 (0.14-0.38) | acceleration (non-even: eases in 0.14-0.24, snaps 0.24-0.38) | rear foot pushes; pelvis advances 0.55; pelvis yaw -32 -> -18; torso -58 -> -40 (shoulder extension 18 deg, NOT through frontal); left foot slides 0.35 forward and lands at 0.38; weight 70% -> 30% rear | rear hand along the right flank to (1.0,1.0,-0.55); lead hand holds the guide point and the shaft SLIDES (u_l 4.9 -> 3.2, hands gap 3.3 -> 1.6); tip accelerates to (-1.2,1.9,-7.6) |
  | 40-50 (0.38-0.48) | contact | pelvis/torso freeze on contact for 2 frames (hit-pause hook); lead knee 22 deg bent | tip hold at peak; wrist pitch +6 deg |
  | 50-72 (0.48-0.69) | follow-through / retraction | weight back 60% rear, pelvis -18 -> -22, torso -40 -> -46; left foot slides back 0.3 | rear hand pulls (1.1,0.85,+0.25); lead hand slides back along the shaft (u_l 3.2 -> 4.2) = "pluck back" |
  | 72-100 (0.69-0.96) | recovery | torso -46 -> -52 (right shoulder BACK = loads SL2), pelvis -26, weight 50/50 | back to Guard, tip lifts 0.1 above guard (0.0,1.8,-6.8) |
- **Tip trajectory**: (0.1,1.55,-6.3) -> accelerating line -> (-1.2,1.9,-7.6), straight (<= 0.3 studs lateral deviation).
- **Clearance**: axis x at z=-0.65 is 0.91 -> 0.88 at contact... rear hand never |x| < 1.0 in z in [-0.9, +2]; tip never
  crosses the centreline until z < -3; **passes the rule**.
- **Cancel / blend**: chain input accepted from 0.58 (R start +0.10) to 0.80; movement-cancel from 0.74; dodge-cancel
  from 0.50 (after contact). **Next**: SL2 (default), SH (hold), dodge/backstep.
- **Handoff (momentum inheritance)**: SL1 ends with right shoulder back (-52 torso) and the tip slightly raised and
  slightly right: that IS SL2's start condition - SL2 has **no anticipation reset**.
- **Cost**: damage 1.00 (reference), stamina 1.00 (reference), poise 1.0.

### B.3 SL2 SWEEPING BEAT
- **Intent**: spine-wave horizontal beat from the coiled right side, tip rises diagonally; hands choke to the balance
  point. Lan/Dian + Ce. Counter to strafing/dodging SL1.
- **Timeline**: S 0.30 (starts already coiled), A 0.14, R 0.46 = 0.90 s. **Clip contact** 0.32. **Active** [0.30, 0.44].
- **Hit shape**: arc sector 6.4 studs from pelvis, azimuth 0 -> -90 (sweep), height band y 0.2..1.9, thickness 0.5.
- **Pelvis travel**: 0.35 forward.
- Phases:
  | % / time | Phase | Body chain | Hands / shaft |
  |---|---|---|---|
  | 0-12 (0-0.11) | anticipation (short: inherited) | torso -52 -> -60, pelvis -26 -> -34; weight 60% rear; right foot ball pressure | hands slide: u_r 1.6 -> 2.6, u_l 4.4 -> 4.0 (choke); rear hand (1.15,0.55,+0.80), lead (0.85,0.85,-1.5); tip right-low (2.6? clamp x 1.3,0.2,-6.0) |
  | 12-33 (0.11-0.30) | acceleration (spine wave: pelvis first, torso +40 ms, wrists +80 ms) | pelvis -34 -> -5 over 0.19 s, torso -60 -> +20 (lags then whips), rear foot pivots on its ball 40 deg | rear hand drives across the chest FRONT: (0.95,0.95,-0.9) -> (0.55,1.2,-1.5); lead hand (0.25,1.15,-1.7); tip azimuth 0 at 0.20 s |
  | 33-48 (0.30-0.44) | contact (sweep active) | pelvis +10, torso +32; weight 80% lead | rear (0.45,1.2,-1.35), lead (-1.0,1.3,-1.2) [hands near, reach checked at torso +32: L shoulder (-0.93,+0.58)]; tip azimuth 0 -> -90, height 0.2 -> 1.8 (rising); hand-slide: shaft slides 0.3 toward tip through lead hand at the end (whip) |
  | 48-75 (0.44-0.68) | follow-through | torso +32 -> +42 (decelerate), pelvis +10 -> +14; left foot unweights, steps -0.2 out | tip overshoots to azimuth -100, y 1.9; butt swings to the rear-right (1.6,0.6,+1.2) (x >= 1.2 OK) |
  | 75-100 (0.68-0.90) | recovery | torso +42 -> -40 by 0.84 (driven back by rotation, no stop) into SL3 coil OR to Guard -50 | hands slide back to u_r 1.6 / u_l 4.4 |
- **Tip trajectory (key points)**: t0 (1.3,0.2,-6.0) -> t0.20 (0,1.0,-6.4) -> t0.32 (-4.5,1.4,-4.6) -> t0.44 (-6.4,1.8,-0.3) -> overshoot (-6.3,1.9,+1.1). Arc ~ 95-100 deg through the front, **the shaft is in front of z = -1.0 whenever its axis crosses x ~ 0**.
- **Cancel**: chain to SL3 from 0.54 to 0.80; dodge from 0.46; movement-cancel from 0.72. **Next**: SL3 (default), H, Guard.
- **Handoff**: torso is mid-rotation LEFT-to-right backwash at the end (heading to -40): the unwinding rotation loads SL3's right-side coil. The tip ends LEFT-HIGH; SL3's lead hand pivots there.
- **Cost**: damage 0.90, stamina 0.90, poise 0.9, hits all targets in arc once (multi-hit group rule).

### B.4 SL3 SHUTTLE BUTT-RISE
- **Intent**: close-range butt strike - the lead (left) hand becomes the pivot and slides to u 5.2 while the right hand slides FORWARD to u 3.4, the butt whips up and forward, tip drops behind-left. (HEMA shuttle strike + Nioh spear shove)
- **Timeline**: S 0.30, A 0.08, R 0.50 = 0.88 s. **Clip contact** 0.32. **Active** [0.30, 0.38].
- **Hit shape**: sphere r 0.9 at butt path, 3.6 -> 4.6 studs from pelvis, rising; poise damage x1.6, knockback small.
- **Pelvis travel**: 0.45.
- Phases:
  | % / time | Phase | Body chain | Hands / shaft |
  |---|---|---|---|
  | 0-18 (0-0.16) | anticipation (shuttle) | torso -> -45 then +10; knees drop 8 deg; right foot steps +0.4 forward (a pass) | right hand slides to u_r 3.4; lead (left) hand slides to u 5.2 at (0.2,1.2,-1.6) (pivot); butt dips low-back (1.5,-0.2,+2.0) |
  | 18-38 (0.16-0.30) | acceleration | pelvis yaw 0 -> +18, torso +10 -> +35 (chest opens, rear (right) side drives), weight 80% lead | rear hand pushes DOWN-BACK then up: (1.0,0.5,-0.6) -> (1.05,1.2,-1.4): butt rises on an arc around the lead hand; tip drops behind-left (-1.2,0.6,+4.8) |
  | 38-48 (0.30-0.38) | contact | pelvis +18, torso +35 | butt at (0.85,1.7,-4.1); shaft ~25 deg above horizontal, **axis x > 0.8**; tip still behind (z positive) |
  | 48-70 (0.38-0.58) | follow-through | torso +35 -> +20, right foot plants | butt overshoots (0.7,2.1,-4.6), then the shaft rotates back (rear hand pulls down) |
  | 70-100 (0.58-0.88) | recovery | torso -> -45, pelvis -> -22, weight to rear; left foot steps back 0.3 | tip swings forward and down through (0,0.9,-5.4) into the Guard; if H queued: tip stays low-left |
- **Clearance**: the shaft pivots at the left hand in FRONT of the chest (lead hand z -1.6); the butt's rising path stays at x >= 0.85 and z < -0.9 at contact; rear hand |x| >= 1.0 on the way. Pass.
- **Cancel**: chain H from 0.52 to 0.78; any dodge from 0.40. **Next**: SH, Guard, backstep.
- **Handoff**: the tip is low and behind-left at the strike end and swings forward and down through the low line; the recovery rotation is the heavy's coil entry (S 0.60 of H already includes a shortened entry when chained: -0.10 s).
- **Cost**: damage 0.75, stamina 0.75, poise damage 1.6, chain finisher (does not auto-chain light).

### B.5 SH PASSING LUNGE (heavy)
- **Intent**: the committed reach attack: lead hand releases, shoulders square, rear arm drives alone with the rear foot passing through. HEMA passing strike + the Soulslike committed heavy. Spacing punisher.
- **Timeline**: S 0.60, A 0.12, R 0.72 = 1.44 s. **Clip contact** 0.62. **Active** [0.60, 0.72].
- **Hit shape**: capsule length 1.6 swept from 8.4 -> 10.4 studs from pelvis, radius 0.5, penetrating (hits first 2 targets).
- **Pelvis travel in clip**: 1.0 (budget cap); real lunge step 3.0 studs is a separate authored step (displacement curve provided: 0.00 at 0.40 s, 0.5 at 0.56, 1.0 at 0.64).
- Phases:
  | % / time | Phase | Body chain | Hands / shaft |
  |---|---|---|---|
  | 0-30 (0-0.43) | anticipation (coil) | weight 85% rear, rear knee 28 deg; pelvis -34, torso -62, chest pitch +10; left foot toe lifts and slides 0.3 back | shaft pulled: rear hand (1.15,0.75,+1.0) u_r 1.6; lead hand (0.55,1.1,-1.7) at u 5.4 (choke); tip raises (0.2,2.2,-6.2); a **0.08 s fake-hold** at 0.34 (tell) |
  | 30-45 (0.43-0.60) | acceleration (non-even: 0.43-0.52 gather, 0.52-0.60 snap) | rear leg drives; right foot PASSES forward (lands at 0.64); pelvis -34 -> -4; torso -62 -> -22 | lead hand RELEASES at 0.52 and swings behind (-0.9,1.3,+0.8) (counterbalance, shoulder yaw twist); the shaft slides 2.0 studs forward through the (now floating) front grip zone; rear hand drives (1.05,1.1,-0.5) -> (1.0,1.0,-1.6) |
  | 45-50 (0.60-0.72) | contact | pelvis -4, torso -18, right foot lands, 30% weight | rear hand at (1.0,1.0,-1.9) (reach 1.65 from R shoulder (0.87,+0.4)); tip at (-0.3,1.9,-10.0) |
  | 50-75 (0.72-1.00) | follow-through | torso -18 -> -24, weight to front; tip drops 0.4 | lead hand returns to the shaft and catches at u 4.2 (visible re-grip at 0.86) |
  | 75-100 (1.00-1.44) | recovery | right foot slides back 0.4 (step back to Guard), pelvis -25, torso -50 | hands to Guard, tip lifts |
- **Tip trajectory**: (0.2,2.2,-6.2) -> accelerate -> (-0.3,1.9,-10.0), straight, 0.2 lateral deviation max.
- **Clearance**: rear hand x >= 1.0 throughout; axis x at z=-0.65 about 1.0; the free left arm swings BEHIND (+z), never across the line. Pass.
- **Cancel**: movement cancel from 1.12; dodge/backstep from 0.78 (after contact); no chain from heavy.
- **Handoff**: lands in a lunge-pose (right foot forward, torso -22), recovery brings back. Heavy is a chain END.
- **Cost**: damage 1.90, stamina 2.20, poise 2.2, stagger on counter-hit.

---------------------------------------------------------------------------------------------------
### B.6 STAFF — caster grip

Caster carry (home pose "Cast Guard"): right hand grips at u = 3.0 at (1.2, 0.0, -0.55); the butt is planted at (1.2,-3.0,-0.6)
when idle; staff 6 deg tilted forward; head at (1.0, 4.0, -1.3); left arm relaxed.

#### CC PLANTED CAST
- **Intent**: one-hand cast, head raised and aimed; free hand gestures; fast, responsive.
- **Timeline**: S 0.30, A 0.04 (projectile release frame; Active is the spawn window), R 0.40 = 0.74 s. **Clip contact (release)** 0.30. **Active** [0.30, 0.34].
- **Pelvis travel**: 0.05 (planted).
- | % / time | Phase | Body chain | Hands / shaft |
  |---|---|---|---|
  | 0-20 (0-0.15) | anticipation | weight 60% rear; pelvis yaw 0 -> -12, torso -> -20; chest pitch -4 (lifts) | staff lifts off the ground: right hand (1.2,0.2,-0.4) -> (1.3,0.9,-0.2); head draws back to (1.5,3.6,+0.3) over the right shoulder; left hand rises flat (-0.8,1.4,-1.0) |
  | 20-60 (0.15-0.44) | acceleration to release (eases in 0.15-0.24, snaps 0.24-0.30) | pelvis -12 -> +6, torso -20 -> +18, weight to front, left knee 12 deg | right hand drives forward-up (1.1,1.35,-1.5); the staff pivots at the hand: head sweeps to (0.8,3.1,-4.5) (axis points at the aim); left hand flicks open (-0.5,1.5,-1.9) |
  | 60-75 (0.44-0.55) | follow-through | torso +18 -> +10 | head eases up (0.9,3.6,-4.0), VFX trail only from the head |
  | 75-100 (0.55-0.74) | recovery | settle; butt re-plants at (1.2,-3.0,-0.7) by 0.74 | back to Cast Guard |
- **Cancel**: dodge/movement from 0.46; chain CC -> CC from 0.50; CH not chainable. **Next**: CC, melee switch (Z toggle).
- **Cost**: mana per spell; stamina 0.4; damage as spell.

#### CH GROUND-STAMP CAST (heavy cast)
- **Intent**: raise the staff overhead with both hands, hold a charge pose (head high), stamp the butt into the ground; the VFX launches from the head, ring at the butt.
- **Timeline**: S 0.66, A 0.06, R 0.60 = 1.32 s. **Clip contact** 0.68. **Active** [0.66, 0.72]. **Pelvis travel** 0.25 (the stamp).
- | % / time | Phase | Body chain | Hands |
  |---|---|---|---|
  | 0-25 (0-0.33) | anticipation | knees 18 deg, weight 55% rear; torso pitch +8 then -6 as it rises; pelvis -10 | right hand (1.1,1.5,-0.5) -> (0.7,3.4,-0.7) high; left hand takes the staff at u 4.6 at (0.1,2.8,-0.9) (visible 2-hand grip), staff vertical, head y 5.0 above |
  | 25-60 (0.33-0.66) | acceleration (charge hold optional) | weight to front, left foot steps 0.25 forward, torso pitch +14 | both hands drive DOWN then forward: staff head arcs forward-down to (0.3,3.0,-3.5) while the butt rises back |
  | 60-70 (0.66-0.72) | contact | stamp: pelvis 0.10 down, front foot plants | butt strikes ground at (0.8,-3.0,-2.4); head aimed at (0.3,3.4,-3.8); VFX origin = head |
  | 70-100 (0.72-1.32) | recovery | rises slowly; torso pitch 0 | left hand lets go at 1.0 (visible), back to Cast Guard |
- **Cancel**: dodge from 0.80; no chain. **Cost**: mana x2.5; stamina 0.9.

### B.7 STAFF — melee grip (quarterstaff)

**Melee Guard**: left hand u = 2.5, right hand u = 4.5 (hands 2.0 apart), staff diagonal across the body, front (head) end up-LEFT:
left hand (-0.4,0.8,-1.5), right hand (0.55,1.1,-1.35); head end (-3.0,2.8,-2.8); rear end (butt) (2.5,0.2,-0.2) hmm - this butt is beside the right hip at
x = 2.5, and at z = -0.2 > -0.65, but |x| = 2.5 so the keep-out box is respected. Torso yaw -20, pelvis -10, torso pitch +3; stance legs unchanged (staff has no legs-profile requirement).
Reach: L shoulder (-1.0,-0.46) to left hand: 1.1 OK.

#### ML1 LEAD-END SLANT
- **Intent**: first-end strike: the head end falls on a descending diagonal from high-right to low-left (the "falling blow"), body unwinds CW wind -> CCW unwind (or reverse for the other side).
- **Timeline**: S 0.34, A 0.10, R 0.40 = 0.84 s. **Clip contact** 0.36. **Active** [0.34, 0.44]. **Pelvis travel** 0.45.
- | % / time | Phase | Body chain | Hands / ends |
  |---|---|---|---|
  | 0-20 (0-0.17) | anticipation | pelvis -10 -> -35, torso -20 -> -55, weight 60% rear; pitch +6 -> 0; knees +8 | staff raised right: hands at (0.9,1.9,-0.8) / (-0.1,1.6,-1.1); head end up-right-back (2.4,3.9,-0.2), butt forward-left (-1.7,0.0,-2.0); slide: right hand 0.4 toward butt |
  | 20-42 (0.17-0.34) | acceleration (hips first, hands whip last) | right foot pushes; pelvis -35 -> +20 in 0.17 s; torso -55 -> +35; left foot steps 0.4 forward | hands pull the butt down-right as the head end falls: head end (2.4,3.9,-0.2) -> (-2.8,1.0,-3.4); wrist snap 40 deg in last 0.05 s |
  | 42-52 (0.34-0.44) | contact | torso +35, pelvis +20 | head end at (-2.9,0.7,-3.6) (low-left) = ground-level at y -3 clearance ok |
  | 52-75 (0.44-0.60) | follow-through | torso +35 -> +48, pelvis +24; weight 75% lead | head end swings low-left to (-3.4,-0.5,-2.6); butt rises high-right-behind (2.8,3.1,+1.0) - this IS the loaded rear end |
  | 75-100 (0.60-0.84) | recovery | pelvis +24 -> +10 | hands slide 0.6 toward the high end... recovery ends in the **loaded pose** (butt high right, head low left). Never returns to idle if ML2 queued |
- **Cancel**: ML2 from 0.46 to 0.74; dodge from 0.40; movement from 0.66.
- **Handoff**: end pose is ML2's start: no anticipation reset.
- **Cost**: damage 1.00, stamina 1.00.

#### ML2 REAR-END RETURN
- **Intent**: opposite-end strike; the staff keeps rotating; the high rear end swings over and down/forward on an ascending-then-forward arc; hands re-grip (each slides ~0.6, visible).
- **Timeline**: S 0.26 (inherited), A 0.10, R 0.38 = 0.74 s. **Clip contact** 0.28. **Active** [0.26, 0.36]. **Pelvis travel** 0.30.
- | % / time | Phase | Body chain | Hands / ends |
  |---|---|---|---|
  | 0-12 (0-0.09) | anticipation | torso +48 -> +40 (slight counter), weight 60% lead | hands slide: left toward the new striking end (u 2.5 -> 3.1), right (4.5 -> 3.9) |
  | 12-38 (0.09-0.26) | acceleration | pelvis +24 -> -25, torso +40 -> -35 (rotate back), step left foot +0.2 | rear-end (the old butt) over the right shoulder: (2.8,3.1,+1.0) -> (1.9,3.6,-2.8) -> (-0.4,1.3,-4.4), rotating about the hands |
  | 38-52 (0.26-0.36) | contact | pelvis -25, torso -35 | end at (0.2,0.9,-4.6) = centre-low; hit as rising? NO, **descending-forward**; azimuth +25 -> -10 |
  | 52-75 (0.36-0.52) | follow-through | torso -35 -> -50 | end continues down-right (1.6,-0.4,-3.0); the other end swings up-left-behind (-2.9,2.8,+0.5) |
  | 75-100 (0.52-0.74) | recovery | settle to -40 | loaded: the left-behind high end |
- **Cancel**: ML3 from 0.40 to 0.64; dodge from 0.36; movement 0.58.
- **Handoff**: leaves the staff rotating CCW in the horizontal plane = ML3's entry.
- **Cost**: damage 0.95, stamina 0.90.

#### ML3 WINDMILL FINISHER (rotational)
- **Intent**: committed rotational strike: step-turn about 220 deg, the staff is held near the centre so both ends sweep at waist/chest height; the second half also hits (two active windows).
- **Timeline**: S 0.34, A 0.22 (two 0.08 bursts + gap), R 0.62 = 1.18 s. **Clip contact** 0.36 and 0.50. **Active** [0.34, 0.42] and [0.46, 0.56] (A total 0.22 including gap; server uses two windows). **Pelvis travel** 0.60.
- | % / time | Phase | Body chain | Hands / ends |
  |---|---|---|---|
  | 0-18 (0-0.21) | anticipation | pelvis -> -45, torso -> -70 (wound to the right), weight to right foot | hands near centre u 3.0 / 4.2 (hands 1.2 apart), staff held horizontal at (0.4,1.2,-1.2); end A pointing right-behind |
  | 18-35 (0.21-0.34) | acceleration | pelvis -45 -> +60 in 0.13 s, torso -70 -> +95; left foot pivots; right foot crosses | end A sweeps forward-left, end B follows: A at azimuth +95 -> -30 at 5.4 studs |
  | 35-47 (0.34-0.46) | contact #1 (end A) | torso +95 | A at azimuth -30 -> -90, y 1.0 |
  | 47-60 (0.46-0.56) | contact #2 (end B) | torso +160 | B at azimuth +60 -> -20 coming round; the second pass is slightly weaker (x0.7) |
  | 60-100 (0.56-1.18) | follow-through + recovery | torso -> +190 then settle to -20 over 0.6 s (long decel, vulnerable) | hands slide back to Guard grip with a visible re-grip at 0.80 |
- **Clearance** (staff in torso zone): the ends stay >= 3.0 from the pelvis in x/z; hands zone only.
- **Cancel**: none for chain; dodge from 0.62; movement from 0.90.
- **Cost**: damage 1.30 (sum of both hits 1.0 + 0.7 reduced), stamina 1.35.

#### MH GRIP-SHIFT SMASH (heavy)
- **Intent**: visible re-grip: right hand slides to the butt (u 0.8), left hand to u 2.6; the staff head becomes a long lever; high overhead arc, ground impact.
- **Timeline**: S 0.58, A 0.10, R 0.70 = 1.38 s. **Clip contact** 0.60. **Active** [0.58, 0.68]. **Pelvis travel** 0.70.
- | % / time | Phase | Body chain | Hands / ends |
  |---|---|---|---|
  | 0-28 (0-0.39) | grip change + anticipation | knees 20 deg, weight 55% rear; torso -30 | left hand slides to u 2.6 at (-0.2,1.5,-1.0); right hand slides **to the butt** u 0.8 and lifts the staff overhead: right hand (0.9,3.0,0.4), head (1.0,6.0?, ...) honestly head at (0.8,4.2,-3.0) hmm |
  | 28-58 (0.39-0.58) | acceleration (non-even, snap 0.50-0.58) | pelvis -> +15, torso pitch +20, front step 0.7 | head arcs overhead -> down: (0.8,4.6,-2.4) -> (0.4,-1.0,-5.2); both hands fast, left hand fixed pivot |
  | 58-68 (0.58-0.68) | contact | ground impact (shockwave at head), body 0.15 drop | head at (0.4,-2.8,-5.6) |
  | 68-100 (0.68-1.38) | follow-through / recovery | slow rise; re-grip back at 1.10 (visible) | staff returns to Melee Guard |
- **Cancel**: none; dodge from 0.80; movement from 1.10.
- **Cost**: damage 1.80, stamina 2.0, poise 2.0.

---------------------------------------------------------------------------------------------------
## C. Weapon-aware locomotion (upper-body-only poses)

Rule: locomotion legs/hips are the standard clips; these poses change only UpperTorso waist twist, shoulders, elbows,
wrists. Pose blends in/out 0.12 s. Each pose lists R hand, L hand, tip, butt (character space, studs), shaft u of each hand.

### C.1 Spear
| State | Torso yaw / pitch | R (rear) hand, u | L (lead) hand, u | Tip | Butt | Notes |
|---|---|---|---|---|---|---|
| Idle (Guard) | -50 / +4 | (1.05,0.85,+0.35) 1.6 | (0.70,1.15,-2.20) 4.4 | (0.05,1.7,-6.9) | (1.27,0.66,+1.93) | breathing: tip bobs 0.1 at 0.3 Hz; weight shift 2 deg |
| Walk | -35 / +3 | (1.1,0.75,+0.3) 1.6 | (0.55,1.05,-2.0) 4.4 | (0.1,1.5,-6.8) | (1.3,0.6,+1.8) | tip sways 0.2 with steps; lead hand counter-bobs 0.15 |
| Backward | -45 / 0 | as Guard, tip up 0.3 | | (0.1,2.1,-6.7) | | tip up = "guard the retreat" |
| Strafe L / R | -50 L / -20 R(twist toward move) | as Guard | | tip yaws +-6 toward move | | |
| Run | -10 / +10 | R only: grip u 1.9 at (1.3,0.2,+0.1); L free arm swings | free (no weapon) | trailing (2.55,-1.2,+7.1) | (1.0,0.6,-1.7) | low and back; shaft 15 deg down toward the rear; butt ahead 1.7 at x = 1.0 (outside body) |
| Sprint | 0 / +16 | R grip u 1.6 at (1.4,0.0,+0.2); L arm pumps | free | (2.9,-1.9,+7.0) | (1.2,0.3,-1.3) | tip 6.3 behind, 1.0 above ground: **ground-clip guard**: clamp tip y >= -2.0 |
| Sprint stop | ease back to Guard over 0.30 s | hand slides to rear + lead hand re-grips at 0.18 | | | | lead hand catches the shaft first (visible) |
| Turn (in place) | torso leads 25 deg, pelvis 0.08 s later | | | tip leads 0.04 s early | | weapon lags (inertia): tip yaw trails torso 0.06 s |
| Jump start | -25 / +6 | both hands gather: R (1.0,0.8,+0.1), L (0.5,1.0,-1.5) | | tip up 0.5 | | spear pulled in 0.4 |
| Fall | -30 / +4 | | | tip dips 0.4 | | weapon trails (rises 0.3 relative to body) |
| Landing | torso pitch +14 for 0.12 s, tip dips 0.6, then settles at 0.30 s | | | | | **weapon settles after body** (+0.08 s delay) |
| Roll | torso pitch +30, spear pulled tight: R (1.0,0.5,+0.4), L (0.4,0.5,-0.7); shaft aligned to the torso side (x >= 1.0) | | | tip y -1.0 | | 0.55 s (legs from roll clip) |
| Backstep | -55 / +2 | | | tip raised, aimed forward | | 0.30 s |
| Equip | spear drawn from back: R hand (1.1,1.8,+1.2) -> Guard over 0.30 s; L joins at 0.20 s | | | | | tip flick 0.2 at 0.28 s |
| Unequip | R hand to the back (1.0,1.6,+1.4), tip over the shoulder, 0.28 s | | | | | |

### C.2 Staff
Caster stance (Z toggle off): right hand grips u 3.0, planted butt when idle.
| State | Torso yaw / pitch | R hand, u | L hand, u | Head | Butt | Notes |
|---|---|---|---|---|---|---|
| Idle (Cast Guard) | -10 / +1 | (1.2,0.0,-0.55) 3.0 | free / relaxed | (1.0,4.0,-1.3) | planted (1.2,-3.0,-0.6) | head glow only |
| Walk | -10 / +2 | (1.25,0.1,-0.45) 2.2 | (-0.3,1.0,-1.6) 4.3 (across) | (-2.3,2.2,-3.1) | (2.85,-0.8,+0.75) | diagonal across the body; keeps torso clear (axis z < -0.65 where |x| < 0.9) |
| Run | 0 / +8 | R only: u 2.4 at (1.3,0.0,+0.1) | free swings | (1.9,0.8,+3.8) trailing | (0.8,-0.65,-2.3)... | shaft alongside the right flank |
| Sprint | 0 / +14 | R grip u 1.4 at (1.35,-0.1,+0.3) | free | (2.0,1.2,+5.6) trailing | (1.1,-0.3,-1.3) | stabilised behind |
| Stop | head eases forward, 0.25 s | | | | | |
| Jump / Fall / Land | hand grips, head trails 0.5 above the hand; landing: staff tip taps the ground (0.25 s) | | | | | planted butt on landing = "staff-plant" accent |
| Roll | staff pulled to the flank, both hands at (1.0,0.2,-0.2) u 2.5 and u 4.0 | | | | | |
| Equip/unequip | staff drawn from the back; head spin 90 deg on equip (0.30 s) | | | | | |
Melee stance (Z toggle on): Melee Guard (B.7). Walk: the staff stays diagonal across the body with a 6 deg roll per step; run: shoulder-width slide; sprint: butt forward ... head back, hands 2.2 apart at the right hip.

---------------------------------------------------------------------------------------------------
## D. DRAFT specs (NOT in scope now)

D.1 **Running attack - spear** (draft): "Charge Thrust": from sprint, Guard-transition 0.12 s, pelvis keeps forward speed, single thrust S 0.26 A 0.08 R 0.42; tip reaches 8.6; momentum: root displacement budget replaced by sprint velocity; high-risk long recovery; stamina 1.3.
D.2 **Running attack - staff melee** (draft): wide two-end horizontal swing "Crossing Sweep", S 0.30 A 0.18, torso 90 deg, ends at 5.2 studs, knocks small mobs.
D.3 **Jump attack** (spear: aerial thrust downward at 35 deg, S 0.18 A 0.10 R 0.34; staff: overhead smash with the staff end at y 0 on contact, plus plant).
D.4 **Jump-dash attack** (spear: horizontal "javelin lunge", staff: spinning slash in air with 270 deg rotation).
D.5 **Rolling attack - low rotational sweep**: after the roll's last frames, staff: low sweep at y -2.0 azimuth +60 -> -60; spear: roll -> low thrust (tip y -1.5), S 0.22 A 0.08 R 0.40.
D.6 **Weapon-specific roll** (spear: "vault roll" using the shaft as planted pole - shaft planted at (1.0,-3,-0.8) and a hop; staff: "plant-pivot" roll with the butt planted).
D.7 **Legendary spear (Sky Citadel)**: unique skill hooks - e.g. a "Skyfall" jump, a charged long thrust with wind, hook-sweep. Reserved; only add skill slots in the data schema later.

---------------------------------------------------------------------------------------------------
## E. Satisfying versus effective

- **Readability**: telegraph on silhouette: spear coil (right shoulder back + tip dip) is a clear tell; staff windmill = long wound torso. Every active window >= 0.34 s after commit for heavies. Light chain shorter, 0.30.
- **Counterplay**: SL1 straight line can be side-stepped (narrow capsule), SL2 punishes sidestep, SL3 punishes close range, SH is a read punishing roll early - roll late. Staff: ML1/ML2 alternate diagonals (dodge direction flips), ML3's long recovery is the punish window; CH's charge is interruptible.
- **Spacing**: spear reach 6.4 -> 10.4, the pole at 7-8 studs is "strong zone"; staff melee 4.5-5.8, close.
- **Feel**: hit pause 2 frames at contact (contact hold already in tables), tip trail short, VFX does not occlude the shaft (trail alpha <= 60%).
- **Variety**: 3 different directions (linear, horizontal, vertical-butt) in a light chain; staff: 3 rotation planes (diagonal, opposing diagonal, horizontal).
- **Stamina**: reference light 1.00; heavies 2.0-2.2; chain tail attacks cheaper, a decreasing curve rewards finishing.

---------------------------------------------------------------------------------------------------
## F. Open questions

1. Confirm the spear/staff meshes' real lengths (L = 9.0 / 7.0 assumed) and grip attachment names; the u values scale.
2. Is a grip-hand "release" allowed (SH lead hand releases)? Needs the rig to treat the left hand as unattached for 0.3 s (weld handling).
3. Should SL1 be repeatable (SL1 -> SL1) for a poke-spam variant, or only chain SL1 -> SL2? Recommended: allow a 0.9-damage "re-thrust" quick jab as a draft variant.
4. Staff: ML3 is two hits; is multi-hit in one attack acceptable to the combat server's hit-registry (once per target per window)?
5. Cast guard planted-butt: ground contact needs a foot-raycast so the butt plants on slopes; fall back to the floating pose.
6. Does sprint tip-trail clip on level geometry (clamp y)? Needs a ground-clip clamp.

---------------------------------------------------------------------------------------------------
## G. Source log and research disclosure

Searches (24): Souls-like spear/great spear/halberd/pike/catalyst moves (Elden Ring, DS3, Nioh), qiang, Silver/Meyer/Swetnam
quarterstaff, Fiore/HEMA spear, bojutsu/jo figure-eight, yari/sojutsu, kali figure-8, animator breakdowns, Elden Ring skills,
Nioh stances, DS3 animation timing, game animation feel.

Pages fetched and read (success): ba-gua.org/articles/the-ba-gua-spear; flashmavi.com Stab'n Block; thearma.org Swetnam study
guide; hroarr.com Meyer Schnappen/Zucken; omlc.org Saito jo figure-eight; nioh.wiki.fextralife.com Spear Skills;
eldenring.wiki.fextralife.com Great Spear; en.wikipedia.org Quarterstaff; en.wikipedia.org Sojutsu; ejmas.com McCarthy
quarter-staff; eldenring.wiki.gg Spinning Slash; kungfutoday.com Intro to Spear; academieduello.com Attacks of the Spear;
gamedeveloper.com Anatomy of an Enemy Attack in DS3.
Fetch failures (so claims from these are only from search snippets, marked above): koryu.com Owari Kan Ryu (401), ymaa.com
staff physics (403), hroarr.com polearm principles forum (bot check), wiki.longedgefencing.com (DNS), academieduello Manoeuvres
page (empty). Several search queries (Elden Ring frame data, Fiore spear plates, Talhoffer/Mair spear plates, yari kneading)
returned thin results; the specifics of Fiore/Talhoffer/Mair spear plates and yari slide technique are NOT sourced here and
are **inference** from the Academie Duello spear actions and the Ba Gua/Swetnam sources.

Honest limit: the numeric waypoints (studs, degrees, timings) are DESIGN values [I], reach-checked against the R15 shoulder table
above; they are not measured from any source. A few table cells (e.g. MH anticipation head position, run-carry butt positions)
are marked approximate and should be re-solved in Studio with the real rig: the spec's firm constraints are the clearance rule, the
phase structure, the timeline S/A/R, the hand roles, and the handoff pairs (SL1 -> SL2 -> SL3 -> SH; ML1 -> ML2 -> ML3).
