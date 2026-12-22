"""Grow the corridor's ivy and draw its leaves. Needs only numpy (Blender's Python has it too).

    python tools/models/corridor_ivy.py            everything
    python tools/models/corridor_ivy.py --grow     only the plant, keep the leaf pictures

Writes into assets/models/own/corridor/ (Godot metres, Y up, true position):
  ivy_leaf.png   4 x 2 cells of leaf: colour, and in alpha the distance to the edge
  ivy_map.png    the same cells: normal x, normal y, how much light comes through, roughness
  ivy.glb        the stems: knotted and hairy (near) and plain (far) per 2 m of corridor, thick ones per 8 m for shadows
  ivy.tres       the leaves: shapes of the eight kinds, then one record per leaf (src/world/hero_ivy.gd)

The plant: runners root by the pillars where water comes down, climb, and creep along the top of the
walls and over the beams wherever there is light and damp (BEDS). They keep off each other, branch at the
nodes, and where one runs out over an edge or gets too heavy it lets go and hangs. Leaves come after,
alternating along the stem, each on a stalk that turns its blade to the light with the tip down.
"""
import base64
import json
import math
import os
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "corridor")
SEED = 1047
rng = np.random.default_rng(SEED)
TAU = math.tau


# ================================================================ the building, in numbers
# Change these when the corridor changes, and grow again. Godot metres.

LENGTH = (0.1, 15.9)                 # x
NORTH, SOUTH, TOP = 4.7, 7.9, 3.0    # z of both walls, y of the ceiling
OPENINGS = [                         # wall, from x, to x, height
    (NORTH, 3.5, 4.6, 2.1), (NORTH, 6.6, 7.7, 2.1), (NORTH, 8.5, 9.6, 2.1), (NORTH, 12.5, 13.6, 2.1),
    (SOUTH, 3.5, 4.6, 2.1), (SOUTH, 6.6, 7.7, 2.1), (SOUTH, 11.0, 12.1, 2.1)]
CASING = (0.16, 0.035)               # width of the boards round a door, how proud they stand
PILLARS = [1.6, 6.0, 10.0, 14.15]    # x of the pillars and of the beams across
PILLAR = (0.32, 0.16)                # width, how proud
BEAM = 2.7                           # underside
HOLES = [(7.2, 8.5, 5.8, 6.8)]       # through the ceiling slab: x, x, z, z
SLAB = 0.2                           # its thickness
CHUNK = 2.0                          # metres of corridor drawn as one piece
END_DOOR = (5.6, 7.0, 2.2)           # in the far wall: z, z, height
PIPE = ((2.0, 2.65, 7.70), (15.9, 2.79, 7.84))
# Where the light comes from: the sky through the hole, the dark doorways a little, the two ends.
LIGHTS = [((7.85, 3.9, 6.3), 2.2), ((9.05, 1.5, 4.2), 0.35), ((7.15, 1.6, 4.2), 0.35), ((4.05, 1.5, 8.4), 0.4), ((15.9, 1.3, 6.3), 0.6), ((0.1, 1.7, 6.3), 0.4)]


def unit(v):
    v = np.asarray(v, float)
    return v / max(math.sqrt(float(v @ v)), 1e-9)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ================================================================ the leaves
# A leaf lies in its own space: the stalk joins at (0, 0), the tip is at (0, 1), +z is the upper face.
# One cell of the picture covers SPAN x SPAN of that space from (X0, Y0).

CELL, COLS, ROWS = 512, 4, 2
SPAN, X0, Y0 = 1.40, -0.70, -0.32

# Right half of each outline from the notch at the stalk to the tip: basal lobe (foot, tip), bay,
# side lobe, bay. Third number: how round that corner is.
# Broad and soft, with shallow bays: grown ivy, not a star.
FIVE = [(0.21, -0.20, 12), (0.50, -0.10, 4), (0.450, 0.10, 11), (0.61, 0.36, 2.2), (0.335, 0.49, 11)]
THREE = [(0.25, -0.22, 15), (0.47, -0.11, 14), (0.520, 0.06, 13), (0.64, 0.30, 1.6), (0.320, 0.43, 10)]
BROAD = [(0.22, -0.18, 13), (0.53, -0.05, 6), (0.500, 0.15, 13), (0.59, 0.39, 4), (0.390, 0.57, 15)]
YOUNG = [(0.18, -0.15, 15), (0.41, -0.07, 13), (0.455, 0.10, 13), (0.52, 0.29, 2.5), (0.300, 0.46, 11)]
UNEVEN = [(0.19, -0.21, 12), (0.52, -0.15, 3), (0.430, 0.09, 10), (0.58, 0.40, 2.4), (0.300, 0.53, 10)]
SLIM = [(0.17, -0.17, 13), (0.43, -0.13, 4), (0.380, 0.08, 11), (0.55, 0.33, 2.0), (0.270, 0.46, 11)]
KINDS = [
    # outline, fold at the midrib, bend across, bend along (radians), what happened to it
    dict(shape=FIVE, fold=0.24, across=-0.85, along=0.62, look="live"),
    dict(shape=THREE, fold=0.30, across=-1.00, along=0.75, look="live"),
    dict(shape=BROAD, fold=0.18, across=-0.70, along=0.50, look="live"),
    dict(shape=YOUNG, fold=0.26, across=-0.30, along=0.22, look="young"),
    dict(shape=UNEVEN, fold=0.14, across=-0.80, along=0.55, look="eaten"),
    dict(shape=BROAD, fold=0.24, across=0.35, along=0.85, look="scorched"),
    dict(shape=THREE, fold=0.34, across=1.15, along=1.45, look="dead"),
    dict(shape=SLIM, fold=0.10, across=-1.10, along=0.95, look="yellow"),
]


def value_noise(n, cells, seed, octaves=4):
    r = np.random.default_rng(seed)
    out = np.zeros((n, n))
    amp, total = 1.0, 0.0
    for _ in range(octaves):
        g = r.random((cells + 2, cells + 2))
        t = np.linspace(0, cells, n, endpoint=False)
        i = t.astype(int)
        f = t - i
        f = f * f * (3 - 2 * f)
        a = g[i][:, i] * (1 - f)[None, :] + g[i][:, i + 1] * f[None, :]
        b = g[i + 1][:, i] * (1 - f)[None, :] + g[i + 1][:, i + 1] * f[None, :]
        out += amp * (a * (1 - f)[:, None] + b * f[:, None])
        total += amp
        amp *= 0.5
        cells *= 2
    return out / total


def outline(half, seed):
    """Closed, dense, slightly uneven polyline round the leaf."""
    r = np.random.default_rng(seed)
    side = {}
    for s in (1, -1):
        pts = [(0.0, 0.0, 5)]
        for x, y, k in half:
            pts.append((s * (x + r.normal(0, 0.016)), y + r.normal(0, 0.016), k))
        pts.append((0.0, 1.0, 0.8))
        side[s] = pts
    ring = side[1] + side[-1][-2:0:-1]
    dense, soft = [], []
    for i in range(len(ring)):
        a, b = np.array(ring[i][:2]), np.array(ring[(i + 1) % len(ring)][:2])
        out_dir = np.array([(b - a)[1], -(b - a)[0]])
        for t in np.linspace(0, 1, 40, endpoint=False):
            # The sides of a lobe belly out a little.
            dense.append(a + (b - a) * t + out_dir * 0.30 * t * (1 - t))
            soft.append(ring[i][2] * (1 - t) + ring[(i + 1) % len(ring)][2] * t)
    p, soft = np.array(dense), np.array(soft)
    for step in range(60):
        w = (soft * 5 > step)[:, None] * 0.5
        p = p + w * ((np.roll(p, 1, 0) + np.roll(p, -1, 0)) * 0.5 - p)
    # The margin wavers, never evenly, and here and there has a blunt tooth.
    turn = np.linspace(0, TAU, len(p), endpoint=False)
    wave = sum(np.sin(turn * k + r.uniform(0, TAU)) * r.uniform(0.3, 1.0) * 0.016 / k ** 0.6 for k in range(3, 15)) * 0.42
    for _ in range(5):
        away = np.abs((turn - r.uniform(0, TAU) + math.pi) % TAU - math.pi)
        wave += np.exp(-(away / 0.035) ** 2) * r.uniform(0.006, 0.022)
    wave *= smooth(0.02, 0.16, np.linalg.norm(p, axis=1))
    c = np.array([0.0, 0.25])
    return p + (p - c) * wave[:, None]


