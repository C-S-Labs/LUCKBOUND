# Elden Ring unarmed locomotion: measured study

Reference for tuning the retargeted mocap locomotion clips on the R15 player rig. Every number here was **estimated
by eye from contact sheets of a reference video**. None comes from game data. Treat them as targets with the stated
uncertainty, not ground truth.

- **Source:** YouTube, "Elden Ring Animations [Unarmed Movements] Walk cycle, Run, Sprint, Strafe, Jump Animations &
  Extras" (Video Game Animation References), https://www.youtube.com/watch?v=PVVQSZ6Lk44. The stream is 854x480 at
  30 fps and about 30:48 long.
- **Method:** the video was paused and seeked frame by frame in the browser, and the frames were drawn into contact
  sheets: overviews at 0.2 to 0.5 s, timing at 2 frames (0.067 s), and key poses at 1 to 2 frames. Seeks landed on
  frame centres ((n + 0.5) / 30).
  - The character's own body is the ruler. **Leg length (L)** is greater trochanter to floor, about 0.48 of standing
    height (H).
  - Angles are read in side views. "Side" shots in this video are often 3/4-rear, which slightly exaggerates forward
    lean, so lean values have been corrected down by a few degrees.
- **Time resolution:** at 30 fps one frame is 0.033 s. Every timing has an error of at least ±1 frame, and the game
  itself runs at 60. Event times quoted below are **video timestamps** in seconds, so the frames can be found again.
- **Character:** the starting armour, with a long cloth plume on the helmet. The plume swings with every rotation, and
  that swing is part of the "read" (see the R15 notes).
- **Camera:** the game camera follows the character in the walk, run and sprint sections, so absolute vertical bob
  could not be measured. Bob values below are **derived from the leg geometry** (knee flex and stride) and marked as
  derived.

Sample timestamps used (seconds): idle 0.5 to 12 (front 4 to 7, side 7.5, 3/4 9.0); idle turn 14.2 to 17.6; walk
side 36.0 to 38.3; walk front and back 44.0 to 45.2; walk stops 57.2 to 58.7 and 60.6 to 61.9; walk pivot 84.95 to
85.85; run start 102.3 to 103.9; run side 104.5 to 106.0; run front 118.0 to 118.75; run stop 124.8 to 126.35; run
pivot 153.3 to 154.85; sprint side 172.8 to 173.6; sprint back 181.6 to 182.35; sprint stop 196.3 to 197.85; sprint
pivot 221.6 to 222.8; walk 90° turn 239.2 to 240.75; run 90° turn 290.7 to 292.2; rotating in place 379.2 to 380.7;
idle jump 401.85 to 403.62; walk moving jump 478.6 to 480.35; run moving jump 548.0 to 549.5 (low confidence);
backstep 649.5 to 651.05; dodge roll 682.0 to 683.55.

---

## 1. Summary: the numbers to tune to

| Gait | Cycle (2 steps) | Step | Cadence | Torso pitch | Front foot ahead of pelvis at contact | Back-heel kick (heel height) | Elbow flex | Shoulder swing (fwd / back) |
|---|---|---|---|---|---|---|---|---|
| Walk | **1.20 s** (±0.05) | 0.60 s | ~100 steps/min | **~5°** (±3) | ~0.40 L | ~0.15 L | 20° (back) to 45° (front) | +15° / −20° (±5) |
| Run | **0.67 s** (±0.04) | 0.33 s | ~180 steps/min | **~15–18°** (±5) | ~0.40 L | ~0.45 L | **80–95°**, nearly fixed | +30° / −40° (±8) |
| Sprint | **0.57–0.60 s** (±0.04) | ~0.29 s | ~205 steps/min | **~30°** (±5) | ~0.30 L | **~0.6 L** (shin at or above horizontal) | ~90° (100° front, 80° back) | +55° / −55° (±10) |

Transitions:

