"""The family's living room and hall after fifty years: walls, ceilings, floorboards.

  blender -b --factory-startup -P tools/models/living_shell.py -- [--only living|hall|ceiling|floor] [--look out.jpg]

The ward's recipe (ward_shell.py, kitchen_form.py) with paper instead of paint. From the
inside out: brick in the outer walls, split laths in the others; plaster; newspaper; the
striped paper of whoever lived here before; the family's own roses. True positions in the
game's metres, one mesh for each wall.
One history. Two panes went from the south-east window, and above it the gutter overflowed
through the roof: that corner of the ceiling came down, the paper let go in tongues, the
boards under it went black. In the hall the rain comes from the hole at the far end.
Everywhere else it has only been dry, and the paste gave out.
A corner's colour says what it is (Body.bare): r kind, g torn edge, b a number of its own,
a how far it has lifted; on a floorboard a is how much it is walked.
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
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "living")
KINDS = dict(ceiling=0, paper=1, coat=2, lath=3, dark=4, board=5, plank=6, joist=7, under=8)      # a joist above the floor is brick
H, UP = 3.0, 3.2
ROLL = 0.53
kit.reset()


def hole(g, holes):
    out = np.full(g.x.shape, 9.0, np.float32)
    for x0, y0, x1, y1 in holes:
        out = np.minimum(out, np.maximum(np.maximum(x0 - g.x, g.x - x1), np.maximum(y0 - g.y, g.y - y1)))
    return out


def laid(b, k, place, m, own):
    """Move the block added last to where it is nailed."""
    q, t, mat, flow, _ = b.parts[k]
    b.parts[k] = (place + q @ m.T, t, mat, flow, np.broadcast_to(np.array((0, 0, own, 0)), (len(q), 4)))


def span(seen, x0, x1, y):
    """The stretch of a row that could be seen through the hole, a little beyond its edge."""
    u = np.linspace(x0, x1, 40)
    k = np.nonzero(seen(np.stack([u, np.full(40, y)], 1)))[0]
    return (max(u[k[0]] - 0.05, x0), min(u[k[-1]] + 0.05, x1)) if len(k) else None


def laths(b, at, along, up, x0, x1, y0, y1, rng, seen, whole=0.72):
    m0 = np.stack([np.array(along, float), np.array(up, float), np.cross(along, up)], 1)
    y = y0
    while y < y1:
        tilt = rng.normal(0, 0.012)
        row = span(seen, x0, x1, y)
        y += 0.0385
        if row is None:
            continue
        a0, a1 = row
        cut = a0 + (a1 - a0) * rng.uniform(0.3, 0.7) if rng.random() > whole else None
        for s0, s1 in ([(a0, a1)] if cut is None else [(a0, cut - rng.uniform(0.0, 0.05)), (cut + rng.uniform(0.0, 0.07), a1)]):
            if s1 - s0 < 0.03:
                continue
            m = m0 @ turned(0, rng.normal(0, 0.10) if cut else 0, tilt + (rng.normal(0, 0.05) if cut else 0))
            k = len(b.parts)
            b.block((-(s1 - s0) / 2, -0.0145 - rng.uniform(-0.002, 0.002), -0.0036), ((s1 - s0) / 2, 0.0145, 0.0036), "lath", 0.001, grain=0, wob=0.0016, seed=int(abs(y) * 900) % 97, step=0.24)
            laid(b, k, at(np.array([[(s0 + s1) / 2, y - 0.0385]]), np.array([0.0052]))[0], m, float(rng.random()))


def bricks(b, at, along, up, x0, x1, y0, y1, rng, seen):
    """The outer walls: whole bricks, lime between them raked out by the frost."""
    m0 = np.stack([np.array(along, float), np.array(up, float), np.cross(along, up)], 1)
    row = int(y0 / 0.077)
    y = row * 0.077
    while y < y1:
        x = math.floor(x0 / 0.26) * 0.26 - (0.13 if row % 2 else 0.0)
        while x < x1:
            a, c = max(x + 0.005, x0), min(x + 0.255, x1)
            near_ = np.array([(a, y), (c, y), (a, y + 0.077), (c, y + 0.077), ((a + c) / 2, y + 0.04)])
            if c - a > 0.03 and seen(near_).any():
                k = len(b.parts)
                b.block((-(c - a) / 2, -0.0325, -0.012), ((c - a) / 2, 0.0325, 0.0), "joist", 0.004, grain=0, wob=0.0034, seed=int(x * 90 + row * 13) % 97, step=0.11)
                laid(b, k, at(np.array([[(a + c) / 2, y + 0.0385]]), np.array([0.0065 + rng.uniform(-0.0035, 0.001)]))[0], m0 @ turned(rng.normal(0, 0.012), rng.normal(0, 0.012), rng.normal(0, 0.006)), float(rng.random()))
            x += 0.26
        y += 0.077
        row += 1


def tongue(b, at, u0, u1, y, free, bend, seed, own, twist=0.0, stand=0.011):
    """Paper that let go from the top and came down over itself. Its back is to you."""
    nu, nv = max(6, int((u1 - u0) / 0.045)), max(12, int(free / 0.035))
    rng = np.random.default_rng(seed)
    U, S = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    ragged = 1 - 0.30 * np.clip(fbm(U * 2.6, np.zeros_like(U), 1.0, 3, seed) + 0.25, 0, 1) - 0.05 * np.abs(perlin(U * 23, np.zeros_like(U), seed + 1))
    s = S * free * ragged
    r = bend * (1 + 0.35 * perlin(U * 1.7, np.zeros_like(U) + 0.3, seed + 2))
    turn = np.pi * r                              # how much of it goes into the bend
    a = np.clip(s / turn, 0, 1) * np.pi
    past = np.clip(s - turn, 0, None)
    out = r * (1 - np.cos(a)) + 0.10 * past * np.sin(past * 5 + seed) + 0.02 * past
    yy = y + r * np.sin(a) - past
    curl = 0.10 * np.clip(S - 0.72, 0, 1) ** 1.6                    # the tip rolls again
    out += curl * 0.8
    yy += curl * 0.9 * (0.5 + 0.5 * perlin(U * 3, S, seed + 4))
    side = np.abs(U - 0.5) * 2
    out += 0.018 * side ** 3 * np.sin(a / 2) + 0.006 * perlin(U * 5, S * 6, seed + 3)
    uu = u0 + (u1 - u0) * U + twist * S * free + 0.012 * perlin(S * 4, U * 0.5, seed + 5) * S
    p = np.stack([uu.ravel(), yy.ravel()], 1)
    v = at(p, stand + np.maximum(out, 0).ravel())
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    k = (i * (nv + 1) + j).ravel()
    t = np.vstack([np.stack([k, k + nv + 1, k + nv + 2], 1), np.stack([k, k + nv + 2, k + 1], 1)])
    near = np.maximum(np.clip(1 - np.minimum(U, 1 - U) * (u1 - u0) / 0.02, 0, 1), np.clip(1 - (1 - S) * free / 0.03, 0, 1))
    b.add(v, t, "paper", np.stack([(u0 + (u1 - u0) * U).ravel(), (y + s).ravel()], 1), np.stack([near.ravel() * 0.7, np.clip(a / 1.5, 0, 1).ravel(), np.full(U.size, own), np.zeros(U.size)], 1))


def wall(name, origin, along, length, holes, seed, blown=(), torn=(), kept=(), tongues=(), stone=False, rail=True, loose_=0.5, bare=0.0, step=0.17):
    """`blown`: plaster gone; `torn`: the roses gone and older paper or plaster showing; `kept`: still
    tight. All (u, y, half width, half height) seen from the room. `tongues`: (strip number, height it
    still holds at, how much hangs, how wide the bend)."""
    b = Body(name)
    at = flat(origin, along, (0, 1, 0))
    g = Grid(0.0, 0.0, length, H, 0.004)
    wx, wy = jag(g.x, g.y, seed, 1.0)
    whole = np.minimum(g.inside(0.0) + 0.0005, hole(g, holes))
    rng = np.random.default_rng(seed)

    def ragged(cx, cy, rx, ry, k, rough=0.75):
        r = min(rx, ry)
        return (1 - np.hypot((wx - cx) / rx, (wy - cy) / ry) + rough * fbm(wx + k, wy, 0.55 / r, 4, seed + 70)) * r
    off = np.full(g.x.shape, -1.0, np.float32)
    for cx, cy, rx, ry in blown:
        off = np.maximum(off, ragged(cx, cy, rx, ry, cx * 3))
    swell = 0.0032 * fbm(g.x, g.y, 0.9, 3, seed + 5)
    coat = np.minimum(whole, -off)
    b.sheet(coat, g, at, 0.009, "coat", depth=lambda p: g.read(swell, p) + 0.0012 * perlin(p[:, 0] * 19, p[:, 1] * 19, seed), step=step * 2.2, tol=0.012, small=0.004, ring=0, wob=0.004)
    for cx, cy, rx, ry in blown:
        x0, x1 = max(cx - rx * 1.7, 0.002), min(cx + rx * 1.7, length - 0.002)
        y0, y1 = max(cy - ry * 1.7, 0.02), min(cy + ry * 1.7, H - 0.01)
        for hx0, hy0, hx1, hy1 in holes:           # not across a window
            if hx0 < cx < hx1 and y1 > hy0 > y0:
                y1 = hy0 - 0.03
        v = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        b.add(at(v, np.full(4, 0.0008)), [(0, 1, 2), (0, 2, 3)], "dark", v)
        (bricks if stone else laths)(b, at, along, (0, 1, 0), x0, x1, y0 + (0.0 if stone else 0.02), y1, rng, lambda p: g.read(off, p) > -0.025)
    # The roses. Every roll keeps or loses its hold on its own; a tear runs down it, not across.
    strip = np.floor((g.x + 0.21) / ROLL)
    own = np.mod(strip * 0.37 + seed * 0.013, 1.0).astype(np.float32)
    lane = np.mod(g.x + 0.21, ROLL) - ROLL / 2
    F = 0.075 + 0.085 * fbm(wx * 1.9, wy * 0.72 + strip * 3.1, 1.3, 4, seed + 50) + 0.016 * fbm(wx, wy, 9, 3, seed + 51) - bare
    F = F - 0.075 * (1 - smooth(0.0, 0.40, g.y)) - 0.03 * smooth(2.7, 3.0, g.y)
    for cx, cy, rx, ry in torn:
        F = np.minimum(F, -ragged(cx, cy, rx, ry, cx * 5) + 0.012 * fbm(wx, wy, 12, 3, seed + 52))
    for cx, cy, rx, ry in kept:
        F = np.maximum(F, ragged(cx, cy, rx, ry, cx * 7) + 0.012 * fbm(wx, wy, 12, 3, seed + 53))
    hung = []
    for n, y, free, bend in tongues:
        u0, u1 = max(n * ROLL - 0.21, 0.004), min((n + 1) * ROLL - 0.21, length - 0.004)
        inside = np.minimum(np.minimum(g.x - u0, u1 - g.x) + 0.004, y + free * 0.94 - g.y + 0.03 * fbm(wx, wy, 5, 3, seed + n))
        F = np.minimum(F, -np.minimum(inside, g.y - y - 0.006 * perlin(g.x * 14, g.y * 0, seed + n)))
        hung.append((u0, u1, y, free, bend, n))
    opened = smooth(0.0, 0.25, fbm(g.x * 0.3 + strip, g.y, 1.6, 3, seed + 55) + 0.12)          # seams that have parted
    F = np.minimum(F, np.abs(np.abs(lane) - ROLL / 2) - 0.0062 * opened)
    F = np.minimum(F, coat - 0.004 - 0.010 * smooth(-0.2, 0.6, fbm(wx, wy, 6, 3, seed + 54))).astype(np.float32)
    near = distance(F > 0, g.g, 0.12)
    far = distance(F <= 0, g.g, 0.12)
    # What was there before them: stripes on newspaper on plaster. Only made where it could show.
    show = np.minimum(0.055 - near, coat - 0.003)
    F2 = 0.045 + 0.10 * fbm(wx, wy * 0.8, 1.7, 4, seed + 90) + 0.014 * fbm(wx, wy, 11, 3, seed + 91) - 0.055 * smooth(0.6, 0.05, g.y)
    F1 = F2 + 0.030 + 0.045 * fbm(wx, wy, 2.6, 3, seed + 95)
    for F_, deep, tone in ((F1, 0.0091, 0.75), (F2, 0.0098, 0.25)):
        F_ = np.minimum(F_, show).astype(np.float32)
        rim = distance(F_ > 0, g.g, 0.10)
        b.sheet(F_, g, at, 0.0006, "under", depth=lambda p, rim=rim, deep=deep: deep + g.read(swell, p) + 0.008 * np.clip(g.read(far, p) / 0.03, 0, 1) * (1 - np.clip(g.read(rim, p) / 0.03, 0, 1)) ** 2 * smooth(-0.1, 0.4, fbm(p[:, 0], p[:, 1], 3, 2, seed + 92)),
                step=step * 1.3, tol=0.007, small=0.003, ring=0, own=tone, wob=0.0004)
    soft = smooth(-0.45, 0.35, fbm(g.x, g.y, 1.9, 2, seed + 60)) * (0.35 + loose_)

    def curl(p):
        k = 1 - np.clip(g.read(near, p) / 0.06, 0, 1)
        bubble = 0.006 * np.clip(fbm(p[:, 0] * 1.6, p[:, 1] * 0.8, 2.6, 2, seed + 61) - 0.15, 0, 1)      # blisters where the paste failed
        return 0.0107 + g.read(swell, p) + bubble + (0.0010 + 0.034 * g.read(soft, p)) * k ** 2.2
    b.sheet(F, g, at, 0.0007, "paper", depth=curl, step=step, tol=0.0066, small=0.0035, ring=(0.012, 0.034), own=lambda p: np.mod(np.floor((p[:, 0] + 0.21) / ROLL) * 0.37 + seed * 0.013, 1.0), under=None,
            lift=lambda p: g.read(soft, p) * (1 - np.clip(g.read(near, p) / 0.05, 0, 1)), wob=0.0004)
    for u0, u1, y, free, bend, n in hung:
        tongue(b, at, u0 + 0.004, u1 - 0.004, y, free, bend, seed + n * 7, float(np.mod(n * 0.37 + seed * 0.013, 1.0)), rng.uniform(-0.05, 0.05))
    # Skirting and picture rail: lengths of moulded board, painted once.
    m0 = np.stack([np.array(along, float), np.array((0, 1.0, 0)), np.cross(along, (0, 1, 0))], 1)
    for foot, parts_, gone in ((0.0, (((0, 0.004, 0.0), (0, 0.128, 0.019)), ((0, 0.128, 0.0), (0, 0.142, 0.013)), ((0, 0.142, 0.0), (0, 0.153, 0.008))), 0.10), (2.40, (((0, 0.0, 0.0), (0, 0.012, 0.013)), ((0, 0.012, 0.0), (0, 0.040, 0.021)), ((0, 0.040, 0.0), (0, 0.050, 0.012))), 0.14 if rail else 2.0)):
        x = 0.0
        while x < length - 0.05:
            x1 = min(x + rng.uniform(1.3, 2.7), length)
            s0, s1 = x, x1
            for h in holes:
                if h[1] < foot + 0.05 and h[3] > foot and h[0] - 0.16 < s1 and h[2] + 0.16 > s0:
                    if s0 < h[0] - 0.16:
                        s1 = h[0] - 0.16
                    else:
                        s0 = max(s0, h[2] + 0.16)
            if s1 - s0 > 0.12 and rng.random() > gone:
                lean, slip, tip = rng.uniform(0.0, 0.035), rng.uniform(0.0, 0.010), rng.normal(0, 0.004)
                m = m0 @ turned(lean, 0, tip)
                own_ = float(rng.random())
                for lo, hi in parts_:
                    k = len(b.parts)
                    hx = (s1 - s0) / 2 - 0.002
                    b.block((-hx, lo[1], lo[2]), (hx, hi[1], hi[2]), "board", 0.003, grain=0, wob=0.0014, seed=int(x * 70) % 90, step=0.12)
                    laid(b, k, at(np.array([[(s0 + s1) / 2, foot]]), np.array([0.0105 + slip]))[0], m, own_)
            x = x1 + 0.002
    return b


S, N_ = 13.9, 8.1
W, E = 9.1, 15.9


def living():
    return [
        # West: the sofa and the dresser stand here. Dry; two rolls have come away at the top.
        wall("l_west", (W, UP, S), (0, 0, -1), 5.8, [], 411, blown=[(5.35, 2.55, 0.20, 0.24)], torn=[(5.3, 2.35, 0.34, 0.75), (0.35, 0.9, 0.24, 0.5), (3.4, 2.75, 0.5, 0.14)],
             kept=[(3.6, 1.7, 1.0, 0.55), (1.6, 1.4, 0.6, 0.8)], tongues=[(9, 2.02, 0.52, 0.075), (1, 2.18, 0.34, 0.06)], loose_=0.35),
        # South: from the wet corner (left, by the broken window) to the dry one.
        wall("l_south", (E, UP, S), (-1, 0, 0), 6.8, [(0.80, 0.60, 2.30, 2.30), (3.80, -1, 4.57, 2.30), (4.53, 0.75, 5.30, 2.30)], 431, stone=True,
             blown=[(0.36, 2.35, 0.34, 0.62), (1.45, 0.30, 0.62, 0.22), (2.62, 2.72, 0.42, 0.20), (0.30, 0.50, 0.22, 0.34)],
             torn=[(0.40, 1.7, 0.5, 1.5), (1.5, 0.32, 1.1, 0.36), (2.75, 2.35, 0.55, 0.85), (6.5, 2.5, 0.3, 0.4), (4.5, 0.22, 0.6, 0.18)],
             kept=[(3.12, 1.35, 0.34, 0.75), (5.9, 1.3, 0.35, 0.7)], tongues=[(5, 1.62, 1.0, 0.085), (11, 2.10, 0.42, 0.06)], loose_=0.7, bare=0.02),
        # East: the kitchen corner, steam and grease; the window; the fridge.
        wall("l_east", (E, UP, N_), (0, 0, 1), 5.8, [(2.05, 0.60, 3.55, 2.30)], 457, stone=True,
             blown=[(5.38, 2.40, 0.40, 0.58), (4.35, 2.78, 0.5, 0.16), (2.85, 0.33, 0.36, 0.16)],
             torn=[(5.3, 2.0, 0.65, 1.1), (4.4, 2.5, 0.75, 0.5), (2.9, 0.35, 0.7, 0.3), (0.6, 1.15, 0.7, 0.35)], kept=[(1.55, 1.7, 0.35, 0.6), (3.95, 1.1, 0.25, 0.6)],
             tongues=[(8, 1.78, 0.86, 0.09), (7, 2.06, 0.55, 0.07)], loose_=0.75, bare=0.02),
        # North: the door, and what the stove did.
        wall("l_north", (W, UP, N_), (1, 0, 0), 6.8, [(1.9, -1, 3.0, 2.1)], 479, blown=[(5.05, 2.30, 0.24, 0.30)], torn=[(5.1, 2.1, 0.6, 0.6), (0.8, 2.6, 0.5, 0.25), (3.6, 0.35, 0.4, 0.25)],
             kept=[(0.9, 1.3, 0.6, 0.7), (3.9, 1.5, 0.5, 0.6)], tongues=[(8, 2.02, 0.48, 0.07)], loose_=0.4),
    ]


def hall():
    return [
        wall("h_south", (E, UP, 7.9), (-1, 0, 0), 5.6, [(3.8, -1, 4.9, 2.1)], 503, blown=[(1.15, 2.05, 0.55, 0.70), (0.35, 0.75, 0.30, 0.45)], torn=[(1.0, 1.6, 1.1, 1.3), (2.3, 2.7, 0.5, 0.22), (5.3, 2.45, 0.24, 0.35)],
             kept=[(3.1, 1.3, 0.42, 0.8)], tongues=[(4, 1.95, 0.72, 0.08)], loose_=0.6, bare=0.01),
        wall("h_north", (10.3, UP, 4.7), (1, 0, 0), 5.6, [(1.2, -1, 2.3, 2.1)], 521, blown=[(4.55, 1.9, 0.55, 0.75), (5.3, 0.6, 0.3, 0.45)], torn=[(4.6, 1.5, 1.0, 1.3), (3.2, 2.65, 0.6, 0.25)],
             kept=[(0.6, 1.4, 0.4, 0.7), (2.95, 1.3, 0.35, 0.6)], tongues=[(6, 1.88, 0.80, 0.085), (0, 2.2, 0.3, 0.05)], loose_=0.6, bare=0.01),
        wall("h_west", (10.3, UP, 7.9), (0, 0, -1), 3.2, [(0.6, -1, 1.7, 2.1)], 541, torn=[(2.6, 2.5, 0.5, 0.3), (2.9, 0.4, 0.3, 0.3)], kept=[(2.3, 1.3, 0.4, 0.6)], loose_=0.35),
        wall("h_east", (E, UP, 4.7), (0, 0, 1), 3.2, [], 557, stone=True, blown=[(1.7, 2.2, 0.85, 0.60), (0.4, 1.1, 0.3, 0.5), (2.8, 0.7, 0.3, 0.5)], torn=[(1.6, 1.6, 1.5, 1.4)], loose_=0.8, bare=0.03),
    ]


def lid(name, x0, x1, z0, z1, gone, soaked, seed, scars=(), lamp=None):
    """A ceiling: distemper on plaster on laths. `gone(X, Z)` below 0 is where it came down."""
    b = Body(name)
    at = flat((x0, UP + H, z0), (1, 0, 0), (0, 0, 1))
    g = Grid(0.0, 0.0, x1 - x0, z1 - z0, 0.0055)
    X, Z = g.x + x0, g.y + z0
    wx, wy = jag(g.x, g.y, seed, 0.6, 1.4)
    lost = gone(wx + x0, wy + z0) + 0.05 * fbm(wx, wy, 1.8, 3, seed + 1) + 0.02 * fbm(wx, wy, 7, 3, seed + 2)
    for sx, sz, rx, rz in scars:
        lost = np.minimum(lost, (np.hypot((wx + x0 - sx) / rx, (wy + z0 - sz) / rz) - 1) * min(rx, rz) + 0.05 * fbm(wx, wy, 2.6, 3, seed + 3))
    whole = g.inside(0.0) - 0.002
    wet = soaked(X, Z)
    sag = 0.045 * np.exp(-np.clip(lost, 0, 1) / 0.20) * smooth(-0.3, 0.4, fbm(g.x, g.y, 0.9, 2, seed + 4)) + 0.006 * fbm(g.x, g.y, 0.6, 2, seed + 5)      # it bellies before it falls
    b.sheet(np.minimum(whole, lost), g, at, 0.013, "coat", depth=lambda p: 0.0065 + g.read(sag, p) + 0.0012 * perlin(p[:, 0] * 17, p[:, 1] * 17, 5), step=0.28, tol=0.010, small=0.004, ring=0, wob=0.005)
    rng = np.random.default_rng(seed)
    lost32 = lost.astype(np.float32)
    n = 48
    gx, gz = np.meshgrid(np.linspace(0, x1 - x0, n), np.linspace(0, z1 - z0, n), indexing="ij")
    open_ = g.read(lost.astype(np.float32), np.stack([gx.ravel(), gz.ravel()], 1)).reshape(n, n) < 0.02
    # Behind every hole, laths; but only behind the holes.
    for cx0 in np.arange(0.0, x1 - x0, 0.7):
        for cz0 in np.arange(0.0, z1 - z0, 0.7):
            cx1, cz1 = min(cx0 + 0.7, x1 - x0 - 0.003), min(cz0 + 0.7, z1 - z0 - 0.003)
            if open_[(gx >= cx0) & (gx <= cx1) & (gz >= cz0) & (gz <= cz1)].any():
                v = np.array([(cx0, cz0), (cx1, cz0), (cx1, cz1), (cx0, cz1)])
                b.add(at(v, np.full(4, 0.0005)), [(0, 1, 2), (0, 2, 3)], "dark", v)
                laths(b, at, (1, 0, 0), (0, 0, 1), cx0 + 0.003, cx1, cz0 + 0.02, cz1, rng, lambda p: g.read(lost32, p) < 0.03, 0.70)
    cx, cz, own, crack = cells(wx, wy, 0.46, seed + 9)
    F = 0.150 + 0.17 * fbm(wx, wy, 0.95, 4, seed + 60) + 0.010 * fbm(wx, wy, 7, 3, seed + 61) - 0.18 * wet
    F = np.minimum(np.minimum(np.minimum(F, whole), np.minimum(whole, lost) - 0.012), crack - 0.0035 - 0.011 * smooth(0.45, 1.0, own) * smooth(-0.3, 0.5, fbm(wx, wy, 3, 3, seed + 63)))
    F = np.where(own > 0.94, -1.0, F).astype(np.float32)
    near = distance(F > 0, g.g, 0.20)
    way = own * 47.0
    free = smooth(0.66, 0.70, own) * (0.35 + 0.65 * wet)
    out_ = np.clip((wx - cx) * np.cos(way) + (wy - cz) * np.sin(way) + 0.13, 0, 0.5)
    hang = np.clip(out_ * 0.010 * (1 - free) + free * (0.10 + 1.3 * np.mod(own * 13.7, 1.0)) * out_ ** 1.7, 0, 0.17).astype(np.float32)
    soft = smooth(0.2, 0.8, fbm(g.x, g.y, 2.6, 2, seed + 64))

    def droop(p):
        k = 1 - np.clip(g.read(near, p) / 0.13, 0, 1)
        return 0.0200 + g.read(sag, p) + g.read(hang, p) + (0.0030 + 0.016 * g.read(soft, p)) * k ** 2.0
    b.sheet(F, g, at, 0.003, "ceiling", depth=droop, step=0.18, tol=0.0115, small=0.016, ring=(0.026,), own=lambda p: g.read(own, p), under="coat",
            lift=lambda p: np.clip((droop(p) - 0.022) / 0.08, 0, 1), wob=0.0008)
    if lamp:        # a plaster rose over the lamp, two petals short
        prof = [(0.02, 0.030), (0.06, 0.034), (0.10, 0.030), (0.13, 0.034), (0.17, 0.026), (0.20, 0.028), (0.225, 0.010), (0.23, 0.0)]
        rings = []
        for r, d in prof:
            t = np.arange(48) * math.tau / 48
            q = r * (1 + 0.05 * np.abs(np.cos(t * 6)) * (r > 0.12))
            dd = d * (1 + 0.25 * np.abs(np.cos(t * 6)) * (r > 0.05)) - 0.016 * np.exp(-((np.mod(t - 2.0 + np.pi, 2 * np.pi) - np.pi) / 0.4) ** 2) * (r > 0.12)
            rings.append(at(np.stack([lamp[0] - x0 + np.cos(t) * q, lamp[1] - z0 + np.sin(t) * q], 1), 0.017 + np.maximum(dd, -0.004)))
        b.loft(rings, "ceiling", mask=(0.1, 0, 0.4, 0), flip=False)
    # The cornice: a run plaster cove, gone where the ceiling took it along.
    prof = [(0.0, 0.092), (0.010, 0.092), (0.013, 0.078), (0.020, 0.074), (0.030, 0.050), (0.050, 0.030), (0.074, 0.020), (0.080, 0.013), (0.094, 0.011), (0.094, 0.0)]
    for (ax, az), (bx, bz), (nx, nz) in (((x0, z1), (x1, z1), (0, -1)), ((x1, z0), (x0, z0), (0, 1)), ((x0, z0), (x0, z1), (1, 0)), ((x1, z1), (x1, z0), (-1, 0))):
        ln = math.hypot(bx - ax, bz - az)
        k = int(ln / 0.11)
        run = []

        def flush(run=run):
            if len(run) > 3:
                b.loft(np.array(run), "ceiling", closed=False, mask=(0.12, 0, 0.55, 0), flip=False)
                for end in (0, -1):          # broken through, chalk inside
                    c = np.array(run[end])
                    m = c.mean(0)
                    t = [(len(c), i, i + 1) for i in range(len(c) - 1)]
                    b.add(np.vstack([c, m]), t if end == 0 else [q[::-1] for q in t], "coat", None, (0.5, 0, 0.5, 1))
            run.clear()
        for i in range(k + 1):
            f = i / k
            px, pz = ax + (bx - ax) * f, az + (bz - az) * f
            there = float(gone(np.array([px + nx * 0.12]), np.array([pz + nz * 0.12]))[0]) + 0.07 * float(fbm(np.array([px * 1.3]), np.array([pz * 1.3]), 2.0, 3, seed + 80)[0])
            if there < 0.10 or float(perlin(np.array([px * 0.9 + 5]), np.array([pz * 0.9]), seed + 81)[0]) > 0.62:
                flush()
                continue
            dip = 0.004 * float(perlin(np.array([px * 2]), np.array([pz * 2]), seed + 82)[0])
            run.append([(px + nx * (o + 0.009), UP + H - 0.0165 - d + 0.0165 * (d < 0.001) + dip * (d > 0.02), pz + nz * (o + 0.009)) for o, d in prof])
        flush()
    return b


def ceilings():
    fallen = lambda X, Z: (np.hypot((X - 16.15) / 1.95, (Z - 14.15) / 1.70) - 1) * 0.9
    wet = lambda X, Z: np.clip(1.25 - 1.0 * np.hypot((X - 15.6) / 2.5, (Z - 13.6) / 2.3), 0, 1)
    hole_ = lambda X, Z: (np.hypot((X - 14.6) / 1.35, (Z - 6.5) / 1.20) - 1) * 0.8
    damp = lambda X, Z: np.clip(1.3 - np.hypot((X - 14.5) / 2.2, (Z - 6.5) / 2.0), 0, 1)
    return [lid("l_lid", W, E, N_, S, fallen, wet, 605, scars=[(10.1, 9.0, 0.30, 0.22), (12.2, 13.35, 0.26, 0.2)], lamp=(14.52, 11.62)), lid("h_lid", 10.3, E, 4.7, 7.9, hole_, damp, 633, scars=[(11.1, 5.4, 0.22, 0.3)])]


# ---------------------------------------------------------------- the floor

PITCH, GAP, THICK, BAY = 0.128, 0.0035, 0.021, 0.44
# Bare feet. In by the front door, in by the living room door, round the table to the low chair, and back.
TRAIL = [[(10.3, 6.75), (11.3, 6.8), (11.6, 7.5), (11.55, 8.6), (11.8, 9.6), (12.25, 10.4), (12.05, 12.6), (11.75, 13.5)], [(11.8, 9.6), (12.9, 10.4), (13.75, 11.2)], [(11.4, 6.6), (12.05, 5.7), (12.05, 4.7)]]


def off_trail(x, z):
    best = np.full(np.shape(x), 9.0)
    for way in TRAIL:
        for (ax, az), (bx, bz) in zip(way, way[1:]):
            dx, dz = bx - ax, bz - az
            t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
            best = np.minimum(best, np.hypot(x - ax - dx * t, z - az - dz * t))
    return best


def eaten(x, z):
    """Above 0 the wood has rotted right through."""
    a = 0.10 - np.hypot((x - 14.30) / 1.05, (z - 13.72) / 0.52) * 0.26
    c = 0.12 - np.hypot((x - 15.0) / 1.2, (z - 6.3) / 0.9) * 0.24
    return np.maximum(a, c)


def boards(name, x0, x1, z0, z1, seed, along_x):
    """`along_x`: the hall's boards run down it, the living room's run to the windows."""
    b = Body(name)
    rng = np.random.default_rng(seed)
    at = flat((0, UP - THICK, 0), (1, 0, 0), (0, 0, -1)) if not along_x else flat((0, UP - THICK, 0), (0, 0, 1), (1, 0, 0))
    lo, hi, a0, a1 = (x0, x1, z0, z1) if not along_x else (z0, z1, x0, x1)
    where = (lambda u, v: (u, -v)) if not along_x else (lambda u, v: (v, u))
    sign = -1 if not along_x else 1
    for i in range(int(math.ceil((hi - lo) / PITCH))):
        u0, u1 = lo + i * PITCH + GAP * 0.5, min(lo + (i + 1) * PITCH - GAP * 0.5, hi)
        if u1 - u0 < 0.02:
            continue
        q = a0 - rng.uniform(0.0, 2.0)
        while q < a1:
            q1 = a0 + round((q + rng.uniform(1.7, 3.6) - a0) / BAY) * BAY
            s, e = max(q, a0), min(q1, a1)
            q = q1
            if e - s < 0.05:
                continue
            v0, v1 = (-e, -s) if sign < 0 else (s, e)
            g = Grid(u0, v0 + 0.0012, u1, v1 - 0.0012, 0.004)
            X, Z = where(g.x, g.y)
            run = g.y
            k_ = int(rng.integers(1, 900))
            split = fbm(g.x * 9.0, run * 0.9, 1.0, 4, 40 + i * 3) * 0.10 + fbm(g.x * 26.0, run * 2.2, 1.0, 3, 60 + i * 5) * 0.05
            hurt = eaten(X, Z)
            rot = hurt + split
            F = np.minimum(g.inside(0.0015) - 0.0010 - 0.0022 * np.maximum(fbm(g.x * 3.0, run, 6.0, 3, k_), 0), -rot * 0.5)
            soft = smooth(-0.22, 0.0, hurt + split * 0.6)
            mid, qm = (u0 + u1) / 2, (v0 + v1) / 2
            mX, mZ = where(np.array([mid]), np.array([qm]))
            bad = float(eaten(mX, mZ)[0]) > -0.14
            settle = rng.uniform(-0.0032, 0.0008) - (0.010 * rng.random() if bad else 0.0)
            cup, tip = rng.uniform(-0.2, 1.0) * (0.0075 if bad else 0.0026), rng.normal(0, 0.0016)
            free = rng.random() < (0.35 if bad else 0.07)

            def top(p, settle=settle, cup=cup, tip=tip, mid=mid, soft=soft, g=g, v0=v0, free=free, k_=k_):
                u = (p[:, 0] - mid) / (PITCH / 2)
                k = g.read(soft, p)
                X_, Z_ = where(p[:, 0], p[:, 1])
                spring = 0.012 * smooth(0.35, 0.0, p[:, 1] - v0) if free else 0.0
                walked = np.exp(-(off_trail(X_, Z_) / 0.27) ** 2)
                return settle + cup * u * u * (1 - walked) + tip * u - 0.0010 * walked - 0.020 * k ** 2 + spring + 0.0009 * perlin(p[:, 0] * 9, p[:, 1] * 3, k_) - 0.004 * k * np.abs(perlin(p[:, 0] * 60, p[:, 1] * 6, k_ + 3))

            def walked_(p):
                X_, Z_ = where(p[:, 0], p[:, 1])
                return np.exp(-(off_trail(X_, Z_) / 0.26) ** 2) * (0.75 + 0.35 * perlin(p[:, 0] * 5, p[:, 1] * 1.7, 9))
            b.sheet(F, g, at, THICK, "plank", edge="plank", depth=top, step=(0.06, 0.24), tol=0.0034, small=4e-4, ring=0.0, own=float(rng.random()), under=None, lift=walked_, wob=0.0018, fine=0.12 if bad else 0.0)
    q = a0 + 0.02
    while q < a1:
        wet_ = 0.0
        lo_, hi_ = (np.array((lo, UP - THICK - 0.185, q - 0.024)), np.array((hi, UP - THICK - 0.003, q + 0.024)))
        if along_x:
            lo_, hi_ = lo_[[2, 1, 0]], hi_[[2, 1, 0]]
        b.block(tuple(lo_), tuple(hi_), "joist", 0.004, grain=2 if along_x else 0, wob=0.006, seed=int(q * 50) % 90, step=0.40, mask=(0, 0, float(rng.random()), 0))
        q += BAY
    v = np.array([(x0, -z1), (x1, -z1), (x1, -z0), (x0, -z0)])
    b.add(flat((0, UP - THICK - 0.10, 0), (1, 0, 0), (0, 0, -1))(v, np.zeros(4)), [(0, 1, 2), (0, 2, 3)], "dark", v)
    return b


def parquet(name, x0, x1, z0, z1, seed, along=0.42, wide=0.070):
    """Herringbone, six to one, laid at half a right angle to the walls: every block its own piece of oak.
    Where the rain came in the glue let go: they swelled, tipped up against each other, or are gone."""
    b = Body(name)
    rng = np.random.default_rng(seed)
    n = int(round(along / wide))
    c = math.cos(math.pi / 4) * wide
    mid = np.array(((x0 + x1) / 2, (z0 + z1) / 2))
    def clip(poly, axis, side, value):
        out = []
        for a, q in zip(poly, poly[1:] + poly[:1]):
            da, dq = side * (a[axis] - value), side * (q[axis] - value)
            if da >= 0:
                out.append(a)
            if da * dq < 0:
                t = da / (da - dq)
                out.append(tuple(a[i] + (q[i] - a[i]) * t for i in range(4)))
        return out
    reach = 78
    for k in range(-reach, reach):
        for m in range(-9, 10):
            for lying in (0, 1):
                ox, oy = (k + 2 * n * m, k) if not lying else (k + n + 2 * n * m, k - n + 1)
                w, h = (n, 1) if not lying else (1, n)
                gap = 0.006
                corners = [(ox + gap, oy + gap), (ox + w - gap, oy + gap), (ox + w - gap, oy + h - gap), (ox + gap, oy + h - gap)]
                pts = [(mid[0] + (p - q) * c, mid[1] + (p + q) * c) for p, q in corners]
                if max(p[0] for p in pts) < x0 or min(p[0] for p in pts) > x1 or max(p[1] for p in pts) < z0 or min(p[1] for p in pts) > z1:
                    continue
                flow = [((q - oy) * wide, (p - ox) * wide) if not lying else ((p - ox) * wide, (q - oy) * wide) for p, q in corners]
                poly = [(*p, *f) for p, f in zip(pts, flow)]
                for axis, side, value in ((0, 1, x0), (0, -1, x1), (1, 1, z0), (1, -1, z1)):
                    poly = clip(poly, axis, side, value) if poly else poly
                if len(poly) < 3:
                    continue
                q = np.array(poly)
                cx, cz = q[:, 0].mean(), q[:, 1].mean()
                hurt = float(eaten(np.array([cx]), np.array([cz]))[0]) + 0.05 * rng.normal()
                if hurt > -0.02 or rng.random() < 0.004:
                    continue
                bad = float(smooth(-0.30, -0.02, hurt))
                off = float(off_trail(np.array([cx]), np.array([cz]))[0])
                walked = math.exp(-(off / 0.34) ** 2)
                up = rng.normal(0, 0.0005) - 0.0007 * walked + bad * rng.uniform(0.0, 0.016)
                lean = rng.normal(0, 0.0035 + 0.075 * bad, 2) * (1 - 0.7 * walked)
                if bad > 0.25 and rng.random() < 0.16:      # it came right out and lies on its neighbours
                    a = rng.uniform(0, 6.3)
                    co, si = math.cos(a), math.sin(a)
                    dx, dz = q[:, 0] - cx, q[:, 1] - cz
                    q[:, 0], q[:, 1] = cx + dx * co - dz * si + rng.normal(0, 0.05), cz + dx * si + dz * co + rng.normal(0, 0.05)
                    up += 0.013
                y = UP + up + (q[:, 0] - cx) * lean[0] + (q[:, 1] - cz) * lean[1]
                # A top, its worn edge, and the four sides as far down as one can look.
                inner = q[:, :2] + (np.array((cx, cz)) - q[:, :2]) * (0.0011 / np.maximum(np.linalg.norm(q[:, :2] - (cx, cz), axis=1), 0.01))[:, None] * 1.6
                N = len(q)
                v = np.vstack([np.stack([inner[:, 0], y, inner[:, 1]], 1), np.stack([q[:, 0], y - 0.0011, q[:, 1]], 1), np.stack([q[:, 0], y - 0.013, q[:, 1]], 1)])
                area = sum(q[i, 0] * q[(i + 1) % N, 1] - q[(i + 1) % N, 0] * q[i, 1] for i in range(N))
                t = [(0, i + 1, i) if area > 0 else (0, i, i + 1) for i in range(1, N - 1)]
                for r0 in (0, N):
                    for i in range(N):
                        j = (i + 1) % N
                        quad = [(r0 + i, r0 + j, r0 + N + j), (r0 + i, r0 + N + j, r0 + N + i)]
                        t += quad if area > 0 else [p[::-1] for p in quad]
                own = float(rng.random())
                fl = np.vstack([q[:, 2:]] * 3)
                mask = np.zeros((len(v), 4))
                mask[:, 2], mask[:, 3] = own, walked * 0.9
                mask[N:, 0] = 0.5
                b.add(v, t, "plank", fl, mask)
    v = np.array([(x0, -z1), (x1, -z1), (x1, -z0), (x0, -z0)])
    b.add(flat((0, UP - 0.0125, 0), (1, 0, 0), (0, 0, -1))(v, np.zeros(4)), [(0, 1, 2), (0, 2, 3)], "dark", v)
    return b


def fallen():
    """What came off the ceiling lies where it fell: plates of plaster, face up or face down, and laths."""
    b = Body("l_fallen")
    rng = np.random.default_rng(717)
    for i in range(46):
        near = rng.random() ** 0.7
        x, z = 15.05 - 1.25 * near * rng.random() - 0.1, 13.72 - 1.55 * near * rng.random()
        if x > 15.02 and z > 12.8:
            continue                       # the fridge was in the way
        r = rng.uniform(0.03, 0.15) * (1.2 - 0.5 * near)
        g = Grid(-r * 1.3, -r * 1.3, r * 1.3, r * 1.3, 0.004)
        F = (r - np.hypot(g.x, g.y * rng.uniform(1.0, 1.7))) + r * 0.55 * fbm(g.x, g.y, 0.8 / r, 3, i * 7)
        s = Body("s")
        s.sheet(F.astype(np.float32), g, flat((0, 0, 0), (1, 0, 0), (0, 0, -1)), rng.uniform(0.009, 0.014), "ceiling" if i % 3 else "coat", edge="coat", under="coat", step=0.07, tol=0.004, small=2e-4, ring=0.0, own=float(rng.random()), wob=0.003)
        m = turned(rng.normal(0, 0.12), rng.uniform(0, 6.3), rng.normal(0, 0.12))
        for q, t, mat, flow, mask in s.parts:
            q = q @ m.T
            b.parts.append((np.array((x, UP + 0.003 + max(-q[:, 1].min(), 0) * 0.7 + 0.016 * (rng.random() < 0.3), z)) + q, t, mat, flow, mask))
    for i in range(15):
        ln = rng.uniform(0.12, 0.62)
        x, z = rng.uniform(13.7, 15.0), rng.uniform(12.35, 13.7)
        m = turned(rng.normal(0, 0.04), rng.normal(0.2, 0.9), rng.normal(0, 0.06))
        k = len(b.parts)
        b.block((-ln / 2, -0.0036, -0.0145), (ln / 2, 0.0036, 0.0145), "lath", 0.001, grain=0, wob=0.0018, seed=i * 5, step=0.1)
        laid(b, k, np.array((x, UP + rng.uniform(0.008, 0.03), z)), m, float(rng.random()))
    return b


def scroll(b, x, z, way, wide, ln, r, seed, face=True):
    """A length of paper that came off the wall altogether and rolled itself up again at one end."""
    at = flat((x, UP + 0.003, z), (math.cos(way), 0, math.sin(way)), (math.sin(way), 0, -math.cos(way)))
    nu, nv = 9, 54
    U, S = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    s = S * ln * (1 - 0.16 * np.clip(fbm(U * 2.2, np.zeros_like(U), 1.0, 3, seed) + 0.3, 0, 1))
    lies = ln * (0.30 + 0.12 * U)               # rolled a little tighter on one side
    a = np.clip(s - lies, 0, None) / r
    rr = r * (1 - 0.055 * a)
    along = np.where(s < lies, s, lies + rr * np.sin(a))
    up = np.where(s < lies, 0.010 * np.clip(perlin(U * 2.6, S * 5, seed), 0, 1) + 0.030 * smooth(0.10, 0.0, S) * U, r - rr * np.cos(a)) + 0.004 * perlin(U * 5, S * 9, seed + 1) ** 2
    v = at(np.stack([((U - 0.5) * wide + 0.02 * perlin(S * 3, U * 0.4, seed + 2)).ravel(), along.ravel()], 1), up.ravel())
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    k = (i * (nv + 1) + j).ravel()
    t = np.vstack([np.stack([k, k + nv + 1, k + nv + 2], 1), np.stack([k, k + nv + 2, k + 1], 1)])
    near = np.maximum(np.clip(1 - np.minimum(U, 1 - U) * wide / 0.03, 0, 1), np.clip(1 - np.minimum(S, 1 - S) * ln / 0.04, 0, 1))
    b.add(v, t if face else t[:, ::-1], "paper", np.stack([(U * wide).ravel(), (s + seed * 0.37).ravel()], 1), np.stack([near.ravel() * 0.8, np.zeros(U.size), np.full(U.size, (seed % 10) / 10), np.zeros(U.size)], 1))


def scrolls():
    a, b = Body("l_scrolls"), Body("h_scrolls")
    scroll(a, 12.15, 12.95, 0.35, 0.53, 1.25, 0.055, 31)
    scroll(a, 10.02, 13.42, 1.32, 0.34, 0.74, 0.040, 47, False)
    scroll(a, 9.62, 8.62, -0.5, 0.50, 0.95, 0.050, 53, False)
    scroll(a, 15.25, 11.95, 2.2, 0.30, 0.62, 0.036, 29)
    scroll(b, 13.25, 5.12, 1.75, 0.53, 1.15, 0.052, 67, False)
    scroll(b, 10.72, 5.02, 0.4, 0.36, 0.70, 0.042, 71)
    return [a, b]


def floors():
    return [boards("h_boards", 10.3, E, 4.7 - 0.1, 7.9 + 0.1, 829, True), fallen()] + scrolls()


def ship(name, bodies, angle=35, keep=1.0):
    obs = [b.bare(KINDS, angle) for b in bodies]
    if keep < 1.0:      # fewer cuts where nothing bends
        for ob in obs:
            # Not where the paper is torn: a long triangle would carry the brown of its edge across a whole length.
            me = ob.data
            g = np.zeros(len(me.color_attributes[0].data) * 4, np.float32)
            me.color_attributes[0].data.foreach_get("color", g)
            g = g.reshape(-1, 4)[:, 1]
            if me.color_attributes[0].domain == 'CORNER':
                on = np.zeros(len(me.loops), np.int32)
                me.loops.foreach_get("vertex_index", on)
                top = np.zeros(len(me.vertices), np.float32)
                np.maximum.at(top, on, g)
                g = top
            tri = np.zeros(len(me.polygons) * 3, np.int32)
            me.polygons.foreach_get("vertices", tri)
            tri = tri.reshape(-1, 3)
            held = g > 0.02
            for _ in range(1):          # and the ring round it, where the brown has just ended
                held[np.unique(tri[held[tri].any(1)])] = True
            free = ob.vertex_groups.new(name="free")
            free.add([int(i) for i in np.nonzero(~held)[0]], 1.0, 'REPLACE')
            m = ob.modifiers.new("fewer", "DECIMATE")
            m.vertex_group = "free"
            m.ratio = keep
            bpy.context.view_layer.objects.active = ob
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
                bpy.ops.object.modifier_apply(modifier=m.name)
    for ob in obs:
        # The brown of a torn edge is a finger wide. Where the cuts are far apart it would run a metre into the
        # paper as a pointed dark triangle, so the bigger a triangle, the less of it it is given.
        me = ob.data
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        tri = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", tri)
        if me.color_attributes[0].domain != 'CORNER' or len(tri) != len(me.polygons) * 3:
            continue
        w = co.reshape(-1, 3)[tri].reshape(-1, 3, 3)
        far = np.linalg.norm(w - np.roll(w, 1, 1), axis=2).max(1)
        c = np.zeros(len(tri) * 4, np.float32)
        me.color_attributes[0].data.foreach_get("color", c)
        c = c.reshape(-1, 3, 4)
        paper = (np.abs(c[:, :, 0] * 8 - 1) < 0.3).all(1) | (np.abs(c[:, :, 0] * 8 - 8) < 0.3).all(1)
        c[:, :, 1] *= np.where(paper, np.clip(1.35 - far / 0.11, 0.0, 1.0), 1.0)[:, None]
        me.color_attributes[0].data.foreach_set("color", c.ravel())
    kit.pick(obs)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
    for o in obs:
        print("%-10s %6d tris" % (o.name, len(o.data.polygons)))
    print("total", sum(len(o.data.polygons) for o in obs), "tris", name, flush=True)


for name, make, angle, keep in (("living", living, 35, 0.6), ("hall", hall, 35, 0.6), ("ceiling", ceilings, 62, 0.42), ("floor", floors, 40, 0.32), ("parquet", lambda: [parquet("l_parquet", W, E, N_ - 0.06, S, 808)], 30, 1.0)):
    if ONLY in ("", name):
        ship("shell_" + name, make(), angle, keep)