def segment_distance(q, a, b, chunk=40):
    """Per pixel: distance to the nearest segment, and which one and where along it."""
    best = np.full(len(q), 1e9, np.float32)
    which = np.zeros(len(q), np.int32)
    where = np.zeros(len(q), np.float32)
    a, b, q = a.astype(np.float32), b.astype(np.float32), q.astype(np.float32)
    for i in range(0, len(a), chunk):
        aa, d = a[i:i + chunk], (b - a)[i:i + chunk]
        ap = q[:, None, :] - aa[None]
        t = np.clip((ap * d).sum(2) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
        gap = ap - t[..., None] * d[None]
        dist = np.sqrt((gap * gap).sum(2))
        k = dist.argmin(1)
        row = np.arange(len(q))
        got = dist[row, k]
        nearer = got < best
        best[nearer], which[nearer], where[nearer] = got[nearer], k[nearer] + i, t[row, k][nearer]
    return best, which, where


def inside(q, ring):
    a, b = ring, np.roll(ring, -1, 0)
    hit = np.zeros(len(q), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 == y1:
            continue
        cross = (y0 > q[:, 1]) != (y1 > q[:, 1])
        hit ^= cross & (q[:, 0] < (x1 - x0) * (q[:, 1] - y0) / (y1 - y0) + x0)
    return hit


def vein_net(ring, r):
    """Five veins from the stalk into the lobes, and their side veins. Returns segments with widths."""
    n = len(ring) // 12
    tips = [ring[(6 * n) % len(ring)], ring[4 * n], ring[8 * n], ring[2 * n], ring[10 * n]]
    mains = []
    for i, tip in enumerate(tips):
        mid = tip * 0.5 + np.array([-tip[1], tip[0]]) * r.normal(0, 0.03)
        t = np.linspace(0, 0.97, 18)[:, None]
        mains.append(2 * t * (1 - t) * mid + t * t * tip)
    a, b, w0, w1 = [], [], [], []
    for i, m in enumerate(mains):
        wide = 0.0105 if i == 0 else 0.0082
        for k in range(17):
            a.append(m[k]), b.append(m[k + 1])
            w0.append(wide * (1 - 0.8 * k / 17)), w1.append(wide * (1 - 0.8 * (k + 1) / 17))
    main_n = len(a)
    lines = [(np.array(m)) for m in mains]
    for i, m in enumerate(mains):
        length = np.linalg.norm(m[-1])
        along = unit(m[-1])
        count = 5 if i == 0 else 4
        for k in range(count):
            for s in (1, -1):
                t = (k + 0.55 + 0.35 * (s > 0) + r.uniform(-0.12, 0.12)) / (count + 0.6)
                p = m[min(int(t * 17), 16)] * 1.0
                ang = s * r.uniform(0.75, 0.95)
                d = np.array([along[0] * math.cos(ang) - along[1] * math.sin(ang), along[0] * math.sin(ang) + along[1] * math.cos(ang)])
                wide = 0.0042 * (1 - 0.5 * t)
                for step in range(22):
                    q = p + d * 0.021
                    others = min(np.linalg.norm(o - q, axis=1).min() for j, o in enumerate(lines) if j != i)
                    own = np.linalg.norm(m - q, axis=1).min()
                    edge = np.linalg.norm(ring - q, axis=1).min()
                    if others < own * 0.8 or edge < 0.022:
                        break
                    a.append(p), b.append(q)
                    w0.append(wide * (1 - step / 26)), w1.append(wide * (1 - (step + 1) / 26))
                    p = q
                    d = unit(d + along * 0.05)
    return np.array(a), np.array(b), np.array(w0), np.array(w1), main_n


def draw_leaf(kind, seed):
    """One cell: (linear colour, signed distance in leaf units, normal, light through, roughness)."""
    r = np.random.default_rng(seed)
    n = CELL
    xs = X0 + (np.arange(n) + 0.5) / n * SPAN
    ys = Y0 + SPAN - (np.arange(n) + 0.5) / n * SPAN
    q = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2)
    ring = outline(kind["shape"], seed)
    dist, _, _ = segment_distance(q, ring, np.roll(ring, -1, 0))
    sd = np.where(inside(q, ring), -dist, dist)
    look = kind["look"]
    holes = np.full(len(q), 9.0)
    if look in ("eaten", "dead", "scorched"):
        # Beetles eat between the veins; the edge of a hole dries brown.
        for _ in range({"eaten": 9, "dead": 5, "scorched": 3}[look]):
            c = np.array([r.uniform(-0.42, 0.42), r.uniform(-0.05, 0.75)])
            size = r.uniform(0.02, 0.062)
            squash = r.uniform(0.6, 1.0)
            ang = r.uniform(0, TAU)
            d = q - c
            u = d[:, 0] * math.cos(ang) + d[:, 1] * math.sin(ang)
            v = (d[:, 1] * math.cos(ang) - d[:, 0] * math.sin(ang)) / squash
            turn = np.arctan2(v, u)
            holes = np.minimum(holes, np.hypot(u, v) - size * (1 + 0.22 * np.sin(turn * 3 + ang) + 0.1 * np.sin(turn * 7)))
    cut = np.maximum(sd, -holes)
    a, b, w0, w1, main_n = vein_net(ring, r)
    dm, km, tm = segment_distance(q, a[:main_n], b[:main_n])
    ds, ks, ts = segment_distance(q, a[main_n:], b[main_n:])
    wm = w0[km] * (1 - tm) + w1[km] * tm
    ws = w0[main_n + ks] * (1 - ts) + w1[main_n + ks] * ts
    main = 1 - smooth(0.4, 1.5, dm / wm)
    second = 1 - smooth(0.3, 1.7, ds / ws)
    halo = np.exp(-(dm / 0.035) ** 2) * 0.55 + np.exp(-(ds / 0.017) ** 2) * 0.35
    # The fine net between the veins: the walls of a crumpled Voronoi pattern.
    seeds = r.uniform([X0, Y0], [X0 + SPAN, Y0 + SPAN], (900, 2)).astype(np.float32)
    d1 = np.full(len(q), 9.0, np.float32)
    d2 = d1.copy()
    qf = q.astype(np.float32)
    for i in range(0, 900, 60):
        dd = np.sqrt(((qf[:, None] - seeds[None, i:i + 60]) ** 2).sum(2))
        part = np.partition(dd, 1, 1)[:, :2]
        both = np.sort(np.stack([d1, d2, part[:, 0], part[:, 1]], 1), 1)
        d1, d2 = both[:, 0], both[:, 1]
    net = 1 - smooth(0.0, 0.010, d2 - d1)

    def noise(cells, k, octaves=4):
        return value_noise(n, cells, seed * 31 + k, octaves).reshape(-1)

    big, mid, fine = noise(3, 1), noise(9, 2), noise(40, 3, 3)
    any_vein = np.minimum(dm, ds)
    # Between the veins the blade swells like a quilt; the veins lie in creases.
    height = 0.0052 * (1 - np.exp(-(any_vein / 0.040) ** 2)) + 0.017 * (1 - np.exp(-(dm / 0.13) ** 2)) + 0.0035 * main + 0.0012 * second - 0.0008 * net + 0.022 * (mid - 0.5) + 0.0022 * (fine - 0.5)
    rough = 0.33 + 0.16 * (mid - 0.5) + 0.10 * main + 0.12 * (fine - 0.5)

    def col(*c):
        return np.array(c, float)[None, :]

    def blend(base, to, k):
        k = np.clip(k, 0, 1)[:, None]
        return base * (1 - k) + to * k

    edge = np.clip(-cut, 0, None)
    if look == "dead":
        c = blend(col(0.105, 0.062, 0.030), col(0.045, 0.026, 0.014), smooth(0.35, 0.7, big))
        c = blend(c, col(0.17, 0.115, 0.06), smooth(0.5, 0.75, mid) * 0.6)
        c = blend(c, col(0.05, 0.03, 0.018), main * 0.7 + second * 0.4)
        through = 0.22 + 0.2 * mid
        rough = rough + 0.38
        height = height * 2.2 + 0.03 * (mid - 0.5)
    else:
        c = blend(col(0.021, 0.047, 0.017), col(0.041, 0.079, 0.023), smooth(0.3, 0.75, big * 0.6 + mid * 0.4))
        if look == "young":
            c = c * col(1.45, 1.5, 1.05)
        if look == "yellow":
            c = blend(col(0.150, 0.135, 0.030), c, np.clip(halo * 1.2 + smooth(0.55, 0.75, big) * 0.7, 0, 1))
        c = blend(c, c * 1.55 + 0.008, halo)
        c = blend(c, col(0.165, 0.205, 0.105), main * 0.85)
        c = blend(c, col(0.085, 0.125, 0.052), second * 0.6)
        c = c * (1 + 0.22 * (net - 0.3))[:, None] * (0.86 + 0.28 * fine)[:, None]
        through = np.clip(0.62 + 0.25 * (mid - 0.5) - 0.20 * net + 0.35 * second + 0.2 * main - 0.22 * halo, 0, 1)
        # Fifty years of plaster dust, washed into the creases, and a few spots of leaf mould.
        dust = smooth(0.52, 0.80, noise(6, 5)) * 0.55 + smooth(0.5, 0.9, halo) * 0.10
        c = blend(c, col(0.17, 0.165, 0.135), dust * 0.32)
        rough = rough + dust * 0.30
        spot = smooth(0.70, 0.90, noise(23, 6, 3))
        c = blend(c, col(0.050, 0.040, 0.020), spot * 0.8)
        rim = 1 - smooth(0.004, 0.017, edge)
        c = blend(c, col(0.110, 0.115, 0.050) if look == "young" else col(0.080, 0.072, 0.036), rim * 0.5)
    if look in ("scorched", "yellow", "eaten"):
        reach = {"scorched": 0.150, "yellow": 0.055, "eaten": 0.030}[look]
        gap = np.minimum(edge, np.clip(holes, 0, None)) if look != "scorched" else edge
        burn = 1 - smooth(0.55, 1.0, gap / (reach * (0.35 + 1.3 * mid)))
        brown = blend(col(0.115, 0.066, 0.030), col(0.045, 0.026, 0.014), smooth(0.4, 0.65, fine))
        c = blend(c, brown, burn)
        # A dark line runs between the dead and the living part.
        c = blend(c, col(0.028, 0.020, 0.010), np.exp(-((burn - 0.5) / 0.22) ** 2) * 0.7)
        through = through * (1 - 0.65 * burn)
        rough = rough + 0.32 * burn
    if look != "dead":
        # It drips in here: beads of water sit on the wax.
        for k in range({"live": (190, 150, 110)[seed % 3], "eaten": 110}.get(look, 45)):
            if k % 3:       # mostly in the creases, where it gathers
                i = int(r.integers(0, main_n))
                c0 = a[i] + r.normal(0, 0.035, 2)
            else:
                c0 = np.array([r.uniform(-0.5, 0.5), r.uniform(-0.15, 0.9)])
            size = 0.0050 + 0.0190 * r.random() ** 2.6
            dx, dy = (q[:, 0] - c0[0]) / size, (q[:, 1] - c0[1]) * r.uniform(0.75, 1.0) / size
            d = dx * dx + dy * dy
            bead = d < 1
            height = np.where(bead, height + size * 0.52 * np.sqrt(np.clip(1 - d, 0, 1)), height)
            rough = np.where(bead, 0.05, rough)
            # A drop is a lens: dark where the light goes in, bright where it gathers.
            c = np.where(bead[:, None], c * (0.90 - 0.40 * dy)[:, None], c)
    h = height.reshape(n, n)
    dy, dx = np.gradient(h, SPAN / n)
    nx, ny = -dx * 1.25, dy * 1.25
    length = np.sqrt(nx * nx + ny * ny + 1)
    normal = np.stack([nx / length, ny / length], -1)
    return c.reshape(n, n, 3), cut.reshape(n, n), normal, through.reshape(n, n), np.clip(rough, 0.05, 1).reshape(n, n), ring


def write_png(path, img):
    h, w, ch = img.shape
    # "Up" filter: small files without a picture library.
    lines = img.astype(np.uint8)
    up = np.vstack([np.zeros((1, w, ch), np.uint8), lines[:-1]])
    body = np.concatenate([np.full((h, 1), 2, np.uint8), (lines - up).reshape(h, -1)], 1).tobytes()

    def part(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[ch], 0, 0, 0))
                + part(b"IDAT", zlib.compress(body, 9)) + part(b"IEND", b""))


