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
If a phone is too slow: 540 lines first, then MSAA off. The rest gave next to nothing here.

## Size and memory
23 December 2026, before and after: the APK went from 669 to 362 MB. Graphics memory (the readout's figure, on this PC, 1600x900):

| | before | after |
|---|---|---|
| with the computer's picture settings | 1269 MB | 668 MB |
| with a phone's picture settings | 1087 MB | 615 MB, and 591 MB at 720 lines |

A phone also keeps two of the light maps in ASTC, which a PC unpacks: about 20 MB less again (worked out, not measured).

- **Pictures** are kept at the size they are seen. Someone at half a metre from a wall sees about 1500 dots a metre at 1600x900, a floor
  shows 470 standing and 830 crouched. A picture with more than that, or one that loses nothing when halved, has a `size_limit` in its `.import`.
  Everything on a surface is compressed (normals ETC2 RG, masks that matter ASTC, the rest ETC2). Godot 4.6 cannot choose other ASTC blocks than 4x4 at import.
- **Left out of the package** (`exclude_filter`), nothing in `src/` uses them: fern_02, weed_plant_02, shrub_03, shrub_sorrel_01, nettle_plant,
  steel_frame_shelves_01, small_plastic_torch, plastic_monobloc_chair_01, modular_industrial_pipes_01, metal_office_desk, medical_box,
  hanging_picture_frame_01, electric_stove, Television_01, street/foliage.png, street/sign_arm.jpg, ward/frill.png. **Placing one of these again means taking it off that list.**
  `plastered_wall_2k_nor_gl` is handed to two shaders that never read it: kept, at 64 pixels.
- **Models:** `tools/pack_meshes.gd` (an import script) packs the surfaces Godot leaves at full precision. The extra shadow meshes are off: same shadows,
  a few more corners to work out in the torch's shadow.
- **Baked light:** `tools/bake/repack.gd`, the last step of every bake.
- Room for reflections is 12 probes (there are 11); the sun's shadow map is as small as it goes, because the sun casts none. **Give the sun a shadow and
  `directional_shadow/size` has to go up again.**

## Numbers on the screen
Pause menu, bottom right: **Numbers**. Off by default, remembered once on. On a computer also `-- --numbers`.
Frame time and the worst frame of the last two seconds, processor and graphics chip, draws, triangles, memory, and the picture settings in force.
Take a screenshot in every room. A graphics chip time of 0 means the phone does not report it.
