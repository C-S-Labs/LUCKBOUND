# Spear frame study (Elden Ring reference) — timing and key poses

**Source:** "Elden Ring Attack Animations [Spear Attacks]", Video Game Animation References,
https://www.youtube.com/watch?v=aIDj9VnsEJs (29:44, 854x480 stream, about 30 fps).
**Chapters used (from the video description):** 2H Idle 15:29, 2H Guarding Stance 15:52, 2H Light attack 1
(4-hit) 16:07, 2H Light attack 2 (4-hit) 17:11, 2H Heavy 1 to 3 18:21 / 18:52 / 19:21, 2H Charge 1 20:25,
Running light 23:00, Running heavy 23:27, Backstep attack 23:54, Crouch/Rolling attack 24:21, Jump light 25:12,
Jump heavy 25:38, 2H Guard counter 26:07; for comparison 1H Idle 0:00 and 1H Light 1 0:23.
**Method:** observation only. The paused `<video>` was seeked frame by frame and drawn into contact sheets
(0.1 s overviews, 1/30 s steps through every contact). No footage is copied here. All times below are
**video timestamps in seconds** so any number can be checked again.

## How to read the numbers

- **H** = standing body height. **L** = leg length, about 0.48 H. On the LUCKBOUND rig, H = 5 studs, so
  0.1 H = 0.5 stud.
- **Contact** = the first frame with the spear at full extension (the first damaging frame). One video frame is
  0.033 s. Timing error is about ±1 frame (±0.035 s) unless the text says otherwise.
- Distances come from 480p frames with the body used as the ruler. Treat them as **±0.1 H** (lengths) and
  **±10°** (angles). Shaft angles were read in true profile views and are the most reliable numbers here.
- **Video structure:** each chain is played as 1 hit, then 1–2, then 1–2–3, then 1–2–3–4. Each of those runs is
  filmed from the right profile (attack goes to screen right), the left profile, from behind and from the front.
  The 4-hit numbers come from the right-profile run (16:18–16:23, t = 978.0–982.3). The other views were used
  for footwork and for checking left and right.
- **Turn caveat:** in the video the character idles about 45° away from the attack direction, so every opener
  includes a 70–90° turn toward the target. This turn makes a first-hit wind-up of about 0.55 s. **Without the
  turn the true wind-up is about 0.35–0.45 s.**
- **Handedness:** the right hand is the rear hand, at the butt end. The left hand is the front hand, and the
  left foot leads. The behind view confirms this: the right leg extends back in the lunge.

---

## 1. Idle, guard and carry (two-handed)

| Item | Measurement |
|---|---|
| Spear length | **≈1.5 H** (±0.15). In idle the butt is near the ground and the tip is at head height. |
| Shaft angle (idle) | **≈40° above horizontal** (±8°), tip forward-up, butt down behind and to the right, outside the right foot |
| Tip height (idle) | ≈1.0 H (head height), ≈0.4–0.5 H in front of the chest |
| Rear (right) hand | Right hip, ≈0.4 H high; ≈0.6 H up the shaft from the butt (≈40% of spear length) |
| Front (left) hand | Sternum, ≈0.65 H high, ≈0.3 H further up the shaft, ≈0.25 H in front of the body |
| Stance | Feet ≈0.25–0.3 H apart (≈0.6 L), left foot ≈0.1 H ahead, knees nearly straight, torso turned ≈30–45° off the target |
| Guard (block) | Shaft brought to **horizontal across the chest or shoulders** (0.7–0.8 H high), hands ≈0.35 H apart, tip level or up to ≈25° down-forward, torso leaning back 5–10°. Raising the guard takes ≈0.3 s. |
| Run carry | Shaft diagonal across the chest, tip forward-up ≈30–45°, both hands kept on it, butt trailing low behind the right hip |
| 1H idle (comparison) | Right hand only, at the hip; shaft pointing forward-down ≈15–20° below horizontal, tip ≈0.15 H off the ground ahead; left arm free |

---

## 2. Two-handed light chain (R1 x4, "Light attack 1", the thrust set)

