# AFTERWARD: what happened, and the rules it left behind

> The story as people lived it, with the kin and the drawings, is in [WORLD.md](WORLD.md) and `world/index.html`. This file is the longer note behind it.

## In one sentence
We cured organ rejection. The cure spread. Now no body knows where it ends.

## Why anyone understands it at once
Everybody knows a transplant can be rejected: your body looks at the new heart and says **no, this is not me**.
That "no" runs all day, in every finger, against everything that is not you. It is the only border you have.
We switched it off.

## Why it could happen
- A transplanted organ is attacked by the body's own defences. People take medicine for life to hold them back. True today.
- Two injured comb jellies put side by side overnight become **one animal**, with one heartbeat of muscles and one gut
  (Jokura and others, *Current Biology*, October 2024). They seem to have no way to tell self from other.
- A cancer in dogs, and another in Tasmanian devils, travels from body to body as living cells: a piece of one animal that
  died long ago, still alive in others. True today.
- Mothers carry living cells of their children for decades. True today.

Put the four together and you have the story. No lab monster, no rage, no undead.

## What happened
**Welcome.** A clinic treatment, one small injection. It was no drug: it was living cells from one donor, the only person
ever found whose cells no body refuses. They settle in and teach your body to say yes. Any heart, any donor.
Nobody died waiting any more. It was the best thing people ever made.

It was alive, so it moved. A kiss, a towel, a glass of water.

**First it was rings that would not come off.** A plaster that had to be cut out. A cat asleep on a lap.
**Then a boy fell asleep on his father's chest.**
**Then it was everyone who loved anyone.**

No fever. No pain. Nobody turned on anybody. It felt like being held.

The last order was: *do not touch, do not hold, shut your door. If someone you love is knocking, do not open.*
Those who obeyed died alone behind their doors, and that is why the rooms are untouched. Those who opened are still here.

**Fifty years in the dark.** They are hungry. They grow together, they come apart, pieces walk off, every copy has mistakes.
Nobody planned what they became. It is what life does when nothing says no.

## Who they are
People call them **kin**. They are not evil and not dead. A kin that comes for you is not trying to kill you.
**It is trying to hold you.** That is worse.

## What a door means
A shut door is the last thing left in the world that says no. The whole game is played on that line.

## Who you are (the end of the film, and the thread through the game)
You find a tissue reader in the clinic. It tells you who a kin used to be: *Marsh 34, Beck 19, Okafor 13*.
Every one of them, whatever it is, has the same last line: **not on any list, 2 %**. The same person, in all of them.
In the end you put your own finger in. **Not on any list: 100 %.**
You are the donor. They are not hunting a stranger. They are the only family you have left, and all of them have a little of you.

## Not a copy
| | The cause | What it does to people |
|---|---|---|
| The Last of Us | a fungus takes the brain | you are gone, it drives you |
| Resident Evil | a company's virus | you are a weapon |
| Dead Space, The Flood | something from space uses corpses | you are material |
| **Afterward** | **a cure we wanted** | **you are still there, and so is everybody you touched** |

## The rules. This is all that is written; the rest happens
1. **What touches, joins.** Two that lie against each other long enough are one afterwards.
2. **You become what you eat.** An arm, an eye, a habit.
3. **Every copy has mistakes.** Most are useless. Some are not.
4. **A piece that comes off can walk.**
5. **Nothing is free.** Every arm and every eye costs food. Whoever cannot pay, dies.
6. **Wet and dark is where it goes fast.** Dry, cold and light slow it down.
7. **A shut door makes two worlds.** What lives on either side stops being the same.
8. **The body remembers.** What a family's bodies did best is born into the next one.
9. **You are in it too.** Your light, your noise, your leftovers, your doors, and your blood.

Nowhere in the code is there a list of monsters, a day plan, or an order what to do.

| Rule | Where it lives in `life.js` |
|---|---|
| 1 | `join()`, `P.hold` |
| 2 | `absorb()`, `P.absorb` |
| 3 | `breed()`, `P.mut`, `P.step`, `P.jump` |
| 4 | `breed()`: the young one is paid for with the parent's own flesh |
| 5 | `T.upkeep`, `P.basal`, and meat never gives back more than went into it |
| 6 | `moist`, `rot`, `light`, `hot` in `breed()` |
| 7 | `w.doors`, `act.door()` |
| 8 | the inherited nerves, `brain` |
| 9 | `act.door / feed / light / flood` |
