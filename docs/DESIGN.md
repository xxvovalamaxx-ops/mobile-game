# AFTERWARD - design record

Working title. This file is the source of truth for decisions. Short on purpose.

## The hook
You, from today, are put down a hundred years from now. It all ended fifty years ago, and nobody has touched
anything since. You walk into ONE overgrown building and get shivers.
No scripted scares: a living thing that hears, objects that make noise, and your own thumbs.

## AS IS: the rule for the whole world (owner, 22 December)
"It is literally like you took a random building from a real-life apocalyptic world, as is, and put it into a game.
This is the reference for the whole world." The owner's 15 pictures are that reference, for every room and every place after it.
So nothing looks designed: things lie where fifty years left them, no surface is clean or flat or of one material, every bit of
decay has a cause, sizes and construction are real. In short: it must look like a scan of a real ruin. Full rules: docs/swarm/WAVE4.md.

## The feeling (owner, 23 December 2026)
"Like this world was just put there from real life into the phone." Not a game look and not a filter: a real place, as a phone camera carried in at two in the morning would show it.
**Ask of every texture, light, sound and rule: if a real person stood here at 2 AM with freezing hands and one dying torch, would this make them hold their breath?**
- **Ordinary dread.** Nothing screams or jumps out. Rooms stopped mid-errand: keys in a bowl, shoes in a row, dishes drying, laundry half folded, under fifty years of dust, plaster and ivy.
- **Night.** `src/world/night.gd`: the sky gives next to nothing, the torch and what the walls throw back give the rest. No fill light, no milky haze. The dark is not zero either: in the owner's
  night pictures (`look_targets/owner_23` to `25`) it lies at 2 to 5 % with a sensor's grain, the lit part near 45 %. Measure new views against them.
- **The torch.** One soft, slightly uneven beam with no ring in it (`tools/gen_cookie.py`). The hand and the torch's body stay in shadow with a faint rim.
- **Wet matter.** Stone soaked dark, thin water in the low places, swollen matte wood that never shines like plastic.
- **Cold, small and loud.** Every sound you make feels like a mistake. Rain and wind are your cover, silence is the warning.
- **The creature** is a blind, damp, breathing mistake living where it used to be at home. Mostly you hear it, or see something pass a door frame.

## Locked (do not re-litigate)
- Mobile first (Android, then iOS via cloud CI). Godot 4.6, Forward Mobile, Jolt.
- Grounded, dark, mid-poly PBR. One dynamic shadow-casting light: the torch.
- Places and things: free scans, artists' work and our own Blender work only, nothing AI-made (the owner's master plan, 23 December). AI pictures may serve as references.
- **Creatures may begin as AI-made shapes** (the owner, 31 December: how it is made does not matter, how it looks does). So far one does, the
  lodger: shape and first colour out of an image-to-3D model fed with the owner's own picture; skin, bones, movement and behaviour are ours. `assets/CREDITS.md` says so.
- HUD: translucent stick, torch, crouch, contextual hand, slim heartbeat/noise line. Nothing else.
- Solo first, then async friend layer, then optional live co-op.
- No forced ads, timers, energy or pay-to-win.

## First playable: Building #1 ("District Clinic 4")
Pass/fail: chills with headphones inside 5 minutes, or nothing else gets built.

| Floor | Rooms |
|---|---|
| Ground | Lobby (double height, broken skylight), corridor, exam room, kitchen (the fridge), locked storeroom, stairwell |
| Upper | Hall with a balcony over the lobby, ward (its nest) |

### The first 60 seconds
- You start on the street. The first gesture is pushing the front door. No tutorial text.
- The door shuts behind you: daylight and birdsong are cut off.
- It starts dormant upstairs. Staged beat: it wakes after ~26 s and is heard pacing overhead
  (hum, footsteps, dust falling from the ceiling) before it ever comes down.
- Forcing the front door wakes it straight away. The game never says so.
- When it stirs by itself it hears badly at first and is wide awake only after a minute and a half: time to hear it hum before it hears you.
  Woken by a noise it is awake at once (`drowsy` in `src/hunter/hunter.gd`).

