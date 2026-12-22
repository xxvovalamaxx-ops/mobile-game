"""The lobby's plaster, paint and ceiling as real sheets, two storeys high.

  blender -b --factory-startup -P tools/models/lobby_shell.py -- [--only walls|ceiling]

The kitchen's recipe (kitchen_shell.py): a coat of plaster, blown off in places down to the
laths or the brick, and over it oil paint in plates that crack, lift and curl; painted by
position (kitchen_shell.gdshader). What happened here: the skylight broke. Rain comes in at
its rim, runs along the ceiling to the east wall and down behind the plaster, which has come
off there in sheets as big as doors. Under the balcony and along the west wall it stayed dry,
and the paint only crazed and shed a few plates. True positions in the game's metres; the flat
boxes of the building stay behind, so nothing here is walked on or stood against.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, cells, distance, fbm, flat, jag, perlin, smooth, turned   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "lobby")
KINDS = dict(ceiling=0, paint=1, coat=2, lath=3, dark=4, board=5)
TOP = 6.2

kit.reset()


def hole(g, holes):
    """Metres outside every opening."""
    out = np.full(g.x.shape, 9.0, np.float32)
    for x0, y0, x1, y1 in holes:
        out = np.minimum(out, np.maximum(np.maximum(x0 - g.x, g.x - x1), np.maximum(y0 - g.y, g.y - y1)))
    return out


def laths(b, at, frame, area, seed, pitch=0.0385, far=False):
    """Split laths nailed up by eye over a dark gap; some snapped, some gone. `area`: x0, y0, x1, y1."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = area
    v = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    b.add(at(v, np.full(4, 0.0006)), [(0, 1, 2), (0, 2, 3)], "dark", v)
    y = y0 + pitch * 0.4
    while y < y1 - 0.01:
        gone = rng.random()
        spans = [(x0, x1)]
        if gone < 0.10:
            y += pitch
            continue
        if gone < 0.34:
            cut = x0 + (x1 - x0) * rng.uniform(0.2, 0.8)
            spans = [(x0, cut - rng.uniform(0.0, 0.09)), (cut + rng.uniform(0.0, 0.12), x1)]
        for s0, s1 in spans:
            if s1 - s0 < 0.03:
                continue
            loose = len(spans) > 1
            c = at(np.array([[(s0 + s1) / 2, y]]), np.array([0.0050 + (rng.uniform(0, 0.006) if loose else 0)]))[0]
            m = frame @ turned(rng.normal(0, 0.05 if loose else 0.01), rng.normal(0, 0.03 if loose else 0.0), rng.normal(0, 0.035 if loose else 0.010))
            hx, hy = (s1 - s0) / 2, 0.0145 + rng.uniform(-0.0025, 0.002)
            k = len(b.parts)
            b.block((-hx, -hy, -0.0034), (hx, hy, 0.0034), "lath", 0.0 if far else 0.001, grain=0, wob=0.0 if far else 0.0016, seed=int(y * 900) % 97, step=0.0 if far else 0.3, mask=(0, 0, float(rng.random()), 0))
            q, t, mat, flow, mask = b.parts[k]
            b.parts[k] = (c + q @ m.T, t, mat, flow, mask)
        y += pitch * rng.uniform(0.94, 1.06)


