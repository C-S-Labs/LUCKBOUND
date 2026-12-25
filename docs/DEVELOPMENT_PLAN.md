# LUCKBOUND — Development Plan

**Written:** 2026-09-21 · **Status:** recommendation, for the owner to accept,
amend or reject. **Updated:** 2026-12-25, facts and owner decisions only.

> **Three owner decisions changed this plan after it was written.** The original reasoning is kept as history.
>
> 1. **2026-09-30: player combat is the next major system.** This replaces "the first playtest should not wait for
>    combat" (§1) and the Combat row in §5. It is in progress on its own branch and not on `main`.
> 2. **2026-12-23: open-world work comes before the 31 January 2027 alpha.** See §3, "Open-world phase".
> 3. **2026-12-24: only Fate rolls, players do not.** Dungeons open as timed breaches on the continent. The live game keeps its player
>    roll until that is built, and it is neither removed nor extended meanwhile (build spec §7.13).
>
> **What this does to the plan below.** §1 and Phases 0 to 5 were written to test the player's roll. They still describe the live game.
> Whether the alpha and the first playtest use the live roll or breaches is undecided (`world/OPEN_WORLD.md`, Q5), and with it what the
> playtest is meant to find out.

This exists because development has been reactive — walk the game, find three
things, fix three things — which was right while the shape was still being
found, and is wrong now. The shape is found. This is the map from here to a
real playtest, and then to launch.

**Read §1 and §3 if you read nothing else.** §1 is the decision everything
else hangs off; §3 is the critical path.

---

## 1. The decision that shapes everything

> **The first playtest should not wait for combat.** *(2026-09-21. Superseded by the owner on 2026-09-30, see above.)*

Combat is the largest unbuilt system in the project — enemies, damage, hit
detection, animation, balance, death, and an item system underneath it to give
damage a home. It is months of the remaining work, and **none of it is needed
to answer the question a first playtest exists to answer.**

That question is not "is the combat good". It is:

> **Does the roll loop hold someone for an hour, and do they come back
> tomorrow?** *(The live player roll. The question for a game where only Fate rolls is not written.)*

The owner has already answered the first half alone — *"these rolls alone were
fun"*, with no combat, no loot and grey blockout. What is unknown is whether
that survives contact with people who did not build it, and whether anything
brings them back.

**So the first playtest build closes the loop without combat.** An expedition
becomes: arrive in a world, find the things worth finding, get out before the
timer. That is a complete game loop — risk, reward, a reason to look around —
and every part of it is content on systems that already exist.

**What this buys:** a playtest in weeks rather than months, on the mechanic
that is actually differentiating. **What it costs:** testers will ask where the
combat is. That is an acceptable answer to give once; it is not acceptable to
spend three months building combat for a premise nobody has stress-tested.

---

## 2. Where we actually are

Honest inventory. Detail in `STATUS.md`.

| | |
|---|---|
| ✅ **Solid** | The roll and its pacing · Fate and levels · saves and migrations · the hub, rescaled to the player · the whole player UI · travel · codes · settings · live events with scope and precedence · the scarcity ledger · movement (sprint, jump, roll, backstep, air dash, lock-on) · parties, and expeditions on their own server · three enterable worlds |
| 🟡 **Built, walk still owed** | See `STATUS.md` for the current list, the open-world place included. The Studio walks keep finding things the headless tests structurally cannot see |
| 🔴 **Missing for a playtest** | Something to DO in a world · maps for 2 of 5 rollable worlds (Emberfall, Astral Reach) · sound beyond movement · a tutorial · proven persistence · measured performance · a way to hear from testers |
| ⬜ **Missing for launch** | Combat · items and inventory · the Fate Tree · Rebirth · a real shop economy · event rifts · the open world (§3) |

**The single most important number:** **18% of honest rolls land on a world
with no map** — Emberfall (15%), Astral Reach (3%). It was 25% until Sky
Citadel got a kit on 2026-09-22 (`biomes/SKY_CITADEL.md`). A tester
who rolls Emberfall — a *Rare* — and is told "that world has no map yet" has
been punished for a good roll. Nothing else on this list damages a playtest as
directly. The scripted first 15 rolls make it worse: four of them are Emberfall.

---

## 3. The critical path to a playtest

> **Owner, 2026-12-23:** open-world work goes before the January 31, 2027 alpha (`docs/world/OPEN_WORLD.md`). The phases
> below are otherwise unchanged, and whether the alpha uses open-world entry is undecided.

