# Open world test place

The valley study's open world with the **game's own** movement, camera, lock-on and developer panel running in it, so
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
| `OpenWorld.server.luau` | builds the remotes, starts `DebugSystem`, respawns a player at the start |
| `PracticeSwing.luau` | click, R2 or the Swing button: `LocomotionController.strike`, a stock slash and a flat marker along the locked direction. A dummy in front counts as hit for the camera's shake; no damage |
| `KeyList.luau` | the keys, on screen |
| `TryKeys.luau` | keys 1 to 4 set up something for the camera to react to: enemies, a hit, the new-place shot, no enemies |

Three lines of the study are changed in the build output (`build/open_world/patched`), each checked to occur exactly once:
the server marks a character `LuckboundSized` after resizing it and starts players side by side, and the client loads the land round a respawned player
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
has the developer panel, and keys 1 and 4 need it. Not yet tried online, with two players, or on a phone.

## Limits

- Commands that need a missing system (`/roll`, `/enter`, `/event`, loot and so on) answer that they are not available
  here. `/showboss` finds no boss models, because they are not mounted.
- The walking surface exists only on the player's computer, so the server cannot find the ground: `/dummies` stand at
  the height of the player's feet, not on the slope (key 1 stands them on the grass), and a dead body drops through the ground before respawning.
- One player at a time has been considered. Not tried on a phone.