### The apartment, and who hunts you (owner's direction, 2026-12-22)
The feeling to chase: you step into a home where time stopped in the middle of an ordinary day. Beds made, ironing on the bed, a clock on the
nightstand, coats still on the hooks: they only went out to the shop, and the child was told to wait. You can touch and take anything, and you feel you should not.
- The apartment is at the end of the upper hall (`flat_hall`, `flat_living`, `flat_bed`): the only bright rooms in the building.
- **It is the child of this family.** It was told to wait, they never came back, and it never left. Nothing ever says so. You can work it out:
  - Height marks on the bedroom door frame. The pencil stops at 1.20 m. Scratches carry on alone: 1.60, 2.00, 2.40.
  - One toy is missing from the row on the small bed. It is in the nest, worn smooth.
  - The nest is laid out like that bed. The spoons in a row are the family's; there is not one on the laid table.
  - It hums the tune of the music box on the dressing table.
- **The music box** is the one thing in the game it will come to without hunting. Wind it and it stops, listens, and comes slowly.
  When the tune runs out, it remembers that you are there.

## Rules of the world
**Noise** is a number 0-100 that travels through doorways and (weakly) through walls and floors.

| Sound | Loudness |
|---|---|
| Crouched step / slow step / walk / run | up to 9 / 12 / 20 / 38 |
| Each bottle or jar in the pack, unless crouched | +1.5 (6 at most) |
| Breath: at rest / afraid / out of breath | 5 / 7 / 16 |
| Door eased / door forced | 0 / up to 55 |
| Fridge seal eased / yanked | ~16 / 72 |
| Bottle smashing | 85 |
| Flinching (phone moved, while it listens close by) | 9-16 |

Glass underfoot is louder, dead leaves quieter, water slightly louder. Shut doors muffle.

**Thumbs.** Doors, drawers and the fridge follow your finger. Speed is volume: slow is silent,
fast screams. The fridge is rusted shut and has to break loose first.

**Wind.** A gust is heard coming for a moment, then covers sound for a few seconds. Walk when it blows.

**Running** is a decision: the thumb has to go well past the stick's ring and stay there.

**It lets go.** At the height of a hunt, once you have been quiet for a while, it loses the thread and leaves for
the far end of the building. It never learns from having caught you: that would punish whoever is struggling.

**Hold still.** The gyroscope reads flinches as breath noise, but only while it listens or searches within six metres.
Switch in the pause menu. No microphone.

**Silent twins.** Everything important is also felt or seen: heartbeat haptics, ceiling dust.

## Hunter #1: one of "the ones who stayed"
Someone who never left, after fifty years in the dark. Blind now, far too tall, half overgrown, and still in some way a child.
It should be hard to understand and impossible to laugh at. Not a zombie; the word is not used.
Its look is set by the owner's pictures (22 December): a starved man's body, the skull split open by
wet orange frills of fungus, tendrils, torn jeans. The brief is docs/swarm/CREATURE.md.
- **Senses:** hearing only. The torch is safe. It walks to where a sound WAS, and guesses wrong
  when the sound was faint.
- **Tell:** it hums while it wanders. The hum stopping is the warning.
- **States:** dormant, wander, listen, investigate, hunt, search, stunned.
- **Genes:** hearing, persistence, territorial, speed, door patience (later hunters recombine these).
- **Cannot be killed.** Counterplay: throw something elsewhere, shut doors, stay still, or smash
  glass right next to it (stunned 4 s, then it hunts harder for 22 s).
- **Caught = thrown out, not dead.** It keeps your pack: left where you fell the first time, in the
  stairwell the second, in its nest after that. Keys stay in your pocket.
- It opens doors itself, slowly.

**Director (light touch).** Chooses which ROOM it drifts to when idle. Never your exact spot,
never your own room, and it backs off after a scare so tension comes in waves.

## Hunter #2: the night nurse (23 December; plays with `-- --monster=nurse`, her own body is being made)
The owner asked for a different monster beside the first, which stays as it is. She is of the staff who chose to stay.
Tall, grey, no mouth, a torn blue dress and apron, and far too many small milky eyes on her skull and one shoulder.
- **The opposite of the first:** she sees light and hardly hears. The torch, safe until now, is what brings her.
- **Tell:** at the first glint she stops and stares. A second later she comes, a second after that she hunts: that is your time to put it out.
- **Counterplay:** torch off and step aside; or point the beam at a wall, and she goes there. Into her eyes from close by it holds her
  for four seconds, once, and then she is faster (`src/hunter/nurse.gd`).
