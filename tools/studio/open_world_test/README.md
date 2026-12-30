# Open world test place

The valley study's open world with the **game's own** movement, combat, camera, lock-on and developer panel running in it, so
the owner can try them there. It is a test place: nothing in this folder ships, and the live game does not load it.

## Build

```
python tools/studio/open_world_test/build.py <valley place folder> --built <valley_oak.rbxl>
```

- `<valley place folder>` is the study's Rojo place (`valley.project.json`, `src/`, `data/`). It is only read.
- One snapshot (about 200 MB) goes to `build/open_world/valley`. The build stops if the project file, scripts and data
  do not agree, if anything changes during the copy, or if a source is newer than the `--built` place.
- After changing game code, rebuild from the same snapshot: `build.py --keep`.
- Output: `build/open_world/open_world_test.rbxl` (git-ignored). `SNAPSHOT.json` beside it says what was copied.

`src/shared`, `src/client/Controllers`, `src/client/UI`, `src/server/Systems` and the player clips are **mounted** from
this checkout, never copied, so there is one version of every game module.

## Test-only parts (`boot/`)

| File | What it does |
|---|---|
| `OpenWorld.client.luau` | waits for the world, then starts the controllers with the `SHOULDER` view and the lens look at `FULL` (`/lens off` to compare) |
| `OpenWorld.server.luau` | builds the remotes, starts `EquipmentSystem`, `CombatSystem` and `DebugSystem`, gives everybody the sword, in hand, respawns a player at the start |
| `Clips.client.luau` | runs first of all: registers the player clips, which are not uploaded, before any character arrives. Too late, and Roblox takes them for missing: whoever joined second saw nobody move |
| `SlowWalk.luau` | hold B to stroll, until the game has a control for it (X, C and V are kept for abilities) |
| `KeyList.luau` | the keys, on screen |
| `TryKeys.luau` | keys 1 to 5: dummies that take damage, a hit, the new-place shot, no dummies, the next weapon |

A few lines of the study are changed in the build output (`build/open_world/patched`), each checked to occur exactly once:
the server marks a character `LuckboundSized` after resizing it, starts players side by side and loads them on the standard body the weapons fit, and the client loads the land round a respawned player
instead of the first body. The study's `WorldCamera` script is left out; the game's `CameraController` replaces it.

## Online, for a private test

Roblox takes places up to 100 MB and the whole map is about twice that. `--online` makes a smaller one, 86 MB once Studio
has saved it: the start, the road and Wayhaven, 1,000 studs round (-450, 1200), with an unseen wall round it. Beyond, only
the distant form of the land is kept.

```
python -m pip install zstandard
python tools/studio/open_world_test/build.py --keep --online
```

1. Open `build/open_world/open_world_online.rbxl` in Studio, signed in as the account that owns the game's uploads.
2. **File > Publish to Roblox As**, a **new** experience owned by that account, not a group: the developer panel only opens
   for a place's own creator. Never publish it over the live game.
3. **Experience Settings > Security > Allow Mesh / Image APIs**: on. Without it the land cannot be built online.
4. Leave the audience on Playtest. Join alone first, then **File > Invite early testers** (up to 10 friends).

What differs online: the player clips are not uploaded, so characters use Roblox's own walk and run; nobody but the creator
has the developer panel, and keys 1, 4 and 5 need it. Not yet tried online, with two players, or on a phone.

## In the shared place, LUCKBOUND - Development

Both developers work in one Team Create place owned by the group. `--online --out luckbound_development.rbxl` builds the file
for it: the smaller map with both people's code. Whoever puts it there opens the file, then **File > Publish to Roblox As**
and picks that place, while nobody else has it open. The version before stays in its version history.

- **The land shows only in Play.** Each player's computer builds it, so the place is empty while editing. Meshes made that
  way are never saved or shared; showing them in Edit would mean uploading them.
- To play together there: **Test > Team Test**. It runs in Studio, so the clips and the developer panel work for both.
- To test joining second alone: `StudioTestService:ExecuteMultiplayerTestAsync(1)` on a small place, then `AddPlayers(1)` from the
  server. A character sends a newcomer only 20 of its running clips; `NewcomerReplaySeconds` starts them again.
- **Allow Mesh / Image APIs** has to be on for that experience.
- In the live app a group's place gives nobody the developer panel, and the clips do not play until they are uploaded.

## Limits

- A computer allows only so much unfinished mesh at once, about 10 MB for each shape: eight shapes on the owner's, perhaps fewer
  on a weak one. A refused shape waits. With room for two (one, after the far trees' picture takes its 4 MB) the whole map
  still came, in 50 seconds instead of 20. With room for exactly one, nothing came: only sky.

- Commands that need a missing system (`/roll`, `/enter`, `/event`, loot and so on) answer that they are not available
  here. `/showboss` finds no boss models, because they are not mounted.
- The walking surface exists only on the player's computer, so the server cannot find the ground: `/dummies` stand at
  the height of the player's feet, not on the slope (key 1 stands them on the grass), and a dead body drops through the ground before respawning.
- One player at a time has been considered. Not tried on a phone.
