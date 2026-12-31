# Wave 5: the friend test (25 December 2026)

Read this, then `ADDONS.md`, then "Our standard" at the top of `docs/PIPELINE.md`. From `BRIEF.md` only "Rules" still counts.

**Where we stand: 0 of 12.** Two fresh judges saw 12 of our pictures, from spots and hours drawn by lot, mixed with 12 real photographs of abandoned places. Both named every one of ours.
The owner's bar: "If I would send it to my friend, he would mistake it genuinely for a real screenshot until I tell him it's a game." On a phone. Every screenshot, not the best angle.

`S=C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad; Q=$S/swarm`. Our pictures: `$S/friend/game/game_NN.jpg`, where they were taken: `$S/friend/spots.json` (entry NN).
Real ones: `$S/friend/photos/`. Look at four or five of them before you begin. **They are to look at only: nothing of them goes into the game, traced, sampled or textured.**

## What gave us away, worst first (both judges)
1. **Edges of damage.** Broken plaster and torn paper end in straight segments, zigzags and sharp triangles, all at one size. A real break has big, medium and tiny chips, crumbs, dust and feathered paint at once. (04, 07, 09, 13, 15, 18, 20, 22)
2. **Plain faults.** Holes, unlit pale polygons, glowing edge lines in pure black, a white line round a door frame. One of these ends it at once. (06, 07, 18, 24)
3. **Stretched surfaces.** Fur, stripes, streaks like wood where a wall turns a corner or shows its thickness. (05, 06, 13, 15)
4. **Everything shines the same.** Plaster, brick, paper, wood: one dull even sheen, one grime. Relief looks embossed or melted, brick lies flat as a print. Glass is a black hole with white scribbles, the mirror shows nothing.
5. **Light.** A smooth round torch spot with dark round it and hardly any bounce. Loose pieces do not darken the wall behind them, so they float. Hardly ever a truly bright source in the picture.
6. **Objects.** Paper hangs like stiff cloth. Pipes and cables begin and end nowhere. Crude lettering on the fridge, no seams. Rooms nearly empty of small, personal, accidental things.
7. **Repetition.** The same flake, wallpaper speck, brick tone, ivy leaf.
8. **Plants.** Ivy leaves flat, one shape and size, facing us, no light through them, no stems with weight, none dead or eaten. Moss is a flat patch with a cut edge.
9. **Noise and lens.** Fine even grain over bright and dark alike, brown-green tint, heavy vignette. Real noise grows in the shadows; real highlights bloom and clip.
10. **The hand and torch**, the same in every picture.

What the photographs taught us: real ruins are **calmer**. Large plain surfaces, clear colours, damage only where it has a cause.

## Rules of this wave
- **Never lower quality** (textures, meshes, light, resolution). Triangles and draws you add must be earned: say what they cost. Budget of a view with everything on stays at 1.1 million triangles, 450 draws; the corridor is already over it, so there you take away as much hidden weight as you add.
- **Add, never replace:** a plain fault (hole, glow, stretch, float) is repaired without a switch. A new look is a line in `Extras.LIST`, off at first; off = the game as before.
- The cause gets fixed, not covered with a filter. "Real" means the real cause is simulated.
- No AI-made models, textures or sounds. CC0 from Poly Haven or ambientCG only through their APIs and terms; else your own work by script (`tools/models/`). Nothing gets installed.
- Do not move, add or remove walls, floors, ceilings or windows of the shell (`_box`, `_wall_*`, `_floor_piece`): the traced light would no longer fit. **Do not bake.** If your work needs new light, say so in the report; the lead traces once at the end.
- **Own only your files** (table). Need a change in somebody else's? Write it in your report.
- **One queue for the PC:** every Godot or Blender run through `bash $Q/heavy.sh SECONDS ...` (`shots.sh` and `tests.sh` do it). It blue-screened once. Give the Bash call a timeout of 1500000 ms or run it in the background. While you wait, write.
- Keep each run to about a minute: few views, `--only=`. Independent processor work can use lane 2 beside a graphics job.
- **Judge your own work beside a real photograph**, at the same size, and say what still gives it away. The maker does not pass their own work; the lead has it judged blind.
- Commit to your own branch after every step that works, files by name, never `git add -A`. Do not push. End messages with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`.
- **About 80 tool calls.** Read files in parts, trim output, look at sheets rather than single pictures. Tests at 0 failed with extras off, and with `--extras=all`, before you finish.

## Start
1. `bash $Q/setup.sh BASE` in your worktree (BASE is in your task). 2. Render the spots named in your task: put their lines from `spots.json` into a file and run
`bash $Q/heavy.sh 200 "$LOCALAPPDATA/Programs/Godot/4.6.3/Godot_v4.6.3-stable_win64_console.exe" --path . --rendering-method mobile --resolution 1600x900 res://tests/friend.tscn -- --skip-intro --extras=heavens,fallen --spots=FILE --out=DIR`. That is your "before".

## Who owns what
| Team | Work | Files |
|---|---|---|
| EDGES | 1 in the clinic's rooms | new `src/world/crumble.gd`, `tools/models/crumble*.py`, `assets/models/own/crumble/`; `fallen*.py` |
| SURFACE | 3 and 4 | `src/shaders/hero_walls*`, `wall*`, brick, tile, floor and wood shaders, `mats.gd` |
| PLANTS | 8 | `hero_ivy*`, `kitchen_ivy.gd`, `greens.gd`, leaf, fern and moss shaders and models, new `src/world/living_green.gd` |
| CAMERA | 9 and 10 | lens and grain shaders, `held_torch.gd`, `held_hand*`, hand shaders and textures, new `src/world/true_camera.gd` |
| OBJECTS | 6, and the mirror and glass of 4 | `dress_*.gd` of the clinic, `kitchen_set.gd`, `iron.gd`, `hung.gd`, glass and shard shaders, new models |
| FLAT | 1, 3, 6, 7 in the apartment | `hero_living.gd`, `hero_flat_bed.gd`, `dress_flat_*.gd`, `living_*`, `bed_*`, `shell_kit.py`, web shaders |
| FAULTS | 2 everywhere | `building.gd`, `hero.gd`, `hero_ceiling.gd`, `hero_ward.gd`, `hero_front.gd`, `portal_cull.gd`, `tests/holes.gd` |
| ENGINE | speed, same picture | `draw_order.gd`, `whole.gd`, `tests/x_*`, `tools/speed/` |
| Lead | 5 (light), joining, the next blind test | everything traced, `real_light.gd`, `heavens*`, `extras.gd` conflicts |

## Report, under 150 words
Branch and commit; what is a repair and what an extra; the `checks` lines off and all; triangles and draws before and after; path of a before/after sheet at the friend-test spots; bluntly, what a stranger would still notice.
