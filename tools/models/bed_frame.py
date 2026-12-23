"""The bedroom's door frame (assets/models/own/bedroom/frame.glb, frame_*.jpg, scar_*.png).

  blender -b --factory-startup -P tools/models/bed_frame.py -- [--look DIR] [--maps]

A child was stood in the doorway, back to the lock side of the frame, and measured, in
pencil, from 0.78 m to 1.20 m. The marks above those are cut, not drawn. They are on the
inside of the frame, where a light held in the right hand slides along them on the way in,
and so faint that from straight in front there is next to nothing. The paint and the wood under it are
worked out as heights in metres (numpy), so the edge of a flake, a pencil line and the
burr of a scratch all light the way they would; the scratches are cut in the mesh too.

Numbers are the game's: x east, y up, z south, the floor of the flat at y = 3.2.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bed_kit import OUT, blur, fbm, mix, normal, save, seg_dist, srgb, step      # noqa: E402
from bed_forms import V, look, reset      # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--look", default="")
ap.add_argument("--maps", action="store_true", help="write the pictures only")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

UP = 3.2
X0, X1, TOP = 11.5, 12.6, 2.1        # the opening
ZB, ZH = 4.5, 4.7                    # the wall's faces: bedroom, hall
BOARD = 0.156                        # how wide a casing board is
LONG = 2.30                          # and the longest one, mitre and all
TX = 0.0006                          # metres in one texel of a board
W, H = 1024, 2048                    # the sheet: columns of board, two to a board (lower half, upper half)
COL = 256
HALF = LONG / 2
PENCIL = [0.78, 0.862, 0.931, 1.002, 1.068, 1.137, 1.20]
CUT = [1.60, 2.00]
WALL_CUT = 2.40


# ---------------------------------------------------------------- one board

def groove(u, v, at, lines, seed):
    """Cuts across the board. Returns depth (m) and the ring of paint they broke off.
    `lines`: (offset up, from, to across, width, depth, slant, bow)."""
    deep = np.zeros_like(u)
    chipped = np.zeros_like(u)
    for i, (off, a, b, wide, low, slant, bow) in enumerate(lines):
        t = np.clip((v - a) / (b - a), 0, 1)
        shake = (fbm(v, v * 0 + i, 0.011, 1.0, 3, seed + i) - 0.5) * 0.0022
        mid = at + off + slant * (v - (a + b) / 2) + bow * np.sin(t * math.pi) + shake
        # It bites, digs, and lifts out again; where the grain resists it jumps.
        ends = step(v, a - 0.001, a + 0.010) * step(v, b + 0.001, b - 0.022)
        bite = ends * (0.62 + 0.55 * fbm(v, v * 0 + i, 0.017, 1.0, 3, seed + 7 + i))
        half = wide * (0.35 + 0.65 * bite) * 0.5
        d = np.abs(u - mid)
        cut = np.clip(1 - d / np.maximum(half, 1e-5), 0, 1) ** 0.75 * low * bite
        deep = np.maximum(deep, cut)
        ragged = half + 0.0012 + 0.0042 * bite * fbm(u, v, 0.004, 0.009, 4, seed + 20 + i) ** 1.6
        chipped = np.maximum(chipped, step(d, ragged + 0.0002, ragged - 0.0002) * step(bite, 0.05, 0.2))
    return deep, chipped


def board(seed, lost, marks=False, shape=None):
    """A painted board as pictures: (colour linear, height m, roughness), rows are
    height from the floor up, columns across from the opening's edge."""
    n, m = int(round(LONG / TX)), COL
    u, v = np.meshgrid((np.arange(n) + 0.5) * TX, (np.arange(m) + 0.5) * BOARD / m, indexing="ij")
    warp = (fbm(u, v, 0.16, 0.05, 4, seed + 1) - 0.5) * 0.02
    # Wood: old softwood gone grey, the hard rings standing proud of the soft.
    ring = fbm(u, v + warp, 0.55, 0.006, 3, seed + 2, 0.6)
    fibre = fbm(u, v + warp * 0.6, 0.05, 0.0009, 3, seed + 3, 0.6)
    split = step(fbm(u, v + warp, 0.35, 0.011, 4, seed + 4), 0.34, 0.27)
    wood_h = ring * 0.0005 + fibre * 0.00028 - split * 0.0016
    grey = fbm(u, v, 0.2, 0.05, 4, seed + 5)
    wood = mix((0.118, 0.082, 0.054), (0.225, 0.19, 0.15), step(ring * 0.6 + fibre * 0.4, 0.3, 0.72))
    wood = mix(wood, wood * np.array((1.12, 0.92, 0.72)), step(grey, 0.62, 0.42) * 0.6)
    wood = wood * (1 - 0.7 * split[..., None])
    # Paint: three coats, each thinner than the last. It lets go along the grain, in slivers.
    edge = np.minimum(v, BOARD - v)
    drop = fbm(u, v + warp, 0.075, 0.013, 5, seed + 8, 0.58) * 0.55 + fbm(u, v, 0.3, 0.07, 3, seed + 9) * 0.45
    pull = lost(u, v) + 0.10 * step(edge, 0.010, 0.0) + 0.05 * split
    gone = step(drop - (0.635 - pull), 0.0, 0.007)                          # 1: down to the wood
    primer = step(drop - (0.605 - pull * 0.92), 0.0, 0.006)                # 1: top coat gone
    crack = fbm(u, v + warp * 1.5, 0.05, 0.0065, 4, seed + 11, 0.6)
    crack = np.abs(crack - 0.5) * 2
    fine = step(crack, 0.034, 0.004) * step(fbm(u, v, 0.12, 0.04, 3, seed + 12), 0.42, 0.6)
    lift = step(drop - (0.605 - pull * 0.92), -0.055, 0.0) * (1 - primer)     # the skin curls up before it breaks
    deep, chipped = np.zeros_like(u), np.zeros_like(u)
    if marks:
        flat = 0.114
        lo = 0.024
        # A first try, light and unsure, in the place where a pencil line would go.
        d1, c1 = groove(u, v, CUT[0], [(0.0, lo + 0.004, lo + 0.083, 0.0042, 0.0021, 0.035, 0.0012), (-0.0085, lo + 0.019, lo + 0.068, 0.0030, 0.0013, 0.05, 0.0006),
                                       (0.0078, lo + 0.033, lo + 0.080, 0.0024, 0.0009, 0.02, 0.0)], seed + 40)
        # Then it knew how.
        d2, c2 = groove(u, v, CUT[1], [(0.0, lo - 0.004, lo + 0.106, 0.0066, 0.0048, -0.03, 0.002), (0.0165, lo + 0.021, lo + 0.101, 0.0054, 0.0040, -0.055, 0.0015),
                                       (-0.0150, lo + 0.028, lo + 0.097, 0.0048, 0.0034, 0.004, 0.001), (0.0310, lo + 0.046, lo + 0.091, 0.0034, 0.0019, -0.07, 0.0)], seed + 60)
        deep, chipped = np.maximum(d1, d2), np.maximum(c1, c2)
        # The little upright tick that ends every pencil line is there as well.
        for at, a, b, wide, low in [(CUT[0], 0.014, 0.017, 0.0034, 0.0015), (CUT[1], 0.013, 0.019, 0.0046, 0.0030)]:
            dist, t = seg_dist(u, v, (at - a, lo + 0.001), (at + b, lo + 0.004))
            k = step(t, 0.0, 0.15) * step(t, 1.0, 0.7)
            deep = np.maximum(deep, np.clip(1 - dist / (wide * 0.5), 0, 1) ** 0.75 * low * k)
            chipped = np.maximum(chipped, step(dist, wide * 0.5 + 0.0022, wide * 0.5 + 0.0016) * step(k, 0.1, 0.4))
        gone = np.maximum(gone, chipped)
        primer = np.maximum(primer, step(chipped + 0.0 * u, 0.4, 0.6))
    coat = 1 - gone
    tone = fbm(u, v, 0.45, 0.2, 4, seed + 14)
    top = mix((0.43, 0.405, 0.325), (0.50, 0.485, 0.42), tone)
    top = mix(top, top * np.array((0.86, 0.80, 0.66)), step(fbm(u, v, 0.24, 0.018, 4, seed + 15), 0.5, 0.75) * 0.8)     # nicotine, runs
    under = mix((0.235, 0.265, 0.215), (0.30, 0.32, 0.265), fbm(u, v, 0.08, 0.03, 3, seed + 16))
    brush = fbm(u, v, 0.09, 0.0011, 2, seed + 17)
    paint = mix(top * (0.93 + 0.14 * brush[..., None]), under, primer)
    paint = paint * (1 - 0.62 * fine[..., None])
    col = mix(paint, wood, gone)
    height = np.where(gone > 0.5, wood_h, wood_h * 0.25 + 0.00075 - primer * 0.00032 + brush * 0.00006 + lift * 0.0011 - fine * 0.0004) - deep
    # Freshly broken edges are pale, the foot of the step holds dirt.
    rim = np.clip((np.abs(np.gradient(coat, axis=1)) + np.abs(np.gradient(coat, axis=0))) * 1.6, 0, 1)
    col = mix(col, col * 0.52, rim * gone)
    col = mix(col, np.minimum(col * 1.22, 0.62), rim * coat * 0.6)
    rough = 0.55 + 0.12 * tone + 0.33 * gone + 0.1 * fine
    if marks:
        # Cut wood was white once; since then it has browned and filled with dust.
        cut = step(deep, 0.0001, 0.0012)
        raw = mix((0.30, 0.215, 0.13), (0.155, 0.105, 0.065), step(deep, 0.0006, 0.0034)) * (0.75 + 0.5 * fibre[..., None])
        col = mix(col, raw, cut * 0.72)
        rough = rough * (1 - cut) + 0.95 * cut
        col, height = pencil(u, v, col, height, coat, seed)
    # Hands on the edge you push past, feet at the bottom, dust on every ledge.
    hand = step(v, 0.06, 0.0) * step(np.abs(u - 1.02), 0.36, 0.08) * (0.55 + 0.6 * fbm(u, v, 0.06, 0.03, 4, seed + 18))
    col = mix(col, col * np.array((0.62, 0.55, 0.44)), np.clip(hand, 0, 1) * 0.75 * (0.25 if marks else 1.0))
    kick = step(u + 0.12 * fbm(u, v, 0.05, 0.02, 4, seed + 19), 0.34, 0.06)
    col = mix(col, col * np.array((0.50, 0.45, 0.36)), kick * 0.85)
    film = fbm(u, v, 0.03, 0.03, 5, seed + 21, 0.65)
    col = col * (0.84 + 0.24 * film[..., None])
    return col, height, rough


