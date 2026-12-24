# 06 Creatures: a living population

## The answer
1. **Many live there. One hunts.** A block of 40 flats holds 28 residents: about 18 asleep, 6 dozing, 3 up and drifting, 1 hunting. The rest are what you might wake.
2. **They change for physical reasons only:** damp, warmth, food, noise, crowding, wounds. Never your level, skill or deaths.
3. **Six conditions, all trades.** Each gains something and loses something. The change happens inside a shed skin, so nothing has to morph.
4. **Your noise is paid for at the next visit.** The block lives in numbers; you find the traces.
5. **The processor allows it. Today's sound code does not** (70 ms per sound, below). The real cost is sculpting.

## What I found
**Games**
- Rain World: kill a creature and its den may refill with the next, worse one. [S](https://rainworld.miraheze.org/wiki/Lineage_System)
- STALKER: far characters run as a cheap version of near ones. [S](https://www.gamedeveloper.com/game-platforms/interview-inside-the-ai-of-i-s-t-a-l-k-e-r-i-) STALKER 2 had to shrink this over speed and memory. [S](https://www.destructoid.com/stalker-2-developer-reveals-that-a-life-2-0-was-cut-down-due-to-performance-concerns/)
- State of Decay simulated your absence. Its founder regrets the time spent on it. [S](https://www.windowscentral.com/discussing-state-decay-2-undead-labs-jeff-strain)
- Lethal Company capped indoor creatures by "power": 4 to 18 a moon, a Bracken costs 3 (older version). [S](https://itemlevel.net/lethal-company-entitiy-spawn-mechanics-guide/)
- GTFO: sleepers wake to noise and torchlight; one that detects you wakes its neighbours. [S](https://en.wikipedia.org/wiki/GTFO_(video_game))
- Crimson Heads: "short term relief vs. long term danger". [S](https://game-wisdom.com/critical/resident-evil-crimson-head-horror-design)
- Resident Evil Requiem's dead repeat acts from life; its director finds that creepier. [S](https://gamingbolt.com/resident-evil-requiems-zombies-repeat-human-actions-because-its-creepier-says-director)
- Frictional's Thomas Grip: the player must never get "too familiar" with the creature. [S](https://www.gamedeveloper.com/audio/revival-horror-new-ideas-in-fear-making)

**Adapting to the player**
- Metal Gear Solid V soldiers wear helmets after many headshots. You see it and know why; I found praise, no backlash. [S](https://metalgear.fandom.com/wiki/Revenge_System_(enemy_preparedness))
- 7 Days to Die players: "punishing me for levelling up". [S](https://community.thefunpimps.com/threads/game-feels-like-its-punishing-me-for-levelling-up.11578/page-2)

**Biology**
- Dried slime mould revives within 24 h of getting wet, and keeps what it had learned. [S](https://pmc.ncbi.nlm.nih.gov/articles/PMC6553583/)
- Visitors wake hibernating bats; flight peaks 1 to 7.5 h **after** the visit. [S](https://academic.oup.com/jmammal/article-abstract/76/3/940/864780) One waking burns 68 days of fat. [S](https://www.merlintuttle.org/resources/disturbance-harms-hibernating-bats)
- Spadefoot tadpoles that eat meat grow bigger bodies and jaws. [S](https://pmc.ncbi.nlm.nih.gov/articles/PMC10050921)
- Crowding can turn a locust social in two hours. [S](https://www.cam.ac.uk/research/news/a-brain-chemical-changes-locusts-from-harmless-grasshoppers-to-swarming-pests)
- Freshly moulted animals are pale, soft and easy prey. [S](https://en.wikipedia.org/wiki/Ecdysis)

**Technology**
- Godot 4.6.3 re-skins a mesh only if it is in view **and** its bones moved. A still sleeper costs no skinning. [R](https://github.com/godotengine/godot/blob/4.6.3-stable/servers/rendering/renderer_rd/storage_rd/mesh_storage.cpp)
- Our docs guess a phone is 6 to 12 times slower than the owner's PC. Published scores say about 3: 3,401 [S](https://www.tomshardware.com/pc-components/cpus/alleged-ryzen-9-9900x-result-puts-amd-on-top-as-single-threaded-cpu-champ-in-geekbench) against 1,108 for a Galaxy A54 [S](https://sammobile.com/news/galaxy-a55-exynos-1480-better-multi-core-performance) = 3.1 [C], heat not counted.
- I ran our own `room_graph.gd` on a mock block of 171 rooms (Godot 4.6.3, one cloud core, not a phone). **One sound to 32 listeners: 70 ms**, two whole frames. Spreading the sound outward once over 50 zones: **0.01 ms** [C].
- The code assumes one hunter: `Game.hunter` in 22 places, 11 files. Every body uses random seed 7, so two would twitch alike [R].

## What it means for AFTERWARD

### Six conditions
| | Cause | Body | Sound (sign with sound off) | Does |
|---|---|---|---|---|
| **Dry** | Dry flat, left alone | Grey, folded small, in its own chair, bed or bath | A dry tick (dust on it) | Wakes only to loud noise, touch, damp |
| **Drifter** | Damp, or loud noise near a Dry one | Swollen, dark, still dressed | Slow breath, slippers (wet prints) | Dozes; up 8 hours a day, repeating one habit |
| **Thin** | Woken by noise | Long, starved, open ears; the child's kind | Hum (scratched frames) | Hunts; starves in 2 to 4 days |
| **Heavy** | A Thin one that ate | Broad, big jaw | Wet chewing (broken frame) | Breaks any door; slow, poor hearing |
| **Knot** | 3 or more crowded in a damp flat | Bodies grown together | Breath in step (sweating door) | Never moves; hears you and calls its stair |
| **Flower** | Starved in a damp place | Gills over wall and door | Silence (orange gills under the door) | Harmless, but its damp rots the loot |

- **One warning for all: when its sound stops, it is listening.** Never vary this.
- **The door tells you.** Read it before opening.
- **Shed skin.** It lies still, its back splits, a soft new body leaves. The empty skin stays. The new one is thicker where you hurt it. If it grew over the ears, it hears worse and feels steps better.
- The clinic's child stays as made: always Thin.

### How you cause it, untold
| You | Later |
|---|---|
| Drop glass on the stairs | Drifters turn Thin |
| Break a window, leave a tap on | Dry ones soften |
| Light a stove | Those near come to the warm wall |
| Leave food, or your pack | One turns Heavy |
| Leave doors open | They meet, and knot |

### Does it balance?
I ran the rules 300 times per play style: 5 floors, 2 stairs, 4 flats a landing, 2 nights between visits [C].

| Player | Awake as you leave | Later |
|---|---|---|
| Quiet | 1 | Almost nothing changes |
| Ordinary | 2 to 3 | 2 to 3 changes per visit |
| Loud | 8 after the first visit, 12 after the second | 22 Flowers by the tenth; the block is dying |

My first draft failed: the block fell asleep and noise made it **safer**. So noise must cost loot: Flowers rot food, paper and cloth.

### While you are away
- One step per game hour, **three nights at most**, however long you stay away. 72 steps took 2 ms.
- At least one trace every return. Nothing you own is lost through absence.
- **No respawns.** Each was somebody. A few walk in if you leave the street door open.

### How fear survives a crowd
- Six "power" within hearing: Thin 3, Heavy 3, Knot 2, Drifter 1. One cap serves fear and phone.
- One hunts at a time; a second Thin one only listens. `director.gd` stays: 75 s of hunt, then 35 s of rest.
- The trace comes before the body. You are never told how many are left.

### Endless movement
Endless variation, yes. Endless actions, no. Eight habits (try a key, wash hands, wait at the lift, rock a cot), posed live on real objects, times ten "manner" numbers (limp, stoop, stride, tremor, pauses). The habit comes from that flat's own story. No baked clips.

### Per frame, phone target (33 ms)
| | Cost |
|---|---|
| Numbers for 32, once a second | 0.03 ms a step |
| Each noise | 0.01 ms |
| Hunter's body | 0.55 ms: 0.09 on PC x 3.1, doubled for heat [C] |
| Three Drifters, 10 times a second | 0.55 ms [C] |
| Sleepers | No bones; breath is a push in the shader |
| Triangles, worst view: 1 near, 2 middle, 3 far | 30k + 16k + 7.5k = 53.5k, 15% of 350k [C] |

### Build order
Sound spread and several hunters · numbers and traces only · Drifters · Heavy, Knot, Flower.
New art: one rigged body, one shed skin, two still sets [J].

**Collision:** our own `FUTURE_VARIETY.md` says "one awake at a time". Make it "one **hunting** at a time".

## What would change my mind / unknown
- No phone has run this. Physics and pixel cost of several bodies are unmeasured.
- If five testers never mention a change between visits, cut to Dry, Drifter, Thin.
- If they cannot name the condition from outside the door, the signs are wrong.
- Warner Bros. holds a patent on ranked enemies that remember the player [S](https://www.goodmans.ca/insights/post/goodmans-ip-blog/warner-brothers-secures-patent-protection-for-nemesis-system), until 2035 or 2036 by press reports. Avoid ranks and promotions. Ask a lawyer.
- I could not open the Last of Us AI chapter or any GDC talk.

## Three ideas nobody asked for
1. **Palm on the door.** Rest a finger on a shut door: the phone pulses once per breath behind it. Two rhythms, two sleepers. Works with sound off.
2. **The street at three in the morning.** From your window, forty far shapes cross towards the block you were loudest in. 40 x 400 triangles = 16k, one draw [C].
3. **Give a friend your block.** 28 residents x 12 numbers x 4 bytes = 1.3 KB [C]. They walk through what you woke.