All four hits are **lunging thrusts**. There are no sweeps in this set. What changes from hit to hit is the
**chamber height**: hit 1 is drawn at the hip, hits 2 and 3 at the shoulder, and hit 4 at head height and held
longer.

### Timing (right-profile 4-hit run, t0 = 978.00 idle)

| Hit | Wind-up / draw | Launch → contact | Contact | Hold at extension | Retract | Next-hit contact interval |
|---|---|---|---|---|---|---|
| R1-1 | 978.03–978.47: tip dips to ankle height during the turn, then the shaft levels at the hip | 978.50 → 978.57 (**2 frames**) | **978.57 (+0.54 s; ≈0.40 s with no turn)** | 978.57–978.73 (0.17 s) | 978.77–978.90 (0.13 s) | — |
| R1-2 | 978.93–979.10 draw back; 979.13–979.27 shoulder chamber | 979.30 → 979.37 | **979.38** | to 979.57 (0.2 s) | 979.60–979.77 | **0.81 s** after R1-1 |
| R1-3 | 979.80–980.07 shoulder chamber, rear arm straight back | 980.10 → 980.17 | **980.17** | to ≈980.40 (0.23 s) | 980.47–980.60 | **0.79 s** |
| R1-4 (finisher) | 980.63–980.73 draw; **980.77–981.00 head-high chamber (0.25 s, the longest)** | 981.07 → 981.17 | **981.17** | 981.17–981.75: extends, then **settles lower** (981.33–981.56) | 981.80–982.30 back to idle | **1.00 s** |

- **Chain total:** 4.3 s from the first input to idle (978.0 → 982.3).
- **Single R1-1 total:** contact to idle ≈0.9 s (seq. 1: 968.9 → 969.8), so an isolated R1 lasts ≈1.5 s.
- **Rhythm:** about 0.8 s between hits, then a 1.0 s pause before the finisher. Every thrust goes out in
  **2 frames (≈0.07 s)** and comes back in **4–5 frames (0.13–0.17 s)**. Out is fast, there is a short hold, and
  the return is quick but not instant. The slow parts are the chambers.
- **Flow:** no hit returns to idle. The **retraction of hit n is the draw-back of hit n+1**: the hands come back
  along the same line and keep going behind the body into the next chamber, in one motion with no stop. The feet
  stay in the lunge base and the rear foot slides up, so the chain advances ≈0.4–0.6 H per hit, ≈2 H in total.
- Seq. 2 (16:11–16:13) gives the same intervals: R1-1 at 971.30, R1-2 at ≈972.17 (0.87 s).

### Thrust mechanics (measured on R1-1 and R1-3)

| Quantity | Value |
|---|---|
| Rear-hand travel (relative to the chest) | **≈1.0 H**: from ≈0.5 H behind the sternum (arm straight back, chamber) to ≈0.5 H in front (arms straight) |
| Front-hand travel (relative to the chest) | ≈0.35 H: from the front shoulder to arm's length. **The front hand guides and the rear hand drives.** |
| Hand spacing | **0.45–0.5 H in the chamber → 0.1–0.15 H at contact**, so **≈0.3 H of shaft (≈20% of its length) slides through the front hand** |
| Body lunge (pelvis over ground) | **≈0.4–0.6 H per thrust** (≈1 L). Hit 1 travels the most. |
| Share of tip travel | Total ≈1.4–1.6 H: about **35% body lunge, 45% rear-arm push, 20% shaft slide** |
| Extension at contact | Tip ≈1.0–1.1 H in front of the hands, **≈1.3 H in front of the lead foot, ≈1.9 H from the rear foot** |
| Lead footwork | **Left foot steps ≈0.4–0.5 H (≈1 L) forward.** The rear (right) leg goes straight with its heel slightly up. Stance length ≈0.8–0.9 H (1.7–1.9 L). |
| Pelvis drop | ≈0.15–0.2 H at contact. Hit 4 settles to ≈0.25 H. |

### Key poses: R1-1 (hip-level lunge)

