# LUCKBOUND — Player UI

**Owns:** the loading screen, the hub menu (rail + panels), the shared widget
kit, and the rules about when any of it is on screen.
**Does not own:** the roll (`UI/FateRoll`), the expedition banner
(`UI/ExpeditionHud`), global announcements. Those predate this document and
are unchanged by it.

> **Live or planned?** This document describes the **live** UI, which is built round a player who rolls. In the agreed direction only
> Fate rolls and dungeons open as breaches (`world/OPEN_WORLD.md`). **Undecided:** what becomes of the roll screens, the Fate Engine
> menu and the Fate Tree (Q1 and Q2 there). No screen for breaches is designed. Keep the roll UI working; do not extend it.

> **SIGIL overhaul, 2026-09-29: read this first.** The visual language moved to SIGIL (`client/UI/Sigil/`), and **the side
> rail is retired and hidden**. What opens what now:
>
> - **Fate Engine menu** (`UI/FateEngineMenu.luau`, key **G**, or the emblem at bottom right): Fate Tree, Rebirth, Shop,
>   Archive and Party around the Engine. Archive has no panel yet.
> - **Universal menu** (`UI/UniversalMenu.luau`, a small ring at top right): Settings and Codes.
> - **Panel keys still work** (`Hotkey` in `Content/Hub/Menu`). **Travel** is in neither menu, so its key, **T**, is the
>   only way to open it. A touch player has none.
> - `UI/FateHud.luau` (level), `UI/Vitals.luau` (stamina and health), `UI/CSIntro.luau` (studio ident) and
>   `UI/DevPanel.luau` (developer panel) are also newer than the text below.
>
> The panels, their rules and the server half are still as described here. The rail, its arrow and its resting position
> (§3) are history.

---

## 1. The shape of it

```
src/shared/Core/UITheme.luau        colours, spacing, radii, motion   (design tokens)
src/shared/Core/HubMenuCore.luau    panel/travel RULES                (pure, tested)
src/shared/Core/ThemeCore.luau      the LIVE palette + contrast       (pure, tested)
src/shared/Content/Hub/Palettes.luau  how far the menu leans, per district and event
src/shared/Core/SettingsCore.luau   settings schema + validation      (pure, tested)
src/shared/Content/Hub/Menu.luau    which panels and destinations EXIST
src/shared/Content/Hub/Cinematics.luau  the loading screen's camera shots
src/client/UI/UIKit.luau            buttons, toggles, sliders, tweens (widgets)
src/client/UI/HubMenu.luau          the panels, and the retired rail  (pixels only)
src/client/UI/FateEngineMenu.luau   the main menu; opens panels
src/client/UI/UniversalMenu.luau    Settings and Codes; opens panels
src/client/UI/Sigil/                the SIGIL look, shared pieces
src/client/Controllers/EventController.luau  what is happening to the world (self-expiring)
src/client/Controllers/ThemeController.luau  paints the live palette onto instances
src/client/UI/LoadingScreen.luau    title, camera tour, PLAY
src/server/Systems/HubUISystem.luau travel, codes, settings           (authority)
```

The split is the same one the rest of the project runs on. **Adding a panel is
a row in `Content/Hub/Menu`.** Adding a travel destination is a row in the same
file. Neither touches the rail, the panel builder or the server.

If a new panel seems to need a change to `HubMenu.luau` beyond a body builder,
the schema is wrong — say so and amend it rather than special-casing.

---

## 2. The loading screen

Owner-directed. Its purpose is half technical: the hub is hundreds of instances
of authored art, and until they replicate the player is standing in a
half-built world with no explanation.

| | |
|---|---|
| Camera | `Scriptable`, flying a slow arc per shot from `Content/Hub/Cinematics` |
| Backdrop | the live hub, blurred (`GameConfig.Loading.BlurSize`) with a vignette over it |
| Progress | the **slower** of "replication has settled" and "minimum time elapsed" |
| PLAY | lights at `MinimumSeconds` **and** readiness — or at `MaximumSeconds` regardless |
| Buttons | **PLAY, and nothing else.** Owner-directed: an EXIT that can only kick you back to the app's home screen is a button whose best outcome is leaving. If anything ever joins it, it should be something a player arrives *wanting* |

