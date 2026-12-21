# Progress (read this first in a new session)

**Goal:** Building #1 looks and feels like the owner's reference picture: a vine-draped corridor, damp peeling
walls with real relief, soft daylight bounce in the shadows, a black metal torch in a real hand with a visible
beam, wet broken tile, banks of dead leaves. On a phone, at a steady 30 fps.

## Commands (Windows, this PC)
- Godot: `%LOCALAPPDATA%\Programs\Godot\4.6.3\Godot_v4.6.3-stable_win64_console.exe` (`$GD` below)
- Import after adding files: `$GD --headless --import`
- Tests, about 25 s, expect `121 checks, 0 failed` or more: `$GD --headless --fixed-fps 60 res://tests/tests.tscn -- --skip-intro`
- Renders, about 10 s: `$GD --rendering-method mobile --audio-driver Dummy --resolution 1600x900 res://tests/shots.tscn -- --skip-intro --only=05_,07_`
- Re-bake the daylight, 1 to 2 min: `python tools/bake/run.py --samples 256` (1024 for the final one)
- Always give these a time limit: a script error can leave Godot waiting forever.

## Done
- Baked daylight runs end to end on the graphics card and is in the game (`assets/baked/clinic_light.res`).
- Trim boxes were drawn inside-out (black boards, missing door frames). Fixed.
- Walls are cut per room (`Building._shell_box`), so none vanish when you stand next door.
- Corridor pillars, beams, casings, skirting, climbing ivy, drapes, leaf banks. Torch bounce light and visible beam.

## Rules that bite
- Moving a wall, floor or window (anything with a WALL or FLOOR material) changes `shell_layout()`: the bake no
  longer matches and the game falls back to live lamps until you re-bake.
- Traps of the mobile renderer are listed in README and docs/DESIGN.md. No SSAO, SSR or volumetric fog there.