| Pose (time) | Spear | Rear hand (R) | Front hand (L) | Torso pitch / yaw | Front knee | Pelvis drop |
|---|---|---|---|---|---|---|
| Wind-up (978.45) | Horizontal at ≈0.5 H (hip), tip forward; butt ≈0.6 H behind the pelvis | Right hip, slightly behind | Front of hip, ≈0.2–0.3 H ahead | ≈0–10° forward / **chest open 70–90°** (side-on) | ≈30° | ≈0.05–0.1 H |
| Contact (978.57) | Horizontal (0 to −5°) at **≈0.45–0.55 H**, tip ≈1.3 H past the lead foot | Arms straight, ≈0.25 H ahead of the head | Next to the rear hand (≈0.1–0.15 H apart) | **45° (right profile) to 60° (left profile) forward** / squared, 0–20° | **≈90°** | **≈0.15–0.2 H** |
| End (978.73) | Same line, starting to come back | Elbows start to bend | — | Rises to ≈35° | ≈80° | ≈0.15 H |

### Key poses: R1-2 and R1-3 (shoulder-level lunge)

| Pose | Spear | Rear hand | Front hand | Torso pitch / yaw | Front knee | Pelvis drop |
|---|---|---|---|---|---|---|
| Chamber (979.20 / 980.05) | **Horizontal at ≈0.8 H** (shoulder), tip up 0–15°; butt overhangs ≈0.1 H behind the rear hand | **Arm straight back**, ≈0.5 H behind the sternum, at shoulder or ear height | At the front shoulder | **Leans back 5–15°** / chest open ≈90° | ≈30° | ≈0.1 H (wide base kept from the last hit) |
| Contact (979.38 / 980.17) | Horizontal at **≈0.65–0.75 H** (chest), slightly downhill | Arms straight, at chin height | Next to the rear hand | **≈35° forward** / squared | ≈90° | ≈0.15–0.2 H |
| End (979.57 / 980.40) | Pulls straight back along the same line | — | — | ≈25° | ≈70° | ≈0.15 H |

### Key poses: R1-4 (finisher)

| Pose | Spear | Rear hand | Front hand | Torso pitch / yaw | Front knee | Pelvis drop |
|---|---|---|---|---|---|---|
| Chamber (980.85) | Raised to **head height (0.9–1.0 H)**, foreshortened, so it is aimed at the target with the tip slightly down | At the ear, elbow high | At the face | Upright, slight lean back / open ≈60–90° | ≈30° | ≈0.1 H |
| Contact (981.17) | Horizontal at chest height (≈0.7 H) | Arms straight | Together | ≈35–40° | ≈90° | ≈0.18 H |
| Settle (981.50) | Drops ≈10° to ≈0.55 H | Arms straight | Together | **≈50°** | **≈100°**; the rear leg extends further | **≈0.25 H (deepest of the chain)** |
| End (982.30) | Back to the idle diagonal | Hip | Sternum | Upright | Straight | 0 |

### 1H light, for comparison (0:23, t = 34.45–35.0)

The windup is the same length: contact ≈35.0, **≈0.5 s** after the start (turn included). It is a one-arm thrust
at shoulder height. The right arm reaches fully forward and the **left arm is thrown straight back** as a
counterweight. The lunge is shallower and the torso pitches ≈30°. There is no shaft slide, because the right
hand alone pushes.

---

## 3. Two-handed light chain "Light attack 2" (cross-headed spear, the slash set): reference for the sweep

This is a different spear (with a crossbar head) that has its own slash-and-thrust R1 set. It is the only
source in the video for the **sweep and slash shapes** the fixture needs.