| Transition | Total time | Key times |
|---|---|---|
| Idle 180° turn | ~0.6 s to settled | the rotation itself takes **0.20–0.27 s** |
| Walk stop | 0.35–0.6 s | closing step, no lean |
| Run stop | ~0.65 s | upright in 0.07 s; brake plants at +0.1 s and +0.25 s |
| Sprint stop | ~0.9 s | lean back ~12°; skids 0.3 s |
| Walk, run or sprint 180° pivot | — | the rotation is **0.15–0.2 s** (5–6 frames); the gait resumes immediately |
| 90° turn while moving | 0.15–0.2 s | the cycle is not interrupted |
| Idle jump | ~1.65 s overall | crouch 0.1 s; airborne ~0.65 s; landing absorb ~0.3 s, **~0.35 L deep**; idle by ~0.6 s after landing |
| Backstep | ~1.0 s | — |
| Dodge roll | ~0.8 s to upright, ~1.0 s to idle | — |

---

## 2. IDLE (0:00 to 0:13; front 4.0 to 7.0, side 7.5, 3/4 9.0)

- **Posture:** upright, with the chest slightly proud and the shoulders slightly raised and forward, a mild
  "armoured" hunch. The torso leans forward ~3–5° (±3). The head is carried slightly forward of the shoulders and is
  level. There is no slump.
- **Stance:**
  - The feet are a little narrower than the shoulders. The ankles are ~0.8x shoulder width apart, about 0.25 H between
    the foot centres.
  - The toes turn out ~10–15°. The feet are level with each other, with no stagger.
  - Weight is even, centred over the mid-foot.
- **Knees:** soft, ~5–10° flex. Not locked.
- **Arms:** this is the distinctive part.
  - The upper arms are **abducted ~15–20°** from the torso, so the arms hang clear of the body; the armour bulk pushes
    them out.
  - The elbows are bent **~20–30°**.
  - The hands are **closed fists**, at about crotch or upper-thigh height. Each sits ~1 fist-width outside the thigh
    and slightly forward of it: in the side view (7.5) the fist is just ahead of the thigh line.
  - The forearms angle very slightly inward, so the fists point a little toward the thighs.
- **Breathing and sway:** not measurable at this resolution. Across 4.0 to 7.0 s at 0.25 s steps there was no visible
  shoulder rise above ~1% of H and no visible weight shift. Treat breathing as very subtle: a 3–4 s period and under
  1° of chest pitch, if it is there at all. The idle reads as **still and planted**, not bouncy.
- **Idle 180° turn (14.2 to 17.6):**
  - **The rotation is fast: 0.20–0.27 s.** In one example the character faces right at 16.76, faces away at 16.83 to
    16.93, and faces left at 16.96.
  - The body turns as a block. It rotates through the back-facing pose in about 6 frames, the plume flies outward, and
    the arms swing out to ~30° abduction as the body comes round.
  - The turn ends in a **staggered stance**, one foot forward, with the torso leaning forward ~10°. The rear foot
    then closes and the body settles over ~0.3–0.35 s. It is settled about 0.55–0.6 s after the turn began.
  - No visible wind-up precedes the turn.

## 3. WALK (0:32 to 0:54; side 36.0 to 38.3, front and back 44 to 45.2)

**Cycle:** the contact poses fall at 36.33, 36.95, 37.55 and 38.17, so **step = 0.60–0.62 s and cycle = 1.2 s
(±0.05)**.

**Phases (fractions of the full cycle; contact = 0):**

| Event | Time after contact | Cycle fraction |
|---|---|---|
| Contact (heel strike) | 0 | 0.00 |
| Down (loading; foot flat; lowest pelvis, derived) | ~0.10 s | ~0.08 |
| Passing (swing foot beside stance foot) | ~0.30 s | ~0.25 |
| Up (swing knee forward; highest pelvis, derived) | ~0.40 s | ~0.33 |
| Next contact (other foot) | ~0.60 s | 0.50 |

**Legs:**
- **Stride:** at contact the front heel lands **~0.40 L ahead of the pelvis**, and the rear toe is **~0.6 L behind
  it**. Total foot separation is ~1.0 L.