def wall(name, origin, along, x0, x1, y0, y1, holes, seed, blown=(), torn=(), kept=(), dry=0.0, step=0.2, tol=0.0085, plate=0.42, foot=True):
    """The stretch x0..x1, y0..y1 of one wall. `origin`: the wall's left foot as you face it. `blown`: plaster
    gone to the laths; `torn`: paint gone; `kept`: paint that held. All (x, y, half width, half height)."""
    b = Body(name)
    at = flat(origin, along, (0, 1, 0))
    g = Grid(x0, y0, x1, y1, 0.005)
    wx, wy = jag(g.x, g.y, seed, 1.0)
    whole = np.minimum(g.inside(0.0) + 0.0005, hole(g, holes))

    def ragged(cx, cy, rx, ry, k):
        r = min(rx, ry)
        return (1 - np.hypot((wx - cx) / rx, (wy - cy) / ry) + 0.75 * fbm(wx + k, wy, 0.55 / r, 4, seed + 70)) * r
    off = np.full(g.x.shape, -1.0, np.float32)
    for cx, cy, rx, ry in blown:
        off = np.maximum(off, ragged(cx, cy, rx, ry, cx * 3))
    swell = 0.0045 * fbm(g.x, g.y, 0.8, 3, seed + 5)
    # Where a hole has opened, what is left round it has let go of the laths and leans out.
    belly = 0.022 * np.clip(1 - np.abs(off + 0.10) / 0.16, 0, 1) ** 2 * smooth(-0.2, 0.4, fbm(g.x, g.y, 1.6, 2, seed + 6))
    coat = np.minimum(whole, -off)
    b.sheet(coat, g, at, 0.011, "coat", depth=lambda p: g.read(swell, p) + g.read(belly, p) + 0.0012 * perlin(p[:, 0] * 19, p[:, 1] * 19, seed),
            step=step * 1.8, tol=tol * 1.4, small=0.006, ring=0, wob=0.004)
    frame = np.stack([np.array(along, float), np.array((0, 1.0, 0)), np.cross(along, (0, 1, 0))], 1)
    for cx, cy, rx, ry in blown:
        a = (max(cx - rx * 1.7, x0 + 0.002), max(cy - ry * 1.7, y0 + 0.002), min(cx + rx * 1.7, x1 - 0.002), min(cy + ry * 1.7, y1 - 0.002))
        if a[2] - a[0] > 0.05 and a[3] - a[1] > 0.05:
            laths(b, at, frame, a, seed + int(cx * 40) % 90, far=cy > 4.0)
    cx_, cy_, own, crack = cells(wx, wy, plate, seed + 40)
    F = 0.045 + 0.085 * fbm(wx, wy, 1.3, 4, seed + 50) + 0.016 * fbm(wx, wy, 9, 3, seed + 51) + dry * 0.06
    if foot:                                  # damp rises out of the ground
        F = F - 0.075 * (1 - smooth(0.0, 0.5 + 0.2 * fbm(g.x, 0 * g.x, 0.9, 2, seed + 8), g.y))
    for cx, cy, rx, ry in torn:
        F = np.minimum(F, -ragged(cx, cy, rx, ry, cx * 5) + 0.012 * fbm(wx, wy, 12, 3, seed + 52))
    for cx, cy, rx, ry in kept:
        F = np.maximum(F, ragged(cx, cy, rx, ry, cx * 7) + 0.012 * fbm(wx, wy, 12, 3, seed + 53))
    gap = 0.0016 + 0.0075 * smooth(0.45, 0.95, own)
    F = np.minimum(np.minimum(F, coat - 0.004 - 0.008 * smooth(-0.2, 0.6, fbm(wx, wy, 6, 3, seed + 54))), np.where(own > 0.35 + 0.3 * dry, crack - gap, 1.0))
    near = distance(F > 0, g.g, 0.12)
    loose = smooth(0.35, 0.95, own) * smooth(-0.5, 0.35, fbm(g.x, g.y, 2.3, 2, seed + 60))
    # The big ones by a hole have peeled right over: a hand's breadth off the wall at the edge.
    flag = smooth(0.62, 0.78, own) * np.clip(1 + off / 0.35, 0, 1) if len(blown) else np.zeros_like(own)

    def curl(p):
        k = 1 - np.clip(g.read(near, p) / 0.065, 0, 1)
        f = 1 - np.clip(g.read(near, p) / 0.12, 0, 1)
        return 0.0112 + g.read(swell, p) + g.read(belly, p) + 0.0008 + (0.0030 + 0.028 * g.read(loose, p)) * k ** 2.0 + 0.085 * g.read(flag, p) * f ** 1.7
    b.sheet(F, g, at, 0.0026, "paint", depth=curl, step=step, tol=tol, small=0.005, ring=(0.018, 0.055) if len(blown) else 0.018, own=lambda p: g.read(own, p), under=None,
            lift=lambda p: np.maximum(g.read(loose, p), g.read(flag, p)) * (1 - np.clip(g.read(near, p) / 0.065, 0, 1)), wob=0.0005)
    return b