| Hit | Shape | Contact (4-hit run) | Notes |
|---|---|---|---|
| L2-1 | **Overhead diagonal slash.** The shaft rises over the head with the blade pointing back (1032.53–1032.93, 0.4 s), then whips down from high front-left to **shin height on the right** | 1043.3 (single run: 1033.05; start 1032.47, so **+0.58 s**) | The strike is **2 frames** of arc. It ends with the shaft horizontal at ≈0.15 H, wide stance ≈0.9 H, pelvis drop ≈0.2 H, back half-turned to the camera. Single-hit recovery to idle ≈1.5 s. |
| L2-2 | Low-to-chest thrust out of the wide slash stance. The shaft is drawn back across the body, then thrust | ≈1044.1 (+0.8) | Torso ≈30°, spear at ≈0.65 H |
| L2-3 | **Vertical lift and over-the-top swing into a thrust.** The shaft goes upright (1044.7–1044.8), swings over horizontally (1044.9), then thrusts | ≈1045.0 (+0.9) | Torso ≈35°, deep lunge, held to 1045.4 |
| L2-4 | High chamber with the blade above and behind the head (1045.5–1046.0, 0.5 s), then **snaps forward into a rising thrust** angled ≈15–20° up at shoulder height | ≈1046.05 (+1.05) | Widest stance of the set, ≈1.0 H. Held to 1046.8, idle at ≈1047.4. |

**Sweep data for the fixture:**
- The arc runs from about 45° above horizontal on the far side to the shin on the near side, about **120–150°**
  of shaft rotation.
- The plane is tilted ≈30–40° from vertical (a diagonal, not a flat sweep).
- The cut takes ≈2–3 frames (0.07–0.1 s) after a 0.4–0.5 s raise.

Heavy 3 (19:21, a tasselled spear) adds a **flat low sweep**: the tip drags across the front at knee height,
1163.1–1163.6, ≈0.5 s, about 120°. It turns into a thrust at ≈1163.68.

---

## 4. Heavy (R2) and charged heavy, two-handed

### Heavy 1 (18:21, the standard spear)

| Phase | Time | Pose |
|---|---|---|
| Start | 1102.70 | Idle diagonal |
| Spear vertical | 1102.90 | Shaft **upright**, tip above the head, hands at the chest. This is a twirl. |
| Tip dip | 1103.00–1103.20 | Tip swings down to knee height in front-left; body coiled and crouched |
| Level at hip | 1103.23–1103.40 | Shaft swung round to horizontal at the hip while the body turns square |
| Launch → contact | 1103.47 → **1103.55 (+0.85 s)** | Lunge thrust at chest height: torso ≈30°, wide base ≈0.9 H, pelvis drop ≈0.2 H |
| **Impact hold** | 1103.55–1104.30 (**0.75 s**) | Frozen at extension. Nothing moves except a slight settle. |
| Recovery | 1104.40–1105.00 | Back to idle. **Total ≈2.3 s.** |

**Heavy 1 → Heavy 2:** the second R2 is an **overhead chamber**. Both hands go above the head with the shaft
horizontal over the head (1107.50–1107.67, ≈0.2 s), then it **drives down into a low lunge thrust**. The shaft
is horizontal at ≈0.4 H (knee to hip), torso ≈55°, pelvis drop ≈0.25 H.
- Contact ≈1107.75, **1.48 s** after the first R2's contact.
- Hold to ≈1108.3. Idle at ≈1108.7 (≈0.95 s after contact).

### Charge 1 (20:25, the same spear, R2 held)

- **Charge pose (held):** 1226.9–1227.6, ≈0.7 s visible. The body is coiled and crouched, the tip is held low
  in front at ≈0.15 H, and both hands are at the right hip.
- **Release:** 1227.7. **Contact ≈1228.0**, ≈1.45 s after the start at ≈1226.55.
- The lunge is much longer: the character leaves the frame, **≈1.5–2 L of travel** (rough).
- The thrust is held at chest height to ≈1228.4.

### Other spears' heavies (for variety)

- **Heavy 2 (18:52, wooden spear):** a javelin chamber with the rear hand at the ear and the front arm pointing
  (1134.0–1134.2). Then a lunge thrust, contact ≈1134.35 (+0.75 s from the start at 1133.6). Then a second
  "pump" re-extension at 1134.7–1134.8.
- **Heavy 3 (19:21, tasselled spear):** a low knee-height sweep that turns into a thrust (§3).

---

## 5. Movement-linked attacks (two-handed)

