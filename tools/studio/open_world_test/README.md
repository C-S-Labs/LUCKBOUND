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
| `FeelChoices.luau` | keys 1 to 3 switch the camera choices the owner has not settled; 4 to 7 set up enemies, a hit and the new-place shot |

Two lines of the study are changed in the build output (`build/open_world/patched`), each checked to occur exactly once:
the server marks a character `LuckboundSized` after resizing it, and the client loads the land round a respawned player
instead of the first body. The study's `WorldCamera` script is left out; the game's `CameraController` replaces it.

## Limits

- Commands that need a missing system (`/roll`, `/enter`, `/event`, loot and so on) answer that they are not available
  here. `/showboss` finds no boss models, because they are not mounted.
- The walking surface exists only on the player's computer, so the server cannot find the ground: `/dummies` stand at
  the height of the player's feet, not on the slope (key 4 stands them on the grass), and a dead body drops through the ground before respawning.
- One player at a time has been considered. Not tried on a phone.
