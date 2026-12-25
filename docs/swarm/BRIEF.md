# AFTERWARD swarm brief (everyone reads this first)

AFTERWARD is a first-person survival-horror game for phones (Godot 4.6.3, **Mobile renderer**, Jolt). Fifty years
after everything stopped you enter one overgrown clinic where something blind hunts by sound. The owner wants it
cinematic, photorealistic and physical. **The targets are the owner's pictures, `targets/owner_01..15_*.jpg` next to this file: Read the ones your task names.**
Judge everything you make against them, honestly.

Read in your worktree: `PROGRESS.md`, `docs/DESIGN.md`, `README.md`. Then only the code you need.

## Setup (once, from the root of YOUR worktree, never in `D:\GitHub Projects\mobile game` itself)
`Q=C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm; bash $Q/setup.sh BASE_SHA`

## Tools (from the root of your worktree)
- Render: `bash $Q/shots.sh $Q/out/<you>_1.jpg 05_,07_` then Read the jpg. View names are in `tests/shots.gd`; add views of your
  own there if you need other angles (append them near the end, prefix `x_<you>_`).
- Tests: `bash $Q/tests.sh` (all checks must stay at 0 failed: 246 on 22 December; add checks in `tests/run_tests.gd` for new behaviour). While you work, run only what you changed: `bash $Q/tests.sh --only=save`; the full run once, before you finish.
- After adding or changing files: nothing. `tests.sh` and `shots.sh` import by themselves when something changed that needs it. For any other scene put `bash $Q/fresh.sh SECONDS` in front of Godot: `bash $Q/heavy.sh 350 bash $Q/fresh.sh 100 "$LOCALAPPDATA/Programs/Godot/4.6.3/Godot_v4.6.3-stable_win64_console.exe" --path . ...`
- Blender 5.1 (always headless): `bash $Q/heavy.sh 300 "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P script.py -- args`
- EVERY Godot or Blender run goes through `heavy.sh`: ten of you share one PC with 5 GB of RAM and 3 GB of GPU memory free.
  Only one graphics job and one headless job run at once, and only when memory is free; long waits are normal, so do your thinking and scripting meanwhile. Never start a Godot window or a server, never leave anything running.

## Rules
- **Own only what your task lists.** Put new code in a NEW file (for a room: `src/world/dress_<area>.gd`, `class_name Dress<Area>`,
  `static func dress(b: Building) -> void`), called by one line in the function you own. That keeps merges clean.
- **Do not add, move or remove anything with a WALL or FLOOR material** (`&"wall*"`, `&"ceiling"`, `&"facade"`, `&"floor*"`, `&"ground"`) through
  `_box/_wall_*/_floor_piece`, nor windows: it breaks the light bake. Trim (`_trim`), props and `&"wood"/&"metal"/&"concrete"/&"casing"` boxes are fine.
  Do not run the bake and do not commit `assets/baked`; the lead re-bakes at the end.
- Phone budget: at most 8 spot/omni lights per mesh and no new shadow-casting lights; a room view stays under ~300k triangles and ~450 draws;
  prefer merged trim (`_trim`, `_batch`) and MultiMesh. No SSAO, SSR, volumetric fog, BACKLIGHT. No per-pixel loops worth more than a few texture reads.
- Assets: only CC0 from Poly Haven (through its API, https://api.polyhaven.com, 1k or smaller; add to `tools/fetch_assets.py` and `assets/CREDITS.md`),
  the CC0 Blender human base meshes, or things you model yourself in Blender with a script kept in `tools/models/`. No AI-made
  models, textures or sounds in the game. Do not download from bigsoundbank.com or opengameart.org (they bar AI tools). Any other site: obey robots.txt and its terms.
- Do not touch: `project.godot` settings outside your task, `export_presets.cfg`, `.github`, other people's functions, anything outside your worktree
  (except `$Q/out`). Install nothing. Kill no process you did not start.
- Code style: match the file (typed GDScript, tabs, short comments that say why). Pass the tests before you finish.
- Commit to your worktree's own branch, staging files BY NAME (never `git add -A`, `.` or `commit -a`; ignore the noise of modified `.import` files
  you did not create, but do add the `.import`/`.uid` files of assets and scripts you add). Do NOT push. End the commit message with:
  `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`

## Budget and report
About 60 tool calls. Work in passes: build, render, look, fix; stop when it is clearly better, not perfect. Your final message, under 180 words:
branch name and commit, what changed, tests result (paste the `checks` line), triangles/draws before and after for your views, path of your best
render in `$Q/out`, and bluntly what still falls short. Report failures as failures.

# Second wave: read this too (it overrides the first part where they differ)

**The world.** You, from today, are put down a hundred years from now. It all ended fifty years ago and nobody has touched anything since.
Everything must look like a real place lifted out of the ground: every bit of decay has a cause, every object belonged to somebody.
Read `docs/PIPELINE.md` and the apartment section of `docs/DESIGN.md`. Look targets are in `targets/` next to this file: Read yours. They are pictures
to look at only; nothing is traced or textured from them.

**The feeling.** A family had one hour to leave. Half-packed boxes, an open suitcase, a table laid for four, coats on the hooks. The player walks in, may touch
and take anything, and feels they should not. The child they could not find is what hunts you. Nothing ever says so.

**No rules, like real life (owner's words).** Anything loose can be picked up, opened, thrown, broken, stacked, used to block a door, and the creature obeys the same
physics. That comes from matter, not from scripts: every object gets a material, a weight, a size and honest colliders, so the shared systems can act on it.
So prefer real, separate, physical objects (through `_loose`, `_item`, `Draggable`) for whatever a hand could lift, and merged meshes only for what is fixed.

**Models.** Build what we lack in Blender by script (`tools/models/`, GLB in `assets/models/own/<name>/`, 1k textures or smaller baked from procedural nodes), at true
size, with bevels, thickness, wear on the edges and dust on top faces. Shared pieces already on the way from the first wave: a 1960s fridge, kitchen cupboards and tube-steel
chairs (kitchen branch), iron beds and curtains (ward branch), four-panel doors (physics branch): do not build those again, place what exists and leave a one-line TODO where a
better one will arrive.

# Third wave (22 December, afternoon). Overrides the parts above where they differ
- About 24 specialists share this PC. `heavy.sh` now has separate lanes: Blender (processor) up to 4 at once, headless Godot up to 3, graphics card 1 or 2. **The graphics card is the scarce one**: work out form in
  Blender first (render there on the processor, 640 px, few samples: that is a Blender lane), and use the game's own view only when a step is worth judging. Put `GPU=1` in front of heavy.sh if a Blender script uses the graphics card.
- Give your Bash calls a timeout of 25 minutes (1500000) when they go through heavy.sh, or run them in the background: waiting in line is normal.
- `OBJECTS.md` applies to everything you make: one object at a time, judged alone, close up, beside a picture. The maker does not pass their own work.
- The building changed on 22 December: corridor z 4.7..7.9, everything north of it 0.9 m further north, a hole (COLLAPSE, COLLAPSE_ROOF in building.gd) through the upper floor and the roof. Camera field of view 62.
- Look in `assets/textures` and `assets/models/own` before you add anything: share scans, do not load the same paint twice.
- Budget: about 130 tool calls. Commit at every milestone. Your own areas and files are in `WAVE3.md`.
