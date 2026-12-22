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

## Where it stopped (2026-12-22, usage limit) and how to resume
**Owner's order: the corridor from the first reference first, "to the atom", cinema grade. Then the apartment, then every other room.**

Merged: torch and hand, water, sound engine, HUD, physics, street, the apartment's shell, rain-driven ageing, light at 1 cm (`src/world/hero.gd`).
Tests: 225 checks, **1 failing**: "opening the door clears it" (sound muffling against the new doors from the physics branch). Fix this first.

1. **Corridor.** The brief is ready in `docs/swarm/CORRIDOR.md` (general rules: `docs/swarm/BRIEF.md`), close-ups in `look_targets/` (not in git). Not started: launch WALLS, FLOOR, CEILING, DOORS, IVY,
   each in its own worktree, then assemble, `python tools/bake/run.py`, compare with the picture, let a critic list the worst differences, repeat.
   The helper scripts were written for a temp folder: change the path at the top of each before use.
2. **Paused specialists**, work uncommitted in their worktrees under `.claude/worktrees/` (review before merging):
   lobby `agent-afcbbd639a1e6f924`, kitchen `agent-a9300ecc5535b8fd0`, ward and nest `agent-a3c6287961b06e9a6`, speed test `agent-a3563362493f99b94`, creature `agent-a75f544d6143c7a42`.
   Barely started, safe to restart: apartment living room `agent-a2ec7fe589e8263d9`, bedroom `agent-a7d80fd622733f92d`.
3. **Known:** materials are darker than real paint (the apartment's walls about five times): use the brightness list in CORRIDOR.md everywhere. The bake file is 27 MB: compress it for the phone.
   Never run on a phone yet. Only two GPU jobs at a time: the PC has little memory free.
