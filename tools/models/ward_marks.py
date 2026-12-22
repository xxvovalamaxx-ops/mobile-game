"""Pictures drawn by arithmetic for the ward and the exam room. Runs inside Blender for its numpy.

blender -b --factory-startup -P tools/models/ward_marks.py -- assets/textures/ward
  marks.png      2 x 2 sheet of mud on plaster: a hand, a longer hand, a dragged hand, scratches
  chart.png      a letter chart whose small letters have been worn away by touch
  photo.png      a family of four, faces rubbed through
  weave_nor.png, weave.png   plain cloth
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import save_png, start

start()
OUT = sys.argv[sys.argv.index("--") + 1]
rng = np.random.default_rng(1047)


def cloud(h, w, cells, octaves=4, wrap=True):
    """Smooth noise, 0..1, that tiles."""
    total, amp, norm = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        c = int(cells * 2 ** o)
        grid = rng.random((c, c))
        y, x = np.arange(h) / h * c, np.arange(w) / w * c
        y0, x0 = y.astype(int), x.astype(int)
        fy, fx = (y - y0)[:, None], (x - x0)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a, b = grid[y0 % c][:, x0 % c], grid[y0 % c][:, (x0 + 1) % c]
        d, e = grid[(y0 + 1) % c][:, x0 % c], grid[(y0 + 1) % c][:, (x0 + 1) % c]
        total += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (d * (1 - fx) + e * fx) * fy)
        norm += amp
        amp *= 0.55
    return total / norm


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


N = 512
yy, xx = np.mgrid[0:N, 0:N] / N      # y runs down


def bone(ax, ay, bx, by, ra, rb):
    """Distance to a tapered bar."""
    px, py, dx, dy = xx - ax, yy - ay, bx - ax, by - ay
    t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - dx * t, py - dy * t) - (ra + (rb - ra) * t)


def hand(stretch, thin, spread):
    """A print, not a drawing of a hand: pads touch, joints and the hollow of the palm do not."""
    cx, cy = 0.5, 0.72
    heel = bone(cx - 0.035, cy + 0.02, cx - 0.03, cy + 0.085, 0.088, 0.062)
    ball = bone(cx - 0.075, cy - 0.085, cx + 0.085, cy - 0.075, 0.056, 0.05)
    thumb = bone(cx + 0.075, cy - 0.01, cx + 0.03, cy + 0.075, 0.056, 0.066)
    d = np.minimum(np.minimum(heel, ball), thumb)
    d = np.minimum(d, bone(cx - 0.05, cy - 0.06, cx + 0.03, cy + 0.02, 0.07, 0.07)) + 0.006
    lift = np.zeros_like(xx)
    hollow = np.exp(-(((xx - cx - 0.02 - 0.2 * (yy - cy)) / 0.04) ** 2 + ((yy - cy + 0.005) / 0.06) ** 2)) * step(0.2, 0.7, cloud(N, N, 14, 3))
    for i, (ang, ln, off) in enumerate(((-0.34, 0.2, -0.105), (-0.1, 0.25, -0.04), (0.06, 0.262, 0.028), (0.28, 0.215, 0.092))):
        ang *= spread
        x, y = cx + off, cy - 0.12
        for j, share in enumerate((0.42, 0.32, 0.26)):
            seg = ln * stretch * share
            nx, ny = x + math.sin(ang) * seg, y - math.cos(ang) * seg
            r = (0.027 - 0.0025 * j) * thin
            gx, gy = math.sin(ang) * r * 0.45, math.cos(ang) * r * 0.45
            d = np.minimum(d, bone(x + gx, y - gy, nx - gx, ny + gy, r, r * 0.94))
            x, y = nx, ny
            ang += 0.05 * (1 if i > 1 else -1) * (stretch - 0.8)
    tx, ty = cx + 0.115, cy + 0.02
    for share, ang in ((0.1, 0.95), (0.085, 0.75)):
        nx, ny = tx + math.sin(ang) * share * stretch ** 0.5, ty - math.cos(ang) * share * stretch ** 0.5
        d = np.minimum(d, bone(tx, ty, nx, ny, 0.032 * thin, 0.027 * thin))
        tx, ty = nx, ny
    rough = cloud(N, N, 24, 4)
    fill = step(0.006, -0.006, d + (rough - 0.5) * 0.02)
    grain = step(0.3, 0.62, cloud(N, N, 40, 3) * 0.6 + cloud(N, N, 6, 3) * 0.4 + 0.1)
    return fill * (0.45 + 0.55 * grain) * (1.0 - 0.75 * hollow) * (0.75 + 0.5 * step(-0.0, -0.02, d) * grain)


def runs(alpha, count, longest):
    """Wet mud runs down before it dries."""
    out = alpha.copy()
    for _ in range(count):
        x = rng.uniform(0.3, 0.7)
        col = alpha[:, int(x * N)]
        if col.max() < 0.3:
            continue
        y0 = np.nonzero(col > 0.3)[0].max() / N - 0.02
        ln = longest * rng.random() ** 1.6
        w = rng.uniform(0.0025, 0.006)
        bar = step(w, w * 0.3, np.abs(xx - x - 0.004 * np.sin(yy * 40))) * step(y0 - 0.005, y0 + 0.01, yy) * step(y0 + ln, y0 + ln * 0.8, yy)
        out = np.maximum(out, bar * (0.8 - 0.35 * np.clip((yy - y0) / max(ln, 0.01), 0, 1)))
    return out


mud = np.stack([0.085 + 0.05 * cloud(N, N, 12), 0.066 + 0.035 * cloud(N, N, 12), 0.044 + 0.02 * cloud(N, N, 12)], -1)
cells = [runs(hand(1.0, 1.0, 1.0), 5, 0.14), runs(hand(1.42, 0.8, 1.15), 6, 0.16)]
# The dragged one: four fingers and a heel, pulled down until the mud ran out.
base = hand(1.42, 0.8, 0.9)
drag = np.zeros((N, N))
shifted = np.roll(base, -int(0.1 * N), 0)
shifted[-int(0.1 * N):] = 0
cur = shifted.copy()
for y in range(1, N):
    cur[y] = np.maximum(shifted[y], cur[y - 1] * 0.9945)
cells.append(np.maximum(shifted, cur * (0.35 + 0.65 * step(0.35, 0.7, cloud(N, 1, 4, 1) * 0 + np.tile(cloud(1, N, 60, 2), (N, 1)))) * step(1.0, 0.8, yy)))
# Scratches: four nails, pale plaster where they went in and dirt along the edge.
cut, dirt = np.zeros((N, N)), np.zeros((N, N))
for i in range(5):
    x0, bend, y0, y1 = 0.24 + i * 0.105, rng.uniform(0.1, 0.16), 0.08 + 0.035 * abs(i - 1.6), 0.93 - 0.05 * abs(i - 2)
    path = x0 + 0.17 * (1.0 - yy) ** 1.6 + bend * 0.1 * np.sin(yy * 5) + 0.004 * (cloud(N, N, 30, 2) - 0.5)
    w = 0.0075 * step(y0, y0 + 0.18, yy) * step(y1, y1 - 0.4, yy) + 0.0008
    on = step(y0 - 0.01, y0 + 0.02, yy) * step(y1, y1 - 0.02, yy)
    d = np.abs(xx - path)
    cut = np.maximum(cut, step(w, w * 0.4, d) * on)
    dirt = np.maximum(dirt, step(w * 2.6 + 0.002, w, d) * on * (0.4 + 0.6 * cloud(N, N, 50, 2)))
sheet = np.zeros((N * 2, N * 2, 4))
for k, a in enumerate(cells):
    r, c = divmod(k, 2)
    tile = np.dstack([mud, np.clip(a, 0, 1)])
    sheet[r * N:(r + 1) * N, c * N:(c + 1) * N] = tile
pale = np.array([0.36, 0.33, 0.27])
sheet[N:, N:] = np.dstack([mud * 0.6 * (1 - cut[..., None]) + pale * cut[..., None], np.clip(np.maximum(cut * 0.95, dirt * 0.8), 0, 1)])
save_png(os.path.join(OUT, "marks.png"), sheet)

# ---------------------------------------------------------------- the chart: letters on the classic five by five grid

LETTERS = {
    "E": ["11111", "10000", "11111", "10000", "11111"], "F": ["11111", "10000", "11111", "10000", "10000"], "T": ["11111", "00100", "00100", "00100", "00100"],
    "L": ["10000", "10000", "10000", "10000", "11111"], "H": ["10001", "10001", "11111", "10001", "10001"], "U": ["10001", "10001", "10001", "10001", "11111"],
    "P": ["11111", "10001", "11111", "10000", "10000"],
}


def letter(ch, s):
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s
    if ch in "OCD":
        r = np.hypot(x - 0.5, y - 0.5)
        ring = (r < 0.5) & (r > 0.3)
        if ch == "C":
            ring &= ~((x > 0.5) & (np.abs(y - 0.5) < 0.1))
        if ch == "D":
            box = (x < 0.5) & ((x < 0.2) | (y < 0.2) | (y > 0.8))
            ring = np.where(x < 0.5, box, ring)
        return ring.astype(float)
    if ch == "Z":
        return ((y < 0.2) | (y > 0.8) | (np.abs(x + y - 1.0) < 0.14)).astype(float)
    g = np.array([[int(c) for c in row] for row in LETTERS[ch]], float)
    return g[np.minimum((y * 5).astype(int), 4), np.minimum((x * 5).astype(int), 4)]


W, HH = 512, 768
ink = np.zeros((HH, W))
y = 46
for row, s in (("E", 120), ("FP", 86), ("TOZ", 64), ("LPED", 48), ("PECFD", 37), ("EDFCZP", 28), ("FELOPZD", 22), ("DEFPOTEC", 17)):
    gap = min(s * 0.9, (W - 70 - s * len(row)) / max(len(row) - 1, 1))
    x = (W - s * len(row) - gap * (len(row) - 1)) / 2
    for ch in row:
        ink[y:y + s, int(x):int(x) + s] = np.maximum(ink[y:y + s, int(x):int(x) + s], letter(ch, s))
        x += s + gap
    ink[y + s + int(s * 0.28) + 6:y + s + int(s * 0.28) + 8, 60:W - 60] = 0.55 * (len(row) in (6, 8))
    y += s + int(s * 0.42) + 13
cy, cx = np.mgrid[0:HH, 0:W] / float(W)
big, small = cloud(HH, W, 3, 5), cloud(HH, W, 26, 4)
touched = step(0.72, 1.1, cy + (big - 0.5) * 0.5) * step(0.62, 0.2, np.abs(cx - 0.5))
ink *= (1.0 - 0.97 * touched) * (0.55 + 0.45 * step(0.25, 0.5, small))
paper = np.stack([0.62 - 0.2 * big, 0.56 - 0.22 * big, 0.42 - 0.2 * big], -1) * (0.8 + 0.3 * small[..., None])
paper = paper * (1 - touched[..., None] * 0.42) + np.array([0.2, 0.15, 0.09]) * touched[..., None] * 0.42 * (0.6 + small[..., None])
edge = np.minimum(np.minimum(cx, 1 - cx), np.minimum(cy, HH / W - cy))
paper *= (0.45 + 0.55 * step(0.0, 0.07, edge + (small - 0.5) * 0.05))[..., None]
rgb = paper * (1 - ink[..., None] * 0.9)
torn = step(0.0, 0.004, edge - 0.03 * np.maximum(small - 0.62, 0) * 6 - 0.2 * step(0.35, 0.0, np.hypot(cx - 1.0, cy - 1.5) + (small - 0.5) * 0.1))
save_png(os.path.join(OUT, "chart.png"), np.dstack([rgb, torn]))

# ---------------------------------------------------------------- the photograph

P = 256
py, px = np.mgrid[0:P, 0:P] / P
tone = 0.52 + 0.16 * cloud(P, P, 4, 4)
tone -= 0.12 * (py > 0.72) + 0.06 * (py > 0.82) + 0.05 * (py > 0.91)
tone -= 0.2 * ((np.abs(px - 0.5) < 0.09) & (py < 0.72) & (py > 0.25))
# Two grown, two small; the smallest is held by the hand.
for i, (x, h, k) in enumerate(((0.3, 0.27, 1.0), (0.5, 0.3, 0.94), (0.645, 0.5, 0.62), (0.76, 0.58, 0.48))):
    foot = 0.86
    body = ((px - x) / (0.075 * k)) ** 4 + ((py - (h + foot + 0.07 * k) * 0.5) / ((foot - h - 0.07 * k) * 0.5)) ** 6 < 1
    waist = np.abs(px - x) < 0.075 * k * (0.72 + 0.5 * np.abs((py - h) / (foot - h) - 0.42))
    tone = np.where(body & waist, (0.2, 0.42, 0.3, 0.46)[i] + 0.06 * (cloud(P, P, 20, 2) - 0.5), tone)
    r = np.hypot(px - x, (py - h - 0.02) * 0.82) / k
    tone = np.where(r < 0.05, 0.36, tone)
    worn = step(0.085, 0.03, r + 0.05 * (cloud(P, P, 26, 2) - 0.5))      # touched until the paper gave
    tone = tone * (1 - worn) + 0.82 * worn
for x0, y0, x1, y1 in ((0.565, 0.55, 0.6, 0.62), (0.69, 0.64, 0.73, 0.69)):
    t = np.clip(((px - x0) * (x1 - x0) + (py - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
    tone = np.where(np.hypot(px - x0 - t * (x1 - x0), py - y0 - t * (y1 - y0)) < 0.013, 0.34, tone)
fade = 0.55 + 0.45 * step(0.0, 0.25, np.minimum(np.minimum(px, 1 - px), np.minimum(py, 1 - py)) + 0.1 * cloud(P, P, 5, 3))
tone = tone * 0.6 + 0.2
save_png(os.path.join(OUT, "photo.png"), np.dstack([tone * 0.86 * fade, tone * 0.76 * fade, tone * 0.58 * fade, np.ones((P, P))]))

# ---------------------------------------------------------------- cloth

C, threads = 512, 64
u, v = np.meshgrid(np.arange(C) / C * threads, np.arange(C) / C * threads)
slub = 0.75 + 0.5 * cloud(C, C, 32, 3)
warp, weft = np.abs(np.sin(u * math.pi)), np.abs(np.sin(v * math.pi))
over = np.sin((np.floor(u) + np.floor(v)) * math.pi + math.pi / 2)
hgt = np.where(over > 0, warp * (0.6 + 0.4 * weft), weft * (0.6 + 0.4 * warp)) * slub + 2.4 * cloud(C, C, 5, 4)
dx, dy = np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1), np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)
nx, ny, nz = -dx * 0.55, dy * 0.55, np.ones_like(hgt)
ln = np.sqrt(nx * nx + ny * ny + nz * nz)
save_png(os.path.join(OUT, "weave_nor.png"), np.dstack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5, np.ones_like(hgt)]))
col = 0.6 + 0.16 * np.where(over > 0, warp, weft) * slub + 0.2 * (cloud(C, C, 6, 5) - 0.5)
save_png(os.path.join(OUT, "weave.png"), np.dstack([col, col, col, np.ones_like(col)]))