- One building with both would make every step a choice: light brings her, noise brings the child.
- Her pictures came from Meshy and a turnaround from Tripo; the model in the game is our own, sculpted after them.

## Things
Every prop has a material, tags and a state; rules read those, not item names
(anything `fragile` + `glass` shatters loudly, bottle or jar).
A run ends when you walk away carrying something worth having.

## Decided by Claude while building (open to change)
- **Pillar 2, looting:** no inventory screen. A pack holds 12 things, bare hands hold 3.
  Value comes from what is rare and sealed, not from stats.
- **Pillar 4, safehouse:** what you carry out is the progression. The safehouse is built from it;
  friends see what you brought back, not a leaderboard. Not in this build.
- **Pillar 5, mystery:** told only through objects (three readable things in this build).
  Nothing explains the fall. The staff of this clinic chose to stay; that is all you learn.

## How the building is made to look and move
- **Surfaces and props are real.** Photo-scanned materials and scanned or artist-made models, all
  CC0 from Poly Haven (`assets/CREDITS.md`; `tools/fetch_assets.py` downloads the exact set).
  Shaders add what a scan cannot know about this building:
  where the damp runs, where paint let go, where leaves drift, which tiles are under water.
- **Light.** Daylight only gets in where there is a hole for it: gaps between window boards
  (with branches moving behind them), the skylight, the front door as far as it is open. The
  torch is the one moving shadow. Bloom, film grain and dark corners on top; a brightness
  setting for bright rooms.
- **Nothing is nailed down.** Chairs, tins, bottles, the wheelchair and the bucket are physical.
  Walk into them and they move and are heard; so does the hunter, which knocks through them
  instead of stepping round. Bottles stood in doorways are alarms. Doors keep swinging after you
  let go and slam if you let them.
- **The building is never still.** Leaves and creepers move in a draught that comes in gusts,
  leaves fall under the skylight, drips land and ring the puddles, feet ring them too, cloud
  crossing the sun dims every patch of daylight together, and the structure settles out loud.
- **Phone budget.** Each room is drawn only when it can be seen. Small static pieces are merged
  per room and material, plants are drawn in beds from the scans' simpler detail levels, the
  window lights keep still shadow maps. Measured on a PC running the phone renderer: most
  interior views are 60-350 draw calls and 25-220k triangles; the lobby by torchlight and the
  yard through the open front door are the heaviest (about 530 draw calls, 430k triangles).
  `tests/shots.tscn -- --count` prints where they come from. Not yet measured on a phone.

## Saving
- The run is kept by itself: on every change of room, every 18 s of play, the moment you are caught or get out, and
  when the app loses focus or is closed. No save button, no slots. A new start screen waits with one word: Continue.
- You come back to a paused game, with the hunter at least 8 m away (unless it is still asleep), standing still and deaf for 3 s.
  Closing the game is no way out of being caught.
- The building is rebuilt from its seeds (`Building.seeds`); the file holds only what is no longer as it was built, by the
  place each thing was built at. So a new version of the building can read an old run.
- `to_save()` / `from_save()` sit side by side at the end of each class. Add a field to both; read it with `SaveFile.field`,
  which says what to do when it is missing. Raise `SaveFile.VERSION` only when an old field changes its meaning.
- Not kept, because it is over in seconds: water rings and wet footprints, dust in the air, sounds, a door in your hand.

## Extras that bring rules of their own
Each has its switch (pause screen, Extras: a list that moves under the finger) and begins with the next start. Off at first, unless it says so below.
With the switch off none of it is loaded.

### Free hands (`src/free_hands`, extra `hands`)
No rule knows the name of a thing. Each reads what it is made of, what it weighs, how big it is and how it lies.
Whoever pushes, pushes with newtons; whatever stands in the way holds newtons. The same for you, for it, for a spring.
What you take, carry or throw is seen in the free hand, and leaves from it. There is no new button.

