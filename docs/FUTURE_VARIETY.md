# Future variety: creatures and rooms (spec only, 23 December 2026)

**Do not build any of this yet.** District Clinic 4 and its one creature come first, on a real phone. This page only keeps today's work from closing doors.

## A. Creatures from parts
One base body, dressed and tuned by data. No creature is modelled from nothing again.

| Layer | What it is | Today |
|---|---|---|
| Base body | One skeleton (65 bones), one skin mesh in three sizes. Later a second: on all fours | the first creature's |
| Sockets | Named points on the skeleton that take a part: `head`, `shoulder_L/R`, `spine_1..3`, `forearm_L/R`, `hip`, `shin_L/R` | the head growth already hangs on the head joint |
| Parts | Fungus shelves, roots, a brace, rags, a helmet. 500 to 3,000 triangles each, all on one shared 2K texture sheet | cut the first ones out of what exists |
| Skin settings | Wet, dirt, moss, rot, wounds, paleness: numbers 0 to 1 in the one skin shader, masks painted once on the base | the shader exists, the masks do not |
| Shape | Height, arm length, stoop, belly: bone lengths and two or three morphs | not there |
| Genes | hearing, light sense, curiosity, patience, boldness, territory, speed, door patience, injury, hum pitch | seven of them are in `hunter_genes.gd` |

A creature is then one small file: body, parts, skin numbers, shape, genes, and a seed for the rest.
**Limits:** 30,000 triangles near, 3 materials, one 2K sheet per creature, one awake at a time.
**Rules:** its genes must show on its body (a sharp-eared one has open ears, a slow one drags its bad leg), so the player can read it before it kills them. The first creature stays hand-made: it is a person, not a mix.
**Parked:** the night nurse, who hunts by light (`src/hunter/nurse.gd`, off unless started with `-- --monster=nurse`). She is the first test of this idea when it is time.

## B. Rooms with a past
A room is its **plan** (walls, doors, windows) + its **use** (kitchen, bedroom, workshop) + a **state** + its **age**. State says what people did last. Age is the same for all: fifty years.

| State | What happened | What you see | Pictures |
|---|---|---|---|
| **Untouched** | Someone went out for an hour and never came back | Everything in its place: shoes in pairs, keys in a bowl, dishes in the rack, an open book, folded laundry, a set alarm clock. Shut windows, so little green: dust, cobwebs, hanging wallpaper, dry leaves by the sill | owner_17, 18, 19 |
| **Left in a hurry** | One hour to pack | Open drawers, a half-full suitcase, gaps where things were taken | |
| **Overgrown** | The window broke early | Untouched underneath; moss on the sofa, ferns, ivy, puddles | owner_16, 20 |
| **Lived in after** | Someone hid here later | Clothes sorted, water, medicine, dead laptops, a bed in the wrong room | owner_22 |
| **Searched** | People came for what was useful | Doors off, tins gone, worthless things on the floor | |
| **Barricaded** | Someone held out | Boards inside, furniture against the door | |

**What each state sets** (numbers 0 to 1, so rooms can sit between two states): order, how much is taken, how much is blocked, plants, water, broken glass, daylight.
**What fifty years do to groceries, laundry and keys:** labels fade and tins rust and swell; bread is a stain; milk is a white ring in the bottle; cloth goes grey along the folds and falls apart when you touch it; keys leave their shape in rust on the wood; paper curls and yellows. A clock stopped when its spring or battery did, not at a dramatic hour.
**Mix for a building:** mostly Untouched and Overgrown, one or two rooms of the others. If every room is wrecked, none of them says anything.
**How:** each use has a list of places ("beside the sink", "by the door, floor") and a list of things for each; the state decides which stay, which are gone and which have moved. The seed decides the rest. Two or three hand-made scenes a building are never touched by the generator.

### The apartment upstairs: a proposal, for the owner to decide
Today's story: the family had one hour to leave and could not find their child. "Untouched" fits the new pictures better, and hits harder:
**the parents only went out to the shop. The child was told to wait. It is still waiting.** The table is laid, the shoes are in pairs, a note says when they will be back. Height marks, the missing toy and the music box all stay as they are.
