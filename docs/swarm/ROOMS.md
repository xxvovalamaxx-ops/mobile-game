# Kitchen and storeroom, from the owner's pictures

BRIEF.md (rules, tools, queue, commits, licences) and OBJECTS.md (one object at a time, judged alone beside its picture) both apply. Targets in `targets/`: pictures to look at, nothing traced, projected or textured
from them, none committed. Real geometry with real edges, real albedo (values in CORRIDOR.md), scans from Poly Haven blended by your own masks, everything else modelled by script in Blender (`tools/models/<room>_*.py`)
to `assets/models/own/<room>/`. Colour of the whole: grey stone, a little olive, brown rot, rust. Not green, not yellow.
The building is boxes in `src/world/building.gd` (Godot metres, Y up). A sculpted part that stands in for flat faces goes through `src/world/hero.gd` and must follow the rules in CORRIDOR.md, "How it fits together".
Do not run the light bake and do not commit `assets/baked`: the lead does. Everything the player could take, open, push or throw must stay so (`_item`, `_loose`, `_drawer`, Draggable), and the tests name some of it.
Budget seen from the doorway: 250k triangles, 200 draws, 90 MB of textures. The PC is short of memory: every Blender or Godot job through `swarm/heavy.sh`, short, one at a time.
Put the room's own code in `src/world/dress_<room>.gd`; keep changes to building.gd to the room's own function and its shell lines.

## KITCHEN: owner_03 (the room from its doorway), owner_08 (sink and tap, close)
Room x 9..16, z 8..14, height 3.0; door in the north wall x 11.0..12.1, h 2.1; windows in the south wall. In the picture it is a narrow room, so add a partition along x 13.4 (0.1 thick, z 8.1..13.9) with an opening
z 12.3..13.4, h 2.1; what lies behind it is the pantry with the fridge (keep the fridge, its loot and its door where they are).
- Against the partition, seen on the left from the door: base units with a stone-grey worktop, chipped, and a pressed-steel sink sunk in it; doors hanging open or off one hinge; dark inside with real shelves, cups, a tin; wall cupboards above, brown veneer
  peeling, one open and empty. Beyond them an enamel cooker, rusted, its oven door down.
- Wall tiles 15 cm, cream, crazed, several gone with the bed of mortar showing; a tap in owner_08's shape, rust over chrome, one drop forming and falling (Water has drips); standing brown water and leaves in the sink.
- Far wall: plaster fallen off laths, ivy in from the window on the right, a leaning door. Ceiling: paint in big hanging flakes, a twin-tube fitting, the pipe. Floor: tiles like the corridor's, broken wall tiles and wood, a puddle that takes the torch.
- Objects judged alone: tap; sink; base unit with an open door; wall cupboard; worktop edge; wall tiles; cooker; ceiling flakes; broken tiles on the floor.
- View to judge: eye (11.0, 1.65, 6.6) looking into the room as in owner_03, and 0.5 m from the tap as in owner_08.

## STORE: owner_02 (the room from its door), owner_15 (shelf, close)
Room x 10..16, z -0.9..4.6, height 3.0; working door in the south wall x 12.5..13.6, h 2.1. Locked; the best loot in the building after the fridge.
- Slotted-angle steel shelving 0.9 x 0.45 x 2.0 m, rust over grey paint: two units leaning along the west wall, one on the east wall near the door, one at the back. Real holes, bolts, bent shelves. Racks along the walls as now can go; every item id now in `_build_store` keeps a place on the new shelves.
- On them: cardboard boxes gone soft, stained and split; tins with swollen lids and torn paper labels (no real brands, no readable real words); broken glass; plaster crumbs; a dead torch like the one in owner_15.
- At the back a wooden desk with its drawers out and a steel filing cabinet fallen against it. Torn wallpaper on the back wall, an open brick pier by the door (owner_02, left), ivy down from a hole in the ceiling with grey light falling through it.
- Ceiling: suspended grid 0.6 x 0.6 m, T-bars bent, half the panels sagging, broken or on the floor, dark void and wadding above. Floor: tiles, fallen ceiling panels in big flat pieces, a wet patch.
- The three bottles standing behind the door stay (it is a trap and a test).
- Objects judged alone: shelf upright and corner; shelf plate; box (3 states); tin (4 states); glass; torch; ceiling panel; T-bar; filing cabinet; desk; brick pier.
- View to judge: eye (13.0, 1.65, 4.0) looking in as in owner_02, and 0.6 m from a loaded shelf as in owner_15.
