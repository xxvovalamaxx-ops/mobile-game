from sets import *
begin(1000, 1000, 14); brick = clay(.26, (1, .74, .60), scale=.6); lime = clay(.34); dk = clay(.05, metal=.4, rough=.5); pane = glass(); steel = clay(.34, (1, .9, .8), metal=.6, rough=.5); rag = clay(.10); y = -2
sheet([(-30, -8, 0), (30, -8, 0), (30, 70, 0), (-30, 70, 0)], clay(.12, wear=.8), .06, 120)
for k, (w, f, b_) in enumerate([(22, 13, 6), (26, 16, 8)]): facade((-9, y, 0), 90, w, f, b_, brick, lime, pane, broken=.45); y += w
y = -2
for k, (w, f, b_) in enumerate([(24, 12, 7), (28, 15, 8)]): facade((10, y + w, 0), -90, w, f, b_, brick, lime, pane, broken=.4); y += w
car((3.4, 5.6, -.1), 8, clay(.42, (1, .72, .16), rough=.45), glass(), dk, .1, clay(.42, (1, .72, .16))); car((-4.4, 9, -.1), -12, clay(.15), glass(), dk, .15); grass((-8, 1, 9, 30), 9000, clay(.13, (.6, 1, .45), wear=.3), .45)
# the long one: scaffold poles for legs, crutches for arms, so that it can step over the cars
def P(p): spine(p, 34); neck(p, 10, 12); arm(p, 'L', 50, 16, 22); arm(p, 'R', 62, 12, 30); leg(p, 'L', 34, 6, 20); leg(p, 'R', -6, 6, 16)
b = Body((0, 6.4, 2.75), 6, dict(sex=1, age=.6, weight=.2, muscle=.3, height=.6), P, gaunt=.8, top=(.30, .29, .26), legs=(.12, .12, .16), lose=('lowerleg01.L', 'lowerleg01.R', 'lowerarm01.L', 'lowerarm01.R'), tears=.3, hair=.12, foot=True, scale=1.1)
def pole(n, foot, r=.028): 
    p = b.j(n); f = np.array(foot, float); cyl(p + (p - f) * .06, f, r, steel, None, 12); m = p * .45 + f * .55; [cyl(p + (f - p) * t, p + (f - p) * (t + .03), r * 2.1, rag) for t in (.0, .05, .10, .5)]; cyl(m + [.10, 0, .3], f + [.0, 0, .3], r * .7, steel); cyl(f + [-.12, 0, .02], f + [.12, 0, .02], r * .9, steel)
pole('lowerleg01.L', (.95, 4.0, .02)); pole('lowerleg01.R', (-.75, 8.3, .02)); pole('lowerarm01.L', (1.7, 3.1, .02), .022); pole('lowerarm01.R', (-1.3, 2.9, .02), .022)
moon((.5, .6, -.6), 1.0); eye((-.5, -1.6, 1.5), (.15, 6, 2.35), 23); torch((-.2, -1.5, 1.4), (.1, 6, 2.6), 2600, 44); light('AREA', (0, 22, 9), (0, 6, 2), 1500, (.6, .75, 1), 4); draw('a2', 1.1)
