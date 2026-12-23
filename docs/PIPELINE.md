# How we build a building

The bar: it should feel as if somebody lifted a real building out of the ground, people's lives and fifty
years of weather included, and set it down in the game. Not a set that was decorated to look abandoned.

The method follows from that. **Build it new, live in it, leave it, let it rot.** In that order, always.
Detail that has a cause reads as real; detail that was scattered reads as a game.

## The seven stages

| # | Stage | What it makes | Done when |
|---|---|---|---|
| 1 | **Truth** | Photos of real buildings of the kind and age, a real floor plan, real sizes (door 2.05 m, step 17 cm, counter 90 cm), how it was built | Every room has 5 or more real photos and a measured plan |
| 2 | **Look target** | One picture per room of what we want to see from the player's eyes. Real photos first; ChatGPT pictures for mood and framing | The owner says "that one" |
| 3 | **The building, new** | Structure, then services (pipes, wires, drains, vents that lead somewhere), then finishes. As on opening day | You could hand the plan to a builder |
| 4 | **The lives** | Who used each room, what they owned, what they were doing on the last day, what they took and what they left. Everything that opens has something inside | Each room can be read like a page, without a word of text |
| 5 | **The years** | Rain, damp, light, rust, rot, dust and growth, simulated from the holes in the roof (`tools/bake/age.py`), then things that fell, blew in or moved in | Point at any stain and say where the water came from |
| 6 | **Touch** | Every object: material, weight, sound, what it does when pulled, dropped, wet, broken, heard | Nothing in reach is painted on |
| 7 | **The phone** | Baked light, merged meshes, simpler copies for distance, speed test | Steady 30 fps on the owner's phone, cool after 10 minutes |

A stage is judged from renders beside its target, and by somebody who did not make it.

## Who does what
- **Lead** (main session): owns the plan, stages 1 to 3, the bakes, the merges and the bar.
- **Room teams**: one agent per room, stages 4 and 5, working in its own copy of the project.
- **System teams**: creature, water, physics, sound, interface, speed. Same rule: one owner per file.
- **Critic**: a fresh agent that sees only the render and the target and lists the five worst differences. The room
  goes back until the list is about taste, not about realism.
- **Owner**: says yes to look targets and plays the build. Nothing else is needed, except the two things below.

## What only the owner can do
1. **Scan real things with the phone.** 60 to 100 overlapping photos of a peeling wall, an old door, a stairwell, rubble,
   a rusted radiator, in even light. The PC turns them into real models and textures. Our own scans may ship, no other game
   has them, and it is the most literal way there is to put a real place in the game. Only in places you may enter safely.
2. **Record or download sounds** (docs/SOUND.md), since the two big free libraries bar AI tools.

## Rules
- ChatGPT pictures are targets to look at. They stay in `look_targets/`, are never committed and never ship, and nothing is
  traced or textured from them. Meshes and textures come from scans, artists or our own Blender work.
- A real photo beats a generated one whenever they disagree about how the world works.
- No detail without a cause. If nobody can say why it is there, it goes.
- One building at this bar before a second one starts. The second is where the method pays off: stages 5 and 7 are programs,
  so they run again for free.

## The ageing simulation (stage 5)
`tools/bake/run.py` traces the daylight and then ages the building:
1. Rain enters where the building is open: the skylight and its rim, the crack over the ward, the hole at the end of the upper
   hall, an overflowing gutter, a burst pipe, every window sill.
2. Each drop is followed: it creeps under ceilings, runs down walls and joins other runs, wanders to the low places of a floor,
   and one in three upstairs finds a crack and comes through the ceiling below.
3. Damp spreads from what stayed wet, and rises from the ground.
4. Water and time cost paint and plaster. Water **and** daylight together grow moss. Where neither came, dust settled.

The result is one small texture. Walls use it now; floors, ivy, rust, mould on furniture and the sound of footsteps can all
read the same map, so everything in a room agrees about its past.

## AI-made models: the gate (owner allowed them on 23 December 2026)

**Use them for** shapes that are slow to sculpt and hard to get wrong by a centimetre: the creature's flesh and fungus, toys, shoes, bags, clothes, food, small clutter.
**Not for** walls, floors, ceilings, doors, windows, or anything that must fit the building or open: scans and our own Blender work are better there.
**AI pictures** are for reference only: a missing side or back view, a blueprint, a mood. For ruined walls, water and ceilings a real photo wins.

A model goes into the game only when every line is true:
1. **Rights.** Made by us from our own picture, on terms that allow a game we sell. A main character or anything we want to keep to ourselves needs a paid plan (see the services below). Nothing out of the services' public galleries.
2. **Written down.** Service, plan, date, job number and source picture are in the credits. The untouched download stays out of git.
3. **Rebuilt, not dropped in.** Real size in metres, our own clean mesh within the object's triangle budget, detail baked from the original, detail levels, a collision shape. The script that does it is in `tools/models/`.
4. **Our surface.** No light or shadow painted into the colour, no blurry patches, no made-up writing or logos. Material built from our scans, so it matches what stands next to it.
5. **It beats what we have.** Same camera, same torch light, next to the owner's picture and our own version, judged by someone who did not make it. If it does not win, it does not go in.
6. **It pays for itself.** The view stays inside the phone budget (350,000 triangles, 260 draws).

Uploading a picture gives it to that company. Meshy's terms (4 December 2026) let it train on uploads and results outside its Enterprise plan unless you write to opt out, and say free-plan results belong to Meshy. 
**Tripo** (terms of 13 November 2026, section 5.2): free-plan results are public and anyone may use, change and sell them without credit, us included; buying a plan later does not take that back. Paid results are ours and can be private. Making is free, exporting needs a paid plan.
**Meshy** (4 December 2026): free-plan results are CC BY 4.0, so they need a credit line; downloading needs a paid plan.
