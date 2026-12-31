# Fourth wave (22 December, evening): AS IS. This wins over everything written earlier

**The owner's rule for the whole world, today:** "it is literally like you took a random building from a real-life apocalyptic world, as is, and put it into a game. This is the reference for the whole world."
And: "it needs to be much more photorealistic, go all in."

So nobody designs a level here. Somebody **scanned a real ruin** and you are cleaning up the scan. Before you make anything, ask what a scan of the real place would hold there, and why. That means:
1. **Nothing was placed.** Things lie where they fell, slid, floated, were dropped, were dragged by roots or blown by the wind over fifty years. No even spacing, no object square to the wall unless it was screwed there, nothing "decorating" a corner.
2. **No clean surface, no plain surface, no surface with one material.** Every wall, floor and ceiling is sculpted (lost plaster, plates of paint with an edge you can see, laths, brick, cracks that go through), like the corridor and the kitchen. A flat box with a scan on it is a placeholder and goes.
3. **One history.** Water came in at a place, ran down a line, pooled, rotted, froze, burst, grew moss, then roots, then ivy. The whole room tells that, from its roof to its floor.
4. **Real sizes, real construction.** A 1960s district clinic: known brick, lath, screed, tile, door and window sizes. If you do not know how the thing is built, look it up, then build it the way it was built, and then break it the way it breaks.
5. **Colour from the pictures.** Grey stone, a little olive, brown rot, rust. Nothing saturated. Leaves are dark and dull (albedo 0.03 to 0.10), never lime.
6. **Every object could stand alone** (`OBJECTS.md`, all seven points).
7. **Clutter has a long tail:** for each big thing, ten hand-sized, a hundred finger-sized (crumbs, chips, leaves, dust, nails, twigs), thick at the foot of things and thin in the middle where air and water moved. Cheap: MultiMesh.

**What is good already, use it, do not make it again:** the corridor and the kitchen are the level to reach or pass. Reuse their recipes and scripts:
walls `tools/models/corridor_walls.py`, `kitchen_shell.py`, `kitchen_tiles.py`; ivy `corridor_ivy.py` + `src/world/hero_ivy.gd` + `kitchen_ivy.gd`; floor and heaps of leaves `corridor_floor.py`, `hero_floor.gd`; ceiling `corridor_ceiling.py`; roots `hero_roots.gd`; doors and casings `hero_doors.gd`; the way in is `src/world/hero.gd`.
The lit look comes from `hero_light.gdshaderinc`: use the hero shaders, do not write new lighting.

