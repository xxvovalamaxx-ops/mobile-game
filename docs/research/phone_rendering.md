# Phone rendering: the state of the art, and AFTERWARD (22 Dec 2026)

**Sure** = read in a primary source or measured here. **Fair** = one good source, or inference from one. **Weak** = second-hand or from memory.
No phone was used, so every speed effect below is a prediction.

## (a) Facts that decide things

**Godot 4.6 Mobile**
1. The 3D picture is stored in 10-bit integers, not floats, with little range above white. [source](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/servers/rendering/renderer_rd/forward_mobile/render_forward_mobile.cpp), [docs](https://docs.godotengine.org/en/4.6/engine_details/architecture/internal_rendering_architecture.html). Sure.
2. My arithmetic: one step is about 0.002 of linear light, so dark walls show bands. 4.6 added dithering for this on Mobile; it is off by default. [PR 109084](https://github.com/godotengine/godot/pull/109084). Sure of the switch, fair on how visible the bands are.
3. HDR 2D switches 3D to half floats: better darks, more bandwidth. [PR 109971](https://github.com/godotengine/godot/pull/109971). Sure.
4. AgX ignores `tonemap_white`; on Mobile its white is fixed at 2.0 unless HDR 2D is on. [docs](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/doc/classes/Environment.xml). Sure.
5. Phones get other shadow defaults than PCs: atlas 2048 (PC 4096) and hard, unfiltered edges (PC "Soft Low"). `--rendering-method mobile` on this PC still uses the PC values. Measured. Sure.
6. Scaling, glow, screen-space AA or any screen/depth read stops the final pass staying in tile memory. Same source as 1. Sure.
7. Upscaling on Mobile is bilinear only; FSR is Forward+ only. [docs](https://docs.godotengine.org/en/4.6/tutorials/3d/resolution_scaling.html). Sure.
8. Limits: 8 omni, 8 spot and 8 probes per mesh; no SSAO, SSR, TAA, volumetric fog or subsurface scattering. Decals, MSAA, SMAA and projectors work. [docs](https://docs.godotengine.org/en/4.6/tutorials/rendering/renderers.html). Sure.
9. There is no depth prepass, so overdraw is fully shaded, and occlusion culling helps Mobile most, indoors above all. [docs](https://docs.godotengine.org/en/4.6/tutorials/3d/occlusion_culling.html). Its module builds for arm64. [source](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/modules/raycast/config.py). Sure.
10. Half precision is already used where the GPU supports it, since 4.5. [release](https://godotengine.org/releases/4.5/). Sure.
11. Ubershaders and precompiling remove most stutter. The shader baker is an export option, and features first seen mid-game still hitch. [docs](https://docs.godotengine.org/en/4.6/tutorials/performance/pipeline_compilations.html). Sure.
12. Ordinary textures become ETC2 on Android unless `high_quality` is on, then ASTC. [source](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/editor/import/resource_importer_texture.cpp). Sure.
13. ASTC HDR: 90% of Android entries in the Vulkan 1.3 database support it (submissions, not market share). [gpuinfo](https://vulkan.gpuinfo.org/listfeaturescore13.php?platform=android). Without it Godot unpacks to half floats, 8 times the memory. [source](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/servers/rendering/renderer_rd/storage_rd/texture_storage.cpp). Sure. Split by GPU family: not found.
14. Texture streaming (experimental) and ASTC 6x6 arrive only in Godot 4.8. [release](https://godotengine.org/releases/4.8/). Sure.

**Phones**

15. Frame pacing (Swappy) is on by default and follows `max_fps`; with 0 it aims at the screen's refresh rate. [docs](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/doc/classes/ProjectSettings.xml). Sure.
16. Thermal headroom 1.0 means severe throttling; act from 0.85; ask at most every 10 s; Android 11+. [Google](https://developer.android.com/games/optimize/adpf/thermal). Sure.
17. Texture filtering can take up to half of GPU energy; anisotropy above 2x is very costly. [Google/Arm](https://developer.android.com/games/optimize/textures). Sure.
18. Epic's advice, quoted by Google: at most five textures per material. [Google](https://developer.android.com/games/optimize/materials). Sure.
19. Triangles under about 10 pixels are waste. [Arm guide 102695](https://documentation-service.arm.com/static/615efb57e4f35d2484679d98). Sure.
20. `discard` stops a draw from helping Adreno's early depth rejection. [Mesa](https://docs.mesa3d.org/drivers/freedreno/hw/lrz.html). PowerVR says avoid it. [Imagination](https://docs.imgtec.com/starter-guides/powervr-architecture/html/topics/rules/do-not-use-discard.html). Fair (search extracts).
21. Cycles per pixel = cores x clock / (fps x pixels). [Arm](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/gpu-processing-budget-approach-to-game-development). For 2 cores at 1.05 GHz (my mid-range guess) held at 60%: 25 cycles at our 0.8 scale on 2400x1080, 36 at 1600x720. Formula sure, phone weak.
22. Google's demo draws 210,000 triangles at 30 fps. [Google](https://developer.android.com/games/optimize/geometry). Fair. Genshin's 500,000 to 850,000 is second-hand. Weak.
23. Play: base 500 MB, asset pack 1.5 GB, install-time total 4 GB, mobile-data warning above 200 MB. [Play](https://support.google.com/googleplay/android-developer/answer/9859372?hl=en). New apps must be AAB. [docs](https://docs.godotengine.org/en/4.6/tutorials/export/exporting_for_android.html). Sure.
24. Play counts a session as slow when over 25% of frames miss 50 ms; a second measure uses 34 ms. [Google](https://developer.android.com/games/optimize/vitals/slow-session). Sure.

**How the best get there**

25. Resident Evil 4 on iPhone 15 Pro: about 360p upscaled to 720p, locked 30 fps, cube-map reflections, few objects casting shadows, about 13 GB. [GSMArena](https://www.gsmarena.com/resident_evil_4_for_iphone_review-news-61067.php). Fair. Death Stranding also targets 30 and thins textures, foliage and detail distance. [GSMArena](https://m.gsmarena.com/death_stranding_directors_cut_for_iphone_review-news-61645.php). Fair.
26. Rare runs core tests before every check-in, longer ones on a schedule. [GDC 2019](https://gdcvault.com/play/1026366/Automated-Testing-of-Gameplay-Features). Fair. Unreal and Unity both ship screenshot comparison against approved pictures, with tolerances. [Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/screenshot-comparison-tool-in-unreal-engine), [Unity](https://docs.unity3d.com/Packages/com.unity.testframework.graphics@8.9/manual/index.html). Sure.

**Tools:** Mali Offline Compiler gives cycles per shader with no phone ([Arm](https://learn.arm.com/learning-paths/smartphones-and-mobile/ams/malioc)); it ignores cache misses and assumes the cheapest filtering. Adreno's offline compiler gives instruction and register counts ([Qualcomm](https://www.qualcomm.com/developer/blog/2025/08/optimize-performance-and-graphics-for-adreno-gpu-low-power-gaming)). Android Performance Analyzer (beta, built on Perfetto, runs on Windows) shows GPU counters and power, but needs a phone ([Google](https://developer.android.com/blog/posts/introducing-android-performance-analyzer-the-next-evolution-in-profiling-for-android)). Performance Tuner reports frame times from real players through Play; I found nothing on using it with Godot.

## (b) Where AFTERWARD stands

| Topic | Now | The best | Gap or risk |
|---|---|---|---|
| Darkness | Debanding unset (`project.godot`) | Dithered or half float | Bands in a dark game |
| Torch shadow | `player.gd:117-120`, engine defaults | Filtered, own large map | Phone: hard edges, probably 512 px; our renders flatter it |
| Frame cap | None anywhere | Locked 30 | Runs at up to the screen's rate: heat |
| Resolution | Fixed 0.8 (`game.gd:48`) | Set by pixel count | 1.66 MP on a 1080p phone |
| Baked light | Three 2048 maps, uncompressed (`baked_light.gd:14-16`) | Compressed | 64 MB on the GPU |
| Final grade | Full-screen read (`lens.gdshader:7`) | One combined pass | Extra full-resolution copy |
| Wall shader | 13 reads before lights (`wall.gdshader:48-157`) | About 5 | Main fragment risk |
| Leaves | Flat quads with `discard` (`leaf.gdshader:49`), no shadows (`building.gd:1880`) | Cut-out meshes near, cards far | Paper look, jagged edges, leaves seem to float |
| Detail levels | `hero.gd:113` drops them when it bakes a room (none baked yet) | Automatic | Dense rooms at full cost from afar |
| Culling | Room lists (`building.gd:39`) | Rooms plus occluders | Comment at line 37 is wrong: phones do have occlusion culling |
| Load | 60-350 draws, 25-220k triangles; worst 530 and 430k (DESIGN.md) | About 200-300k | Lobby and yard too heavy |
| Size | 84 MB of assets | Under 200 MB | Fine |
| Tests | `shots.gd` prints counts, judges nothing | Fails on change | Regressions go unseen |

## (c) Do next (best effect per effort first)

1. **Stop the banding.** `project.godot`: `anti_aliasing/quality/use_debanding=true`. Test: darkest corridor shot before and after, contrast raised 4 times.
2. **Make PC and phone shadows the same.** `project.godot`, under `lights_and_shadows/positional_shadow/`: `atlas_size=2048`, `atlas_quadrant_0_subdiv=1` (gives the torch 1024 px), `soft_shadow_filter_quality=2` and `.mobile=2`; drop to 1 if a phone needs it. Test: torch shots; `get_setting_with_override` prints equal values.
3. **Cap at 30.** `project.godot`: `run/max_fps.mobile=30`. Try `swappy_mode=0` against the default 2 on the phone. Test here: run with `--max-fps 30`, check controls and camera feel.
4. **Shrink the baked light, 64 to 24 MB.** Pack step in `tools/bake`, `baked_light.gd`, `shell_light.gdshaderinc`: daylight as RGB9E5 (16 MB; measured error 0.07%), door light into `lean`'s unused alpha, then `lean` and `age` as ASTC 4x4 (4 MB each). ASTC HDR would make daylight 4 MB, but I measured 5% mean error, worst in single texels above 100%: look before using. Test: re-render all shots and compare.
5. **Resolution by pixels.** `game.gd:48`: `clampf(720.0 / short_side, 0.5, 1.0)`. Test: 1600x720 shots scaled up to 2400x1080.
6. **Real leaves near the player.** `leaf.gdshader`, `_flush_leaves` in `building.gd`: within about 3 m, 6-10 triangle bent outlines with no `discard`, casting torch shadows; beyond, cards with `alpha_to_coverage`. For light through the leaf, a small `light()` that adds about 0.3 of the light from behind (our note says BACKLIGHT fails; I did not check). Test: ivy close-up against its picture; triangle count.
7. **Give hero meshes detail levels.** `hero.gd:113`: build with `ImporterMesh`, then `generate_lods(25, 60, [])`. Measured here on a test mesh: our way 0 levels, this way 5. Test: `shots.tscn -- --count`.
8. **Put the wall shader on a diet.** `wall.gdshader`: pack normal XY, roughness and AO into one texture per scan; move the largest noise to vertices or the bake; read moss only where it grows (`textureGrad`). Aim for 8 reads, then the floor. Test: same shots; cycles from Mali Offline Compiler once the owner allows installing it.
9. **Gate the pictures.** `tests/shots.gd`: compare with approved PNGs (start at mean difference 2%), fail above 300k triangles or 300 draws. Both limits are my proposal. Test: break something on purpose.
10. **One final pass.** `main.gd`, `lens.gdshader`: render 3D into a 720p SubViewport and draw it once through the lens shader, which upscales, sharpens, grades and adds grain. Test: side by side; touch input still lands.
11. **Heat governor.** New script: read `getThermalHeadroom(10)` through `JavaClassWrapper` every 10 s; above 0.85 lower scale to 0.6, above 0.95 also turn off glow and `_spill`. Test here with fake readings.
12. **Export for real.** `export_presets.cfg`: shader baker on, Gradle build and AAB for Play. Show torch, water, creature and glow for one frame behind the intro. Test: export, then watch pipeline monitors for "Surface" spikes in play.

**Leave alone:** real parallax, bent normals, HDR 2D and Godot 4.8, until a phone has run the corridor. Specular occlusion is already on by default.

## Not verified
- Anything on a phone: speed, heat, memory.
- Developer figures for Genshin, Star Rail, Call of Duty Mobile and Alien: Isolation. I found no usable budgets.
- Arm's own triangle, overdraw and MSAA figures (its guide would not load), and which phones match my GPU guess.
- Topic 3 (wetness, relief, beams, detail normals) got little source reading; my advice there is general craft knowledge. So is anything on vertical slices and playtests: no source read.
- That Mali Offline Compiler runs on Windows (I believe so), and that AAB needs Gradle in 4.6 (from memory).