> **2026-09-30 (owner): player combat is the next major system**, after the four starter weapons (sword, greatsword, staff, spear) are drafted and player movement is lightly refined. Parry and boss stagger are built into it per weapon. Details: `PLAYER_ABILITIES.md` §7, `ENEMY_AI.md` §10.1.

Five phases. **Each has an exit gate, and the gate is a thing you can check,
not a feeling.** Sizes are rough: S = a session, M = a few, L = a week or more.

### Open-world phase — before the alpha · **L**

Owner, 2026-12-23. The owning documents are `world/OPEN_WORLD.md` and `world/WORLD_FRAMEWORK.md`; this is only the summary.

**Decided**

- One fixed continent with eight surface biomes. Order follows the dungeons' existing difficulty: Verdant Valley, Ethereal
  Scape, Hollowfen, Azure Coast, Sunscar, Emberfall, Stormreach, Frostveil, then the Astral Realm.
- Dungeons are timed events in the world, **breaches** (owner, 2026-12-24). Fate rolls the dungeon first, the breach changes the land around
  it, stays open for a set time, then the world restores itself. This replaces the roll-and-fade entry. **Only Fate rolls; players do
  not.** See `world/OPEN_WORLD.md`.
- Each spot has a list of possible dungeons, one at a time.
- The Astral Realm is reached through a surface fracture. Sky Citadel keeps its mountain ascent.
- Wayhaven (Verdant Valley) is the main kingdom and the largest, with a grand citadel behind seven layers (`world/WORLD_FRAMEWORK.md`). Cities are
  advanced and abnormal, not medieval. Castles can be entered.
- Towns leave room for a later autonomous NPC system. No event rings, climbs or runs.
- Dungeon kits are modelled Blender meshes. Build it, do not upload it.

**Built, each in its own Studio place; the live game is unchanged**

- The continent: land, eight towns, landmarks, bridges and planting, plus full-size town outlines. Wayhaven's is approved and
  fully modelled; the other seven have first models that are being restyled, and await the owner's walk.
- One walk-through entrance type at three Verdant sites. Stair entrances have geometry and tests only.
- The entrance catalogue: 68 dungeons, 204 placements, 57 land spots.

**Open, owner decides**

- What does a player's fate influence instead of a roll, given D-8, and what becomes of the roll systems?
- How are the Sky Citadel and the Astral Realm entered: always there, or only by event?
- Do breaches replace the event rifts of `EVENTS.md` §5?
- How does the alpha enter dungeons: by roll or on foot?
- Where do players start, the Crossroads or Wayhaven? Is the Crossroads a separate lobby?
- Is a breach one shared run, or one run per party?
- Does a walk-in run keep the timer, and does it still move to its own server as build spec §7.2 does today?
- Power levels for Hollowfen, Azure Coast, Sunscar and Frostveil.
- A king who gives quests and more RPG direction; a dark kingdom on a second island; texturing; uploading the meshes.

**Not started**

- Breaches: rolling, placing, the effects on the land and the mend; ride, fold and water entrances.
- NPCs, roaming enemies and open-world bosses.
- Any phone performance test.

**Missing dungeon kits.** Only 3 of the 68 catalogue dungeons have a kit in the game. No other phase below plans the rest:

| Biome | Dungeons listed | Kit in the game | Notes |
|---|---|---|---|
| Verdant Valley | 10 | Verdant Valley (30 pieces) | |
| Ethereal Scape | 5 | Ethereal Scape (41 pieces) | |
| Hollowfen | 5 | none | no schema, no plan |
| Azure Coast | 6 | none | no schema, no plan; needs water entrances |
| Sunscar | 5 | none | no schema, no plan |
| Emberfall | 11 | none | Emberfall is designed and partly modelled, not registered |
| Stormreach | 8 | Sky Citadel (36 pieces) | |
| Frostveil | 5 | none | no schema, no plan |
| Astral Rift | 12 (the Astral Realm included) | none | Astral Reach is designed; the Realm is a biome, not a kit |
| World anomaly | 1 (The Unknown) | none | |

A spot with several possible dungeons needs several kits, or one kit dressed several ways. **Open:** which dungeons get
their own kit, which share one, and how many the alpha needs.

