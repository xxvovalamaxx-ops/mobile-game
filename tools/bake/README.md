# Baking the daylight

**Unfinished.** The game still runs on its live lamps. It switches to baked light by itself once
`assets/baked/clinic_light.res` exists and matches the current walls and windows.

The idea: a path tracer works out the daylight and its bounces once. The phone then looks it up
instead of running about ten live lamps. Walls, floors and ceilings read a lightmap. Everything
else, moving or not, reads a grid of light samples through the building's air.

## Working
1. `export_scene.gd` writes the building out (about 10 seconds). Use an empty folder outside the project:
   ```bash
   godot --headless res://tools/bake/export_scene.tscn -- --out=DIR
   ```
2. `bake.py` traces it with Blender's Cycles. It needs Python 3.13 and `pip install bpy`. At 8 samples
   the `day` layer took 11 seconds on 4 processor cores; `door` has not been run yet.
   ```bash
   python tools/bake/bake.py DIR --layer day --samples 256
   ```
   ```bash
   python tools/bake/bake.py DIR --layer door --samples 256
   ```
   Each run leaves `shell_<layer>.npy` (1024 x 1024 x RGB, first row = v 0) and `air_<layer>.npy`
   (1024 x 512 x RGB, one texel per open grid cell and direction, in the order `build_air` lists them:
   cells by z, then y, then x; directions +x -x +y -y +z -z).
3. The game side: `src/world/baked_light.gd` (the resource), `Building._dress_shell()` (joins only the
   visible faces, with UV2) and `src/shaders/baked.gdshaderinc` / `shell_light.gdshaderinc`.
   None of it has been seen with real baked data yet.

## Still to do
1. A pack step that turns the four `.npy` files into `assets/baked/clinic_light.res`:
   - `atlas`: RGBA half float, RGB = day, A = brightness of door. Denoise it, and spread each chart
     about 2 texels into its padding.
   - `air`: a 3D texture of `cells.x` by `cells.y` by `cells.z * 6`, RGBA half float, six slabs in the
     direction order above. Fill cells inside walls from the open neighbour on the side each
     direction faces, so light does not leak through walls.
   - `lean`: where the light comes from at each lightmap texel, as `0.5 + 0.5 * v`, worked out from the
     difference between opposite directions in the grid.
   - `charts`, `zones`, `layout` and the grid's origin, size and cells, from `shell.f32` and `scene.json`.
2. Look at every room and tune `DAY_GAIN`, `DOOR_GAIN` and `LEAST_LIGHT` in `building.gd` and the light
   levels in `light_day()`. The lobby pool and the slats of light on the ward floor must survive.
3. Moving things lose their daylight shadow once the lamps are gone. The creature needs at least a
   soft dark patch under its feet.
4. Add a check that the bake matches the layout, so moving a wall cannot silently bring the lamps back.

## The torch's cells (extra `travels`)
`python tools/bake/torch_cells.py SCENE_DIR` and `godot --headless -s tools/bake/build_torch_cells.gd -- --in=SCENE_DIR` make `assets/baked/torch_cells.res`
from the same exported scene as the other light: again after any wall, window or big piece of furniture moves. 5 seconds.
How the light goes on (`src/world/torch_air.gd`, `src/shaders/compute/torch_air.glsl`) was fitted against 700,000 traced photons in four rooms, seven bounces: the first bounce goes
straight from 30 lit spots to every cell, the rest from cell to cell with 0.7 kept straight on. It keeps 92 % of the light and is 0.4 to 1.1 stops off where it is bright.