- **Heel strike:** clear. The front ankle is dorsiflexed ~10–15° at contact and the foot rolls flat by about +0.1 s.
- **Knees:** ~5–10° at contact. Max swing flex is **~60–65°** (±10), around +0.2 s.
- **Rear leg:** the heel rises before the swing. Toe-off is clear, at ~+0.13 s (~0.11 of the cycle).
- **Back-heel kick:** low, ~0.15 L. Foot clearance in swing is small, ~0.05–0.08 L.
- **Pelvis bob (derived):** ~0.03–0.04 L, about 1.5–2% of H. The low point is ~0.1 s after contact.
- **Pelvis yaw (back view, 44.3 to 45.1):** ~±5°.
- **Lateral shift:** small. The feet track about hip width apart and do not cross.

**Torso:**
- Pitch is **~5° forward** (±3) and nearly constant. It is perhaps 2° more at contact than at passing.
- The shoulders counter-rotate against the pelvis, but only slightly: ~±5°.
- The chest stays proud. The torso does not bob forward and back.

**Arms (side 36.3 to 37.5, near arm = left):**
- **Swing is modest.** The upper arm reaches **~15° forward** at its forward extreme and **~20° back** at its back
  extreme (±5).
- The elbow is **~40–50°** at the forward extreme, with the forearm angled forward and the fist in front of the hip,
  and **~20°** at the back extreme, where the arm is nearly straight with the fist behind the hip.
- The arm swings opposite to the same-side leg: the near arm is forward when the near leg is back.
- **Hand height:** the fist stays between hip and upper thigh the whole time. It never rises above the waist.
- **Midline:**
  - The hands **never cross toward the midline**. In the back view the fists stay ~1 fist-width outside the hips at
    every phase, because the arms keep the same ~15° abduction as in idle.
  - The forward hand moves forward, not inward.
- **Hand pose:** loose fists, held throughout.

**Head:** level and steady. Bob follows the pelvis; there is no nod.

**Overall:** heavy and deliberate. The walk is slow (1.2 s cycle) with a long stride and a firm heel plant. Weight
sits slightly back over the heels at contact and rolls through. It is an "armoured soldier walking", not a stroll.

**Start (idle to walk, 55.25 to 55.5 and 62.08 onward):** no wind-up. The first step starts within ~0.1 s and the
full cycle is reached on the first stride. From idle, a 180° turn into walking turns in ~0.15 s and walks straight
off.

## 4. RUN (1:41 to 2:02; side 104.5 to 106.0, front 118.0 to 118.75)

**Cycle:** the contact poses fall at 105.12, 105.45 and 105.78, so **step = 0.33 s and cycle = 0.67 s (±0.04)**.
There is a short flight phase.

**Phases (contact = 0):**

| Event | Time after contact | Cycle fraction |
|---|---|---|
| Contact | 0 | 0.00 |
| Down (mid-stance; deepest knee; lowest pelvis) | ~0.06 s | ~0.09 |
| Toe-off | ~0.13 s | ~0.19 |
| Passing and flight (heel kicked up, swing knee forward) | ~0.20 s | ~0.30 |
| Up and reach (swing leg extending to land) | ~0.26 s | ~0.39 |
| Next contact | ~0.33 s | 0.50 |

**Legs:**
- **Stride:** the front foot lands **~0.40 L ahead of the pelvis** (±0.1), and the rear toe is ~0.9 L behind at
  toe-off.
- **Landing:** on the mid-foot or a light heel. It is flatter than the walk and has no exaggerated heel strike.
- **Stance knee:** ~20° at contact and **~35–45° at mid-stance**.
- **Swing:** max knee flex **~110–120°**. The back heel kicks to **~0.45 L**, with the shin about 30–45° above
  horizontal at the top.
- **Pelvis bob (derived):** ~0.07–0.09 L, about 3.5–4% of H. The low point is ~0.06 s after contact and the high
  point is in flight.
- **Hips:** in the front view the pelvis yaws ~±8° and rolls ~±4°.

**Torso:**
- **Pitch ~15–18° forward** (±5), held nearly constant.
- In the front view the shoulders counter-rotate **~±10–15°** against the pelvis.
- The head is forward and the chin slightly tucked. The eyes look ahead along the travel line.

**Arms:** the main signature.
- The **elbows are bent ~80–95°** and stay nearly fixed; the arm pumps from the shoulder.
- The upper arm swings **~30° forward** and **~40° back** (±8).
- At the forward extreme the fist sits in front of the belly or waist, ~1 fist ahead of the torso. At the back extreme
  it is at hip or buttock height, behind the torso.
