# 03 Lives to homes

## The answer
1. Yes, but thin: no simulated people walking about. One page per household, made from a seed, read back as things.
2. Every thing knows whose it is, why it lies there and the hour it was last touched.
3. Never roll dice for what the eye meets first. Deal it from a deck.
4. First block, 10 homes: 150 meshes, 36 hand-laid scenes. 40 homes: 250 meshes, 120 scenes, 6.7 hours at ten minutes each [C: 40×10/60].
5. Infinite homes: no. Forty that nobody mixes up: possible [J].

## What I found
**Real homes**
- Ten identical flats in one block, one camera angle: [ten different lives](https://petapixel.com/2016/01/26/portraits-of-10-different-lives-in-10-identical-units-of-a-communist-era-apartment) [S]. The plan need not change.
- Amount differs most [J]. A study of a London street opens with ["Empty", then "Full"](https://popanth.com/review/the-comfort-of-things-by-daniel-miller) [S].
- One Los Angeles family: [2,260 visible things in three rooms](https://www.metafilter.com/117949/A-Culture-of-Clutter). A crowded fridge door often means [a crowded house](https://newsroom.ucla.edu/magazine/center-everyday-lives-families-suburban-america) [S].
- [29% of US households](https://census.gov/newsroom/press-releases/2024/families-and-living-arrangements.html) are one person [S].
- Pompeii: room names [barely matched the finds](https://bmcr.brynmawr.edu/?p=24248). Cerén: blades sat in the roof thatch, perhaps [away from children](https://exarc.net/issue-2026-2/rev/slicing-past). Maya villages: every household [kept broken things](https://www.researchgate.net/publication/223687851_Where_the_Garbage_Goes_Refuse_Disposal_in_the_Maya_Highlands) [S].
- People understated alcohol by [40 to 60%](https://files.commons.gc.cuny.edu/wp-content/blogs.dir/8305/files/2019/07/Rathje-2001.pdf); their rubbish did not [S].
- Strangers [can read a person from a bedroom](https://pubmed.ncbi.nlm.nih.gov/11902623/) [S].

**Games and generators**
- Shadows of Doubt gives citizens personalities and pasts (war wound, so painkillers). A player: [no sense of that depth in play](https://steamcommunity.com/app/986130/discussions/0/5756210821502109036/). GamesRadar: [motives never complex](https://gamesradar.com/games/simulation/shadows-of-doubt-review) [S]. I found nobody calling the flats identical.
- Project Zomboid rolls [lists per container](https://pz-wiki-modding.github.io/PZ-API-Docs/distribution/procedural_distributions_properties.html), plus house stories with [no major gameplay purpose](https://pzwiki.net/wiki/Randomized_stories) [S].
- ProcTHOR: 1,653 assets, yet [one random number per house](https://raw.githubusercontent.com/allenai/procthor/main/procthor/generation/small_objects.py) sets how its small things differ [R]. That is [Compton's oatmeal](https://ar5iv.labs.arxiv.org/html/2305.02131) [J].
- Talk of the Town, nearest to our idea, runs a town from 1839 to 1979 but computes [10 of 730 half-days a year](https://raw.githubusercontent.com/james-owen-ryan/talktown/master/config/basic_config.py) [R]. Its maker: the good parts lie [buried in dull ones](https://escholarship.org/uc/item/1340j5h2) [S].
- Caves of Qud picks the event first and [finds a cause after](https://pcgworkshop.com/archive/grinblat2017subverting.pdf) [S].
- A November 2026 paper: one AI agent writes the home generator, a second writes checks against real floor plans. [23 seconds a home, against 178 minutes](https://arxiv.org/html/2611.40922) for Infinigen Indoors [S]. That fits how we work.
- Gone Home's family had just moved in, because in a full house [players would miss what matters](https://en.wikipedia.org/wiki/Gone_Home) [S].
- Starfield's [repeated bodies and notes](https://nexusmods.com/starfield/mods/10825) drew complaints and a mod [S].
- After 2,500 pictures, people told a seen object from its near-twin [88% of the time](https://pmc.ncbi.nlm.nih.gov/articles/PMC2533687) [S].
- **Dice fail.** Eight big pieces per home, 100 looks each: half of players meet an exact repeat by home 5 [C: 8,000 simulated runs]. Dealt from a deck: home 101.

## What it means for AFTERWARD
**The page.** People: age, job, body (height, hand, sight), two habits, one love. Home: amount, order, money and its direction, years here, light. Two or three ties to neighbours. One secret. The last day by the hour. A fact that leaves no thing is deleted; a thing with no fact is not placed.

**Steps**
1. Deal people; three in ten live alone.
2. Pick the secret and three events, then their causes.
3. Normal day: everyone gets a hook, a chair, a bed side, a shelf they reach.
4. Last day, until it stops.
5. Who left, with what.
6. Fifty years.
7. Compare the first ten things seen with every home already dealt. Too alike: deal again.

**Eight reasons for a place:** kept near its use, in use, shown, hidden, lost, broken but kept, thrown away, a neighbour's. A ninth: gone, but its mark remains. Rooms carry named places ("under the sink"); each thing takes the best-scoring one. No solver.

**Three to five things out of place per home.** More, and nobody sees them [J].

**A life must pay.** Job decides loot, habit decides hiding place. Nameplate, shoes and post tell you which door to choose. That is what brings the hours [J].

**Neighbours.** Ten homes, about 12 ties [C: 10×2.5/2]: spare key, borrowed tool, feud, affair, cleaner. Each shows at both ends. [58% of US adults](https://www.pewresearch.org/social-trends/2018/05/22/how-urban-suburban-and-rural-residents-interact-with-their-neighbors/) have a neighbour they would trust with a key [S], so hang about five spare keys in other people's homes.

|Kit [J]|10 homes|40 homes|
|---|---|---|
|Big pieces, 8 kinds|40|64|
|Two-hand things|20|30|
|Everyday small|50|60|
|Telling things, 4 per job or love|40|96|
|**Meshes**|**150**|**250**|
|Covers per big piece|4|6|
|Labels|32|64|
|Scenes, 3 a home|36|120|

About 200 single things a home. The rest are masses (a row of books, a heap of laundry) that give up single things when pulled.

**Always by hand:** the child's flat, the first home, every secret, every scene's frame, every sentence. A sentence is dealt once, never again.

**Test on paper first**
- *Whose home?* Four lives, four lists of 25 things, five people. Chance is 25%; pass at 70%.
- *The control.* Same things, shuffled between homes. If nobody can tell, drop the lives and keep the decks.
- *After ten homes:* "Which do you remember?" Pass: six.

**Collisions.** The locked 150 items carry one block, not 40 homes. "Everything individual" holds for cause, wear and label, not for mesh.

## One home: flat 3B
1. Irena, 44, night baker, left-handed.
2. Tomas, 47, bus driver; lost the job in March, told nobody.
3. Lena, 15, clarinet; must not wake her mother.
4. Josip, 79, nearly blind, moved in last winter.
5. Money: fair until March, falling since.
6. Thursday, 16:40, it stops: Tomas "at work", Lena upstairs watering 4B's plants, the others at coffee.

|Thing, place|Cause|
|---|---|
|1 Empty hook, hall|Tomas left in uniform|
|2 Shoe polish, scraped bare|he still shines them|
|3 Bare nail marked 4B|Lena has the key|
|4 Drill marked 2A, behind door|borrowed for Josip's bed rail|
|5 Fridge door, 31 papers|none from the depot since March|
|6 Kettle, handle left|Irena's hand|
|7 Flour sacks as towels|her work|
|8 Two cups, one handle wrapped|Josip's grip|
|9 Pill box, low shelf|Thursday noon empty, evening full|
|10 Nine library café slips, bin|Tomas's real days|
|11 Pawn ticket, good teapot|the picture, May|
|12 Dead toaster, on cupboard|Tomas would fix it|
|13 Sofa, old dents a metre off|moved for Josip's bed|
|14 Bed rail, two wrong holes|Tomas, that drill|
|15 Radio, glue on dial|Josip finds his station|
|16 Crossword, Lena's writing|she reads him clues|
|17 Pale rectangle, nail|the pawned picture|
|18 Button under sofa|he could not see it|
|19 Clarinet, sock inside|mother asleep|
|20 Music stand in wardrobe|quietest place|
|21 School bag, dropped|just home|
|22 Shoes here, slippers gone|she only went upstairs|
|23 Blanket nailed over window|Irena sleeps by day|
|24 Earplugs in egg cup|same|
|25 Letter under Tomas's mattress|the secret|

Upstairs, 4B's door is open, the key in it.

## What would change my mind / unknown
- The control test. I found no study of when homes start to feel the same.
- Which year did it stop? DESIGN.md implies about 2076. Paper tells lives; dead phones do not.
- Family photos need faces we may use, or damp that ate them.

## Three ideas nobody asked for
1. **The stopped hour is a map.** One last day for the whole town. Homes by the river stop at lunch, uphill at supper. Friends compare plates and pill boxes, and find where it came from.
2. **The bin never lies.** Shelves show who they wished to be, bins who they were. Secrets live in that gap.
3. **Your corner is read by the same rules.** A friend enters it and works out who you are.
