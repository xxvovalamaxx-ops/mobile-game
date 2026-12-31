"""Cloth out of the building, for the nest (ward_heap.py), and the skin of what grows through it.

blender -b --factory-startup -P tools/models/ward_cloth.py -- assets/textures/ward
  print.png     curtain cotton, small flowers, washed out      check.png   a child's dress, gingham
  knit.png, knit_nor.png   stocking stitch
  crease_nor.png   folds that stay in
  petal.png, petal_nor.png, petal_surf.png   one lobe of the growth: upper half of the picture its face, lower half its gills
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import save_png, start

start()
OUT = sys.argv[sys.argv.index("--") + 1]
rng = np.random.default_rng(77)


def cloud(h, w, cells, octaves=4):
    total, amp, norm = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        c = int(cells * 2 ** o)
        g = rng.random((c, c))
        y, x = np.arange(h) / h * c, np.arange(w) / w * c
        y0, x0 = y.astype(int) % c, x.astype(int) % c
        fy, fx = (y % 1.0)[:, None], (x % 1.0)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a, b = g[y0][:, x0], g[y0][:, (x0 + 1) % c]
        d, e = g[(y0 + 1) % c][:, x0], g[(y0 + 1) % c][:, (x0 + 1) % c]
        total += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (d * (1 - fx) + e * fx) * fy)
        norm += amp
        amp *= 0.5
    return total / norm


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normals(h, k):
    gx, gy = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * k, (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * -k
    ln = np.sqrt(gx * gx + gy * gy + 1.0)
    return np.dstack([gx / ln * 0.5 + 0.5, gy / ln * 0.5 + 0.5, 1.0 / ln * 0.5 + 0.5, np.ones_like(h)])


N = 512
yy, xx = np.mgrid[0:N, 0:N] / N
threads = 0.86 + 0.14 * np.sin(xx * math.tau * 128) * np.sin(yy * math.tau * 128)
worn = 0.75 + 0.5 * cloud(N, N, 5)

# Flowers the size of a coin, one repeat to 0.16 m, each a little differently drawn.
base = np.ones((N, N, 3)) * (0.56, 0.50, 0.38)
taken = []
for tone, size, count in (((0.40, 0.19, 0.15), 0.046, 9), ((0.30, 0.34, 0.36), 0.034, 9), ((0.50, 0.36, 0.17), 0.022, 14)):
    for _ in range(count):
        for _ in range(60):
            cx, cy = rng.random(2)
            if all(math.hypot((cx - a + 0.5) % 1 - 0.5, (cy - b + 0.5) % 1 - 0.5) > r + size * 1.35 for a, b, r in taken):
                break
        taken.append((cx, cy, size * 1.35))
        dx, dy = (xx - cx + 0.5) % 1 - 0.5, (yy - cy + 0.5) % 1 - 0.5
        r, a, turn = np.hypot(dx, dy), np.arctan2(dy, dx), rng.random() * 6
        leaf = step(0.012, 0.004, np.abs(dx * math.sin(turn) - dy * math.cos(turn) + 6 * r * r)) * step(size * 2.1, size * 1.7, r) * (dx * math.cos(turn) + dy * math.sin(turn) > 0)
        base += (np.array((0.24, 0.27, 0.17)) - base) * (leaf * 0.8)[..., None]
        head = step(1.0, 0.8, r / (size * (0.72 + 0.28 * np.cos(a * 5 + turn))))
        base += (np.array(tone) - base) * (head * (0.75 + 0.25 * np.cos(r / size * 7)))[..., None]
        base += (np.array((0.45, 0.36, 0.16)) - base) * step(size * 0.3, size * 0.2, r)[..., None]
faded = base * 0.72 + base.mean(-1, keepdims=True) * 0.28
save_png(os.path.join(OUT, "print.png"), np.dstack([faded * (threads * worn)[..., None], np.ones((N, N))]))

band = lambda t: step(0.02, 0.05, np.abs((t * 9) % 1 - 0.5) - 0.23)
g = (band(xx) + band(yy)) * 0.5
col = np.array((0.56, 0.52, 0.43)) * (1 - g)[..., None] + np.array((0.20, 0.25, 0.28)) * g[..., None]
save_png(os.path.join(OUT, "check.png"), np.dstack([col * (threads * worn)[..., None], np.ones((N, N))]))

C = 16      # stitches to a repeat, each a leaning pair of loops
s, t = (xx * C) % 1 - 0.5, yy * C * 1.3 // 1
t = (yy * C * 1.25 - 0.62 * np.abs(s) * 2) % 1
loop = np.sqrt(np.clip(1 - ((np.abs(s) - 0.25) / 0.25) ** 2, 0, 1)) * np.sin(np.clip(t, 0, 1) * math.pi) ** 0.5
fuzz = cloud(N, N, 64, 2)
save_png(os.path.join(OUT, "knit_nor.png"), normals(loop * 1.0 + 0.35 * fuzz, 3.0))
v = (0.35 + 0.65 * loop) * (0.72 + 0.4 * fuzz) * worn
save_png(os.path.join(OUT, "knit.png"), np.dstack([v, v, v, np.ones((N, N))]))

# Creases: what stays in any cloth that was slept on and never ironed. One repeat to 0.6 m.
fold = np.zeros((N, N))
for cells, amp in ((3, 1.0), (6, 0.6), (11, 0.28)):
    bend_x, bend_y = cloud(N, N, 4, 3), cloud(N, N, 4, 3)
    n = cloud(N, N, cells, 1)
    n = n[(np.arange(N)[:, None] + ((bend_y - 0.5) * N * 0.3).astype(int)) % N, (np.arange(N)[None, :] + ((bend_x - 0.5) * N * 0.3).astype(int)) % N]
    fold += amp * (1.0 - np.abs(n * 2 - 1) * 2.2).clip(0, 1) ** 2.2
soft = sum(np.roll(np.roll(fold, i, 0), j, 1) for i in range(-2, 3) for j in range(-2, 3)) / 25
save_png(os.path.join(OUT, "crease_nor.png"), normals(soft, 9.0))

# The growth, in the colours of what sheds it: wet dark red where it roots, cream, then a fat orange rim with freckles.
W, H = 512, 256
u = ((np.arange(W) + 0.5) / W)[None, :] * np.ones((H, 1))
v = ((np.arange(H) + 0.5) / H)[::-1, None] * np.ones((1, W))
STOPS = {True: [(0.0, (0.20, 0.05, 0.05)), (0.12, (0.36, 0.13, 0.11)), (0.26, (0.60, 0.44, 0.35)), (0.44, (0.74, 0.66, 0.53)), (0.62, (0.74, 0.60, 0.44)), (0.78, (0.70, 0.48, 0.29)), (0.93, (0.64, 0.40, 0.22)), (1.0, (0.46, 0.25, 0.13))],
         False: [(0.0, (0.20, 0.05, 0.05)), (0.18, (0.38, 0.16, 0.13)), (0.5, (0.50, 0.33, 0.25)), (0.75, (0.56, 0.39, 0.26)), (1.0, (0.62, 0.40, 0.23))]}
halves, bumps, surfs = [], [], []
for face in (True, False):
    warp = cloud(H, W, 5, 4) - 0.5
    at = np.clip(v + warp * 0.24 + 0.05 * np.sin(u * 40) * step(0.2, 0.4, v), 0, 1)
    rgb = np.dstack([np.interp(at, [q[0] for q in STOPS[face]], [q[1][c] for q in STOPS[face]]) for c in range(3)])
    lines = 0.5 + 0.5 * np.sin((u + (cloud(H, W, 7, 3) - 0.5) * 0.02) * math.tau * (62 if not face else 18))
    if face:
        bump = 0.25 * lines * step(0.75, 0.3, v) + 0.8 * cloud(H, W, 9, 4) * step(0.45, 0.8, v)
        spots = step(0.63, 0.70, cloud(H, W, 26, 2)) * step(0.45, 0.7, v)
        rgb *= (0.80 + 0.36 * cloud(H, W, 8, 4))[..., None] * (1 - 0.32 * spots)[..., None]
        deep = 0.8 + 0.2 * step(0.0, 0.3, v)
        thin = 0.25 + 0.55 * step(0.2, 0.9, v)
    else:
        gill = lines * step(1.0, 0.82, v)
        bump = gill * 0.9
        rgb *= (0.55 + 0.6 * gill + 0.45 * step(0.8, 1.0, v))[..., None] * (0.8 + 0.4 * cloud(H, W, 6, 3))[..., None]
        deep = np.clip(0.35 + 0.65 * gill + step(0.8, 1.0, v), 0, 1)
        thin = 0.5 * np.ones_like(v)
    halves.append(rgb)
    bumps.append(normals(bump, 2.2))
    surfs.append(np.dstack([deep, 0.24 + 0.2 * cloud(H, W, 30, 3) + 0.12 * (1 - step(0.0, 0.3, v)), thin, np.ones_like(v)]))
save_png(os.path.join(OUT, "petal.png"), np.dstack([np.concatenate(halves), np.ones((H * 2, W))]))
save_png(os.path.join(OUT, "petal_nor.png"), np.concatenate(bumps))
save_png(os.path.join(OUT, "petal_surf.png"), np.concatenate(surfs))