- **Front view (118.0 to 118.75):**
  - The **elbows are held out from the body**, with upper-arm abduction ~20–25°. The arms frame the torso in a wide
    "A".
  - The forearms angle slightly inward, but the **fists stay outside or at the torso edge and do not cross the
    midline**.
  - The fists are closed, at waist to hip height.
- The shoulders are shrugged slightly up and forward.

**Head:** stable, with only the pelvis bob. It neither rolls nor nods.

**Overall:** grounded and powerful. The lean is moderate, the arms are bent and wide, and the steps are fast and
short-flighted. The weight sits forward over the stance foot.

**Start (idle to run, 102.3 to 103.0):** idle until 102.52. The first lean and step happen at 102.58, with the torso
pitching ~15° in one step, and the run reaches its full cycle by **~102.85, about 0.3 s, one step**. There is no
crouch wind-up.

## 5. SPRINT (2:48 to 3:09; side 172.8 to 173.6, back 181.6 to 182.35)

**Cycle:** matching poses at 172.88 and 173.48 give a **cycle of ~0.57–0.60 s and a step of ~0.29 s**. The flight
phase is longer than in the run.

**Phases (contact = 0):**

| Event | Time after contact | Cycle fraction |
|---|---|---|
| Contact (172.85) | 0 | 0.00 |
| Mid-stance | ~0.04 s | ~0.07 |
| Toe-off (172.92) | ~0.07–0.1 s | ~0.15 |
| Flight with high knee drive (172.98 to 173.05) | ~0.13–0.2 s | ~0.25–0.33 |
| Next contact (173.12) | ~0.27–0.29 s | 0.50 |

**Legs:**
- **Contact:** the foot lands **closer under the body than in the run, ~0.25–0.35 L ahead of the pelvis**, because of
  the lean. The rear leg extends to **~1.0 L behind** at toe-off, nearly straight.
- **Knee drive:** in flight the front thigh reaches **~70–80° of hip flexion**.
- **Swing:** max knee flex **~130°**. The back heel kicks to **~0.55–0.65 L**, with the shin at or above horizontal.
- **Pelvis bob (derived):** ~0.1 L, about 5% of H. The low point is just after contact.

**Torso:**
- **Pitch ~30° forward** (±5, between 25 and 35).
- From behind the shoulders counter-rotate **~±15–20°**.
- The head is forward and down, and the neck extends to keep the eyes forward.

**Arms:** a big pump.
- The **elbows stay bent ~90°**: ~100° at the forward extreme and ~80° at the back.
- The upper arm swings **~+50–60° forward and −50–60° back** (±10).
- The forward fist rises to **chest or chin height** in front of the face line. The back elbow rises high behind the
  torso, with the fist at or above the back of the hip.
- **Back view:** the **elbows flare outward** (~30–35° abduction). The **hands do not cross the midline**: they pump
  fore and aft outside the torso silhouette. The fists are closed.

**Overall:** aggressive and committed. It is a "charging" sprint with a deep lean, a big arm pump and high heels.

**Start (170.0 to 171.0):** like the run start. The character leans and is at full cycle within ~1–1.5 steps.

## 6. KEY POSES (degrees; flex is positive)

Conventions:
- **Torso pitch:** forward lean of the chest from vertical.
- **Hip flex:** thigh forward of vertical; negative means extension behind.
- **Knee flex:** 0 is straight.
- **Shoulder flex:** upper arm forward of vertical; negative is back.
- **Elbow flex:** 0 is straight.
- **L and R:** L is the leg in contact at "contact". Arms are opposite to the same-side leg.

Tolerances: ±5° for torso, ±10° for hips and knees, ±10–15° for shoulders and elbows.

### Walk (cycle 1.2 s)

