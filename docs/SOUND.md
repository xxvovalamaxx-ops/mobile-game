# Sound: how it works and what to record

Nearly every file in `assets/audio` is a real recording since 23 December 2026 (`assets/CREDITS.md`); only `heartbeat`, `pickup` and the two
`dread` loops are still synthesized. **Nobody has listened to them yet.** This page is for replacing any of them by hand.
`python tools/gen_audio.py --check` lists what is recorded and what is not.

## Putting a recording in
1. Delete the placeholder takes of that clip (`thud.wav`, `thud_2.wav`, `thud_3.wav`).
2. Save yours as `thud.wav`, `thud_2.wav`, `thud_3.wav`... (`.wav`, `.ogg` or `.mp3`, any number of takes).
3. Open the project once so Godot imports them. No code changes: the game finds them, also in an exported build.

- **Mono**, 44.1 or 48 kHz, 16 or 24 bit. Mono matters: Godot places a sound in the world itself.
- **Dry and close.** No room echo in the file; the game adds the room you are standing in. Record outdoors at night,
  or in a wardrobe full of clothes.
- Trim to the first sound (under 5 ms of silence before it) and let the tail die out. Peaks near -3 dB, the same for all takes of a clip.
- Names ending in `_loop` must loop with no seam. Everything else plays once.
- Takes should be different performances, not one file pitched. The game never plays the same take twice in a row and adds a
  little pitch and level scatter (`SPREAD` in `src/core/sfx.gd`).
- `gen_audio.py` marks its own files and never overwrites one without the mark.

## Shopping list
Where to look, by letter. **All links are for a person to open and download**; nothing here was downloaded.

