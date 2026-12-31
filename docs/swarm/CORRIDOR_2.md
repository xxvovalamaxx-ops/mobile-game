# Corridor, second sheet (22 December, 12:45). Where it differs from CORRIDOR.md, this one wins.

The owner sent the full set of references: `targets/owner_01..15_*.jpg`. They are pictures to look at: nothing is traced or textured from them, none is committed.
Measured from `owner_04_corridor.jpg`, our corridor is too narrow (2.3 m, theirs is 3.2) and its doors do not face each other. That is the first thing anyone sees side by side,
so the building changes now, before your meshes are done.

## New numbers (Godot metres)
- Corridor: x 0.1..15.9, **z 4.7..7.9**, y 0..3.0. Centre line z 6.3. North face z 4.7, south face z 7.9 (unmoved).
- Every opening is now 1.10 wide and 2.10 high.
  North: 3.5..4.6 (exam), 6.6..7.7 (foot of the stairs), 8.5..9.6 (passage under the walkway), 12.5..13.6 (store, working door).
  South: 3.5..4.6 (lobby), 6.6..7.7 (BLIND: a shut, dead door in a recess 8 cm deep; the wall behind it stays solid), 11.0..12.1 (kitchen, working door).
- Pillars at x 1.6, 6.0, 10.0, 14.15 on both walls: 0.32 wide, 0.16 proud. Beams at the same x, 0.32 wide, y 2.7..3.0.
- Ceiling: a torn dark patch, laths and joists showing, x 4.7..5.5, z 5.0..6.1 (does not go through). Behind the first beam a REAL hole through the slab, x 7.2..8.5, z 5.8..6.8, with a
  larger one in the roof above it (x 6.9..8.9, z 5.3..7.3, at y 6.2..6.4): you see sky from below, rain falls through, the puddle under it is where it always was (about x 7.6).
- Far end wall x 15.9: a broken doorway 1.4 wide, 2.2 high, centred on z 6.3 (see owner_01).
- Floor tiles 0.355 m (nine across the corridor), straight.
- View 07_ becomes eye (0.7, 1.65, 6.3), looking +X, FOV 62. From there the first doors, the first beam and the hole land where they are in the picture.

The lead is changing building.gd, the shell and tests/shots.gd to these numbers. Put the numbers in your scripts now; carry on with whatever does not need the building; when the lead says it is
committed, run `git merge claude/laughing-heisenberg-b460i4` in your worktree (commit your own files first) and place your part.

## What the new pictures ask of each part
**WALLS**: owner_09 (this is the target for the gouge and for every broken pillar corner: concrete with stones of 1 to 6 cm in it, ribbed rusted bars 16 mm thick crossing in front of the hollow, loose stones and moss lying on its sill, paint skins
curling away in long tongues), owner_05 (sage paint, ochre under it, moss in cushions along the damp edge, pillar corner chipped), owner_02 (a pier torn open down to courses of brick), owner_10 right edge (several coats of old paint over each other),
owner_01 (the far end wall: big plates, laths showing each side of the doorway). Skirting is painted stone or wood about 14 cm high, chipped, with a gap behind it.
**FLOOR**: owner_14 and owner_05 are the target. Tiles are 3 cm thick with visible broken sides; mud and soil lie over and between them; puddles are brown and clear at the edge with wet dark rims, and leaves half sunk in them; leaves are single, 6 to 11 cm, veined, curled, wet and shiny,
ochre to dark brown; roots as thick as an arm at the pillar, forking down to threads over 1.5 m, bark with real grain, lying over the tiles and into the water; stones, fern, ivy seedlings and moss at the heart of it. The big root clusters sit at the feet of both pillars at x 6.0.
**CEILING**: owner_13 and owner_07 (looking up through the hole: slab torn in layers, ribbed bars crossing it, hair roots hanging in bunches, the twin-tube fitting on two chains with one tube broken and wires hanging out, sky and ruined towers above),
owner_01 and owner_04 for how it reads from the corridor, owner_03 for the peeling ceiling. The fitting in owner_07 is the one that hangs behind the first beam.
**DOORS**: owner_10 is the target for paint and hinge (long flakes with thickness, grey split wood, orange where the wet ran from the iron, slotted screws, moss in the hinge), owner_02 for the whole leaf (four or five tall panels, brass knob, two layers of casing), owner_03 for the jamb with its strike
plate, owner_05 for its foot. The exam door hangs on the far jamb (x 4.6) and stands open into the room.
**IVY**: owner_13 and owner_07 for the leaf itself (five lobes, pale veins, drops of water, light coming through the young ones), owner_04 and owner_01 for where it hangs, owner_03 and owner_05 for how it climbs. Ivy also hangs through the new hole, lit from above: that is the brightest green in the picture.
