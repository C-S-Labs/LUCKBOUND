# Developer tools — commands and the dev panel

Testing tooling, not a feature. On only while `GameConfig.Debug.AllowCommands` is true, and only for
**Studio or the place's creator** — the panel is never built for anyone else, and every server
command is permission-checked again by `Systems/DebugSystem`. Turn `AllowCommands` off before the
place goes public.

## Using it

- **Panel:** press **F4** (`GameConfig.Debug.PanelKey`), click the **DEV** button at the top right, or type `/panel`.
  Drag the top to move it and the ridged corner to resize it. When it is narrow, the pages move from the left to a strip on top.
  - **Quick:** switches that light up while on, sliders (drag them, or type in the number) and one-click buttons.
  - **Teleport:** players (**Bring** moves them to you), saved spots, named places, the pieces of the map you are on,
    or typed coordinates. Distances are live. Saved spots last until you leave.
  - **Explorer:** the running game as a tree. Search by name, `class:part` or `tag:glow`, in any mix. **Pick in world**
    (F10) selects what you click. The arrow opens a row; with the mouse over the tree the arrow keys walk it. The right side
    shows properties, attributes and tags, live; click a true/false to flip it, type a new value and press Enter for the rest.
    **Everything done here is on your own screen only**, and server-only folders never reach a client, so they are not listed.
  - **Commands:** every command as a card, with a picker for each argument.
  - **Performance:** live graphs. It samples only while you look at it.
  - **Output:** every reply and everything the game prints on this client, with filters. Click a line to read and copy all of it.
  - **Command bar** (top): completes command names and argument values. Plain words work too ("camera" finds `/freecam`).
    **Tab** or a click accepts; **Up/Down** walk the suggestions, or your history when the bar is empty; **Enter** runs.
- **Keys**, panel open or not: **F2** fly, **F3** free camera, **F6** no clip, **F10** pick. Flying: WASD, Space up, Shift down,
  hold **X** to go faster (`GameConfig.Debug.FlyBoostKey`). On a touch screen Up and Down buttons appear while you fly.
- **What is on stays listed** beside the DEV button while the panel is closed. Click one to switch it off.
- **Chat:** every command is also a slash command. Roblox's chat autocompletes the command
  *names*. Its input bar can't be extended with argument suggestions, so for those use the panel's
  command bar.

## Commands

| Tab | Commands |
|---|---|
| World & Map | `/roll <world> [test]`, `/enter [seed]`, `/leave`, `/seed`, `/worlds` |
| Chunks | `/chunks [on/off]` (bounds + labels; red = blockout), `/chunklist`, `/chunktp <chunk>` |
| Travel | `/tp <place>`, `/tpto <player>`, `/bring <player>`, `/tpxyz <x> <y> <z>`, `/back`, `/clicktp`, `/savespot [name]`, `/where` |
| Player | `/fly`, `/flyspeed [n]`, `/noclip`, `/speed [n]`, `/gravity [n]`, `/endurance`, `/god`, `/heal`, `/respawn`, `/moveprofile [hub/expedition/auto]` (force a movement feel), `/stamina [percent]`, `/animslot [slot] [id]` (try an animation clip live; `PLAYER_ANIMATION_BRIEF.md`) |
| View | `/freecam`, `/drop` (your character to the camera), `/hideui`, `/fullbright`, `/nofog`, `/fov [n]` |
| Fate & Loot | `/boss`, `/riftexit`, `/givekey [key]`, `/takekey`, `/keys`, `/keychance`, `/vaultchance`, `/ledger` |
| Events | `/event <id>`, `/endevents` |
| Ambience | `/atmosphere <id>`, `/colossal`, `/tint`, `/props on/off`, `/clock <hour>`, `/holdclock` |
| Bosses | `/showboss <boss> [height]`, `/bossphase <1/2>`, `/clearboss`, `/dummies [count]` (lock-on targets; 0 clears) |
| Diagnostics | `/stats [on/off]` (FPS, ping, memory, instances), `/assets` (which chunks drew as blockout), `/pick` |
| General | `/panel`, `/help`, `/clear` |

## Adding a command

1. **One entry** in `src/shared/Content/DevCommands.luau`: `Name`, `Category`, `Side`, `Summary`,
   optional `Args` and `Presets`. A new category is one line in `Categories`.
   - `Side = "CLIENT"` for what the client already owns (its movement, camera, what it draws);
     `"SERVER"` for anything a client must not be trusted with (rolls, entry, loot, health).
   - Argument `Type`: `choice` (with literal `Options`, or a `Source` — see `DevCore.SOURCES`),
     `number` (optional `Min`/`Max`/`Suggest`), or `text`. Optional arguments come last.
2. **Its handler:** a function in `DebugCommands.CLIENT` (client), or in `COMMANDS` in
   `Systems/DebugSystem.luau` (server), returning `(ok, message)` on the server.
3. **To put it on the Quick page,** give the entry a `Label` and a `Quick` group (`QuickGroups`). `Toggle` names a switch and
   `Slider` a value in `Controllers/DevTools`; both then need no handler of their own. `Key` gives it a shortcut (an `Enum.KeyCode`
   name the hub menu does not use; the tests refuse two commands on one key).
4. That's all: chat registration, the panel card, autocomplete and the pickers come from the entry.
   A new live list (a new `Source`) is one name in `DevCore.SOURCES` plus one function in
   `DebugCommands`' `SOURCES`.

The tests (`tests/cases.luau`, "dev registry") fail on a malformed entry, a duplicate name, an
unknown category or source, an empty tab, or a required argument after an optional one. At boot, the client and
server each warn about any entry with no handler (and the server about any handler with no entry).

## Adding a place to Teleport

Tag any part, model or attachment `DevPlace` (`GameConfig.Debug.PlaceTag`). An attribute `Label` gives it a better name than its own.

## Where it lives

- `src/shared/Content/DevCommands.luau` — the registry (data only)
- `src/shared/Core/DevCore.luau` — parse, validate, autocomplete (pure; tested headless)
- `src/client/Controllers/DebugCommands.luau` — client handlers, argument sources, chat registration, `run()`
- `src/client/Controllers/DevTools.luau` — what the tools do: flight, free camera, teleports, picking, view switches
- `src/client/UI/DevPanel.luau` — the window, command bar and the Quick, Commands and Output pages
- `src/client/UI/DevTeleport.luau`, `DevExplorer.luau`, `DevMonitor.luau` — the other three pages
- `src/client/UI/DevWidgets.luau` — tiles, sliders, long lists (UIKit / UITheme / Sigil only, like every other screen)
- `src/server/Systems/DebugSystem.luau` — server handlers and the permission gate
- `UIKit.textbox` — the themed text field the panel uses, available to every screen