**How it knows the hub has arrived.** Not by counting to a number — by
watching the descendant count stop moving. A guessed target is wrong the day
the art changes; a settle is not.

**Two rules it keeps.** It never traps a player — every wait is bounded, and a
stalled client is let in with an apology rather than held. And it restores
everything it took: camera type, field of view, blur, and the character's
WalkSpeed and JumpPower. That last one is why `LocomotionController` is
started *by* the loading screen finishing, rather than at client boot — it
writes WalkSpeed every frame and would otherwise simply undo the hold.

**Why the shots are all hub shots.** An expedition map is built 20000 studs up
and only while somebody is inside one, so a shot of Ethereal Scape today would
be a shot of empty sky. `WorldId` exists on the shot schema and the client
skips any shot whose world is not loaded. Expeditions run on their own server
now (build spec §7.2), so a hub still never has one loaded; a shot added early degrades to being
absent, never to a black screen. A test pins that every shipped shot is a hub
shot.

---

## 3. The hub menu

### It is only in the Crossroads

One function: `HubMenuCore.isVisible(expedition, config)` — `nil` expedition
means "in the hub". The client uses it to show the GUI; the server uses the
same module to refuse travel from an expedition. Owner-directed, and the
reason is that an expedition is meant to be the game rather than a screen with
the game behind it.

It also hides during a roll (`GameConfig.HubMenu.HideDuringRoll`), because the
reveal is the four seconds the whole live game rests on and must not be framed by a
side rail.

### The arrow (retired with the rail)

The collapse arrow is the one thing a collapse leaves on screen. Collapsing
slides the **whole rail off the left edge** — not down to a strip of glyphs,
because a rail shrunk to icons is still a rail on the screen and the ask was
for the screen back. Collapsing also closes any open panel, for the same
reason.

Starts collapsed on touch, open on desktop. A player's own `AutoHideMenu`
setting overrides both, applied **once** when their profile arrives.

### The panels

| Panel | Status | What it does today |
|---|---|---|
| Travel | **LIVE** | Five destinations, server-validated, **no cooldown** — press, a ~0.5s fade, arrive |
| Codes | **LIVE** | A text box; the server decides and the answer is what the player reads |
| Settings | **LIVE** | Drawn from `SettingsCore.SPEC`, saved to the profile, and applied by `SettingsController` — see §3.6 |
| Shop | PREVIEW | Designed screen, placeholder copy, labelled |
| Fate Tree | PREVIEW | ditto — see `PLAYER_ABILITIES.md` §3 for the branch design; its roll branch waits on the owner |
| Party | **LIVE** (2026-09-22) | Invite anyone in the server, accept/decline (also as a Roblox notification), leave, and — for the leader — remove and hand over the lead. The leader's portal takes the whole party. Build spec §7.2, `TESTING.md` tests O and P |
| Rebirth | PREVIEW | ditto, with prestige inside it rather than beside it |

**PREVIEW is an honest label, not a placeholder.** The owner's direction is
that these are designed now and implemented after testing, so they draw their
real design over placeholder data and say so on a badge. A button that
silently does nothing would be worse than no button.

### Travel, precisely

1. Client sends `{ DestinationId }` — and nothing else, ever.
2. `HubMenuCore.canTravel` decides: known Id, not on an expedition, not
   mid-roll. The **client calls the same function** to grey its own buttons
   out, which is a courtesy and never the authority. **There is no cooldown**
   (owner-directed) — the server's 60/min rate limit is a spam guard, and the
   client must never grey a button out for it.
3. The server resolves the Id to `Anchors[AnchorId] + Landing`, drops a ray
   from `TeleportProbeHeight` above it, and stands the player on what it hits.
   Nothing hit → the content point is used and the server warns by name.
4. The character is moved with `PivotTo` and turned to the destination's
   `Facing` bearing, so nobody arrives with their back to the district.

**Why the ray.** The authored districts' deck heights are a property of a mesh
nothing in code can measure — the same problem the mountain ring ran into. The
content point is a guess at X/Z; the ray decides Y.

---

## 3.5 The live tint

The menu leans toward the district you are standing in, and toward whatever
event is happening to the world. Both resolve through one pure function,
`ThemeCore.resolve(palettes, { DistrictId, Event })`, so "what colour is the
menu in the Archive during a Starfall" is an assertion rather than something
somebody has to go and stand in.