def pencil(u, v, col, height, coat, seed):
    """Seven lines, seven ticks, seven scribbles that were a date once. Soft graphite,
    pressed on by a grown-up hand; the oldest is nearly gone."""
    rng = np.random.default_rng(1967)
    ink = np.zeros_like(u)
    press = np.zeros_like(u)
    tooth = 0.45 + 0.75 * fbm(u, v, 0.0016, 0.0012, 3, seed + 71, 0.7)
    lo = 0.024
    for i, at in enumerate(PENCIL):
        slant = rng.uniform(-0.03, 0.045)
        a, b = lo + rng.uniform(0.0, 0.006), lo + rng.uniform(0.074, 0.094)
        mid = at + slant * (v - (a + b) / 2) + (fbm(v, v * 0 + i, 0.05, 1.0, 2, seed + 80 + i) - 0.5) * 0.0024
        fade = 0.62 + 0.38 * i / 6
        # Drawn twice, along the top of a book laid on the child's head.
        for off, k in ((0.0, 1.0), (rng.uniform(0.0006, 0.0014), 0.7)):
            d = np.abs(u - mid - off - (v - a) * rng.uniform(-0.006, 0.01))
            ends = step(v, a, a + 0.004) * step(v, b, b - 0.012)
            ink = np.maximum(ink, step(d, 0.00115, 0.00045) * ends * k * fade)
        dist, _ = seg_dist(u, v, (at - 0.0085, a + 0.004), (at + 0.0095, a + 0.0055 + rng.uniform(-0.001, 0.002)))
        ink = np.maximum(ink, step(dist, 0.0011, 0.0004) * fade)
        # What was written beside it: too rubbed to read.
        x = a + 0.036 + rng.uniform(0, 0.006)
        p = (at + 0.0075, x)
        for _ in range(rng.integers(9, 13)):
            q = (at + 0.0045 + rng.uniform(0.0, 0.0085), p[1] + rng.uniform(0.0008, 0.0046))
            dist, _ = seg_dist(u, v, p, q)
            ink = np.maximum(ink, step(dist, 0.00075, 0.0003) * fade * 0.72 * (0.55 + 0.45 * rng.random()))
            p = q
    rubbed = step(fbm(u, v, 0.05, 0.02, 4, seed + 73), 0.72, 0.5)
    ink = np.clip(ink * tooth * (0.45 + 0.55 * rubbed), 0, 1) * coat
    col = mix(col, (0.135, 0.132, 0.122), ink * 0.62)      # rubbed by every sleeve that went past
    return col, height - ink * 0.00034                  # but a hard pencil dents soft paint, and that stays