**Spec amendments needed, not written** (listed at build spec §7, numbered §7.14 or later): breaches and live entrances, the continent in the live place, the
NPC system, roaming enemies and open-world bosses, and working shops.

**Gate:** proposed, not agreed: a player walks from a town to an entrance, plays the dungeon and walks back out, in the live
place and on a phone.

### Phase 0 — Clear the deck · **S**

Everything already known to be broken or unverified, finished before new work
starts. No new features.

| Item | Size |
|---|---|
| Walk everything built but unwalked — tests H2, I–N, C2b | S |
| Staircase junction in Studio + re-export with the collision re-bake | S |
| Travel landings verified on every district (watch for `no floor under landing`) | S |
| Publish the place; verify saves, the ledger, and the two-instance race (test N) | S |

**Gate:** a full session in the published place — join, roll, travel, enter,
return, rejoin — with no errors in the output and no visible faults.

### Phase 1 — Every roll leads somewhere · **M**

> **Live player roll.** Under breaches the same gap shows up differently: Fate can only open dungeons that have a kit, and 65 of the 68
> have none (see "Missing dungeon kits" above). A kit is useful in both shapes; the roll-pool gate below only in the live one.

The dead-roll problem: 25% when this was written, **18%** now (Emberfall, Astral Reach). *Update:* Verdant Valley, Sky
Citadel and Ethereal Scape each got their own kit, so route 1 is what happened. Route 2 is still possible for the two
that are left. Two routes, and I recommend the second:

1. **Build a chunk kit per world.** Correct, and a kit is real work.
2. **One shared kit, dressed per world.** ✅ The kit supplies the *shapes*; each
   world already supplies its own lighting, palette and flavour. Emberfall's
   ash-lit version of a layout reads as Emberfall, not as a reskin, because the
   player never sees the two side by side.

Route 2 is **content only** — `Content/Chunks/` plus each world's existing
`Environment` — and makes all five worlds enterable in one pass. Note it is
cheaper still now that scenarios exist: a shared kit dressed per world already
produces different *rooms* per world, because each world can declare its own
`Supports` intent over the same geometry. Bespoke kits
then replace it one world at a time, invisibly, whenever they are ready.

**Gate:** 100 rolls, every one enterable. No "that world has no map yet" path
reachable from the roll pool.

#### Interim, while the first kit is being modelled — owner-directed 2026-09-22 (over)

*Three worlds have kits now, so this gate is not needed. The live weights are the normal five-world set. Kept as history.*

Verdant Valley's chunk art is in authoring. Until it is in and a second world
has a map, **gate the roll pool to Verdant Valley** rather than let a tester
roll into a refusal. Both knobs are data and neither touches a System:

- `GameConfig.Fate.PrototypeWeights` — `VERDANT_VALLEY = 10000`, the rest 0.
  This is the table that governs while `CurrentPhase == 1`; each world's own
  `RollWeight` is only consulted outside Phase 1.
- `GameConfig.Fate.OnboardingSequence` — rolls 1–8 were forced then (1–15 now) regardless of
  weight, and four of them are not Verdant Valley. Gating the weights without
  also flattening this sequence still drops a fresh profile into Emberfall on
  roll 3.

This is a testing posture, not a design change: it narrows what a tester sees
to the one world that can actually be walked, and it reverses by putting both
tables back. It does **not** close the dead-roll item — Route 2 above still does
that — and it must not be allowed to become the reason the other kits never
get built. The geometry brief for the kit itself is
[`CHUNK_AUTHORING.md`](CHUNK_AUTHORING.md).

### Phase 1b — The procedural loop proves itself · **S/M**

From the *Procedural Biome Design Brief* §9, adapted to what already exists.
Steps A–E are done or in flight; the value left is in F–H, and **G is the one
that matters**.

| | Step | State |
|---|---|---|
| A | 4–8 more physical chunks | ✅ 11 at first; the Verdant Valley kit is now 30 |
| B | Chunk metadata — connectors, size, tags, supported scenarios | ✅ `Supports`, sockets, sizes all from measured geometry |
| C | Generator assembles reliably and validates connections | ✅ 200/200 seeds, collision-free |
| D | Scenario assignment, independent of geometry | ✅ `ScenarioCore`, build spec §7.3 |
| E | Encounter and reward configuration | ⬜ **blocked by §7** — needs combat and items |
| F | Rare Fate-driven mutations | 🟡 scenario-level done; room-rule changes need E |
| G | **Generate many seeded runs, inspect repetition and pacing** | 🟡 headless; owner walks so far are in `STATUS.md` |
| H | Expand the asset library | ⬜ after the loop proves useful |