| With a thumb | What happens |
|---|---|
| Tap a thing | It goes in the pack. What does not go in a pack comes into the hands |
| Rest a finger on anything loose | It comes into the hands, whatever it is. Over 1.6 kg or 36 cm it takes both arms: slower, no running, the torch out to the side |
| Then tap | It is put down there, upright and silent: on the floor, a table, a shelf, another box |
| Then tap a door | It is set against that door: tilted under the handle if it is tall enough, pushed in under the leaf if it is flat enough |
| Throw button | It is thrown. All throws have the same work in them, so a tin flies and a chair does not |
| Rest on the throw button | The next thing from the pack comes into the hand, to be stood somewhere |
| Rest a finger on what is over 12 kg (with what is piled on it), and walk | It is dragged for as long as the finger stays |

- **Doors.** Weight behind a door slows whoever pushes it, more the further it is from the hinge. Wood wedges well, plastic and
  cloth less, metal slips, glass breaks. A door that shuts by itself stays open if something stands in it. Holding the handle holds the door.
- **It pushes too:** 160 N wandering, 260 N looking, 460 N hunting, a third more in each heave. A plastic chair under the
  handle (450 N) keeps a wandering or a curious one out; hunting, it breaks in, heave after heave. After 2.6 / 4.6 / 8 seconds with
  nothing to show for it, it gives up and leaves that way alone for 55 s, unless it hears you clearly. A pile in an open doorway works the same way.
- **Loads fall** when what holds them up goes, loot included, and it is your noise if you did it.
- **Soft things swallow noise.** Cloth 85 %, dead leaves half, shallow water a third. Glass survives landing on a coat.
- **Glass breaks** whatever it was made into, stays on the floor it broke on, and crunches under its feet as well as yours.
- **Nothing passes through it.** Hit it with something and it knows where that came from; enough weight costs it its balance.
- Its arms do not reach through a wall or a shut door.
- For anyone placing things: `_loose(...)` with an honest material and weight is all it takes. Fixed but soft: `Matter.pad(body, 0.7)`.
- Each class in the folder extends one of the game's own and stands in for it (`Extras.stand_in`).

### Doors that give (`src/free_hands/door_strain.gd`, extra `strain`, on by default; needs `hands`)
How long a blocked door will hold is never shown. It is heard, at the place of the part that is really giving.
- **A blow** (621 N hunting) goes through whatever stands behind the leaf. What that can bear is one share, the rest is the frame's:
  1. the leaf knocks where it was hit: dead with weight behind it, loose without;
  2. the feet scrape as far as they slide, by the floor they stand on, and the leaf comes after them: a gap of some centimetres;
  3. the frame creaks at the hinge that took it, deeper the less there is of it;
  4. at 66, 40, 20 and 8 % of the frame a screw drops and is heard landing. At 0 the hinges let go: a block is worth a third, 500 N at most.
- **A wooden chair under a handle** goes from under it on tiles within one attack (about 8 blows, 11 s). One of plastic bears two
  blows of a wandering one and then two of a curious one. On boards, all rooms upstairs, its feet bite: it holds two attacks and goes in the third. A load of 135 kg that hardly
  slides, or a row of chests caught against a wall, holds one. Nothing holds for ever.
- **You** are 380 N standing against the leaf, 510 walking into it, less by the hinge; 260 with the thumb on it, 390 shoving. Between two
  blows it has 322, so a body or a shove closes a gap with no chair in it, and a hand that only holds does not. Each blow is felt in the thumb as hard as it came through.
- What a frame has lost stays lost (`frame`, kept in a saved run). Wandering, it does a door no harm.
- To tune: `--only=strain --tell --tune` writes down every sound of every blow, where it came from and how loud.

### Later visits (`src/visits`, extra `visits`)
The first time inside is always the same. Every later run has its own seed (`building.seeds.visit`), apart from the decoration's: the
keys lie in one of three places, four in ten things have changed places, and one inner door has rusted into its frame. Walls never move.

