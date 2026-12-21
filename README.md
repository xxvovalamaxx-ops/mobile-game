# AFTERWARD (working title)

A first-person, sound-driven survival horror game for phones. 1,000 years after everything
stopped, you go into one overgrown building. Something still lives there, and it listens.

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
- `src/world` - the building (built in code), doors and drawers, items, the room graph sound travels through
- `src/player`, `src/ui` - first-person body, touch controls, HUD, menus
- `src/hunter` - the hunter and the director that paces it
- `tools/gen_audio.py` - regenerates the placeholder sounds (needs Python + numpy)
- `tests` - an automated playthrough and a screenshot tool

## Checks
```bash
godot --headless --import
```
```bash
godot --headless --fixed-fps 60 res://tests/tests.tscn -- --skip-intro
```
