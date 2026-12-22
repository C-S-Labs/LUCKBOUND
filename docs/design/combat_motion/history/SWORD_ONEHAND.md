# Sword (one hand) — iteration log

Every animation pass, what the owner said about it, and what it taught. **Agents authoring any weapon class read the
rules first**, then the entries, and only open the archived clips or videos (`assets/source/animation/history/
sword_onehand/<NN>_<slug>/`: the pass's baked clips plus `passNN_<slug>.mp4/.gif`, each attack in full) when they
need to see a point. Commits are on `claude/luckbound-combat-weapon-foundation-b80071`.

## Rules learned (from the owner's verdicts; they apply to every class)

1. **Keyframe on the rig, never solve motion offline.** The IK solver met numbers but had no weight (pass 00).
2. **Power, not fencing.** Strikes are deep lunges: front knee bent, rear leg near straight, pelvis dropped, torso
   pitched over the front knee, arm at FULL extension at contact, off arm flung back for balance (03 -> 04).
3. **The sharp edge leads every cut, and the wrist turns the blade by the cut's direction**; the hilt stays in the
   hand; no wrist that wanders or flips (02).
4. **The damage window is the fastest part of the swing**: short sharp acceleration, top speed through contact,
   then a short brake (02, 08, 09).
5. **A cut finishes, THEN the arm retracts**: carry the arc round at speed (to the side it is cutting toward), hold,
   and only then draw back; in a chain the next attack's wind-up may be the retraction (08, 09, 10).
6. **Loaded wind-ups show power**: the weapon goes well back (behind the shoulder, blade down the back) before a
   downward cut; a downward cut travels in a near-vertical plane (07 -> 08).
7. **Loose but ready at rest**: feet apart and staggered (off-hand foot forward), weapon hanging low and away from the
   body, both arms slightly flared, the off-hand side leading by a few degrees (03, 05, 06).
8. **Wide arcs are liked**; sweeps may go wider; keep the shoulder from riding up (no clavicle on R15: sweep at chest
   height, not shoulder height) (04, 06).
9. **The off arm carries momentum** (extended, counter-swinging with overshoot), never a springy stationary hand (04).
10. **Responsiveness**: Elden Ring frame-data timing, then slightly snappy is good; the attack hands control back
    before its clip ends (the clip blends out) (05, 10).
11. **Walking arms swing**, both of them, phase-locked to the legs (05).
12. **Transitions between chained attacks stay clean** (owner explicitly likes them) (07).
13. Sword length stays; slight blade-tip floor clipping is acceptable (04).
14. **Chains flow; the blade never crosses the body except while cutting** (owner + lead, 2026-10-09). Each attack
    ENDS where the next one BEGINS (a figure-eight: L1 down-cut ends low-left, L2 backhand ends right, L3 forehand
    ends left, L4 rising cut low-left to high-right ends in L1's wind-up, so the loop is continuous). A crossfade
    blends joint angles, not the blade's path, so a return across the torso must be a cut or go over the head. Design
    every class's chains this way.
15. **No shoulder hikes**: R15's blocky shoulders deform when the upper arm goes far above horizontal; keep elevation
    (relative to the torso) at or below ~95 deg except briefly at a wind-up peak, and never jerk an arm 30+ deg per
    frame. The solver now penalises elevation above 95 (strongly above 110) (pass 12).

16. **A wind-up is ONE movement with inertia**: slow start, building speed, a short hang at the top, then the fast cut. Never let
    each wind-up key ease to a stop (the tip lurches). `tools/windup.py` does this without touching the poses (pass 19).
17. **Out of a fight the arm hangs**; the ready carry belongs to combat and the moments after a swing (pass 19).
18. **A run strides**: even steps, the foot landing well ahead of the body, the blade steady and never trailing (pass 19).
19. **A carried weapon follows the arm.** Never hold its direction fixed in space (it reads as anchored to an axis, pass 19), and
    never pump it on every step (pass 18 and before): one rise and one dip per stride, a beat behind the hand (pass 20).
20. **An attack begun on the run needs running legs**: plant, knee drive, a longer and lower lunge (pass 20).
21. **Be generous with movement** (owner, 2026-12-22: "I don't think you're overdoing it"): emphasise it in the places that carry
    weight, the way Elden Ring does, rather than calming everything down.
22. **A carry is calm; emphasis belongs to attacks** (owner, 2026-12-22: "swinging very aggressively"). The body stays square and the
    head level. Never lay a forward carry over sideways legs: give the stance a `Strafe` clip (pass 21).

## Passes

| # | Commit | Pass | Verdict | Owner notes (essence) | Lesson |
|---|---|---|---|---|---|
| 00 | 67b00b3 | solver round 3 | REJECTED | too fast ("Wii Sports" snap), wrists twisted, torso spun 90 deg over planted legs, jitter; heads turned | offline solving cannot author weight; use Elden Ring timing |
| 01 | c10263c | rig proof (idle + L1) | LIKED | "much smoother and more full"; L3-to-L1 cooldown; L3 poke read as a rapier; heavies need accent | keyed rig is the way |
| 02 | 083e433 | rig set v1 | PARTIAL | wrist rotates strangely at wind-up/finish; heavy sweeps horizontally, not heavy; sprint blade inside the leg; attacks commence slowly; damage window should be fastest | rules 3, 4 |
| 03 | b46c2ae | footwork + weighted strikes | REJECTED (look) | reads as fencing: tight, sword close, shoulders unused, lead foot not exaggerated, L2 a "slap", idle tight; study Elden Ring frame by frame | rules 2, 7 (SWORD_FRAME_STUDY.md) |
| 04 | fca34c6 | frame-study rebuild | APPROVED direction | "most promising"; blade direction exact; wider sweeps liked; idle arms should flare; off arm springy; slightly faster; end of attack locks movement | rules 8, 9, 13 |
| 05 | f9ee796 | flare, off arm, speed | LIKED | "much better"; 3% slower; idle legs same position; sword shoulder forward; walk arms static | rules 7, 10, 11 |
| 06 | c61dd89 | stagger + walk swing | LIKED + external | two viewers: L1 more centred/downward; L2 shoulder too high, not enough follow-through; "really clean" (EXTERNAL_FEEDBACK.md) | rule 8 |
| 07 | 14db64d | L1/L2 refine | PARTIAL | L1 still not vertical, wind-up should go further back; L2 pulls back early; clean transitions liked | rules 6, 12 |
| 08 | 11a805b | L1 vertical, L2 extended | PARTIAL | L2 arc finishes too early: swing, THEN retract | rule 5 |
| 09 | c22f675 | L2 follow-through | APPROVED | asked for the same on L3 | rule 5 |
| 10 | 69a0b78 | L3 follow-through | APPROVED | "I like this"; a little snappy, which is good | current one-hand baseline |

## Decided next (owner, 2026-10-09)

Elden Ring's straight sword uses a 5-hit light chain (looping) and a 2-hit heavy chain, but its hits repeat motions.
LUCKBOUND: one-hand **4 lights** (L4 = a RISING diagonal, low-left to high-right, ending in L1's wind-up: rule 14), two-hand **3 lights** (add 2H L3), and **2-hit heavies** for both (H2 chains from H1 on a
second heavy press). Authored as one batch after the two-handed pass.
| 11 | (next commit) | batch: L4 rising cut + L1R loop, H2; arm smoothing; taller relaxed idle | pending | idle leaned forward (hunched); heavy's resting arms looked more natural; L4 should flow into L1 (rule 14) | rule 7 refined: near-upright idle, relaxed elbow bend |
| 12 | (next commit) | fix: H2 finishes at chest height, off arm lower, even recovery; elevation guard in the solver | pending | owner: H1-H2 shoulders malformed from 0.84 s (both arms raised 107-115 deg) | rule 15: arms stay at or below ~95 deg elevation (R15 shoulders deform above it) |
| 13 | (next commit) | jump light (diagonal cut on landing) and jump heavy (overhead slam on landing); sheathe to / draw from the left hip (spec §7.10) | pending | owner asked for 1H/2H jump light + heavy and a sheathe toggle on H | air clips land on the strike (a default jump is ~0.5 s); the holster seat fixes the hand roll at the hilt, so seat and reach are tuned together |
| 14 | (next commit) | run re-keyed (blade trailing down and back at the side, edge leading); running jump stab (Entry.AIR_RUN, keeps momentum); holster rolled 90 deg about the blade (flat against the thigh); all jump attacks keep momentum | pending | owner: run grip/blade unnatural; holster edges perpendicular to the body; jump attack killed momentum; wanted a running jump attack | a blade's width axis (X) decides which way the edges face: check it in the holster seat |
| 15 | (next commit) | draw re-keyed as a set arc (tip out back-left, upright in front, down into the guard), arc edges pinned; draw 0.72 s, DrawSeconds 0.6 | pending | owner: the draw spun the sword ~180 deg at the right side | sheathed and guard directions are near-opposite: never leave that turn to interpolation; pin the roll along the arc |
| 16 | (next commit) | draw arc moved outside the body (tip past the left of the head, upright above the forehead), off arm drawn back, 2H approaches its own guard; per-frame blade clearance measured | pending | owner: the draw still cut through the body at 0.43 s | measure blade clearance on every frame of a carry/draw, not only on attacks |
| 17 | (next commit) | draw swings the blade OUT and away: tip out to the left, round in front, into the guard (2H points further left so its long hilt clears the torso) | pending | owner: still clipped; keep the hip sheathe, draw away from the body instead of through it | for a near-opposite turn, swing the tip outward around the body, never back past it |
| 18 | (next commit) | run re-keyed again: blade held low, tip FORWARD (same direction as the walk), arm swinging with the stride | pending | owner: the trailing-back run blade turned through the body on the walk-to-run blend; asked for a forward run carry earlier | keep a gait set's blade direction in one family so blends cannot sweep it through the body |