def tongues(name, origin, along, rims, seed):
    """Paint that let go in lengths with a skin of plaster on its back, and hangs: down from above a hole,
    folded out over itself from below, or by one side like an opened page. `rims`: (x, y, rx, ry, how many)."""
    b = Body(name)
    at = flat(origin, along, (0, 1, 0))
    rng = np.random.default_rng(seed)
    for cx, cy, rx, ry, count in rims:
        for k in range(count):
            a = math.tau * (k + rng.uniform(0.2, 0.8)) / count
            out = np.array((math.cos(a) / rx, math.sin(a) / ry))
            out /= np.hypot(*out)                      # away from the middle of the hole
            root = np.array((cx + rx * 0.96 * math.cos(a), cy + ry * 0.96 * math.sin(a))) + out * rng.uniform(0.03, 0.10)
            peel = -out + np.array((0, rng.uniform(-0.25, 0.05)))                # it came away from the hole's side first
            peel /= np.hypot(*peel)
            edge = np.array((peel[1], -peel[0]))
            up = peel[1]                                # 1: held at its foot, and falls over; -1: held at the top
            wide, long = rng.uniform(0.13, 0.36), rng.uniform(0.22, 0.52) * (1.0 if up < 0.3 else 0.85)
            most = rng.uniform(1.7, 2.7) if up > 0.3 else rng.uniform(0.35, 1.1) if up < -0.5 else rng.uniform(0.7, 1.7)
            n, m = 9, 13
            s, t = np.meshgrid(np.linspace(-0.5, 0.5, n), np.linspace(0, 1, m), indexing="ij")
            bite = 1 - (rng.uniform(0.35, 0.95) * t ** rng.uniform(1.4, 2.8)) + 0.24 * perlin(t * 4.1 + k, s * 1.2 + seed, seed + k)
            skew = rng.uniform(-0.35, 0.35) * t + 0.10 * perlin(t * 3.0, s * 0 + k, seed + 9)
            run = long * (1 + 0.30 * perlin(s * 3.3 + k * 1.7, s * 0 + seed, seed + 4))
            turn = most * (t ** 1.5) * (1 + 0.5 * s * rng.uniform(-1, 1)) + 0.5 * max(up, 0) * t ** 4
            step = run / (m - 1)
            along_ = np.cumsum(np.cos(turn), 1) * step - np.cos(turn[:, :1]) * step
            off = np.cumsum(np.sin(turn), 1) * step - np.sin(turn[:, :1]) * step
            p = root + (s * wide * bite + skew * wide)[..., None] * edge + along_[..., None] * peel
            off = off + 0.012 + 0.010 * (1 - (2 * s) ** 2) * t + 0.006 * perlin(s * 5, t * 5 + k, seed + 11)
            v = at(p.reshape(-1, 2), off.ravel()).reshape(n, m, 3)
            flow = (root + (s * wide * bite + skew * wide)[..., None] * edge + (t * run)[..., None] * peel).reshape(-1, 2)      # the paint it was, still in place
            grain = np.cross(v[2:, 1:-1] - v[:-2, 1:-1], v[1:-1, 2:] - v[1:-1, :-2])
            nor = np.zeros_like(v)
            nor[1:-1, 1:-1] = grain
            for _ in range(2):
                nor[0], nor[-1], nor[:, 0], nor[:, -1] = nor[1], nor[-2], nor[:, 1], nor[:, -2]
            nor /= np.maximum(np.linalg.norm(nor, axis=2, keepdims=True), 1e-9)
            face = np.cross(along, (0, 1.0, 0))
            if (nor[:, 0] @ face).mean() < 0:
                nor = -nor
            i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
            q = (i * m + j).ravel()
            tri = np.vstack([np.stack([q, q + 1, q + m], 1), np.stack([q + 1, q + m + 1, q + m], 1)])
            w = v.reshape(-1, 3)
            front = np.cross(w[tri[0, 1]] - w[tri[0, 0]], w[tri[0, 2]] - w[tri[0, 0]]) @ nor[0, 0]
            tri = tri if front > 0 else tri[:, ::-1]
            near = np.minimum(np.minimum((s + 0.5), (0.5 - s)) * wide * np.abs(bite), (1 - t) * long).ravel()
            mask = np.stack([1 - smooth(0.0, 0.03, near), np.clip(t.ravel() * 1.2, 0, 1), np.full(n * m, rng.random()), np.zeros(n * m)], 1)
            thick = rng.uniform(0.0022, 0.0045)
            back = (v - nor * thick).reshape(-1, 3)
            b.add(w, tri, "paint", flow, mask)
            b.add(back, tri[:, ::-1], "coat", flow, mask)
            ring = np.concatenate([np.arange(m), np.arange(1, n) * m + m - 1, np.arange(m - 2, -1, -1) + (n - 1) * m, np.arange(n - 2, 0, -1) * m])
            r2, c = np.roll(ring, -1), len(ring)
            rim = np.vstack([w[ring], back[ring]])
            e = np.arange(c)
            f = (e + 1) % c
            side = np.vstack([np.stack([e, f, e + c], 1), np.stack([f, f + c, e + c], 1)])
            mid = w.mean(0)
            g = np.cross(rim[side[m + 2, 1]] - rim[side[m + 2, 0]], rim[side[m + 2, 2]] - rim[side[m + 2, 0]])
            side = side if g @ (rim[side[m + 2, 0]] - mid) > 0 else side[:, ::-1]
            mm = np.vstack([mask[ring], mask[ring]])
            mm[:, 3] = 1.0
            b.add(rim, side, "coat", np.vstack([flow[ring], flow[ring]]), mm)
    return b


