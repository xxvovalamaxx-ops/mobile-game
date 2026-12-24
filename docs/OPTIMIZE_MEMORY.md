# Memory, package and start: the same picture in less room

STREAM, 24 December 2026, stopped early to save the allowance. **Nothing here is joined into the game yet.** Marks: **[M]** measured here, **[C]** worked out from
measured sizes, **[S]** a source says so, **[G]** guessed. All [M] numbers: this PC (RTX 5070), Mobile renderer, 1600x900, the ordinary day without `heavens`. **No real phone.**

## What fills the graphics card [M]
1,524 MB in all: textures 1,127, buffers 317, the rest 80.

| Part | MB | What it is |
|---|---|---|
| Pictures left unpressed, 4 bytes a dot, no smaller levels | 295 | 49 pictures of 768 dots and more: exam shell mask and relief, the flat's living room, upper walls, items, iron. An accident, not a choice: the importer only presses a picture once somebody has seen it in 3D in the editor. 65 `.import` files say `compress/mode=0` |
| Pictures pressed (BC1, BC3, BC5, BC7; as large on a phone) | about 375 | |
| Room for 64 reflection probes, 11 are used | 202 too much | `reflection_atlas/reflection_count` stands at its default |
| Baked daylight | 69 | atlas 32, lean 16, years 16, air 5 |
| Render targets, shadow maps and the rest | about 185 [C] | not taken apart |
| Meshes | 283 | places 98, paint and UV 69, indices 34, simpler levels 23, separate shadow meshes 58 |

- 129 MB of the mesh corners are at full precision; 122 MB of that can be packed. Twins drawn from two copies: 0.1 MB, so nothing to win there.
- With `heavens`: 141 MB air (56 layers of 2.5), 25 walls, 8 places, on top [C from the files].
- **An import can spoil settings:** importing in a fresh worktree turned `plastic_bottle_gallon_diff_1k` and `russian_food_cans_01_diff_1k` from pressed to unpressed, with new uids. They were put back
  with `git checkout HEAD --`; the first census (not the error table) still counts them as raw. Look for this before every join: `git diff -G'^compress/mode' --name-only -- 'assets/*.import'`.

## Ranking
| # | Technique | Gain | How sure | Needs | Risk, and the proof |
|---|---|---|---|---|---|
| 1 | **12 reflection places instead of 64** | **202 MB [M]** | high | one line in `project.godot` | See "Proven so far" |
| 2 | **Press the 49 raw pictures** (ASTC 4x4 on phones, BC7 here) | 295 to 74 MB [C] | high for memory, picture not yet compared | import settings, or `press.gd` | Four-channel masks lose most: `walls_low_mask` 3.1 of 255 on average, 191 at worst [M]. `detail_grain`, `detail_weave` 12: leave those raw |
| 3 | **Only the pictures of rooms that can be seen, whole** (`picture_stream.gd`) | pressed pictures 404 to 207 MB on the street, to about 300 in the corridor [M]; least where many doors stand open | works, not proven | script only | See "Unfinished code" |
| 4 | **Pack the mesh corners** (`ARRAY_FLAG_COMPRESS_ATTRIBUTES`) | about 60 MB [C], half of 122 | high | the phone edition's `pack_meshes.gd`, as it is | A corner moves 0.02 mm (middle), 93 % of the memory under 0.05 mm; worst 0.64 mm, on the mist [M] |
| 5 | **Only the traced suns near the real one** (`heavens_near.gd`) | 141 to 55 MB [C] | high in theory, never run | script only | Same bytes, so the same light. One sun reaches 5 of the 50 on average, 12 at most [M] |
| 6 | No separate shadow meshes | 58 MB [M size] | high | import setting, as in the phone edition | same shadows, a few more corners to work out: ENGINE decides |
| 7 | Colour maps in ASTC 8x8, picture by picture | half of ETC2 for those that pass | middle | 4.6.3 can do it from a script, its importer cannot choose it | Table below |
| 8 | Baked daylight in RGB9E5 and ASTC | 69 to about 24 MB [phone team] | middle | `repack.gd` of the phone edition | not compared here |
| 9 | Godot 4.8 | see below | middle | **the owner's yes** | the whole game has to be tested again |
| 10 | Smoothing buffers that exist only inside the chip | up to 147 MB at 3200x1440 with 4x [C] | middle | **own engine build**: still a TODO in 4.6.3 and 4.8 (`render_scene_buffers_rd.cpp`, `TEXTURE_USAGE_TRANSIENT_BIT`) [S] | belongs with ENGINE |

### Tried or read, and dropped
- **Principal components across the 50 suns:** every sun lights other rooms, so they share little. 16 components hold 79 % of the light, 32 hold 95 %, and even then the error is 19 % of the mean light [M].
- **Dropping levels by distance:** at 1440 lines the pictures are hardly denser than the screen, so this saves about 1 MB on top of whole rooms [C]. World-mapped scans were not tried.
  So "kept at the size they are seen" holds for no picture a player can walk up to: a 2 m scan of 2,048 dots is seen dot for dot at 1.2 m.
