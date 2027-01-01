from sets import *
begin(1000, 1000, 14); brick = clay(.27, (1, .74, .60), scale=.6); lime = clay(.34); dk = clay(.05, metal=.4, rough=.5); pane = glass(); sheet([(-30, -8, 0), (30, -8, 0), (30, 70, 0), (-30, 70, 0)], clay(.12, wear=.8), .06, 120); y = -4
for k, (w, f, b_) in enumerate([(26, 14, 7), (26, 16, 8), (24, 12, 7)]): facade((-9.5, y, 0), 90, w, f, b_, brick, lime, pane, broken=.3); y += w
y = -4
for k, (w, f, b_) in enumerate([(24, 12, 7), (28, 15, 8), (24, 13, 6)]): facade((10, y + w, 0), -90, w, f, b_, brick, lime, pane, broken=.3); y += w
car((-3.6, 10.6, -.1), 24, clay(.42, (1, .72, .16), rough=.45), glass(), dk, .3, clay(.42, (1, .72, .16))); car((4.6, 7, -.1), -8, clay(.16), glass(), dk, .1); car((5.4, 15, -.1), 6, clay(.24), glass(), dk, .1); grass((-9, 1, 9, 30), 8000, clay(.13, (.6, 1, .45), wear=.3), .45)
# an arm out of the fourth floor, resting on the street
sc = 15.; h = hand('R', (16, 22, 16), (.62, -.32, -.55), (.55, -.10, .80), (0, 0, 0), thumb=.7, skin=.42, sleeve=False, who=dict(sex=1., age=.5, weight=.5, muscle=.5, height=.5)); h.scale = (sc,) * 3; h.location = (-2.9, 11.6, 2.0)
V = np.array([v.co for v in h.data.vertices]) * sc + np.array(h.location); el = V[V[:, 0] < np.quantile(V[:, 0], .03)].mean(0); print('elbow', np.round(el, 1)); cyl(el + [.5, 0, -.3], el + unit([-.8, .3, .62]) * 8, .70, clay(.42, (1, .68, .50), .7, .4, 3), .95, 30); R = Many(); [R.add((-9.3 + rng.normal() * .5, el[1] + 1.5 + rng.normal() * 1.6, el[2] + 2.8 + rng.normal() * 1.4), (.5, .7, .3), *rng.uniform(0, 90, 3)) for _ in range(26)]; R.out(brick); scatter(90, (-9, 9, -5, 15), .3, brick)
moon((.55, .6, -.6), 1.0); eye((1.5, -1.0, 1.5), (-2.2, 11, 3.9), 23); torch((1.8, -.9, 1.3), (-2.6, 11.4, 2.8), 5200, 40); light('AREA', (0, 28, 10), (-2, 10, 3), 1900, (.6, .75, 1), 4); draw('e2', 1.1)
