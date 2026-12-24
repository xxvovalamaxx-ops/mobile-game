# AFTERWARD: the whole game

**In one line:** somebody is asleep behind every door. Rain wakes them wrong. Find out who they were, and wake them first.

You can play a paper version: open [`toy/index.html`](toy/index.html) in a browser.

Marks: **[T]** measured with our own small programs. **[J]** judgement. No person has played any of this, and nothing here was tested on a phone.

## 1. What happened

The truth is fixed. The game never tells it. Every line can be worked out from things you can hold.

| What happened | How you could know |
|---|---|
| The water ended. A body dried slowly, in salt and shade, does not die. It waits | Falling rings in a bath. A scale by a small bed. Salt in a sheet |
| Nobody could carry water for two. One hot evening the strong left to fetch it | Coats still on the hooks, walking shoes gone. A clean ring under the sink where a bucket stood |
| Each sleeper was left a glass, upside down and empty, for the hand that came home | Dusty outside, clean inside |
| The rain came first, through roofs | A stain over an empty bed. Split skin on the sheet. Wet prints going out |

**One rule, and a player can test it with one drop:**

> Water on the skin wakes the body. Water in the mouth wakes the person.

On a finger, the hand grips and the eyes stay shut. On the lips, the eyes open. Pour carelessly and you have made a creature for ever.

So every monster is somebody the rain reached first. No virus, no villain. They come to the door because somebody is finally home. You are the wrong somebody.

- **Never touched by rain:** can wake whole, and stays.
- **Already rained on:** can have one minute as themselves, then rests for good.

**You and your friend were put in, and that is it.** No backstory for you, ever.

### The boy in the clinic
He was the last one awake. He locked his little sister in the storeroom, in the linen box, and hung up the key. Then the rain got to him. He searches for her every night, in every room but that one.

You will choose the storeroom to sleep in, because it locks and he does not go there. Your bed is on the box.

*Today's build already does this:* he does not wander into the storeroom until you unlock it (`src/world/building.gd:208`, `:1106`). The exam room cannot be the place: it has a hole in its outer wall and a drip.

The two orange growths by the clinic door, there since your first minute, each have a hand round a bucket. The parents did come back.

**The first ending.** You fill his glass from the bucket on the step and wind the music box. He takes one mouthful and opens his eyes. He pushes the glass away, walks to the storeroom, lifts your bed, opens the box and holds the rest to her lips. Then his minute is up. In the morning small prints lead down the valley, and beside him stands the glass, upside down, wiped clean.

## 2. The monsters

| | How it got so | What it does |
|---|---|---|
| **Dry** | Nothing reached it | Sleeps. Can be saved |
| **Drifter** | Rain | Walks one habit from its life |
| **Thin** | Called out by noise three times | All ears. Skull split open by wet orange frills. Hunts |
| **Heavy** | Found food, perhaps yours | Breaks doors, hears badly |
| **Knot** | Several slept in one wet room | Fills a corridor |
| **Flower** | Starved in the wet | Only the growth is left |

- The orange growth is a clock: the more of it, the longer the rain has had them.
- **You cannot kill them.** You can block, shove, trap, dry and outsmart them.
- Shut one in a warm dry room and it folds up again. That is your weapon.
- One hunts at a time. The rest live there.
- **The sign.** Every family agreed on a sign so the sleeper would know them: a tin lid, two boots stamped, one string plucked. It opens a sleeper's mouth, and it stops the creature it belonged to. Knowledge is the weapon. You do it out loud, so whatever hunts hears it too.
- **The nurse** (tall, grey, no mouth, torn blue dress, too many eyes) is not one of these. She keeps her own house later.

## 3. Why somebody plays another evening

