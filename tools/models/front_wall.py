"""The clinic's street wall: sixty-year-old render on brick, as fifty wet years left it.

    FRONT_SCANS=<folder of 2k scans> blender -b --factory-startup -P tools/models/front_wall.py [-- --maps | --mesh]

Everything comes from a few causes, in order: where water gets over the roof's edge, off the sills and round
the canopy (`water`), what it loosened (paint, then render, down to brick), and what grew where it stays damp.
Heights, colours, streaks and shade are all worked out from those, on one sheet of 4 mm cells.

Writes assets/models/own/front/: wall.glb (2 m pieces, near and far) and wall_albedo.jpg, wall_normal.png,
wall_data.png (r sky it sees, g how wet, b moss) laid over the wall in metres.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_kit as kit
from front_kit import FACE, HIGH, LOW, PORCH, WIN, blur, smooth

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
S = kit.Sheet(4096, 1664, 0.004, (-0.15, -0.12))
x, y = S.x, S.y
rng = np.random.default_rng(61)
began = time.time()


def say(*a):
    print("%5.1f s" % (time.time() - began), *a, flush=True)


def blob(cx, cy, hw, hh):
    return np.exp(-((np.abs(x - cx) / hw) ** 2.4 + (np.abs(y - cy) / hh) ** 2.4))


def distance(mask, reach):
    """Metres to the nearest True cell, no further than `reach`."""
    r = int(math.ceil(reach / S.cell))
    n = mask.shape[1]
    idx = np.arange(n, dtype=np.int32)[None, :]
    left = np.maximum.accumulate(np.where(mask, idx, -10 ** 6), axis=1)
    right = np.minimum.accumulate(np.where(mask, idx, 10 ** 6)[:, ::-1], axis=1)[:, ::-1]
    row = np.minimum(np.minimum(idx - left, right - idx), r + 1).astype(np.float32) ** 2
    out = row.copy()
    for k in range(1, r + 1):
        np.minimum(out[k:], row[:-k] + k * k, out=out[k:])
        np.minimum(out[:-k], row[k:] + k * k, out=out[:-k])
    return np.minimum(np.sqrt(out) * S.cell, reach)


# ================================================================ causes

# Render that has come away down to the brick: x, y, half width, half height, strength.
TORN = [(6.52, 3.55, 0.26, 0.62, 2.6), (6.75, 2.75, 0.2, 0.2, 1.5), (2.78, 1.35, 0.13, 0.62, 2.5), (2.55, 0.45, 0.35, 0.28, 2.0), (0.62, 3.25, 0.34, 0.42, 2.7), (0.95, 2.75, 0.3, 0.16, 1.4), (6.45, 0.42, 0.42, 0.26, 2.2), (3.45, 4.5, 0.2, 0.5, 1.9),
        (0.3, 0.4, 0.4, 0.3, 2.0), (3.3, 6.1, 0.45, 0.22, 2.3), (6.1, 6.05, 0.35, 0.3, 2.4), (9.35, 0.5, 0.5, 0.36, 2.2), (9.6, 3.3, 0.5, 0.35, 1.8), (12.9, 2.6, 0.45, 0.8, 2.4), (10.1, 5.9, 0.5, 0.3, 2.0), (13.2, 5.6, 0.4, 0.6, 2.2), (15.7, 1.0, 0.3, 0.6, 2.2),
        (8.72, 3.72, 0.2, 0.18, 1.6), (6.95, 5.75, 0.16, 0.14, 1.6)]
# Here it has held, whatever the noise says.
SOUND = [(7.75, 3.25, 0.95, 0.45, 1.6), (4.75, 3.45, 0.9, 0.3, 1.0), (1.95, 3.2, 0.7, 0.5, 1.4), (5.6, 5.0, 0.35, 0.8, 1.1)]


def water():
    """Where it runs: every sill drips at its ends, the gutter is through in two places, the canopy sheds sideways."""
    runs = []
    for cx, sill, head in HIGH + LOW:
        for side in (-1, 1):
            runs.append((cx + side * 0.87, 0.075, sill - 0.02, sill - rng.uniform(1.3, 2.4), 1.0))
        for _ in range(5):
            runs.append((cx + rng.uniform(-0.75, 0.75), rng.uniform(0.02, 0.07), sill - 0.02, sill - rng.uniform(0.3, 1.3), rng.uniform(0.45, 0.9)))
    at = -0.1
    while at < 16.2:
        runs.append((at, rng.uniform(0.03, 0.16), 6.4, 6.4 - rng.uniform(0.3, 1.0) * rng.uniform(1.0, 4.2), rng.uniform(0.45, 0.95)))
        at += rng.uniform(0.16, 0.6)
    runs += [(2.98, 0.17, 6.4, -0.2, 1.15), (3.12, 0.06, 5.6, 1.5, 0.8), (6.22, 0.16, 5.3, -0.2, 1.1), (6.02, 0.08, 6.4, 3.4, 1.0), (2.72, 0.16, 3.0, -0.2, 1.1), (6.34, 0.14, 3.0, -0.2, 1.1), (3.3, 0.07, 2.84, 0.6, 0.6), (5.7, 0.08, 2.84, 0.4, 0.7),
             (9.2, 0.3, 6.4, 0.0, 0.8), (0.05, 0.14, 6.4, -0.2, 1.0), (15.8, 0.2, 6.4, -0.2, 1.0)]
    out = np.zeros((S.h, S.w), np.float32)
    sway = S.noise(1.6, 0.15, 11, sx=0.2, sy=1.0) * 0.028
    for cx, wide, top, foot, strength in runs:
        a = np.exp(-((x - cx + sway * (1 + 2 * wide)) / wide) ** 2) * smooth(y, foot, foot + 0.55 * (top - foot)) * smooth(y, top + 0.03, top)
        out = np.maximum(out, a * strength) + 0.18 * np.minimum(out, a * strength)
    # Water draws threads, not clouds.
    thread = S.noise(0.5, 0.008, 12, sx=1.0, sy=16.0, slope=0.55)
    return np.clip(out * (0.74 + 0.46 * thread), 0, 1.4), thread


wet, thread = water()
low = smooth(0.95 + 0.22 * S.noise(1.2, 0.05, 13, sx=1.0, sy=2.0) - y, 0.0, 0.95)          # splashed and sucked up from the ground
say("water")

broad = S.noise(1.7, 0.03, 21, slope=0.75)
grain = S.noise(0.12, 0.008, 22, slope=0.5)
v1, e1 = S.cells(0.095, 31, 0.16)
v2, e2 = S.cells(0.034, 32, 0.16)
v3, e3 = S.cells(0.21, 33, 0.18)

deep = 0.55 * S.noise(0.9, 0.012, 23, slope=0.8) + 0.5 * (v3 - 0.5) + 0.35 * wet + 0.5 * low - 2.3
for cx, cy, hw, hh, k in TORN:
    deep += k * blob(cx, cy, hw, hh)
for cx, cy, hw, hh, k in SOUND:
    deep -= k * blob(cx, cy, hw, hh)
lost = 0.62 * broad + 0.95 * (v1 - 0.5) + 0.5 * (v2 - 0.5) + 0.12 * grain + 1.15 * smooth(wet, 0.25, 0.9) + 0.9 * low + 0.45 * np.clip(deep + 1.6, -0.5, 2)
for w in HIGH + LOW:       # the edges of every opening let go first
    lost += 0.55 * np.exp(-((np.maximum(np.abs(x - w[0]) - WIN, 0) + np.maximum(np.maximum(w[1] - y, y - w[2]), 0)) / 0.09) ** 2)
lost -= np.quantile(lost, 0.60)
R, P = -deep, np.minimum(-lost, -deep * 4.0 - 0.1)       # > 0: still there
say("paint left %.2f, render left %.2f" % ((P > 0).mean(), (R > 0).mean()))


def cracks():
    """From the corners of the openings, and one right through from the roof."""
    c = np.full((S.h, S.w), 9.0, np.float32)
    starts = [(3.86, 5.62, 115, 0.75), (5.52, 5.62, 60, 0.7), (7.0, 5.62, 110, 0.8), (8.52, 5.6, 68, 0.75), (7.0, 3.86, 250, 1.4), (8.52, 3.86, 292, 1.2), (5.52, 3.88, 300, 0.75), (2.72, 3.88, 285, 1.4), (1.18, 3.9, 255, 1.3), (6.98, 2.46, 105, 1.4), (8.54, 2.46, 75, 1.3), (1.2, 2.46, 100, 1.3),
              (2.72, 2.46, 78, 1.3), (6.98, 0.9, 262, 1.0), (8.5, 0.9, 285, 1.0), (1.2, 0.9, 250, 0.9), (2.7, 0.9, 290, 0.9), (3.24, 2.72, 120, 1.0), (5.78, 2.72, 55, 1.2), (6.45, 6.35, 262, 3.2), (10.6, 5.6, 110, 0.7), (12.2, 3.9, 300, 1.6), (0.3, 6.2, 280, 2.6), (9.4, 2.9, 200, 1.0)]
    for cx, cy, head, length in starts:
        a = math.radians(head)
        px, py, turn = cx, cy, 0.0
        for k in range(int(length / 0.012)):
            turn = 0.9 * turn + rng.normal(0, 0.16)
            b = a + turn + 0.35 * math.sin(k * 0.13 + cx * 9)
            px, py = px + math.cos(b) * 0.012, py + math.sin(b) * 0.012
            i, j = int((px - S.lo[0]) / S.cell), int((py - S.lo[1]) / S.cell)
            if not (6 < i < S.w - 7 and 6 < j < S.h - 7):
                break
            wide = 0.0022 * (1 - k * 0.012 / length) + 0.0004
            box = (slice(j - 6, j + 7), slice(i - 6, i + 7))
            c[box] = np.minimum(c[box], np.hypot(x[:, box[1]] - px, y[box[0]] - py) / wide * 0.0022)
    return c


crack = cracks()
fine = np.maximum(np.exp(-(e1 / 0.0016) ** 2) * smooth(broad + 0.4 * grain, -0.5, 0.8), np.exp(-(e2 / 0.0012) ** 2) * smooth(broad, 0.3, 1.4))
split = np.exp(-(crack / 0.0034) ** 2)
say("cracks")

# ================================================================ heights, in metres from the face

mossy_c, mossy_h = kit.scan("worn_mossy_plasterwall")
brick_c, brick_h = kit.scan("red_brick_plaster_patch_02")
coat_c = kit.to_linear(kit.read(os.path.join(kit.TEX, "plastered_stone_wall_2k", "plastered_stone_wall_2k_diff.jpg")))
skim_c = kit.to_linear(kit.read(os.path.join(kit.TEX, "plastered_wall_2k", "plastered_wall_2k_diff.jpg")))
moss_c, moss_h = kit.scan("concrete_moss", 1024)
say("scans")
hb = S.tile(brick_h, 1.5, (0.4, 0.23))
hm = S.tile(mossy_h, 1.8, (0.7, 0.35))
hc = S.tile(kit.to_srgb(coat_c).mean(-1), 1.1, (0.2, 0.9))
hc -= hc.mean()

has_r, has_p = R > 0, P > 0
er = distance(~has_r, 0.05)       # on render: metres to its torn edge
eo = distance(has_r, 0.05)        # on brick: metres to the render round it
ep = distance(~has_p, 0.036)      # on paint: metres to its edge
eq = distance(has_p, 0.036)
swell = 0.0045 * S.noise(1.3, 0.25, 41) + 0.004 * smooth(S.noise(0.45, 0.1, 42) + wet, 0.7, 2.0)
curl = 0.0068 * np.exp(-ep / 0.010) * smooth(S.noise(0.16, 0.02, 43) + 0.5 * (v1 - 0.5), -0.3, 1.2)
top_paint = 0.0014 + swell + curl + 0.0010 * hm * 2 - 0.0012 * fine
top_render = -0.0022 + swell + 0.0085 * hc - 0.007 * np.exp(-er / 0.011) * (0.5 + 0.5 * smooth(grain, -1, 1)) + 0.0006 * grain
top_brick = -0.0245 + 0.030 * hb + 0.006 * np.exp(-eo / 0.02) * smooth(grain, -0.6, 0.8)
height = np.where(has_r, np.where(has_p, top_paint, top_render), top_brick).astype(np.float32)
height -= split * 0.006 * has_r
mossy = smooth(0.62 * wet + 0.72 * low + 0.24 * S.noise(0.35, 0.02, 44, slope=0.6) + 0.18 * np.exp(-eq / 0.012) * (1 - has_p) - 0.10 * thread, 0.62, 1.05)
mossy = np.maximum(mossy, split * smooth(wet + low, 0.3, 0.8) * 0.8)
mh = S.tile(moss_h, 0.42)
height += mossy * (0.0035 + 0.008 * mh)
say("heights")


def shade_of(h):
    """What a lip keeps from what lies under it, the light coming mostly from above."""
    out = np.zeros_like(h)
    for k in (1, 2, 3, 5, 8, 13, 21):
        for dx, dy, w in ((0, k, 1.0), (k // 2, k, 0.6), (-(k // 2), k, 0.6), (k, 0, 0.35), (-k, 0, 0.35)):
            run = math.hypot(dx, dy) * S.cell
            up = (np.roll(h, (-dy, -dx), (0, 1)) - h) / run
            out = np.maximum(out, np.clip(up, 0, 2.0) * w)
    return 1.0 / (1.0 + 1.5 * out)


shade = shade_of(height + 0.0)


def ivy_over(px, py):
    """How thick the ivy hangs in front of a place on the wall (front_ivy.py plants it to match)."""
    edge = 9.05 + 0.28 * np.sin(py * 1.7 + 0.6) + 0.16 * np.sin(py * 4.1) - 0.35 * smooth(py, 5.4, 6.4)
    return smooth(px, edge - 0.15, edge + 0.55) * (1 - smooth(px, 11.0, 12.0))


def colour():
    m = lambda c: c / c.mean((0, 1))
    # The same scan laid twice, at two sizes, each where a slow noise picks it: no repeat to find.
    pick = smooth(S.noise(0.9, 0.1, 56), -0.35, 0.35)[..., None]
    pm = np.clip(S.tile(m(mossy_c), 1.8, (0.7, 0.35)) * (1 - pick) + S.tile(m(mossy_c), 2.37, (1.33, 1.1)) * pick, 0.15, 2.4)
    ps = np.clip(S.tile(m(skim_c), 1.35, (0.1, 0.6)), 0.3, 1.8)
    pc = np.clip(S.tile(m(coat_c), 1.1, (0.2, 0.9)), 0.2, 2.6)
    gray = lambda a, k: a.mean(-1, keepdims=True) * (1 - k) + a * k
    v = lambda r, g, b: np.array([r, g, b], np.float32)
    mix = lambda a, b, t: a + (b - a) * t[..., None]
    # The last coat of paint: a pale green lime wash, bleached where rain washes it, gone olive where it stays damp.
    tone = S.noise(2.4, 0.12, 51, slope=0.8)
    spots = S.noise(0.22, 0.012, 52, slope=0.4)
    paint = mix(np.broadcast_to(v(0.248, 0.260, 0.188), (S.h, S.w, 3)), v(0.425, 0.418, 0.340), smooth(tone + 0.35 * spots, -0.7, 1.3))
    paint = mix(paint, v(0.128, 0.142, 0.074), 0.75 * smooth(0.6 * low + 0.45 * wet + 0.3 * tone + 0.22 * spots, 0.35, 1.2))
    paint = paint * (0.35 + 0.65 * gray(pm, 0.4)) * (0.90 + 0.2 * v1[..., None])
    paint *= (1 - 0.5 * fine[..., None])
    # Under it, older coats: cream and ochre; under those, sand and lime.
    old = S.noise(1.1, 0.05, 53, slope=0.7)
    under = mix(np.broadcast_to(v(0.385, 0.345, 0.250), (S.h, S.w, 3)), v(0.295, 0.215, 0.128), smooth(old + 0.3 * spots, 0.1, 1.4)) * ps
    bare = mix(np.broadcast_to(v(0.205, 0.172, 0.118), (S.h, S.w, 3)), v(0.29, 0.252, 0.182), smooth(spots, -0.8, 1.4)) * (0.25 + 0.75 * gray(pc, 0.5))
    skim_left = smooth(0.7 * old + 0.8 * (v2 - 0.5) + 0.5 * (v1 - 0.5) - 0.8 * smooth(eq, 0.0, 0.036) - 0.7 * wet - 0.6 * low + 0.28 * grain + 0.75, -0.06, 0.06)
    under = mix(bare, under, skim_left)
    rim = np.exp(-er / 0.008)
    under = mix(under, v(0.30, 0.268, 0.205) * (0.6 + 0.4 * pc), 0.65 * rim)                 # fresh sand where it broke
    bricks = np.clip(S.tile(brick_c, 1.5, (0.4, 0.23)), 0, 1)
    bricks = (bricks * 0.62 + bricks.mean(-1, keepdims=True) * v(0.42, 0.36, 0.30)) * 0.62
    col = np.where(has_r[..., None], np.where(has_p[..., None], paint, under), bricks)
    # Dust and lime below each tear; then the black: soot and algae where water runs.
    col = mix(col, v(0.30, 0.275, 0.215), 0.22 * has_p * smooth(spots, 0.2, 1.6))
    line = 0.5 + 0.5 * np.tanh(thread * 1.1)
    broad_dirt = smooth(0.50 * S.noise(2.2, 0.08, 55, sx=1.0, sy=2.6, slope=0.8) + 1.35 * np.exp(-np.maximum(6.34 - y, 0) / 0.42) + 0.55 * wet + 0.25 * low + 0.16 * thread, -0.15, 1.25)
    col = col * (1 - broad_dirt[..., None] * v(0.60, 0.57, 0.68))
    run = np.clip(wet, 0, 1) ** 1.2 * (0.45 + 0.55 * line)
    col = col * (1 - run[..., None] * v(0.50, 0.46, 0.55))
    ink = np.clip(np.clip(wet - 0.12, 0, 1) ** 1.5 * (0.15 + 1.05 * line) * (0.75 + 0.25 * np.tanh(spots)), 0, 1)
    col = mix(col, v(0.026, 0.027, 0.018) + col * 0.14, 0.92 * ink)
    # Tide marks: dirt left where a run dries out.
    tide = smooth(wet, 0.12, 0.26) * smooth(wet, 0.42, 0.28)
    col = col * (1 - 0.28 * (tide * smooth(spots, -0.5, 1.0))[..., None] * v(0.7, 0.85, 1.2))
    # Rust down from the sign's hooks, the brackets and the bars.
    for cx, cy, wide, long in ((6.55, 3.2, 0.018, 0.8), (8.55, 3.2, 0.02, 0.9), (6.12, 4.45, 0.02, 0.5), (6.12, 2.55, 0.022, 0.6), (6.14, 1.1, 0.02, 0.6), (3.02, 4.5, 0.02, 0.6), (7.2, 0.9, 0.018, 0.4), (2.4, 0.92, 0.02, 0.5), (1.4, 0.92, 0.015, 0.35)):
        a = np.exp(-((x - cx - 0.012 * thread) / wide) ** 2) * smooth(y, cy - long, cy) * (y < cy) * smooth(thread, -1.2, 0.6)
        col = mix(col, v(0.135, 0.052, 0.018) * (0.7 + 0.5 * v2[..., None]), 0.75 * a)
    # Green film low down, moss where it never dries.
    film = smooth(0.8 * low + 0.35 * wet + 0.22 * spots, 0.42, 1.1) * 0.62
    col = mix(col, col * v(0.42, 0.47, 0.20) + v(0.010, 0.013, 0.003), film)
    mc = np.clip(S.tile(moss_c / moss_c.mean(), 0.42), 0.2, 2.6)
    lush = mix(np.broadcast_to(v(0.030, 0.036, 0.011), (S.h, S.w, 3)), v(0.072, 0.074, 0.021), smooth(S.noise(0.6, 0.02, 54), -0.6, 1.2))
    col = mix(col, lush * mc.mean(-1, keepdims=True) * (0.45 + 1.1 * smooth(mh, -0.25, 0.25)[..., None]), smooth(mossy, 0.12, 0.6))
    # Earth thrown up by the rain.
    col = mix(col, v(0.055, 0.044, 0.030), 0.7 * smooth(0.30 + 0.09 * spots - y, 0.0, 0.32))
    col = mix(col, v(0.012, 0.011, 0.009), split * has_r * 0.9)
    # Two great tides over the whole face: brown where the gutters failed, bleached where rain still beats on it.
    tide2 = S.noise(3.0, 0.25, 57, sx=1.3, sy=0.8, slope=0.9)
    col = col * (1 - 0.46 * smooth(tide2 + 0.35 * spots + 0.3 * thread, 0.1, 1.7)[..., None] * v(0.85, 0.92, 1.12)) * (1 + 0.10 * smooth(tide2, -0.2, -1.6))[..., None]
    return col * v(0.93, 0.925, 0.89) * shade[..., None]


def big_shade():
    """Under the canopy, the eaves, the sills and behind the ivy: worked out coarsely, it is soft."""
    k = 8
    gx, gy = np.meshgrid(x[0, k // 2::k], y[k // 2::k, 0])
    pts = np.stack([gx.ravel(), gy.ravel(), np.full(gx.size, FACE)], 1)
    boxes = kit.OVER + [((c - 0.92, s - 0.1, FACE), (c + 0.92, s, FACE + 0.14)) for c, s, _ in HIGH + LOW] + [((6.27, 2.8, FACE + 0.05), (8.83, 3.3, FACE + 0.09))]
    v = kit.sky(pts, np.broadcast_to([0, 0, 1.0], pts.shape), boxes).reshape(gx.shape)
    v = v * (1 - 0.72 * ivy_over(gx, gy))
    v = np.pad(v, 1, mode="edge")
    u, w = np.clip((np.arange(S.w) + 0.5) / k + 0.5, 0, gx.shape[1] + 0.99), np.clip((np.arange(S.h) + 0.5) / k + 0.5, 0, gx.shape[0] + 0.99)
    i, j = u.astype(int), w.astype(int)
    f, g = (u - i)[None], (w - j)[:, None]
    return (v[j][:, i] * (1 - f) + v[j][:, i + 1] * f) * (1 - g) + (v[j + 1][:, i] * (1 - f) + v[j + 1][:, i + 1] * f) * g


def maps():
    col = colour()
    say("colour, mean", col.reshape(-1, 3).mean(0).round(3))
    kit.write_jpg(os.path.join(kit.OUT, "wall_albedo.jpg"), kit.to_srgb(col[::-1]), 2)
    h = height + 0.0011 * hm * has_p * 2
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * S.cell)
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * S.cell)
    ln = np.sqrt(1 + gx * gx + gy * gy)
    kit.write_png(os.path.join(kit.OUT, "wall_normal.png"), np.stack([-gx / ln * 0.5 + 0.5, -gy / ln * 0.5 + 0.5, 1 / ln * 0.5 + 0.5], -1)[::-1])
    half = lambda a: a.reshape(S.h // 2, 2, S.w // 2, 2).mean((1, 3))
    kit.write_png(os.path.join(kit.OUT, "wall_data.png"), np.stack([half(big_shade()), half(np.clip(wet * 0.8 + low * 0.35, 0, 1)), half(mossy)], -1)[::-1])
    for name, normal in (("wall_albedo.jpg", False), ("wall_normal.png", True), ("wall_data.png", False)):
        kit.stub(os.path.join(kit.OUT, name), normal)
    say("maps")


# ================================================================ the mesh

HOLES = [(c - WIN, s, c + WIN, h) for c, s, h in LOW + HIGH] + [(PORCH[0], -0.3, PORCH[1], PORCH[2])]
CUTS = [-0.1, 1.95, 4.5, 6.6, 8.6, 10.6, 12.6, 14.35, 16.1]


def at(field, px, py):
    i = np.clip(((px - S.lo[0]) / S.cell).astype(int), 0, S.w - 1)
    j = np.clip(((py - S.lo[1]) / S.cell).astype(int), 0, S.h - 1)
    return field[j, i]


def rows(mask, gap, off, least):
    """Two rows of points either side of every torn edge: on top of the sheet, and below it."""
    m = mask.copy()
    m[0], m[-1], m[:, 0], m[:, -1] = -1, -1, -1, -1
    up, down = [], []
    for c in kit.contours(blur(m, 0.8)):
        if abs(kit.area(c)) * S.cell ** 2 < least:
            continue
        c = c * S.cell + np.array(S.lo) + S.cell * 0.5
        d = np.hypot(*(np.roll(c, -1, 0) - c).T)
        run = np.concatenate([[0], np.cumsum(d)])
        n = max(int(run[-1] / gap), 4)
        s = np.linspace(0, run[-1], n, endpoint=False)
        cc = np.concatenate([c, c[:1]])
        q = np.stack([np.interp(s, run, cc[:, 0]), np.interp(s, run, cc[:, 1])], 1)
        t = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        t /= np.maximum(np.hypot(t[:, 0], t[:, 1])[:, None], 1e-9)
        nrm = np.stack([-t[:, 1], t[:, 0]], 1)         # towards the sheet
        up.append(q + nrm * off)
        down.append(q - nrm * off)
    return (np.concatenate(up), np.concatenate(down)) if up else (np.zeros((0, 2)), np.zeros((0, 2)))


def mesh():
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    top_all = np.where(has_p, top_paint, top_render)
    soft_top, soft_low = blur(np.where(has_p, top_paint, 0.0009 + swell), 1.0), blur(top_render, 1.0)
    parts = []
    total = {}
    for lod, (pr, pp, step, brick_step, least) in {"near": (0.011, 0.013, 0.07, 0.017, 0.0009), "far": (0.034, 0.0, 0.33, 0.0, 0.012)}.items():
        P0, Z0 = [], []
        a, b = rows(R, pr, 0.0045 if lod == "near" else 0.006, least)
        P0 += [a, b]
        Z0 += [at(soft_low, *a.T) - (0.001 if lod == "near" else 0), at(blur(top_brick, 1.5), *b.T)]
        if pp:
            a, b = rows(P, pp, 0.0032, least)
            keep = at(R, *b.T) > 0.05
            P0 += [a, b[keep]]
            Z0 += [at(soft_top, *a.T), at(soft_low, *b[keep].T)]
        edge = np.concatenate(P0)
        near_edge = np.zeros((S.h, S.w), bool)
        near_edge[np.clip(((edge[:, 1] - S.lo[1]) / S.cell).astype(int), 0, S.h - 1), np.clip(((edge[:, 0] - S.lo[0]) / S.cell).astype(int), 0, S.w - 1)] = True
        close = distance(near_edge, 0.03)
        r2 = np.random.default_rng(5)
        g = np.stack(np.meshgrid(np.arange(-0.1, 16.1, step), np.arange(-0.1, 6.5, step)), -1).reshape(-1, 2)
        g = g + r2.uniform(-0.3, 0.3, g.shape) * step
        g = g[at(close, *g.T) > min(0.029, step * 0.3)]
        P0.append(g)
        Z0.append(at(blur(height, 2.0), *g.T))
        if brick_step:
            g = np.stack(np.meshgrid(np.arange(-0.1, 16.1, brick_step), np.arange(-0.1, 6.5, brick_step)), -1).reshape(-1, 2)
            g = g[(at(R, *g.T) < 0) & (at(close, *g.T) > 0.011)]
            P0.append(g)
            Z0.append(at(blur(top_brick, 1.2), *g.T))
        pts, z = np.concatenate(P0), np.concatenate(Z0)
        for k in range(len(CUTS) - 1):
            x0, x1 = CUTS[k], CUTS[k + 1]
            inside = (pts[:, 0] > x0 + 0.004) & (pts[:, 0] < x1 - 0.004) & (pts[:, 1] > -0.114) & (pts[:, 1] < 6.496)
            hx = [h for h in HOLES if h[0] < x1 and h[2] > x0]
            for h in hx:
                inside &= ~((pts[:, 0] > h[0] - 0.004) & (pts[:, 0] < h[2] + 0.004) & (pts[:, 1] > h[1] - 0.004) & (pts[:, 1] < h[3] + 0.004))
            q, qz = pts[inside], z[inside]
            loops = [(x0, -0.26, x1, 6.5)] + [(max(h[0], x0 + 0.0), max(h[1], -0.26), min(h[2], x1), h[3]) for h in hx]
            border, edges = [], []
            gap = 0.05 if lod == "near" else 0.3
            for (a0, b0, a1, b1) in loops:
                ring = []
                for (p0, p1) in (((a0, b0), (a1, b0)), ((a1, b0), (a1, b1)), ((a1, b1), (a0, b1)), ((a0, b1), (a0, b0))):
                    n = max(int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / gap), 1)
                    s = np.arange(n)[:, None] / n
                    ring.append(np.array(p0) * (1 - s) + np.array(p1) * s)
                ring = np.concatenate(ring)
                base = len(q) + sum(len(b) for b in border)
                edges += [(base + i, base + (i + 1) % len(ring)) for i in range(len(ring))]
                border.append(ring)
            border = np.concatenate(border)
            allp = np.concatenate([q, border])
            allz = np.concatenate([qz, at(blur(height, 1.5), *border.T)])
            v, _e, f, ov, _oe, _of = delaunay_2d_cdt([Vector(p) for p in allp.tolist()], edges, [], 0, 1e-5, True)
            vv = np.array([(p.x, p.y) for p in v])
            vz = np.array([allz[o[0]] if len(o) else at(height, np.array([p.x]), np.array([p.y]))[0] for p, o in zip(v, ov)])
            t = np.array(f, np.int64).reshape(-1, 3)
            mid = vv[t].mean(1)
            ok = (mid[:, 0] > x0) & (mid[:, 0] < x1)
            for h in hx:
                ok &= ~((mid[:, 0] > h[0]) & (mid[:, 0] < h[2]) & (mid[:, 1] > h[1]) & (mid[:, 1] < h[3]))
            t = t[ok]
            m = kit.Mesh()
            m.add(np.stack([vv[:, 0], vv[:, 1], FACE + vz], 1), (0, 0, 1), (0, 0, 0, 1), t)
            parts.append(("%s_%d" % (lod, k), "wall", m))
            total[lod] = total.get(lod, 0) + len(t)
        say(lod, total[lod], "triangles")
    # A plain skin behind, so that no gap between pieces shows light; and the two gable ends.
    m = kit.Mesh()
    xs = sorted({-0.1, 16.1} | {h[0] for h in HOLES} | {h[2] for h in HOLES})
    for a, b in zip(xs[:-1], xs[1:]):
        cuts = sorted((h[1], h[3]) for h in HOLES if h[0] < (a + b) / 2 < h[2])
        lo = -0.26
        for c, d in cuts + [(6.5, 6.5)]:
            if c > lo:
                m.add([(a, lo, FACE - 0.045), (b, lo, FACE - 0.045), (b, c, FACE - 0.045), (a, c, FACE - 0.045)], (0, 0, 1), (0, 0, 0, 1), [(0, 1, 2), (0, 2, 3)])
            lo = d
    for ex, s in ((-0.1, -1), (16.1, 1)):
        q = [(ex, -0.26, FACE + 0.004), (ex, -0.26, -1.0), (ex, 6.5, -1.0), (ex, 6.5, FACE + 0.004)]
        m.add(q, (s, 0, 0), (0, 0, 0, 1), [(0, 2, 1), (0, 3, 2)] if s < 0 else [(0, 1, 2), (0, 2, 3)])
    parts.append(("behind", "wall", m))
    kit.write_glb(os.path.join(kit.OUT, "wall.glb"), parts)


if __name__ == "__main__":
    if "--mesh" not in ARGS:
        maps()
    if "--maps" not in ARGS:
        mesh()
    say("done")
