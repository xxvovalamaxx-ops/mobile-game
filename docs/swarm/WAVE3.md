# The third wave: who makes what

Everyone: BRIEF.md first (its last section wins), then OBJECTS.md, then your section here, then your pictures in `targets/`. Quality of the owner's pictures is the only bar. The colour of the whole game: grey stone, a little olive, brown rot, rust; dark,
one torch, cold daylight only where there is a hole. Real albedo values are listed in CORRIDOR.md.

## IRON (door ironmongery). Picture: owner_10, owner_02 (knob, hinge), owner_03 (strike plate)
One perfect set, used by every door in the building: butt hinge with five knuckles, ball tips, six slotted screws; brass knob with rose and keyhole plate; rim lock case; strike plate; bolt; coat hook. Rust with real scale thickness over grey primer,
brass gone brown with bright worn spots, screws turned to different angles. Each in 3 states (sound, rusted, failing: loose screw, gap). Script `tools/models/iron.py`, `assets/models/own/iron/*.glb`, `src/world/iron.gd` with
`static func hinge(state) -> Node3D` and so on. At most 1,500 triangles each near, 200 far; one shared 1024 set. The DOORS specialist places it on corridor doors; you place it on door_leaf.gd's doors.

## ROOTS (from the FLOOR specialist, who keeps tiles, water, leaves). Pictures: owner_14, owner_05
The two root clusters at the feet of the pillars at x 6.0 (z 4.9 and z 7.7), and smaller ones at x 1.6, 10.0. Grown by simulation over the real floor: arm-thick at the pillar, forking, flattening where they lie, dipping into water, ending in threads; bark
with real grain and splits, moss on top, soil caught in the forks, a few stones gripped. Nothing walkable higher than 2 cm except within 0.45 m of a wall. `src/world/hero_roots.gd` with `static func build(b)`, `tools/models/roots.py`. 40k triangles near for all, 6k far.

## GREEN (moss, ferns, weeds: for the whole building). Pictures: owner_05, owner_09, owner_13, owner_14
Moss as real cushions with fuzzy edges (shells or short cards that survive 0.3 m), in 5 patch shapes that can be laid on a wall, a ledge or a floor; fern with real pinnae, 4 plants, dull olive and not neon; ivy seedling; grass tuft; small mushrooms; lichen decal. Replace
the scanned ferns and weeds that glow yellow-green under the torch, everywhere `_scatter` uses them, keeping counts and budgets. `src/world/greens.gd` (`static func moss(...)`), `tools/models/greens.py`.

## HAND (the player's hand and torch). Pictures: owner_11, owner_02, owner_03, owner_15
What is on screen all the time must be the best thing on screen. A real hand: knuckles, nails with dirt, veins, skin pores, scar; a black knurled aluminium torch, scuffed to bare metal on its edges, lens and reflector with depth. Grip and framing as in owner_02 and owner_11. Skin with a
cheap light-through term, not plastic. Keep the lens at the rig's origin (see player.gd). Idle, walking, running, crouch, pick up, throw, push a door: small believable poses by blending. `tools/models/build_hand_torch.py`, `src/player/held_torch.gd`.

## ITEMS (what you can pick up). Picture: owner_15, and the bottle, jar, battery, bandage, keys, polaroid, notes in `src/world/items.gd`
Every item in items.gd as a real object at true size: glass with thickness and dirt, jar with a rusted lid and something in it, battery leaking, bandage in a stained paper wrap, tin of antibiotics, rope, lamp oil, first aid box, three different keys on a ring, a faded polaroid (no real
person: a plain hand-made picture of a doorway and a height chart), handwritten notes. Tins and cardboard boxes come from the STORE specialist. In the hand, on the shelf and flying through the air the same model. No real brands. `tools/models/items.py`, `assets/models/own/items/`.

