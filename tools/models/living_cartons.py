"""The two boxes they packed: one taped and written on, one still open, with the
newspaper the plates were being wrapped in.

  blender -b --factory-startup -P tools/models/living_cartons.py -- [--look DIR] [--draft]

Writes assets/models/own/cardboard_box/cardboard_box.glb (pieces "open", "taped",
"packing", "wad") and its maps. Origins: the middle of the base.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_kit as kit
from home_kit import Shape, V, wob

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LOOK = ARGS[ARGS.index("--look") + 1] if "--look" in ARGS else ""
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "cardboard_box")
os.makedirs(OUT, exist_ok=True)
kit.reset()
W, D, H, T = 0.50, 0.36, 0.33, 0.0042


def kraft(ribs, seed=0.0, inside=False, marks=None):
    """Fluted board: brown liner, ribs showing through, soaked from the floor up, scuffed."""
    def recipe(g):
        at = g.x if ribs == 'x' else g.z
        wave = g.sin(at * 900.0 + g.noise(3, 2, offset=seed) * 4.0)
        pulp = g.noise(260, 5, 0.75, (1, 0.35, 1), seed)
        blot = g.wide(g.noise(7, 6, 0.6, offset=seed + 2))
        col = g.mix(blot, (0.135, 0.083, 0.045), (0.27, 0.18, 0.10))
        col = g.shade(col, 0.80 + pulp * 0.36 + wave * 0.035)
        fleck = g.step(g.noise(480, 2, 0.5, (1, 0.3, 1), seed + 6), 0.66, 0.72)
        col = g.mix(fleck * 0.5, col, (0.09, 0.055, 0.03))
        # What came up from the floorboards, and stopped in a brown line.
        up = g.y + (g.noise(9, 5, 0.6, offset=seed + 4) - 0.5) * 0.16
        soak = g.step(up, 0.075, 0.055)
        line = g.step(up, 0.05, 0.066) * g.step(up, 0.088, 0.07)
        col = g.mix(soak * 0.65, col, g.times(col, (0.42, 0.34, 0.27)))
        col = g.mix(line * 0.7, col, (0.085, 0.05, 0.026))
        col = kit.stained(g, col, 0.85, 5.5, seed)
        mould = g.step(g.noise(38, 6, 0.72, offset=seed + 9) + soak * 0.12, 0.62, 0.72) * (0.35 + soak * 0.6)
        col = g.mix(mould, col, (0.085, 0.088, 0.06))
        # Corners rubbed until the liner went furry and pale, and split.
        near = g.min((W / 2 - g.abs(g.x)) * 1.0 + g.abs(D / 2 - g.abs(g.z)), g.abs(g.x) * -1.0 + W / 2 + 0.2 + g.abs(H - g.y))
        near = g.min(near, g.abs(H - g.y) + 0.002)
        rub = g.step(near + (g.noise(60, 5, 0.7, offset=seed + 11) - 0.5) * 0.045, 0.011, 0.002)
        col = g.mix(rub * 0.75, col, g.shade((0.44, 0.34, 0.22), 0.6 + pulp * 0.8))
        # The liner has let go in sheets and shows the ribs; its torn edge is pale.
        sheet = g.noise(6.5, 6, 0.6, (1, 0.7, 1), seed + 50, 0.5) + soak * 0.05
        gone = g.step(sheet, 0.60, 0.607)
        tear = g.step(sheet, 0.588, 0.60) * g.step(sheet, 0.612, 0.602)
        col = g.mix(gone, col, g.shade((0.155, 0.10, 0.057), 0.62 + g.step(g.sin(at * 900.0), -0.5, 0.5) * 0.6))
        col = g.mix(tear * 0.8, col, (0.40, 0.31, 0.2))
        split = g.step(g.noise(16, 6, 0.6, (2.6, 0.4, 2.6), seed + 14, 1.2), 0.695, 0.71)
        col = g.mix(split, col, g.shade((0.13, 0.082, 0.045), 0.5 + g.step(g.sin(at * 900.0), -0.2, 0.4)))
        if marks:
            for img, u, v, tone, k in marks(g):
                pic = g.image(img, u, v)
                col = g.mix(pic.alpha * k * (0.5 + g.step(pulp, 0.36, 0.5) * 0.5), col, tone)
        col = g.shade(col, 1.0 - g.crease(0.09) * (0.75 if inside else 0.45))
        h = wave * (0.00012 + gone * 0.0006) - gone * 0.0007 + pulp * 0.0003 - split * 0.0011 + rub * pulp * 0.0006 - g.step(g.noise(11, 5, 0.6, offset=seed + 30, distort=1.0), 0.5, 0.505) * 0.0004
        return kit.settle(g, col, 0.93, 0.5, h, seed)
    return recipe


def flute(g):
    """The cut edge: two liners with a wave between them."""
    wave = g.sin((g.x + g.z) * 850.0)
    return {'color': g.shade(g.mix(g.step(wave, -0.3, 0.3), (0.05, 0.03, 0.017), (0.36, 0.26, 0.16)), 0.6 + g.noise(200, 4) * 0.7), 'rough': 0.96, 'height': wave * 0.0008}


def tape(g):
    """Gummed paper tape, gone the colour of tea, letting go at one end."""
    n = g.wide(g.noise(20, 6, 0.65))
    col = g.mix(n, (0.27, 0.165, 0.07), (0.42, 0.30, 0.15))
    col = g.mix(g.step(g.noise(90, 5, 0.7, offset=4), 0.6, 0.68) * 0.6, col, (0.12, 0.068, 0.03))
    ruck = g.noise(75, 4, 0.6, (1, 1, 0.25), 7)
    return kit.settle(g, col, 0.55 + n * 0.25, 0.6, ruck * 0.0011)


def newsprint(seed=0.0):
    def recipe(g):
        warp = (g.noise(8, 3, offset=seed) - 0.5) * 0.03
        row = g.math('PINGPONG', (g.z + warp + g.y * 0.6) * 150.0, 0.5) * 2.0
        words = g.step(g.noise(95, 2, 0.4, (1.6, 0.6, 0.02), seed + 3), 0.44, 0.5)
        colm = g.step(g.math('PINGPONG', (g.x + warp) * 9.0, 0.5), 0.035, 0.05)
        ink = g.step(row, 0.42, 0.62) * words * colm * g.step(g.noise(5, 3, offset=seed + 8), 0.38, 0.44)
        head = g.step(g.noise(7, 1, 0.3, offset=seed + 12), 0.66, 0.68) * g.step(g.noise(60, 2, 0.4, (1.4, 1, 0.4), seed), 0.44, 0.5)
        col = g.mix(g.wide(g.noise(6, 5, offset=seed + 5)), (0.36, 0.285, 0.16), (0.50, 0.43, 0.28))
        col = kit.stained(g, col, 0.7, 7, seed)
        col = g.mix(g.max(ink * 0.62, head * 0.75), col, (0.06, 0.053, 0.045))
        col = g.shade(col, 1.0 - g.crease(0.04) * 0.6)
        return kit.settle(g, col, 0.94, 0.4, g.noise(160, 4) * 0.0004, seed)
    return recipe


def ink_marks():
    """A wine glass and arrows from the factory; and her marker: a plate, crossed twice, underlined."""
    glass = [([(.25, .9), (.30, .62), (.42, .52), (.5, .5), (.58, .52), (.70, .62), (.75, .9), (.25, .9)], .045, (0, 0, 0)), ([(.5, .5), (.5, .2)], .045, (0, 0, 0)), ([(.32, .18), (.68, .18)], .05, (0, 0, 0))]
    arrows = [([(x, .15), (x, .8)], .07, (0, 0, 0)) for x in (.3, .7)] + [([(x - .14, .62), (x, .86), (x + .14, .62)], .07, (0, 0, 0)) for x in (.3, .7)] + [([(.1, .06), (.9, .06)], .05, (0, 0, 0))]
    ring = [(.33 + .24 * math.cos(a) * (1 + .03 * math.sin(3 * a)), .55 + .27 * math.sin(a)) for a in [i * .33 for i in range(21)]]
    ring2 = [(.33 + .15 * math.cos(a), .55 + .17 * math.sin(a)) for a in [i * .4 + 1 for i in range(17)]]
    hand = [(ring, .035, (0, 0, 0)), (ring2, .028, (0, 0, 0)), ([(.68, .8), (.67, .35), (.72, .33)], .035, (0, 0, 0)), ([(.63, .82), (.635, .68), (.68, .62), (.725, .68), (.73, .83)], .03, (0, 0, 0)),
            ([(.86, .83), (.90, .6), (.87, .32)], .035, (0, 0, 0)), ([(.86, .83), (.82, .6), (.87, .55)], .03, (0, 0, 0)), ([(.1, .16), (.5, .12), (.93, .18)], .035, (0, 0, 0)), ([(.14, .1), (.9, .12)], .025, (0, 0, 0))]
    out = []
    for i, strokes in enumerate((glass, arrows, hand)):
        path = os.path.join(bpy.app.tempdir, "ink%d.png" % i)
        img = kit.picture(strokes, (1, 1, 1), path, (256, 256))
        # black on white becomes black with alpha
        import numpy as np
        px = np.empty(len(img.pixels), np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(-1, 4)
        px[:, 3] = 1 - px[:, 0]
        px[:, :3] = 0
        im = bpy.data.images.new("mark%d" % i, 256, 256, alpha=True)
        im.pixels.foreach_set(px.ravel())
        im.pack()
        out.append(im)
    return out


GLASS, ARROWS, HAND = ink_marks()


def printed(g):
    red = (0.17, 0.045, 0.03)
    return [(GLASS, (g.x + 0.21) / 0.085, (g.y - 0.12) / 0.085, red, 0.85), (ARROWS, (g.x + 0.115) / 0.085, (g.y - 0.12) / 0.085, red, 0.85),
            (HAND, (g.x - 0.0) / 0.22, (g.y - 0.09) / 0.17, (0.012, 0.012, 0.016), 0.95)]


M = {
    'x': kit.material('x', kraft('x', 0.0)), 'z': kit.material('z', kraft('z', 3.0)), 'xm': kit.material('xm', kraft('x', 5.0, marks=printed)),
    'zi': kit.material('zi', kraft('z', 8.0, True)), 'xi': kit.material('xi', kraft('x', 11.0, True)), 'flute': kit.material('flute', flute, 0.01),
    'tape': kit.material('tape', tape), 'news': kit.material('news', newsprint(0)), 'news2': kit.material('news2', newsprint(4)),
}


def panels(s, sag, seed, front):
    """Four sides that have forgotten how to be flat. Corners stay corners."""
    def bow(u, v):
        return (sag * math.sin(math.pi * u) ** 0.8 * math.sin(math.pi * min(v * 0.85 + 0.12, 1.0))
                + 0.005 * wob(u * 3, v * 2, seed, 1.0) * math.sin(math.pi * u))

    def low(u, v):          # the bottom edge has crept outwards in the wet, the top edge waves
        return 0.007 * math.exp(-v * 14) * (1 + 0.6 * wob(u * 5, 0, seed + 2, 1.0)), 0.004 * wob(u * 4, 3, seed, 1.0) * v

    def side(a, b, nx, nz, mat, inner):
        def fn(u, v):
            out, y = bow(u, v) + low(u, v)[0], v * H + low(u, v)[1]
            return a[0] + (b[0] - a[0]) * u + nx * out, y, a[1] + (b[1] - a[1]) * u + nz * out
        s.sheet(fn, 16, 11, mat, T, 'flute', inner)
        return lambda u: fn(u, 1.0)
    w, d = W / 2, D / 2
    top = {
        'front': side((-w, d), (w, d), 0, 1, front, 'xi'), 'back': side((w, -d), (-w, -d), 0, -1, 'x', 'xi'),
        'right': side((w, d), (w, -d), 1, 0, 'z', 'zi'), 'left': side((-w, -d), (-w, d), -1, 0, 'z', 'zi'),
    }
    s.box((-w + T, 0.0, -d + T), (w - T, T, d - T), 'xi')
    return top


def flap(s, edge, inward, length, a0, a1, mats, seed, torn=0.0, cut=0.012, sag=0.0, nv=9):
    """Hinged on a top edge. The angle runs from a0 at the crease to a1 at the tip:
    0 lies shut, 90 stands up, 180 lies open, more hangs down outside."""
    path = []
    y = q = 0.0
    for j in range(nv + 1):
        path.append((q, y))
        a = math.radians(a0 + (a1 - a0) * (j / nv) ** 1.4)
        q += math.cos(a) * length / nv
        y += math.sin(a) * length / nv

    def fn(u, v):
        inset = cut + 0.022 * v
        x, y0, z = edge(inset + (1 - 2 * inset) * u)
        reach = v * (1 - torn * (0.5 + 0.5 * wob(u * 9, seed, 0, 1.0) + 0.35 * wob(u * 40, seed, 5, 1.0)))
        k = min(reach * nv, nv - 1e-6)
        i = int(k)
        q_, h_ = (path[i][m] + (path[i + 1][m] - path[i][m]) * (k - i) for m in (0, 1))
        curl = 0.011 * wob(u * 3, v * 2, seed, 1.0) * v - sag * math.sin(math.pi * u) * v
        return x + inward[0] * q_, y0 + 0.001 + h_ + curl, z + inward[1] * q_
    s.sheet(fn, 14, nv, mats[1], T, 'flute', mats[0])


def build_open():
    s = Shape("open", ['x', 'z', 'xm', 'xi', 'zi', 'flute'])
    top = panels(s, 0.013, 1.0, 'xm')
    flap(s, top['front'], (0, -1), D / 2 - 0.004, 208, 236, ('x', 'xi'), 2.0)
    flap(s, top['back'], (0, 1), D / 2 - 0.004, 96, 128, ('x', 'xi'), 5.0)
    flap(s, top['right'], (-1, 0), 0.165, 150, 205, ('z', 'zi'), 7.0, torn=0.42)
    flap(s, top['left'], (1, 0), 0.165, 118, 160, ('z', 'zi'), 9.0)
    return s.finish(M, 50, fix=False)


def build_taped():
    s = Shape("taped", ['x', 'z', 'xm', 'xi', 'zi', 'flute', 'tape'])
    top = panels(s, 0.017, 21.0, 'xm')
    def lid(x, z):
        u, c = min(max(x / W + 0.5, 0), 1), max(1 - abs(z) / (D / 2), 0.0)
        return H + 0.004 - (0.019 + 0.004 * wob(x * 6, 0, 3, 1.0)) * math.sin(math.pi * u) * c ** 1.3 + 0.0025 * wob(x * 9, z * 9, 8, 1.0) * c

    for sign, mat in ((1, 'x'), (-1, 'x')):
        def half(u, v, sign=sign):
            x, _, z0 = top['front' if sign > 0 else 'back'](0.004 + 0.992 * u)
            gap = 0.0025 + 0.002 * wob(u * 7, sign, 1, 1.0)
            z = z0 + (sign * gap - z0) * v
            return x, lid(x, z) * min(v * 6, 1) + (H + 0.001) * (1 - min(v * 6, 1)) - (0.004 if sign < 0 else 0) * v * 0.5, z
        s.sheet(half, 20, 10, mat, T, 'flute', 'xi')

    def strip(u, v):
        x = (u - 0.5) * (W + 0.17)
        z = (v - 0.5) * 0.052 + 0.004 * math.sin(u * 5)
        over = abs(x) - W / 2 - 0.004
        y = lid(x, z) + 0.0016 + 0.0009 * wob(x * 40, z * 30, 3, 1.0)
        if over > 0:
            side = 1 if x > 0 else -1
            peel = 0.05 * max(over / 0.081 - 0.3, 0) ** 1.3 if side > 0 else 0.0
            return side * (W / 2 + 0.013 + peel - 0.004 * over / 0.08), y - 0.002 - over * (1.0 if side < 0 else 0.93), z + (0.24 * peel if peel else 0)
        return x, y, z
    s.sheet(lambda u, v: strip(u, 1 - v), 60, 4, 'tape', 0.0006)

    def crushed(x, y, z):       # something heavy was stood on this corner, then taken off it
        k = math.exp(-(((x + 0.25) / 0.10) ** 2 + ((z - 0.18) / 0.09) ** 2)) * max(y / H, 0) ** 2
        return x + 0.022 * k, y - 0.030 * k, z - 0.014 * k
    s.warp(crushed)
    return s.finish(M, 50, fix=False)


def build_packing():
    """Newspaper pushed down into the box to make a nest."""
    s = Shape("packing", ['news', 'news2'])
    for k, (mat, hh) in enumerate((('news', 0.0), ('news2', 0.018))):
        def fn(u, v, k=k, hh=hh):
            x, z = (u - 0.5) * (W - 0.03), (0.5 - v) * (D - 0.03)
            r = max(abs(x) / (W / 2), abs(z) / (D / 2))
            ridge = 1 - abs(wob(x, z, k, 9.0, 3 + k)) * 1.6
            y = 0.165 + hh + 0.05 * r ** 3 + 0.035 * ridge * (0.35 + r) + 0.018 * wob(x, z, k, 22.0, 9)
            return x * (0.98 - 0.02 * ridge), y, z * (0.98 - 0.03 * ridge)
        s.sheet(fn, 40, 30, mat, 0.0)
    for k, (cx, cz, a, ln) in enumerate(((0.17, 0.10, 0.5, 0.16), (-0.19, -0.06, 2.4, 0.15), (0.05, -0.15, -1.4, 0.14))):     # corners sticking up
        def leaf(u, v, k=k, cx=cx, cz=cz, a=a, ln=ln):
            q, r = (u - 0.5) * ln * 1.1, v * ln
            lift = r * 0.75 + 0.02 * wob(u * 3, v * 3, k, 1.0)
            out = 0.03 * v * v + 0.018 * wob(u * 4, v * 2, k + 5, 1.0)
            return cx + math.cos(a) * q + math.sin(a) * out, 0.17 + lift * (1 - abs(u - 0.5) * 0.7), cz + math.sin(a) * q - math.cos(a) * out
        s.sheet(leaf, 12, 12, 'news2' if k % 2 else 'news', 0.0004)
    return s.finish(M, 28, fix=False)


def build_wad():
    """One sheet, made into a ball by somebody in a hurry."""
    import bmesh
    s = Shape("wad", ['news'])
    bmesh.ops.create_icosphere(s.bm, subdivisions=4, radius=1.0)
    for v in s.bm.verts:
        n = v.co.normalized()
        f = abs(wob(n.x, n.y, n.z, 1.5, 4)) * 0.9 + abs(wob(n.x, n.y, n.z, 3.1, 8)) * 0.35
        r = 0.066 * (1.12 - f * 0.55)
        v.co = V(n.x * r * 1.15, max(n.z * r * 0.85 + 0.05, 0.001), n.y * r)
    return s.finish(M, 14)


pieces = [build_open(), build_taped(), build_packing(), build_wad()]
kit.unwrap(pieces, {"packing": 0.75, "wad": 0.9}, margin=0.003, angle=60)
kit.bake(pieces, os.path.join(OUT, "cardboard_box"), 512 if "--draft" in ARGS else 1024, 6 if "--draft" in ARGS else 14, arm=512)
kit.export(pieces, os.path.join(OUT, "cardboard_box.glb"))
if LOOK:
    kit.baked_look(pieces, os.path.join(OUT, "cardboard_box"))
    for o, at in zip(pieces, ((0, 0, 0), (0.72, 0, -0.1), (0, 0, 0), (0.33, 0, 0.32))):
        o.location = V(*at)
    kit.floor()
    kit.look(os.path.join(LOOK, "carton_a.jpg"), (0.30, 0.95, 1.25), (0.36, 0.14, 0), 32)
    kit.look(os.path.join(LOOK, "carton_b.jpg"), (0.98, 0.50, 0.55), (0.76, 0.24, 0.05), 35)
