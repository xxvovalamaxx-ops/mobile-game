# AFTERWARD swarm brief (everyone reads this first)

AFTERWARD is a first-person survival-horror game for phones (Godot 4.6.3, **Mobile renderer**, Jolt). 1,000 years
after everything stopped you enter one overgrown clinic where something blind hunts by sound. The owner wants it
cinematic, photorealistic and physical. **The target picture is `reference.png` next to this file: Read it.**
Judge everything you make against it, honestly. (Its fungus-headed figure is NOT our creature.)

Read in your worktree: `PROGRESS.md`, `docs/DESIGN.md`, `README.md`. Then only the code you need.

## Setup (once, from the root of YOUR worktree, never in `D:\GitHub Projects\mobile game` itself)
`Q=C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm; bash $Q/setup.sh BASE_SHA`

## Tools (from the root of your worktree)
- Render: `bash $Q/shots.sh $Q/out/<you>_1.jpg 05_,07_` then Read the jpg. View names are in `tests/shots.gd`; add views of your
  own there if you need other angles (append them near the end, prefix `x_<you>_`).
- Tests: `bash $Q/tests.sh` (121 checks must stay at 0 failed; add checks in `tests/run_tests.gd` for new behaviour).
- After adding files: `bash $Q/heavy.sh 200 "$LOCALAPPDATA/Programs/Godot/4.6.3/Godot_v4.6.3-stable_win64_console.exe" --path . --headless --import`
- Blender 5.1 (always headless): `bash $Q/heavy.sh 300 "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P script.py -- args`
- EVERY Godot or Blender run goes through `heavy.sh`: ten of you share one PC with 5 GB of RAM and 3 GB of GPU memory free.
  Only two run at once; waiting is normal. Never start a Godot window or a server, never leave anything running.

## Rules
- **Own only what your task lists.** Put new code in a NEW file (for a room: `src/world/dress_<area>.gd`, `class_name Dress<Area>`,
  `static func dress(b: Building) -> void`), called by one line in the function you own. That keeps merges clean.
- **Do not add, move or remove anything with a WALL or FLOOR material** (`&"wall*"`, `&"ceiling"`, `&"facade"`, `&"floor*"`, `&"ground"`) through
  `_box/_wall_*/_floor_piece`, nor windows: it breaks the light bake. Trim (`_trim`), props and `&"wood"/&"metal"/&"concrete"/&"casing"` boxes are fine.
  Do not run the bake and do not commit `assets/baked`; the lead re-bakes at the end.
- Phone budget: at most 8 spot/omni lights per mesh and no new shadow-casting lights; a room view stays under ~300k triangles and ~450 draws;
  prefer merged trim (`_trim`, `_batch`) and MultiMesh. No SSAO, SSR, volumetric fog, BACKLIGHT. No per-pixel loops worth more than a few texture reads.
- Assets: only CC0 from Poly Haven (through its API, https://api.polyhaven.com, 1k or smaller; add to `tools/fetch_assets.py` and `assets/CREDITS.md`),
  the CC0 Blender human base meshes, or things you model yourself in Blender with a script kept in `tools/models/`. NOTHING from AI mesh, image or
  sound generators. Do not download from bigsoundbank.com or opengameart.org (they bar AI tools). Any other site: obey robots.txt and its terms.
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
