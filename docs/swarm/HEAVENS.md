# The real sun and moon (owner, night of 23 December 2026)

"Make real sun and moon, make real cycle, so the night won't be just from effect that you're doing in the game. I want real life inside the game."

An extra, id `heavens`, off by default (`docs/swarm/ADDONS.md`). With it on, nothing about the light is painted any more: one clock runs, sun, moon and stars stand
where they really stand, and every surface gets the light that would really reach it. The old day and the old night stay as they are when it is off.

## Facts everybody uses
- Place 48.5 degrees north; the front of the clinic (+Z) looks to compass bearing 160, so the noon sun stands before the front, the evening sun comes from -X, the morning sun from +X.
- The story begins on **5 October 2126**, true local solar time (it was the 14th in the first plan: that day the real moon is new and never seen).
  Sunrise 6:16, sunset 17:44 (upper edge, with the lift of the air). The moon is three days past full, 84 % lit: it rises at 19:47 from +X, stands 55 degrees high
  before the front at 2:00, sets at 10:53 the next morning. Next evening it comes at 20:26. One hour lasts 3 minutes (`Heavens.HOUR_LASTS`), a whole day 72.
- A run starts at 15:30: low sun, sunset after seven minutes, dark after ten, moonrise after thirteen. `Night` and `heavens` together start at 2:00. `-- --extras=heavens --hour=17.2` for pictures.
- Unit: 1.0 = a white card under the overcast the game was built with (2500 cd/m2). Clear noon sun about 10, blue sky about 1, full moon about 0.00003, stars and airglow about 0.0000001.
  **Never brighten one of them to look nice.** `Eye.open` is the only thing that decides how bright a picture is, and it is one number for everything on the screen, the torch included.

- Weather runs by itself: `Heavens.cover` (0..1), `Heavens.ice` (high veils), `Heavens.rain` (only under thick cover; first on the morning of the 6th). `Heavens.forced = 0.4` sets the
  cover by hand, -1 gives it back. `sun_beam` / `moon_beam` fall at the very moment a cloud on the screen passes before the sun or the moon: both read the same pattern.
- The sky alone: `tests/x_bench_sky.tscn` (`--hour=`, `--check`, `--agree`). How its data is made: `tools/sky/README.md`.

## Who sets what (`src/world/real_light.gd`, the lead)
| shader global | meaning |
|---|---|
| `real_sky` | 1 while the extra is on. `if (real_sky > 0.5) { new way } else { the old lines, word for word }` |
| `beam_dir`, `beam_light` | towards the sun (or, after dusk, the moon); what it gives a white card held square to it, clouds and eye included |
| `sky_red`, `sky_green`, `sky_blue` | light of the whole open sky on a white card facing n: `vec3(dot(vec4(n,1), sky_red), ...)`, eye included; never below 0 |
| `sky_look`, `sky_look_power` | a small picture of the sky, 64 x 32: x = `atan(d.x, d.z) / TAU + 0.5`, y = 0 zenith .. 1 horizon, `sqrt` spaced (`y = sqrt(acos(d.y) / (PI/2))`); times the power it is the brightness of that direction, eye included, without the discs |
| `sky_left` | in the new way: the light on a level white card, eye included (so a shader nobody has converted yet is still roughly right) |
| `as_day` | in the new way: 1 dry, 0 wet (it follows the weather, not the hour) |
| `light_levels` | in the new way: x = 1 (the atlas already holds everything, eye included), y = the front door's share, z = 0, w = 1 |

The direct sun and moon are one `DirectionalLight3D` with a real shadow map, on every render layer. A surface with an ordinary lit shader gets it by itself.
A shader that shades sunlight by hand must not count it twice.

## Teams
- **SKY**: `src/world/heavens.gd` (the inside; names and units stay), `tools/sky/`, `src/shaders/heavens_sky.gdshader`, `assets/baked/sky/`, `tests/test_heavens.gd`.
- **YARD**: everything outdoors and everything through which one sees out: `street_*.gdshader*`, `hero_front*`, `hero_skyline`, `upper_towers`, `daylight`, `skyhole`, `store_hole`, `shaft`, `skyshaft`, `upper_sky`, the mist.
- **LEAD**: `tools/bake`, `src/world/real_light.gd`, `eye.gd`, `main.gd`, `building.gd`, the pause screen, the indoor surfaces, the torch.
Everybody else leaves these files alone.