1. **Search a home.** Everything in it belonged to somebody. Take what closes a hole: oilcloth from a table, a wardrobe door, wax, tin. No recipes. A thing that stops water stops water.
2. **Know them.** Two objects and a neighbour give you the sign.
3. **Wake them.** One clean glass a day. They stay behind their door: a lit window, smoke, a plate on your step. Never a face.
4. **Rain.** About one night in three, and you see the clouds the day before. **You are awake for it**: pots, wedges, your thumb on the door, the phone shaking in your hand. They feel warmth, so every window you lit brings more of them.
5. **Next house.** Some come from across the road. You do not know their sign. The key in the pocket says which door does.

A dry night is quick: you sleep, and in the morning **one clear trail** leads from something you did to your bed. Everything else is there for whoever walks past it.

| Hour | The want | What you tell a friend |
|---|---|---|
| 1 | One room that shuts | "Wet footprints came to my door and turned round." |
| 5 | That armchair, before the rain | "I left it on the stairs. In the morning somebody was sitting in it." |
| 20 | Who was she? | "She was on top of me. I rattled a tin lid and she stopped." |
| 100 | A street with its lights on | "Seven windows. I lost one last night." |

New houses keep being added. Old ones never refill.

## 4. The rules

**Open** everything travels through what is open. **Push** the stronger push wins: hand, wind, body, chair. **Sound** as loud as the knock was hard, whoever made it. **Ear** they go to the sound, not to you. **Water** runs down, swells wood, wakes sleepers. **Warmth** dries, and draws them. **Load** what you carry is heard. **Body** dry sleeps, wet walks, noise makes hunters, food makes them heavy. **Habit** each repeats one thing from its life. **Stay** nothing resets.

And one law: **no mark, no event.** What leaves no trace does not happen.

Lives come first and things second. The game makes the people (work, love, a secret, a neighbour, the last hour), and their things follow. No dice on shelves. Each phone gets its own people, so nobody can post the answers. The first house is the same for all.

## 5. What was measured

**The loop, 300 houses, 20 nights, about 6 people to save. Played by simple programs. [T]**

| Player | Lit on night 6 | Lit on night 20 | Lost to rain | Nights something got into the bedroom |
|---|---|---|---|---|
| Reads homes, wakes people | 4.4 | 2.9 | 0 | 0.5 |
| Does nothing | 0 | 0 | 4.0 | 2.7 |
| Only loots, ordinary care | 0 | 0 | 5.4 | 10.1 |
| Only loots, carelessly | 0 | 0 | 5.7 | 16.7 |

**Does one act matter?** Same house, same luck, one act changed. How often the *rest* of the house is different within three nights. **[T]**

| | First evening | From night 6 |
|---|---|---|
| One door left open instead of shut | 5% | 32% |
| One dropped jar | 10% | 46% |
| Armchair left on the stairs | 7% | 32% |
| Your stove lit | 28% | 83% |

**Lives.** Four fresh AI readers told real homes from mixed ones 40 times in 48. In the clean round they knew all 8 real homes, usually with the work, the love and the secret. They got ages badly wrong, and a smaller AI scored no better than chance. **[T]**

**What the numbers say is still wrong**
- The first evening is too quiet. One open door changes almost nothing until the house has woken up. Night one needs one thing already walking.
- The good player slowly loses. From night 6 the wet street wins more than they save. They need something that grows with the lit windows. A neighbour who holds their own door is a start.
- The programs do not hold the door. A person will, so the last column is too harsh.
- **All of this is a table of text.** It has no walls, no light, no sound. One flat of the real game took about a day and a half of parallel work.
- Three earlier versions of these rules failed: rain woke everybody whatever you did, noise left no sign, and winning made every morning empty.

## 6. The owner's words, checked