def walls():
    out = []
    E, W, N, S = (8.9, 0, 8.1), (0.1, 0, 13.9), (0.1, 0, 8.1), (8.9, 0, 13.9)
    # East, on the right as you come in: the water's way down. Laths bare in two places as big as a door.
    blown = [(2.45, 3.15, 0.92, 1.05), (1.25, 4.75, 0.40, 0.46), (4.2, 2.0, 0.46, 0.66), (3.7, 5.3, 0.42, 0.32)]
    torn = [(2.5, 3.15, 1.12, 1.3), (1.3, 4.7, 0.6, 0.72), (4.2, 2.0, 0.66, 0.9), (3.7, 5.3, 0.8, 0.55), (2.9, 0.9, 0.6, 0.45), (5.2, 3.9, 0.35, 0.8)]
    kept = [(0.55, 2.2, 0.38, 0.6), (0.6, 0.9, 0.4, 0.35), (3.35, 1.75, 0.28, 0.42), (1.75, 1.7, 0.42, 0.5), (5.2, 1.3, 0.4, 0.5), (4.9, 5.0, 0.35, 0.3), (0.45, 5.5, 0.3, 0.4)]
    out.append((wall("e", E, (0, 0, 1), 0, 5.8, 0.0, TOP, [], 131, blown, torn, kept, step=0.2, tol=0.0078), 2, (11.0,), 3.1))
    out.append(tongues("tongues", E, (0, 0, 1), [(2.45, 3.15, 0.92, 1.05, 15), (4.2, 2.0, 0.46, 0.66, 8), (1.25, 4.75, 0.40, 0.46, 7), (3.7, 5.3, 0.42, 0.32, 5)], 517))
    # West, behind the chairs: dry. The paint has crazed, and gone where backs and rain in the door reached it.
    torn = [(3.0, 0.42, 1.0, 0.18), (0.9, 1.9, 0.35, 0.5), (4.6, 2.6, 0.45, 0.3), (1.6, 4.6, 0.8, 0.5), (5.3, 0.6, 0.35, 0.4)]
    out.append((wall("w", W, (0, 0, -1), 0, 5.8, 0.0, TOP, [], 151, [(0.95, 1.85, 0.15, 0.2)], torn, dry=0.65, step=0.25, tol=0.0098, plate=0.55), 2, (11.0,), 3.1))
    # North, under the balcony: the opening to the corridor and the dead door, both in their casings.
    holes = [(3.24, -1, 4.66, 2.28), (6.32, -1, 7.78, 2.28)]
    torn = [(5.55, 1.6, 0.42, 1.0), (5.6, 2.6, 0.7, 0.3), (2.2, 0.7, 0.5, 0.35), (8.3, 2.3, 0.4, 0.4), (3.0, 2.6, 0.35, 0.22)]
    out.append((wall("n", N, (1, 0, 0), 0, 8.8, 0.0, 2.985, holes, 171, [(5.7, 1.35, 0.17, 0.34), (1.95, 0.75, 0.16, 0.12)], torn, dry=0.45, step=0.18, tol=0.0070, plate=0.48), 0, (3.0, 6.0), 9.0))
    # South, behind you: windows and the front door. Water ran down from every sill.
    sill = lambda x: 8.8 - (x - 0.1)
    holes = [(sill(5.21), -1, sill(3.79), 2.28)]
    for x in (1.95, 7.75):
        holes.append((sill(x) - 0.88, 0.90, sill(x) + 0.88, 2.42))
    for x in (1.95, 4.75, 7.75):
        holes.append((sill(x) - 0.88, 3.90, sill(x) + 0.88, 5.42))
    torn = [(sill(1.95), 0.55, 0.8, 0.35), (sill(7.75), 0.55, 0.7, 0.33), (sill(1.95), 3.3, 0.6, 0.5), (sill(4.75), 3.4, 0.7, 0.35), (sill(7.75), 3.2, 0.6, 0.6), (sill(6.3), 2.0, 0.3, 0.7)]
    out.append((wall("s", S, (-1, 0, 0), 0, 8.8, 0.0, TOP, holes, 191, [(sill(6.45), 1.7, 0.16, 0.3)], torn, dry=0.25, step=0.28, tol=0.0112), 0, (3.05, 5.95), 3.1))
    return out