def draw_atlas():
    colour = np.zeros((CELL * ROWS, CELL * COLS, 4))
    maps = np.zeros((CELL * ROWS, CELL * COLS, 4))
    for i, kind in enumerate(KINDS):
        c, cut, nrm, through, rough, _ = draw_leaf(kind, 11 + i)
        y, x = (i // COLS) * CELL, (i % COLS) * CELL
        srgb = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - 0.055)
        colour[y:y + CELL, x:x + CELL, :3] = srgb
        # Alpha is a slope across the edge, so the cut stays put in the smaller mip levels.
        colour[y:y + CELL, x:x + CELL, 3] = np.clip(0.5 - cut / 0.045, 0, 1)
        maps[y:y + CELL, x:x + CELL] = np.dstack([nrm * 0.5 + 0.5, through, rough])
        print("leaf %d %-9s mean %.3f" % (i, kind["look"], float((c @ np.array([0.3, 0.59, 0.11]))[cut < 0].mean())))
    write_png(os.path.join(OUT, "ivy_leaf.png"), np.clip(colour * 255 + 0.5, 0, 255))
    write_png(os.path.join(OUT, "ivy_map.png"), np.clip(maps * 255 + 0.5, 0, 255))


# ---------------------------------------------------------------- their shape

def bent(kind, x, y):
    """Where a point of the flat leaf ends up once the blade is folded and curled."""
    s = np.linspace(0, 1, 9)[1:] - 1 / 16
    ax = kind["fold"] + kind["across"] * s * abs(x)
    ay = kind["along"] * s * max(y, 0.0) ** 1.3
    px = math.copysign(float(np.cos(ax).mean()) * abs(x), x)
    py = float(np.cos(ay).mean()) * y
    pz = float(np.sin(ax).mean()) * abs(x) - float(np.sin(ay).mean()) * max(y, 0.0)
    # Each side lobe has a crease of its own along its vein.
    pz -= 0.05 * math.exp(-((y - 0.62 * abs(x)) / 0.12) ** 2) * min(abs(x) / 0.25, 1.0)
    return np.array([px, py, pz])


def hull_round(ring, corners):
    """Push the corners of a coarse outline out until nothing of the leaf is cut off."""
    p = corners.copy()
    for _ in range(60):
        moved = 0.0
        for i in range(len(p)):
            j = (i + 1) % len(p)
            d = p[j] - p[i]
            length = np.linalg.norm(d)
            out = np.array([d[1], -d[0]]) / length
            t = (ring - p[i]) @ d / length ** 2
            near = (t > 0) & (t < 1) & (np.abs((ring - p[i]) @ out) < 0.16)
            over = ((ring[near] - p[i]) @ out).max() + 0.008 if near.any() else 0.0
            if over > 0:
                moved = max(moved, over)
                p[i] += out * over * 0.5
                p[j] += out * over * 0.5
        if moved < 0.002:
            break
    return p


SPOKES = 24


