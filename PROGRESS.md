# Progress (read this first in a new session)

**Goal:** Building #1 looks and feels like the owner's reference picture: a vine-draped corridor, damp peeling
walls with real relief, soft daylight bounce in the shadows, a black metal torch in a real hand with a visible
beam, wet broken tile, banks of dead leaves. On a phone, at a steady 30 fps.

## Commands (Windows, this PC)
- Godot: `%LOCALAPPDATA%\Programs\Godot\4.6.3\Godot_v4.6.3-stable_win64_console.exe` (`$GD` below)
- Import after adding files: `$GD --headless --import`
- Tests, about 2 min, expect `741 checks, 0 failed` or more (and `-- --skip-intro --extras=all`): `$GD --headless --fixed-fps 60 res://tests/tests.tscn -- --skip-intro`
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

## TWO EDITIONS (owner, 2026-12-23) - never mix them
- **This branch is the full-quality game.** Nothing that lowers quality to save size, memory or triangles is ever merged here. Bookmark: tag `full-quality-2026-12-23`.
- **Branch `phone-edition`, folder `.claude/worktrees/phone-test`, is the phone copy.** Everything shrunk goes there: smaller textures, packed light and meshes, lower detail. It takes new work from this branch by merging this branch into it, never the other way.
- Experiments happen in a copy of their own. A build that works is stored as a finished product in `D:\GitHub Projects\AFTERWARD builds\<date> <name>\`, with a note of what it is.

## RESUME HERE (25 December 2026, night)
- **Main game:** 1b664bf, uploaded, stored as "2026-12-25 full quality 5" (bookmark `full-quality-2026-12-25`): 733 checks with the extras off, 703 with all on, 0 failed.
- **Working copy:** branch `next-version` (folder `.claude/worktrees/torch-light`), 8810b00 and later: the extra `travels` (the torch's light really bounces: `src/world/torch_air.gd`, compute shader,
  fitted against traced photons; the camera set for the room), 741 and 711 checks, 0 failed.
- **Friend test, round 1: 0 of 12** (two blind judges). What gave us away and who repairs it: `docs/swarm/WAVE5.md`. Measured since: real walls reflect 45 to 65 %, ours 10 to 17 % (SURFACE); photos of torch-lit rooms
  have a median brightness of 0.05 to 0.11, ours had 0.002 (CAMERA, `travels`). The photos and the scripts that make the blind sets are in the scratchpad, `friend/`.
- **The owner's PDF of 953 points** ("make sure you did everything in here, the highest quality"): checked point by point with proof; tables go to `docs/checklist/`. Gaps become teams: PLAY (fair catches, breath, steps upstairs, touch),
  SHELL (loading, back button, 60 pictures a second, view angle, gamepad, captions, languages, licences), SOUND.
- **Teams of wave 5** (base 3a0cd64, one worktree each): EDGES a22a101499a0a3d15, SURFACE a118de729cc0588b3, PLANTS a38c2c715df29b8c7, CAMERA a9178fe83f7e5551b, OBJECTS a5063ac6bd884dc53, FLAT ac6d2af87856aae68,
  FAULTS abfa565508bb10eee, ENGINE af5e89ec3a41e1e1f, PLAY a3572a659fbccaf81.
- **After they are joined:** trace the light once more with the new wall colours (`tools/bake/README.md`, `heavens_all.sh`, `torch_cells.py`), then a new blind test at new spots, then main game, store, upload.
- Newest rule (owner): optimize, never lower quality (`docs/PIPELINE.md`, "Our standard"). The phone edition breaks it in six places and is only a measuring tool until those are won back. Speed: a warm iPhone 12 is about 1.1 times this PC's
  small chip, a warm S21 about 0.8 times; the game needs to become 3 to 5 times faster there (`docs/OPTIMIZE_SPEED.md`). Memory: `docs/OPTIMIZE_MEMORY.md`; unfinished picture streaming on branch `worktree-agent-afa162cf78702fe44`.
- Waiting for the owner: a free Samsung developer account and a yes to upload the phone version to Samsung's rented phones (heat and speed); listening to the sounds; gloved or bare hand.
- The ordinary day's bake still has two old faults (light smeared by shared corners, hidden layers written last). Repairing them changes the day's look: show the owner before and after first.

## NOW (23 December 2026, midnight) - the owner's last words count most
**Rule: add, never replace** (`docs/swarm/ADDONS.md`). Every new thing is a line in `Extras.LIST` with a switch on the pause screen (Extras). All off = the game exactly as it was.
1. **"Make real sun and moon, make real cycle ... I want real life inside the game."** The extra `heavens`; plan, units, names and owners in `docs/swarm/HEAVENS.md`. Branch `next-version`, not in the main game yet.
   - Running: clock, one lamp for sun or moon with real shadows, the eye (`eye.gd`), the mixer of traced light (`heavens_light.gd` and two compute shaders).
   - The rooms' light is traced by `bash tools/bake/heavens_all.sh SCENE_DIR 1024` (about 15 min in short jobs), then `python tools/bake/heavens_pack.py SCENE_DIR` and `build_heavens.gd -- --in=SCENE_DIR`.
     It must be traced again after any wall, window or big piece of furniture moves (LIVING), like the ordinary bake.
   - Teams: SKY aa1e7c10940846c32 (sky, stars, clouds), YARD a3ae78b1f203e653d (everything outdoors, windows, shafts).
2. **"Go on full swarm it."** Other extras under way: MATTER a099a26aee5ada2e3 (`hands`: hold, stack, wedge a chair), WATER a63ca1c305e1c061a (`water`: standing water), PLASTER a62537e74ab3c558a (`fallen`),
   IRON aea2a17d29bf811c4 (`sign`, and two repairs: the hinge's pivot, the exam cabinet that pops).
3. **From the strict order still open:** PHONE ad1e4e72b177340da (edition 3: 15 starts in a row without a freeze, faster first start), LIVING a2ec7fe589e8263d9 (the apartment's hall and living room, no switch: they were ordered finished).
   A real phone on the cable is still missing; the emulator says nothing about speed or heat. No code of `docs/PHASE4.md`.
4. Nobody has reported listening to the sounds yet.
- Queue: `heavy.sh` has two lanes since 23:50 (graphics; processor only while 9 GB are free), `LEAD=1` goes first.
- Last state of the main game: 347150f, 563 checks, 0 failed. Stored builds in `D:\GitHub Projects\AFTERWARD builds\`; "full quality 5" (day, night, fallen wing, Extras) is still to be made.
- Parked: the night nurse (her body: `worktree-agent-a48937e8edb4aeb49`, e085ddb). New owner pictures 16 to 25 in `look_targets/`; 16 to 22 show a **gloved** hand, ours is bare: ask before changing it.

## Before that: the owner's master plan with Gemini (23 December, 18:50)
One heavy job at a time on the PC. No quests, no scripts, no AI-made models or textures. Strictly:
1. **Phone:** phone edition 2 runs on Android (Google's emulator, 23 Dec 19:30): 25 of 25 spots, most at the 30 a second limit, about 620 MB of pictures and meshes on a real chip,
   about 300 MB for the game. First start 68 s, later ones 25 to 29 s. All 26 views are now at or under 350,000 triangles and 260 draws in the light edition (8c8fc16).
   Open, with PHONE for edition 3: about one start in nine froze on the title (a race while files are read), and the long first start. The head that was missing in the Android pictures was the
   measuring tour's own fault; an Android picture with the head on is still wanted. A real phone is still missing; the emulator says nothing about speed or heat.
2. **Visual fixes: done**, in the main game.
3. **Real sound and five minutes with headphones:** 38 of 42 sounds are recordings (the heartbeat, a pickup and the two dread layers are still made by code), the hum and the music box share
   one tune, rain falls on the street, the clues upstairs are in. `tests/film.tscn` films the first 90 seconds with their real sound; the owner has the film. **No person has listened yet.**
   The walk showed that an ordinary pace got you caught after 50 s: it now wakes slowly (`drowsy` in `hunter.gd`). Main game: 03a8f7c, 555 checks, 0 failed; stored as "full quality 4".
4. **Paper only:** `docs/PHASE4.md`. No code for it before 1 to 3 are done and tested on a real phone.
- Working now: phone ad1e4e72b177340da (edition 3, merges 03a8f7c), living room a2ec7fe589e8263d9 (the apartment's hall first, then the living room, story "untouched"; needs a bake after).
- Finished but NOT in the game, wait until 1 to 3 are done: MATTER `worktree-agent-a099a26aee5ada2e3` (4a18c2c: hold, stack, wedge a chair under a handle; its own 77 checks pass, the full run was never made).
- Android tools: `docs/PHONE.md` on `phone-edition`.
- Parked: the night nurse. Her hunting is in the game but off; her body is unfinished on `worktree-agent-a48937e8edb4aeb49` (e085ddb; start at `tools/models/nurse_build.py`). The CC0 base meshes are kept in `%LOCALAPPDATA%\AfterwardCache\base_meshes`.
- New owner pictures 16 to 22 in `look_targets/`. All show a **gloved** hand; ours is bare, as in picture 11. Ask before changing it.
- Waiting for the owner: a phone on the cable; whether the apartment's story becomes "they only went to the shop" (`docs/FUTURE_VARIETY.md`).

## After the blue screen (2026-12-23, 13:31) - read before starting anything heavy
- The PC blue-screened (0x4E, PFN_LIST_CORRUPT) while 13 teams were being started. The cause is not proven. **Limit from now on: see THE ORDER above.**
- Checked afterwards: git history intact, main checkout intact. Two worktrees were half-way through a merge and had zeroed files (comfort a33c255a1feb3748e, light size a9317d34c29d067ba): both put back to their last commit, nothing of their own lost. They still have to merge this branch.
- Phone build: ad1e4e72b177340da had only just started, nothing written. It takes over from speed a3563362493f99b94. Creature round 4 is a6e18b41b0883d174, street round 2 is a3ae78b1f203e653d.
- The white void behind the open front door is fixed in `_update_zones` ("outside" counts as a room in the graph, so the dark cards never showed). Check it with 01_,02_,03_ in one run: 03_ alone draws all rooms and hides the fault.
- Last run: 441 checks, 0 failed.

## Now (2026-12-23, 01:15)
- The owner's rule for everything: AS IS, like a scan of a real ruin (`docs/DESIGN.md`, `docs/swarm/WAVE4.md`). "Much more photorealistic, all in."
- Joined on this branch, baked, 361 checks, 0 failed: ward with the nest, street and front door, lobby, corridor, kitchen, storeroom, exam room, stairs and upper hall, all pickup items, plants, creature round 2, hand and torch round 2 (with a free hand).
- Look: grade in `lens.gdshader` measured on all 15 pictures; big surfaces use anisotropic samplers; the torch eases off near walls (five rays, `_update_bounce`); MSAA 4x (cost on a phone not measured).
- Merged and done: front, lobby, exam, upper, plants, items, ward, creature round 3 (its cheeks and neck still read as bark and roots).
- Merged since: saving (`src/core/save_game.gd`, `user://run.save`), the first answers to an outside critic (`docs/swarm/CRITIC_1.md`), door casings. Last full run before the casings: 441 checks, 0 failed.
- Running, one worktree each: weight afed2c055ff8cb2ef, living room and flat hall a2ec7fe589e8263d9, bedroom a7d80fd622733f92d, iron aea2a17d29bf811c4, matter a099a26aee5ada2e3, plaster a62537e74ab3c558a (needs a bake),
  ceilings a913fb7a9d7e881c8 (needs a bake), water a63ca1c305e1c061a. After them: creature round 4 (skin, cheeks, neck), a fresh critic, comfort a33c255a1feb3748e, light size a9317d34c29d067ba, speed a3563362493f99b94, street round 2 (car, green), then a phone.