| Pose (time) | Torso pitch | Hip L | Hip R | Knee L | Knee R | Shoulder L | Shoulder R | Elbow L | Elbow R |
|---|---|---|---|---|---|---|---|---|---|
| Contact (0.00 s), L heel down | 6 | +25 | −15 | 5 | 15 | −20 | +15 | 20 | 45 |
| Down (0.10 s) | 5 | +20 | −15 | 15 | 30 | −15 | +12 | 22 | 40 |
| Passing (0.30 s) | 4 | 0 | +5 | 8 | 60 | 0 | 0 | 30 | 30 |
| Up (0.40 s) | 5 | −10 | +25 | 5 | 40 | +8 | −10 | 38 | 25 |

### Run (cycle 0.67 s)

| Pose (time) | Torso pitch | Hip L | Hip R | Knee L | Knee R | Shoulder L | Shoulder R | Elbow L | Elbow R |
|---|---|---|---|---|---|---|---|---|---|
| Contact (0.00 s) | 16 | +30 | −20 | 20 | 50 | −40 | +30 | 85 | 90 |
| Down (0.06 s) | 17 | +15 | −10 | 40 | 80 | −30 | +25 | 85 | 90 |
| Passing and flight (0.20 s) | 16 | −20 | +25 | 25 | 115 | +10 | −20 | 90 | 85 |
| Up and reach (0.26 s) | 15 | −25 | +45 | 35 | 70 | +25 | −35 | 90 | 85 |

### Sprint (cycle ~0.58 s)

| Pose (time) | Torso pitch | Hip L | Hip R | Knee L | Knee R | Shoulder L | Shoulder R | Elbow L | Elbow R |
|---|---|---|---|---|---|---|---|---|---|
| Contact (0.00 s) | 30 | +25 | −30 | 25 | 60 | −55 | +50 | 80 | 100 |
| Down (0.04 s) | 31 | +10 | −20 | 40 | 90 | −45 | +45 | 80 | 100 |
| Passing and flight (0.14 s) | 29 | −30 | +40 | 30 | 130 | +10 | −20 | 90 | 90 |
| Up and knee drive (0.20 s) | 28 | −35 | +75 | 60 | 90 | +50 | −55 | 100 | 80 |

Hip angles are relative to vertical, not to the torso. With a 30° torso pitch, a hip angle of +75° to vertical means
about 105° of thigh-to-torso closure in the rig's hip joint.

## 7. STOPS

| Stop | Total time to settled | Phases | Planting foot | Lean | Arms |
|---|---|---|---|---|---|
| **Walk stop** (57.2 to 58.7; 60.6 to 61.9) | **0.35–0.6 s** after the last contact | The last normal contact is at 0. The trailing foot makes a short closing step and lands beside the stance foot at **+0.2–0.25 s**. A small settle follows; settled at **+0.35–0.45 s**. | Either foot. The two examples (57.75 and 60.98) differ only in which foot closes. Both close the trailing foot to a parallel idle stance. | None visible. The body goes from ~5° to the ~3–5° idle lean. There is no backward brake lean. | The swing damps to the idle hang within the closing step. |
| **Run stop** (125.25 to 126.0) | **~0.65 s** | The last run stride is at 0. **The torso goes upright by +0.07 s** (16° to ~3°). The first brake plant (front foot, knee ~25°) is at **+0.10 s**. The second foot plants with the knees bent (~30°) in a staggered stance at **+0.25 s**. The trailing foot closes and the body rises to idle over +0.4 to +0.65 s. | The brake foot is the next foot in the cycle; there is no special lead. | Briefly upright to ~3–5° back at the plants, then neutral. Absorption is a ~0.05 L pelvis drop at the second plant. | The arms drop from the run pump to a low hang immediately, by +0.1 s. The elbows open to ~30°. |
| **Sprint stop** (196.5 to 197.5) | **~0.9 s** | The last sprint stride is at 0. A **skid plant** with the front foot well ahead (~0.6 L) comes at **+0.06–0.1 s**. The **torso leans back ~10–15°** and the knees flex ~40–50° (crouched brake) from +0.1 to +0.35 s. The torso comes back through vertical to **~10° forward** (momentum catch) at +0.4 s. The rear foot steps up to a staggered stance at +0.5 s, and the body rises and settles by **+0.85–0.95 s**. | The lead foot is the next in the cycle. | Back ~12° (±5) during the skid, then forward ~10° on the catch. | The arms come **forward and out, held low**, with the fists in front of the hips: a counterbalance during the skid. They return to the hang on the catch. |