def skirting():
    """Fourteen centimetres of painted deal, nailed to plugs that have rusted through. Some lengths have sprung,
    some lie on the floor in front of where they were, a few are gone."""
    b = Body("skirting")
    rng = np.random.default_rng(411)
    runs = [((0.1, 8.1), (3.33, 8.1), (0, 1)), ((4.77, 8.1), (6.43, 8.1), (0, 1)), ((0.1, 13.9), (0.1, 8.1), (1, 0)), ((8.9, 10.2), (8.9, 13.9), (-1, 0)), ((3.78, 13.9), (0.1, 13.9), (0, -1)), ((8.9, 13.9), (5.22, 13.9), (0, -1))]
    for (ax, az), (bx, bz), (nx, nz) in runs:
        way = np.array((bx - ax, bz - az), float)
        full = np.hypot(*way)
        way /= full
        s = 0.02
        while s < full - 0.1:
            long = min(rng.uniform(1.1, 2.5), full - s - 0.01)
            fate = rng.random()
            wet = 1.0 if ax > 8 or bz < 9 and ax > 4 else 0.0
            if fate > 0.13 + 0.12 * wet:
                out = 0.0 if fate < 0.62 else rng.uniform(0.004, 0.02)
                flat_ = fate > 0.94
                mid = np.array((ax, 0.0, az)) + np.array((way[0], 0, way[1])) * (s + long / 2) + np.array((nx, 0, nz)) * (0.012 + out + (rng.uniform(0.1, 0.22) if flat_ else 0))
                e1 = np.array((way[0], 0.0, way[1]))
                f = np.stack([e1, np.array((0, 1.0, 0)), np.cross(e1, (0, 1, 0))], 1)
                yaw = rng.normal(0, 0.2) if flat_ else out / long * rng.choice((-1.6, 1.6))
                m = f @ turned(0, yaw, 0) @ turned(-math.pi / 2 if flat_ else rng.normal(0, 0.02), 0, 0)
                n = len(b.parts)
                b.block((-long / 2, 0.002, -0.009), (long / 2, 0.138, 0.009), "board", 0.003, grain=0, wob=0.0022, seed=int(s * 50) + int(ax * 9), step=0.09, mask=(0, 0, float(rng.random()), 0))
                q, t, mat, flow, mask = b.parts[n]
                if flat_:
                    mid = mid + np.array((0, 0.03, 0))
                b.parts[n] = (mid + q @ m.T, t, mat, flow, mask)
            s += long + 0.006
    return b


