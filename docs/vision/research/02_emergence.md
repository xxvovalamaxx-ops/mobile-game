# 02 Emergence: the smallest set of rules that makes stories

## The answer
1. **Start with five rules: Push, Sound, Ear, Air, Home.** All 10 pairs touch. Three exist, two are cheap.
2. Then Load, Wet, Torch: eight rules, 23 of 28 pairs. Fire is ninth, expensive, not now.
3. The four paper rules are four meters on one person. Stories need rules that things use on each other without you.
4. **Keep Noise, shrink Weight, change Light, drop Warmth as a meter** (it becomes Wet).
5. "Nothing scripted" still needs a small director. It may choose *when*, never *what is true*.

## What I found
Pages were blocked, so nearly all is from search extracts. "Rules" is my count of the rules the story used [J].

| Game | Story it made | Rules | What failed |
|---|---|---|---|
| Breath of the Wild | Enemy picks up your metal sword; [lightning hits it](https://kotaku.com/hands-on-with-the-legend-of-zelda-breath-of-the-wild-1781969632) [S] | 2 | Rain only [forbids climbing](https://screenrant.com/breath-wild-2-climbing-less-annoying-weather-botw2/) [S] |
| Dwarf Fortress | Beer spills, cats walk in it, lick themselves, [die drunk](https://www.pcgamer.com/how-cats-get-drunk-in-dwarf-fortress-and-why-its-creators-havent-figured-out-time-travel-yet) [S] | 4 | Hard part: [how and when to tell the player](https://www.lt3.tv/features/dwarf-fortress-interview-gamescom-2026-tarn-adams-talks-cats-20-years-steam-release-and-boatmurdered/) [S] |
| Noita | A falling body breaks a lantern; its oil [burns the player](https://www.gamedeveloper.com/game-platforms/road-to-the-igf-nolla-games-i-noita-i-) [S] | 3 | Not found |
| Far Cry 2 | Your rocket's flame lights the grass [behind you](https://www.pcgamer.com/great-moments-in-pc-gaming-watching-fire-spread-in-far-cry-2/) [S] | 2 | Fire needed a budget: 60 points, 8 a cell, [out after 7](https://jflevesque.com/2012/12/06/far-cry-how-the-fire-burns-and-spreads/) [S] |
| Project Zomboid | One bangs on a door; the banging [calls more](https://pzwiki.net/wiki/Zombie) [S] | 2 | Stocked base, [slower game](https://www.inkl.com/news/project-zomboids-biggest-update-is-here-so-i-gave-my-incompatible-save-the-apocalyptic-send-off-it-deserved) [S] |
| Don't Starve | A burning tree guard [runs into your camp](https://forums.kleientertainment.com/forums/topic/91650-lets-hear-your-best-stories-about-burning-your-own-base-down/) [S] | 2 | Quests: goal reached, [players stopped](https://support.klei.com/hc/en-us/articles/360035456011-Intrinsic-vs-Extrinsic-rewards) [S] |
| Spelunky | A trapped frog explodes by a shop you never saw: [war with all shopkeepers](https://www.gamedeveloper.com/design/fairness-discovery-spelunky) [S] | 3 | Same essay: unfair, because unseen |
| RimWorld | A wife is kidnapped, [then rescued](https://unwinnable.com/2018/11/13/rimworld/) [S] | 3 | Raids follow wealth, so players [stay poor](https://mail.rimworldwiki.com/wiki/Wealth_management) [S] |
| Rain World | Hunting lizards [flee bigger hunters](https://www.metacritic.com/game/rain-world) [S] | 2 | "[Often, it is unfair](https://www.pcgamer.com/uk/rain-world-review/)" [S] |
| Minecraft | A failed pig became the [creeper](https://www.minecraft.net/en-us/article/meet-creeper); four parts became [computers](https://www.minecraft.net/en-us/article/deep-thought) [S] | 1 to 4 | Not found |
| S.T.A.L.K.E.R. | Far-off fights settled by [formula and luck](https://www.gamedeveloper.com/game-platforms/interview-inside-the-ai-of-i-s-t-a-l-k-e-r-i-) [S] | 2 | Unseen, so they added news reports [S, same]. Mostly [gutted](https://tcrf.net/S.T.A.L.K.E.R.:_Shadow_of_Chernobyl) [S]; no maker's reason found. Part 2: [optimization broke it](https://www.destructoid.com/?p=971986) [S] |
| Shadows of Doubt | [Twelve hours of lives](https://www.pressreader.com/australia/edge/20201231/283940295295493) run before you arrive [S] | – | [Samey people and clues](https://startmenu.ie/home/review-shadows-of-doubt) [S] |

**Three patterns [J]**
- **A story needs a carrier**, something that spreads by itself: fire, liquid, noise, a grudge. I found none carried by a meter. One critic called The Long Dark a "[joyless exercise in meter management](https://www.cubed3.com/games/reviews/nintendo-switch/the-long-dark)" [S]; others liked it.
- **Each story used one to four rules.** Adams: no reason for [50 variables](https://www.gameaipro.com/GameAIPro2/GameAIPro2_Chapter41_Simulation_Principles_from_Dwarf_Fortress.pdf) unless all matter [S]. Zelda has [three rules](https://gamesbeat.com/the-legend-of-zelda-breath-of-the-wild-makes-chemistry-just-as-important-as-physics/): elements change materials, elements change elements, materials never change materials [S].
- **Unseen simulation is worthless.** Sylvester says so of [BioShock's and Ultima Online's animals](https://tynansylvester.com/2013/06/the-simulation-dream/) [S].

**In our code [R]**
- The world cannot start a story. A falling thing counts as noise only if you caused it (`loose.gd`, `_emit`). The house's creaks and gusts never reach `NoiseBus`. Only doors always count.
- Push (`hands`) is off by default.
- Wind changes hearing, but moves no door.
- No rule reads `flammable`, `warm` or `conductive`.
- A new run wipes the old one. "Later visits" then moves four in ten things by dice, without a cause.

## What it means for AFTERWARD
| Rule | One sentence | State |
|---|---|---|
| **Push** | What pushes has newtons, what stands in the way holds newtons, and the greater wins | Exists |
| **Sound** | Every contact is as loud as it was hard, and travels through what is open | Exists; let everything count |
| **Ear** | It walks to where a sound was, never to where you are | Exists |
| **Air** | A gust enters by whatever is open to the sky and passes only through open doors | Cheap |
| **Home** | Nothing resets, except what the child puts back | Cheap |
| **Load** | What you carry is heard in every step | Cheap |
| **Wet** | Water swells wood, makes floors slippery, and makes you shiver aloud until dry | Cheap |
| **Torch** | Light is wound by hand, and winding is heard | Cheap code, new hand work |
| *(Fire)* | *It eats what burns, from a fixed budget* | Expensive; strains the locked one-shadow-light rule |

**Home is the find.** The save already lists what moved and where it was built. Putting a thing back means deleting one line. Six things a visit, barricades first [J]. A room it cannot push into stays yours: a safe corner, earned.

**Who touches whom** (E exists, C cheap, X expensive)

| | Sound | Ear | Air | Home | Load | Wet | Torch |
|---|---|---|---|---|---|---|---|
| **Push** | E chair scrapes | E it heaves at your chair | C gust slams a door left ajar | C your barricade is back round the table | C pack holds a door | C swollen door needs a shoulder | E dragging turns the beam away |
| **Sound** | | E bottle draws it upstairs | E you cross glass in a gust | E your old glass crunches under it | C heavy steps carry | E puddle betrays you | C winding calls it |
| **Ear** | | | C a slam calls it off you | C the toy you moved is back | E your pack lies in its nest | E wet prints show its way | none: blind |
| **Air** | | | | C door left open: leaves in the hall | none | X window left open: soaked room | C dust in the beam drifts to the way out |
| **Home** | | | | | C dropped jars stand shelved | none | C clean shape in the dust: something is gone |
| **Load** | | | | | | none | none |
| **Wet** | | | | | | | E ripples in the beam: someone walks |

From our own sound numbers [C]:
- Load: +1 loudness per kilo above 3. With 12 kg a walk rises from 20 to 29, heard at 11.4 m, not 5.5 m.
- Winding at 14 is heard at 2.7 m while it wanders, 4.2 m while it listens.

**One chain, five rules, no script:** You prop the exam room open and leave the street door open. A gust slams the ward door. It goes up to look. You reach the kitchen. It comes back and returns your chair to the table. Now a shut door stands between you and the street.

**The owner's four**
- **Noise: keep.** Every other rule pays into it.
- **Weight: shrink.** Heard in the step. Show no kilos.
- **Light: change.** Against a blind child, a battery is only a timer. Makers rate alkaline cells for [5 to 10 years](https://data.energizer.com/pdfs/alkaline_faq.pdf) [S]; ours are fifty. In Amnesia: The Bunker the [wound torch is loud](https://www.siliconera.com/?p=966588) [S].
- **Warmth: drop the meter.** Keep wet or dry, visible breath, shivering. It never kills.

**Hidden hand: how much?**
Pure simulation bores: the creature idles in the wrong wing. Left 4 Dead holds a peak 3 to 5 seconds, [rests 30 to 45](https://github.com/yoheinakajima/simgrammar/blob/main/data/sources/src-booth-2009-ai-systems-l4d.yaml) [S], and changes [pacing, not difficulty](https://compendium.tallmove.com/systems/ai-director) [S]. Alien's director knows where you are; [the alien must find out](https://www.gamedeveloper.com/design/the-perfect-organism-the-ai-of-alien-isolation) [S]. Some players still [saw collusion](https://gamestudies.org/2002/articles/jaroslav_svelch) [S].

Five laws [J]:
1. It never spawns, teleports, sharpens senses or touches loot.
2. It acts only through things you can hear. Today it secretly weights rooms. Let it time a gust or a creaking beam instead; the creature goes because it *heard*.
3. It reads time and distance, never your loot (RimWorld's trap).
4. One nudge per 90 seconds, only after 38 quiet ones.
5. Log every nudge. If over a quarter of meetings start with one, the rules are too weak.

## What would change my mind / unknown
- Nobody has played. Ask five players "what happened?" If fewer than three tell a three-link chain, the rules are too hidden.
- If tidying annoys people, limit it to family things.
- Phone cost: unmeasured.

## Three ideas nobody asked for
1. **Hear it as it heard you.** After a catch: black, eight seconds, your own noises from its ears, in order. It explains the catch and is worth sharing.
2. **Dust remembers.** Whatever is moved leaves a clean shape. You read what the child, or a friend, took.
3. **Pigeons.** Your beam wakes them; they burst out loudly. Light gets a price though the child is blind.
