# 05. How generated homes can look real on a phone

[S] search extract, [R] read at the source, [C] worked out or simulated here, [J] judgement.

## The answer
1. The two wishes collide less than we feared. Only the **light** was baked on the PC, and the game reads it from two small textures. A phone can write those itself.
2. A whole flat needs about 42 million light rays [C]. That should be seconds, hidden behind the front door. Not run on a phone yet.
3. Do night and one torch first. Trace the torch's bounce too; one lamp cannot fake it.
4. PC-baked light has not passed for a photograph yet: today's rooms scored 0 of 12. Camera, materials and clutter need as much work.
5. Try first: **light traced on the phone at the door**. Fallback: a library of generated homes baked on the PC.

## What I found
**Our game is close.** Its shell is a list of boxes. Surfaces read a wall light map or a 25 cm light grid, and one extra already remixes both in compute shaders [R, `export_scene.gd`, `heavens_light.gd`].

**My simulation** (5 random flats, 63 m², about 240 plain boxes each, against a path-traced truth) [C]:

| Light | Rays | Typical error |
|---|---|---|
| Grid, light from windows | 6 M | 13 to 20 % (worst tenth over 55 %) |
| Wall map, 5 cm dots | 36 M | 8 to 13 % |

- A 2014 tablet chip managed 15 to 70 M rays a second, on other scenes [S](https://dl.acm.org/doi/10.1145/2669062.2669071). At that speed 42 M rays take 0.6 to 2.8 s [C]. Four server cores: 6 to 10 M.

**Torch bounce, 30 views** [C]. Error in camera stops, each method at its best setting:

| Method | Typical | Worst tenth |
|---|---|---|
| Even glow everywhere | 0.74 | 2.4 |
| One shadowless lamp (a sketch of ours; the game adds a second cone) | 0.73 | 2.2 |
| 64 lit patches, two more bounces, 50 cm grid | **0.27** | **0.9** |

The third costs 0.1 M rays an update. One lamp was no better than a glow.

**Others**
- *Elder Scrolls: Blades* (phone, generated dungeons) baked light per room and blended it where rooms join [S](https://www.slideshare.net/slideshow/developing-and-optimizing-a-procedural-game-the-elder-scrolls-blades-unite-2019/185009514).
- Disney's *Modular Radiance Transfer* joined prepared blocks of light at over 45 fps on 2011 mobiles [S](https://cs.dartmouth.edu/~wjarosz/publications/loos11modular.pdf). Clutter was its weakness [S](https://wojtek.cs.dartmouth.edu/publications/loos12delta.pdf).
- *Love and Deepspace* runs live bounce light on phones because players change the scene [S](https://schedule.gdconf.com/session/the-evolution-of-real-time-global-illumination-in-love-and-deepspace-presented-by-arm/917336). No times or phone models found.
- *Alien: Isolation* works out bounces live, says a fan wiki [S](https://avp.fandom.com/wiki/Cathode_(engine)). Its port ran solidly on an iPhone 11 Pro Max [S](https://www.avpgalaxy.net/games/alien-isolation/mobile-port-review/); whether with those bounces, not found.
- *The Last of Us Part II* works out its torch bounce live [S](https://80.lv/articles/how-naughty-dog-created-the-immersive-world-of-the-last-of-us-part-ii).
- On an iPhone 15 Pro, *Death Stranding* averages about 400 lines and dips to 12 to 15 fps [S](https://dtf.ru/hard/2476921-v-digital-foundry-protestirovali-death-stranding-na-iphone-15-pro-razreshenie-400p-i-net-stabilnyh-30-fps). *Resident Evil 4* draws about 360 lines, enlarged to 720 (our `phone_rendering.md`).
- Godot's light baker is compiled only into the editor, in 4.6.3 and 4.8 [R](https://raw.githubusercontent.com/godotengine/godot/4.8-stable/modules/lightmapper_rd/config.py). 4.8's change list shows no live bounce light for Mobile [R](https://raw.githubusercontent.com/godotengine/godot/4.8-stable/CHANGELOG.md). We write our own.

**Why bodycam games read as real.** *Bodycam*'s makers credit a degraded image and overloaded surface detail [S](https://80.lv/articles/developing-a-game-with-realistic-graphics-in-unreal-engine). *Unrecord* lets windows burn out as a cheap sensor would [S](https://gamingbolt.com/unrecord-just-what-is-going-on). In tests, shadow softness and surface smoothness swayed how real a picture seemed [S](https://www.microsoft.com/en-us/research/wp-content/uploads/2001/01/EGRW2001-Rademacher-final_version.pdf). People are poor at noticing inconsistent light direction [S](https://core.ac.uk/download/4384232.pdf). So small smooth light errors are forgivable; clean surfaces are not [J].

## What it means for AFTERWARD
**Ranking.** Odds that generated homes match today's hand-made rooms at 30 fps on an iPhone 12 within three months [J].

| # | Approach | Odds | Weak point |
|---|---|---|---|
| 1 | Traced on the phone at the door; torch traced live | 55 % | Compute on phones is unproven for us |
| 2 | Homes baked on the PC, sent as packs | 50 % | Not endless; broken walls do not change the light. 0.8 MB of light a flat, unpressed [C] |
| 3 | Baked per room type, blended at doors | 35 % | Light under the furniture is wrong; rooms repeat |
| 4 | Full live bounce light, every frame | 10 % | Newest phones, big team |

Odds that half the night pictures pass the friend test within a year: 20 %. By day: 10 % [J].

**Build rules**
- **Light:** trace while the player works the door. When something big moves or breaks, redo the grid at once and the wall map behind it.
- **Torch:** 64 patches into a 50 cm grid, ten times a second. Keep the lamp 20 to 30 cm from the eye so its soft shadow shows.
- **Contact:** boxes give no shade under small things. Each asset brings its own, baked once on the PC.
- **Wet:** a wetness map drives roughness; the torch's moving highlight sells it. One reflection picture per room.
- **Camera:** let the bright spot burn out a little; add grain before the tone curve. The owner asked for "as a phone camera" shows it: this is the premise, not a disguise.
- **One wall shader** for all generated homes, 8 to 10 reads. `hero_walls` has 41.
- **A history map per home**, written once at the door: damp, lost paint, dust, stains, fading. 1.5 cm a dot, about 12 MB [C]. Stains painted into it cost nothing more per frame. 2 mm detail comes from shared scans; unique, it would be 87 million dots a map [C].
- **Price of variety** [J]: new numbers on a copy, nearly nothing; a new picture, memory; a new mesh, a draw.
- Stochastic tiling triples the reads [S](https://arxiv.org/pdf/2502.13945). The history map hides repeats instead.

**The one-week experiment**
- Days 1 and 2: trace the existing apartment from its exported boxes; compare with the PC bake.
- Day 3: torch grid. Day 4: ten generated flats from existing assets, first history map. Day 5: camera.
- Day 6: a **real** iPhone 12 or S21. Time, and heat after ten minutes.
- Day 7: blind test at night: 40 generated, 40 hand-made, 40 real phone photos. (Twelve is too few: 0 of 12 still allows a true rate of 22 % [C].)

**Proven if:** trace under 3 s, torch under 2 ms a frame, generated pictures pass as often as hand-made ones, and some do pass.
**Killed if:** the trace takes over 8 s, both in compute and in C++. Then approach 2.
**If both score zero:** light is not the problem; spend on scans, clutter and camera.

**What the owner must give up**
- **Hand-sculpted walls in every home.** The clinic keeps them. Generated homes share a kit.
- **"The same picture" as the test for generated homes.** They have no original. The blind test replaces it.
- **"Every screenshot passes."** None does. Aim for a rising score.
- **Bright day first.** Night leads.
- **Probably full resolution.** This breaks "never lower quality", so it needs their yes. Big studios draw 360 to 400 lines on a faster phone, and phone video at 2 AM is not sharp either.

They keep loot, breaking, different homes, real light.

## What would change my mind / unknown
- Any phone number. Godot's docs say phones support compute poorly [R](https://raw.githubusercontent.com/godotengine/godot-docs/4.6/engine_details/architecture/internal_rendering_architecture.rst); our compute code has never run on one.
- What gave the 12 pictures away. I have not seen that list; it matters most.
- Not found: how Genshin, Wuthering Waves, Warzone Mobile and the Resident Evil ports light their scenes on phones; times for DDGI or radiance cascades on phones.

## Three ideas nobody asked for
1. **Light is a thing you can break.** Pull the boards off a window and the flat truly brightens, for you and for whatever hunts by light.
2. **Ghosts on the wall.** Move a wardrobe: clean wallpaper behind, a dustless rectangle below. Take a picture down: its shape stays. What blocks light also blocks fading and dust, so nobody scripts it.
3. **The honest photograph.** An in-game camera adds up 64 frames, moving lens and lamp slightly: soft shadows, smooth edges, 2 to 9 s at 30 to 140 ms a frame [C]. Players send that one to friends. Label it photo mode.