| You said | The player gets | |
|---|---|---|
| Play for hours | People to save, a home that leaks, rain | the aim, unproven |
| A lot of loot, a lot of places | Four homes, then ten, then forty, with a shop and a school among them | partly |
| Infinite loot | Endless loot is what makes looting dull. Finite, and all of it useful | **no** |
| Every asset individual | Its own owner, place, wear, reason. Shapes repeat | partly |
| Better graphics than 7 Days | Night, one torch, real decay. 0 of 12 pictures passed for photographs | not yet |
| Rules to everything, nothing scripted | About ten rules. By hand: the truth, the sentences, some scenes. Today's build also has a hidden director that steers the hunter towards your part of the house | mostly |
| A living game, full by itself | The house lives while you sleep. The street only sends its people when it rains | partly |
| A door different every time | Rust, damp, wind, your thumb | yes |
| Many zombies, living, mutating | Somebody in most flats. What you do changes them. A houseful, not a horde | mostly |
| Every apartment its own life | All different, no repeats inside a house | yes |
| Break anything, take anything, the grass | Anything you can hold, doors, glass, rotten wall. Not every wall. Grass hushes a floor | partly |
| Infinite animations | Bodies posed live on real objects. About eight habits, ten manners | partly |
| You and your friend | Hand over the phone, then send your house by link, then two at once | in steps |
| What happened, who are they | Section 1 | yes |

## 7. The order, with a way to fail each step

| | Build | Go on only if |
|---|---|---|
| **This week** | Nothing. Five strangers, headphones, today's phone build, wipe the save between them. One real phone | 3 of 5 want another go unasked. 30 frames a second after ten minutes |
| **One Night**, about 7 days | See below | 3 of 5 sleep a second night unasked. 3 of 5 explain a mark correctly |
| **One stair**, 6 to 14 weeks | Four homes, water, mending, signs, one rainy night awake, your house by link | 10 people match 4 lives to 4 homes, 2.5 right on average (guessing gives 1). 35 of 100 return next day |
| **One house**, 12 to 30 weeks more | Ten homes, several bodies, the boy's ending | 6 of 10 homes remembered next day, without help |
| **The street**, a year or more | Forty homes, winter, two at once | Pairs already swap houses |

Weeks are guesses. With five testers, a game only 40% of people like still passes one time in three, so watch faces, not only the count.

**One Night, exactly**
- **Home:** the storeroom. Door, lock and key exist.
- **The door:** today he unlocks any locked door (`src/hunter/hunter.gd:557`), so a chair must hold it. That needs "Free hands" on (`src/core/extras.gd:17`).
- **Sleep:** black screen, 45 seconds, only sound. The real hunter walks to what you left open.
- **Morning:** "heavens" on (`extras.gd:20`), then set the hour.
- **Three marks that last:** prints, doors, the chair. Prints fade after 15 seconds today (`src/world/water.gd:20`).
- **No end screen.** A log of what really caused each mark, to check what testers say.
- **Not in it:** water, signs, the box, the ending, a new room, new pictures.

## 8. What this changes in our documents
- "Nothing explains the fall" becomes "nothing *tells* you".
- "They never came back" becomes false.
- The year is never printed. `src/world/heavens.gd` starts on 5 October 2126. The things in the rooms look like the 1970s.
- Batteries as loot: after fifty years all dead. The torch is wound by hand, and winding is heard.
- "Add, never replace" needs one exception: the end screen after a visit goes.

## 9. How it most likely fails
1. People see wet prints and never connect them to the door they left open. Then the rules look like dice.
2. On a bus it is slow, not frightening.
3. Homes made by rules look made by rules.
4. "One stair" gets built before five strangers have played.

## 10. The one question only the owner can answer
"A simulation" was read as *a world that runs itself on real rules*. Nobody in the story is inside a computer.

If it was meant literally, [story C](stories/story_c.md) is ready: a shelter drill killed the town, and the creatures are a machine's guesses at people, made from their rooms. It is clever. It is weaker, because "none of it was real" is the ending players forgive least. **[J]**

## Where it comes from
[`research/`](research) holds fourteen reports. Most web facts there come from search summaries, not from the pages themselves. [`stories/`](stories) holds three stories, [`designs/`](designs) three whole games, [`critics.md`](critics.md) what four AI critics said against it, [`toy/`](toy) the programs.