## EXAM (exam room, x 0..6, z -0.9..4.6). Pictures: owner_02, owner_03, owner_05, owner_10 for matter and light
A doctor's room left in the middle of a day: steel couch with split leather, instrument cabinet with glass, desk with a ledger, scales, height chart on the wall, a lamp on an arm, sink. Fifty years of rain through one corner. The corridor's near left door looks straight into it, so the
view through that door in 07_ comes first: dark, with one readable shape. Walls and ceiling as sculpted parts through hero.gd, like the corridor's (ask in your report for the lead's bake). `src/world/dress_exam.gd`.

## UPPER (stairs and upper hall: stairs x 6..10, z -0.9..4.6; hall x 0..10.2, z 4.6..8, y 3.2..6.2). Pictures: owner_13, owner_07, owner_01, owner_04
The place where the roof and the floor fell through: torn floorboards, joists and slab round the hole (the CEILING specialist makes the rim seen from below: match it), roof rim with sky and ruined towers, rain, ivy pouring down, rubble you can climb round. You can look and fall down
through it into the corridor. The balcony over the lobby, worn concrete stairs with a steel nosing and a handrail polished by hands. It is heard walking up here before it is ever seen: leave it clear lanes. `src/world/dress_upper.gd`.

## SAVE (no graphics card needed)
Autosave and resume: position, pack, doors, taken and moved things, what is broken, the hunter, clock, seeds, notes read; on room change, every 20 s, and when the app loses focus. "Continue" on the start screen and after a phone call or a crash. Resume paused, hunter at
least 8 m away, 3 s of grace. A damaged or old file is set aside, never a crash. `src/core/save_game.gd`, small hooks elsewhere, tests in `tests/test_save.gd`.

## MATTER (no graphics card needed): "everyone can do everything, no rules, exactly like in real life"
Anything loose can be taken, carried, thrown, stacked, put down with care, wedged under a door, used to block or prop it; the hunter obeys the same physics. Rules by material, weight and size, never by item name: glass breaks and stays as shards, wood knocks, cloth muffles (drop something on a coat and
it is quiet), water puts out and conducts, metal rings, paper burns if there is fire. Carry one big thing in both hands (slower, torch off to the side). What is under load falls when its support goes. A second run changes: key in one of three places, four in ten containers swapped, one door stuck, own seed kept apart
from the decoration's (first run stays as directed). `src/world/loose.gd`, `items.gd`, new `src/world/matter.gd`, tests in `tests/test_matter.gd`. No new buttons on the screen: tap, hold and drag must be enough.

## COMFORT (little graphics card): settings and touch
Sliders for view (55 to 75, default 62), camera motion, vertical look; a left-handed switch (`hud.mirrored` exists); turn boost for fast swipes; door ticks in the thumb (every 0.08 rad or 2 cm, faint below quiet speed, stronger above, through JavaClassWrapper with a fallback); captions for sounds
that matter, with direction; text size. The pause screen must stay clean: five things at first sight, the rest one tap away. See docs/research/mechanics.md items 5 and 12. `overlays.gd`, `draggable.gd`, `game.gd`, tests in `tests/test_comfort.gd`.

## LIGHT (some graphics card): the baked light and the wall shader, smaller and faster with the same picture
docs/research/phone_rendering.md items 4, 8 and 10: daylight as RGB9E5, door light into the free alpha, `lean` and `age` compressed (64 MB to about 24); wall.gdshader and floor.gdshader from 13 texture reads to 8 or fewer; the lens grade without a second full-size copy. Prove each step with the same views
before and after (mean difference under 1 %). `tools/bake/pack.py`, `build_res.gd`, `baked_light.gd`, the shader includes. Do not change how light is computed; do not commit a new bake: give the lead the command.

## Resumed specialists
LOBBY, WARD, LIVING, BEDROOM, SPEED carry on with their earlier task under the rules above. LOBBY: the corridor's opening is now x 3.5..4.6, h 2.1, and a dead door shows on the lobby side at x 6.6..7.7. WARD: your room and the nest moved 0.9 m north (z -0.9..4.6). LIVING, BEDROOM: walls as in building.gd now (the bedroom moved
0.9 m north too). SPEED: phone_scale and the 30 fps cap are already in; add the heat governor (item 11), counts and picture comparison that fail in tests/shots.gd (item 9), shader baker at export (item 12).
