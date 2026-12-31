# The corridor, to the atom

The owner: "fully build the first reference, no matter how much time, to the level of the ATOM, cinema grade". One room, one picture:
`targets/corridor.png` (close-ups: `corridor_left_wall`, `_right_wall`, `_ceiling_ivy`, `_far_end`, `_floor`, `_door_casing`). Read the ones for your part at full size
and keep going back to them. It is a picture to look at: nothing is traced or textured from it. Its fungus-headed figure is not ours. The mouse cursor in it is an accident.
BRIEF.md (rules, tools, queue, commits) still applies, except: here you DO replace walls, floors and ceilings, and quality beats count. Budget about 130 tool calls.

## How it fits together
- The corridor: x 0.1..15.9, z 5.6..7.9, y 0..3.0 (Godot metres, Y up). **We judge from view 07_**: eye at (1.2, 1.65, 6.8) looking +X, FOV 72. Left of frame is the north wall
  (z 5.6), right is the south wall (z 7.9). Also judge 08_, 24_ and two close-ups of your own at 0.6 m by torchlight.
- Openings. North wall: x 2.4..3.6 h 2.1 (exam room), 6.2..9.8 h 2.6 (stairs), 12.5..13.6 h 2.1 (store). South wall: x 2.5..4.5 h 2.4 (lobby), 11.0..12.1 h 2.1 (kitchen).
  Pillars at x 1.6, 5.6, 10.4, 14.15 (0.28 wide, 0.10 proud, on both walls), beams across at the same x from y 2.7 to 3.0.
- You model in Blender by script (`tools/models/corridor_<part>.py`) in GODOT coordinates converted on export (glTF does Y-up: Blender (x, -z, y)), at true position and size, and export
  `assets/models/own/corridor/<part>.glb`. `src/world/hero_<part>.gd` (new, yours) has `static func build(b: Building)`, which calls `Hero.place(b, "corridor", "<part>", mats, &"corridor", replaces)`
  (read `src/world/hero.gd`), and one line in `_build_corridor()` calls it. `replaces` is `[&"wall"]`, `[&"floor"]` or `[&"ceiling"]` for the part that stands in for the flat faces, empty for the rest.
- A part that replaces flat faces must cover ALL of that kind in the corridor, stay within 3 cm in front of and 12 cm behind the flat face, and be mostly a height field (its lightmap UV is its position pressed
  onto the flat face). Collisions, sound and navigation stay with the old boxes, so nothing walkable may rise more than 2 cm.
- Shaders: write your own `src/shaders/hero_<part>.gdshader`, include `hero_light.gdshaderinc` and set `IRRADIANCE = hero_light(UV2, wpos, n, bumped)` with world-space normals; `hero_age(UV2)` gives water, plaster lost,
  growth and dust once baked. Until the lead bakes, UV2 is empty and it falls back to the light in the air: that is expected, judge form and material by torchlight.
- Real brightness, please. Linear albedo: old white paint 0.45, sage paint 0.22 to 0.3, plaster 0.35 to 0.5, concrete 0.25, wet concrete 0.1, dead leaves 0.08 to 0.15, ivy 0.05 to 0.09, bare wood 0.15 to 0.25, rust 0.06 to 0.1. Roughness: dry
  plaster 0.9, old oil paint 0.45 to 0.6, wet tile 0.05 to 0.2. The colour of the whole is desaturated olive, stone grey and leaf brown.
- Scans from Poly Haven at 2k where the eye goes, blended by your masks, never one tiling texture alone. Break every repeat.
- Budget for the finished corridor from 07_: 350k triangles, 260 draws, 120 MB of textures in all. Give each part LODs or far versions.

