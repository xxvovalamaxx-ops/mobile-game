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

## Now (2026-12-22, afternoon)
**Stopped at 14:05: usage limit (resets 18:10 local, 16:10 UTC).** All 24 specialists were stopped mid-work; NOTHING of theirs is merged. Their files are in their worktrees, much of it uncommitted and unreviewed:
do not clean up `.claude/worktrees`. To resume: message each by its id ("carry on; first check your last file is whole, commit, then finish"), corridor first (walls, floor, ceiling, doors, ivy), at most about 8 at a time:
24 at once used a whole 5-hour allowance in about half an hour. Then merge, bake in steps, compare with owner_04.
Goal: the first corridor at the level of the owner's 15 pictures (`look_targets/owner_01..15`, git-ignored), then the creature, kitchen and storeroom, then every other room.
- The building was rebuilt to the picture's proportions (corridor 3.2 m wide, doors in pairs, hole through roof and upper floor, FOV 62). Briefs: `docs/swarm/CORRIDOR.md` + `CORRIDOR_2.md` (numbers), `OBJECTS.md`
  (every object judged alone, makers do not pass their own work), `CREATURE.md` (look decided by the owner: exactly the picture), `ROOMS.md` (kitchen, storeroom).
- Specialists at work in `.claude/worktrees/agent-*`, one branch each (`worktree-agent-<id>`): walls a62537e74ab3c558a, floor a63ca1c305e1c061a, ceiling a913fb7a9d7e881c8, doors a3013eeeaee7b5667, ivy a4ca966fdb5295359,
  creature a75f544d6143c7a42, kitchen a9300ecc5535b8fd0, store afcdcc62caadde001. Merge as each reports: read its renders and diff first, expect clashes in `_build_corridor()`.
- Third wave (13:35, briefs in `docs/swarm/WAVE3.md`), same naming: iron aea2a17d29bf811c4, roots a25dc0388690df417, green af813ab28f4c08905, hand ad50eb68e354633eb, items a3d150414095888fc, exam ab2b681d0fa97a9e2,
  upper hall and stairs ac24cc235060c746f, save a6452909ff902982d, matter a099a26aee5ada2e3, comfort a33c255a1feb3748e, light size and shaders a9317d34c29d067ba. Resumed: lobby afcbbd639a1e6f924, ward a3c6287961b06e9a6,
  living room a2ec7fe589e8263d9, bedroom a7d80fd622733f92d, speed a3563362493f99b94.
- After merging parts: `python tools/bake/run.py --samples 256`, full tests, `tests/shots` 07_ 08_ 24_, compare with owner_04, fresh critic, repeat.
- Researched: `docs/research/mechanics.md` (first-person horror) and `docs/research/phone_rendering.md`. Done from them: deliberate running, no crouch immunity, wind cover, glass in the pack, breath, a ceiling on
  menace, hold still only when it listens near, no sharper hearing after a catch; debanding, equal torch shadows on PC and phone, 30 fps and 720 lines on phones, detail levels for sculpted meshes.
  Still to do, in this order: real leaves near the player (IVY team), the catch shown to the player (needs the creature), save and resume, wall shader from 13 texture reads to 8, baked light from 64 to 24 MB on the
  GPU, a changed building each run, comfort sliders and left hand, door ticks in the thumb, picture and count limits that fail the tests, heat governor, shader baker and AAB at export.
- The bake file is 31 MB and not in LFS: commit it only at milestones.
- Known: one test ("no room is reached by more than eight spotlights") fails while the baked light does not match the layout, because the live lamps stand in.
- Light bake on this busy PC: run it in steps (`tools/bake/run.py --dir D --step export|day|door|air|finish`), each a queue job under 9 minutes. The all-in-one run gets cut off by the queue and loses everything.
- Older materials are darker than real paint (the apartment's walls about five times): use the brightness list in CORRIDOR.md everywhere. The bake file is 27 MB: compress it for the phone.
- Never yet done: run on a phone, played by a person, listened to.

