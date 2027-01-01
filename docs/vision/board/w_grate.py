from kit import *
# the street on a cold night: the heating has been off for fifty years, and the grates still steam
begin(1400, 640, 12); brick = clay(.24, (1, .74, .60), scale=.6); stone = clay(.34, (1, .97, .9), scale=.8); lime = clay(.34); dk = clay(.05, metal=.4, rough=.5); pane = glass(); bark = clay(.12, (1, .85, .7)); green = clay(.13, (.6, 1, .45), wear=.3); yel = clay(.42, (1, .72, .16), rough=.45)
sheet([(-9, -6, .16), (-3.4, -6, .16), (-3.4, 90, .16), (-9, 90, .16)], clay(.20, wear=.7), .015, 120); sheet([(-3.4, -6, 0), (30, -6, 0), (30, 90, 0), (-3.4, 90, 0)], clay(.09, wear=.8), .08, 140); box((-3.35, 42, .08), (.18, 96, .17), lime)
y = -6
for k, (w, f, b) in enumerate([(20, 13, 6), (24, 16, 7), (22, 11, 6), (26, 17, 8)]): facade((-9, y, 0), 90, w, f, b, brick if k % 2 else stone, lime, pane, broken=.45); y += w + .3
y = -6
for k, (w, f, b) in enumerate([(24, 12, 7), (20, 5, 5), (26, 16, 8), (30, 14, 9)]): M, H = facade((11, y + w, 0), -90, w, f, b, stone if k % 2 else brick, lime, pane, broken=.4); k == 1 and fire_escape(M, w * .5, f, dk); y += w + .3
G = Many()
for j in range(3):
    y0 = 4.2 + j * 3.4; G.add((-5.1, y0, .165), (1.5, 2.5, .01)); 
    for q in range(24): G.add((-5.85 + q * .065, y0, .19), (.012, 2.5, .04))
    G.add((-5.1, y0 - 1.25, .19), (1.56, .05, .05)).add((-5.1, y0 + 1.25, .19), (1.56, .05, .05)); sc_link_fog((-5.0 + .1 * j, y0 + .2, 1.25), (2.0, 3.2, 3.6), 2.6 - .4 * j, 1.5, j * 3.); sc_link_fog((-4.6 + .2 * j, y0 + 1.0, 3.5), (3.6, 4.6, 4.4), 1.0, .9, j * 5.)
G.out(dk); [car((-1.9 + rng.normal() * .2, 3 + k * 5.4, -.1), rng.normal() * 5, yel if k == 1 else clay(rng.uniform(.08, .26)), glass(), dk, rng.uniform(0, .16), yel if k == 1 else None) for k in range(6)]; [tree((-3.7, 17 + k * 9, .1), rng.uniform(8, 12), bark, green, (.1, 0), k + 3, 1500, .2) for k in range(3)]; grass((-3.6, 0, 11, 40), 16000, green, .5)
eye((-6.6, -1.5, 1.5), (-4.2, 12, 2.9), 20); moon((.55, .62, -.62), .8); torch((-6.2, .1, 1.2), (-5.0, 7, .7), 420, 40); light('AREA', (-5, 18, 3.5), (-5, 5, 1.5), 420, (.6, .75, 1), 2.); draw('w_grate', 1.1)