| | Source | Licence | Good for |
|---|---|---|---|
| **N** | [Nox Sound, Essentials Series](https://nox-sound-design.itch.io/essentials-series-sfx-nox-sound) (988 MB, 24 bit) | CC0 | 479 steps incl. tile, leaves, water, mud, wood; breathing and effort voices; wind, birds, caves |
| **A** | [Aleksicluka, Various Sound Effects](https://aleksicluka.itch.io/various-sound-effects) (27 wav) | CC0 | Door creak, open, close, lock; drawers; floor creaks; metal and glass clangs; metal grind; switch; page |
| **K** | [Kenney, Impact Sounds](https://kenney.nl/assets/impact-sounds) and [RPG Audio](https://kenney.nl/assets/rpg-audio) | CC0 (check the page) | Glass, metal, wood, tin impacts in many takes |
| **F** | [Freesound](https://freesound.org), search with the filter "Creative Commons 0" | CC0 per file | Everything else. Needs a free account |
| **P** | [Polar Sound, Household Interior Foley](https://polarsoundproductions.itch.io/household-interior-foley-free-pack) (81 wav) | **Not CC0**: free in games, no credit, do not redistribute the files | Old and cellar doors, locks and keys, windows |

N, A and P state on their pages that no generative AI was used. K and F were **not opened**: their robots.txt turns AI tools away, so
their contents and licence lines are from general knowledge. Read them yourself.

- **opengameart.org and bigsoundbank.com bar AI tools.** You may use them yourself in a browser; never ask an AI to fetch from them.
- **Avoid** [Liminal Games' "Free Horror SFX"](https://liminal-space-dev.itch.io/free-horror-sfx-sounds-vol-1): marked CC0, but its page says the sounds are AI-generated.
- Keep the page address and date for every file you take, in `assets/CREDITS.md`, even for CC0.

The six that change the game most: **step_tile, hum_loop, music_box_loop, breath_loop, hunter_step, creak_loop**.

| Clip | Takes | Record by hand | Or fetch |
|---|---|---|---|
| step_tile | 6+ | Boots on bathroom tile with a pinch of sand; heel then sole, slow | N (tile) |
| step_leaves | 5+ | Step into a deep box of dry leaves | N (leaves) |
| step_glass | 5+ | Boot on a broken tile and glass in a tray (goggles, thick sole) | F "glass crunch footstep" |
| step_water | 5+ | Boot in 2 cm of water in a baking tray | N (water) |
| hunter_step | 6+ | Bare foot slapped on tile, then dragged; slow it down 10 % | F "barefoot tile" |
| hum_loop | 1 | A person, mouth shut, humming **the lullaby below** low, slow, tired, a little wrong; breaths left in; about 38 s | Record it. No library has this |
| music_box_loop | 1 | The same lullaby on a hand-cranked paper-strip music box (30 notes, about 20 dollars): punch the strip, crank unevenly | Record it |
| music_box_wind | 1 to 3 | Three turns of any clockwork key | F "music box wind", "clockwork winding" |
| music_box_stop | 1 | The last phrase, cranked slower and slower, stopping on the B | Record it, same box, same session |
| nails_loop | 1 | Fingernails trailed along painted plaster, close microphone, 5 s or more | F "fingernails scratching wall" |
| breath_loop | 1 | Slow breath through a tight throat, 3 or 4 breaths | N (voices, breathing) |
| shriek | 1 to 3 | A voice cracking upward, layered with a dry hinge | F "scream creature"; N (voices) as a layer |
| stun | 1 to 3 | The same voice, choking and falling | F |
| creak_loop | 1 | A dry hinge moved very slowly, no gaps, 5 s | A (door_creak_open), P, F "door creak slow" |
| screech_loop | 1 | Rusted metal on metal under load: an old oven door, a gate | A (grind_metal), F "metal screech" |
| slide_loop | 1 | A wooden drawer pulled at an even speed | A (drawer_open), F "drawer slide" |
| thud | 4 | A heavy door shut by its own weight | A (door_close), P (heavy main door) |
| latch | 3 | A door latch falling home | A (lock), P |
| rattle | 3 | A locked handle tried hard | A (cant_open), P |
| unlock | 1 | Key in, turn, bolt | P (locks and keys), A (lock) |
| pop | 2 | A rubber fridge seal letting go; add a suction cup | F "fridge open seal" |
| heartbeat | 1 | A low, soft single beat; no hiss | F "heartbeat single" |
| flashlight_click | 2 | The switch of a metal torch | A (switch_on) |
| pickup | 3 | A hand closing on a small thing in a cloth bag | F "cloth grab" |
| paper | 3 | One stiff old sheet turned | A (turn_page) |
| whoosh | 3 | A sleeve swung past the microphone | F "cloth whoosh" |
| caught | 1 | Body fall, breath knocked out, ringing | N (voices, hits) plus F "body fall" |
| drip | 6+ | Tap drops into a full basin, one at a time | F "water drip single" |
| glass_smash | 3 | A bottle dropped in a bin lined with tile (goggles) | K, F "bottle smash" |
| clunk | 4 | A full bottle or a book dropped on tile | K |
| tin | 5 | An empty can kicked on tile | K (tin, metal), F "tin can" |
| clink | 5 | Two bottles touched, not broken | K (glass), A (clang_glass) |
| knock | 5 | A chair bumped with a knee | K (wood) |
| scrape | 4 | Chair legs dragged a hand's width on tile | F "chair scrape tile" |
| settle | 5+ | A wooden stair or beam loaded slowly | A (floor_creak1 to 3), F "wood creak house" |
| gust | 3 | Wind in a cracked window | N (wind) |
| rustle | 4 | A hand in dry leaves | N (leaves), or record |
| room_tone_loop | 1 | A big empty building at night, 60 s, nobody moving | F "abandoned building room tone" |
| outside_loop | 1 | Leaves, wind, a few birds, no traffic, 60 s | N (Nature: wind, birds) |
| dread_loop | 1 | The low layer under everything: a cello string barely bowed, slowed to a quarter | Record, F "drone dark" |
| dread_near_loop | 1 | The same, thin and high: a wine glass or cymbal bowed | Record, F "bowed metal" |

## The tune
A woman humming, CC0, five semitones lower and a third slower. The music box in the family's apartment plays her notes; their child still hums them.
Eight bars of 6/8 as the box plays it, `-` holds, `(` `)` is one pulse split in two. The hum is two octaves lower.

`C# F# A | C# E C# | A F# (G F#) | (G F#) D# - || C F A | C F C# | F# A# A# | G# - - || D G D | A# F# E | D C E | G E - || C# G B | C# E C | F G# - | - F# -`

- **Hum and box are one tune:** within half a semitone on 37 of 42 notes, measured.
- **The box winds down on the G#**, one note short of home. It always did.
- **So the hum is wrong in the same place:** it never sings the last F#, because it never heard it. Where that note should be there is only a breath.
  The low F (second note of the second line) is a worn tooth and hardly sounds; the hum slides up into it. Keep these in any new recording: they are how
  a player who has found the box knows what is humming.
- **To stop the box**, start `music_box_stop` when `music_box_loop` is at **15.27 s**: there it goes on at the same pitch, place and level.
- `LULLABY` in `tools/gen_audio.py` is the older tune, for its placeholders only.

## How the engine works
`src/core/sfx.gd` plays, `src/core/acoustics.gd` holds the numbers, `src/core/dread.gd` holds the mood.

- **Rooms.** One reverb follows the room you stand in (`Acoustics.SPACES`). Your own steps ring in it, which is how you hear a room's size.
  Sounds from another room go through a second, long reverb first.
- **Walls.** The room graph says how much is in the way. The sound drops in level and loses its top: a shut door leaves what is under about 800 Hz,
  a floor slab about 750 Hz. This uses the shelf filter every Godot 3D voice already runs, so it costs nothing extra on a phone.
- **Silence.** When the hunter's hum stops and you could hear it, the room tone, the street, the drips and the bed are gone in a fifth of a
  second and stay gone 7 to 13 seconds. Your steps come up 2.5 dB. A shriek ends it at once.
- **The bed.** Two loops: one follows `Game.tension`, one follows how near the hunter is through whatever is between you.
- **Listen to it:** `godot --headless res://tests/listen.tscn -- --skip-intro --out=C:/some/tour.wav` writes a 45 s tour.

## Steam Audio through "Nexus Resonance" (looked at, not installed)
[undomick/godot-nexus-resonance](https://github.com/undomick/godot-nexus-resonance), v1.2.0, released 2026-12-06, 100 MB zip.

- **Android arm64: yes.** The zip holds `bin/android/arm64-v8a/libnexus_resonance.so` (2.6 MB) and `libphonon.so` (21.5 MB), about 10 MB more
  in the APK. `nexus_resonance.gdextension` lists `android.debug.arm64` and `android.release.arm64`; minimum Godot 4.4.
- **Catch:** `libnexus_resonance.so` is linked for 4 KB memory pages (`libphonon.so` is fine at 16 KB). Google Play asks for 16 KB from apps that
  target Android 15 or later, so it would have to be rebuilt with `-Wl,-z,max-page-size=16384` first.
- **Licence:** add-on MIT, Steam Audio Apache 2.0. Free to ship; both notices go in the credits.
- **Adding it:** unpack `addons/nexus_resonance`, switch the plugin on, give every wall a `ResonanceGeometry` and a material, add a
  `ResonanceProbeVolume` per room and bake, add a `ResonanceRuntime` and a listener, and replace every `AudioStreamPlayer3D` with a `ResonancePlayer`.
  Our building is made in code, so geometry and probes would go through its runtime exporter and baker.
- **Verdict: not now.** Real recordings matter more, the graph already knows our walls, and its README gives no phone timings.
  Try it later, on a branch, if binaural direction (above, behind) is missed on headphones.
