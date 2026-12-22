"""The bedroom of the flat: walls under four papers, a ceiling half down in one corner, floorboards.

  blender -b --factory-startup -P tools/models/bed_shell.py -- [--only walls|ceiling|floor|heap] [--look DIR]

The ward's recipe (ward_shell.py, kitchen_form.py) for a room somebody loved: plaster on
laths, and over it every paper it was ever given, each a real sheet with an edge.
One history. The flat roof leaks at its north-east corner. The ceiling there got heavy and
came down, laths and all, and lies where it fell; what still comes in runs down both walls
beside it. The window wept every winter and rotted what was under it. In the dry south and
west the paste only grew old: seams open, and the sheets let go under the ceiling by their
own weight. The small bed stands in the driest corner.
A corner's colour says what it is (Body.bare): r kind, g torn edge, b its own number (for
paper: a quarter for each layer, oldest first), a how far lifted.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
LOOK = ARGS[ARGS.index("--look") + 1] if "--look" in ARGS else ""
sys.argv = [sys.argv[0], "--", "--only", "nothing"]      # the ward's script builds when it is read, unless told otherwise

import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import ward_shell as ward                                          # noqa: E402
from kitchen_form import Body, Grid, cells, distance, fbm, flat, jag, perlin, smooth, turned   # noqa: E402

ward.OUT = OUT = os.path.join(ward.kit.ROOT, "assets", "models", "own", "bedroom")
H, UP = ward.H, ward.UP
WEST, EAST, NORTH, SOUTH = 10.1, 15.9, -0.8, 4.5
ward.WEST, ward.EAST, ward.TRAIL = WEST, EAST, [(12.05, 4.6), (12.2, 3.7), (12.75, 2.9), (13.3, 2.1), (13.6, 1.2), (13.2, 0.3)]
KINDS = dict(ceiling=0, paper=1, coat=2, lath=3, dark=4, board=5, plank=6, joist=7)
ROLL = 0.53
LEAK = (15.9, -0.8)
SHEET = 0.0013          # a paper, a little thicker than paper, so that its edge can be seen


def fallen(x, z):
    """Above 0 the ceiling is gone (metres, roughly)."""
    d = np.hypot((np.asarray(x) - LEAK[0]) / 1.75, (np.asarray(z) - LEAK[1]) / 1.30)
    return (1.0 - d) * 0.9


def sheet_wall(name, origin, along, length, holes, seed, blown=(), wet=None, tears=(), bald=(), dry=0.0):
    """`wet(u, v)`: 0..1, where water has been. `tears`: (kind, u of a seam, height it still holds at,
    width, share of it that hangs). `bald`: paper gone down to the plaster, (u, v, half width, half height)."""
    b = Body(name)
    at = flat(origin, along, (0, 1, 0))
    g = Grid(0.0, 0.0, length, H, 0.004)
    wx, wy = jag(g.x, g.y, seed, 1.0)
    whole = np.minimum(g.inside(0.0) + 0.0005, ward.hole(g, holes))
    soak = np.clip(wet(g.x, g.y) if wet else np.zeros(g.x.shape), 0, 1).astype(np.float32)

    def ragged(cx, cy, rx, ry, k, rough=0.75):
        r = min(rx, ry)
        return (1 - np.hypot((wx - cx) / rx, (wy - cy) / ry) + rough * fbm(wx + k, wy, 0.55 / r, 4, seed + 70)) * r
    off = np.full(g.x.shape, -1.0, np.float32)
    for cx, cy, rx, ry in blown:
        off = np.maximum(off, ragged(cx, cy, rx, ry, cx * 3))
    swell = 0.0030 * fbm(g.x, g.y, 0.9, 3, seed + 5)
    coat = np.minimum(whole, -off)
    b.sheet(coat, g, at, 0.0110, "coat", depth=lambda p: np.maximum(g.read(swell, p), -0.0012) + 0.0008 * perlin(p[:, 0] * 19, p[:, 1] * 19, seed), step=0.42, tol=0.012, small=0.004, ring=0, wob=0.004)
    rng = np.random.default_rng(seed)
    for cx, cy, rx, ry in blown:
        x0, x1 = max(cx - rx * 1.7, 0.002), min(cx + rx * 1.7, length - 0.002)
        y0, y1 = max(cy - ry * 1.7, 0.02), min(cy + ry * 1.7, H - 0.01)
        v = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        b.add(at(v, np.full(4, 0.0008)), [(0, 1, 2), (0, 2, 3)], "dark", v)
        ward.laths(b, at, along, (0, 1, 0), x0, x1, y0 + 0.02, y1, rng)
    # Where the paste has failed: along the wet, at the foot of the wall, under the ceiling.
    broad = fbm(wx, wy, 1.1, 4, seed + 50)
    fine = fbm(wx, wy, 7.0, 3, seed + 51)
    hold = 0.150 + dry * 0.05 + 0.115 * broad + 0.022 * fine - 0.235 * soak - 0.060 * (1 - smooth(0.0, 0.40, g.y)) - 0.035 * smooth(2.55, 3.0, g.y)
    for cx, cy, rx, ry in bald:
        hold = np.minimum(hold, -ragged(cx, cy, rx, ry, cx * 5) + 0.012 * fine)
    strip = np.floor(g.x / ROLL)
    across = np.mod(g.x, ROLL)
    seam = np.minimum(across, ROLL - across)
    luck = np.mod(np.sin(strip * 12.9898 + seed) * 43758.5453, 1.0)             # each strip its own paste, its own day
    away = np.zeros(g.x.shape, np.float32)      # pulled off whole, by its own weight
    for kind, u0, holds, wide, hangs in tears:
        u0 = round(u0 / ROLL) * ROLL
        lean = 0.10 * fbm(g.y * 0 + u0, wy, 2.3, 4, seed + int(u0 * 100))
        if kind == "top":
            k = np.minimum(np.minimum(g.x - u0, u0 + wide * (0.60 + 0.42 * smooth(holds, H, g.y)) + lean - g.x), g.y - holds - 0.10 * fbm(g.x, g.y * 0 + holds, 6.0, 3, seed + 9))
        else:
            tall = hangs
            taper = 0.75 * wide * (np.abs((g.y - holds) / tall * 2 - 1) ** 2.2)
            k = np.minimum(np.minimum(g.x - u0, u0 + wide - taper + lean * 0.6 - g.x), np.minimum(g.y - holds, holds + tall - g.y))
        away = np.maximum(away, smooth(-0.004, 0.004, k))
    layers = [(hold + 0.075, 0.0), (hold + 0.040 + 0.02 * fbm(wx, wy, 2.6, 3, seed + 55), 1.0), (hold, 2.0)]
    # A paperhanger cuts to the casing, not to the hole in the wall.
    cased = ward.hole(g, [(h[0] - 0.150, h[1] - 0.10, h[2] + 0.150, h[3] + 0.150) if h[1] < 0 else (h[0] - 0.10, h[1] - 0.05, h[2] + 0.10, h[3] + 0.10) for h in holes]) if holes else 9.0
    for n, (F, code) in enumerate(layers):
        F = np.minimum(np.minimum(np.minimum(F, coat - 0.004 - 0.004 * n), whole), cased)
        lie = 0.0122 + n * SHEET
        if n == 2:
            opens = (0.0004 + 0.0050 * smooth(0.45, 1.0, luck) * smooth(0.0, 0.5, fbm(g.x * 0 + strip, wy, 1.4, 3, seed + 57)))
            F = np.minimum(np.minimum(F, seam - opens), np.where(away > 0.5, -0.02, 1.0))
        elif n == 1:
            F = np.minimum(F, np.where(away * smooth(-0.15, 0.1, fbm(wx, wy, 3.2, 3, seed + 58)) > 0.5, -0.02, 1.0))
        F = F.astype(np.float32)
        near = distance(F > 0, g.g, 0.12)
        slack = smooth(0.25, 0.9, luck * 0.6 + 0.5 * fbm(g.x, g.y, 1.9, 2, seed + 60 + n) + 0.45 * soak + (0.25 if n == 2 else 0.0)).astype(np.float32)
        blister = (0.0028 * smooth(0.1, 0.7, fbm(g.x * 1.6, g.y * 0.7, 3.4, 3, seed + 61 + n)) * (0.4 + soak)).astype(np.float32)

        def curl(p, near=near, slack=slack, blister=blister, lie=lie, n=n):
            k = 1 - np.clip(g.read(near, p) / (0.075 if n == 2 else 0.035), 0, 1)
            return lie + np.maximum(g.read(swell, p), -0.0012) + g.read(blister, p) + (0.0010 + (0.034 if n == 2 else 0.009) * g.read(slack, p)) * k ** 2.1
        b.sheet(F, g, at, SHEET, "paper", depth=curl, step=0.17 if n == 2 else 0.30, tol=0.0060 if n == 2 else 0.0085, small=0.0022, ring=0.020 if n == 2 else 0.0,
                own=lambda p, code=code: (code + 0.05 + 0.9 * g.read(luck.astype(np.float32), p)) / 4.0, under=None,
                lift=lambda p, near=near, slack=slack: g.read(slack, p) * (1 - np.clip(g.read(near, p) / 0.075, 0, 1)), wob=0.0003)
    for t in tears:
        hang_out(b, at, seed, *t)
    return b


def hang_out(b, at, seed, kind, u0, holds, wide, hangs):
    """The sheet that let go, still held along one side. Its UV is where it used to be."""
    u0 = round(u0 / ROLL) * ROLL
    s0 = int(abs(u0) * 53 + holds * 97) % 89 + 1
    lie = 0.0148 + SHEET
    if kind == "top":
        n, m = 12, 26
        t = np.linspace(0, 1, n + 1)
        ragged = 0.66 + 0.42 * fbm(t * 1.0, t * 0 + s0, 3.0, 4, s0) + 0.16 * np.sin(t * 2.6 + s0)
        whole = (H - holds) * hangs
        rows, was, mask = [], [], []
        for j in range(m + 1):
            s = j / m
            much = s * whole * np.clip(ragged, 0.3, 1.05)
            big = 0.030 + 0.022 * np.sin(t * 2.4 + s0)
            # Up off the wall, over in one bend, then straight down; the end rolls back up.
            q = np.linspace(0, 1, 40)[:, None] * much
            ang = math.pi / 2 - math.pi * 1.015 * smooth(0.0, 1.0, q / (math.pi * big)) - 0.9 * smooth(0.70, 1.0, q / np.maximum(whole * ragged, 1e-6)) * (0.6 + 0.4 * np.sin(s0 + t * 4))
            ds = much / 39.0
            out = np.maximum((np.cos(ang) * ds).sum(0) * (1 if j else 0), 0.0)
            up = (np.sin(ang) * ds).sum(0) * (1 if j else 0)
            u = u0 + 0.004 + t * wide * 0.62 * (1 - 0.10 * s * (t - 0.4)) + 0.020 * math.sin(s * 4.3 + s0) * s
            rows.append(at(np.stack([u, holds - 0.03 + up], 1), lie + out + 0.010 * s * np.sin(t * 7 + s * 5 + s0)))
            was.append(np.stack([u0 + t * wide * 0.62, np.full(n + 1, holds - 0.03) + much], 1))
            mask.append(np.stack([np.zeros(n + 1), np.full(n + 1, min(1.0, s * 3)), np.full(n + 1, (2.0 + 0.5) / 4.0), np.full(n + 1, 0.0)], 1))
        grid(b, rows, was, mask, n, m, False)
    else:
        n, m = 11, 24
        rows, was, mask = [], [], []
        t = np.linspace(0, 1, n + 1)
        for j in range(m + 1):
            s = j / m
            v = holds + s * hangs
            much = wide * (1 - 0.72 * abs(s * 2 - 1) ** 2.2) * (0.9 + 0.25 * float(fbm(np.array([s]), np.array([s0 * 1.0]), 4.0, 3, s0)[0]))
            turn = (1.7 + 2.3 * s) * (0.85 + 0.3 * math.sin(s0))
            q = np.linspace(0, 1, 30)[:, None] * t
            ang = turn * q ** 1.25
            ds = much * t / 29.0
            along = (np.cos(ang) * ds).sum(0)
            out = (np.sin(ang) * ds).sum(0)
            rows.append(at(np.stack([u0 + wide + 0.002 - along, np.full(n + 1, v) - 0.03 * t * t], 1), lie + out))
            was.append(np.stack([u0 + wide - t * much, np.full(n + 1, v)], 1))
            mask.append(np.stack([np.zeros(n + 1), np.minimum(1.0, t * 1.5), np.full(n + 1, 2.5 / 4.0), np.zeros(n + 1)], 1))
        grid(b, rows, was, mask, n, m, True)


def grid(b, rows, was, mask, n, m, flip):
    v, uv, k = np.vstack(rows), np.vstack(was), np.vstack(mask)
    t = []
    for j in range(m):
        for i in range(n):
            a, c = j * (n + 1) + i, (j + 1) * (n + 1) + i
            t += [(a, a + 1, c + 1), (a, c + 1, c)]
    t = np.array(t)
    b.add(v, t[:, ::-1] if flip else t, "paper", uv, k)


def walls():
    # North, seen from the room: the small bed at its left end, the window, the leak in its right corner.
    sill = lambda u, v: smooth(0.42, 0.10, np.maximum(np.maximum(2.05 - u, u - 3.75), 0)) * smooth(0.85, 0.45, v)
    n_wet = lambda u, v: np.maximum(np.maximum(smooth(4.1, 5.5, u + 0.35 * np.sin(v * 2.1)) * (0.55 + 0.45 * smooth(0.4, 2.8, v)), 0.92 * sill(u, v)), 0.45 * smooth(0.30, 0.05, np.minimum(np.abs(u - 2.2), np.abs(u - 3.6))) * smooth(2.5, 1.9, v))
    out = [sheet_wall("north", (WEST, UP, NORTH), (1, 0, 0), 5.8, [(2.2, 0.6, 3.6, 2.3)], 611, blown=[(5.28, 2.05, 0.42, 0.66), (2.75, 0.30, 0.42, 0.17), (4.85, 0.62, 0.22, 0.26)], wet=n_wet,
                      tears=[("top", 1.06, 1.78, 0.53, 0.95), ("side", 4.24, 0.95, 0.24, 1.05), ("top", 3.71, 2.42, 0.40, 0.7)], bald=[(5.2, 2.2, 0.62, 0.95), (4.7, 0.6, 0.5, 0.45), (2.9, 0.35, 0.72, 0.24)])]
    # West: the bed heads. Dry; it only grew old.
    out.append(sheet_wall("west", (WEST, UP, SOUTH), (0, 0, -1), 5.3, [], 637, wet=lambda u, v: 0.35 * smooth(2.65, 3.0, v) * smooth(-0.1, 0.4, fbm(u, v * 0, 1.7, 3, 3)),
                          blown=[(0.42, 2.45, 0.20, 0.22)], tears=[("top", 3.18, 1.98, 0.53, 1.0), ("side", 1.06, 1.35, 0.22, 1.15), ("top", 0.0, 2.10, 0.42, 0.8), ("top", 4.77, 2.36, 0.45, 0.6)], bald=[(0.45, 2.5, 0.34, 0.36)], dry=0.8))
    # East: the leak comes down its left end, behind the wardrobe.
    out.append(sheet_wall("east", (EAST, UP, NORTH), (0, 0, 1), 5.3, [], 653, wet=lambda u, v: smooth(1.55, 0.25, u + 0.3 * np.sin(v * 1.7)) * (0.5 + 0.5 * smooth(0.3, 2.6, v)), blown=[(0.45, 1.95, 0.36, 0.72), (0.95, 0.42, 0.26, 0.2)],
                          tears=[("top", 2.65, 2.26, 0.53, 0.85), ("top", 4.24, 1.86, 0.53, 0.95), ("side", 3.71, 1.75, 0.18, 0.85)], bald=[(0.45, 2.1, 0.6, 1.0), (4.9, 0.5, 0.3, 0.25)], dry=0.45))
    # South: the door; above its head somebody cut the paper (bed_frame.py lays that on).
    out.append(sheet_wall("south", (EAST, UP, SOUTH), (-1, 0, 0), 5.8, [(3.3, -1, 4.4, 2.1)], 667, blown=[(0.9, 1.25, 0.24, 0.34)], tears=[("top", 2.12, 2.12, 0.45, 0.85), ("side", 1.06, 1.1, 0.2, 1.1), ("top", 5.30, 2.0, 0.48, 0.9)],
                          bald=[(0.9, 1.25, 0.42, 0.5)], dry=0.7))
    return out


def ceiling():
    b = Body("flakes")
    at = flat((WEST, UP + H, NORTH), (1, 0, 0), (0, 0, 1))      # looks down
    g = Grid(0.0, 0.0, 5.8, 5.3, 0.0045)
    wx, wy = jag(g.x, g.y, 705, 0.6, 1.4)
    WX, WZ = wx + WEST, wy + NORTH
    gone = fallen(WX, WZ) + 0.16 * fbm(wx, wy, 1.6, 4, 77) + 0.05 * fbm(wx, wy, 6.0, 3, 78)
    lost = np.minimum(-gone, (np.hypot((WX - 11.45) / 0.34, (WZ - 3.55) / 0.26) - 1) * 0.28 + 0.05 * fbm(wx, wy, 3.0, 3, 79))
    whole = g.inside(0.0) - 0.002
    soaked = 1 - smooth(0.0, 0.75, -fallen(WX, WZ) + 0.12 * fbm(wx, wy, 1.4, 3, 81))
    sag = (0.055 * np.exp(-np.clip(lost, 0, 1) / 0.20) * smooth(-0.3, 0.4, fbm(g.x, g.y, 0.9, 2, 80))).astype(np.float32)
    b.sheet(np.minimum(whole, lost), g, at, 0.014, "coat", depth=lambda p: 0.001 + g.read(sag, p) + 0.0012 * perlin(p[:, 0] * 17, p[:, 1] * 17, 5), step=0.26, tol=0.008, small=0.004, ring=0, wob=0.005)
    rng = np.random.default_rng(705)
    ward.laths(b, at, (1, 0, 0), (0, 0, 1), 1.0, 1.75, 4.0, 4.7, rng, 0.62)
    v = np.array([(1.0, 3.98), (1.75, 3.98), (1.75, 4.72), (1.0, 4.72)])
    b.add(at(v, np.full(4, 0.0005)), [(0, 1, 2), (0, 2, 3)], "dark", v)
    # Paint: whitewash on whitewash, shelling off round the hole.
    cx, cz, own, crack = cells(wx, wy, 0.50, 709)
    F = 0.150 + 0.17 * fbm(wx, wy, 0.95, 4, 760) + 0.010 * fbm(wx, wy, 7, 3, 761) - 0.20 * soaked
    F = np.minimum(np.minimum(np.minimum(F, whole), np.minimum(whole, lost) - 0.012), crack - 0.0032 - 0.012 * smooth(0.45, 1.0, own) * smooth(-0.3, 0.5, fbm(wx, wy, 3, 3, 763)))
    F = np.where(own > 0.94, -1.0, F).astype(np.float32)
    near = distance(F > 0, g.g, 0.20)
    way = own * 47.0
    free = smooth(0.70, 0.74, own)
    out_ = np.clip((wx - cx) * np.cos(way) + (wy - cz) * np.sin(way) + 0.13, 0, 0.5)
    hang = np.clip(out_ * 0.012 * (1 - free) + free * (0.10 + 1.4 * np.mod(own * 13.7, 1.0)) * out_ ** 1.7, 0, 0.20).astype(np.float32)
    soft = smooth(0.2, 0.8, fbm(g.x, g.y, 2.6, 2, 764))

    def droop(p):
        k = 1 - np.clip(g.read(near, p) / 0.13, 0, 1)
        return 0.0162 + g.read(sag, p) + g.read(hang, p) + (0.0035 + 0.020 * g.read(soft, p)) * k ** 2.0
    b.sheet(F, g, at, 0.003, "ceiling", depth=droop, step=0.16, tol=0.0105, small=0.016, ring=(0.026,), own=lambda p: g.read(own, p), under="coat", lift=lambda p: np.clip((droop(p) - 0.016) / 0.08, 0, 1), wob=0.0008)
    # Inside the hole: joists, the boards of the roof, black with wet, and laths snapped at the joists.
    x0, x1, z0, z1 = 13.9, 15.9, -0.8, 0.75
    top = UP + H
    v = np.array([(x0, -z1), (x1, -z1), (x1, -z0), (x0, -z0)])
    b.add(np.stack([v[:, 0], np.full(4, top - 0.0012), -v[:, 1]], 1), [(0, 2, 1), (0, 3, 2)], "dark", v)
    for i, z in enumerate((-0.62, -0.18, 0.26, 0.70)):
        b.block((x0 - 0.1, top - 0.034, z - 0.026), (x1, top - 0.0015, z + 0.026), "joist", 0.004, grain=0, wob=0.005, seed=20 + i, step=0.25, mask=(0, 0, float(rng.random()), 0))
    for i in range(46):
        x = x1 - 0.02 - i * 0.043
        z = z0 + rng.uniform(0.0, 0.05)
        while z < z1:
            ln = rng.uniform(0.35, 0.95)
            c = min(z + ln, z1)
            mid = (x, (z + c) / 2)
            edge = float(fallen(mid[0], mid[1]))
            if rng.random() < (0.22 if edge > 0.25 else 0.66):
                loose = rng.random() < 0.42
                dip = rng.uniform(0.15, 1.15) if loose else rng.normal(0, 0.012)
                m = turned(dip * (1 if rng.random() < 0.5 else -1), rng.normal(0, 0.05) + (rng.normal(0, 0.12) if loose else 0), 0)
                k = len(b.parts)
                h = (c - z) / 2 * (0.62 if loose else 1.0)
                b.block((-0.0145, -0.0036, -h), (0.0145, 0.0036, h), "lath", 0.001, grain=2, wob=0.0018, seed=i % 90, step=0.14)
                q, t, mat, flow, _ = b.parts[k]
                pivot = np.array((0.0, 0.0, -h if dip > 0 else h))
                b.parts[k] = (np.array((x, top - 0.040, mid[1])) + pivot * 0 + (q - pivot) @ m.T + pivot, t, mat, flow, np.broadcast_to(np.array((0, 0, float(rng.random()), 0)), (len(q), 4)))
            z = c + rng.uniform(0.0, 0.05)
    return [b]


def slab(rng, size, thick, top="ceiling"):
    """One piece of a ceiling: whitewash above, brown coat below, broken all round."""
    s = Body("s")
    w, d = size, size * rng.uniform(0.45, 0.95)
    g = Grid(-w / 2, -d / 2, w / 2, d / 2, max(0.004, size / 90))
    wx, wy = jag(g.x, g.y, int(rng.integers(1, 900)), 0.6)
    k = int(rng.integers(1, 900))
    F = (1 - np.maximum(np.abs(wx) / (w * 0.46), np.abs(wy) / (d * 0.46)) + 0.62 * fbm(wx, wy, 1.3 / w, 4, k)) * min(w, d) * 0.4
    F = np.minimum(F, g.inside(0.001))
    bow = rng.uniform(-0.03, 0.05)
    lay = flat((0, 0, 0), (1, 0, 0), (0, 0, -1))
    s.sheet(F, g, lay, thick, "coat", depth=lambda p: bow * (p[:, 0] ** 2 + p[:, 1] ** 2) / max(w, 0.05), step=max(0.05, size * 0.4), tol=0.004 + size * 0.006, small=2e-4, ring=0.0, own=float(rng.random()), under="coat", wob=0.003)
    if top:
        s.sheet(np.minimum(F - 0.004 - 0.02 * size * smooth(-0.3, 0.6, fbm(wx, wy, 3.0 / w, 3, k + 1)), g.inside(0.004)), g, lay, 0.0016, top, depth=lambda p: thick + 0.0006 + bow * (p[:, 0] ** 2 + p[:, 1] ** 2) / max(w, 0.05), step=max(0.05, size * 0.4),
                tol=0.004 + size * 0.006, small=3e-4, ring=0.0, own=float(rng.random()), under=None, wob=0.0008)
    return s


def heap():
    """What came down. Big sheets first and flat, then what broke over them; the laths in and on top."""
    b = Body("fall")
    rng = np.random.default_rng(909)
    high = lambda x, z: 0.17 * np.clip(1 - np.hypot((x - 15.35) / 1.25, (z + 0.35) / 0.95), 0, 1) ** 0.8
    spots = []
    for n, (lo, hi, reach) in ((5, (0.42, 0.66, 0.55)), (14, (0.20, 0.38, 0.85)), (34, (0.08, 0.19, 1.15)), (60, (0.035, 0.08, 1.45))):
        for _ in range(n):
            a, r = rng.uniform(0, math.tau), abs(rng.normal(0, 0.55)) * reach
            x, z = 15.25 + math.cos(a) * r * 1.15, -0.28 + math.sin(a) * r * 0.85
            size = rng.uniform(lo, hi)
            x, z = min(max(x, 13.6), 15.86 - size * 0.30), min(max(z, -0.76 + size * 0.30), 1.6)
            if x > 15.22 and z > 0.22:      # the wardrobe stood there
                continue
            spots.append((x, z, size))
    for i, (x, z, size) in enumerate(spots):
        s = slab(rng, size, rng.uniform(0.011, 0.018), "ceiling" if rng.random() < 0.6 else None)
        base = float(high(x, z)) * rng.uniform(0.45, 1.0)
        tip = 0.05 + 0.9 * base / 0.17 * rng.random() ** 2
        m = turned(rng.normal(0, tip * 0.5), rng.uniform(0, math.tau), rng.normal(0, tip * 0.5))
        low = min(float((q @ m.T)[:, 1].min()) for q, *_ in s.parts) if s.parts else 0.0
        for q, t, mat, flow, mask in s.parts:
            b.parts.append((np.array((x, UP + 0.002 + base - low * (1.0 if base < 0.03 else 0.5), z)) + q @ m.T, t, mat, flow, mask))
    for i in range(38):
        a, r = rng.uniform(0, math.tau), abs(rng.normal(0, 0.6))
        x, z, h = 15.1 + math.cos(a) * r * 1.2, -0.2 + math.sin(a) * r * 0.9, rng.uniform(0.08, 0.42)
        x, z = min(max(x, 13.5), 15.80), min(max(z, -0.74), 1.8)
        if x > 15.10 and z > 0.10:
            continue
        s = Body("s")
        s.block((-0.0145, -0.0036, -h), (0.0145, 0.0036, h), "lath", 0.001, grain=2, wob=0.002, seed=i, step=0.14)
        base = float(high(x, z))
        dip = rng.normal(0, 0.10 + 1.2 * base)
        m = turned(dip, rng.uniform(0, math.tau), rng.normal(0, 0.1))
        for q, t, mat, flow, _ in s.parts:
            w = q @ m.T
            b.parts.append((np.array((x, UP + 0.012 + base * 0.95 + (h * abs(math.sin(dip)) * 0.6), z)) + w, t, mat, flow, np.broadcast_to(np.array((0, 0, float(rng.random()), 0)), (len(q), 4))))
    return [b]


def eaten(x, z):
    """Above 0 the boards have rotted through: only right under the leak, and a little below the window."""
    a = 0.20 - np.hypot((x - 15.55) / 1.05, (z + 0.55) / 0.72) * 0.30
    c = 0.03 - np.hypot((x - 13.0) / 0.9, (z + 0.72) / 0.22) * 0.07
    return np.maximum(a, c)


ward.eaten = eaten


def floor():
    body = ward.floor()[0]
    # The ward's four broken lengths of board belong to the ward: they lie at x 3 to 4.3.
    body.parts = [p for p in body.parts if p[0][:, 0].mean() > 9.0 or p[2] == "joist"]
    fixed = []
    for v, t, mat, flow, mask in body.parts:
        if mat == "joist":      # its joists are cut at x 2.2; ours run right across
            if v[:, 0].min() < 9.0:
                v = v.copy()
                v[:, 0] = np.where(v[:, 0] < 6.0, WEST, v[:, 0])
            elif v[:, 0].min() < 10.0:
                continue
        fixed.append((v, t, mat, flow, mask))
    body.parts = fixed
    return [body]


for name, make, angle, keep_ in (("walls", walls, 40, 0.62), ("ceiling", ceiling, 62, 0.62), ("heap", heap, 45, 0.7), ("floor", floor, 40, 0.30)):
    if ONLY in ("", name):
        ward.KINDS = KINDS
        ward.ship("shell_" + name, make(), angle, keep_)
if LOOK:
    from bed_forms import look
    tone = {"walls": (0.36, 0.33, 0.26), "flakes": (0.4, 0.39, 0.35)}
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH':
            continue
        m = bpy.data.materials.new("p")
        m.use_nodes = True
        t = m.node_tree
        c = t.nodes.new('ShaderNodeVertexColor')
        c.layer_name = "Col"
        s = t.nodes.new('ShaderNodeSeparateColor')
        r = t.nodes.new('ShaderNodeValToRGB')
        t.links.new(c.outputs[0], s.inputs[0])
        t.links.new(s.outputs[0], r.inputs[0])
        r.color_ramp.interpolation = 'CONSTANT'
        e = r.color_ramp.elements
        e[0].color, e[1].position, e[1].color = (0.42, 0.41, 0.37, 1), 0.07, (0.40, 0.34, 0.25, 1)
        for at_, col in ((0.2, (0.20, 0.175, 0.14, 1)), (0.32, (0.13, 0.1, 0.07, 1)), (0.45, (0.015, 0.013, 0.012, 1)), (0.57, (0.3, 0.29, 0.25, 1)), (0.7, (0.17, 0.13, 0.095, 1)), (0.82, (0.05, 0.04, 0.03, 1))):
            q = e.new(at_)
            q.color = col
        bsdf = t.nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = 0.95
        t.links.new(r.outputs[0], bsdf.inputs['Base Color'])
        ob.data.materials.clear()
        ob.data.materials.append(m)
    look(os.path.join(LOOK, "shell_a.jpg"), (12.0, UP + 1.65, 4.2), (13.2, UP + 1.5, -0.8), 19, (1000, 640), 20)
    look(os.path.join(LOOK, "shell_b.jpg"), (13.2, UP + 1.6, 1.4), (15.4, UP + 1.4, -0.7), 20, (640, 640), 20)
    look(os.path.join(LOOK, "shell_c.jpg"), (11.6, UP + 1.8, 0.7), (11.2, UP + 2.0, -0.8), 28, (640, 640), 20)
