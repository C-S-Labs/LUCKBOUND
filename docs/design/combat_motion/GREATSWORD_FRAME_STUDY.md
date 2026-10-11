# Greatsword frame study (Elden Ring reference, owner-supplied, 2026-10-10)

Source: "Elden Ring Attack Animations [Greatsword Attacks]" (Video Game Animation References, YouTube
`V6O_sMDWxDQ`, https://www.youtube.com/watch?v=V6O_sMDWxDQ). Stream sampled at 854x480, assumed 30 fps (consecutive
1/30 s seeks gave distinct poses). Observation only: no footage is copied; this records timing and body language.

Chapters used (from the video description):

| Set | Chapter | Time | Sampled |
|---|---|---|---|
| Two-handed | Idle | 9:08 | yes (front, side, back) |
| Two-handed | Equip / unequip | 9:17 | glance |
| Two-handed | Guarding stance | 9:31 | glance |
| Two-handed | Light attacks (4-hit combo) | 9:54 | **1/30-1/15 s, three camera angles** |
| Two-handed | Heavy attacks (2-hit combo) | 11:06 | 1/15 s, side + back |
| Two-handed | Charge attack (2-hit combo) | 11:38 | 1/15-1/10 s, side |
| Two-handed | Running light / heavy | 12:17 / 12:51 | 1/10 s, 0.15 s |
| Two-handed | Backstep / crouch-rolling attack | 13:22 / 13:52 | 0.5 s overview only |
| Two-handed | Jump light / heavy | 14:50 / 15:18 | 1/10 s, 0.15 s |
| One-handed | Idle 0:00, light combo 0:21 | | glance only |

How the video is laid out (matters when re-checking): every chapter plays the move **cumulatively** (hit 1 alone,
then 1-2, then 1-2-3, then the full chain, each time returning to idle), then repeats the whole thing from a second and
third camera (side, then behind / front). The camera jumps closer on most impacts, so the contact frame is
also the frame where the framing changes. All times below are video seconds.

Uncertainty: timings +-1-2 frames (+-0.03-0.07 s) unless stated. Angles +-10 deg. Distances measured with the body as
the ruler: H = body height, L = leg length ~0.48 H. The video is 480p and the character is ~1/3 of the frame, so
hand positions are "chest / waist / head" level, not centimetres.

