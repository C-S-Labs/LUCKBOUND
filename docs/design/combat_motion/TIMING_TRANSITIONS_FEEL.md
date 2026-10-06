# Combat timing, transitions and feel: research spec

Status: research spec, not yet implemented. Written 2026-10-06. Nothing here changes code; every number is a
proposal to be tuned in Studio by the owner.

Labels used throughout: **[OBS]** = observed in a cited source or in this repo; **[INF]** = my inference or
design recommendation. Frame counts assume the Roblox 30 fps clip rate (1 frame = 0.0333 s) unless stated.

Repo facts this spec is anchored to (all [OBS], read 2026-10-06):

- `GameConfig.Locomotion`: stamina 100, regen 30/s after 0.45 s delay (1.1 s after hitting zero), roll cost 22 (expedition), backstep
  0.6 of roll, air dash 18, jump 10; roll 0.52 s / 18 studs / 0.12 s recovery / i-frames 0.05 to 0.44 s; backstep 0.32 s, i-frames 0.02 to
  0.16; air dash 0.32 s at 70 studs/s; acceleration 0.12 s, deceleration 0.08 s, hard landing speed 72 for 0.3 s at 0.35x.
- `GameConfig.CharacterAnimation`: FadeSeconds 0.18, AirFadeSeconds 0.1, StanceFadeSeconds 0.2, CombatFadeInSeconds 0.07,
  CombatFadeOutSeconds 0.18, EquipmentFadeSeconds 0.15, CombatReadySeconds 2.5; InputBufferSeconds (combat) 0.35.
- `CharacterAnimator`: locomotion Movement priority, stance carry Action, rolls/backstep/air dash Action2, attacks Action3 with
  `track:Play(CombatFadeInSeconds)`, stopped with `CombatFadeOutSeconds`.
- `CombatCore`: a buffered combo intent is stored with expiry (InputBufferSeconds), is rejected before `Combo.OpenAt`, and fires the
  successor at `Combo.TransitionAt`. `Cancels = { ROLL = {From, To} }` per attack.
- Fixtures today (Startup/Active/Recovery, stamina, damage): sword L1 .16/.16/.30 12 x1.0; L2 .14/.18/.36 12 x1.1; L3 .20/.18/.40 14 x1.4;
  heavy .32/.20/.42 22 x1.8; two-hand L1 .24/.18/.42 16 x1.5; L2 .22/.18/.46 16 x1.6; H .36/.22/.50 28 x2.6; greatsword L1 .45/.22/.60 28
  x3.0, L2 .40/.22/.65 28 x3.2, H .80/.22/.90 38 x4.5; spear L1 .22/-/.46 14 x1.2, L2 .26/-/.55 18 x1.6, H .34/-/.50 22 x1.8; staff
  cast .35/-/.50 10 x1.0, heavy cast .60/.10/.70 20 x2.4; staff melee L1 .26/-/.46 12 x1.2, H .30/-/.50 18 x1.8.

---

## A. Principles and findings

### A1. Responsiveness beats realism; spend frames on follow-through, not wind-up
- Game-animation guidance: anticipation is longer for NPCs (so the player can react) and short for the player character; the
  "feel" of the player character takes precedence over animation aesthetics; follow-through has fewer gameplay restrictions than
  anticipation because the action has already happened, so the player should be allowed to input a new command before follow-through ends.
  Too little anticipation: no weight. Too much: removes agency. Source: https://www.gameanim.com/?p=115 and
  https://gamedeveloper.com/production/the-12-principles-of-animation-in-video-games **[OBS]**.
- A working compromise: respond to input within one or two frames and put the character-frame budget into impact pose and follow-through
  (exaggerate the strike and kickback pose instead of lengthening the start). **[OBS]** same sources. **[INF]** For LUCKBOUND this means the
  first visible pose change of an attack lands on the first 30 fps frame after the server-accepted/predicted input, and weight is sold by
  the contact pose, hit-stop and slow settle.
- Dark Souls 3 input response is measured at about 60 to 100 ms and is considered tight by industry standards **[OBS]**
  (https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3). **[INF]** Budget for LUCKBOUND: first motion
  <= 33 ms after predicted input, hit-active <= 200 ms for any sword/spear/staff light attack.

### A2. Souls reference numbers (motion references only, not copies)
- Enemy-attack readability: signal plus active must be at least about 340 ms for experienced players to react; end pose at least 240 ms if
  used as bait and 170 ms to confirm the end; five phases: opening pose, attack signal, attack, end pose, return. Medium roll gives 433 ms
  of invulnerability from the first frame. **[OBS]** (Game Developer article above). LUCKBOUND's roll i-frames (0.05 to 0.44 = 0.39 s)
  and 0.52 s roll are in the same family; enemy tells in ENEMY_AI.md are the place the 340 ms rule applies, not player attacks. **[INF]**
- Elden Ring roll classes (reported): light and medium load 13 i-frames and 8 recovery frames, heavy load 12 i-frames and 16 recovery
  frames; light rolls go farther; heavy recovery is about twice as long; rolls and backsteps cost 12 stamina regardless of load; load over
  70 percent slows stamina regeneration. **[OBS, secondary: search summary of https://eldenring.wiki.gg/wiki/Equip_Load and
  https://twinfinite.net/guides/elden-ring-dodge-rolls-equip-load-explained/; the wiki page itself did not list frame counts, and I did not
  verify the base fps of the quoted frames]**. **[INF]** Take the shape (mass changes recovery and distance, not i-frame count much) and
  apply it to weapon mass class in section F.
