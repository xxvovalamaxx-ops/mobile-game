# Break anything, take anything

[S] search extract, [R] read at source, [C] calculated, **[M] measured by me** (Godot 4.6.3 headless, Jolt, 2.1 GHz server, 4 cores), [J] judgement. A phone may be 3 times slower than [M]: a guess.

## The answer
1. **Take anything: yes**, down to each tuft of grass. **Break anything you can hold: yes.**
2. **Mark every surface: yes. Hole through any wall, anywhere: no.** Light, sound, sight and paths hang on the walls.
3. A flat is already in pieces: bricks, boards, tiles, strips. Use those, not voxels.
4. Physics is not the first limit. Draws and the save file are, and our code trips on both.
5. Everything comes apart two ways: fast and loud, or slow and quiet.

## What I found
- **Siege-style walls run on phones.** Rainbow Six Mobile needs an A12, 4 GB, Android 9 [S](https://ubisoft-mobile.helpshift.com/hc/en/45-rainbow-six-mobile/faq/2243-minimum-phone-device-and-os-requirements-for-rainbow-six-mobile). But broken walls spoil culling and raise draws [S](https://unity.com/resources/building-rendering-and-production-pipelines-for-rainbow-six-mobile), and some maps had to be reworked [S](https://www.sportskeeda.com/esports/news-destruction-key-pillar-game-rainbow-six-mobile-developers-discuss-upcoming-iteration).
- Siege cuts flat sheets in 2D and can follow the brick pattern [R, a plugin citing the talk](https://github.com/hutler/SpallUE5/blob/main/docs/DESTRUCTION.md). Wood and drywall break; brick, concrete and metal do not, and the texture tells you [S](https://mcvuk.com/development-news/breaking-down-the-right-walls-ubisoft-montreal-on-texturing-rainbow-six-sieges-destructible-world). In a prototype, blown floors cut players off from rooms [S](https://www.trustedreviews.com/news/cant-blow-floors-rainbow-six-siege-cheesy-move-blame-3660587).
- **Teardown:** no phone version found. Online it sends commands, not voxels: too much data [S](https://blog.voxagon.se/2026/03/13/teardown-multiplayer.html). At 1 cm, fine enough for our look, one 4 x 5 x 2.7 m room is 54 million cells [C].
- **The Finals** simulates on servers [S](https://digitaltrends.com/?p=3187052). An offline phone has none.
- **Red Faction Guerrilla:** pre-broken buildings [S](https://www.redfactionwiki.com/wiki/GeoMod_2.0), unbreakable ground [S](https://www.wikipedia.org/wiki/Red_Faction_Guerilla). Its designer: give players a reason to break [S](https://www.gamedeveloper.com/design/gdc-2009---day-5-4---those-who-seek-destruction-find-luke).
- **Control:** 1 to 3 people [S, second-hand](https://tech-en.netlify.app/articles/en526574). Bodies for big pieces, particles and decals for small; debris bounces less than in life, or it gets in the way [S](https://cgworld.jp/feature/202008-gdccontrol.html).
- **7 Days to Die:** a block holds max load divided by mass [S](https://7daystodie.fandom.com/wiki/Max_Load). Enough for our shelves and ceilings.
- **Minecraft (Bedrock)** saves only changed pieces [S](https://team-lodestone.github.io/Documentation/Bedrock/LevelDB_Output_Array_Formats/Subchunk_Format.html).
- **Godot:** CSG is "only intended for prototyping" [R](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/modules/csg/doc_classes/CSGShape3D.xml): one hole 0.8 ms, twelve 9.8 [M]. VoronoiShatter takes seconds and calls itself highly experimental [R](https://github.com/robertvaradan/voronoishatter). Cut offline.
- **Jolt:** 10,240 bodies by default, awake or asleep [R](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/doc/classes/ProjectSettings.xml). 9,000 asleep: no measurable time. 40 awake: 0.28 ms; 320: 1.1 [M].
- One real household: 2,260 things on display in three rooms [S](https://amp.newser.com/story/150454/all-our-stuff-is-stressing-us-out.html).

**Three faults in our code** (`free_loose.gd`, `still.gd`, `save_file.gd`)
- A touched thing never returns to the shared mesh. It stays a body, 10.5 KB [M], with its own draws, for ever. A hundred in view eat much of the 260.
- `Still` puts a whole zone on one body and fills it inside the tree: 1,000 things take 244 ms, or 2 ms if filled first [M].
- A moved thing costs about 300 bytes, a broken bottle 1,684 [M]. Past 4 MB, about 14,000 things or 2,500 bottles [C], **every save fails with only a log warning.**

## What it means for AFTERWARD

| Thing | Best on a phone | How | Awake; saved |
|---|---|---|---|
| Crockery | Drop, throw, crush | Works, but always the same cut: make 8 | 30 for 4 s; 12 B |
| Window | Crack, clear by shards, climb; through cloth is quiet | 2D cells round the hit | 20; 12 B |
| Door | Unhinge, kick out a panel, break to boards | Its real joints | 10; 4 B |
| Drawer | Pull out, tip, split | Six boards | 6; 2 B |
| Sofa | Shove, slash, gut, strip | Four meshes, no cloth simulation | 1; 1 B |
| Plaster, plasterboard | Off anywhere, to lath or brick | 64 cells per 1.2 x 1.5 m; rebuild under 0.5 ms [M] | 8 + dust; 8 B |
| Brick wall | Pick bricks out; through at weak bays | A brick is a cell | 3; 1 bit each |
| Floor | Lift boards, tiles; never fall through | One instance each | 1; 1 bit |
| Pipes | Wrench off; knocks carry along | Joints | 2; 1 B |
| Cables | Rip out, coil, tie | Segments; rope only in hand | 1; 1 B |
| Wallpaper | Peel by finger, layer by layer | Wall mask, one curling strip | 0; 6 B |
| Books | Take, throw, tear, burn | Rows; single when touched | 1; 13 B |
| Clothes | Take, wear, stuff, tear | Hung, folded, heap | 1; 13 B |
| Plants | Uproot, cut; ivy brings plaster | One instance each | 1; 2 bits |
| Grass | Pull a fistful, bare the plot | Tuft: full, thin, stub, gone | 0; 2 bits |

Costs without a mark are my targets [J].

**Sleeping: five steps, both ways**
1. Flat not visited: a seed.
2. Flat nearby: 32 bytes a thing. 40 flats x 2,000 = 2.6 MB; as bodies, 840 MB [C].
3. Room in view: a slot in a shared mesh; one still body per shelf, **100 shapes at most**.
4. Touched: a real body. At most 24 with scripts, plus 48 shards that hit only the building. Over that, the farthest is put to rest.
5. Asleep 3 seconds and out of view: **back to step 3 where it lies.** Build this first.

**Memory**
- One change: name 2 bytes, place 6, turn 4, state 1 = 13. One every 10 seconds for 20 hours = 7,200: 94 KB, against 2.2 MB today [C].
- Plus things gone 10 KB, all plaster 36, partition bricks 14, doors and drawers 2. **About 155 KB for 40 flats**; four times busier, 435 [C]. (Assumes 200 m² of wall face and 54 m² of partition a flat.)
- So a friend can be sent your building, scars and all.
- Shards: save pattern and seed, not 22 positions.
- Quick fix today: compress. 287 KB became 58 [M].

**What breaking gives**
- **Useful things:** glass as an alarm on the floor, laths for fire, pipe as a lever, cable to tie a door, stuffing to swallow sound, bricks to weigh a door. Grass strewn on tile makes a quiet path: `matter.gd` already calls it soft.
- **Ways through:** one to three weak bays per partition, plus door panels.
- **Noise:** kick a drawer apart in a second, or ease it apart in ten.

**What stays whole:** outer and load-bearing walls, slabs, stairs.
- **Never refuse.** Every blow leaves a mark, crumbs, a sound. Concrete rings, chips, shows steel, hurts a bare hand.
- **Weak is wet.** Leaks rotted some bays: stain, sag, hollow knock. No words needed.
- **Time is the wall.** Certified doors hold 3 to 5 minutes of hand-tool work [S](https://www.thermosash.co.nz/media/srfflvz1/202207_summary-resistance-classes-din-en-1627-1630_vk.pdf). Brick should take minutes too, each blow as loud as a smashed bottle. You may. It will come.

**Collision, plainly:** "break anything" cannot mean a hole anywhere. Moving a wall voids the baked light (`shell_layout()`), the walking map, the sound rooms and the culling. Each weak bay carries its own patch of all four, asleep until opened. The light researcher owns the first.

## What would change my mind / unknown
- Nothing here was measured on a phone. If 72 awake bodies cost over 3 ms there, halve them.
- No Godot or Jolt body counts on phones found; nothing useful on Noita or Instruments of Destruction. The GDC talks would not open.
- Do players want to break things here, or are they too afraid? Test one flat.
- Peeling wallpaper by finger is unproven. Prototype early: it may be our best verb.

## Three ideas nobody asked for
1. **The walls are the diary.** Abandoned Soviet flats have *Pravda* under the wallpaper [S](https://www.domusweb.it/en/photo-essays/2016/05/24/soviet_innerness.html). Peel: the last family's paper, a child's pencil, dated news, the family before.
2. **Knock first.** Tap a wall: solid, hollow, pipe, empty room. Sometimes something knocks back. It was a child, told to wait. Now you know where it is, and it knows where you are.
3. **Your holes work both ways.** It hears through them, reaches through them, later comes through them.
