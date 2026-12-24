# Speed at full quality (ENGINE, 24 December 2026)

Work stopped here for lack of allowance. This file is enough to go on from.

**K** = known from a source, **M** = measured here, **G** = guessed. Nothing was measured on a real phone.
**No change here is proven yet. Nothing is switched on, and nothing is hooked into the game.**

## The target
The judge: this PC's small graphics chip (`--gpu-index 1`), full game, 2532 x 1170, MSAA 4x.

| | UL Wild Life Extreme | kept when warm | against the small chip, warm | 33 ms there is here |
|---|---|---|---|---|
| iPhone 12 | 2,130 | 74 % | about 1.1 x | **about 37 ms** |
| Galaxy S21 (Exynos 2100) | about 1,800 | 64 % | about 0.8 x | **about 27 ms** (at 2400 x 1080) |
| the small chip | 1,404 | | 1 | |

K: [UL, iPhone 12](https://benchmarks.ul.com/hardware/phone/Apple+iPhone+12+review); [UL, S21](https://benchmarks.ul.com/hardware/phone/Samsung+Galaxy+S21+5G+(Exynos+2100)+review) (read only in a search extract). The 1,404
is NanoReview's, also from an extract (the page refuses robots). One test is not our game: G, plus or minus a third. The small chip has no tiles, so
MSAA, blending and hidden surfaces cost it more than a phone.

## Where the time goes (M)

Small chip, one run, ms gained when a part is taken away. **Noise is large:** other jobs share its memory, and the unchanged picture came out 11.6 ms
(lobby) and 2.2 ms (corridor) quicker at the end. Several lamp and fog lines came out *slower* without the thing; those are noise or shaders still being built, and are left out.

| | lobby | corridor |
|---|---|---|
| whole frame | 138.0 | 150.5 |
| shadow maps (the torch's) | 0.7 | 1.6 |
| after the picture (tone, glow, lens) | 5.6 | 5.2 |
| all surfaces plain black | -117 | -125 |
| surfaces without lamps and light (`unlit`) | -46 | -35 |
| no torch shadow at all | -17 | -17 |
| things with holes left out | -26 | -17 |
| see-through things left out | -15 | -3 |
| MSAA 2x / off | -39 / -45 | -12 / -29 |
| half as wide and high | -90 | -91 |

So: **pixels, not triangles; and of the pixels, the surface shaders more than the lamps.** `hero_walls.gdshader` has 41 texture reads written in it, with branches; how many run per pixel was not measured.

RTX 5070, 1600x900: shadow maps 0.02 to 0.05 ms of 1.6 to 3.9 ms. Triangles, picture / torch shadow: street 297k / 0, lobby 458k / 32k, corridor 782k / 232k,
kitchen 223k / 27k, upper hall 651k / 74k, creature 778k / 203k. The torch's map is redrawn in 90 of 90 frames, also standing still.
**A still shadow map for the torch is not worth building. The sun (`--extras=heavens`) was NOT measured:** it draws two maps every frame.

## Ranking

| # | Technique | Gain | How sure | Work, needs | Risk | Wins back |
|---|---|---|---|---|---|---|
| 1 | **One picture out of many smaller ones** (temporal, 2/3 as wide and high) | M: lobby 138 -> 52, corridor 150 -> 61 ms | speed likely; **quality not there** | days; script only (prototype) | ghosts, soft detail | 720 lines, MSAA |
| 2 | **Draw order:** near first, holes last | M, first version: small chip 138 -> 98, 150 -> 119; RTX picture pass -5.5 / -15 / -18 / -9 / -14 / -26 % (01, 05, 07, 12, 15, 24) | here yes; **iPhone 12 much less**, see below | a day; script only | two faces in one plane could swap | helps all |
| 3 | **Cheaper surface shaders**, same result: maps packed together, reads only where they count | G: large, black is -117 ms | certain that the cost is there | a day a shader; script | compression changes the maps slightly | anisotropy, textures |
| 4 | **Lamps:** four on every surface, two without a highlight that still work one out; the torch's soft edge | M: about 17 ms for the torch's shadow | medium | own `light()` or engine build | light changes | shadow map size |
| 5 | **False `discard`:** `model` and `kit` can cut holes, most of what wears them has none | M: 0 % on the RTX. K: matters on phones | needs a phone | hours; script (prototype) | none known | meshes |
| 6 | Shading rate by content | M, worked out from pictures: at an error nobody should see (2 %) only 1 to 8 % less shading; at 5 %, 29 to 57 % less, but SSIM falls to 0.945 to 0.980 | low | days; script | visible | |
| 7 | Still shadow map for the sun | not measured | | own engine build (G: no way in from script) | | shadow maps |
| 8 | Clusters and visibility buffer | K: 3 ms on a high-end phone, 20 ms on one five years old | not for our phones | months, own engine | | meshes |

**Why 2 is worth less on an iPhone (K):** Apple's chips sort out hidden solid surfaces themselves, in any order. What they ask for is "opaque, then feedback, and finally translucent",
feedback being shaders with `discard` ([Apple, WWDC 2020](https://developer.apple.com/videos/play/wwdc2020/10632/)). So "holes last" and number 5 count there, "near first" does not. Part of the gain on the small chip only brings it nearer to an iPhone.
The S21's Mali wants near first and has no order-free method; that begins with Mali-G725 ([Arm, Best Practices 3.4](https://documentation-service.arm.com/static/67a62b17091bfc3e0a947695)).
Adreno builds a coarse depth first, in any order, but shaders with `discard` add nothing to it ([Mesa](https://docs.mesa3d.org/drivers/freedreno/hw/lrz.html), [Qualcomm](https://docs.qualcomm.com/bundle/publicresource/80-78185-2/topics/mobile_best_practices.md)).
Godot sorts by priority, shader, material, mesh, and by distance last: 4.6.3 and master, `render_forward_mobile.h`.

### The six cuts of the phone edition
- **720 lines, MSAA:** number 1, helped by 2 and 3. **Anisotropy, textures:** 3 makes room; package and memory are STREAM's. **Shadow map size:** its drawing is cheap (M), so the full size can probably stay (G).
- **193 plainer meshes:** triangles are not the bound here (M), so try them at full detail first; a phone's vertex cost is unknown. **Leaves:** holes cost 17 to 26 ms here; draw them last, fit their cards closer.

## State of each prototype
All off by default. **`src/world/main.gd` was not touched**: nobody creates them outside the test scenes.

**Draw order** `src/world/draw_order.gd` (`--order`). The numbers are from the first version (commit bec8117). It was then rewritten (hand, creature, late arrivals, respect for what the
room culling hides, a finer scale). **The rewrite has never run, and no picture comparison was ever made**, for either version: my run hung before it began. Next:
1. `godot --headless --import`, then `x_same.tscn` (below); every view must say "the same, every pixel", also with `--extras=heavens` and at night. If a spot differs, look for two faces in one plane.
2. `x_parts.tscn -- --pair=order` in all eight places; look at "the last sorting took" for the processor's cost. Try `walls0`, `walls3`, `walls6`; `ideal` shows the most any order can win.
3. Hook in `main.gd` after the player is made: `if DrawOrder.wanted(): add_child(DrawOrder.new(self))`. Then all tests.

**False discard** `src/world/whole.gd` (`--whole`). Never run. (An earlier form inside the draw order gave 0 % on the RTX.) It must start after `ShadeBody.gather`, or more things join the shadow lumps and shadows change. Compare with `--switch=whole`.

**Fine picture** `src/world/fine_picture.gd`, `src/shaders/fine_picture.gdshader`, `depth_out.gd`, `compute/depth_out.glsl` (`--fine`). Runs. **Today it fails the owner's rule.** Against the truth (4 x the dots, 16 times over), standing still, lens off, 1600x900:

| | SSIM lobby | SSIM corridor | FLIP lobby | FLIP corridor |
|---|---|---|---|---|
| full game | **0.939** | **0.948** | **0.046** | **0.031** |
| 2/3, textures 0.7 finer | 0.911 | 0.918 | 0.056 | 0.042 |
| 1/2, textures 0.3 finer | 0.937 | 0.949 | 0.051 | 0.037 |
| phone edition (2/3, MSAA 2x; first run) | 0.911 | 0.911 | 0.057 | 0.043 |

- That 1/2 beats 2/3 makes no sense and points to a fault. Suspects: the small picture drawn after the one that uses it; a window that reported 2000 x 1125 while the pictures were 1600 x 900 (`_fit` was changed for that); a bell too wide.
  The bell and the way it counts what it knows were rewritten since, **not run**.
- The first run had black lines along thin edges. The cause I suspect (overshoot in `recall`) was changed; the pictures of the second run were not looked at.
- The truth itself shows the glass cupboard at the back of the lobby darker than every other picture does; not explained, and it spoils that spot for all of them.
- **Never tested moving.** Only the camera's movement is known to it, so ivy, the door, the creature and rain are the hard cases. Then: wire, cobwebs, the torch's edge, the first frame after a turn (`--moving` turns 1.2 degrees a frame).
- K: Arm advises this kind of technique for phones from late 2022 on ([Vulkanised 2025](https://vulkan.org/user/pages/09.events/vulkanised-2025/T24-Sergio-Alapont-Arm-ArmASR.pdf)); ours are from 2020 and 2021. Qualcomm's own takes 0.9 to 1.1 ms on a Snapdragon 8 Gen 3
  ([SGSR 2](https://github.com/SnapdragonGameStudios/snapdragon-gsr/tree/main/sgsr/v2), BSD-3; ours is written anew). Godot's Mobile renderer has no temporal smoothing of its own ([PR 119587](https://github.com/godotengine/godot/pull/119587)).

## Tools
Through `heavy.sh`; run `--headless --import` after adding any `class_name`, or the scenes do not load.
- `tests/x_parts.tscn` (`--gpu-index 1 --gpu-profile`, 640x360): `--places=lobby,corridor --parts=order,unlit,msaa0` | `--pair=order` | `--shaders [--ordered]` for the cost of each shader. **`--pair` and `--shaders` have never run.** Without `--gpu-profile` there are no times per stage.
- `tests/x_speed.tscn`: the same views on the big card, `--what=still,turn --pair=order`.
- `tests/x_same.tscn -- --skip-intro --switch=order --out=DIR`, then `python tools/speed/same.py DIR off on again`: the world stands still, off / on / off.
- `tests/x_truth.tscn -- --skip-intro --out=DIR --shares=0.6667:0.3`, then `same.py DIR truth full`. `same.py` computes SSIM and FLIP itself; its FLIP was not checked against the original.

## Plan, a day each
1. Draw order: prove, measure, join. False discard with it.
2. The sun: `x_parts` with `--extras=heavens --parts=nosun`. Only now decide on number 7.
3. `--shaders` in all eight places; take the dearest shader (likely `hero_walls`) and pack its maps. 4. The next two shaders.
5. Fine picture: find the fault standing still; it must come nearer to the truth than the full game does. 6. Moving. If anybody can tell, it stays out.
7. Lamps and the torch's soft edge. 8. A real iPhone 12 and S21.

## Only a real phone can tell
Heat and speed after ten minutes; what MSAA, `discard` and draw order cost on tiles; the cost of vertices; memory bandwidth.

## Needs the owner's yes
An own engine build (sorting by distance in the engine, a still sun shadow, cheaper lamps); installing Arm's or Qualcomm's shader compilers and profilers.

## Also read
[Godot 4.7](https://godotengine.org/releases/4.7/), [4.8](https://godotengine.org/releases/4.8/): texture streaming and ASTC 6x6 in 4.8; I found nothing on draw order, still shadows or temporal upscaling for Mobile (search and notes, not every pull request).
[Arm on Godot, 2025](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/optimizing-3d-scenes-in-godot-on-arm-gpus): needless storing of MSAA, mended in PR 98670.
[Arm on shading rate, 2024](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/variable-rate-shading): 12 % fewer cycles in their scene; [Godot 4.6](https://docs.godotengine.org/en/4.6/tutorials/3d/variable_rate_shading.html) lists no Apple chip for it.
[Tencent, SIGGRAPH 2024](https://advances.realtimerendering.com/s2024/index.html): number 8. [Insomniac, SIGGRAPH 2012](https://advances.realtimerendering.com/s2012/insomniac/Acton-CSM_Scrolling(Siggraph2012).pdf): scrolling shadow maps (search extract only).
Not researched for lack of time: impostors, half precision by hand, probes, multi-draw and bindless, Imagination's guide, frame pacing beyond `docs/research/phone_rendering.md`.