The weapon: a straight two-handed greatsword (Claymore class), hilt-to-tip **~0.9-1.0 H** (horizontal blade at
607.8 is about the character's own height; standing upright on the shoulder its tip clears the head by ~0.3 H).

---

## 1. Idle, guard, carry

| State | What the reference does |
|---|---|
| **2H idle** (9:08) | **The blade rests ON THE RIGHT SHOULDER.** Both hands together on the grip in front of the right pectoral, hands at ~0.70-0.72 H (sternum height), ~0.1-0.15 H in front of the chest; right hand above/forward, left hand just below it. The flat of the blade lies on the top of the right shoulder/trapezius; the blade runs **up and back at 25-35 deg above horizontal** (side view, 594.9), tip ~0.5-0.6 H behind the head and ~0.15-0.3 H above it. From behind (630.6, 682.6) it reads as nearly vertical, leaning 15-30 deg toward the head. Elbows down and in, upper arms ~20-30 deg off the torso. Feet ~shoulder width (~0.3 L apart), slight stagger, knees soft (~10 deg). Torso upright. |
| **1H idle** (0:00) | Same shoulder rest held in the right hand only; left arm hangs free. |
| **Guard** (9:31) | Blade brought off the shoulder to **vertical in front of the body centre line**, both hands at chest height, flat facing forward like a wall; knees bent a little more. |
| **Sprint carry** (seen in the approach to the running attacks, 739.2-739.7, 772.6-772.9) | NOT on the shoulder: the blade is carried **diagonally in front of the right shoulder, tip up and FORWARD at 55-70 deg elevation**, both hands at waist-to-chest height, torso pitched forward ~20-25 deg, long strides (~1.0-1.2 L between feet at full extension). |
| Walk / jog | Not shown in this video. |

**Shoulder rest while running (owner request) - how it could look:** keep the idle grip (hands at sternum, in front of
the right pec) and the blade on the right shoulder, but **raise the blade's elevation to 40-50 deg** so the tip does not
wag behind; lock the arms to the torso (the blade moves only with the chest, no arm swing on the weapon side), let the
left elbow tuck; run cycle torso pitch 10-20 deg (less than the reference's sprint 20-25 deg so the blade is not pushed
flat). Arm counter-swing comes only from the shoulders/chest twist, not the hands.

---

## 2. Two-handed light chain (R1 x4)

Measured on the side camera (594-613) and cross-checked on the behind/front camera (630-665). Contact = first
frame the blade is moving through the target zone (for slams: blade passing chest height in front, ground hit 1-2
frames later).

### Timing table

| Hit | First motion | Wind-up peak | Contact | Active | Low hold until | Next hit's wind-up visibly starts | Contact-to-contact |
|---|---|---|---|---|---|---|---|
| L1 (from idle) | t0 | t0 + 0.38-0.40 s | **t0 + 0.50-0.55 s** (615.55 -> 616.05; 606.5 -> 607.0; 630.93 -> 631.47) | ~0.10 s (3 frames) | contact + 0.45-0.55 s | contact + 0.55 s (607.0 -> 607.55; 660.13 -> 660.70) | - |
| L2 | from L1 hold | draw-back held ~0.25-0.3 s | **L1 + 0.93-1.02 s** (607.0 -> 607.93; 660.13 -> 661.15) | ~0.10 s | contact + 0.5-0.6 s | contact + 0.6-0.7 s (608.63) | 0.93-1.02 s |
| L3 | from L2 wrap | vertical overhead ~0.2 s after start | **L2 + 1.0 s** (607.93 -> 608.95) | ~0.07-0.1 s | contact + 0.45 s | contact + 0.5 s (609.45) | ~1.0 s |
| L4 (finisher) | from L3 hold | blade over right shoulder at the half-turn | **L3 + 1.15-1.2 s** (front 662.3 -> 663.5; side 608.95 -> ~610.15) | ~0.1 s | contact + 0.5 s | - | ~1.2 s |

Totals:
- L1 alone (idle -> idle): **~1.9 s** (595.2 -> 597.2; 630.9 -> ~633.0). Recovery contact -> blade back on shoulder
  **1.3-1.5 s** (hold ~0.5 s, then a 0.6-0.9 s lift back onto the shoulder).
- Full 4-hit chain idle -> idle: **~5.3 s** (606.5 -> 611.8). L4 recovery contact -> idle **1.1-1.2 s**.
- Wind-up : strike ratio for L1 ~**0.40 : 0.12 = 3.3 : 1**. Straight sword (SWORD_FRAME_STUDY.md) wind-up was
  0.2-0.3 s; the greatsword's is **~2x longer** and its contact-to-contact cadence is ~1.0 s.

### Weapon paths and bodies

**L1 - rearward loop into a vertical slam (overhead, right side to centre, ends tip in the ground).**
- 0.00-0.10 s: the blade leaves the shoulder, the hands lift ~0.05 H, the blade swings back behind the head until
  horizontal pointing straight back at shoulder/head height (side 595.5, 615.7-615.83). Torso begins to yaw right
  (away), ~20 deg.
- 0.10-0.40 s: the blade continues around (from behind it is seen passing the left side, 631.03-631.2) and is
  lifted to **vertical above/behind the right shoulder**: hands at head/forehead height (~0.95-1.0 H), elbows high
  (~90-110 deg upper-arm elevation), tip ~1 H above the head. Torso yawed ~30-45 deg right, pitched back ~10 deg.
  Weight on the rear leg. A forward step starts here.
- Peak -> contact in **3-4 frames (0.10-0.13 s)**: the blade is driven straight down the body's centre line
  (slightly right-high to centre-low, near-vertical plane, <=15 deg diagonal) while the front foot lands.
- Contact/hold pose (596.3, 609.2, 631.6): **very wide lunge, feet ~1.6-1.8 L apart**; front knee ~90-100 deg;
  rear leg almost straight; **pelvis dropped ~0.18-0.22 H**; torso pitched forward 35-45 deg; torso yaw back to
  ~0-10 deg (square); arms nearly straight down-forward, both hands at knee/shin height in front of the front
  knee; blade 40-60 deg below horizontal, **tip in the ground** ~0.6-0.8 H in front of the front foot (dust burst).
- Second hand: on the grip the whole time (two-handed throughout; hands never separate).

**L2 - horizontal sweep right to left, with a 270 deg wrap.**
- From the L1 hold, the blade is **dragged back low to the right side**, horizontal at hip/waist height, tip pointing
  back (607.57-607.83; 660.7-661.0). Torso yaws right ~60-80 deg (coiled), rear knee bent, pelvis stays low.
- Strike: the body unwinds, a short step forward; the blade sweeps across the front at waist-chest height
  (607.9-607.97). Plane: horizontal, tilted ~10-20 deg (rising slightly toward the left).
- End (608.1-608.6): **the blade carries on round to behind the LEFT hip**, tip pointing back-left, low; torso yawed
  ~70-90 deg left of forward; feet still ~1.5 L apart; pelvis drop ~0.15 H. The follow-through, not a stop, is what
  reads as weight.

**L3 - same slam as L1, but launched from the left-side wrap (shorter wind-up).**
- From the left-rear wrap the blade rises up the left/back and over to vertical above the head in ~0.2 s
  (608.70-608.83), then slams down (608.90-608.96). Contact/hold pose = L1's. So the chain alternates
  **slam - sweep - slam - spin-slam**, each hit starting where the last ended.

**L4 - finisher: a full-body turn into a vertical slam.**
- From the low hold the blade is drawn back to the right (662.7) and the whole body pivots **~360 deg** about the
  front foot: at the half-turn the back faces the target with the blade lifted over the right shoulder (663.1-663.23),
  then the body comes round and the blade slams vertically (663.4-663.5). Body leaves the ground only slightly (no
  real jump). Wind-up 0.8 s from first draw to contact. End pose = L1 hold, then a big upward swing of the blade
  along the right side back onto the shoulder (664.2-664.5).

### Chain flow (how each end feeds the next start)

| From (end pose) | To (start) |
|---|---|
| Idle: blade on right shoulder | L1 drops it back behind the head - the shoulder rest IS the first frames of the wind-up |
| L1 end: tip in the ground in front, lunge | L2 drags it back low along the right side (the blade never lifts above the hip) |
| L2 end: blade wrapped behind the LEFT hip | L3 lifts it up the left side and over the top (a loop, no reversal) |
| L3 end: tip in the ground | L4 draws it right and turns the whole body |
| Any end, no input | ~0.5 s hold, then the blade is swung up the right side and laid back on the shoulder (0.6-0.9 s) |

### KEY POSES - light chain

| Pose | Weapon direction | Grip height | Torso pitch / yaw | Front knee bend | Pelvis drop |
|---|---|---|---|---|---|
| Idle | on R shoulder, up-back 25-35 deg | 0.70 H, front of R pec | 0 / 0 | ~10 deg | 0 |
| L1 wind-up peak | vertical, tip up, above/behind R shoulder | 0.95-1.0 H (forehead) | -10 (back) / 30-45 R | ~20 deg, weight back | ~0.03 H |
| L1 contact | near vertical, moving down the centre line, at chest height | 0.55-0.65 H | +20 / 10 R | ~60 deg (landing) | ~0.10 H |
| L1 end (hold) | 40-60 deg below horizontal, tip in ground ahead | 0.25-0.35 H | +35-45 / 0-10 | 90-100 deg | 0.18-0.22 H |
| L2 wind-up peak | horizontal, tip back, R hip | 0.45-0.5 H | +20 / 60-80 R | ~90 deg | ~0.18 H |
| L2 contact | horizontal across the front, waist-chest | 0.5-0.6 H | +15 / 0 | ~90 deg | ~0.15 H |
| L2 end | tip back-left, low, behind L hip | 0.4-0.5 H | +20 / 70-90 L | ~80 deg | ~0.15 H |
| L3 peak / contact / end | as L1 | | | | |
| L4 half-turn | blade over R shoulder, up | ~0.9 H | 0 / back to target (180) | ~40 deg | ~0.08 H |
| L4 end | as L1 end | | | | |

---

## 3. Two-handed heavy (R2 x2)

| | R2-1 (from idle) | R2-2 (from R2-1 end) |
|---|---|---|
| First motion | t0 (667.1; 683.17) | from the lunge hold (~671.7) |
| Coil reached | t0 + 0.5-0.6 s | t0 + 0.2-0.25 s (blade lifted vertical behind, 671.8-671.93, then drawn to waist 672.0) |
| Contact | **t0 + 0.85-0.9 s** (667.1 -> 667.97; 683.17 -> 684.0) | **~0.4 s** after its first motion (672.07-672.13) |
| Strike travel | ~0.1 s | ~0.1 s |
| Hold | lunge held ~0.5 s | ~0.5 s |
| Recovery to shoulder | contact + 1.4-1.6 s (667.97 -> 669.6) | similar |

Path, R2-1: the blade is taken off the shoulder, swung back over the head to the **left** low side (683.27-683.47,
back view), then carried round behind and **drawn back to the right hip** (683.75), the body coiling hard: torso
yaw **~90 deg away** (back half-turned to the target, 667.6), weight on the rear leg, knees ~45 deg, pelvis down
~0.1 H. Then a big step (feet ~1.6-1.8 L) and a **horizontal sweep right -> left at waist height**, follow-through
wrapping to behind the left hip as in L2. End pose (668.4): front knee ~90 deg, torso pitch ~25 deg, blade tip
pointing back-left, horizontal.

R2-2: from the wrap, the blade is lifted vertical behind (a short loop), brought down to waist height on the right
and swept across again in the same horizontal plane - a second, faster sweep.

Wind-up : strike ratio R2-1 ~**0.75 : 0.1 = 7 : 1**. Impact hold ~0.5 s with no movement except a settle of the
pelvis (~0.02-0.03 H further down over 3-4 frames).

**Charged heavy** (11:38): same coil, but the coiled pose is HELD: blade low behind, torso ~90 deg away, back knee
deep (699.8-700.15, the shortest charge shown ~0.35 s; the clip plays the hold longer in later passes). Release:
lunge forward and horizontal sweep, **contact 0.13 s after the hold ends** (700.28). First motion -> contact 1.23 s
with that short hold. Charge-2 (705.4-706.0): from the wrapped lunge the blade is lifted to vertical overhead
(705.8) and brought round into a second sweep in ~0.3 s.

### KEY POSES - heavy

| Pose | Weapon direction | Grip height | Torso pitch / yaw | Front knee bend | Pelvis drop |
|---|---|---|---|---|---|
| R2 coil (wind-up peak) | horizontal/low behind the R hip, tip back | 0.45 H | +15 / ~90 away | ~45 deg (weight back) | ~0.10 H |
| R2 contact | horizontal across the front, waist | 0.5 H | +20 / 0 | ~80 deg | ~0.15 H |
| R2 end | tip back-left behind L hip | 0.4-0.45 H | +25 / 80-90 L | ~90 deg | 0.18 H |
| Charge hold | as coil, lower | 0.4 H | +20 / 90+ away | ~60 deg | 0.15 H |

---

## 4. Movement attacks

| Attack | Measured |
|---|---|
| **Running light** (12:17) | From the sprint carry, the blade goes up overhead/back in ~0.3 s (740.0-740.3, hands to head height) then a vertical slam as the body drops into a **very long lunge (feet ~1.8-2.0 L)**; contact **~0.55 s after the attack starts** (739.9 -> 740.47). Torso pitch ~45 deg, blade tip into the ground ahead; hold ~0.8 s (740.5-741.3) before rising. |
| **Running heavy** (12:51) | Decelerates, blade drawn back up behind the right shoulder (773.65-773.8), then a **horizontal sweep right -> left at shoulder height** with a planted stance; contact ~0.5 s after the slow-down (773.5 -> 774.0). |
| **Jump light** (14:50) | Take-off 891.65 with the blade still near the shoulder; airborne the knees tuck and the blade is cocked **horizontal behind the head** (891.9-892.4); over the top at 892.5, slam on landing: **contact 892.68, ~1.0 s after take-off**. Landing crouch held ~0.9 s (pelvis drop ~0.25 H, front knee <90 deg). |
| **Jump heavy** (15:18) | Higher tuck; blade cocked behind the head, vertical at 920.75, slam 920.9, **contact on landing ~921.0** (~0.8-0.9 s after take-off). Landing almost kneeling: rear knee near the ground, front knee ~70-80 deg, torso pitch ~45 deg, pelvis drop ~0.30 H, held ~1 s. |
| Backstep attack (13:22) | Hop back, then a low forward sweep out of a crouch (overview only). |
| Rolling attack (13:52) | Roll, rise straight into a low horizontal sweep, blade finishes high (overview only). |

One-handed set (0:21): same shoulder rest one-handed; the lights are low horizontal sweeps out of wide lunges with
the left arm out for balance. The game's fixture is two-handed, so the 2H set above is the target.

---

## 5. Perceived weight (what the timing says)

- Wind-up 0.40 s (light) / 0.75 s (heavy) versus strike travel 0.10-0.13 s: the slow part is the wind-up, the
  strike is as fast as the straight sword's.
- The impact is followed by a **0.45-0.55 s motionless low hold** (blade on the ground) before anything else can
  start. The straight sword has no such hold.
- Contact-to-contact cadence ~1.0 s (L4 ~1.2 s).
- Every swing finishes through the target: sweeps wrap 270 deg to behind the opposite hip, slams end tip-in-ground.
  The blade is never stopped in the air.
- The body follows the weapon: torso yaw swings 60-90 deg each way on sweeps; the feet re-plant; the slam pulls
  the torso 35-45 deg forward.
- Recovery to the shoulder 1.1-1.5 s, done as a deliberate lift of the blade along the right side onto the
  shoulder: it is a visible action, not a blend.
- Stance much wider and lower than the straight sword: lunge feet ~1.6-1.8 L, pelvis drop ~0.2 H.

---

## WHAT MAKES IT READ AS A GREATSWORD

1. **Rest on the right shoulder**, both hands at the sternum, blade up-back 25-35 deg (idle); the shoulder rest is the
   first pose of the first wind-up.
2. **Wind-up ~0.4 s (light) / ~0.75-0.85 s (heavy); strike 0.10-0.13 s**: ratio 3:1 to 7:1.
3. **Light startup 0.50-0.55 s** from idle to contact (vs ~0.3 s straight sword).
4. **Overhead peak with the hands at forehead height and the blade vertical**, body coiled 30-45 deg away and
   leaning back ~10 deg.
5. **Contact pose is a deep lunge: feet 1.6-1.8 L apart, pelvis down 0.18-0.22 H, torso pitched 35-45 deg, tip in the
   ground** 0.6-0.8 H ahead.
6. **Impact hold 0.45-0.55 s** with nothing moving but a 2-3 frame pelvis settle.
7. **Sweeps wrap ~270 deg** to behind the opposite hip; torso yaw swings 60-90 deg each side of forward.
8. **Chain cadence ~1.0 s** contact-to-contact; next wind-up starts ~0.55 s after contact; each hit starts where the
   last one ended (slam -> drag right -> sweep -> loop up the left -> slam -> spin).
9. **Both hands stay on the grip the whole time**, arms near straight at contact; reach comes from legs and torso.
10. **Finisher is a full-body 360 deg turn** into the last slam (0.8 s wind-up).
11. **Recovery to the shoulder 1.1-1.5 s**, an explicit lift of the blade up the right side.
12. Heavy coil turns the back **~90 deg** toward the target before the sweep.

---

## R15 NOTES

Rig facts: no clavicle, one waist joint (LowerTorso -> UpperTorso), no toe joint, the blocky shoulder deforms above
~95 deg arm elevation. Leg 0.822 + 0.926 = 1.748 studs hip-to-ankle on the ~5 stud character (SWORD_FRAME_STUDY.md
"Reach limits").

- **Proportion.** The reference blade is ~0.9-1.0 H (~4.5-5 studs on our character). The fixture greatsword is
  **8.2 studs = 1.64 H, ~1.7x the reference**. Consequences: on the shoulder at 30 deg the tip sits ~7 studs behind
  the body; vertical at the overhead peak the tip is ~13 studs up; at the contact pose a blade 40-60 deg below
  horizontal from hands at ~1.5 studs puts the tip ~4-5 studs under the floor. Either shrink the fixture toward
  4.5-5.5 studs (content data, owner call) or compensate in pose: idle elevation 35-45 deg, contact blade only
  ~10-12 deg below horizontal with the hands at ~1.5 studs (sin^-1(1.5/8.2); tip just touching the floor ~8 studs
  ahead), or raise the hands to ~2.5 studs for ~18 deg; sweeps 0.1-0.15 H higher than the reference.
- **Overhead without the shoulder breaking (no clavicle, >95 deg deforms).** Keep the upper arms at <=90-95 deg
  elevation at the L1/L3 peak: hands at forehead height, elbows bent ~90 deg, and get the blade's vertical by
  **wrist/grip pitch plus Waist pitch back 10-15 deg** instead of lifting the arms higher. The blade then sits
  vertical just behind the head; this reads the same at game camera distance.
- **Shoulder rest.** Grip in front of the right pec at ~0.7 H; let the blade sit on the top corner of the
  RightUpperArm / UpperTorso box (no trapezius to rest on), right elbow ~70-80 deg bent, left hand directly under
  the right on the grip. Keep the upper arm <=40 deg elevation so the box shoulder does not shear.
- **Single waist joint.** Waist yaw past ~60 deg looks broken; put up to 60 deg of the sweep coil/wrap in the Waist
  and the rest (30-60 deg) in the root (LowerTorso/HumanoidRootPart yaw), with the feet re-planted. The heavy's
  ~90 deg coil = ~50 deg Waist + ~40 deg root.
- **Lunge depth.** R15 reach caps a full lunge at stride ~2.4 studs, pelvis drop 0.55-0.65 studs (~0.12 H), short of
  the reference's ~0.2 H. Use pelvis drop 0.55-0.65, front knee ~90 deg, rear leg nearly straight, and add torso pitch
  (40-45 deg) to sell depth. Jump-heavy landing: drop to ~0.8-0.9 studs with the rear knee close to the ground is
  possible because the rear foot can slide back.
- **No toe joint.** Rear foot stays flat or lifts its heel via ankle pitch only (10-20 deg); do not try to roll onto
  the ball of the foot.
- **Hands on the grip.** Two hands, one rigid weapon: key the right hand, solve the left as an IK/constraint target
  0.15-0.2 studs further down the grip, or arms will drift apart on fast frames.
- **Timings to key at 30 fps (rounded from the measurements):** L1 startup 16 f (peak at f12, contact f16), active
  3 f, hold 15 f, next-input window opens ~f32, solo recovery to shoulder 40-45 f; R2 startup 26 f; L4 startup 24 f;
  combo contact-to-contact 28-30 f (L4 36 f).