**Only surfaces tint.** Gold means "press this", teal means "designed, not yet
built", and the seven rarity colours are a contract. Two of those collide with
authored district colours — the Archive's accent *is* that teal, the Hall's
*is* that gold — so `ThemeCore.TINTABLE` is the closed list of what may move,
and a test asserts no semantic token ever appears in a resolved palette.

**A tint is a hue shift, not a fade**, and this is the one piece of real
colour maths in the project. Measured: mixing a surface 20% toward starlight
took a raised row from 5.06:1 to 2.96:1 against the menu's faintest text —
unreadable. So `ThemeCore` mixes in linear light and then rescales the result
back to the surface's *original* luminance. The menu changes colour without
getting lighter, contrast survives, and content can ask for a tint strong
enough to see. The stroke is the deliberate exception: it mixes straight,
because nothing is read against a 1px edge and it is the part that reads best.
**Surfaces lean; the edge speaks.**

**The contrast clamp is a backstop, not the mechanism.** `enforceContrast`
walks a surface back toward base until the faintest text clears 4.5:1. With
luminance preserved it almost never fires — but it is what stops a future
palette author from shipping a beautiful tint that makes Settings unreadable.

**What is NOT painted:** buttons. They own hover and press states that tween
their own background, and a tint arriving mid-hover would fight them. The rail
and panel behind them shift, which is the effect anyway.

### How it reaches the screen

`UITheme` is deep-frozen and every screen reads it once at build time, so
there is no way to "change the theme" after the fact short of rebuilding the
UI — which would close whatever panel the player had open. Instead
`UIKit.surface` registers each surface with `ThemeController`, which repaints
exactly those instances and drops destroyed ones as it goes. The district
check runs on a timer (`DistrictPollSeconds`, 0.5s), never per frame, and a
repaint only happens when the resolved palette actually differs.

### Events

`EventController` mirrors the live event state and **expires events itself**.
The server says "this is running, N seconds left"; it does not promise to say
when it ends. Cross-server messages are lossy and servers die, so the deadline
arrives with the event and the client counts it down — the world heals itself
without anyone having to say so.

`EventCore.dominant` picks the one event that owns the sky: scope
(GLOBAL > SERVER > BIOME), then Priority, then the event running **longest**,
then Id. Longest-running rather than newest is deliberate — a tie broken by
recency would flip the sky whenever an equal event started somewhere, and a
sky that changes for no visible reason reads as a bug.

### 3.6 What each setting actually does

`SettingsCore` declares and validates; `StateController` holds and syncs;
`SettingsController` applies. The third of those was missing until the second
Studio walk reported, correctly, that the Settings panel did nothing.

| Setting | Drives |
|---|---|
| **Music / Effects** | Two `SoundGroup`s in `SoundService`. Every sound the game plays must be parented to one of them and the sliders then work for free |
| **Interface size** | A `UIScale` on every Luckbound `ScreenGui`, including ones built later |
| **Others' rolls** | Whether another player's roll banner is shown. Your own result and anything world-scale still arrive — those are not chatter |
| **Reduce motion** | Read by `UIKit.tween` and `ThemeController`; collapses every UI tween. Never shortens the roll reveal |
| **Start with menu hidden** | Read once by `HubMenu` when the profile arrives |
| **Screen shake** | **Nothing yet.** Nothing in the game shakes. Readable via `SettingsController.screenShake()` so that whoever builds a shake honours it from its first frame |

**The sound groups are created before any sound exists**, deliberately. A
sound added to a game with no routing is a sound that ships ignoring the
volume slider — by the time anyone notices, there are forty of them.

## 3.7 Leaderboard and chat

Both replace a Roblox default with a panel in the house style (UIKit surfaces, UITheme tokens). Both are built in
every place, not only in the hub.

**Leaderboard** (`client/UI/Leaderboard.luau`) sits in the top-right corner, and **Tab** toggles it. It hides the
CoreGui player list. The header is the flavour name **FATEBOUND**, with a live count beside it ("4 players"), so a
new player can tell it is the player list without knowing the lore. Your own row is gold.