All three stops end in the normal idle. There is no "breathing heavily" stop at this level of unarmed play.

## 8. PIVOTS (180° while moving)

All three gaits use the **same structure**: plant one foot, then rotate the whole body as a block through the
camera-facing (or away-facing) orientation in **0.15–0.2 s** (5–6 frames). The gait resumes in the new direction with
no deceleration phase.

| Pivot | Rotation window | Body during the turn | After |
|---|---|---|---|
| **Walk** (85.25 to 85.42) | ~0.17 s | Upright, feet roughly together under the body. The arms hang slightly out. | Walking in the new direction from the next frame. The full cycle is reached at once. |
| **Run** (153.85 to 154.07) | ~0.2 s | Torso **upright** (the run lean is dropped for the turn), feet planted ~hip width or wider, arms out at ~30° abduction. | Running again at +0.25 s; the lean returns within one step. |
| **Sprint** (222.47 to 222.62) | ~0.15 s | **Compact crouch:** knees ~40°, torso ~10–15° forward, feet wide. The body drops briefly, about 0.05–0.08 L. | Sprinting in the new direction **already leaning ~25–30°** at +0.15 s. There is no re-acceleration pose. |

The design takeaway: **pivots are near-instant turns, not decelerate-turn-accelerate sequences.** The hair plume
swinging out sells the rotation.

## 9. 90° TURNS WHILE MOVING

- **Walk (239.7 to 239.9, 240.28 to 240.42):** the body yaws 90° in **~0.15–0.2 s** in the middle of the cycle. The
  step pattern continues without a break. No bank or lean into the turn is visible. The plume swings out.
- **Run (290.98 to 291.12):** about 0.15–0.2 s. The cycle is uninterrupted, with at most a slight inward bank
  (~5–10°, low confidence at this resolution).
- **Sprint (5:37 section):** not studied frame by frame. The overview shows the same pattern: a fast yaw with the
  cycle maintained.

In other words, the game turns the root quickly and the locomotion cycle simply keeps playing. No dedicated
banked-turn animations are evident for unarmed movement.

## 10. ROTATING IN PLACE (6:17; 379.2 to 380.7)

There is **no dedicated turn-in-place animation**. With the stick spun in a circle, the character **walks or runs in
a tight circle** (radius ~0.3–0.5 m) using the normal locomotion cycle, and the root yaws continuously. One full 360°
took **~0.75 s** at walk speed (front-facing at 379.68, again at 380.42). The steps stay normal size and there is no
crossover shuffle.

## 11. JUMPS

**Idle jump (401.85 to 403.62):**

| Phase | Time (rel. 401.95 = 0) | Pose |
|---|---|---|
| Anticipation crouch | 0 to **0.10 s** | Knees ~40°, torso forward ~20°, arms swing down and back. The pelvis drops ~0.15 L. **Short and shallow.** |
| Take-off | ~0.15–0.2 s | Legs extend and the arms swing up. |
| Airborne | **~0.20 to ~0.85 s (~0.65 s)** | **Tuck:** both knees pulled up to ~90° hip flexion, shins hanging, torso nearly upright (~5–10° forward). **One forearm raised in front at chest or face height** (elbow ~90°), the other arm back and out. At the apex (~0.5 s) the knees are tightest, near chest level. On the way down (~0.75 s) the legs extend toward the ground and the torso pitches forward ~15°. |
| Landing absorb | ~0.95 to ~1.25 s | **Deep:** the pelvis drops **~0.35 L (±0.1)**, the knees reach ~90°, and the torso pitches **~35–40° forward**. The arms come forward and down for balance. |
| Recover | to **~1.6 s** | Rises to the idle stance. It is near-idle about 0.6 s after landing. |

**Walk to jump moving (478.6 to 479.7):** the anticipation is **absorbed into the walk step**: there is ~0.05–0.1 s
of forward-leaning push-off (torso ~25°) and no separate crouch. The air pose is the **same tuck** as the idle jump,
with one arm forward. It is airborne ~0.5–0.55 s (478.85 to 479.4). The landing absorb is deep but shorter, about
0.1–0.15 s, and walking resumes ~0.2–0.25 s after landing.

