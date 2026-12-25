# AFTERWARD (working title)

A first-person, sound-driven survival horror game for phones. You are put down a hundred
years from now. Everything stopped fifty years ago. You go into one overgrown building. Something still lives there, and it listens.

This repository is the **first playable**: one building, one hunter. Design decisions live in
[docs/DESIGN.md](docs/DESIGN.md).

## Play it
**Android:** every push builds a debug APK. Open the latest run under *Actions > Test and build
Android*, download the `afterward-android-debug` artifact, unzip it and install the APK.
Use headphones.

**PC (to try it quickly):** install [Godot 4.6](https://godotengine.org/download), open this
folder, press F5.

| | Touch | Keyboard and mouse |
|---|---|---|
| Move | left thumb (push further to go faster) | WASD, Shift run, Alt creep |
| Look | right thumb | mouse |
| Doors, drawers, fridge | put a finger on it and drag | hold left button and drag |
| Take / read | tap it | E or click |
| Torch / crouch / throw | buttons | F / C / G |

Slow is quiet. Fast is loud.

## Layout
- `src/core` - game state, the noise bus, sound playback
- `src/world` - the building (assembled in code from scanned materials and models), doors and
  drawers, loose props, items, the room graph sound travels through
- `src/shaders` - walls, floors, plants, leaves, light shafts, the lens
- `src/player`, `src/ui` - first-person body, touch controls, HUD, menus
- `src/hunter` - the hunter and the director that paces it
- `assets` - CC0 textures and models from Poly Haven ([credits](assets/CREDITS.md)); nothing generated
- `tools/fetch_assets.py` - downloads that exact asset set again; `tools/gen_audio.py` and
  `tools/gen_cookie.py` regenerate the placeholder sounds and the torch beam (Python + numpy)
- `tools/bake` - path-traces the daylight into a lightmap (unfinished, see its README)
- `tests` - an automated playthrough, a screenshot tool and a model viewer

## Checks
```bash
godot --headless --import
```
```bash
godot --headless --fixed-fps 60 res://tests/tests.tscn -- --skip-intro
```
`--list` names its sections; add `--only=save,hands` for some of them, or `--part=1/3` for a third of the whole.
Reference screenshots of every room, with triangle and draw-call counts (add `--count` for a
breakdown), land in `tests/shots/`:
```bash
godot --rendering-method mobile res://tests/shots.tscn -- --skip-intro
```

Building the APK here, the picture settings a phone gets, and the numbers on the screen: [docs/PHONE.md](docs/PHONE.md).
