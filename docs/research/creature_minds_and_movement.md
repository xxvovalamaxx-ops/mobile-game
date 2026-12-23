# Creatures that feel alive, on a phone (research, 23 December 2026)

Paper only. Nothing here is built before the game has run on a real Android phone.

## The answer
| | Use | Skip |
|---|---|---|
| Mind | **Utility scoring** (every idea gets a score, one of the best three is picked) on top of the states we have, plus **personality numbers and memory** | GOAP, any neural decision model |
| Movement | **What the first creature already does**: poses worked out live, hands and feet solved to real places. Add ground reading, a limp, and springs | Motion matching, full active ragdoll, learned walking |

## What we already have
The first creature has **no animation clips at all** (`src/hunter/hunter_body.gd`). Its gait follows the distance it really covers, one hand feels along the real wall, a hand finds
the door frame, the head turns to the last sound, breath and tendrils run on their own. It also has seven gene numbers (`hunter_genes.gd`), and remembers in which rooms it heard things.
So this is a matter of adding to it, not of new technology.

## Measured on this PC (Ryzen 9 9900X, one core, GDScript, 23 December)
| Part | Per call |
|---|---|
| Whole body, 65 bones, any state | 0.09 ms, every frame |
| One sound judged through the building | 0.004 ms |
| A path through the building | 0.016 ms |
| Utility mind: 12 ideas, 4 questions each | 0.008 ms, 4 or 5 times a second |
| Tiny neural net (24-32-32-8) in plain GDScript | 0.044 ms |

A mid-range phone's core is perhaps 6 to 12 times slower at this. **That is a guess until we measure it**: about 0.6 to 1.1 ms a frame for the body, of the 33 ms we have at 30 frames a second. The mind is too small to notice.
What costs on a phone is drawing the creature, not thinking for it.

## 1. The mind
**Utility scoring: yes.** Each idea ("check the kitchen", "wait behind this door", "follow the wall", "go back to the nest") gets a score from a few questions: how near, how recent, how loud, how much this one cares. It is cheap,
easy to tune by hand, and a new idea is one more row. Picking at random among the best three, weighted by score, is what stops it repeating itself.

**GOAP: no.** It plans chains of steps to a goal, and was made for soldiers who open doors, take cover and flank. Our creature's plans are one or two steps long, so we would pay for a planner and get nothing. It is also harder to see why it did something.
We found no published measurement of the two side by side; this is judgement, not a benchmark.

**A small neural model: technically possible, not worth it.** Speed is not the problem (see the table; it would not even need ONNX). The problems: it must be trained in a simulator of our game, retrained after every change of rules, and nobody can say why it did
something or make it fair by turning one knob. The usual Godot route (Godot RL Agents) needs the .NET version of Godot, whose Android export is still marked experimental, and its pages do not mention Android. ONNX Runtime adds about 16 MB to the app, about 4 MB if cut down.

**Personality** (set once per creature): hearing, light sense, curiosity, patience, boldness, territory, speed, an injury (which side, how bad), pitch of its hum.
**Memory** (changes while you play): rooms and spots where it heard things, fading over minutes; doors it found shut; how often a thrown bottle fooled it, so the third one works less well.

**Three rules, or it stops being scary and becomes unfair:**
- What warns you never varies. The hum stopping always means it is listening.
- It never knows where you are. Memory is about places, not about you.
- It never gets sharper because it caught you (already in the design).

"No scripted loops" is right for what it does next. A few clear states underneath (wander, listen, hunt) stay, because the player has to be able to read them. *Alien: Isolation* did the same: a behaviour tree with parts that unlock, and a director above it that never hands over your exact position. *Rain World* gives every creature a table of what it feels about others and places.

## 2. Movement
**Ours plus Godot 4.6: yes.** 4.6 brought back limb solving (`TwoBoneIK3D` for arms and legs, `FABRIK3D`/`CCDIK3D` for chains) and a smoother for sudden turns (`LimitAngularVelocityModifier3D`); `LookAtModifier3D` and `SpringBoneSimulator3D` were there. We solve limbs in GDScript today. If a phone shows the body is slow,
moving those sums into the engine's own nodes is the first fix.
To add, cheapest first: feet that read the ground (two rays a step: rubble, stairs) · a limp and a stoop from the injury number · springs on cloth and tendrils · hesitation: small stops, a look back, a hand that misses the wall · a stumble over loose things.

**Motion matching: no, for now.** It picks frames out of a large library of recorded movement. There is a free add-on for Godot (MIT, 4.4 and later) that lists Android files, but its page gives no phone numbers and the asset library calls it still in development. It needs a large library of recordings with clean rights, memory grows with it, and no recording exists of a blind, two-metre, starved child.
Worth another look for a second, more human base body.

**Active ragdoll: no. A small part of it, maybe later.** Every simulated bone costs, and people report poor results for full active ragdolls in Godot. Using it on four to six bones for a second, when glass bursts beside it, is fine.

**Learned walking (reinforcement learning): no.** Same route and same problems as the neural mind, plus full body physics on the phone.

## 3. The stack
**District Clinic 4's creature:** states as now → utility scoring for what to do next, 4 times a second → personality and memory → live poses with ground reading, limp, springs. One creature awake at a time. Target on the phone: **under 2 ms a frame for mind and body together**; past that, solve limbs in the engine, then halve the body's rate beyond 8 metres.
**Later creatures:** two base bodies, one upright and one on all fours. A new creature is a set of numbers, a set of attached parts and a skin setting (`docs/FUTURE_VARIETY.md`). The mind does not change.
**Order, after the phone test:** 1. memory and utility scoring (about 10 ideas) · 2. ground reading and limp · 3. springs and hesitation · 4. measure on the phone after each.

## Not known
Every phone figure here · how much people notice the variety: that needs players, not sums · memory use of motion matching (we could not open the paper that gives it).

## Sources
[Limb solving in Godot 4.6](https://godotengine.org/article/inverse-kinematics-returns-to-godot-4-6/) · [Ragdolls in Godot, cost per bone](https://docs.godotengine.org/en/latest/tutorials/physics/ragdoll_system.html) · [Active ragdoll reports](https://forum.godotengine.org/t/active-ragdoll-in-godot-4-5-how-to-achieve-good-results/128728) ·
[Motion matching add-on](https://github.com/GuilhermeGSousa/godot-motion-matching) · [Learned Motion Matching](https://www.theorangeduck.com/page/learned-motion-matching) · [ONNX Runtime on mobile, sizes](https://onnxruntime.ai/docs/tutorials/mobile/) · [Godot RL Agents](https://github.com/edbeeching/godot_rl_agents) ·
[C# in Godot, platforms](https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/index.html) · [The AI of Alien: Isolation](https://www.gamedeveloper.com/design/the-perfect-organism-the-ai-of-alien-isolation) · [Rain World's ecosystem](https://gamedeveloper.com/design/crafting-the-complex-chaotic-ecosystem-of-i-rain-world-i-)
