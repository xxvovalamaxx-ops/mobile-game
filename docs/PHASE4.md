# Phase 4: what comes after the phone (paper only, 23 December 2026)

**No code for any of this until Phases 1 to 3 are done and the game has run on a real Android phone.**
The question behind every rule: *if a real person did this in the dark with cold hands, what would actually happen?*

## 1. Four rules, one place
No quests, no menus, no script. Four real things pull against each other, and every trip is a choice between them.

| | Gives you | Costs you |
|---|---|---|
| **Light** | You see, find, read | Batteries die. A fire is light too, but it crackles, smells and eats what you could have carried |
| **Noise** | Fast hands, open drawers | Something hears it. Wind and rain hide it, so weather decides when you dare |
| **Warmth** | Steady hands, quiet breath | Cold hands shake: drawers scrape, bottles clink. Wet clothes make it worse. Warmth needs fuel, and fuel is loud to break and heavy to carry |
| **Weight** | More to bring home | Every kilo is a louder step and a shorter run. Glass clinks. You leave good things behind |

**They already half exist:** noise, wind that hides it, clinking glass, a pack with a limit. **Missing:** warmth, wetness, batteries, weight that you hear.
**A trip:** look at the weather, choose what to leave behind, go in, take what you dare, come back colder and louder than you went.

### The first step after the phone: one corner that is yours
The **exam room**: it exists, it has a door that shuts, a couch, a cabinet, and it lies between the way out and everything worth taking.
- What you carry there stays where you put it down, for good. The saved game already keeps things by the place they lie in.
- Things do what they do: a blanket over the window keeps heat in and light from getting out; a cloth under the door eats sound; a tin stove warms and glows; a lantern on the shelf means you find your way back.
- No crafting screen and no list. You hang the blanket with your hands.
- Not safe by decree: it comes here too, if you were loud on the way in.

**It works if** a player who was told nothing goes back in for a second load. If not, no second building and no friends will save it.
**Five to ten hours in one building is a goal, not a promise.** Nobody has played it yet. What carries the hours is that the building remembers: doors left open, bottles moved, rooms it now watches, weather, and your corner filling up.

### What gets real physics, and what does not
| Real | Faked or still |
|---|---|
| Doors, drawers, the fridge, things you throw, drop or stack | Pebbles, leaves, plaster crumbs |
| The clink and weight of the pack | Cloth threads, curtains beyond a sway |
| Fire, heat, wet and dry as a few numbers per room and per body | Smoke and water as fluids |
| What it hears, how it pushes through chairs | Every body in a room at once: 40 awake things at most, the rest asleep |

## 2. Endless homes without 10,000 objects
**A home is a plan + a use + a state + fifty years.** The states: **Untouched** (they went out to the shop: keys in the bowl, shoes in a row, dishes drying, laundry half folded), **Overgrown**, **Barricaded**, **Picked clean**, **Nested**. Details, and what fifty years do to things, in `docs/FUTURE_VARIETY.md`.

**The kit: 60 to 100 base meshes**, scans and our own Blender work. No models or textures from AI.
- **Looks different without a new mesh:** one of 16 labels from a shared sheet, rust, dust, fade, dents by a second normal map, size within 8%, lid on or off. All are numbers per copy, so 40 different tins are still one draw.
- **Clusters, not single things:** "breakfast left standing", "tools on a bench", "shoes by a door". Eight to twelve hand-laid clusters per use, each with gaps that may be filled differently.
- **What a thing is decides what it does:** glass, flammable, loud, edible, sharp, battery, container, soft, wet. The rules read these words, never names. A new object is a mesh and a line.
- **Cost per room:** 40,000 to 60,000 triangles and 25 to 40 draws for all clutter, out of 350,000 and 260.

**Honestly:** people do not notice the hundredth tin, they notice the second identical armchair. So big furniture needs the most variety, and each home needs two or three scenes laid by hand that no generator touches. "Infinite" means you do not see the seams for some hours. It does not mean every home surprises.

## 3. Creatures that think and move for themselves
Full comparison, sources and measurements: `docs/research/creature_minds_and_movement.md`.

| | Winner | Why | Skip |
|---|---|---|---|
| **Thinking** | Utility scoring + personality + memory | 0.008 ms a decision on this PC, 4 a second. Tuned by hand, explains itself | GOAP: made for long plans, ours are one or two steps. Small ONNX model: would run, but must be trained and retrained, adds 4 to 16 MB, and nobody can say why it did something |
| **Moving** | What we have: live poses, hands and feet solved to real places. Add feet that read rubble and stairs, a limp, shivers, hesitation | 0.09 ms a frame for 65 bones on this PC; 0.6 to 1.1 ms is my **guess** for a mid-range phone | Motion matching: needs a big library of recordings, none exist of this creature. Full active ragdoll: costs per bone, poor reports. Learned walking: not realistic on Android in Godot today |
| **Variety** | One or two base bodies + parts on sockets + wear and wet in one shader + gene numbers | A new creature is a small file, not months of sculpting | A new sculpt for each |

**Three rules so that it stays fair:** its warning never varies (the hum stops); it never knows where you are, only where it heard something; its genes show on its body.
**Order when the time comes:** memory and scoring, then feet and limp, then the first set of parts. Measure on a phone after each.

## What nobody knows yet
Any real phone number. Whether it is frightening. Whether people come back for the second load. The first two need a phone and a person with headphones; no document replaces them.