| Attack | Lead-in | Contact | Shape | Recovery |
|---|---|---|---|---|
| **Running light** (23:00) | From the run carry: the spear drops to the hip and the tip points forward-down | **≈1386.05**, ≈0.25 s after the attack begins | A single big step into a lunge thrust, torso ≈40°, travel ≈1.5–2 L | Upright by 1386.47, idle by ≈1387.1 (≈1.0 s) |
| **Running heavy** (23:27) | **Javelin chamber**: shaft at shoulder height, rear hand by the head, front arm pointing (1409.9–1410.2) | **≈1410.40**, ≈0.5 s after the chamber starts | A leaping lunge thrust to a low lunge at ≈0.5 H | Low lunge held to 1411.0, then a slow rise |
| **Backstep attack** (23:54) | Lands from the backstep crouched (1436.1). Rises into a high overhead chamber (1436.17–1436.37). | **≈1436.45** (≈0.35 s after landing) | Forward lunge thrust, low | Idle ≈1437.0 |
| **Rolling attack** (24:21) | The roll ends crouched at ≈1468.9 | **≈1469.2** (≈0.3 s after the roll) | Rising thrust out of the crouch, at chest height | Idle by ≈1469.55. **Short: ≈0.65 s in total.** |
| **Jump light** (25:12) | Take-off 1514.0. In the air the spear is chambered horizontal at shoulder height (1514.3–1514.5). | **≈1514.75**, just before landing | **Downward-forward thrust ≈35° below horizontal** | Lands at 1514.9 crouched, tip pointing ≈45° down at the ground ahead; holds 0.4 s; up by ≈1515.5 |
| **Jump heavy** (25:38) | Airborne overhead chamber: both hands above the head, shaft horizontal (1540.1–1540.5) | **≈1540.7–1540.8** at landing | **Vertical plunge**: the spear is driven straight down into the ground in front of the feet | Crouched with the shaft vertical 1541.0–1541.3; pulls it out 1541.4–1541.6 |
| **Guard counter** (26:07) | From a block (1568.0) | Quick thrust ≈1568.4–1568.6 | Chest-level thrust straight off the guard line | — |

**Reach and standoff** (guard counter, with an enemy in shot): the spearman fights with the enemy's body
**≈1.5–2 H away**, at the end of the shaft. At contact the enemy is about 0.3 H inside the tip. After a thrust
the spear is **pulled back to the chamber within 0.13–0.2 s**. It never sits half-extended, so the threat
"reloads" quickly.

---

## 6. WHAT MAKES IT READ AS A SPEAR

1. **The tip moves on a straight line.** Every R1 contact puts the shaft within ±5–10° of horizontal, pointed
   at the target, and the out-stroke follows the same line as the return.
2. **The out-stroke is 2 frames (≈0.07 s); the return is 4–5 frames (0.13–0.17 s).** Thrusts snap out and come
   back slightly slower. Wind-ups and chambers carry the visible time (0.15–0.3 s).
3. **The rear hand drives a full ≈1.0 H relative to the chest**, from an arm straight back behind the body to
   both arms straight forward. The front hand moves only ≈0.35 H.
4. **The shaft slides through the front hand.** Hand spacing goes from ≈0.45 H (chamber) to ≈0.15 H (contact),
   ≈20% of the shaft.
5. **The lunge carries the body ≈0.5 H (≈1 L) forward**: the left foot leads, the rear leg locks straight, and
   the stance is ≈0.85 H long.
6. **The torso pitches 35–60° into the thrust** and goes **square to the target at contact**. It comes **from
   an open side-on chamber (≈90° yaw)**. The yaw unwinding adds to the reach.
7. **The pelvis drops 0.15–0.2 H on every thrust** (≈0.25 H on finishers). The spearman fights low.
8. **Reach:** the tip lands **≈1.3 H past the lead foot and ≈1.9 H from the rear foot**. Enemies are held at
   1.5–2 H.
9. **Chamber height steps up through the chain:** hip (hit 1), shoulder (hits 2–3), head (hit 4, held 0.25 s).
   That gives a 0.8 / 0.8 / 1.0 s rhythm.
10. **Finishers hold.** R1-4 settles deeper after contact (+0.1 H drop). The R2 thrust holds frozen for
    **0.75 s**. Weight shows in the hold, not in a slow swing.