### Who lived here (`src/world/lives.gd`, `src/world/lived_in.gd`, extra `lives`, on by default)
Twenty short lives written by hand, and the family. A new run throws a number (`building.seeds.lives`, kept with the run): whose flat 2A was,
and whose three other names are on the board at the street. Four of the twenty touch somebody else in the house: a coat with that name pinned to it, a key on a tag.
- **From the life follow** the name at the bell, what stands and lies where, what hangs on the hooks and what is gone from the wardrobe, what is in the
  drawers, the list on the fridge, and what was left half done. What a life does not mention is filled up by `_usual`: china for as many as ate there, books for as much as they read.
- **Nothing explains it.** The only words are names, labels and the list they wrote for themselves.
- Walls, windows, big furniture and the light bake stay. Everything is made of models the house already has. Lights and draw cost stay about the family's.
- Tests and pictures get the family unless they ask: `-- --life=pryce`. To write another life: a dictionary in `LIVES`, places in `PLACES`; `--only=lives` says what does not lie still.

### Tracks and smell (`src/world/tracks.gd`, `src/hunter/nose.gd`, extra `tracks`, on by default)
Every floor remembers feet: whose, how well the dust took them, when, and whether the sole was washed. You see the prints; the
child smells the same ones, from the same list. A print fades for both at the same rate (a third is left after 110 s), so it never
knows more than there is to see. It has no other way to find you by this: not where you are, not how far.
- **What takes a print:** dust well, plaster powder better, broken glass a little less, thin dust half as well (so an old line has holes in it), dead leaves not at all. Creep, and you tread lighter.
- **Water** washes the sole. The next ten steps or so are wet, plain to see, and smell of nothing.
- **The draught.** Where a window is gone (`Tracks.OPENINGS`; one that breaks later: `broken_window(at)`), a gust goes out by every open door in line
  with it. Stand in between, and your smell is in the next room before you. A shut door keeps it in.
- **When it notices.** On its way somewhere it has to cross your line; standing about, it finds one a step to the side.
- **What you see it do:** the humming stops, the head goes down and swings, short pulls of breath. It takes the line, now and then the
  wrong way first. Where the line ends the head comes up, it goes on a little, casts left and right, wider each time, and goes back to where it was
  sure. Eight tries, then it has lost it, and does not take up what it has already been along.
- Sounds come first, and so does the director. The nurse goes by light and has no nose (`HunterGenes.smell`).

### In its hand (`src/hunter/caught.gd`, `src/hunter/wants.gd`, extra `caught`, on by default)
Being caught has no black in it. It closes its hand on your wrist, puts you against the nearest wall (or the floor, in the open) and goes
through what you carry. That lasts about ten seconds; pulling against it makes it shorter.
- **Your other hand is free.** Throw button or a swipe up: hold something out, again for the next thing. Crouch button: let the pack
  slide. A tap on something near: pull it over. The torch button is the torch button. The right thumb looks round, as far as a neck turns.
- **What it wants is what it is short of** (`Wants`): hungry by the hour, hurt after a bang, bored with what it has had, and what its genes
  make it like. What is worth enough it takes, and lets go. What is worth nothing to it is knocked out of your hand. It remembers what it
  got, so the same thing buys less the next time. It carries its things home, where they can be fetched.
- **Noise** takes its mind off you; enough of it and it lets go. What goes on rattling, and what it knocks over itself, is no news to it. Glass bursting beside the child stuns it, as anywhere. She who comes for light loses you in the dark.
- **Nothing given:** it takes the pack and walks you out, by the same paths and through the same doors it always uses, and round those that stand open. What you lose is what was always lost.
- **Your heels** leave two lines in the dust from where it got you to the front door. They are still there when you come back in.
- **Who it is** decides the numbers: how much it can use a tin, what it asks before it opens its hand, how a bang startles it. They come from its
  record (next part). However it ends, `Caught.over` says so once, and the record hears it. What it has just let go it does not track down again.
- **Comfort:** the view is never turned faster than 66 degrees a second and the horizon stays level. "See yourself dragged out" off (pause screen) leaves out the way.
- Closing the game while it has you counts as thrown out. `tests/stand_caught.tscn` makes pictures of every step.