**Rules that changed:** you MAY replace the flat wall, floor and ceiling faces of your own room with sculpted ones through `hero.gd` (as the corridor and the kitchen did). Keep the walkable shape, the openings and the collision boxes. You still never run the bake and never commit `assets/baked`; without a bake your room's flat walls may vanish or the
"more than eight spotlights" check may fail: that one failure is allowed, nothing else is.
Merge `claude/laughing-heisenberg-b460i4` (the lead's branch, a local branch, nothing to fetch) into yours before you start and again before you finish.

**Queue and money:** eight of you share the PC and one allowance. Think in Blender, look at the game's own view only when a step is worth judging. Join up to six views in one `shots.sh` run. Commit at every milestone: you can be stopped at any minute, and what is not committed is lost time. About 130 tool calls.

**Report** (under 200 words): branch and commit, the `checks` line, triangles and draws per view, paths of your pairs (picture left, ours right), and for each object pass / close / not yet, bluntly.

---
## FRONT (the first ten seconds: the street face, front door, porch and yard). Pictures: `street.png`, owner_04, owner_09, owner_10, owner_13 for matter
View 01_ (4.5, 0.05, 19.6 looking at the door), 02_, 03_. This is now the worst place in the game: ivy made of round green lumps glowing lime under the torch, a hedge, cardboard walls, a flat canopy, neat paving. The owner complained about exactly these leaf models.
- **Ivy:** delete the lumps. Grow the corridor's ivy (real five-pointed leaves, stems, dead patches, last year's brown ones) over the wall in owner's `street.png` way: one great curtain from the roof on the right, tendrils elsewhere, bare stained wall between. Far leaves by cheap cards of the same leaf.
- **Face of the building:** sculpted: render fallen in plates, brick behind, wet black streaks under every sill, moss on every ledge, cracked sills, a canopy slab with rusted bars showing and moss hanging over its edge, downpipe with collars half torn off, rusted enamel sign (its few readable letters stay as they are now), sixpane steel windows with real broken glass, boards nailed badly. Steps and cheek walls of worn concrete.
- **Front door:** the same quality as the corridor's doors (`hero_doors`), painted dull green, swollen, paint in strips, foot rotted. It opens in the game (`door_leaf.gd`): keep that working.
- **Ground:** broken asphalt and slabs lifted by roots, soil, moss in the joints, wet leaves (the corridor's), puddles, a hundred small things. **Trees:** real trunks with bark and roots, birch and lime, bare wet branches, few leaves; a bench rotted through; the carport with the dead car on the right if the budget allows it. Depth by mist in three layers.
- Overcast wet morning, soft light, no lime anywhere. Budget 01_: 350k triangles, 260 draws. Files: `src/world/dress_street.gd` (yours, rewrite freely), new `src/world/hero_front.gd`, `tools/models/front_*.py`, `assets/models/own/front/`.

## LOBBY (x 0..9, z 8..14, two floors high, skylight). Picture: `lobby.png`
Room as in the picture: terrazzo slabs lifted and mossy, a real birch growing through the floor under the broken skylight with ferns and soil round its foot, one curtain of ivy from the skylight past the balcony, plaster off in sheets with laths behind on the right wall, reception desk of split veneer with a stone top, a row of plywood-and-tube chairs along the left wall,
one fallen, cork board with curled papers, wall clock, a black opening into the corridor (x 3.5..4.6, h 2.1; keep the corridor's side as it is). The colour in `lobby.png` is greener and lighter than the game: keep its matter, take light and colour from the owner's pictures. Skylight glass broken, steel bars bent, light falling in one place. Now: one stick of a tree, flat walls, a million triangles
mostly from the corridor behind the door: see that the lobby view is under 400k. Files `src/world/dress_lobby.gd`, `src/world/hero_lobby.gd`, `tools/models/lobby_*.py`.

## EXAM (x 0..6, z -0.9..4.6): as in WAVE3.md, under the rule above
What you have (shell, couch, desk, cabinet, lamp, scales, sink, charts) is not in the game yet: get it standing in the room first, commit, then raise it object by object.

## UPPER (stairs x 6..10, z -0.9..4.6; upper hall x 0..10.2, z 4.6..8, y 3.2..6.2): as in WAVE3.md, under the rule above
Now: clean beige box steps, a green stick for a handrail, flat walls. Sculpt the stairs first (nosings broken off, plaster rubble on the treads thick at the wall side, water line down the middle, moss, rail bent and rusted), then the hall with the hole in floor and roof.

## GREEN: as in WAVE3.md, under the rule above
FRONT and LOBBY need your ferns, moss cushions, grass tufts and seedlings within the hour: commit the first useful set early (fern x3, moss x5, tuft x2), tell the lead in one line, then go on. Then replace every lime weed that `_scatter` puts in the building.

---
# Fifth wave (22 December, night). Base: the lead's branch at 81ad2ff, all clinic rooms are in
The rule AS IS and everything above still hold. Merge `claude/laughing-heisenberg-b460i4` before you start and before you finish. New since then: baked light is held back above 0.45 (`layers_to_light`), scanned furniture gets fifty years by `Mats.model` (`age`), items have new models (`Items.build`, `Items.build_held`),
plants come from `Greens`, `tests/shots.tscn -- --void` paints the outside pink (find cracks), `PortalCull` hides what openings hide. The rooms to match are kitchen, exam, store, ward, lobby.

## WEIGHT (its own specialist; the most important number in the project)
Goal: every view in `tests/shots.gd` numbered 01_ to 33_ at or under 350k triangles and 260 draws, in the game's own counters (`--count` lists what costs what), with pictures that do not change to the eye (compare before and after, mean difference under 1.5 %, look at both). Today: 07_ 1.2 million / 710, 24_ 1.08 million, 03_ 0.7 to 1.35 million, 14_ 0.7 million, 15_ 0.68 million, 05_ 0.43 million.
Ways, roughly in order of worth: openings for every room and not only from the lobby (make `portal_cull.gd` general: rooms, doors that are open or shut, the hole, the balcony; what the torch's shadow map needs through the same openings); no shadows from things under 15 cm or beyond the torch's reach, one coarse shadow body for the rest; far versions that arrive sooner
(half of what is drawn is behind a wall or smaller than a hand on screen); merging the small draws of a room by material; plants. Never by making anything within 2 m of the eye worse. Then a test that fails when a view goes over its limit, so it stays won.

## LIVING, BEDROOM, FLAT HALL: the family's apartment upstairs
As in WAVE3.md, raised to the level of the clinic's rooms: sculpted walls with four layers of old wallpaper, a ceiling that came down in one corner, boards, real furniture falling apart, the hour in which they left, frozen, and then fifty years. Pictures: `flat_living.png`, `flat_bedroom.png` for what is there; the owner's pictures for matter, light and colour.

## IRON, SAVE, MATTER: as in WAVE3.md
IRON: the hinge is good, its rust is too orange (real rust 0.06 to 0.10, brown); finish the set, put it on every door. SAVE and MATTER: rooms, items and doors have changed since you stopped; read before you write.