- Elden Ring buffering: once you press a button it queues and fires at the next available chance; you cannot cancel an attack into a
  dodge; hyper armor protects heavier weapon swings only for a set run of frames mid-swing. **[OBS]** (Bandai Namco combat guide,
  Steam discussions via search; https://eldenring.wiki.gg/wiki/Super_Armor). Dark Souls 3's queue was reported at 1+ seconds, which causes
  unintended rolls on recovery. **[OBS, anecdotal Steam threads]** **[INF]** LUCKBOUND's 0.35 s buffer is the sane side of that; do not
  lengthen it.
- Souls stamina economy: every attack is a quantified commitment; lights are low time and low stamina and can be strung into small
  windows, heavies cost a lot with long anticipation and follow-through. **[OBS]** https://www.gamedeveloper.com/design/stamina-in-death-of-a-wish.

### A3. Cancels and buffers
- Cancel taxonomy (Eric Williams): partial cancels (pre-hit or post-hit frames) versus complete cancels; execution by Buffer method
  (store and fire when valid) or Instant method. God of War favours pre-hit cancels for accessibility and reserves post-hit restrictions for
  high-damage moves; Ninja Gaiden is strictly post-hit. **[OBS]** https://www.gamedeveloper.com/game-platforms/combat-canceled-i-god-of-war-i-action-game-design.
  God of War 2018: nearly everything cancelable into another move ("if players can think it, they can do it"). **[OBS]** PlayStation blog
  via search (https://blog.playstation.com/?p=370399). Monster Hunter's animation-priority commitment is the opposite pole;
  mashing dodge out of attacks there creates a punishing long recovery. **[OBS, forum-level]**
- Buffer length trade-off: too short ineffective, too long sluggish and misfires; adaptive buffer shorter in fast sequences
  (https://www.wayline.io/blog/art-of-input-buffering **[OBS]**). For Honor treats about 100 ms as its design buffer and cuts the first
  100 ms of attack animation shown to the defender so a 400 ms attack gives about 200 to 300 ms of reaction
  (https://www.ubisoft.com/en-au/game/for-honor/news-updates/9OPowoU28h2YRO8zSvw5z/testing-grounds-how-attacks-are-changing **[OBS]**).
- **[INF]** LUCKBOUND choice: souls-style committal (no free attack-to-roll cancel on heavies) but a defined partial roll cancel
  late in recovery (already in data) plus a combo buffer; no attack-to-attack cancel except via `Combo`.

### A4. Hit-stop, shake
- Hit-stop effective range: 50 to 100 ms on a heavy hit; keep short, 60 to 120 ms is plenty; freeze only attacker and target, not UI or
  audio or the rest of the world; heavier impacts longer (https://www.wayline.io/learn/game-feel/1,
  https://bugnet.io/blog/how-to-fix-hitstop-or-freeze-frame-feeling-off, https://bugnet.io/blog/how-to-use-hit-pause-to-make-impacts-feel-powerful) **[OBS]**.
  One study of blow-away attacks found 0.1 to 0.2 s hit-stop optimal (https://ken.ieice.org/ken/paper/20230315OCSt/eng/ via search) **[OBS,
  that was a knock-away scenario, so treat as an upper bound]**. Monster Hunter Wilds' reduced hit-stop was widely read as weightless **[OBS, press]**
  (https://www.pushsquare.com/news/2024/11/fans-work-out-why-monster-hunter-wilds-feels-so-weird-and-weightless-in-ps5-beta).
- Camera shake: 0.15 to 0.25 s for hits and landings as a decaying spike, high frequency low amplitude, eased in and out, never on routine
  actions (https://www.strayspark.studio/blog/camera-shake-game-feel-without-motion-sickness, https://uhiyama-lab.com/en/notes/ue/game-feel-hit-feedback/) **[OBS]**.

### A5. Transitions
- Standard crossfade evaluates both source and target; inertialization instead carries the source's velocity and acceleration into the new
  clip and decays the offset, no source sampling (Gears of War 4, Bollo, GDC 2018; https://www.gdcvault.com/play/1025165/Inertialization,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AnimNode_DeadBlending) **[OBS]**. Roblox has no inertialization
  node; its only blend tool is track weight with `fadeTime` (default 0.1 s) and priority overrides (https://create.roblox.com/docs/en-us/reference/engine/classes/AnimationTrack)
  **[OBS]**. **[INF]** We approximate it with (a) matching authored end/start poses (section C), (b) short fades with velocity continued
  by the movement layer, and (c) the procedural layer carrying lean/offset and decaying it.
- Motion matching selects a frame already mid-stride so turns and starts are nearly invisible versus triggering a clip from frame 0
  (https://motion-matching-for-unity.readthedocs.io/en/latest/animation-guide/ **[OBS]**). **[INF]** We cannot motion-match; the
  substitute is phase-offsetting: start the next clip at `TimePosition` matching the current stride phase wherever the clip is a cycle.
- Root motion versus in-place: in-place with code-driven displacement is easier to blend and gives exact distance control for dodges and
  attack steps (https://mocaponline.com/blogs/mocap-news/root-motion-vs-in-place-animation **[OBS]**). **[INF]** Matches ours: clips are
  in place, `Attack.Movement { StepSpeed, StepSeconds, StepStartAt }` is the root motion.

### A6. Server authority and 30 fps
- Roblox combat norms: client plays the animation immediately and sends StartAttack; server ignores client timestamps, estimates
  latency (ping/2) and rewinds; at 200 ms+ ping the animation and hitbox desynchronize unless the server runs its own timeline
  (https://devforum.roblox.com/t/combat-system-with-rollback/3685525, https://devforum.roblox.com/t/combat-animation-desynchronization-with-high-ping/4073377,
  https://create.roblox.com/docs/en-us/projects/server-authority) **[OBS]**. **[INF]** LUCKBOUND's `CombatCore` timeline is the server clock; the client
  predicts the same pure core. Keep hit-stop cosmetic and client-side so it never moves the server timeline (E3).
- 30 fps clip mapping **[INF]**: all authored timings should be multiples of 1/30 s. Table seconds below are rounded to 0.02; the
  authoring rule is `round(seconds * 30)` frames. 0.16 s = 5 f, 0.20 = 6, 0.30 = 9, 0.40 = 12, 0.60 = 18, 0.80 = 24. Markers
  (`GetMarkerReachedSignal`) tag Contact, Combo and Recover so the clip, not a magic number, owns the contact frame; the data timeline
  must equal the clip marker times within 1 frame (check G1).

---

## B. Recommended timings

Conventions: `Startup` = input to active-begin; `Active` = damage sweep; `Recovery` = active-end to free. `Open` = `Combo.OpenAt`
(buffer accepted from here), `Trans` = `Combo.TransitionAt` (next attack's pose begins; replaces the whole of Recovery for a chained hit).
`RollCancel` = `Cancels.ROLL` window. Times in seconds from attack start, nearest 0.02. A linked attack (L2, L3) starts from the previous
pose, so its Startup can be shorter than the entry attack: that is the whole point of momentum inheritance. "Contact" is the Active midpoint;
`contact%` = contact / (Trans if chained, else Startup+Active+Recovery) so the number reflects the clip actually played.

Damage multiplier column keeps the repo's per-attack `Damage`. Stamina keeps the repo's convention (start any attack above 0 stamina).

| Class | Attack | Startup | Active | Recovery | Open | Trans | RollCancel | Stam | Dmg | contact% |
|---|---|---|---|---|---|---|---|---|---|---|
| Sword 1H | L1 | 0.16 | 0.14 | 0.30 | 0.18 | 0.40 | 0.30 to 0.58 | 12 | 1.0 | 58 (23/40) |
| Sword 1H | L2 | 0.12 | 0.16 | 0.34 | 0.16 | 0.38 | 0.28 to 0.58 | 12 | 1.1 | 55 |
| Sword 1H | L3 (finisher) | 0.18 | 0.16 | 0.40 | - | - | 0.40 to 0.72 | 14 | 1.4 | 45 (0.26/0.74) |
| Sword 1H | Heavy | 0.30 | 0.18 | 0.42 | - | - | 0.62 to 0.90 | 22 | 1.8 | 46 |
| Sword 2H | L1 | 0.22 | 0.16 | 0.40 | 0.28 | 0.54 | 0.50 to 0.78 | 16 | 1.5 | 56 |
| Sword 2H | L2 | 0.20 | 0.16 | 0.44 | - | - | 0.50 to 0.80 | 16 | 1.6 | 47 |
| Sword 2H | Heavy | 0.34 | 0.20 | 0.48 | - | - | 0.70 to 0.98 | 28 | 2.6 | 47 |
| Greatsword | L1 | 0.38 | 0.20 | 0.58 | 0.60 | 0.86 | 0.70 to 1.04 | 26 | 3.0 | 56 |
| Greatsword | L2 | 0.34 | 0.20 | 0.62 | 0.58 | 0.84 | 0.70 to 1.06 | 26 | 3.2 | 52 |
| Greatsword | L3 (new, finisher) | 0.40 | 0.22 | 0.68 | - | - | 0.80 to 1.16 | 30 | 3.8 | 48 |
| Greatsword | Heavy | 0.64 | 0.22 | 0.80 | - | - | 1.14 to 1.54 | 36 | 4.5 | 44 |
| Spear | L1 (thrust) | 0.20 | 0.14 | 0.40 | 0.24 | 0.44 | 0.34 to 0.62 | 14 | 1.2 | 62 (0.27/0.44), see note |
| Spear | L2 | 0.18 | 0.14 | 0.46 | 0.24 | 0.46 | 0.34 to 0.66 | 16 | 1.5 | 55 |
| Spear | L3 (sweep/lunge) | 0.24 | 0.16 | 0.50 | - | - | 0.46 to 0.80 | 18 | 1.7 | 44 |
| Spear | Heavy (lunge) | 0.30 | 0.18 | 0.48 | - | - | 0.58 to 0.88 | 22 | 1.8 | 40 |
| Staff | Cast (light) | 0.30 | 0.10 | 0.46 | - | - | 0.40 to 0.72 | 10 | 1.0 | cast release at 0.30 |
| Staff | Heavy cast | 0.52 | 0.10 | 0.62 | - | - | 0.84 to 1.14 | 20 | 2.4 | release at 0.52 |
| Staff melee | L1 | 0.24 | 0.14 | 0.44 | 0.28 | 0.46 | 0.36 to 0.68 | 12 | 1.2 | 57 |
| Staff melee | L2 | 0.20 | 0.14 | 0.46 | 0.26 | 0.46 | 0.36 to 0.68 | 12 | 1.3 | 52 |
| Staff melee | L3 | 0.24 | 0.16 | 0.50 | - | - | 0.44 to 0.78 | 14 | 1.5 | 45 |
| Staff melee | Heavy | 0.30 | 0.18 | 0.50 | - | - | 0.60 to 0.92 | 18 | 1.8 | 44 |

Notes on the table:
1. Spear/entry attacks at the end of a chain have `Trans` as the denominator only when chained; entry-only attacks use total, so values
   above 50 in light entry attacks are accepted (check G2 allows 40 to 62 for a chained link and 40 to 56 for terminal attacks).
2. Where the repo has no Active for spear/staff (the timeline field is shown "-" in my read), use the Active column here and add it to
   the data; hit detection that uses the Delivery sweep needs it.
3. Greatsword L3 and the spear/staff L3 entries are new content in this proposal; they are data-only additions (one file under
   `src/shared/Content/`), consistent with the prime directive.

### B1. Reasoning: feel versus risk
- **Light anticipation <= 0.20 s (6 f) for 1H sword, spear, staff melee** **[INF]**. Souls lights are slower, but our camera-aimed,
  server-validated model adds latency (30 to 100 ms), and A1 says responsiveness first. The sell is the 0.14 to 0.18 s active sweep with
  follow-through (45 to 60 percent of the clip after contact).
- **Linked attacks start 0.02 to 0.06 s faster than entries** [INF]: the player already paid the wind-up pose; L2's start pose IS the
  end pose of L1 (C2). This produces the "flow" rhythm instead of idle, swing, idle, swing.
- **Heavy and greatsword stay slow on purpose** (0.30 to 0.64 s startup) so they carry risk. Counterplay: enemy fairness windows from
  ENEMY_AI.md section 4 and 10.1 (tell/recovery minimums, punish window 18 f minimum, stagger on interruptible tells) mean a 0.64 s
  heavy startup is punishable by anything with a tell under it. Greatsword heavy startup is cut from 0.80 to 0.64 because 0.8 s
  (24 f) with no hyper armor reads as unresponsive (A1); weight comes instead from 0.80 s recovery, 36 stamina and hit-stop.
- **Recovery is where commitment lives** [OBS A2/A3]. Recovery numbers are 2 to 3 times Startup for heavies and about 2x for lights.
- **Roll cancel only in the last 30 to 50 percent of recovery** (data already uses this). Light attacks can be rolled out of earlier than
  heavies; the roll window `To` is the end of the attack, so rolling is always available at the very end of recovery, and the 0.12 s
  roll recovery plus 22 stamina is the price.
- **Hyper-armor/poise** [INF, open question H3]: the proposed greatsword heavy and two-hand heavy get "no flinch from
  light enemy hits from Startup 60 to 100 percent through Active" via `Impact`/poise data (Elden Ring uses hyper armor on heavy weapons
  the same way, [OBS] https://eldenring.wiki.gg/wiki/Super_Armor).

### B2. Stamina economy check (100 max, regen 30/s after 0.45 s delay, roll 22, backstep 13)
Estimated sustained behaviour; timeline for a chain assumes the chain runs back to back.

| Weapon | Chain | Chain stamina | Chain time (to last Active end) | Max swings from a full bar | Swings + 1 roll |
|---|---|---|---|---|---|
| Sword 1H | L1 L2 L3 | 38 | 0.40 + 0.38 + 0.18+0.16 = ~1.1 s to finisher contact, ~1.5 s end | 8 (12,12,14 pattern: 38 per 3, 76 per 6, 90 by 7) | 6 lights + roll (76 + 22 = 98) |
| Sword 1H | heavy | 22 | 0.90 | 4 heavies | 3 heavies + roll (88) |
| Sword 2H | L1 L2 | 32 | 1.3 | 6 | 4 lights + roll |
| Greatsword | L1 L2 L3 | 82 | 2.5 | 3 | 2 lights + roll (52+22 ok), L3 then starts at low stamina; exhausted breather 1.1 s |
| Greatsword | heavy | 36 | 1.6 | 2 | 2 heavies (72) + roll (94) |
| Spear | L1 L2 L3 | 48 | 1.5 | 6 | 5 + roll |
| Staff cast | cast | 10 | 0.9 | 10 | 8 casts + roll |
| Staff melee | L1 L2 L3 | 38 | 1.5 | 8 | ~6 + roll |

Reading the table: **players should reliably be able to chain a full 3-hit string with a 1H weapon and still roll once (about 60
stamina), and get 2 to 3 greatsword swings per bar.** Regen only starts 0.45 s after the last spend so while chaining, stamina does not recover;
to recover 38 stamina after a full sword chain takes 0.45 + 1.27 = about 1.7 s. That is a roughly 47 percent duty cycle for sustained
attacking, which is Souls-like pressure. [INF]
- Roll at 22 (22 percent of bar, about 4.5 rolls) is more expensive than Elden Ring's 12 [OBS], an intentional LUCKBOUND choice
  ("a challenge, not a punishment"). With attack costs 10 to 38 the roll is about the price of a heavy sword swing, which is consistent
  with "evasion has weight". If playtests show players dying with unspent stamina because they never dare to roll, lower expedition roll
  to 18 (open question H1) rather than lowering attack costs.
- Attack cost rises with the weapon's per-swing damage x time, so DPS-per-stamina stays about flat: sword L1 = 1.0 dmg for 12 (0.083
  per stamina); greatsword L1 = 3.0 for 26 (0.115) which is higher, to reward the commitment of a 0.38 s startup, offset by the 2.5 s
  chain and fewer swings. **[INF]**
- Heavies cost about 1.8x a light for about 1.8x the damage: heavies are for punishing tells and break-poise, not better DPS.

---

## C. Momentum inheritance on our system

How our system plays clips (**[OBS]** from repo): CharacterAnimator plays each attack as its own track at Action3, fading in with
`CombatFadeInSeconds`; a chained attack cuts its predecessor at `Combo.TransitionAt` (the old track is replaced; crossfade at the same
priority is weight-normalized so both pose-blend during the fade). Locomotion remains underneath at Movement.

### C1. Mechanism, plainly
For attack N to hand off to N+1 without a pop, the pose on the screen at `T_N` (N's transition time) must equal N+1's frame 0 pose, and
the hand velocities must agree in direction. The fade then only hides residual error (< 8 degrees) instead of covering a full pose swap.

### C2. Authoring contract (proposed, mark as the rule for the animation worker)
1. **Pose match**: for every `Next` edge, N+1 frame 0 pose (all joints, in the Motor6D local frames) must match N's pose at `Trans` within
   **8 degrees per joint for torso/legs and 12 degrees for arms/weapon; root/pelvis offset within 0.15 stud**. Author attack N+1's first
   frame by copying N's `Trans` frame. [INF]
2. **Velocity direction match**: the weapon-tip velocity vector at N's `Trans` and the first 3 frames of N+1 have a dot product > 0.3
   (not reversing violently). For L1 swinging right-to-left ending at left follow-through, L2 starts from the left-low pose and sweeps back;
   the weapon continues its arc rather than stopping then restarting. L2 is therefore authored with a shorter anticipation (which is already
   in Startup 0.12 vs 0.16).
3. **Entry versus linked clips**: because L1 is reached from the stance pose (or sprint/roll), L1 is "entry" and starts from the stance
   carry pose. L2/L3 are reachable only via `Next` (never from Entry), so they may start from the predecessor pose. Where a move is reachable
   both ways (a heavy that can follow a light, or L1 looping after L3), add data field `Presentation.EntryPose = "STANCE" | "LINK"` OR two
   distinct attack Ids; do not alias one clip. Never solve it with a second module (hard rule 1); it is data.
4. **The step belongs to the attack**: `Movement.StepSpeed/StepSeconds/StepStartAt` stays as the displacement. Pelvis travel in the clip
   must be < 1 stud (check G7) so clip and step never double-count.
5. **Momentum continuation across the cut**: the movement layer keeps the step's residual velocity decaying with a 0.10 s half-life into
   the next attack rather than zeroing it. The next attack's own step then adds. [INF, needs `Movement` carry-over in CombatCore, listed as
   open question H4]

### C3. Fade-time numbers and whether they should be data
Current: `CombatFadeInSeconds` 0.07, `CombatFadeOutSeconds` 0.18, global. Recommendation: **keep global defaults, add optional per-attack
override in `Presentation`** (`FadeInSeconds`, `FadeOutSeconds`, both optional) because chain links want shorter crossfades than entries
and heavies want a longer tail out. Reason: a crossfade shorter than ~2 frames reads as a pop and longer than ~6 frames lags the strike. [INF]

| Situation | Fade into attack (s) | Notes |
|---|---|---|
| From stance (idle) to L1 | 0.05 | 1.5 frames; wind-up already begins in the clip |
| Combo link N to N+1 (pose-matched) | 0.04 to 0.06 | pose-matched, so short; clamp to 0.06 so the sweep is not smeared |
| From walk to attack | 0.06 | locomotion legs beneath, see D |
| From sprint to attack | 0.10 | the posture change is bigger |
| From roll to attack | 0.08 | roll recovery 0.12 s, then input or buffered |
| From landing to attack | 0.06 | |
| Heavy entry | 0.07 | anticipation visible, longer fade is fine |
| Attack to carry/locomotion out | light 0.14 s, heavy 0.20 s, greatsword heavy 0.24 s | currently 0.18; cut-out happens at `RecoverStart - fade` |
| Cancel to roll | 0.06 (attack out), roll in at Action2 0.05 | roll must feel instant |

Only the *incoming* fade matters for the pose handoff; the out-fade begins `tune.CombatFadeOutSeconds` before the end of the clip
(already how the animator works, line near 802 of CharacterAnimator). [OBS]

---

## D. Transition specs

Layer ownership (**[OBS]** repo): Movement = legs and base posture of idle/walk/run/sprint/air; Action = weapon stance carry (grip,
arms); Action2 = roll/backstep/air dash (whole body override); Action3 = attacks (whole body); procedural layer = lean/waist/head-look
as Motor6D offsets applied after animation. The owner rule: weapon last. The clip's body order is feet, knees, pelvis/root, torso,
shoulders, arms, hands, weapon.

Procedural suppression factor `s` = 1 means full lean/waist/head-look, 0 means disabled. Curves are linear unless stated.

| From -> To | Blend (s) | Layers | Procedural layer | Notes |
|---|---|---|---|---|
| Idle -> walk | 0.18 (existing FadeSeconds) | Movement fades in; Action carry stays | `s` stays 1; lean ramps over accel 0.12 | Carry upper body unchanged: no arm pop. |
| Walk -> idle | 0.18 | Movement idle in | lean to 0 over 0.10 | Heavy classes see F. |
| Walk -> sprint | 0.18, phase-matched via TimePosition scaled by cycle | Movement | lean forward ramps 0.12 | Sprint raises stance blend: carry arms lower by 15 to 25 percent weight (stance weight 1 to 0.75). |
| Sprint -> walk | 0.20 | Movement | lean 0.14 | |
| Sprint -> stop | 0.14 decel + sprint-stop clip (F) | Movement stop pose; Action holds | lean to 0 over 0.14 with back-lean overshoot 3 degrees | Weapon class sets stop time. |
| Idle/walk -> L1 | in 0.05 to 0.06 | Action3 attack covers body; Movement continues beneath at speed multiplier from `Movement` (0 to 0.1) | `s` -> 0 in 0.05 (so lean/waist do not fight the clip); head-look stays 0.5 on lights, 0 on heavies | Face-aim snaps to camera dir but body yaw rate-limited 720 deg/s for lights, 480 for heavies. |
| Sprint -> attack (running attack) | in 0.10 | Action3 running-attack clip: starts in sprint posture (forward lean ~20 degrees, arms pumping), anticipation while still moving 0 to 0.12 s, strike, forward follow-through, contextual recovery | sprint lean preserved at 70 percent for the first 0.10 s then decays to 0 over 0.10 | Movement speed multiplier eases from sprint speed to 0.35 over Startup+Active (never zero: momentum), step is the attack's own. Stamina cost = attack cost; sprint stops draining. Recovery can leave directly into run/walk if held. Data: `Entry.SPRINT = {LIGHT = "..."}` (spec only, see below). |
| Attack N -> N+1 | in 0.04 to 0.06 | Action3, pose-matched | `s` stays 0 | C2. |
| Attack -> locomotion | out 0.14 to 0.24 | Action3 fades; Movement at current velocity underneath | `s` 0 -> 1 over 0.20 after the clip ends (lean returns slowly so the body does not wobble) | If movement input is held at Recovery start, `s` and locomotion begin 0.06 s early. |
| Attack -> idle guard/carry | out 0.18 | Action carry resumes; CombatReady carry 2.5 s | head-look returns over 0.3 | Recovery into guard, not idle. |
| Roll -> attack | roll recovery 0.12 s, attack in 0.08 | Action2 -> Action3 | `s` 0 throughout the roll, 0 during attack | Roll exit pose (rising, weapon back) should be the L1 "rolling attack" start: a data entry `Entry.ROLL`. Allowed after roll end (0.52) or inside last 0.12 s via buffer. |
| Roll -> locomotion | existing RollExitBlendSeconds 0.22 | Movement | `s` 0 -> 1 over 0.22 | Keep. |
| Jump start | take-off pre-squat 0.06 s (1 to 2 frames), fade 0.10 | Movement jump clip | lean forward 0.1 to match launch | Responsiveness: jump leaves the ground on the input frame; squat is visual only on landing-bound anticipation. |
| Fall -> land (normal) | 0.08 | Movement land | `s` 0.5 | Hand weapon follows body. |
| Landing -> movement | settle 0.10 / 0.14 / 0.18 s by mass class (F), hard landing 0.30 s at 0.35 speed | Movement | lean reduced `s` = 0.3 during settle | Attack input buffered during landing fires at settle end; jump buffer 0.12 s already exists. |
| Hit reaction -> locomotion | 0.12 | Action2 reaction overrides | `s` 0 for reaction, back over 0.2 | Per-weapon recover pose to stance. |
| Equip/unequip | 0.15 (existing) | Action | `s` 0.5 | Unequip only fully from idle/walk; sprint cancels with 0.15 blend. |

### D1. Sprint -> attack
The key rule: the strike clip begins in the sprint posture so there is no stand-up. If the sprint clip is a cycle, start the attack clip at
`TimePosition` matching the nearest foot plant: for a 30 studs/s sprint with cycle about 0.5 s the half-cycle is 0.25 s, too long to wait
for. **Do not wait for a foot plant (breaks responsiveness, A1); crossfade 0.10 s and let the Movement layer keep running the legs beneath
while the attack's upper body masks at Action3 for the first 0.12 s with leg joints weighted 0.5 [INF]**. The attack animation, authored
as a running attack, only drives pelvis/torso/arms/weapon (legs left to Movement) in its first 0.2 s; this is the main locomotion-aware
mixing. Needs a joint mask on Action3 tracks (Roblox cannot mask joints on one track, so author the attack with legs keyed to sprint pose).

### D2. Roll -> attack
Roll exit blends over 0.22 s into Movement, but if an attack is buffered the roll recovery (0.12 s) hands directly to `Entry.ROLL` attack
(a short forward slash/thrust, rolling attack). The roll's last-pose (crouched rising) is the rolling attack's anticipation; so the
rolling attack has a startup of 0.12 s from roll end, active 0.14, recovery 0.34, stamina 14 + normal. [INF, spec only]

### D3. Landing -> movement
Normal landing (speed < 72): no hard stop; 0.08 s land clip and movement is uncapped (multiplier 1.0). Moderate (about 55 to 72): 0.10 s at
0.7. Hard (>= 72): current 0.30 s at 0.35, soft crouch clip. Weapon-mass multiplies settle time (F). Landing-roll (roll pressed within
0.12 s before landing) converts to roll with no penalty (the jump buffer pattern, extended to roll). [INF]

### D4. Airborne attack rules (spec only; today attacks are gated while airborne)
Keep the gate. Draft future rules:
- **Jump attack (from jump apex or later)**: single downward strike, Startup 0.16 s, Active 0.2 s (sweep along the fall), no Recovery
  until landing; lands into a 0.18 s recovery (0.30 for greatsword). Stamina 1.3x the class's L1. Air-control lowered to 0.2 during.
- **Jump-dash attack (after air dash)**: forward thrust/slash, Startup 0.12 s, the air dash's 70 studs/s carries the strike, Active
  0.14 s, stamina 18 (dash) + 14. Always ends in a 0.14 s landing recovery.
- Preconditions: stamina > 0, `AirDashMinAirSeconds` already 0.12. Add `Entry.AIR = {LIGHT = ...}` in data; the CombatCore gate becomes
  data-driven (attack has `Airborne = true`). Open question H5.

---

## E. Hit feedback spec

Hooks (**[OBS]** repo): `CombatController.onHit(fn)` on the client, `CombatSystem.on` signals on the server (`Hit`, `Blocked` etc.).
Cosmetic hit-stop, camera impulse and flash run client-side at the contact frame; stagger is server-authoritative via `Impact.StaggerWeight`.

### E1. Impact timing versus contact
Feedback must happen on the **server-confirmed hit**, but to feel responsive the client plays the strike pose on its predicted timeline and
the effect on first confirmation. Predicted contact is the Active midpoint; confirm latency (ping/2) is typically 30 to 80 ms: this is why
hit-stop is applied as a **relative freeze on the attacker's track starting at confirmation, never rewinding the pose**. If the confirm
arrives after active ended, still play hit-stop (the clip is in follow-through, which tolerates a freeze) but at 60 percent duration and no camera pulse. [INF]

### E2. Hit-stop by weapon weight (client, attacker and target tracks only)
Implement by `AdjustSpeed(0.05)` on the attacker's attack track and the victim's reaction/idle track for the duration, then `AdjustSpeed(1)`;
do not use time-scale (A4: UI, audio and others keep running).

| Weapon / attack | Hit-stop (s) | Notes |
|---|---|---|
| Sword 1H light | 0.04 | 1 f |
| Sword 1H heavy | 0.08 | 2.5 f |
| Sword 2H light / heavy | 0.05 / 0.09 | |
| Greatsword light / heavy | 0.07 / 0.12 | A4 range top (50 to 120 ms) |
| Spear light / heavy | 0.04 / 0.07 | thrusts get a longer decay, see shake |
| Staff melee light / heavy | 0.04 / 0.07 | |
| Cast hits (spell) | 0.03 | only at target; caster not frozen |
| Kill / stagger break | + 0.04 to above | |

**Cap** 0.12 s; multi-target sweeps freeze the attacker for the max single value, not the sum. Hit-stop that falls during an overlapping
combo `Open` window must not consume the buffer (buffer timer runs on real time). [INF]

### E3. Server timeline
Hit-stop is cosmetic only; the server timeline and `CombatCore` elapsed time never pause. Because this makes server recovery
shorter than the visual, the freeze is placed inside the Active/early-Recovery span (the freeze is "borrowed" from follow-through, and the
animation is simply resumed 0.04 to 0.12 s behind the server). Over 3 chain links this accumulates up to 0.2 s of visual lag; the client
must **catch up by speeding the track 1.3x until the offset is zero** (cap 0.25 s) before the next `Trans`. [INF; it is the main risk
of the design, open question H6]

### E4. Camera impulse (CombatController.onHit)
Spike then decay, eased in 0.02 s, never longer than 0.25 s, high frequency, low amplitude [OBS A4].

| Event | Duration | Amplitude |
|---|---|---|
| Light hit | 0.12 s | 0.15 degrees roll/pitch + 0.05 stud shove along the attack direction |
| Heavy hit | 0.20 s | 0.35 degrees + 0.12 stud |
| Greatsword heavy / slam | 0.25 s | 0.6 degrees + 0.2 stud |
| Taking damage | 0.20 s | 0.5 degrees, with FOV kick 1 degree (roll FOV kick is 3, so keep below) |
| Miss (whiff) | none | whiff should have no feedback, only whoosh and the follow-through |

Reduce all by 50 percent in a "reduce shake" setting (accessibility). [INF]

### E5. Enemy flinch hooks
`Impact.StaggerWeight` is already declared (1 for lights, 2 to 4 for heavies). Map to flinch: weight 1 = 0.10 s additive flinch on the upper body
only (no state change), 2 = 0.18 s flinch plus 0.4-stud push, 4 = 0.30 s full-body stagger and the ENEMY_AI.md §10.1 stagger meter increment
(mid-move hits fill the meter and set stagger pending, per its rule, rather than cancelling the move). Enemy hit-stop is symmetric with E2. [OBS rule from ENEMY_AI.md 10.1 lines about pending stagger; INF for the numbers]

---

## F. Weapon-aware locomotion timing

Mass classes (apparent mass, not stat weight): **Light** = staff, spear (one-handed carry), **Medium** = 1H sword/two-hand sword, **Heavy** =
greatsword. Today's `AccelerationSeconds` 0.12 and `DecelerationSeconds` 0.08 are one global; the weight comes from costs and ramps
[OBS]. Recommendation: keep the global as the Medium baseline and make the multiplier per weapon class a data field (`Locomotion.MassClass`
on the weapon, read by LocomotionCore), never a copied animation set. Weapons must not share a reskinned locomotion set: each class has its own idle/walk/run/strafe/backward/sprint clips and stop/turn/landing one-shots.

| Quantity | Light | Medium | Heavy | Notes |
|---|---|---|---|---|
| Start (idle -> walk full speed) | 0.10 s | 0.12 s | 0.16 s | accel ramp |
| Stop (walk -> idle) | 0.06 s | 0.08 s | 0.11 s | decel ramp |
| Sprint stop (clip) | 0.16 s | 0.22 s | 0.30 s | includes 3 to 5 degree lean overshoot and 0.5 stud slide max |
| Turn 180 (running) | 0.20 s | 0.26 s | 0.34 s | upper body leads 0.06 s, hips follow, weapon last |
| Strafe direction change | 0.07 s | 0.09 s | 0.12 s | existing DirectionSmoothSeconds 0.09 |
| Jump start (squat to leave) | 0.04 s | 0.06 s | 0.08 s | take-off still on input frame |
| Landing settle (normal) | 0.08 s | 0.10 s | 0.14 s | movement unrestricted after |
| Hard landing (existing 0.30) | 0.26 | 0.30 | 0.38 | multiplier 0.35 unchanged |
| Roll duration | 0.48 | 0.52 | 0.60 | i-frames 0.05 to 0.40 / 0.44 / 0.44; recovery 0.10 / 0.12 / 0.18 |
| Roll distance | 19 | 18 | 16 studs | [INF from OBS A2 pattern: heavier load = shorter, slower recovery] |
| Backstep duration | 0.30 | 0.32 | 0.38 | |
| Equip / unequip | 0.12 | 0.15 | 0.22 | |
| Walk -> attack fade | 0.05 | 0.06 | 0.07 | |

All values [INF]. The Roll class timings are an option; it is acceptable to keep one roll for all in Phase 1 and apply mass only to the
stop/turn/landing rows (lower risk: i-frame fairness is shared).

---

## G. Acceptance checklist (measurable)

All checks are applicable by a script over the content tables and exported clips (the repo's content/anim-core validators), or by a
Studio probe. "ms" are at 30 fps rounded to a frame.

| # | Check | Pass criterion |
|---|---|---|
| G1 | Data vs clip markers | `Timeline` contact/active start/`Trans`/`Open` equal clip markers within 1 frame (33 ms) |
| G2 | Contact frame fraction | Active midpoint / playable length (Trans if chained, else total) in [0.40, 0.62] for chained lights, [0.42, 0.56] for finishers/heavies; owner guide 0.45 to 0.55 required for heavies and signature attacks |
| G3 | Light anticipation | Startup of any entry light <= 0.20 s (6 f); linked light <= 0.18 s; heavy <= 0.40 s (sword), <= 0.66 s (greatsword) |
| G4 | First-motion latency | first non-stance pose frame within 1 frame (33 ms) of attack start; no hold pose |
| G5 | Active window | Active 0.10 to 0.24 s for visible blade frames; visible strike (weapon moving at > 60 percent of peak) <= 0.10 s inside the active window |
| G6 | Pose discontinuity at links | for each `Next` edge, max per-joint rotation error between N at `Trans` and N+1 frame 0 <= 8 degrees (torso/legs), <= 12 degrees (arms/weapon), root offset <= 0.15 stud |
| G7 | Pelvis travel in clip | root/pelvis displacement along the clip <= 1 stud (Movement.Step owns travel) |
| G8 | Transition discontinuity | At every transition in section D (locomotion to attack, roll to attack, land to move), blended pose error vs either end clip <= 15 degrees max joint step per frame (no larger than 20 degrees/frame at 30 fps) |
| G9 | Weapon tip floor | tip world Y >= floor Y (ground) - 0.1 stud at every frame of every attack when played on level ground at 1.0 character scale (the greatsword slam checked separately: contact only at active end) |
| G10 | Weapon speed shape | tip speed monotonically rises from anticipation to contact (no flat dwell), peak within +-0.04 s of contact, >= 50 percent decay by 0.2 s after contact (momentum continues, not frozen) |
| G11 | Anticipation shape | peak anticipation joint rotation reached before 40 percent of Startup (non-uniform spacing: slow-in, fast-out); frame spacing ratio of the 3 frames before contact >= 1.8 x those of anticipation |
| G12 | Phase guideline (important attacks, owner guide) | of the full clip: anticipation 0 to 15, acceleration 15 to 45, contact 45 to 55, follow-through 55 to 80, recovery 80 to 100 percent; tolerance +-6 points; lights chain-cut at Trans satisfy it for the playable part |
| G13 | Cancel windows | each `Cancels.ROLL.From` >= `Active` end; `To` <= total; roll start fade 0.06 s; no cancel before Active end for heavies |
| G14 | Combo buffer | `Open` <= `Trans`, buffer window `InputBufferSeconds` 0.35 s unchanged; a press before Open is rejected, press after Open fires exactly at Trans (CombatCore test) |
| G15 | Stamina | for every weapon: `sum(costs of one full chain)` between 25 and 85 percent of 100; max swings per bar in [3, 10]; no single attack > 40 stamina; roll 22 stays the 20 to 25 percent of the bar |
| G16 | Hit-stop cap | hit-stop <= 0.12 s, never moves the server timeline, the visual drift after a 3-chain <= 0.25 s |
| G17 | Fade durations | incoming attack fades in [0.04, 0.10] s; outgoing in [0.14, 0.24] s; no fade is 0 (pop) or > 0.25 s |
| G18 | Locomotion-to-attack | sprint to attack: leg joint rotation difference between last sprint frame and the first attack frame <= 15 degrees; walk-speed continuity: speed at attack start >= 35 percent of the speed before (no dead stop unless `Movement.SpeedMultiplier = 0`) |
| G19 | Enemy fairness | player recovery after a light chain still rollable (roll cancel window opens before 70 percent of recovery); heavy attack's total committed time <= 1.7 s for sword, <= 2.2 s for greatsword |
| G20 | 30 fps alignment | every Timeline value is within 0.01 s of a multiple of 1/30 |

---

## H. Open questions

1. **Roll cost 22 vs 18 expedition** (B2). Needs a playtest of the first enemy encounters: if rolls per fight < 2, lower it.
2. **Contact fraction vs owner guideline**: lights contact at about 55 percent of the chained segment but about 23 percent of the whole clip if
   measured to total recovery. G2 uses the playable length; the owner should confirm which denominator the 45 to 55 percent rule means.
3. **Poise/hyper armor** for heavies: there is no field yet (Impact has only `StaggerWeight`). Wanted: `Impact.Armor = {From, To, Level}` or reuse
   ENEMY_AI.md 10.1 pending-stagger concept for the player. A new data field means a schema amendment.
4. **Momentum carry-over** across a combo cut and entry versions (`Entry.SPRINT`, `Entry.ROLL`, `Presentation.EntryPose`, per-attack
   fades) are schema additions; propose them to the build spec in the same PR that adds them (rule 2/8 spirit).
5. **Airborne attacks**: gate is hard-coded today, and D4 is a spec only; decide whether jump attacks belong in Phase 1 (§7 exclusions).
6. **Hit-stop and server drift** (E3): the catch-up rule is untested; alternative is to extend the server's recovery by hit-stop too
   (fairer to enemies but alters every frame table).
7. **Joint masking** for running attacks: Roblox cannot mask joints per track; need to confirm leg-key-to-sprint authoring is acceptable or
   whether to give sprint attacks a dedicated clip at Action3 with fully authored legs.
8. **Heavy chain from light**: `Next` currently has only LIGHT. Souls-style heavy-after-light (`Next = {HEAVY = ...}`) would give a
   committal finisher; needs `Combo` data and pose-match authoring.
9. **Greatsword L3, spear L3, staff L3**: new content; confirm the owner wants a third light for those (G15 numbers assume yes).
10. Frame rates: Elden Ring reported frame counts were quoted without a base fps in the sources I could reach; verify with a primary
    source before copying numbers directly rather than ratios.

## Sources
https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3 ;
https://www.gamedeveloper.com/game-platforms/combat-canceled-i-god-of-war-i-action-game-design ;
https://www.gameanim.com/?p=115 ; https://gamedeveloper.com/production/the-12-principles-of-animation-in-video-games ;
https://eldenring.wiki.gg/wiki/Equip_Load ; https://twinfinite.net/guides/elden-ring-dodge-rolls-equip-load-explained/ ;
https://eldenring.wiki.gg/wiki/Super_Armor ; https://www.bandainamcoent.com/news/elden-ring-introduction-part-4-combat-guide ;
https://www.ubisoft.com/en-au/game/for-honor/news-updates/9OPowoU28h2YRO8zSvw5z/testing-grounds-how-attacks-are-changing ;
https://www.wayline.io/blog/art-of-input-buffering ; https://www.wayline.io/learn/game-feel/1 ;
https://bugnet.io/blog/how-to-fix-hitstop-or-freeze-frame-feeling-off ; https://bugnet.io/blog/how-to-use-hit-pause-to-make-impacts-feel-powerful ;
https://www.strayspark.studio/blog/camera-shake-game-feel-without-motion-sickness ; https://uhiyama-lab.com/en/notes/ue/game-feel-hit-feedback/ ;
https://ken.ieice.org/ken/paper/20230315OCSt/eng/ ; https://www.gdcvault.com/play/1025165/Inertialization ;
https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AnimNode_DeadBlending ;
https://motion-matching-for-unity.readthedocs.io/en/latest/animation-guide/ ; https://mocaponline.com/blogs/mocap-news/root-motion-vs-in-place-animation ;
https://create.roblox.com/docs/en-us/reference/engine/classes/AnimationTrack ; https://create.roblox.com/docs/en-us/projects/server-authority ;
https://devforum.roblox.com/t/combat-system-with-rollback/3685525 ; https://devforum.roblox.com/t/combat-animation-desynchronization-with-high-ping/4073377 ;
https://www.gamedeveloper.com/design/stamina-in-death-of-a-wish ; https://www.pushsquare.com/news/2024/11/fans-work-out-why-monster-hunter-wilds-feels-so-weird-and-weightless-in-ps5-beta ;
https://blog.playstation.com/?p=370399