**Rows are interactive.** Clicking a player opens a small menu beside the list with **Add Friend / Unfriend**,
**View Avatar** and **Block / Unblock**, the same actions as Roblox's own list. Each one is Roblox's own prompt
(`StarterGui:SetCore("PromptSendFriendRequest" | "PromptUnfriend" | "PromptBlockPlayer" | "PromptUnblockPlayer")`,
`GuiService:InspectPlayerFromUserId`), so the player confirms it in the standard dialog. Your own row shows only
View Avatar. Clicking outside the menu closes it.

**The columns are data.** `GameConfig.Leaderboard.Columns` lists `{ Header, Source, Width }`. `Source` is `"RANK"`,
`"NAME"`, or the name of any **Player attribute**, and a row redraws whenever that player's attributes change. To add
a stat, have the server `player:SetAttribute("FateLevel", n)` and add a config row. No UI code changes. `SortBy`
names the attribute to rank by (highest first); if it is unset, rank is alphabetical. Today `SortBy` is `FateLevel` and
the columns are **LVL** and **PLAYER**.

**Chat** (`client/UI/ChatPanel.luau`) sits **top-left**, under Roblox's top bar, and **/** focuses it. Opening it
collapses the hub rail (`HubMenu.collapse`, wired in `init.client.luau`). The rail sits `GameConfig.HubMenu.RailOffsetY`
px below centre so the two do not overlap. A **chat button in the top bar** (right after Roblox's own buttons,
placed from `GuiService.TopbarInset`) shows and hides the window, and **/** reopens a hidden window. It is our
button rather than Roblox's chat icon: Roblox removes that icon once the default window is off, and exposes no
click hook for it. It hides TextChatService's default
window and input bar, but messages still go through TextChatService (`RBXGeneral:SendAsync` and `MessageReceived`),
so filtering, mutes and bubble chat are unchanged. Your name shows in gold, other players' names in secondary text,
and system lines in AccentCool. After `Chat.FadeAfterSeconds` without activity the panel dims. A place still on
legacy chat keeps its default window.

## 4. The design system

Everything visual comes from `UITheme`: three surface depths, one spacing
scale, two radii, and a `Motion` table of durations and easings. **A literal
in a UI module is the same violation as a magic number in a System** — it is
just harder to spot, because a slightly-wrong purple does not throw.

`UIKit` is the only place a tween is created, which is what makes the
**Reduce Motion** setting real: it collapses every duration to 0.05s in one
function. A tween built directly with `TweenService` would quietly opt that
player back in. Reduce Motion does **not** shorten the roll reveal — that is
the game, not the chrome.

Panels come in on Quint/Out and leave on Quad/In. Using one easing for both
directions is what makes a menu feel rubbery.

---

## 5. Known gaps

| Item | Severity | Notes |
|---|---|---|
| ~~None of this has been seen in Studio~~ | **Closed** | The owner walked the SIGIL interface in Studio (2026-09-29, `STATUS.md`) |
| Travel has no button | **Open** | The rail that opened it is retired and neither new menu lists it. Only the **T** key opens it, so touch players cannot travel. What travel is for in the open world is also undecided |
| ~~Rail position on a phone in portrait~~ | Closed: rail retired | The new menus have not been checked on a real phone. The old note: the rail is left-anchored and centred; on a tall narrow screen it may want to be a bottom bar instead. Judge it on a device |
| ~~The loading screen's instance target~~ | **Fixed 2026-09-21** | It waited for 380 instances against a hub that builds 357, so the bar stuck at 94% and every player timed out. Replication is now judged by SETTLING — instances arrive, then stop arriving — which needs no number and survives the art changing |
| Shop / Tree / Rebirth are copy | Expected | Deliberate. They ship designed and labelled. Party is live |
| One setting drives nothing | Low | Screen shake; see §3.6 |
| The live tint is unseen | **High** | Hue-shift-at-constant-luminance is correct on paper and has never been looked at. On dark surfaces it is subtle by construction — it may need to be stronger, and `Strength` in `Content/Hub/Palettes` is the only dial |
| No interface sound | Medium | The `SoundGroup`s exist and the sliders drive them, but only movement plays sounds, and `CharacterAnimator` does not put those in a group, so the Effects slider does not reach them. Every beat in the UI wants one — a menu opening, PLAY, a code accepted |
| The travel fade is open-loop | Low | The client fades out, *then* sends the request. If the server refuses mid-fade, the player gets a brief black screen and a refusal rather than no fade at all. The fade is ~0.5s end to end, so the cost of being wrong is small |