HEIGHTS = {}


def sheet():
    """Two boards side by side, each folded in half: lower half left, upper half right."""
    marked = board(3, lambda u, v: 0.055 * step(u, 0.62, 0.0) - 0.075 * step(np.abs(u - 1.0), 0.42, 0.26) - 0.02 * step(np.abs(u - 1.8), 0.4, 0.3), True)
    plain = board(11, lambda u, v: 0.05 * step(u, 0.75, 0.0) + 0.03 * step(v, 0.05, 0.0) + 0.02)
    HEIGHTS["marked"] = marked[1]
    n = marked[0].shape[0]
    col = np.zeros((H, W, 3))
    nor = np.zeros((H, W, 3)) + np.array((0.5, 0.5, 1.0))
    arm = np.zeros((H, W, 3)) + np.array((1.0, 0.8, 0.0))
    for k, (c, h, r) in enumerate((marked, plain)):
        nn = normal(h, TX, BOARD / COL) * 0.5 + 0.5
        soft = h - blur(h, 9)
        ao = np.clip(1.0 + soft * 420, 0.35, 1.0)
        for half in range(2):
            i0 = half * (n // 2)
            rows = np.arange(H) + i0 - (H - n // 2) // 2
            rows = np.clip(rows, 0, n - 1)
            x = (k * 2 + half) * COL
            col[:, x:x + COL] = c[rows]
            nor[:, x:x + COL] = nn[rows]
            arm[:, x:x + COL, 0] = ao[rows]
            arm[:, x:x + COL, 1] = r[rows]
    save("frame_diff.jpg", srgb(col))
    save("frame_nor_gl.jpg", nor)
    save("frame_arm.jpg", arm)
    return n


def uv_of(which, up, across, n):
    """Where a point of a board is on the sheet. `up` in metres from the board's foot."""
    row = up / TX
    half = 0 if row < n / 2 else 1
    y = row - half * (n // 2) + (H - n // 2) // 2
    x = (which * 2 + half) * COL + np.clip(across / BOARD, 0.004, 0.996) * COL
    return (x / W, y / H)


# ---------------------------------------------------------------- the last mark, in the wall

SCAR = (0.44, 0.22)


def scar():
    """Above the door head, where nobody could reach without steps. Paper torn, plaster cut."""
    h, w = 512, 1024
    u, v = np.meshgrid((np.arange(h) + 0.5) / h * SCAR[1], (np.arange(w) + 0.5) / w * SCAR[0], indexing="ij")
    mid = SCAR[1] * 0.52
    lines = [(0.0, 0.055, 0.352, 0.0100, 0.0065, -0.045, 0.004), (0.026, 0.092, 0.372, 0.0085, 0.0055, -0.075, 0.003),
             (-0.024, 0.104, 0.330, 0.0082, 0.0050, -0.02, 0.003), (0.050, 0.150, 0.318, 0.0055, 0.0030, -0.10, 0.002)]
    deep, _ = groove(u, v, mid, lines, 90)
    d, t = seg_dist(u, v, (mid - 0.030, 0.064), (mid + 0.034, 0.074))
    deep = np.maximum(deep, np.clip(1 - d / 0.0042, 0, 1) ** 0.75 * 0.0048 * step(t, 0, 0.12) * step(t, 1, 0.75))
    cutaway = (deep > 0.0002).astype(float)
    below = np.maximum(cutaway, np.roll(cutaway, -22, 0) * 0.8)          # torn paper hangs, and then falls: more is gone under a cut
    near = np.clip(blur(below, 21) * 2.6, 0, 1)
    # The paper came away in tongues, along the cuts and a little below them.
    e = near * 1.15 + (fbm(u, v, 0.016, 0.026, 5, 95, 0.6) - 0.5) * 1.1 * step(near, 0.0, 0.25)
    torn = step(e, 0.44, 0.47)
    backing = step(e, 0.20, 0.23) * (1 - torn)
    plaster = mix((0.27, 0.245, 0.20), (0.40, 0.375, 0.32), fbm(u, v, 0.012, 0.012, 5, 97, 0.65))
    plaster = plaster * (1 - 0.72 * step(deep, 0.0008, 0.0042)[..., None])
    grit = fbm(u, v, 0.0016, 0.0016, 3, 98, 0.7)
    col = mix(mix((0.27, 0.205, 0.125), (0.34, 0.27, 0.175), grit), plaster * (0.8 + 0.4 * grit[..., None]), torn)
    height = -deep - torn * 0.0006 + (grit - 0.5) * 0.0004 * torn
    alpha = np.clip(torn + backing, 0, 1)
    save("scar_diff.png", srgb(col), alpha)
    save("scar_nor_gl.png", normal(height, SCAR[1] / h, SCAR[0] / w) * 0.5 + 0.5)


# ---------------------------------------------------------------- the woodwork

class Mesh:
    def __init__(self):
        self.v, self.f, self.uv = [], [], []

    def quad(self, pts, uvs):
        k = len(self.v)
        self.v += pts
        self.f.append((k, k + 1, k + 2, k + 3))
        self.uv += uvs


# Across a board from the opening outwards: (distance, how proud it stands).
PROFILE = [(0.0, 0.0), (0.0, 0.019), (0.0025, 0.0225), (0.007, 0.0245), (0.0115, 0.0225), (0.0135, 0.0185), (0.0165, 0.018), (0.0195, 0.0215), (0.024, 0.0228),
           (0.052, 0.0228), (0.08, 0.0228), (0.108, 0.0228), (0.131, 0.0228), (0.1335, 0.0265), (0.138, 0.0315), (0.144, 0.0335), (0.150, 0.0325), (0.1545, 0.029), (0.156, 0.0245), (0.156, 0.0)]


def casing(m, which, place, length, mitre, n, rows=None, shift=0.0, flip=False, relief=None):
    """Sweep the profile up a board. `place(across, up, proud)` gives the game's point.
    `mitre`: 1 where the outer edge runs on past the inner at the top, (bottom, top)."""
    ups = rows if rows is not None else np.linspace(0, length, 7)
    prof = PROFILE
    if relief is not None:      # the flat of the marked board needs points of its own
        extra = [(a, 0.0228) for a in np.arange(0.028, 0.131, 0.0045)]
        prof = [p for p in PROFILE if not 0.026 < p[0] < 0.130] + extra
        head = prof.index(PROFILE[0])
        prof = [PROFILE[0], PROFILE[1]] + sorted([p for p in prof if p not in (PROFILE[0], PROFILE[1], PROFILE[-1])]) + [PROFILE[-1]]
    girth = [0.0]
    for p, q in zip(prof, prof[1:]):
        girth.append(girth[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    grid = []
    for y in ups:
        row = []
        for (a, p), g in zip(prof, girth):
            t = y / length
            up = (a * -mitre[0]) * (1 - t) + (length + a * mitre[1]) * t if rows is None else (y if y < length - 0.02 else y + a * mitre[1] * (y - (length - 0.02)) / 0.02)
            proud = p
            if relief is not None and 0.02 < a < 0.134:
                i, j = int(np.clip(up / TX, 0, relief.shape[0] - 1)), int(np.clip(a / BOARD * COL, 0, COL - 1))
                proud = p + min(relief[i, j] - 0.0006, 0.0) * (1.0 if relief[i, j] < -0.0004 else 0.0)
            su = np.clip(up + shift, 0.0, LONG - 0.002)
            row.append((place(a, up, proud), su, (BOARD - a) if flip else a))
        grid.append(row)
    for i in range(len(grid) - 1):
        for j in range(len(prof) - 1):
            c = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
            mid = (c[0][1] + c[2][1]) / 2
            uvs = []
            for p, su, a in c:
                # A strip never straddles the fold in the sheet.
                s = min(su, n / 2 * TX - 1e-5) if mid < n / 2 * TX else max(su, n / 2 * TX + 1e-5)
                uvs.append(uv_of(which, s, a, n))
            m.quad([V(*p) for p, _, _ in c], uvs)


def plank(m, which, corner, along, across, out, length, wide, thick, n, shift=0.0, cols=1):
    """A plain board: `corner` on the wall, its face looking `out`."""
    c, l, w, o = (np.array(q, float) for q in (corner, along, across, out))
    cuts = [0.0]
    fold = n / 2 * TX - shift
    cuts += [fold] if 0.01 < fold < length - 0.01 else []
    cuts.append(length)
    e = 0.002
    prof = [(0, 0), (0, thick - e), (e, thick), (wide - e, thick), (wide, thick - e), (wide, 0)]
    for a, b in zip(cuts, cuts[1:]):
        for (p0, h0), (p1, h1) in zip(prof, prof[1:]):
            mid = (a + b) / 2 + shift
            pts, uvs = [], []
            for s, p, h in ((a, p0, h0), (a, p1, h1), (b, p1, h1), (b, p0, h0)):
                q = c + l * s + w * p + o * h
                pts.append(V(*q))
                su = s + shift
                su = min(su, n / 2 * TX - 1e-5) if mid < n / 2 * TX else max(su, n / 2 * TX + 1e-5)
                uvs.append(uv_of(which, su, (p / wide) * BOARD if wide > BOARD else 0.034 + p, n))      # a lath is cut from a board, not a board pressed into a lath
            m.quad(pts, uvs)
    for s in (0.0, length):
        pts = [V(*(c + l * s + w * p + o * h)) for p, h in ((0, 0), (0, thick), (wide, thick), (wide, 0))]
        m.quad(pts, [uv_of(which, np.clip(s + shift, 0, LONG - 0.01) if s == 0 else np.clip(s + shift - 0.01, 0, LONG - 0.01), a, n) for a in (0.02, 0.02, 0.06, 0.06)])


# A skirting board from the floor up: (height, how proud it stands).
SKIRT = [(0.0, 0.019), (0.118, 0.019), (0.123, 0.0165), (0.131, 0.0155), (0.139, 0.011), (0.146, 0.006), (0.149, 0.0)]
# Each wall it runs along: from, to, out into the room.
RUNS = [((10.1, -0.8), (15.9, -0.8), (0, 1)), ((10.1, -0.8), (10.1, 4.5), (1, 0)), ((15.9, -0.8), (15.9, 4.5), (-1, 0)),
        ((10.1, 4.5), (X0 - 0.156, 4.5), (0, -1)), ((X1 + 0.156, 4.5), (15.9, 4.5), (0, -1)),
        ((10.3, 4.7), (X0 - 0.156, 4.7), (0, 1)), ((X1 + 0.156, 4.7), (15.9, 4.7), (0, 1)), ((15.9, 4.7), (15.9, 7.9), (-1, 0)),
        ((10.3, 4.7), (10.3, 6.04), (1, 0)), ((10.3, 7.46), (10.3, 7.9), (1, 0)), ((12.26, 7.9), (15.9, 7.9), (0, -1)), ((10.3, 7.9), (10.84, 7.9), (0, -1))]


def skirting(m, n, bedroom):
    rng = np.random.default_rng(4)
    for a, b, out in RUNS:
        if (max(a[1], b[1]) < 4.6) != bedroom:
            continue
        a, b = np.array(a, float), np.array(b, float)
        whole = np.linalg.norm(b - a)
        d = (b - a) / whole
        at = 0.0
        while at < whole - 0.01:
            # Boards were as long as the shop had them; the joints have opened since.
            run = min(rng.uniform(0.85, 1.1), whole - at)
            shift = rng.choice([0.03, n / 2 * TX + 0.02])
            tilt, lift = rng.uniform(0, 0.004), rng.uniform(0, 0.005)
            for (y0, p0), (y1, p1) in zip(SKIRT, SKIRT[1:]):
                pts, uvs = [], []
                for s, y, p in ((at, y0, p0), (at, y1, p1), (at + run - 0.0015, y1, p1), (at + run - 0.0015, y0, p0)):
                    q = a + d * s + np.array(out) * (p + tilt * (s - at) / run)
                    pts.append(V(q[0], UP + y + lift, q[1]))
                    uvs.append(uv_of(1, s - at + shift, y * 1.02, n))
                m.quad(pts, uvs)
            at += run


def jamb(m, n, rel, rows):
    """The inside of the frame on the lock side, from the bedroom's edge to the stop: the marked board."""
    acrosses = [0.0, 0.002] + list(np.arange(0.014, 0.128, 0.0045)) + [0.132]
    grid = []
    for y in rows:
        row = []
        for a in acrosses:
            i, j = int(np.clip(y / TX, 0, rel.shape[0] - 1)), int(np.clip(a / BOARD * COL, 0, COL - 1))
            deep = min(rel[i, j] - 0.0006, 0.0) if rel[i, j] < -0.0004 and 0.02 < a < 0.128 else 0.0
            row.append((V(X1 - 0.006 - deep + (0.002 if a == 0.0 else 0.0), UP + y, ZB + a), np.clip(y, 0.0, LONG - 0.002), a))
        grid.append(row)
    for i in range(len(grid) - 1):
        for j in range(len(acrosses) - 1):
            c = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
            low = (c[0][1] + c[2][1]) / 2 < n / 2 * TX
            m.quad([p for p, _, _ in c], [uv_of(0, min(su, n / 2 * TX - 1e-5) if low else max(su, n / 2 * TX + 1e-5), a, n) for _, su, a in c])


def lining(m, n, bedroom):
    """The lining of the opening and the stop the door shuts against."""
    deep = ZH - ZB
    plank(m, 1, (X0 - 0.006, UP, ZB), (0, 1, 0), (0, 0, 1), (1, 0, 0), TOP, deep, 0.012, n, 0.05)
    if not bedroom:      # the bedroom's part of it is the marked board
        plank(m, 1, (X1 + 0.006, UP, 4.640), (0, 1, 0), (0, 0, 1), (-1, 0, 0), TOP, ZH - 4.640, 0.012, n, 0.12)
    plank(m, 1, (X0, UP + TOP + 0.006, ZB), (1, 0, 0), (0, 0, 1), (0, -1, 0), X1 - X0, deep, 0.012, n, 0.7)
    for x, s in ((X0 + 0.004, 1), (X1 - 0.004, -1)):
        plank(m, 1, (x, UP, 4.632), (0, 1, 0), (0, 0, 1), (s, 0, 0), TOP, 0.034, 0.010, n, 0.15)
    plank(m, 1, (X0, UP + TOP - 0.004, 4.632), (1, 0, 0), (0, 0, 1), (0, -1, 0), X1 - X0, 0.034, 0.010, n, 0.3)


def build(n):
    m = Mesh()
    rel = HEIGHTS["marked"]
    fold = n / 2 * TX
    rows = sorted(set([0.0, 0.35, 0.7, fold, 1.35, TOP - 0.02, TOP] + list(np.arange(CUT[0] - 0.024, CUT[0] + 0.026, 0.0012)) + list(np.arange(CUT[1] - 0.036, CUT[1] + 0.046, 0.0012))))
    # Bedroom side.
    jamb(m, n, rel, rows)
    casing(m, 1, lambda a, y, p: (X1 + a, UP + y, ZB - p), TOP, (0, 1), n, shift=0.06)
    casing(m, 1, lambda a, y, p: (X0 - a, UP + y, ZB - p), TOP, (0, 1), n)
    casing(m, 1, lambda a, y, p: (X0 + y, UP + TOP + a, ZB - p), X1 - X0, (1, 1), n, shift=0.32, flip=True)
    lining(m, n, True)
    skirting(m, n, True)
    bed = solid(m, "frame_bed")
    m = Mesh()
    # Hall side.
    casing(m, 1, lambda a, y, p: (X1 + a, UP + y, ZH + p), TOP, (0, 1), n, shift=0.04, flip=True)
    casing(m, 1, lambda a, y, p: (X0 - a, UP + y, ZH + p), TOP, (0, 1), n, shift=0.1)
    casing(m, 1, lambda a, y, p: (X0 + y, UP + TOP + a, ZH + p), X1 - X0, (1, 1), n, shift=0.9)
    lining(m, n, False)
    skirting(m, n, False)
    return [bed, solid(m, "frame_hall")]


def solid(m, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata(m.v, [], m.f)
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.array(m.uv, np.float32).ravel())
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    # Each board on its own: face it outwards.
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    outwards(ob)
    return ob


def outwards(ob):
    """recalc_face_normals guesses for open shells; ask each island where its wall is."""
    me = ob.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    seen = set()
    for f in bm.faces:
        if f in seen:
            continue
        isle, todo = [], [f]
        seen.add(f)
        while todo:
            g = todo.pop()
            isle.append(g)
            for e in g.edges:
                for q in e.link_faces:
                    if q not in seen:
                        seen.add(q)
                        todo.append(q)
        pts = [g.calc_center_median() for g in isle]
        mid = sum(pts, Vector()) / len(pts)
        # Volume-ish test against a point inside the wall behind it.
        inside = Vector((min(max(mid.x, X0 - 0.08), X1 + 0.08), -(ZB + ZH) / 2, min(mid.z, UP + TOP + 0.08)))
        if X0 + 0.02 < mid.x < X1 - 0.02 and mid.z > UP + TOP - 0.03:
            inside = Vector((mid.x, mid.y, UP + TOP + 0.1))
        elif abs(mid.y + (ZB + ZH) / 2) < 0.09:
            inside = Vector((X0 - 0.1 if mid.x < 12 else X1 + 0.1, mid.y, mid.z))
        if max(v.co.z for g in isle for v in g.verts) < UP + 0.17:      # skirting: into the room it runs round
            wide = [max(v.co[i] for g in isle for v in g.verts) - min(v.co[i] for g in isle for v in g.verts) for i in (0, 1)]
            i = 0 if wide[0] < wide[1] else 1
            inside = mid.copy()
            inside[i] += 0.2 if mid[i] > (13.0 if i == 0 else (-1.85 if -mid.y < 4.6 else -6.3)) else -0.2
        vote = sum(g.normal.dot(c - inside) * g.calc_area() for g, c in zip(isle, pts))
        if vote < 0:
            bmesh.ops.reverse_faces(bm, faces=isle)
    bm.to_mesh(me)
    bm.free()


def dress(ob, files, alpha=False):
    mat = bpy.data.materials.new(files)
    mat.use_nodes = True
    t = mat.node_tree
    b = t.nodes['Principled BSDF']
    ext = "png" if alpha else "jpg"

    def tex(kind, space):
        q = t.nodes.new('ShaderNodeTexImage')
        q.image = bpy.data.images.load(os.path.join(OUT, "%s_%s.%s" % (files, kind, ext)))
        q.image.colorspace_settings.name = space
        return q
    d = tex("diff", 'sRGB')
    t.links.new(d.outputs[0], b.inputs['Base Color'])
    if alpha:
        t.links.new(d.outputs[1], b.inputs['Alpha'])
        b.inputs['Roughness'].default_value = 0.95
    else:
        s = t.nodes.new('ShaderNodeSeparateColor')
        t.links.new(tex("arm", 'Non-Color').outputs[0], s.inputs[0])
        t.links.new(s.outputs[1], b.inputs['Roughness'])
    k = t.nodes.new('ShaderNodeNormalMap')
    t.links.new(tex("nor_gl", 'Non-Color').outputs[0], k.inputs['Color'])
    t.links.new(k.outputs[0], b.inputs['Normal'])
    ob.data.materials.clear()
    ob.data.materials.append(mat)


sc = reset()
n = sheet()
scar()
if not A.maps:
    obs = build(n)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        print("%s: %d tris" % (ob.name, len(ob.data.polygons)))
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "frame.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_yup=True, export_apply=True)
    if A.look:
        for ob in obs:
            dress(ob, "frame")
        # A stand-in for the wall, and the cut above the head.
        bpy.ops.mesh.primitive_plane_add(size=1)
        wall = bpy.context.object
        wall.data.vertices[0].co, wall.data.vertices[1].co = V(10, UP, ZB), V(16, UP, ZB)
        wall.data.vertices[2].co, wall.data.vertices[3].co = V(10, UP + 3, ZB), V(16, UP + 3, ZB)
        g = bpy.data.materials.new("g")
        g.use_nodes = True
        g.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0.36, 0.34, 0.27, 1)
        g.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
        wall.data.materials.append(g)
        wall.data.polygons[0].flip()
        me = bpy.data.meshes.new("scar")
        cx, cy = 12.02, UP + WALL_CUT + 0.0
        me.from_pydata([V(cx + SCAR[0] / 2, cy - SCAR[1] / 2, ZB - 0.0015), V(cx - SCAR[0] / 2, cy - SCAR[1] / 2, ZB - 0.0015), V(cx - SCAR[0] / 2, cy + SCAR[1] / 2, ZB - 0.0015), V(cx + SCAR[0] / 2, cy + SCAR[1] / 2, ZB - 0.0015)], [], [(0, 1, 2, 3)])
        me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        s = bpy.data.objects.new("scar", me)
        sc.collection.objects.link(s)
        dress(s, "scar", True)
        L = lambda f: os.path.join(A.look, f)
        look(L("frame_far.jpg"), (12.35, UP + 1.6, 3.0), (12.55, UP + 1.55, ZB), 24, (640, 860), 24)
        look(L("frame_pencil.jpg"), (12.18, UP + 1.25, ZH + 0.30), (12.59, UP + 1.00, ZB + 0.06), 32, (640, 640), 24)
        look(L("frame_cut.jpg"), (12.15, UP + 1.75, ZH + 0.25), (12.59, UP + 1.80, ZB + 0.06), 32, (640, 640), 24)
        look(L("frame_wall.jpg"), (12.1, UP + 1.7, ZB - 1.1), (12.15, UP + 2.3, ZB), 32, (640, 640), 24)