## Parts
**WALLS** (`walls`, replaces wall): both long walls, both ends' surrounds, pillar faces. Three real layers with thickness: a paint skin (sage grey-green above, a darker band to 1.25 m, both bleached), 2 to 3 mm, cracked into plates whose edges
curl off the wall by up to 2 cm; plaster, 12 to 15 mm, with crumbled broken edges; rough concrete and brick behind. Big torn shapes like continents, not speckle: study the left-wall close-up. Vertical water runs, moss in soft
cushions where it stays damp (low down, by the pillars, under the ivy), hairline cracks that run from the corners of the doors. Beside the near left door a deep gouge with bent rusted rebar. Skirting boards, some lifted off. The torch raking along
these walls is the shot: silhouettes and shadows must come from geometry down to about 3 mm, and only below that from normal maps.
**FLOOR** (`floor`, replaces floor; `debris`, replaces nothing): square stone tiles about 0.30 m, laid straight, each its own piece with worn rounded edges, slight tilt and height, many cracked into real fragments with gaps, a few slid or missing over screed and
soil. Water lies in the low ones (src/shaders/floor.gdshader has our puddle, ripple and mirror code: keep `floors[&"corridor"]` working for `ripple_at`, drips and footprints, or port them). Stone thresholds in the doorways. Debris: banks of dead leaves
against both walls with real curl and layers (not flat cards near the camera), soil under them, thin branching roots and twigs reaching a third of the way across from both sides at x 4 to 6, plaster crumbs and paint flakes under where the
walls have shed, ferns and small weeds rooted in the banks. The middle third stays mostly clear and wet, with glints.
**CEILING** (`ceiling`, replaces ceiling; `services`, replaces nothing): plaster in large sagging sheets with cracks and stains, a torn hole about 0.9 x 0.6 m left of centre just before the first beam you look through, with broken laths, joists above, dust and roots hanging out; a second, smaller hole
beyond the beam where cold daylight comes through and catches its edge. Beams with chipped corners and exposed rebar. Twin-tube fluorescent fittings (one straight overhead near the camera, one hanging by a wire further on). A fat rusted pipe with collars and brackets along the top of the south wall, thinner
conduits and a sagging cable. The far end wall (x 15.9): replace what you see of its boarded window with a tall broken doorway, 1.1 m wide and 2.2 high, plaster and brick torn round it, cold blue-grey haze behind, blocked at knee height by rubble. Keep the window node itself (the bake needs it); cover it.
**DOORS** (`doors`, replaces nothing): the casings of all five openings, both faces, as real joinery: 0.16 m wide boards with a moulded inner edge, mitred heads, 2 cm proud of a rebated frame, white paint flaked down to grey wood in long slivers, swollen feet, one head hanging
loose, screws and hinge plates; thresholds belong to FLOOR. In the exam-room opening (near left) an old panelled door standing open inwards at about 75 degrees, blue-grey, hinges showing, just as in the picture; a second one, off its top hinge, in the stairs opening. Turn off the old `_frame_x` casings for the corridor. Working doors (kitchen, store) keep
their Draggable: a new four-panel leaf for them already exists in the merged build; match its paint to yours.
**IVY** (`ivy`, replaces nothing): real ivy instead of our heart-shaped cards. Model 4 or 5 lobed ivy leaves (Hedera), 3 to 8 cm, slightly folded, with a petiole; bake albedo, normal and a thickness map from procedural nodes. Grow it by simulation: runners start where there is light and
water, climb, cling, branch, fork round door heads, and pile over the beam, then hang under gravity in tapering garlands 0.3 to 1.4 m long that end in small young leaves; leaves lie over each other like shingles, tips down, facing the light. Dense masses in the upper corners and on both sides of the first beam, thinning to single strands; bare
woody stems and dead twigs among them; none in the middle of the walls. Two versions of each leaf: near (about 20 triangles) and far (2). MultiMesh per 2 m of corridor. Gentle sway from the wind in `Mats.set_wind`, and a cheap light-through-the-leaf term for the torch and the daylight (NOT the BACKLIGHT output). Remove the old `_ivy`, `_drape` and `_strand` calls in `_build_corridor`.

The lead does the light, haze, camera and assembly, then a critic compares the whole with the picture and each part goes back until it holds.
