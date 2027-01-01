# 10. Never the same

## The answer
1. Give every moving thing a small hidden state. Thumb plus state make the motion, the sound and the hand. No dice.
2. Atom-level difference is lost on players. They notice: door A is not door B, it answers my hand *now*, and it changed because of what I did.
3. The wish has a conflict in it: difference by chance would hide the door's character. A real hinge complains in the same place each time; what changes is how you pass it.
4. Cheap on the processor. The real work is recordings and a hand that truly holds the handle.
5. Today's two biggest faults: one creak recording for every door, and a hand that never touches the door.

## What I found
**Our code [R]**
- Good base: weight lag, latch, sag, shiver, wedges, a creak map tied to the angle (`draggable.gd`).
- There is one `creak_loop.wav`, 7 to 8 s. Every creak starts in its first half second (`_loop.play(randf() * 0.5)`).
- While you drag, the free hand goes to one fixed point 38 cm before the eye (`held_torch.gd`, `free_hand.gd`).
- The thumb gets one 12 ms buzz at the grab, then nothing. Nothing wears.

**What people notice**
- Random noise heard a few times is learned fast and remembered for weeks [S](https://hal.archives-ouvertes.fr/hal-00488683). One repeated creak is the worst case.
- For long, even textures, people keep only the average; telling two examples apart gets *harder* with length [S](https://pmc.ncbi.nlm.nih.gov/articles/PMC4143328). Endless variation inside a long groan is wasted.
- From friction sound alone, people recognise the movement that made it [S](https://typeset.io/pdf/from-sound-to-shape-auditory-perception-of-drawing-movements-3ayz71dk2h.pdf). Tying sound to the thumb is what counts.
- In crowds, more than two walking motions looked as varied as all-unique ones [S](https://www.aminer.org/pub/618ba84391e0117ec5759b0b/perception-of-motion-variations-in-large-scale-virtual-human-crowds). Crowds, not your own hand.
- Valve built doors that opened both ways; players rarely realised it [S](https://www.uploadvr.com/valve-vr-game-doors/).
- Smallest change felt by hand: stiffness 23% [S](https://bvbvf1.bib-bvb.de/vufind/PrimoRecord/cdi_proquest_miscellaneous_79664881), thick drag 34% [S](https://www.ncbi.nlm.nih.gov/pubmed/8359251). Glass gives no force, so we need more [J].
- Later feedback makes a touch button feel heavier [S](https://www.springerprofessional.de/playing-with-tactile-feedback-latency-in-touchscreen-interaction/3732310).
- I found no study on how many takes hide repetition. One designer uses 5 takes in each of 3 layers, 125 mixes [S](https://asoundeffect.com/game-audio-immersion/).

**Real doors**
- The squeak is the pin sticking and slipping; more side load is louder [S](https://engineerfix.com/why-do-doors-squeak-and-how-do-you-fix-it/). More load also means longer sticking and a lower creak [S](https://www.cs.ubc.ca/~kvdoel/jass/creaking/creaking.html).
- My simple hinge model: double the load, one octave lower; 5% faster, under one semitone higher [C: rate = stiffness × speed / (2 × grip drop × load)].
- Damp: two 115 mm stiles × 4% moisture × 0.00263 = 2.4 mm wider [C, coefficient [S](https://www.jlconline.com/how-to/interiors/dimensional-changes-in-wood_o)]. Most of a normal gap [J]: doors stick in wet weather.
- Lifting the handle while opening quietens a sagging door [S](https://engineerfix.com/how-to-open-a-creaky-door-quietly-and-fix-it/).
- An open window removes the air cushion that softens a slam [S](https://journals.le.ac.uk/index.php/pst/article/view/2017).

**Live sound**
- 2001: about 800 ringing tones live on a 900 MHz Pentium III [S](https://www.cs.mcgill.ca/~kry/pubs/foleyautomatic/foleyautomatic.pdf). GTA V shipped synthesised parts [S](https://media.gdcvault.com/GDC2014/Presentations/MacGregor_Alastair_The_Sound_of.pdf). Little Nightmares used real cupboard creaks, spliced to 30 s [S](https://thesoundarchitect.co.uk/?p=17570).
- My scratch test in Godot 4.6.3, on a 2.1 GHz server core, not a phone (native row: plain C++):

| One hinge voice | Cost |
|---|---|
| Native code, 16 tones, 44.1 kHz | 0.04 ms per 33 ms frame |
| GDScript, 16 tones, 22 kHz | 1.2 ms per frame: too much for a phone [J] |
| Starting 32 short grains from GDScript | 0.03 ms |

- Delay: Godot 4.6.3 on Android queues 2 × 1,024 samples and ignores the latency setting [R](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/platform/android/audio_driver_opensl.cpp). That is 46 ms [C] before the phone adds its own; recordings suffer it too. Advice for touch: sound within 20 to 70 ms, buzz within 5 to 50 [S](https://theses.gla.ac.uk/7075).

**Hands**
- Lone Echo shapes hands live on any surface [S](https://roadtovr.com/lone-echos-virtual-hands-unassuming-vr-innovation/). Overgrowth's maker works from very few key poses [S](https://gdcvault.com/play/1020049/Animation-Bootcamp-An-Indie-Approach). Found nothing usable on hand methods in Alyx, Boneworks, Receiver or The Last Night, or on Rocksteady's sound.

## What it means for AFTERWARD
**Eight numbers per thing.** About 32 bytes; 10,000 things are 320 KB [C].

| Number | Changed by | You get |
|---|---|---|
| Rust | damp up; oil, use down | loud, rough, breaks loose |
| Play | force, years | rattle, wobble |
| Sag | slams, hung weight | lower creak, drags on the floor |
| Swell | room damp, days late | sticks in the first 5° |
| Bad spot (angle) | born with it; sag moves it | always complains *there* |
| Hurt | forcing, the hunter | split frame, never heals |
| Lean (live) | what stands against it | exists: `load` |
| Air (live) | gust, open window | slam or cushion |

Your hand adds cold, wet, full arms, and where you took hold.

**Elsewhere:** drawer: contents are the load, off-centre pulls jam it. Tap: rust is stiffness, play is the drip. Switch: play is a loose click. Floorboard: play is the loose nail, your pack the load. Window: swell sticks it, sag is a broken cord, hurt is a pane that buzzes in wind.

**One cause, three senses.** Resistance = rust at this angle + swell + drag + lean + air. It drives:
- **Motion:** the existing `resistance`, `follow`, `stiction`. On a bad spot the leaf moves in 3 to 8 small jumps a second.
- **Thumb:** one tick per jump. Buzz first, sound second.
- **Sound:** the door is the needle, its recording the record. Angle picks the place, speed the loudness and pitch. Cut it into short faded grains, played through `AudioStreamPolyphonic`, no native code. Bake the fades in: that player does not ramp volume [R](https://raw.githubusercontent.com/godotengine/godot/4.6.3-stable/scene/resources/audio_stream_polyphonic.cpp).
- **Delay trick:** the leaf trails the finger by 50 ms [C: 1/20]. Start the sound from the finger, not the leaf; they arrive closer together.

**The hand.** Keep the palm on `grab_point_world()`. Six grips: lever, knob, pull, flat, edge, shoulder. The state picks: lean gives shoulder, past 60° the hand slides to the edge, cold makes the first grip slip, full arms use the elbow. Different each time, because you never touch the same spot.

**Learning a door.** One strong trait at most; about one door in four has one. You see it first: an arc scraped in the floor, a bright edge. Visit one it surprises you, visit two you slow down there, visit three you pass silently.

**Any step under 30% is not worth computing** [J, from the 23% and 34%]. Swell has three steps: dry, damp, soaked.

**Cost per frame [C, same PC]:** feel 0.3 µs per moving thing; about three grain starts, 3 µs; a hand pose as today; mixing and phone not measured. Idle things cost nothing: they catch up from the weather when touched. Eight 7 s hinge recordings: 4.9 MB.

| Worth building | Lost on players |
|---|---|
| Door differs from door | Atom-level path differences |
| Sound and tick follow the thumb | Random pitch on each play |
| Bad spot in a fixed place | Variation inside a long groan |
| Wear from your own force, oil, rain | Hourly humidity |
| Hand on the real handle | Hundreds of finger poses |

**Order:** hand on handle, thumb ticks, needle creak with 8 recorded hinges, saved numbers, then other things. A native voice only if listeners call the needle fake.

**Rule change to approve:** today an eased door makes 0 noise. A bad spot would make 8 to 12 unless you lift.

## What would change my mind / unknown
- Play five people three doors, ten openings each, then sound only. If fewer than four name the door, stop at better recordings.
- Phone cost and total sound delay: unmeasured. If sound lands past about 120 ms [J], thumb and picture must lead.

## Three ideas nobody asked for
1. **Lift the door.** Drag slightly upward while opening: weight leaves the hinge, the bad spot goes quiet. A skill with no button and no text.
2. **Doors are your alarm.** The hunter's openings use the same voices, so you hear *which* door. After training, 12 people knew co-workers by footsteps 66% of the time [S](https://arxiv.org/pdf/1406.2895.pdf). Oil a door and you lose its warning.
3. **Your friend gets your doors.** Async friends receive the building with your wear: the door you forced is the one that screams for them.