### Life that goes on (`src/life`, extra `alive`, on by default)
Some sixty creatures, more or fewer as it goes, live on this block as small records: where each sleeps, what it lives on, what it fears, what hurt it, how it is built, and how
much of a person is left. They go on living while nobody plays, a few nights between two visits. What a body does it becomes: whoever breaks doors gets thicker arms.
One of them has a body in the house: the one that hunts you. The others are heard, over the ceiling and under the floor, and seen by what they have done.
- **One life, both ways.** `Neighbours.numbers()` turns its record into what the hunter is (`HunterGenes`), and what happens in the house goes back into the record:

| In the house | In its record | Next time |
|---|---|---|
| it puts its shoulder to a door | thicker arms | doors and what you put behind them hold a shorter time |
| you give it something, and it lets go | a little more of a person, keener on what was left behind | it asks for less, and a tin is worth more to it |
| it drags you out | bolder, less of a person | it asks for more |
| a bang makes it let go, or stuns it | afraid of noise | a bang takes its mind off you sooner |

- **Doors** are the same doors: what the others have forced while you were away has less frame left (`DoorStrain.wear`), and what it tears out while you are in there is out for them too.
- **Food** they have eaten is food that was standing there, the flat's own (`lives`) as well.
- It remembers over the nights what it has had from you, a little less each night.
- Kept in `user://block.save`, apart from the run: the block outlives your runs. `user://life_diary.txt` says in plain words what happened to whom. `-- --only=alive`
  runs whole blocks with nobody there, `--only=joined` follows one creature through all of this.

### Somebody else lives here (`src/hunter/lodger.gd`, `lodger_body.gd`, extra `lodger`, on by default)
The owner, 1 January 2027: "its real life, as raw as it gets". So this one is nobody's opponent, has no place where it waits and no moment that starts it. It lives in the house whether you come or not.
- **Its day.** It sleeps until it has slept enough or is thirsty, drinks where the rain stands (the nearest puddle), goes and looks into rooms, feels over the floor for what may lie there,
  gets tired and lies down. `--only=lodger --extras=lodger --alone=10` leaves it alone for ten minutes and writes down what it did.
- **Its place** is found, not written: every floor in the house that is free, dry, off the ways through and has a wall to it. It likes walls round it, peace, a short way, and what it is used to.
  A room where it was disturbed it avoids for some minutes, so it moves.
- **Every game it is another one:** how long it sleeps and walks, how much light it puts up with (75 to 150 s), how long it holds out its hand (4.5 to 9 s), how soon it forgets.
- **Light that burns for nothing** is what it cannot bear, as far as light reaches it: walls, shut doors and the way swallow it as they swallow sound. At half and four fifths of what it puts up with it stirs,
  and can be heard. The beam on it as it sleeps, or a lamp lit within 1.5 m of it, counts nine times. Each time it had to take a light it has a third less patience.
- **Then it comes to where it burns**, over the stairs and through locked doors. 1.75 m before you it stops, holds out its open hand and waits. Tap the hand and it takes the torch quietly. Otherwise it tears
  it away, and you with it. Running off with the light makes it run too (2.7 m/s).
- **Put the light out** and it has nothing left to go by. It feels over the floor on three limbs, an arm's length from you, and goes on with its day. If you stand in its way it leans on you, smells what that is, and squeezes past.
- **The torch lies burning where it sleeps**, before its face, until you fetch it: over its hands, or while it is out for water.
- It never catches, hurts or follows you for your own sake. Noise, the music box and glass do nothing to it. The child and the nurse give it 4.6 m of room.
- Its weight is real to the house: each foot and hand that comes down is heard, felt and shakes dust from the ceiling, and the child hears it too. Hands go to the door post it pulls itself through by.
- Nothing in the game explains this. 64,000 triangles, 21 bones, no stored animation: every step is worked out from where its weight is. Pictures: `tests/stand_lodger.tscn`. Checks: `--only=lodger --extras=lodger`, `--rooms` for every room with all doors shut.

## Not real yet
- **The hunter is a stand-in** built from primitives and hidden under ivy. It needs a real sculpt
  and rig. So do the player's hand and the items you pick up.
- All audio is synthesized placeholder.
- Not measured on a phone yet: frame rate, heat, and whether it is dark enough to scare but
  bright enough to play outdoors.
- No safehouse, one building, one hunter.
