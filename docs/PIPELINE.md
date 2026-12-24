# How we build a building

## Our standard (owner, 24 December 2026)
"We never lower our standards and our quality to get it to phone or better FPS or whatever. We always optimize ... always optimizing, never going down in quality. This is our company, our standards."
- Resolution, textures, meshes, light, shadows, leaves and effects are never cut to gain speed, memory or package size.
- **A change is an optimization only if the picture stays the same.** It is compared with the full game side by side and by measured difference; whatever can be seen is rejected.
- Too slow means: search widely (papers, engine sources, the chip makers' guides, newer engine versions, our own changes to the engine), measure, build, prove.
- What has not been measured on a real phone is said to be not measured.

**The friend test.** "If I would send it to my friend, he would mistake it genuinely for a real screenshot until I tell him it's a game." Every screenshot, not the best angle. It is tested blind: pictures of the game
from random spots and hours, mixed with real photographs of abandoned places under neutral names, before a fresh judge who does not know which is which. We keep the score (how many of ours are taken for photographs) and fix
what gave the others away, worst first. The cause gets fixed, not covered with a filter. The photographs are for looking only; nothing of them goes into the game.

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

## AI-made models: none in the game

The owner's master plan (23 December 2026, evening) settles it: free scans, artists' work and our own Blender work only.
A permission given earlier that day is withdrawn, and nothing AI-made was ever in the game.
AI pictures may serve as references: a missing side or back view, a blueprint, a mood. For ruined walls, water and ceilings a real photo wins.