**G is the gate for this phase, and it is not a test suite.** The suite already
measured 174 distinct layouts and 50 distinct rooms from the first 11-piece kit. What it
cannot tell you is whether those numbers *feel* varied on the ground — the same
gap §7.1 opened expedition entry to close. Walk twenty seeds and judge.

**Exit gate:** twenty seeds walked; no run reads as a repeat of another; no
dead ends; the arena approach does not feel like a rut.

### Phase 2 — Something to do in a world · **M/L**

The loop closes here, and it is the phase that decides whether the playtest is
worth running.

| Item | Why | Size |
|---|---|---|
| **Discoveries** — findable things placed in a generated map, server-validated on pickup | The non-combat objective. `Discovery_Found` and the Discovery Book are already reserved in build spec §4 | M |
| **A reason to hurry** — the timer already exists; make leaving early *cost* something and staying late *risk* something | Without tension, exploration is tourism | S |
| **The Discovery Archive earns its district** — show what you have found | The room exists and displays nothing | S |
| **Return with intent** — the return portal reports what you got | Closes the loop out loud | S |

**Gate:** a stranger can be dropped in with no explanation and, within one
expedition, work out what they are supposed to do.

### Phase 3 — Make it feel like a game · **M**

The difference between "a prototype" and "a thing worth an hour". Cheap,
high-leverage, and almost none of it is systems work.

| Item | Why |
|---|---|
| **Sound** | The single biggest perceived-quality gap. The roll, the reveal, the portal, the rail, PLAY, a discovery. Only movement has sounds today. The `SoundGroup`s and volume sliders exist, but nothing plays through them yet |
| **First-session tutorial** | The spawn already stands 105 studs clear of every prompt specifically to leave room for this |
| **Placeholder text pass** | Flavour lines, result cards, panel copy |
| **Mobile performance** | Never measured on a real device. `GameConfig.Effects` is reasoned, not measured |
| **Feedback capture** | A `/feedback` command or a panel writing somewhere you can read. Without it, a playtest produces anecdotes |

**Gate:** you can hand the game to someone with no instructions and they are not
confused, not bored in the first two minutes, and not on a phone that stutters.

### Phase 4 — The playtest itself · **S** (process, not code)

**Do not build during the test.** A moving build makes every piece of feedback
unattributable.

| | |
|---|---|
| **Cohort** | 10–20 people, sourced by the owner, ideally strangers rather than friends |
| **Length** | One week. Long enough for "did they come back tomorrow" to mean something |
| **Measure** | Sessions per player · session length · rolls per session (live roll) · expeditions started vs completed · where they stop playing · rebirth-shaped questions they ask unprompted |
| **Ask** | "What did you think you were supposed to do?" · "What did you want that wasn't there?" · "Would you tell a friend, and what would you say?" |
| **Do not ask** | "Did you like it?" |

**Gate:** you can state, with evidence, whether the loop holds people.

### Phase 5 — Act on what it says · **?**

Deliberately unplanned. If the loop holds, build depth (§4 below). If it does
not, the cheapest fix is to the loop, and having *not* built combat first is
what makes that affordable.

---

## 4. After the playtest — the long game

In dependency order. Not scheduled here on purpose: the playtest reorders it.

1. **Items and inventory** — the foundation. Damage, effects and animations
   belong to the item that grants them (`PLAYER_ABILITIES.md` §0), so the item
   schema has to exist before combat can.
2. **Combat** — enemies, damage, death, the Training Grounds dummies that are
   already tagged `Phase = 2`. *Update 2026-09-25:* the **art side** of this has started ahead of the order above.
   - `ENEMY_FRAMEWORK.md` covers it.
   - All 16 Sky Citadel enemies are modelled, rigged and exported.
   - The Winged Sentinel has its first actions, a Studio preview (`/showboss`) and the Aether Lance's lightning
     (`Util/WeaponFX.luau`).
   - The gameplay side (`EnemyDef`, AI, damage) is still unbuilt and waits for the owner's OK.
   - *2026-09-25:* the AI design and its mandatory build order are `ENEMY_AI.md` (design only; its step 0 is a §7.x
     amendment, and items and inventory still come first).
   - *2026-09-26:* the amendment number is reserved (spec §7.6) and its module names are locked; remotes and
     `GameConfig` blocks are still undecided, so nothing opens yet.
