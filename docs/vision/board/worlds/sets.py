from people import *
def hall(n=5, wide=2.1, green=0, y0=-2., doors=True, name='9', skip=(), tone=(.36, (1, .97, .86)), end=True):
    wall = clay(tone[0], tone[1], scale=.9); fl = clay(.15, scale=3); dk = clay(.13, (.9, .78, .66), rough=.5); fr = clay(.24, (.9, .85, .75)); br = clay(.5, (1, .8, .45), metal=1, rough=.35); L = 4 + n * 2.5; h = wide / 2; box((0, y0 + L / 2, -.05), (wide, L, .1), fl); box((0, y0 + L / 2, 2.85), (wide, L, .1), wall); end and box((0, y0 + L, 1.4), (wide + .1, .1, 2.9), wall)
    for s in (-1, 1): box((s * (h + .05), y0 + L / 2, 1.4), (.1, L, 2.9), wall); box((s * (h - .01), y0 + L / 2, .09), (.03, L, .18), fr); box((s * (h - .01), y0 + L / 2, .98), (.03, L, .06), fr)
    if doors:
        for k in range(n):
            if (-1, k) not in skip: apartment_door((-h, 2.0 + k * 2.5, 0), 90, dk, fr, br, number=name + 'ABCDEF'[k])
            if (1, k) not in skip: apartment_door((h, 3.1 + k * 2.5, 0), -90, dk, fr, br, number=name + 'GHJKLM'[k])
    scatter(200, (-h, 0, h, y0 + L), .02, clay(.4)); return y0 + L
def papers(n, area, mat=None): B = Many(); [B.add((rng.uniform(area[0], area[2]), rng.uniform(area[1], area[3]), .012), (.21, .28, .002), rng.uniform(0, 180), rng.normal() * 3, rng.normal() * 3) for _ in range(n)]; B.out(mat or clay(.55, wear=.3))
def room(w=5., d=4.4, h=2.8, win=True, wall=(.32, (1, .95, .84)), door=None):
    """a living room seen from the -Y side; back wall at y = d/2, a window in it"""
    W = clay(wall[0], wall[1], scale=.9); F = clay(.20, (1, .78, .56), scale=1.6); T = clay(.34, (1, .96, .88)); box((0, 0, -.05), (w, d + 3, .1), F); B = Many(); [B.add((-w / 2 + k * .09, 0, .001), (.004, d + 3, .004)) for k in range(int(w / .09))]; B.out(clay(.05)); [box((s * (w / 2 + .05), 0, h / 2), (.1, d + 3, h), W) for s in (-1, 1)]; box((0, 0, h + .05), (w, d + 3, .1), W); y = d / 2 + .05
    if win: ww = 1.25; box((-(w + ww) / 4, y, h / 2), ((w - ww) / 2, .1, h), W); box(((w + ww) / 4, y, h / 2), ((w - ww) / 2, .1, h), W); box((0, y, .4), (ww, .1, .8), W); box((0, y, h - .25), (ww, .1, .5), W); [box((s * ww / 2, y - .05, 1.55), (.09, .08, 1.62), T) for s in (-1, 1)]; box((0, y - .05, 1.55), (ww, .06, .07), T); box((0, y - .08, .79), (ww + .2, .2, .05), T); box((0, y - .05, 2.36), (ww + .1, .08, .1), T)
    else: box((0, y, h / 2), (w, .1, h), W)
    box((0, y - .06, .08), (w, .03, .16), T); return y
def table(at, w=1.3, d=.75, h=.74, mat=None): m = mat or clay(.22, (1, .75, .5)); x, y, z = at; box((x, y, z + h), (w, d, .04), m); [box((x + a * (w / 2 - .06), y + b * (d / 2 - .06), z + h / 2), (.05, .05, h), m) for a in (-1, 1) for b in (-1, 1)]
def chair(at, yaw=0, mat=None, fallen=False):
    m = mat or clay(.22, (1, .72, .48)); B = Many(); [B.add((a * .19, b * .19, .22), (.035, .035, .45)) for a in (-1, 1) for b in (-1, 1)]; B.add((0, 0, .455), (.43, .43, .03)); [B.add((a * .19, .20, .70), (.035, .03, .50)) for a in (-1, 1)]; [B.add((0, .20, z), (.38, .02, .05)) for z in (.62, .76, .90)]; A, p = place(yaw, at); A = A @ rot((1, 0, 0), 90) if fallen else A; return B.out(m, (A, p + (np.array([0, 0, .22]) if fallen else 0)))