- **Neural texture compression:** NVIDIA's SDK is a 0.10 beta for Windows and Linux [S]. No phone use found.
- **Sparse textures:** 35 % of Android reports have `sparseResidencyImage2D` [S]. Not a base to build on.
- **Pipeline libraries:** `VK_EXT_graphics_pipeline_library` on 20 % of Android reports [S].

## Error of each format, 331 pictures [M]
Against the artist's file, Godot 4.6.3's own encoders, root mean square of 255: middle picture / worst tenth. BC is what the full game shows on a PC today, ETC2 what a phone would show.

| | BC1/3/5 | BC7 | ETC2 | ASTC 4x4 | ASTC 8x8 (2 bits) |
|---|---|---|---|---|---|
| 207 colour and data | 4.19 / 8.48 | 1.11 / 2.49 | 2.78 / 6.58 | **0.82 / 1.80** | 2.84 / 5.28 |
| 31 with alpha | 4.70 / 5.77 | 2.45 / 3.74 | 3.71 / 7.86 | **1.45 / 2.90** | 4.62 / 7.72 |
| 93 normals | 1.17 / 2.51 | 0.94 / 2.56 | **0.80 / 1.83** | 0.98 / 2.49 | 2.73 / 7.68 |

- ASTC 8x8 is at least as good as today's PC picture, by mean error, in 218 of 331. Its largest single errors were not held to a limit, and nobody has looked at it in the game. Never for normals.
- ASTC 5x5 and 6x6 are not measured: 4.6.3 has no encoder for them and no other is on this PC.
- **Not worked out:** the total memory if every picture took its best format. The permission check refused that command, and it was not done another way.
- Android reports with ASTC 99.9 %, ASTC for HDR 90 % of those with Vulkan 1.3 features [S, gpuinfo, read 24 December 2026].

## Proven so far
**12 reflection places.** Two whole runs, one with 12 and one with 64, one seed, `--fixed-fps 60`: 932 against 1,134 MB. 01, 07, 12, 15, 17 and 24 are **equal to the last bit**. In 05, 0.26 % of the
dots differ by 3 of 255 at most (FLIP 0.0002). Whether that comes from the setting or from chance is open: no two runs with the same setting were compared. The 12 came from an `override.cfg` left by
another job of mine, and the memory figure shows which run had it. Repeat it on purpose before joining.

Without the seed, two equal runs differ in over 90 % of the dots. Any comparison made with plain `shots.gd` says nothing about small differences.

## Unfinished code
Not committed, because not proven. It lies in the worktree `.claude/worktrees/agent-afa162cf78702fe44`: **do not clean that folder up.**
- `src/world/picture_stream.gd`, `tests/x_stream_shots.*`, two lines in `src/main.gd`, `tools/memory/press.gd`. Switch `-- --stream`. It puts small copies (256 dots) into the resource cache before anything
  loads, asks the room culling what can be seen from the eye and from eight places 3.2 m on, and swaps whole pictures in with `RenderingServer.texture_replace`, read by one other thread.
  - One run against the full game: 01 and 15 equal to the last bit. 07: 0.011 % of the dots differ, up to 109: a falling drop. 24: 0.07 %, up to 19, **not explained**. 05, 12, 17: up to 3, 5 and 11.
  - **In that run it did not use the pressed pictures** (a fault in the file head, since mended, not run again). So it says nothing about row 2.
  - Whole game, off against on: street 1,126 to 961 MB, corridor 1,134 to 1,070. Kitchen, upper hall and ward came out **15 to 22 MB higher**: the pictures jump from spot to spot faster than
    anything is let go. `settle()` was added for that, not run.
  - `late` (something in sight wearing a small copy) was 0, but only at spots jumped to. The walk at running speed with `--slow-disk=` is not written. Start times were not comparable (7.7 to 34.6 s, the PC was busy).
- `src/world/heavens_near.gd`, `tools/memory/split_light.gd`, `tests/x_near_light.*`, one line in `real_light.gd` and a function in `heavens_light.gd`. Switch `-- --near-light`. **Never run.** 16 places are a guess: sun
  and moon together could ask for 24. The test counts it.
- The last attempt stopped at `Identifier "HeavensNear" not declared`: run `--headless --import` once first. The tests (`tests.sh`) were not run with any of this.