- MATTER at merge: put `Game.run_seed` in `building.seeds` and read it back before `Changes`; call `saver.know(building)` again after `Changes.apply`; add `jam_door`/`jam_hold` to `read_loose`/`put_loose`.
- Drive D is a mechanical disk and stalls when several runs read it. The main checkout's `.godot` is a junction to `%LOCALAPPDATA%\AfterwardCache\main\.godot` on the SSD (delete the junction and re-import to undo). After a change in a shared shader include the first run takes 2 to 4 minutes.
- On each report: look at the pictures, check the diff, `git checkout HEAD --` the noisy .import files, merge, import, bake in steps, tests and pictures together, show the owner.
- Tools: `tests/shots.tscn -- --void` paints the outside pink to find cracks; the bake's ageing step keeps its rain simulation while the building stays the same.
- Known weak: creature's frills look like petals head-on; gouge beside the near left door looks like crumpled paper; kitchen ceiling crumples, worktop edge has facets, laths too regular; store's back wall too bright in the torch;
  exam: stiff coat, mirror without a reflection; items are not held in the hand yet. Baked light is held back softly above 0.45 (`layers_to_light`).
- Weight: 07_ 1.2 million triangles and 710 draws, 03_ up to 1.35 million, lobby 05_ 420k (goal 350k and 260). `portal_cull.gd` (from the lobby) skips what doorways hide: use it for the corridor next. Not run on a phone, not played by a person, not listened to.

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