def ceiling():
    """6.2 m up: plaster on laths, rotted back from the skylight; joists and laths bare round it."""
    out = []
    X0, X1, Z0, Z1 = 0.1, 8.9, 8.1, 13.9
    at = flat((X0, TOP, Z0), (1, 0, 0), (0, 0, 1))              # looks down
    frame = np.stack([np.array((1.0, 0, 0)), np.array((0, 0, 1.0)), np.array((0, -1.0, 0))], 1)
    hx0, hx1, hz0, hz1 = 3.0 - X0, 6.0 - X0, 10.0 - Z0, 12.5 - Z0
    for _ in range(1):
        b = Body("ceiling")
        g = Grid(0, 0, 8.8, 5.8, 0.006)
        wx, wy = jag(g.x, g.y, 205, 0.8, 1.5)
        rim = np.maximum(np.maximum(hx0 - wx, wx - hx1), np.maximum(hz0 - wy, wy - hz1))          # metres outside the skylight
        whole = np.minimum(g.inside(0.0) + 0.0005, np.maximum(np.maximum(hx0 - g.x, g.x - hx1), np.maximum(hz0 - g.y, g.y - hz1)) - 0.03)
        # The coat went first at the rim, furthest on the east side where the water runs.
        back = 0.16 + 0.42 * np.clip(fbm(wx, wy, 0.55, 4, 208) + 0.35, 0, 1.2) + 0.30 * smooth(0, 1.2, wx - hx1)
        coat = np.minimum(whole, rim - back)
        b.sheet(coat, g, at, 0.012, "coat", depth=lambda p: 0.006 * (1 + fbm(p[:, 0], p[:, 1], 0.7, 3, 209)), step=0.34, tol=0.012, small=0.01, ring=0, wob=0.005)
        cx, cz, own, crack = cells(wx, wy, 0.5, 212)
        F = 0.13 + 0.17 * fbm(wx, wy, 0.8, 4, 260) + 0.010 * fbm(wx, wy, 7, 3, 261) - 0.16 * (1 - smooth(0.4, 1.7, rim)) - 0.12 * smooth(0.2, 1.8, wx - hx1)
        F = np.minimum(np.minimum(F, coat - 0.01), crack - 0.0035 - 0.012 * smooth(0.45, 1.0, own))
        F = np.where(own > 0.95, -1.0, F).astype(np.float32)
        near = distance(F > 0, g.g, 0.20)
        way = own * 47.0
        free = smooth(0.70, 0.74, own)
        reach = np.clip((wx - cx) * np.cos(way) + (wy - cz) * np.sin(way) + 0.14, 0, 0.5)
        hang = np.clip(reach * 0.012 * (1 - free) + free * (0.14 + 1.6 * np.mod(own * 13.7, 1.0)) * reach ** 1.7, 0, 0.26).astype(np.float32)

        def droop(p, g=g, near=near, hang=hang):
            k = 1 - np.clip(g.read(near, p) / 0.13, 0, 1)
            return 0.019 + g.read(hang, p) + 0.016 * k ** 2.0
        b.sheet(F, g, at, 0.0032, "ceiling", depth=droop, step=0.18, tol=0.0100, small=0.014, ring=0.03, own=lambda p, g=g, own=own: g.read(own, p), under="coat",
                lift=lambda p, d=droop: np.clip(d(p) / 0.09, 0, 1), wob=0.0008)
        out.append((b, 0, (4.5,), 11.0))
    # Laths in four runs round the hole, their ends over the edge; joists behind them.
    b = Body("rim")
    for k, area in enumerate([(hx0 - 1.0, hz0 - 0.95, hx1 + 1.25, hz0 - 0.03), (hx0 - 1.0, hz1 + 0.03, hx1 + 1.25, hz1 + 0.75), (hx0 - 0.85, hz0 - 0.03, hx0 - 0.03, hz1 + 0.03), (hx1 + 0.03, hz0 - 0.03, hx1 + 1.3, hz1 + 0.03)]):
        laths(b, at, frame, area, 300 + k, 0.046, True)
    rng = np.random.default_rng(311)
    for k in range(38):                        # broken ends that hang into the light
        side = k % 4
        u = rng.random()
        long = rng.uniform(0.10, 0.42)
        p = [(hx0 + u * (hx1 - hx0), hz0), (hx1, hz0 + u * (hz1 - hz0)), (hx0 + u * (hx1 - hx0), hz1), (hx0, hz0 + u * (hz1 - hz0))][side]
        yaw = [math.pi / 2, 0, -math.pi / 2, math.pi][side] + math.pi + rng.normal(0, 0.12)
        dip = rng.uniform(0.0, 0.9) ** 2
        q = frame @ turned(0, 0, yaw) @ turned(0, -dip, 0)
        c = at(np.array([p]), np.array([0.008]))[0] + q @ np.array((long * 0.35, 0, 0))
        n = len(b.parts)
        b.block((-long / 2, -0.0135, -0.0032), (long / 2, 0.0135, 0.0032), "lath", 0.0, grain=0, wob=0.0, seed=k, step=0.0, mask=(0, 0, float(rng.random()), 0))
        v, t, mat, flow, mask = b.parts[n]
        b.parts[n] = (c + v @ q.T, t, mat, flow, mask)
    out.append(b)
    return out