## What the phone edition cuts, and how it comes back
| Cut | Won back by |
|---|---|
| 105 pictures with a `size_limit` | rows 1, 2, 3 and 7. Its pictures took 387 MB; pressed and by rooms, the full-size ones come to 262 MB on average with doors shut, 393 at worst, 448 at worst with every door open [C]. **Doors open is the open problem** |
| Packed meshes, no shadow meshes | keep both: rows 4 and 6 lose nothing that can be seen |
| 193 plainer meshes, 35 MB more memory | drop them, if ENGINE wins the speed back. Meshes by rooms (`mesh_clear`, `mesh_add_surface`) is the way to try [G] |
| 720 lines, 2x smoothing, shadow maps | ENGINE; row 10 pays for the memory |

## Package and start
- Godot stores `.ctex` unpacked in the APK [S, `export_plugin.cpp`], so the 229 MB of pictures there are not squeezed at all. zstd per level is possible from a script; its gain is not measured.
- Basis Universal 2.5 (Apache licence) packs ASTC of every block size, typically 2.25 bits a dot for 4x4, lossless at quality 100 [S]. **Needs an installation and an extension.**
- Play Asset Delivery can send ASTC or ETC2 by device and lifts the 200 MB limit [S]. Needs an app bundle.
- Small copies first, whole pictures by room, should shorten the start [G]. Shader hand-over (28 of 57.5 s) is what Godot 4.8 loads in parallel: 200 to 25 ms in its author's test on a PC [S].

## Godot 4.8 (stable since 10 December 2026) [S]
Texture streaming on the Mobile renderer (experimental), ASTC 6x6 and 8x8 at import, shader files read in parallel, the Swappy black screen on the emulator mended, a shader deadlock on Mobile mended.
Its streaming reacts to what was drawn, so a picture sharpens after it is seen, and shaders that map by place in the world need `STREAMING_LOD` written by hand: ours foresees by room. The other three are worth the change.

## Next steps, about a day each
1. Set `rendering/reflections/reflection_atlas/reflection_count=12`. Compare 64 with 64 and 64 with 12 by `x_stream_shots.tscn` and `compare.py`. A test that fails when a building has more than 12 probes. Join.
2. Import, run `press.gd`, compare the seven views and the flat (`32_`, `x_living_*`) with `--stream`. Leave raw what shows. Then change those `.import` files for good, which does without the streamer.
3. `split_light.gd`, then `x_near_light.tscn`: it must print 0 differ. Set `SLOTS` to what it counts.
4. Streamer: explain 24_, use `settle()`, write the running walk with a slow disk, `late` must stay 0. Tighter rooms for things whose box covers the building (`front_wall`, `ground`).
5. Join `pack_meshes.gd` and compare. Ask ENGINE about the shadow meshes.
6. ASTC 8x8 for colour maps that pass a limit on mean and largest error, shown on the PC through `press.gd --as=astc-shown`.
7. With the owner's yes: Godot 4.8 in a copy of its own.

**Needs the owner's yes:** Godot 4.8 (installation); an ASTC encoder or Basis Universal (installation); own engine build (row 10). **Only a real phone can tell:** true memory, when Android closes the game, disk speed, heat, start time.

## Tools (`tools/memory/`)
`census.tscn` and `census.py` weigh the running game; `rooms.py` what each spot needs; `errors.gd` and `errors.py` the format table; `corners.py` packing; `compare.py` two folders of pictures (equal dots, largest
difference, worst block, SSIM, FLIP written after the paper, not checked against NVIDIA's own). Their heads say how to run them.

## Sources (read 24 December 2026)
- Godot 4.8: [streaming](https://docs.godotengine.org/en/stable/tutorials/rendering/texture_streaming.html), [its pull request, merged 27 August 2026](https://github.com/godotengine/godot/pull/113429), [ASTC 6x6, 23 June 2026](https://github.com/godotengine/godot/pull/115003), [parallel shaders, 19 June 2026](https://github.com/godotengine/godot/pull/119123), [importer](https://docs.godotengine.org/en/stable/classes/class_resourceimportertexture.html), [changes](https://raw.githubusercontent.com/godotengine/godot/4.8-stable/CHANGELOG.md)
- Android: [features](https://vulkan.gpuinfo.org/listfeaturescore10.php?platform=android), [1.3 features](https://vulkan.gpuinfo.org/listfeaturescore13.php?platform=android), [extensions](https://vulkan.gpuinfo.org/listextensions.php?platform=android), [textures](https://developer.android.com/games/optimize/textures), [formats by device](https://developer.android.com/guide/playcore/asset-delivery/texture-compression), [size](https://developer.android.com/games/optimize/game-size)
- [Basis Universal](https://github.com/BinomialLLC/basis_universal), [astcenc advice](https://github.com/ARM-software/astc-encoder/blob/main/Docs/Encoding.md), [meshoptimizer 1.3](https://github.com/zeux/meshoptimizer), [NVIDIA NTC](https://github.com/NVIDIA-RTX/RTXNTC), [Neural Dynamic GI, 2026](https://arxiv.org/abs/2604.12625), [Moving Basis Decomposition, 2021](https://diglib.eg.org/handle/10.1111/cgf14346)