3. **The Fate Tree** — designed in `PLAYER_ABILITIES.md` §3. Gate it on
   understanding what players actually want more of. *Its FORTUNE branch upgrades the player's roll, so it waits on the owner
   (`world/OPEN_WORLD.md`, Q1 and Q2).*
4. **Rebirth and prestige** — the retention layer. Worth nothing until there is
   enough game to reset.
5. **A real shop economy** — needs items first.
6. **Event rifts** — `EVENTS.md` §5. Breaches may replace them (undecided, Q8). Needs combat and items. **The portal and the
   gating can be prototyped with an empty room before either exists**, which is
   worth doing early because it de-risks the whole design cheaply.
7. ~~**Expeditions in their own place**~~ — **built 2026-09-22** as a reserved server of the same place (build spec
   §7.2). `TeleportService`, for performance and
   party isolation. `ExpeditionCore` is already pure and unaffected; only
   `ExpeditionSystem` and `ChunkLoader` move.
8. ~~**Parties**~~ — **built 2026-09-22** (build spec §7.2).
9. **The Crossroads revamp** — agreed for after testing. The drop-in contract is
   in `ART_DIRECTION.md`.
10. **Live ops** — seasonal event recurrence (§5.6 of `EVENTS.md`), the Discord
    relay, the Catalyst Stars actually going out into the world.

---

## 5. What we are deliberately NOT doing yet

Writing this down is the point of the document. Each of these is a thing that
would feel productive and would delay the playtest.

| Not yet | Why |
|---|---|
| ~~Combat~~ | §1. **Superseded 2026-09-30:** the owner made player combat the next major system |
| The Crossroads revamp | Agreed. The current hub tests the systems fine, and every art swap costs a re-walk |
| Event rifts | Need combat and items |
| ~~Parties~~ | **Built 2026-09-22 at the owner's direction** — build spec §7.2 |
| Rebirth / prestige | Nothing to reset yet |
| ~~Expeditions in their own place~~ | **Built 2026-09-22 at the owner's direction** — a reserved server of the same place, build spec §7.2 |
| More events | Three are enough to prove the system. More is content, and content is cheap *later* |

---

## 6. How to work, so we stop jumping around

The rules that would have prevented most of the back-and-forth so far.

1. **One phase at a time, and finish it.** A phase is done when its gate is
   met, not when the interesting part is done.
2. **Walk it before building on it.** Every Studio walk so far has found things
   the headless suite could not — a camera the engine also owns, an Enum name, a guessed
   constant. Unwalked work is unfinished work, however green the suite is.
3. **Batch the art.** Art changes force re-walks. Collect them and land them
   together rather than one at a time.
4. **Never build during a playtest.** A moving build makes feedback useless.
5. **A number in a config beats a number in a head.** If we tune something
   twice, it becomes a config value with a comment saying what it is for.
6. **Tests assert relationships, not literals.** The rescale broke twelve tests
   and every one named the number left behind — because they were written that
   way. The ones that asserted literals just had to be rewritten.

---

## 7. The risks worth naming

| Risk | Why it matters | What reduces it |
|---|---|---|
| **The loop does not hold strangers** | The premise is unvalidated outside the people who built it. Fate rolling instead of the player is a new premise and has not been tried by anyone | §1 — find out early and cheaply |
| **Mobile performance** | A large share of Roblox's audience, and never measured | Phase 3, before testers |
| **Persistence in the wild** | Saves have never run against real DataStores under load | Phase 0, on a published place |
| **The 18% dead rolls** (live roll) | Punishes good luck, which is the one thing the live game is about | Phase 1 |
| **Scope creep through good ideas** | The event system, the ledger and the rift design were all excellent ideas that arrived before the loop was closed | §5, and this document |

---

## 8. If you only do four things

*Written 2026-09-21, for the live roll-then-enter game. The owner's later decisions, player combat and the open world with its breaches, come first.*

1. **Phase 0.** Walk what exists, publish, prove saves.
2. **Maps for Emberfall and Astral Reach**, so every roll leads somewhere.
3. **Discoveries**, so an expedition has a point.
4. **Sound and a tutorial**, so it feels like a game rather than a build.

That is the playtest build. Everything else can wait for what the testers say.
