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

## Now (2026-12-22, 19:15)
- The owner's rule for everything: AS IS, like a scan of a real ruin (`docs/DESIGN.md`, `docs/swarm/WAVE4.md`). "Much more photorealistic, all in."
- Joined on this branch: corridor (walls round 2, doors, floor, ceiling, ivy, roots, creature round 1) and the kitchen. View 07_ is matched to owner_04 with `tone.py`; the grade in `lens.gdshader` is matched to all 15 pictures.
- Running, one worktree each: front a3ae78b1f203e653d (new), lobby afcbbd639a1e6f924, exam ab2b681d0fa97a9e2, upper ac24cc235060c746f, green af813ab28f4c08905, creature round 2 a75f544d6143c7a42,
  store round 2 afcdcc62caadde001, hand and torch ad50eb68e354633eb. Next: iron aea2a17d29bf811c4 (hinges done, rust a bit too orange), items, ward, living room, bedroom, then the systems (save, matter, comfort, light size, speed).
- On each report: look at the pictures, check the diff, `git checkout --` noisy .import files, merge, import, bake in steps, tests and pictures together, show the owner.
- Kitchen still weak: worktop edge has facets at 0.25 m, ceiling crumples like paper, laths too regular, floor pieces too alike, note card on the wall is a blank rectangle, no ripples or footprints on its floor.
- Weight: 07_ about 700k triangles and 620 draws (goal 350k and 260). Nothing pushed since db53b33.

## Earlier the same day
**18:20: the corridor's walls, ceiling, floor, doors and ivy are joined on this branch (a19a5fd, 252 checks, 0 failed).** Running again, each with its list of faults: walls, doors, floor, roots, creature. Everyone else is stopped,
unmerged, in their worktrees (do not clean them up); restart at most about 6 at a time, 24 at once used a 5-hour allowance in 40 minutes. Next in line: kitchen, store, hand, iron, then the other rooms, then the systems.
Known in the joined corridor: 2.1 million triangles in view 07_ (budget 350k), old red extinguisher and wheelchair look too new, far doorway is a flat blue, light not baked for the new parts yet.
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

