# First-person horror on a phone: what the best do, and what AFTERWARD should do next

Sureness: **A** = I read the source (primary, or the page itself). **B** = I read a secondary article or one reviewer. **C** = search summary only; check before relying on it.

## (a) What the best do

**Camera, body, hands**
1. Bob and shake should be reducible, field of view adjustable, horizontal and vertical sensitivity separate. [Xbox guideline 117](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/117) A
2. Frictional spent about a week on doors: grab them anywhere, they stay where left, drawers stop when you stop. [Frictional](https://frictionalgames.com/?p=813) A

**The hunter**

3. Alien: Isolation splits a director that knows where you are from an alien that must find you. [Thompson, from Creative Assembly's Bray](https://www.gamedeveloper.com/design/the-perfect-organism-the-ai-of-alien-isolation) B
4. Its menace gauge rises with walking distance and sight; at the peak the alien is pulled away. (same) B
5. New behaviours unlock as you play, never because you died. (same) B
6. Testers were scared when they saw it, anxious when they lost track of it, so it is shown less. [Al Hope](https://www.gamedeveloper.com/design/fear-in-unpredictability-i-alien-isolation-i-s-brand-of-survival-horror) B
7. The Last of Us: gameplay sounds are separate from audio; Infected hear about six times better than humans, but worse while unaware. [Botta, Game AI Pro 2](https://www.gameaipro.com/GameAIPro2/GameAIPro2_Chapter33_Infected_AI_in_The_Last_of_Us.pdf) A
8. Safe crouching made Infected feel harmless, so noise follows speed: near them you must slow down. (same) A
9. Standing still is not safe either: you emit an unheard, very short-range breath. (same) A
10. They become visibly agitated before they find you. Features players could not read were cut. (same) A
11. Grip: fear of lost progress is fragile, practice drains fear, monsters should be rare, and doubt about consequences lasts longer. [Frictional](https://frictionalgames.blogspot.com/2014/10/thoughts-on-alien-isolation-and-horror.html) A
12. SOMA: too mechanical and players optimise it; too random and they learn nothing. [Game Developer](https://gamedeveloper.com/design/the-tricky-design-problem-of-i-soma-i-s-memorable-monsters) B
13. The Bunker: one unscripted monster; codes and items move every run. [Superjump](https://superjumpmagazine.com/the-making-of-amnesia-the-bunker) B
14. Its bait-laying trick was cut: a cleverer beast was out of character. [Escapist](https://www.escapistmagazine.com/amnesia-the-bunkers-monster-used-to-be-an-even-bigger-nightmare/) B
15. Capcom eased Village's tension after hearing RE7 was too scary to play. [VGC](https://videogameschronicle.com/news/resident-evils-producer-says-village-was-balanced-based-on-feedback-that-re7-was-too-scary) C
16. A Quiet Place was faulted for noises that did not match their risk, and a meter that nannied. [Noobfeed](https://noobfeed.com/reviews/a-quiet-place-the-road-ahead-review) B, one reviewer

**Systems**

17. The Bunker's doors have several solutions; the forceful one is loud. [PlayStation Blog](https://blog.playstation.com/2023/06/01/amnesia-the-bunker-launches-june-6/) A
18. Zelda's "chemistry": elements change materials and each other; materials do not change materials. [GamesBeat](https://gamesbeat.com/the-legend-of-zelda-breath-of-the-wild-makes-chemistry-just-as-important-as-physics/) C, reports differ

**Touch**

19. Stick appears where the thumb lands, camera is direct drag, buttons at least 44 pt, unused controls hide. [Apple](https://developer.apple.com/design/human-interface-guidelines/game-controls.md) A
20. Alien on iPhone: 4.5/5; every control can be moved and resized; one review complains of accidental sprinting. [App Store](https://apps.apple.com/us/app/alien-isolation/id1573029040) A
21. A critic gave that port 3.5/5: touch mostly fine, but a 20-hour campaign does not suit a phone. [148Apps](http://www.148apps.com/reviews/alien-isolation-review/) A
22. Android: less vibration is better; avoid one-shot buzzes. [Google](https://developer.android.com/develop/ui/views/haptics/haptics-principles) C. Godot 4.6's `vibrate_handheld` is exactly that one-shot. [Source](https://raw.githubusercontent.com/godotengine/godot/4.6-stable/platform/android/java/lib/src/main/java/org/godotengine/godot/Godot.kt) A
23. Gyro aim: a plain ratio, no forced smoothing, instantly suspendable. [Jibb Smart](https://gamedeveloper.com/design/the-absolute-basics-of-good-gyro-controls) A
24. Teach inside play; written help is optional. [Apple](https://developer.apple.com/design/human-interface-guidelines/designing-for-games.md) A

**Selling without ads**

25. Alien: two missions free, then one $14.99 unlock (link 20). A. RE7: free opening, $19.99. [TouchArcade](https://toucharcade.com/2024/06/11/resident-evil-7-iphone-15-pro-price-unlock-dlc-ipad-m1-preorder/) C
26. Village on iPhone: about 370,000 downloads, 5,700 buyers (1.6%); a rival estimate says 34,000 buyers. [GameDev Reports](https://gamedevreports.substack.com/p/appfigures-and-appmagic-ios-ports?open=false) C
27. Beholder ($4.99) added a free try-and-buy version: over five times the revenue, same 4.7 stars; its publisher finds original games hard to sell above $5. [PocketGamer.biz, 2017](http://www.pocketgamer.biz/creative-mobile-premium-success-beholder-android/) A
28. Google Play trials: kept progress is the biggest driver of buying; timed trials lock without warning the game. [Google](https://developer.android.com/games/distribute/game-trials) A

**My reading for price:** free opening, one unlock around $5 to $7, progress kept. End the free part at a story point; Google's timed trial runs on wall-clock time and breaks our "no timers" rule.

## (b) Where AFTERWARD stands

Already at the level of the best: floating stick, direct-drag camera, the hum that stops, imperfect guessing, no reload on being caught, being heard overhead before being seen.

Distances are calculated from `room_graph.gd` for open air, not measured in play.

| Mechanic | Now | Best | Gap |
|---|---|---|---|
| Running | Stick at 92% runs (`player.gd:272`); full reach is about 6.5 mm (`hud.gd:15`) | Deliberate, adjustable | Pushing to the edge raises your range from 5.5 m to 20 m |
| Crouching | Noise ×0.55 (`player.gd:378`) | Slow down when near | Never heard while it wanders; 0.5 m while it listens |
| Standing still | Silent (`player.gd:447`) | Short-range breath | A corner is perfectly safe |
| Hold still | Always armed, up to 30 loud (`player.gd:458-461`) | [Until Dawn](https://www.gamereactor.eu/?p=23513): chosen moments only (C) | A hard jolt on a bus is heard 12 m away |
| Doors | Weight and stiction good (`draggable.gd:238`); buzz only on grab (`player.gd:521`) | Feel it in the hand | Thumb cannot feel "too fast" |
| Pacing | Menace only lengthens the rest afterwards (`director.gd:31,40`) | Peak forces retreat | Only your silence ends a hunt; no upper limit |
| Learning | Hears 8% better per catch (`hunter.gd:131`) | Never from deaths | Punishes the struggling player |
| Variety | `ambusher`, `light_reaction` never read (`hunter_genes.gd:10-11`) | Behaviours unlock | One pattern to learn |
| Caught | Black in 0.22 s (`main.gd:314`) | A seen, varied moment | You never learn what took you |
| Wind | Gusts are only decoration (`building.gd:1971`) | Rules combine | Free system unused |
| Replay | Fixed seed (`building.gd:107`) | Items move | Second run is identical |
| Saving | None (`DESIGN.md:127`); pauses on focus loss (`overlays.gd:296`) | Autosave | A phone call can cost the run |
| Comfort | Motion on/off (`overlays.gd:228`); view fixed at 62° (`player.gd:90`) | Sliders | `mirrored` (`hud.gd:43`) has no setting |

## (c) Do next

Numbers are my starting points, not values taken from other games.

1. **Make running deliberate.** `hud.gd`, `player.gd`. The ring edge (72 units) is top walk, 2.5 m/s. Run only beyond 97 units for 0.12 s; stop below 83. One tick on entry. *Test:* finger at 80 units never exceeds 2.5 m/s; at 105 reaches 3.9. Five people walk three minutes: no accidental runs.

2. **End crouch immunity.** `player.gd:378`, 0.55 → 0.8. Full crouch speed is then heard at 1.7 m while it listens, half speed at 0.7 m, and almost never while it wanders. *Test:* assert those distances; update the noise table in `DESIGN.md`.

3. **Wind hides you, loot betrays you.** `hunter.gd` `threshold()`: add 7 × `gust`. Walking range falls from 5.5 to 2.3 m, fading over 4.5 s. Start the sound 0.8 s before the effect. `player.gd` `_footsteps`: +1.5 per glass item carried, at most +6, unless crouched (walking then carries 8.4 m). *Test:* same step ignored at gust 1, heard at gust 0; see whether players start waiting for wind unprompted.

4. **It can hear you breathe.** `camera_motion.gd` exposes `_winded` and signals each out-breath; `player.gd` emits 5 at rest, 7 in fear, 16 winded. Heard at 0.1 m and 1 m (listening), and 3.6 m (wandering). Existing recovery takes 9 s. Play it to the player only when winded or tension is above 0.6. *Test:* still at 0.8 m, afraid, a listening hunter hears you within 3 s; at 2 m it does not. Recheck the standing-still test, `run_tests.gd:398`.

5. **Feel doors in the thumb.** `draggable.gd`, `game.gd`. A tick every 0.08 rad or 2 cm, at least 50 ms apart: faint (0.15) below `quiet_speed`, rising 0.3 to 0.8 above it; latch 0.6. Use Android's predefined tick and click through [JavaClassWrapper](https://github.com/godotengine/godot-docs/blob/master/tutorials/platform/android/javaclasswrapper_and_androidruntimeplugin.rst), falling back to `vibrate_handheld`. *Test:* sound off, four of five people open a door below loudness 10 by their third try.

6. **Give menace a ceiling.** `director.gd`. At full menace, with no player noise above 15 for 4 s, it leaves for the farthest room and rests 35 s. Hard limit: 75 s of pressure, unless within 3 m. Also add menace (1/25 per second) while it wanders within 6 m. *Test:* ten simulated minutes: no hot stretch over 80 s, contact every 40 to 120 s.

7. **Hold still only when it matters.** `player.gd:447`. Arm only while it listens or searches within 6 m walking. Cap 30 → 16. Ignore 0.35 s after a look swipe. *Test:* walk about with the phone: zero flinches unarmed.

8. **Show the catch.** `main.gd:304`. Turn to its face 0.35 s; hold 0.9 s at 0.45 m while the hum starts; black 0.2 s; 1.6 s of being dragged; wake outside. Later catches: 2.5 s in all, and different. With camera motion off, keep today's cut. Needs the finished creature. *Test:* frames at 0.35, 0.8 and 1.2 s; ask players what took them.

9. **Learn from success, not failure.** `hunter.gd:131`: remove the catch bonus. It tires of decoys: from the third thrown thing on, it searches there half as long (instinct, not cunning; see 14). Use `ambusher` at 0.25: silent for 12 to 20 s in a neighbouring room, one audible breath every 4 s, at most once per 3 minutes. *Test:* hearing unchanged after three catches; never ambushes in your room.

10. **Save and resume.** New `src/core/save_game.gd`, called from `overlays.gd:296`, on room change, and every 20 s: positions, pack, doors, hunter, clock, seed. Resume paused, hunter at least 8 m away, 3 s grace. *Test:* kill the app 20 times; never lose more than 20 s.

11. **A changed building each run.** `building.gd:107`. First run keeps today's seed, so the opening stays directed. Later runs get their own seed: three key spots, 40% of container contents swapped, one door stuck. Use a separate generator from the decoration; do not move walls (the light bake breaks). *Test:* 50 seeds headless: key reachable, exit possible.

12. **Comfort and reach.** `overlays.gd`, `camera_motion.gd:10`, `player.gd:190`. Sliders: motion 0 to 150%; view 55 to 75° (default stays 62, about 106° wide on a 20:9 phone, because the pictures are graded there); vertical sensitivity 0.5 to 1.5; left-handed switch. Turning round now takes about 71 mm of thumb. Add a turn boost: ×1 below 400 units/s, up to ×1.8 at 2,400, default half. *Test:* at full boost one 40 mm flick turns about 180°; slow aim unchanged.

**Leave out for now:** gyro aim (it fights hold still, and nothing needs precise aim), a lean button (the HUD is locked), fire.

## Could not verify

- No study found of head bob or field of view on phones; those numbers are judgement.
- No published touch-look curve found; item 12's boost needs an A/B test.
- No developer source for noise in R.E.P.O., Lethal Company or Phasmophobia, nor on Outlast's lean.
- Typical phone sessions: summaries conflict (about 5 to 18 minutes). I used none of them.
- Sales figures are third-party estimates. Nothing here was run on a phone.
- Most pages were read through a summarising tool; The Last of Us chapter was read as text.
