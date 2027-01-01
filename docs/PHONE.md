# The phone

Never run on a real phone yet. What is known from this PC, and what is not, is kept apart below.

## Build the APK
Godot 4.6.3 with its Android templates, the Android SDK and Java, all set in Godot's editor settings; so is the debug key.
On the shared PC, put it through the job queue (`docs/swarm/heavy.sh`).
```bash
godot --headless --export-debug Android build/afterward-debug.apk
```
```bash
python tools/check_apk.py
```
The second one prints the size and the ten largest files, and fails if tests, docs, tools, look targets, notes, Claude's
folders or keys got in, if there is code for anything but 64-bit ARM, or if it asks for more than permission to vibrate.
`build/` is not in git.

An APK from this PC and one from GitHub Actions are signed with different debug keys. Android will not put one over
the other, and removing the old one deletes its saves: that is the owner's decision.

## Picture settings
These are what the engine starts with. The lines, the edge smoothing and the shadow map then follow the phone: see "The game looks after its own speed".
**All in `project.godot`.** Where a phone differs from a computer the line ends in `.mobile`. `tests/test_phone.gd` fails if
they change without this table.

Cost: measured with `tests/cost.tscn` on a GeForce RTX 5070 on 23 December 2026, 1920x1061 window, against the phone settings, in the street,
lobby and corridor. A phone's graphics chip works differently (it draws in tiles, and has far less memory speed), so this shows what matters on a
big card and nothing more. **Nothing here has been measured on a phone.** Two equal runs differed by up to 1%.

| Setting | On a phone | Line in `project.godot` | Cost on this PC |
|---|---|---|---|
| Lines of 3D picture | 720, scaled up to the screen (never under half of it) | `afterward/phone/render_lines` | 1080 lines: +52 to +66%. 540 lines: -23 to -26% |
| Edge smoothing (MSAA) | 2x (computer 4x) | `anti_aliasing/quality/msaa_3d.mobile=1` | 4x: +9 to +10%. Off: -10 to -11% |
| Anisotropy | 2x (computer 4x) | `textures/default_filters/anisotropic_filtering_level.mobile=1` | 4x: +1 to +2%. Off: 0 to -2%. Google warns of more on phones |
| Shadow map | 2048, a quarter of it for the torch | `positional_shadow/atlas_size.mobile` | 1024: 0 to -1% |
| Shadow edges | soft, low | `positional_shadow/soft_shadow_filter_quality.mobile=2` | hard: -1 to -3% |
| Frames per second | at most 30 | `run/max_fps.mobile=30` | not measured (it is there for heat) |
| Glow | on | `main.gd`, same everywhere | off: -1 to -3% |

"Picture sharpness" in the pause menu changes the first one for the player who moves it.

## The game looks after its own speed
`src/core/smooth.gd`, extra "Smooth by itself", on unless switched off, on phones only (a computer needs `-- --smooth`). With it off, a phone gets the table above and nothing moves.
Once a second it looks at how long the last second's pictures took on the graphics chip, how long the game thought, and how long it was from one picture to the next.

| What | Between | When it changes |
|---|---|---|
| Lines of 3D picture | 340, 385, 432, 480, **540 (an unknown phone begins here)**, 600, 660, 720, 790, 870, 960, 1080, never more than the screen has | one step at a time, only where nobody sees it: behind a black screen, in the dark without the torch, nose to a door or a wall while moving, or while swinging round |
| Shadow map | 1024 up to 480 lines, else 2048 | behind black, or while the torch is off |
| Lamps | up to 600 lines the lamp for eyes used to the dark goes out while the torch burns; up to 660 lines far lamps are left out (7 to 14 m) | they fade over seconds |
| Edge smoothing (MSAA) | 2x, or off for a phone at home at 480 lines or less | at the next start: changing it would build every material anew, with a jolt each |

- **Down** after two to four seconds too slow, if it is the picture's doing. If it is the thinking, nothing changes. If three steps down (or the lowest) bring less than half of what they should, it goes back up and leaves it for five minutes.
- **Up** after 6 to 60 calm seconds, the more careful the less room there is; beyond 720 lines only with a lot of room, because that is paid for in heat. A step that failed is tried again after 2, then 4, 8 and at most 16 minutes.
- **Heat:** it knows what each room cost at first. If the same rooms cost a quarter more for half a minute, it goes down a step before the game stutters, and does not climb for four minutes.
- **It remembers** in `user://smooth.cfg` where this phone was at ease the longest, and begins there next time. Another chip, another screen or another `EDITION` (raise it when the game gets much heavier or lighter) begins anew.
  What the engine must know before it draws (MSAA) is in `user://smooth_start.cfg`, which `project.godot` names as its override file.
- **By hand is by hand:** whoever moves "Picture sharpness" keeps what they set; only shadow map and lamps go on by themselves. Switching the extra off, starting, and on again gives it back.

**None of this has met a real phone.** The tests play invented ones to it (`tests/test_smooth.gd`: weak, strong, hot, one that does not report its times, and others). What to look at first: the first two lines of the numbers below.

### Reads that a surface no longer makes
Three, each the same picture by what the shader says, because what is left out was multiplied by nought and the reads that stay are the same reads:
- `hero_walls`: the two extra reads for the slope of old paint's cracks, where they are too far off to show;
- `hero_walls`: the relief map, on the kinds of surface that never used it (bars, skirting, fillers and the like);
- `hero_ceiling`: the two reads of the paint scan, on plates that were never painted.

More was tried (soil, moss and grit read only where they lie) and **taken back**. A read inside an `if` has to be told its slopes (`textureGrad`), and that is not the same picture: on bare soil before the skirting 18% of the values differed by more than 1, by 66 of 255 at most, and it was softer.
`tests/same_surfaces.tscn` shows it: the corridor's surfaces before and after, twelve views. How to run it is written at its top.

## Numbers on the screen
Pause menu, bottom right: **Numbers**. Off by default, remembered once on. On a computer also `-- --numbers`.
First, in plain words, what holds the game back: THE PICTURE, THINKING, neither, or nothing. Then frame time and the worst frame of the last two seconds, processor and graphics chip, draws, triangles, memory, the picture settings in force, and what the game does about its speed by itself.
"Neither" means that most of the time went by outside both: waiting for the screen, or the phone's own driver.
Take a screenshot in every room. A graphics chip time of 0 means the phone does not report it.