11. **The idle threatens the target.** The shaft is ≈40° up with the tip at head height, the butt sits near the
    ground behind the right foot, and the rear hand is at the hip.
12. **Sweeps are rare and come from a raise.** The only slashes come after a 0.4–0.5 s overhead raise, through a
    120–150° diagonal arc in 2–3 frames, ending with the shaft low and horizontal at shin height.

---

## 7. R15 NOTES

**Proportions differ from the reference:**
- The ER spear is ≈1.5 H. The fixture is **11 studs on a 5-stud body, i.e. 2.2 H**, ≈45% longer.
- The fixture's grip point, 2.6 studs from the butt (0.52 H, 24% of its length), sits **between** ER's idle grip
  (≈0.6 H from the butt) and its chamber grip (≈0.1 H from the butt).
- With the rigid 2.6-stud grip, 8.4 studs (1.7 H) of shaft sit in front of the rear hand, against ER's ≈1.4 H.
  The tip will land ≈0.3 H further out. Either keep the lunge at ≈0.4 H, or treat the extra reach as part of the
  weapon's identity.
- The hip-level hit-1 thrust (0.5 H = 2.5 studs high) has ≥2.5 studs of clearance above the ground: fine.

**Shaft slide with a rigid fixture:**
- Weld the spear to **RightHand (rear)** at the 2.6-stud point.
- Drive the **LeftHand** IK target along the shaft axis: **≈2.3 studs** ahead of the rear hand in chamber, and
  **≈0.7 studs** at contact. That is the ER spacing of 0.45 H → 0.15 H.
- This reproduces the sliding front hand without moving the weld. Never key the left hand off the shaft line.

**Single waist joint:**
- Split the 35–60° thrust pitch: ≈20–25° on **LowerTorso** (the Root motor) plus ≈20–35° on **Waist**.
- Put most of the **90° chamber-to-contact yaw on Waist (≈50°)** and the rest on LowerTorso (≈40°) with the
  feet planted. Turning only the Waist will read as a twisting rubber torso.

**No clavicle:**
- ER's shoulder reaches forward ≈0.05–0.1 H at full extension (protraction). On R15, add that reach by closing
  the yaw and pitching the torso ≈5° further.
- Keep both elbows fully straight at contact.
- In the chamber, the rear arm "straight back" is ≈50–60° of shoulder extension. That is safe on R15.

**Shoulders deform above ~95° of elevation:**
- Affected poses: the R1-4 head-high chamber (hands at the ear and face), the R2-2 overhead chamber, the jump
  heavy chamber, and the L2 overhead raise. They need ≈120–150° in ER.
- Substitute: cap the upper arms at **≈90°** and make up the height with **≈10–15° of torso lean-back (Waist
  pitch −)** plus elbow flexion. Tilt the shaft with the hands (wrist) instead of lifting it.
- For the overhead R2 or jump heavy, key a **high-port at forehead height** (hands ≈1.0 H, elbows bent ≈90°)
  instead of arms straight above the head.

**No toe joint:**
- In the lunge, ER's rear foot is nearly flat with its heel up ≈10–20°.
- On R15, keep the **rear foot flat**, push it ≈0.05 H further back so the leg can lock straight, and rotate the
  foot outward ≈20–30° (a fencing-style rear foot), which reads correctly from the side.
- Do not pitch the rear foot past ≈15°, or the front of the foot sinks into the floor.

**Timing at 60 Hz:**
- Out-stroke: 4 frames. Hold: 10 frames. Return: 8–10 frames.
- Chambers: 9–18 frames. Hit-to-hit: ≈48 frames (0.8 s). Finisher: 60 frames.
- First-hit wind-up with no turn: ≈24 frames (0.4 s).

**Sweep for the fixture:**
- Use the L2-1 shape: a 0.4–0.5 s raise to ≈45° above horizontal on the far side, a 2–3 frame cut through
  ≈130°, then end low and horizontal at shin height.
- Rotate on a **≈35°-tilted plane** with the pelvis dropping ≈0.2 H.
- With a 2.2 H shaft, keep the sweep's lowest point ≥0.15 H (0.75 stud) above the ground at the tip, or it will
  clip the floor.