**Running jump (548.5 to 549.4), low confidence:** the framing was poor. The visible frames show the run stride
carried into the air as a **split-leg leap** (front knee up, rear leg trailing), with a crouched landing at
~548.95 to 549.1. The sprint jump (10:10 section) was not resolved frame by frame.

**Takeaways for all jumps:**
- The anticipation is short (≤0.1 s) or absent.
- The airborne pose is a **knee tuck with one arm raised forward**.
- The landing absorbs **heavily** and is the "weight" moment.

## 12. BACKSTEP (10:48; 649.4 to 650.5)

- **Total ~1.0 s** to idle.
- **0 to 0.1 s:** a small dip, then a **low hop backward**. The torso leans **forward ~20°** (it does not lean back),
  the knees bend ~40°, and the arms come forward and out with the fists in front of the hips, wider than the body.
- **0.1 to 0.35 s:** short and low airborne travel, about 0.6–0.8 L of distance, with the feet apart front to back.
- **0.35 to 0.75 s:** lands in a **wide crouched stance**. The knees reach ~60°, the torso is ~20–25° forward, and the
  arms are held out to the sides and forward at waist height: a guarded crouch.
- **0.75 to 1.0 s:** rises to idle.

The silhouette is "crouched, guarded, arms wide", never upright.

## 13. DODGE ROLL (11:17; 682.0 to 683.0)

| Phase | Time (rel. 682.03) | Pose |
|---|---|---|
| Lunge step | 0 to 0.07 s | A big forward step. The torso pitches **~45°** and the lead arm reaches down. |
| Dive | ~0.07 to 0.15 s | The body is nearly horizontal and the lead hand or shoulder heads for the ground. |
| Roll | ~0.15 to 0.4 s | Shoulder roll, with the legs coming over (legs up at ~0.25 s) and the body tightly tucked. |
| Up to crouch | ~0.4 to 0.55 s | Lands on the feet in a deep crouch, knees ~90°+, torso ~40° forward. |
| Rise | ~0.55 to 0.8 s | Through a half-kneel to upright. |
| Settle | to ~1.0 s | Idle, or straight into the next movement. |

The rest of the video is full of rolls chained into running; the roll exits directly into the gait from the crouch
phase.

---

## 14. WHAT MAKES IT READ AS ELDEN RING

1. **A slow, heavy walk.** The cycle is **1.2 s** (100 steps/min), the stride is long (heel ~0.4 L ahead of the
   pelvis), the heel strike is clear, and the torso is nearly upright (~5°). Speeding the walk past ~0.95 s per cycle
   makes it read as "game-y" and light.
2. **Arms always held away from the body.** The upper arms keep **~15–20° of abduction** in idle and walk, and
   **~20–35° in run and sprint**. **The hands never cross the midline** in any gait. Arms that swing across the chest
   are the single most "non-ER" read.
3. **Closed fists, everywhere.** No open or relaxed hands in idle or in any gait.
4. **Gait-specific elbows.** The walk elbow is soft and varies between **20 and 45°**. The run and sprint elbows are
   locked at **~90°**, with the pump coming from the shoulder.
5. **Arm amplitude that scales hard with speed.** Shoulder swing grows from **±15–20° (walk)** to **+30/−40° (run)**
   to **±55° (sprint)**. The sprint's forward fist reaches chest or chin height.
6. **Lean steps by gait:** **~5° walk, ~16° run, ~30° sprint**, held almost constant through the cycle rather than
   oscillating.
7. **Back-heel kick that scales with speed:** **0.15 L walk, 0.45 L run, ~0.6 L sprint**. The high sprint heel is a
   big part of the "charging" read.
8. **Fast cadence above walk:** the run cycle is **0.67 s** and the sprint **~0.58 s**. These are fast relative to the
   long walk, and the gap between walk and run is intentionally large.
9. **Near-instant direction changes.** 180° pivots and 90° turns complete in **0.15–0.2 s**, with no
   decelerate-and-reaccelerate pose. Only stops have braking, and only the sprint stop leans back (~12°, about
   0.9 s).