def cut(ob, axis, at, across):
    """One wall in pieces for the camera to leave out: every face goes to the piece its middle lies in, and
    keeps the normals it had, so no seam shows. `axis`/`at`: where it is cut along; `across`: the other cut,
    at that height for a wall, at that z for the ceiling. The game's axes."""
    me = ob.data
    n = len(me.polygons)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    loops = np.empty(n * 3, np.int32)
    me.loops.foreach_get("vertex_index", loops)
    nor = np.empty(n * 9, np.float32)
    me.corner_normals.foreach_get("vector", nor)
    uv = np.empty(n * 6, np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv)
    col = np.empty(n * 12, np.float32)
    me.color_attributes[0].data.foreach_get("color", col)
    name, layer, tint = ob.name, me.uv_layers.active.name, me.color_attributes[0].name
    mid = co[loops].reshape(-1, 3, 3).mean(1)
    game = np.stack([mid[:, 0], mid[:, 2], -mid[:, 1]], 1)            # Blender's z is the game's y
    other = 1 if name != "ceiling" else 2
    part = np.searchsorted(np.array(at), game[:, axis]) * 2 + (game[:, other] > across)
    out = []
    for k in np.unique(part):
        f = np.where(part == k)[0]
        corner = (f[:, None] * 3 + np.arange(3)).ravel()
        used, back = np.unique(loops[corner], return_inverse=True)
        m = bpy.data.meshes.new("%s_%d" % (name, k))
        m.from_pydata(co[used].tolist(), [], back.reshape(-1, 3).tolist())
        m.uv_layers.new(name=layer).data.foreach_set("uv", uv.reshape(-1, 2)[corner].ravel())
        c = m.color_attributes.new(tint, 'FLOAT_COLOR', 'CORNER')
        c.data.foreach_set("color", col.reshape(-1, 4)[corner].ravel())
        m.color_attributes.active_color = c
        m.normals_split_custom_set(nor.reshape(-1, 3)[corner].tolist())
        o = bpy.data.objects.new("%s_%d" % (name, k), m)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    bpy.data.objects.remove(ob)
    return out


def export(name, bodies, angle=35):
    obs = []
    for b in bodies:
        obs += cut(b[0].bare(KINDS, angle), *b[1:]) if isinstance(b, tuple) else [b.bare(KINDS, angle)]
    kit.pick(obs)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
    print("KIT", name, sum(len(o.data.polygons) for o in obs), "tris", os.path.getsize(os.path.join(OUT, name + ".glb")) // 1024, "KB")


if ONLY in ("", "walls"):
    export("shell_walls", walls() + [skirting()])
if ONLY in ("", "ceiling"):
    export("shell_ceiling", ceiling(), 62)