def leaf_table():
    """69 corners per kind: 16 of the near blade, 4 of the far kite, 49 of the blade at arm's length
    (its middle, then SPOKES points half way out, then as many on the edge). Rows of x y z u nx ny nz v."""
    rows = []
    for i, kind in enumerate(KINDS):
        ring = outline(kind["shape"], 11 + i)
        n = len(ring) // 12
        # Notch, right lobes and bays, tip, left ones back down.
        hull = hull_round(ring, np.array([ring[k * n] for k in range(12)]))
        flat = [hull[0], np.array([0.0, 0.33]), np.array([0.0, 0.68]), hull[6]]
        flat += [hull[k] for k in range(1, 6)] + [ring[4 * n] * 0.48]
        flat += [hull[12 - k] for k in range(1, 6)] + [ring[8 * n] * 0.48]
        flat += [np.array([0.0, -0.75]), np.array([0.95, 0.15]), np.array([0.0, 1.35]), np.array([-0.95, 0.15])]
        middle = np.array([0.0, 0.14])
        edge = hull_round(ring, np.array([ring[k * n * 12 // SPOKES] for k in range(SPOKES)]))
        flat += [middle] + [middle + (p - middle) * 0.55 for p in edge] + list(edge)
        for j, (x, y) in enumerate(flat):
            if 16 <= j < 20:
                # The kite runs past the leaf: carry its slope on instead of its curl.
                side = bent(kind, 0.45, 0.2)
                tip = bent(kind, 0.0, 1.0)
                slope = side[2] / max(side[0], 0.1)
                p = np.array([x, y, abs(x) * slope + max(y, 0) * tip[2] * 0.8])
                nrm = unit([-math.copysign(slope, x) if x else 0.0, -tip[2] * 0.8 * (y > 0), 1.0])
            else:
                p = bent(kind, x, y)
                e = 0.03
                nrm = unit(np.cross(bent(kind, x + e, y) - bent(kind, x - e, y), bent(kind, x, y + e) - bent(kind, x, y - e)))
            rows.append([*p, (x - X0) / SPAN, *nrm, 1 - (y - Y0) / SPAN])
    return np.array(rows, np.float32)


# ================================================================ the place


def solids():
    x0, x1 = LENGTH
    out = [((x0 - 0.3, -0.4, NORTH - 0.6), (x1 + 0.3, 0, SOUTH + 0.6)), ((x0 - 0.3, 0, NORTH - 0.3), (x0, TOP, SOUTH + 0.3))]
    # The slab overhead, in strips round its holes.
    at = x0 - 0.3
    for hx0, hx1, hz0, hz1 in sorted(HOLES):
        out += [((at, TOP, NORTH - 0.3), (hx0, TOP + SLAB, SOUTH + 0.3)), ((hx0, TOP, NORTH - 0.3), (hx1, TOP + SLAB, hz0)), ((hx0, TOP, hz1), (hx1, TOP + SLAB, SOUTH + 0.3))]
        at = hx1
    out.append(((at, TOP, NORTH - 0.3), (x1 + 0.3, TOP + SLAB, SOUTH + 0.3)))
    wide, proud = CASING
    for z in (NORTH, SOUTH):
        lo, hi = (z - 0.2, z) if z == NORTH else (z, z + 0.2)
        pl, ph = (z, z + proud) if z == NORTH else (z - proud, z)
        at = x0 - 0.3
        for wz, a, b, h in OPENINGS:
            if wz != z:
                continue
            out += [((at, 0, lo), (a, TOP, hi)), ((a, h, lo), (b, TOP, hi))]
            out += [((a - wide, 0, pl), (a, h + wide, ph)), ((b, 0, pl), (b + wide, h + wide, ph)), ((a, h, pl), (b, h + wide, ph))]
            at = b
        out.append(((at, 0, lo), (x1 + 0.3, TOP, hi)))
    z0, z1, h = END_DOOR
    out += [((x1, 0, NORTH - 0.3), (x1 + 0.3, TOP, z0)), ((x1, 0, z1), (x1 + 0.3, TOP, SOUTH + 0.3)), ((x1, h, z0), (x1 + 0.3, TOP, z1))]
    half, deep = PILLAR[0] / 2, PILLAR[1]
    for x in PILLARS:
        out += [((x - half, 0, NORTH), (x + half, TOP, NORTH + deep)), ((x - half, 0, SOUTH - deep), (x + half, TOP, SOUTH)), ((x - half, BEAM, NORTH), (x + half, TOP, SOUTH))]
    out.append(PIPE)
    a = np.array(out, float)
    return a[:, 0], a[:, 1]


LO, HI = solids()


def surface(p):
    """Distance to the building and the way out of it."""
    q = np.maximum(LO - p, p - HI)
    out = np.maximum(q, 0)
    d = np.sqrt((out * out).sum(1)) + np.minimum(q.max(1), 0)
    k = int(d.argmin())
    if d[k] > 1e-5:
        v = p - np.clip(p, LO[k], HI[k])
        return float(d[k]), v / np.linalg.norm(v)
    ax = int(q[k].argmax())
    n = np.zeros(3)
    n[ax] = 1.0 if p[ax] > (LO[k][ax] + HI[k][ax]) * 0.5 else -1.0
    return float(d[k]), n


def light_dir(p):
    v = np.zeros(3)
    for at, power in LIGHTS:
        d = np.array(at) - p
        v += d * power / (0.4 + float(d @ d)) ** 1.5
    return unit(v)


def in_doorway(p):
    """Where people walk through: what hung here has been brushed off."""
    return any(a + 0.02 < p[0] < b - 0.02 and abs(p[2] - z) < 0.35 and p[1] < h - 0.30 for z, a, b, h in OPENINGS)


def sky(p):
    """1 right under the open hole, 0 a couple of metres off."""
    best = 0.0
    for x0, x1, z0, z1 in HOLES:
        d = np.array([max(x0 - p[0], p[0] - x1, 0), min(p[1] - TOP, 0) * 0.45, max(z0 - p[2], p[2] - z1, 0)])
        best = max(best, math.exp(-float(d @ d) / 0.45))
    return best


# Beds: where light and damp let it thrive. Centre, reach, strength, chance to let go, how far it then hangs.
BEDS = [
    # the first beam, left corner: the thickest of all
    ((5.36, 2.86, 4.86), (0.40, 0.24, 0.20), 1.00, 0.42, (0.35, 1.70)),
    ((4.35, 2.95, 4.80), (0.65, 0.10, 0.16), 0.55, 0.20, (0.10, 0.40)),
    ((5.80, 2.86, 5.06), (0.12, 0.18, 0.28), 0.95, 0.34, (0.15, 0.75)),
    ((6.30, 2.84, 4.90), (0.18, 0.26, 0.22), 0.95, 0.36, (0.30, 1.60)),
    # right corner
    ((5.32, 2.80, 7.78), (0.40, 0.24, 0.18), 0.95, 0.38, (0.30, 1.55)),
    ((5.80, 2.86, 7.38), (0.12, 0.18, 0.42), 1.00, 0.30, (0.12, 0.70)),
    ((6.34, 2.82, 7.78), (0.26, 0.24, 0.18), 0.95, 0.36, (0.30, 1.55)),
    ((5.15, 2.99, 7.35), (0.50, 0.06, 0.35), 0.45, 0.10, (0.06, 0.25)),
    # out of the torn ceiling and over the beam
    ((5.80, 2.90, 5.46), (0.16, 0.16, 0.17), 0.95, 0.25, (0.08, 0.40)),
    # by the camera: heavy on the right, a trace on the left
    ((2.30, 2.86, 7.80), (0.27, 0.20, 0.16), 1.00, 0.44, (0.30, 1.50)),
    ((2.35, 2.95, 4.78), (0.40, 0.08, 0.14), 0.42, 0.18, (0.08, 0.35)),
    # over the heads of the doorways
    ((4.05, 2.62, 4.76), (0.55, 0.28, 0.10), 0.34, 0.14, (0.06, 0.24)),
    ((4.10, 2.66, 7.84), (0.60, 0.24, 0.10), 0.36, 0.16, (0.06, 0.26)),
    ((8.10, 2.74, 4.76), (1.50, 0.20, 0.10), 0.45, 0.22, (0.08, 0.40)),
    ((8.10, 2.92, 7.80), (1.40, 0.08, 0.14), 0.42, 0.16, (0.08, 0.50)),
    # all round the hole, over the broken edge from upstairs
    ((7.22, 3.12, 6.35), (0.16, 0.16, 0.45), 0.95, 0.30, (0.10, 0.75)),
    ((8.48, 3.12, 6.25), (0.16, 0.16, 0.45), 0.90, 0.28, (0.10, 0.80)),
    ((7.85, 3.12, 5.82), (0.55, 0.16, 0.16), 0.85, 0.24, (0.08, 0.55)),
    ((7.85, 3.12, 6.78), (0.55, 0.16, 0.16), 1.00, 0.34, (0.12, 1.00)),
    # second beam, third beam, far end
    ((9.74, 2.84, 4.90), (0.22, 0.22, 0.24), 0.90, 0.34, (0.20, 1.25)),
    ((9.74, 2.84, 7.70), (0.26, 0.22, 0.26), 0.90, 0.34, (0.20, 1.25)),
    ((13.94, 2.86, 7.60), (0.26, 0.18, 0.34), 0.80, 0.30, (0.15, 1.00)),
    ((14.90, 2.74, 4.88), (0.75, 0.34, 0.20), 1.00, 0.36, (0.25, 1.60)),
    ((15.84, 2.72, 6.00), (0.12, 0.24, 0.95), 0.90, 0.30, (0.10, 0.60)),
    # at the feet of the first pillars, where the water ends up
    ((5.50, 0.03, 4.88), (0.28, 0.10, 0.16), 0.85, 0.0, (0, 0)),
    ((6.34, 0.08, 4.90), (0.18, 0.14, 0.16), 0.80, 0.0, (0, 0)),
    ((5.50, 0.03, 7.72), (0.28, 0.10, 0.16), 0.80, 0.0, (0, 0)),
    ((6.36, 0.06, 7.72), (0.24, 0.12, 0.16), 0.80, 0.0, (0, 0)),
]
BED_C = np.array([b[0] for b in BEDS])
BED_R = np.array([b[1] for b in BEDS])
BED_A = np.array([b[2] for b in BEDS])


def bed_at(p):
    q = (p - BED_C) / BED_R
    w = BED_A * np.exp(-0.9 * (q * q).sum(1))
    k = int(w.argmax())
    return float(w[k]), k


# How crowded the air is with stems, in cells of 4 cm.
GRID = 0.04
CORNER = np.array([-0.3, -0.1, NORTH - 0.4])
ROOM = (16.6, 3.9, SOUTH - NORTH + 0.8)
crowd = np.zeros([int(v / GRID) for v in ROOM], np.float32)


def cell_of(p):
    return tuple(np.clip(((p - CORNER) / GRID).astype(int), 1, np.array(crowd.shape) - 2))


def away_from_crowd(p):
    i, j, k = cell_of(p)
    return np.array([crowd[i - 1, j, k] - crowd[i + 1, j, k], crowd[i, j - 1, k] - crowd[i, j + 1, k], crowd[i, j, k - 1] - crowd[i, j, k + 1]], float)


# ================================================================ the growing

STEP = 0.025
UP = np.array([0.0, 1.0, 0.0])


class Strand:
    """One stem from where it starts to its tip."""

    def __init__(self, kind, thick, thin, phase):
        self.kind, self.thick, self.thin, self.phase = kind, thick, thin, phase
        self.pts, self.depth, self.wood = [], [], 0.0
        self.facing = rng.uniform(0, TAU)

    def add(self, p, depth=0.0):
        self.pts.append(np.array(p, float))
        self.depth.append(depth)
        crowd[cell_of(self.pts[-1])] += 1.0


strands = []


def creep(p, d, length, thick, level=0, climb=0.0, bed_pull=0.6, kind="creep"):
    """A runner feeling its way over a surface."""
    s = Strand(kind, thick, 0.0010, rng.uniform(0, TAU))
    strands.append(s)
    p, d = np.array(p, float), unit(d)
    gap = thick + rng.uniform(0.006, 0.014)
    wander, since = 0.0, 0
    steps = int(length / STEP)
    for i in range(steps):
        dist, n = surface(p)
        s.add(p)
        w, k = bed_at(p)
        wander = 0.86 * wander + rng.normal(0, 0.30)

        def flat(v):
            return v - n * float(v @ n)
        side = np.cross(n, d)
        turn = d + side * wander * 0.30 + flat(UP) * climb + flat(light_dir(p)) * 0.10
        if bed_pull > 0:
            turn += flat((BED_C[k] - p) / np.maximum(BED_R[k], 0.05)) * bed_pull * 0.16 * (1.1 - w)
        turn += flat(away_from_crowd(p)) * 0.10
        d = unit(flat(turn) + 1e-6)
        q = p + d * STEP
        dist, n2 = surface(q)
        if kind == "creep" and w > 0.12 and dist > gap + 0.012 and rng.random() < 0.5:
            # Ran out over an edge: it lets go.
            lo, hi = BEDS[k][4]
            if hi > 0:
                hang(q, d, n2, lo + (hi - lo) * rng.random() ** 1.8, thick * 0.8, s.phase)
            return s
        q += n2 * float(np.clip(gap - dist, -0.02, 0.02))
        p = q
        since += 1
        if kind in ("climb", "young"):
            if p[1] > TOP - 0.07:
                break
            continue
        if w < 0.07 and i > 8:
            break
        lets_go = BEDS[k][3]
        if since >= 2 and rng.random() < 0.11 * w and level < 3 and i > 1:
            since = 0
            turned = unit(d * 0.6 + side * rng.choice([-1, 1]) * rng.uniform(0.5, 1.0))
            creep(p, turned, length * rng.uniform(0.45, 0.75), max(thick * 0.75, 0.0014), level + 1, climb, bed_pull)
        if lets_go > 0 and rng.random() < lets_go * w * (0.20 if n[1] > -0.5 else 0.36):
            lo, hi = BEDS[k][4]
            side_out = unit(d * 0.5 + side * rng.uniform(-0.8, 0.8) + n * 0.9)
            hang(p, side_out, n, lo + (hi - lo) * rng.random() ** 1.7 * (0.55 + 0.45 * w), rng.uniform(0.0014, 0.0021), s.phase + rng.normal(0, 0.3))
    return s


def hang(p, d, n, length, thick, phase, lush=1.0, twist=1.0, clear=None, dead=False):
    """A shoot under its own weight: stiff where it leaves, then plumb, with a slow twist."""
    s = Strand("dead" if dead else "hang", thick, 0.0006, phase)
    s.lush = lush
    strands.append(s)
    top = p[1]
    flex = rng.uniform(0.04, 0.12) * (1 + thick * 150)
    d = unit(np.array(d, float) + n * 0.4)
    p = np.array(p, float)
    turn, rate = rng.uniform(0, TAU), rng.uniform(9, 20) * rng.choice([-1, 1])
    clear = rng.uniform(0.012, 0.075) if clear is None else clear
    count = max(int(length / STEP), 3)
    kink = np.zeros(3)
    drift = np.array([rng.normal(0, 0.05), 0, rng.normal(0, 0.05)])
    for i in range(count + 1):
        run = i * STEP
        s.add(p, max(top - p[1], 0.0) + run * 0.05)
        left = length - run
        k = 1 - math.exp(-STEP / flex)
        curl = np.array([math.cos(turn + rate * run), 0, math.sin(turn + rate * run)]) * 0.17 * twist
        if rng.random() < (0.30 if dead else 0.12):
            kink = rng.normal(0, 0.30 if dead else 0.13, 3) * (1, 0.3, 1)
        want = -UP + curl + drift + kink
        if left < 0.14 and not dead:
            # The young tip has little to carry and turns to the light.
            want += (light_dir(p) + UP * 0.35) * (0.14 - left) / 0.14 * rng.uniform(0.5, 1.0)
        want += away_from_crowd(p) * (0.05, 0, 0.05)
        d = unit(d + (unit(want) - d) * k)
        q = p + d * STEP
        dist, m = surface(q)
        if dist < clear:
            q += m * (clear - dist) * 0.45
        if q[1] < 0.03 or in_doorway(q):
            break
        p = q
    if dead:
        # Bare twigs fork off it, brittle and angular.
        for i in range(3, len(s.pts) - 1):
            if rng.random() < 0.26:
                a = rng.uniform(0, TAU)
                fork(s.pts[i], [math.cos(a) * 0.8, -0.6, math.sin(a) * 0.8], int(rng.uniform(4, 11)), s.depth[i], thick * (1 - 0.6 * i / len(s.pts)) * 0.70, phase, 0)
    return s


def fork(p, d, count, depth, thick, phase, level):
    """A dead side shoot: it bends a little at every node, forks at some, and ends in broken stubs."""
    twig = Strand("dead", max(thick, 0.0008), 0.0005, phase)
    strands.append(twig)
    p, d = np.array(p, float), unit(d)
    turn = rng.normal(0, 0.16, 3)
    for j in range(count):
        twig.add(p, depth)
        d = unit(d + turn + rng.normal(0, 0.13, 3) - UP * 0.05)
        if level < 3 and 0 < j < count - 1 and rng.random() < (0.42 if level == 0 else 0.30):
            side = unit(np.cross(d, rng.normal(0, 1, 3)))
            fork(p, d + side * rng.uniform(0.7, 1.3), int(rng.uniform(2, max(count - j, 3))), depth, thick * 0.68, phase, level + 1)
            d = unit(d - side * 0.28)
            turn = rng.normal(0, 0.16, 3)
        p = p + d * STEP * rng.uniform(0.45, 0.85)


def garland(x, z, length, count, y=2.71, spread=0.09, lush=1.0):
    """Several shoots that came over the same spot of an edge and hang as one, one of them longest."""
    phase = rng.uniform(0, TAU)
    face = surface(np.array([x, y + 0.1, z]))[1] * (1, 0, 1)
    along = np.array([face[2], 0, -face[0]])
    for i in range(count):
        part = 1.0 if i == 0 else rng.uniform(0.22, 0.78) ** 1.1
        shift = rng.normal(0, spread) * (i > 0)
        at = np.array([x, y + rng.uniform(-0.01, 0.16) * (i > 0), z]) + along * shift
        dist, n = surface(at)
        at += n * (0.012 - dist)
        hang(at, face * 0.5 - along * shift * 6, n, length * part, rng.uniform(0.0017, 0.0024), phase + rng.normal(0, 0.12), lush, 0.8, rng.uniform(0.015, 0.05))


def curtain(x0, x1, wall, count, shortest, longest, heavy=0.5):
    """Runners that filled the corner under the ceiling and came down again in front of the wall, one
    layer over the other. `heavy` is where along it the longest hang, 0 at x0 and 1 at x1."""
    out = 1.0 if wall == NORTH else -1.0
    for i in range(count):
        t = (i + rng.uniform(0, 1)) / count
        full = math.exp(-((t - heavy) / 0.42) ** 2)
        p = np.array([x0 + (x1 - x0) * t, TOP - rng.uniform(0.02, 0.24), wall + out * rng.uniform(0.02, 0.05)])
        dist, n = surface(p)
        if dist < 0.012:
            p += n * (0.012 - dist)
        length = shortest + (longest - shortest) * full * rng.uniform(0.35, 1.0)
        hang(p, [rng.normal(0, 0.5), 0.15, out * 0.6], n, length, rng.uniform(0.0015, 0.0024), rng.uniform(0, TAU), 1.05, 1.0, rng.uniform(0.012, 0.13))


def catenary(a, b, slack, thick, bare=1.0):
    """A stem held at both ends: a true catenary, a little off its plane."""
    a, b = np.array(a, float), np.array(b, float)
    flat = b - a
    dy = flat[1]
    flat[1] = 0
    h = max(np.linalg.norm(flat), 1e-3)
    length = math.hypot(h, dy) * slack
    want = math.sqrt(max(length * length - dy * dy, h * h * 1.0001)) / h
    lo, hi = 1e-4, 40.0
    for _ in range(70):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if math.sinh(m) / m < want else (lo, m)
    c = h / (2 * lo)
    mid = h / 2 - c * math.asinh(dy / (2 * c * math.sinh(h / (2 * c))))
    s = Strand("loop", thick, thick * 0.6, rng.uniform(0, TAU))
    s.bare = bare
    strands.append(s)
    count = max(int(length / STEP), 6)
    side = unit([-flat[2], 0, flat[0]])
    f1, f2 = rng.uniform(1, 2.4), rng.uniform(3, 6)
    p1, p2 = rng.uniform(0, TAU, 2)
    # Even steps along the curve, not along the ground.
    arc0 = c * math.sinh((0 - mid) / c)
    for i in range(count + 1):
        t = i / count
        u = mid + c * math.asinh((arc0 + t * length) / c)
        y = c * (math.cosh((u - mid) / c) - math.cosh(mid / c))
        ends = math.sin(math.pi * t)
        p = a + flat * (u / h) + UP * y + side * ends * (0.05 * math.sin(f1 * t * TAU + p1) + 0.015 * math.sin(f2 * t * TAU + p2))
        dist, n = surface(p)
        if dist < thick + 0.006:
            p = p + n * (thick + 0.006 - dist)
        s.add(p, ends * 0.25 * (length - h))
    return s


def grow():
    # Old stems up the corners beside the pillars, two to five plaited together.
    near, off = PILLAR[0] / 2 + 0.04, 0.025
    for x, z, count in [(6.0 - near, NORTH, 4), (6.0 + near, NORTH, 3), (6.0 - near, SOUTH, 4), (6.0 + near, SOUTH, 4), (1.6 + near, SOUTH, 2), (1.6 + near, NORTH, 1),
                        (10.0 - near, NORTH, 2), (10.0 - near, SOUTH, 2), (14.15 + near, NORTH, 3), (14.15 - near, SOUTH, 1), (10.0 + near, SOUTH, 1)]:
        for i in range(count):
            out = 1 if z == NORTH else -1
            p = np.array([x + rng.normal(0, 0.04), 0.0, z + out * (off + rng.uniform(0, 0.05))])
            s = creep(p, [rng.normal(0, 0.2), 1, 0], rng.uniform(2.6, 4.2), rng.uniform(0.0030, 0.0070), 0, 0.42, 0.0, "climb")
            s.wood = 1.0
    # Young ones on their way up between them: thin, leafy, no two as far as each other.
    for x, z, count, spread in [(6.0 - near - 0.08, NORTH, 5, 0.12), (6.0 + near + 0.04, NORTH, 7, 0.07), (6.0 - near - 0.06, SOUTH, 5, 0.10), (6.0 + near + 0.04, SOUTH, 6, 0.08),
                                (10.0 - near - 0.05, NORTH, 3, 0.08), (10.0 - near - 0.05, SOUTH, 3, 0.08), (14.15 + near + 0.1, NORTH, 4, 0.15), (15.5, SOUTH, 3, 0.2)]:
        for i in range(count):
            out = 1 if z == NORTH else -1
            p = np.array([x + rng.normal(0, spread), 0.02, z + out * off])
            dist, n = surface(p)
            creep(p + n * (0.015 - dist) * (dist < 0.015), [rng.normal(0, 0.35), 1, 0], rng.uniform(0.5, 2.3), rng.uniform(0.0016, 0.0024), 0, 0.40, 0.0, "young")
    # Runners in every bed, more where it is strong.
    for k, (c, r, strength, lets_go, drop) in enumerate(BEDS):
        room = (r[0] * r[2] + r[0] * r[1] + r[1] * r[2]) * 9.0
        for i in range(int(2 + room * strength * 4.0)):
            p = np.array(c) + rng.normal(0, 0.55, 3) * r
            p = np.clip(p, (LENGTH[0] + 0.02, 0.01, NORTH + 0.01), (LENGTH[1] - 0.02, (TOP - 0.01) if c[1] < TOP else TOP + SLAB + 0.05, SOUTH - 0.01))
            dist, n = surface(p)
            if dist < 0.004 or dist > 0.35:
                p = p + n * (0.012 - dist) if dist > 0 else p
            else:
                p = p + n * (0.012 - dist)
            if surface(p)[0] < 0.002:
                continue
            a = rng.uniform(0, TAU)
            creep(p, [math.cos(a), 0.2 * (c[1] > 1), math.sin(a)], rng.uniform(0.35, 0.95) * (0.5 + 0.5 * strength), rng.uniform(0.0018, 0.0032), 0, 0.0)
    curtain(4.92, 5.80, NORTH, 25, 0.25, 1.72, 0.62)
    curtain(5.00, 5.80, SOUTH, 21, 0.25, 1.62, 0.55)
    curtain(6.20, 6.44, NORTH, 7, 0.30, 1.30, 0.3)
    curtain(6.20, 6.52, SOUTH, 8, 0.30, 1.45, 0.4)
    curtain(2.06, 2.56, SOUTH, 15, 0.35, 1.60, 0.45)
    curtain(9.40, 9.80, SOUTH, 8, 0.20, 1.10, 0.7)
    curtain(14.4, 15.5, NORTH, 10, 0.20, 1.20, 0.6)
    # Off the first beam. Each ends in a thread.
    a, b = 6.0 - PILLAR[0] / 2 - 0.01, 6.0 + PILLAR[0] / 2 + 0.01
    for x, z, length, count in [(a, 5.44, 1.08, 12), (a, 7.06, 1.14, 11), (a, 5.12, 0.66, 5), (a, 7.42, 0.85, 5), (b, 7.32, 0.92, 5), (b, 5.18, 0.80, 4), (b, 6.05, 0.32, 2), (a, 7.66, 0.55, 4)]:
        garland(x, z, length, count)
    # Through the hole from upstairs, into the light.
    x0, x1, z0, z1 = HOLES[0]
    for x, z, length, count, spread in [(x0 + 0.20, z1 - 0.01, 0.86, 9, 0.08), (x1 - 0.28, z1 - 0.01, 1.05, 12, 0.10), (x0 + 0.01, z0 + 0.20, 0.55, 5, 0.08), (x1 - 0.01, z0 + 0.35, 0.72, 5, 0.07),
                                        (x0 + 0.55, z0 + 0.01, 0.42, 4, 0.09), (x0 + 0.70, z1 - 0.01, 1.35, 1, 0.0), (x1 - 0.01, z1 - 0.25, 0.50, 4, 0.06), (x1 - 0.5, z0 + 0.01, 0.62, 2, 0.05)]:
        garland(x, z, length, count, TOP + 0.02, spread)
    for x, z, length, count in [(9.83, 5.20, 0.62, 4), (9.83, 7.12, 0.92, 5), (10.17, 6.4, 0.35, 2), (13.98, 5.35, 0.55, 3), (13.98, 6.95, 0.75, 4), (1.77, 5.4, 0.35, 2), (1.77, 7.30, 0.50, 3)]:
        garland(x, z, length, count)
    garland(15.89, 5.55, 0.70, 4, 2.3)
    garland(15.89, 6.55, 0.45, 3, 2.3)
    # Stems that lost their hold in the middle but not at the ends.
    for p, q, slack, thick in [
        ((5.83, 2.73, 5.36), (5.82, 2.42, 4.89), 1.9, 0.0040), ((5.83, 2.80, 5.20), (5.78, 1.90, 4.76), 1.25, 0.0030),
        ((5.83, 2.72, 6.92), (5.82, 2.30, 7.71), 1.55, 0.0036), ((5.83, 2.72, 7.15), (5.78, 1.72, 7.86), 1.30, 0.0044), ((6.17, 2.73, 6.85), (6.20, 2.05, 7.72), 1.35, 0.0030),
        ((5.80, 2.86, 7.40), (4.95, 2.62, 7.87), 1.30, 0.0028), ((9.83, 2.73, 6.90), (9.82, 2.25, 7.71), 1.4, 0.0036), ((9.83, 2.73, 5.45), (9.82, 2.40, 4.89), 1.5, 0.0034),
        ((2.30, 2.96, 7.55), (2.62, 2.30, 7.88), 1.5, 0.0030), ((7.21, 3.02, 6.05), (7.75, 3.02, 5.81), 1.7, 0.0030)]:
        catenary(p, q, slack, thick)
    # Dead shoots nobody pruned.
    for x, y, z, length in [(5.83, 2.72, 5.62, 0.62), (5.83, 2.72, 5.74, 0.40), (6.17, 2.72, 6.92, 0.80), (5.83, 2.74, 5.28, 0.55), (5.83, 2.72, 7.26, 0.70),
                            (9.83, 2.72, 6.5, 0.55), (13.98, 2.72, 6.3, 0.6), (2.55, 2.96, 7.62, 0.7), (8.30, 3.02, 6.79, 0.9), (7.21, 3.05, 6.6, 0.6)]:
        p = np.array([x, y, z])
        dist, n = surface(p)
        hang(p + n * (0.008 - dist), [rng.normal(0, 0.4), -0.2, rng.normal(0, 0.4)], n, length, rng.uniform(0.0016, 0.0026), rng.uniform(0, TAU), dead=True)


# ================================================================ the leaves on it

def frame(face, tip):
    z = unit(face)
    y = unit(tip - z * float(tip @ z))
    return np.stack([np.cross(y, z), y, z], 1)


leaves = []      # dict per leaf


def put_leaves():
    for s in strands:
        count = len(s.pts)
        if count < 4:
            continue
        pts = np.array(s.pts)
        run = (count - 1) * STEP
        lush = getattr(s, "lush", 1.0)
        base = rng.uniform(0.050, 0.072) * (1.25 if pts[0][0] < 3.0 else 1.0)
        if s.kind == "hang":
            base = min(base, 0.034 + 0.034 * min(run / 0.55, 1.0))
        thread = rng.uniform(0.03, 0.13) * min(run / 0.5, 1.0) if s.kind == "hang" else 0.0
        side, at = rng.choice([-1, 1]), rng.uniform(0.0, 0.03)
        while at < run - thread:
            i = min(int(at / STEP), count - 2)
            f = at / STEP - i
            node = pts[i] * (1 - f) + pts[i + 1] * f
            along = unit(pts[i + 1] - pts[i])
            left = run - at
            taper = 0.30 + 0.70 * float(smooth(0.0, 0.42 if s.kind == "hang" else 0.30, left))
            size = float(np.clip(base * taper * rng.lognormal(0, 0.17), 0.012, 0.085))
            at += size * rng.uniform(0.48, 0.78) + 0.004
            side = -side
            # How likely a leaf is here: old wood is bare low down, loops are nearly bare.
            chance = 0.92 * lush
            if s.kind == "climb":
                chance = 0.10 + 0.55 * float(smooth(1.7, 2.7, node[1])) + 0.25 * float(smooth(0.5, 0.1, node[1]))
            elif s.kind == "loop":
                chance = 0.10
            elif s.kind == "creep":
                chance = 0.86
            elif s.kind == "young":
                chance = 0.72
            elif s.kind == "dead":
                chance = 0.09
            if rng.random() > chance:
                continue
            dist, n = surface(node)
            hold = float(smooth(0.30, 0.03, dist))
            turn = s.facing + at * 1.6
            free = np.array([-0.75 + 0.5 * math.cos(turn), 0.15, 0.55 * math.sin(turn)])
            lamp = light_dir(node)
            open_sky = sky(node)
            face = unit(n * (1.0 * hold) + free * (1 - hold) * 0.8 + lamp * (0.45 - 0.42 * open_sky) + UP * (0.22 - 0.12 * open_sky) + rng.normal(0, 0.24, 3))
            if n[1] < -0.6 and hold > 0.5:
                face = unit(free + lamp * 0.6 - UP * 0.15 + rng.normal(0, 0.25, 3))      # under a ceiling
            out = np.cross(along, face)
            out = unit(out) * side if np.linalg.norm(out) > 0.1 else unit(rng.normal(0, 1, 3))
            tip = -UP * 0.85 + out * 0.55 + n * hold * 0.10 + rng.normal(0, 0.20, 3)
            if n[1] > 0.6 and hold > 0.5:
                face = unit(UP * 0.8 + lamp * 0.4 + rng.normal(0, 0.28, 3))               # along the floor
                tip = out + along * 0.4 + rng.normal(0, 0.2, 3)
            if abs(float(unit(tip) @ face)) > 0.92:
                tip = tip + out
            r = frame(face, tip)
            stalk = size * rng.uniform(0.55, 1.35)
            foot = node + (out * 0.55 + face * 0.62 + UP * 0.18) * stalk
            # Keep the blade out of the wall.
            for _ in range(3):
                for spot in (foot + r[:, 1] * size * 0.9, foot + (r[:, 1] * 0.35 + r[:, 0] * 0.5) * size, foot + (r[:, 1] * 0.35 - r[:, 0] * 0.5) * size):
                    dd, m = surface(spot)
                    if dd < 0.016:
                        foot = foot + m * (0.016 - dd)
            young = float(1 - smooth(0.02, 0.30, left)) if s.kind != "climb" else 0.0
            young = max(young, open_sky * rng.uniform(0.15, 0.75))
            pick = rng.random()
            if s.kind == "dead":
                size, pick, young = min(size, 0.045), 0.0, 0.0
            if s.kind != "dead" and size < 0.027 or (young > 0.75 and size < 0.045):
                kind = 3
            elif pick < 0.030:
                kind = 6
            elif pick < 0.060:
                kind = 7
            elif pick < 0.14:
                kind = 5
            elif pick < 0.26:
                kind = 4
            else:
                kind = int(rng.choice([0, 0, 1, 2, 2]))
            d0 = s.depth[i] * (1 - f) + s.depth[i + 1] * f
            leaves.append(dict(foot=foot, r=r, size=size, node=node, kind=kind, sway=d0, phase=s.phase, young=young * rng.uniform(0.6, 1.0),
                               tone=float(np.clip(rng.lognormal(0.0, 0.20), 0.55, 1.6)), face=face))


def shade_leaves():
    """How much of the room each leaf still sees past the others."""
    g = 0.05
    dims = [int(v / g) for v in ROOM]
    area = np.zeros(dims, np.float32)
    org = CORNER
    mid = np.array([l["foot"] + l["r"][:, 1] * l["size"] * 0.4 for l in leaves])
    face = np.array([l["face"] for l in leaves])
    size = np.array([l["size"] for l in leaves])
    idx = np.clip(((mid - org) / g).astype(int), 0, np.array(dims) - 1)
    np.add.at(area, tuple(idx.T), size ** 2 * 0.62)
    lamp = np.array([light_dir(p) for p in mid])
    seen = np.zeros(len(mid))
    for d, w in ((face, 0.45), (lamp, 0.35), (face * 0.5 + np.array([-0.8, -0.1, 0]), 0.2)):
        d = d / np.linalg.norm(d, axis=1, keepdims=True)
        thick = np.zeros(len(mid))
        for k in range(1, 6):
            j = np.clip(((mid + d * (0.02 + g * k * 0.9) - org) / g).astype(int), 0, np.array(dims) - 1)
            thick += area[tuple(j.T)] / (g * g)
        seen += w * np.exp(-0.62 * thick)
    for l, v in zip(leaves, seen):
        l["seen"] = float(np.clip(v, 0.04, 1.0))


# ================================================================ writing it down

def thin_out(pts, slack):
    """Drop the points a straight piece can do without. Returns the indices kept."""
    keep = {0, len(pts) - 1}
    todo = [(0, len(pts) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        ab = pts[b] - pts[a]
        t = np.clip(((pts[a + 1:b] - pts[a]) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
        gap = np.linalg.norm(pts[a + 1:b] - pts[a] - t[:, None] * ab, axis=1)
        k = int(gap.argmax())
        if gap[k] > slack:
            keep.add(a + 1 + k)
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(keep)


def weathered(pts, s):
    """Old wood is never a smooth sweep: it leans one way, then the other, from node to node."""
    count = len(pts)
    at = np.arange(count)
    d = np.gradient(pts, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    side = np.cross(d, [0.31, 0.22, 0.93])
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    other = np.cross(d, side)
    size = min(0.0008 + s.thick * 0.55, 0.0034)
    a, b, c = rng.uniform(0, TAU, 3)
    knee = np.where(at % 2, 1.0, -1.0) * size * 0.55
    held = np.clip(np.sin(np.pi * at / max(count - 1, 1)), 0, 1) ** 0.3
    return pts + (side * (knee + size * np.sin(at * 0.83 + a) + size * 0.8 * np.sin(at * 0.37 + b))[:, None] + other * (size * np.sin(at * 0.61 + c))[:, None]) * held[:, None]


def tubes():
    """All stems as tapered tubes, twice: worn and knotted for the eye, plain for far off and for shadows."""
    parts = {}
    for s in strands:
        if len(s.pts) < 3:
            continue
        pts = weathered(np.array(s.pts), s)
        for name, plain, wide in (("near", False, CHUNK), ("far", True, CHUNK), ("shade", True, 8.0)):
            tube(parts, s, pts, plain, "%s_%d" % (name, np.clip(pts[:, 0].mean() // wide, 0, 15.9 // wide)))
    return parts


def tube(parts, s, pts, plain, key):
    # Threads are lost among the leaves from a few metres, and throw no shadow worth drawing.
    if (plain and s.thick < 0.0013) or (key.startswith("shade") and s.thick < 0.0026):
        return
    count = len(pts)
    t = np.linspace(0, 1, count)
    rad = s.thick * (1 - t) + s.thin * t if s.kind != "climb" else s.thick * (1 - 0.45 * t)
    woody = s.thick > 0.0028 and not plain
    keep = thin_out(pts, 0.0110 if plain else (0.0022 if woody else (0.0012 if s.kind in ("dead", "loop") else 0.0032)))
    sides = 3 if plain else (6 if s.thick > 0.0042 else (5 if woody else (4 if s.kind in ("loop", "dead") else 3)))
    ref = unit(np.cross(pts[1] - pts[0], [0.3, 0.2, 0.9]))
    shade = rng.uniform(0.75, 1.2)
    old, new = np.array([0.050, 0.039, 0.028]) * shade, np.array([0.058, 0.066, 0.028]) * shade
    if s.kind == "dead":
        old = new = np.array([0.060, 0.048, 0.036]) * shade
    elif s.kind == "loop":
        new = old
    pos, nrm, uv, uv2, col, idx = [], [], [], [], [], []

    def ring(at, r, tone, along):
        for k in range(sides + 1):
            ang = TAU * k / sides
            v = ref * math.cos(ang) + other * math.sin(ang)
            # Never round: two flutes and a flat side that wind up the stem.
            bump = 1 + 0.10 * math.sin(ang * 2 + s.phase + along * 14) + 0.07 * math.sin(ang * 3 - along * 23)
            pos.append(at + v * r * bump)
            nrm.append(v)
            uv.append((k / sides, along / 0.06))
            uv2.append((depth, s.phase % TAU))
            col.append((*tone, 1.0))
    rings = 0
    for i in keep:
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, count - 1)]
        d = unit(b - a)
        ref = unit(ref - d * float(ref @ d))
        other = np.cross(d, ref)
        depth = s.depth[i]
        tone = old * (1 - t[i]) + new * t[i] if s.kind in ("hang", "creep", "young") else old
        r = rad[i] * (1 + 0.10 * math.sin(i * 2.4 + s.phase))
        if woody and i % 3 == 0 and 0 < i < count - 1:
            # A knot where a leaf once sat.
            ring(pts[i] - d * r * 1.6, r, tone, i * STEP - r * 1.6)
            ring(pts[i], r * rng.uniform(1.16, 1.42), tone * 0.85, i * STEP)
            ring(pts[i] + d * r * 1.6, r, tone, i * STEP + r * 1.6)
            rings += 3
        else:
            ring(pts[i], r, tone, i * STEP)
            rings += 1
    wide = sides + 1
    for i in range(rings - 1):
        for k in range(sides):
            a, b = i * wide + k, i * wide + k + 1
            idx += [a, b, a + wide, b, b + wide, a + wide]
    if not plain and (s.kind in ("climb", "loop") or (s.kind == "young" and s.thick > 0.0019)):
        # The brown hair it holds on with, thick on the side towards the wall.
        for i in range(2, count - 2):
            dist, n = surface(pts[i])
            if dist > 0.05:
                continue
            d = unit(pts[i + 1] - pts[i])
            for _ in range(rng.poisson(2.4 if s.kind == "climb" else 0.8)):
                out = unit(np.cross(d, rng.normal(0, 1, 3)) - n * 1.5)
                root = pts[i] + d * rng.uniform(0, STEP) + out * rad[i] * 0.8
                tip = root + unit(out + d * rng.normal(0, 0.8) - n * 0.5) * rng.uniform(0.003, 0.010)
                k = len(pos)
                for q in (root - d * 0.0003, root + d * 0.0003, tip):
                    pos.append(q)
                    nrm.append(-n)
                    uv.append((0.5, 0.5))
                    uv2.append((s.depth[i], s.phase % TAU))
                    col.append((0.062, 0.043, 0.026, 1.0))
                idx += [k, k + 1, k + 2]
    part = parts.setdefault(key, [[], [], [], [], [], [], 0])
    for store, got in zip(part, (pos, nrm, uv, uv2, col)):
        store.extend(got)
    part[5].extend([j + part[6] for j in idx])
    part[6] += len(pos)


def write_glb(path, parts):
    blob, views, access, meshes, nodes = b"", [], [], [], []

    def put(arr, comp, kind, target, bounds=False):
        nonlocal blob
        blob += b"\0" * (-len(blob) % 4)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": arr.nbytes, "target": target})
        a = {"bufferView": len(views) - 1, "componentType": comp, "count": len(arr), "type": kind}
        if bounds:
            a["min"], a["max"] = [float(v) for v in arr.min(0)], [float(v) for v in arr.max(0)]
        blob += arr.tobytes()
        access.append(a)
        return len(access) - 1
    for key in sorted(parts):
        pos, nrm, uv, uv2, col, idx, _ = parts[key]
        prim = {"attributes": {
            "POSITION": put(np.array(pos, np.float32), 5126, "VEC3", 34962, True), "NORMAL": put(np.array(nrm, np.float32), 5126, "VEC3", 34962),
            "TEXCOORD_0": put(np.array(uv, np.float32), 5126, "VEC2", 34962), "TEXCOORD_1": put(np.array(uv2, np.float32), 5126, "VEC2", 34962),
            "COLOR_0": put(np.array(col, np.float32), 5126, "VEC4", 34962)},
            "indices": put(np.array(idx, np.uint32).reshape(-1, 1), 5125, "SCALAR", 34963), "material": 0}
        meshes.append({"name": "stems_" + key, "primitives": [prim]})
        nodes.append({"name": "stems_" + key, "mesh": len(meshes) - 1})
        print("stems %s: %d triangles" % (key, len(idx) // 3))
    blob += b"\0" * (-len(blob) % 4)
    head = json.dumps({"asset": {"version": "2.0", "generator": "corridor_ivy.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
                       "materials": [{"name": "stem", "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.8}}],
                       "accessors": access, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(blob)) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(blob), 0x004E4942) + blob)


def write_leaves(path):
    """Half floats, five times four per leaf, laid out as Godot's MultiMesh wants them:
    three rows of the transform (from the middle of its 2 m chunk), then
    (stalk end in the leaf's own space, how much light reaches it), (kind + youth, depth it swings at, phase, tone).
    `chunks` counts them off: first leaf and how many, north half then south half of each chunk.
    Within a half the leaves you see most come first, so a far view can stop early."""
    chunks = {}
    for l in leaves:
        mid = l["foot"] + l["r"][:, 1] * l["size"] * 0.4
        chunks.setdefault((int(np.clip(mid[0] // CHUNK, 0, 7)), int(mid[2] > (NORTH + SOUTH) / 2)), []).append(l)
    rows, starts, middles = [], [], []
    for key in range(8):
        middle = np.array([(key + 0.5) * CHUNK, 1.65, (NORTH + SOUTH) / 2])
        middles += [float(v) for v in middle]
        for half in (0, 1):
            group = sorted(chunks.get((key, half), []), key=lambda l: -l["seen"] * l["size"] * l["size"])
            starts += [len(rows), len(group)]
            for l in group:
                b = l["r"] * l["size"]
                o = l["foot"] - middle
                stalk = l["r"].T @ (l["node"] - l["foot"]) / l["size"]
                rows.append([b[0, 0], b[0, 1], b[0, 2], o[0], b[1, 0], b[1, 1], b[1, 2], o[1], b[2, 0], b[2, 1], b[2, 2], o[2],
                             *stalk, l["seen"], l["kind"] + min(l["young"], 0.98), l["sway"], l["phase"] % TAU, l["tone"]])
    data = np.array(rows, np.float16)
    table = leaf_table()
    with open(path, "w", newline="\n") as f:
        f.write('[gd_resource type="Resource" script_class="HeroIvy" format=4]\n\n[ext_resource type="Script" path="res://src/world/hero_ivy.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n')
        f.write('leaves = PackedByteArray("%s")\n' % base64.b64encode(data.tobytes()).decode())
        f.write('shapes = PackedByteArray("%s")\n' % base64.b64encode(table.tobytes()).decode())
        f.write("chunks = PackedInt32Array(%s)\n" % ", ".join(map(str, starts)))
        f.write("middles = PackedFloat32Array(%s)\n" % ", ".join("%g" % v for v in middles))
    return {k: len(v) for k, v in chunks.items()}


def main():
    os.makedirs(OUT, exist_ok=True)
    if "--grow" not in sys.argv:
        draw_atlas()
    grow()
    put_leaves()
    shade_leaves()
    write_glb(os.path.join(OUT, "ivy.glb"), tubes())
    per = write_leaves(os.path.join(OUT, "ivy.tres"))
    kinds = {}
    for s in strands:
        kinds[s.kind] = kinds.get(s.kind, 0) + 1
    print("strands", kinds, " leaves", len(leaves), per)


if __name__ == "__main__":
    main()