10. **A still, planted idle:** soft knees (~5–10°), a slight armoured hunch, and almost no breathing or sway.
11. **Jumps that are quick up, heavy down.** The crouch is ≤0.1 s and the air pose is a knee tuck with one arm
    forward. The landing absorbs **~0.35 L** over ~0.3 s.
12. **Defensive evasions in a crouch:** the backstep lands in a wide crouch with the arms out (~20–25° forward lean),
    and the roll recovers through a deep crouch. Neither returns to upright before ~0.6 s.

## 15. R15 NOTES

| ER feature | R15 limitation | Closest substitute |
|---|---|---|
| Shoulder shrug and the forward "armoured hunch"; elbow flare in the sprint driven partly by the scapula | **No clavicle or scapula.** R15 goes UpperTorso → UpperArm directly at the shoulder joint. | Put the shrug into **UpperTorso pitch** (+2–4° forward) and raise the arm carriage with **extra shoulder abduction** (+5° on top of the measured abduction). For the sprint flare, use ~30–35° shoulder abduction plus a little shoulder internal rotation so the forearm still pumps fore and aft. |
| Separate pelvis yaw and roll versus chest counter-rotation (walk ±5°, run ±10–15°, sprint ±15–20°) | **One waist joint** (LowerTorso → UpperTorso) and no spine chain. | Drive **pelvis yaw and roll on the root (LowerTorso)** and **counter-rotation on the Waist** with about the measured amplitude. The Waist must carry pitch (lean) and counter-yaw together. Keep the lean mostly on the **root** (LowerTorso pitch ~60% of the total) and the rest on the Waist, so the hips do not look broken. |
| Neck extension keeping the eyes forward with a 30° sprint lean | One Neck joint, and the Head is rigid. | Counter-pitch the **Neck by ~−20° to −25°** in the sprint and ~−10° in the run, so the face stays near level. |
| Toe-off and heel roll (walk heel strike, run and sprint push-off) | **No toe joint.** The foot is a single rigid part from the ankle. | Fake the heel roll with **ankle dorsiflexion ~10–15° at contact** and **plantarflexion ~25–35° at toe-off**. Expect toe-off to look stiffer. Keep feet flat at mid-stance to avoid floor sliding. Lifting the heel slightly earlier (by ~0.03 s) reads as a toe bend. |
| Fist pose | **No fingers** on standard R15; the hand is one part. | Choose or author a **closed-fist hand mesh** (or rely on the avatar's) and keep the **wrist neutral to slightly flexed**. The read comes from the fist position, not the finger pose. |
| Hair or cloth plume swing on turns | No secondary-motion bones on the standard rig. | Optional: add an accessory with a **physics constraint or spring** on the head, or overshoot the Head yaw by ~5° on 180° turns for a similar "whip" read. |
| Knee and elbow twist (ER knees track slightly outward; forearms pronate in the pump) | R15 knees and elbows are effectively hinges in Motor6D animation; twist is on the hip and shoulder. | Put the small rotations into **hip and shoulder internal or external rotation**: hips ~5–10° external in idle (toe-out), shoulders ~10° internal in run and sprint. |
| Pelvis bob (walk ~0.035 L, run ~0.08 L, sprint ~0.1 L) | None. The root is free. | Apply it as **LowerTorso (root) Y translation**, with the low point at the "down" pose (+0.10 s walk, +0.06 s run, +0.04 s sprint). Make sure the retarget does not flatten root translation. |
| Turn-in-place, pivots and 90° turns are root-yaw-driven | — | Do not author dedicated pivot clips first. Drive **fast root yaw (180° in 0.15–0.2 s)** in code with the gait clip continuing. Add an upright "plant" blend layer for the run pivot and a crouch layer for the sprint pivot. Stops are the only transitions that need their own clips. |

Things this study could not measure reliably:
- The absolute vertical bob (the camera follows).
- The breathing period and amplitude (under the resolution).
- Running and sprint jumps frame by frame (bad framing).
- The sprint 90° turn.

If any of these turns out to matter, re-open the timestamps listed at the top and re-measure with a tighter crop.
