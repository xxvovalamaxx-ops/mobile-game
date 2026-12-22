"""Pictures drawn by arithmetic for the ward. Runs inside Blender for its numpy.

blender -b --factory-startup -P tools/models/ward_marks.py -- assets/textures/ward
  marks.png      2 x 2 sheet of mud on plaster: a hand, a longer hand, a dragged hand, scratches
  photo.png      a family of four, faces rubbed through
  weave_nor.png, weave.png   plain cloth
  frill.png      the shelves of flesh-coloured fungus: v from the root to the rim
  spread.png     its threads, creeping over a wall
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
        w = rng.uniform(0.0022, 0.0085)
        bar = step(w, w * 0.3, np.abs(xx - x - 0.004 * np.sin(yy * 40))) * step(y0 - 0.005, y0 + 0.01, yy) * step(y0 + ln, y0 + ln * 0.8, yy)
        out = np.maximum(out, bar * (0.8 - 0.35 * np.clip((yy - y0) / max(ln, 0.01), 0, 1)))
    return out


mud = np.stack([0.150 + 0.07 * cloud(N, N, 12), 0.104 + 0.045 * cloud(N, N, 12), 0.066 + 0.03 * cloud(N, N, 12)], -1)


def touched(a, share, smear, turn):
    """No two alike: part of the hand never met the wall, and it slid a little as it left."""
    a = a * step(share - 0.12, share + 0.12, cloud(N, N, 4, 3) * 0.8 + cloud(N, N, 30, 3) * 0.2 + 0.22)
    out = a.copy()
    if smear:
        dx, dy = math.sin(turn), math.cos(turn)
        for k in range(1, 26):
            f = k / 26 * smear * N
            out = np.maximum(out, np.roll(np.roll(a, int(dy * f), 0), int(dx * f), 1) * (0.62 - 0.55 * k / 26) * (0.5 + 0.5 * cloud(N, N, 60, 2)))
    return np.clip(out, 0, 1)


cells = []
for share, smear, turn, drops, amount in ((0.12, 0.0, 0, 5, 1.0), (0.38, 0.05, 0.3, 3, 0.85), (0.22, 0.10, -0.5, 7, 1.0), (0.45, 0.0, 0, 1, 0.6), (0.18, 0.03, 2.8, 4, 0.9), (0.33, 0.14, 0.1, 6, 0.75)):      # a child's
    cells.append(runs(touched(hand(rng.uniform(0.92, 1.05), rng.uniform(0.95, 1.08), rng.uniform(0.7, 1.25)), share, smear, turn), drops + 4, 0.24) * amount)
for share, smear, turn, drops, amount in ((0.12, 0.0, 0, 7, 1.0), (0.36, 0.06, 0.2, 5, 0.85), (0.22, 0.15, -0.3, 9, 1.0), (0.46, 0.0, 0, 2, 0.6), (0.2, 0.04, 2.9, 6, 0.95), (0.32, 0.18, 0.15, 8, 0.8)):      # what it became
    cells.append(runs(touched(hand(rng.uniform(1.3, 1.5), rng.uniform(0.72, 0.86), rng.uniform(0.8, 1.35)), share, smear, turn), drops + 5, 0.26) * amount)
for ln, far in ((0.9945, 0.9), (0.9915, 0.7)):      # dragged down until the mud ran out
    base = hand(1.42, 0.8, rng.uniform(0.8, 1.1))
    shifted = np.roll(base, -int(0.1 * N), 0)
    shifted[-int(0.1 * N):] = 0
    cur = shifted.copy()
    for y in range(1, N):
        cur[y] = np.maximum(shifted[y], cur[y - 1] * ln)
    cells.append(np.maximum(shifted, cur * (0.35 + 0.65 * step(0.35, 0.7, np.tile(cloud(N, N, 60, 2)[:1], (N, 1)))) * step(1.0, far - 0.1, yy)))
sheet = np.zeros((N * 4, N * 4, 4))
for k, a in enumerate(cells):
    r, c = divmod(k, 4)
    sheet[r * N:(r + 1) * N, c * N:(c + 1) * N] = np.dstack([mud * (0.8 + 0.4 * cloud(N, N, 5, 3))[..., None], np.clip(a * 0.92, 0, 1)])
# Scratches: nails in an arc, pale plaster where they went in and dirt along the edge.
pale = np.array([0.40, 0.37, 0.31])
for k, (count, sweep) in enumerate(((4, 0.34), (3, -0.26))):
    cut, dirt = np.zeros((N, N)), np.zeros((N, N))
    for i in range(count):
        x0, y0, y1 = 0.30 + i * rng.uniform(0.075, 0.105), 0.06 + 0.05 * abs(i - 1.4) + rng.uniform(0, 0.05), 0.94 - 0.09 * abs(i - 1.2) - rng.uniform(0, 0.12)
        path = x0 + sweep * (1.0 - yy) ** 1.9 + 0.012 * np.sin(yy * rng.uniform(4, 7) + i) + 0.006 * (cloud(N, N, 40, 2) - 0.5)
        skip = step(0.26, 0.36, cloud(N, N, 9, 2))
        w = rng.uniform(0.0035, 0.0065) * step(y0, y0 + 0.25, yy) * step(y1, y1 - 0.5, yy) + 0.0008
        on = step(y0 - 0.01, y0 + 0.02, yy) * step(y1, y1 - 0.02, yy) * skip
        d = np.abs(xx - path)
        cut = np.maximum(cut, step(w, w * 0.4, d) * on)
        dirt = np.maximum(dirt, step(w * 2.2 + 0.002, w, d) * on * (0.3 + 0.5 * cloud(N, N, 50, 2)))
    sheet[3 * N:, (2 + k) * N:(3 + k) * N] = np.dstack([mud * 0.45 * (1 - cut[..., None]) + pale * cut[..., None], np.clip(np.maximum(cut * 0.95, dirt * 0.75), 0, 1)])
save_png(os.path.join(OUT, "marks.png"), sheet)

# ---------------------------------------------------------------- the photograph

PW, PH = 400, 512
py, px = np.mgrid[0:PH, 0:PW]
px, py = px / PH, py / PH      # square units; the picture is 0.78 wide and 1 high
wide = PW / PH
soft = cloud(PH, PW, 4, 4)
# In front of the clinic, on the day it opened: a wall, steps, a door standing open.
tone = 0.60 + 0.12 * (soft - 0.5) - 0.05 * np.clip(py - 0.3, 0, 1)
tone -= 0.05 * step(0.012, 0.004, np.abs((py * 13) % 1.0 - 0.5) * 0.08) * (py < 0.80)
door = (np.abs(px - 0.41) < 0.115) & (py > 0.13) & (py < 0.80)
tone = np.where(door, 0.27 + 0.05 * (soft - 0.5) + 0.10 * (np.abs(px - 0.41) > 0.10), tone)
tone = np.where(py > 0.80, 0.50 - 0.45 * (py - 0.80) + 0.05 * (cloud(PH, PW, 30, 3) - 0.5), tone)
tone = np.where((np.abs(py - 0.845) < 0.006) | (np.abs(py - 0.80) < 0.005), 0.34, tone)


def seg(ax, ay, bx, by, ra, rb):
    dx, dy = bx - ax, by - ay
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(px - ax - dx * t, py - ay - dy * t) - (ra + (rb - ra) * t)


def paint(d, value, r=0.03, crease=0.0):
    """One solid thing in soft light from the upper left, its edge a little out of focus."""
    global tone
    gy, gx = np.gradient(d)
    n = np.sqrt(gx * gx + gy * gy) + 1e-9
    turn = np.clip(1.0 + d / r, 0, 1) ** 2
    lit = value * (1.0 - 0.30 * turn * (0.4 + 0.9 * (gx * 0.75 + gy * 0.65) / n)) + crease * (cloud(PH, PW, 26, 3) - 0.5)
    inside = step(0.0032, -0.0032, d)
    tone = tone * (1 - inside) + lit * inside


def person(x, top, h, kind):
    """`h` from crown to sole. Kinds: man, woman, girl, small."""
    global tone
    head = {"man": 0.066, "woman": 0.066, "girl": 0.085, "small": 0.100}[kind] * h
    neck, hip, foot = top + head * 2.15, top + h * 0.50, top + h
    sh = {"man": 0.118, "woman": 0.092, "girl": 0.088, "small": 0.090}[kind] * h
    tone -= 0.16 * np.exp(-((px - x - 0.05 * h) / (0.16 * h)) ** 2 - ((py - foot) / 0.012) ** 2)      # its shadow on the step
    if kind == "man":
        for q in (-1, 1):
            paint(seg(x + q * 0.040 * h, hip, x + q * 0.050 * h, foot - 0.02 * h, 0.048 * h, 0.034 * h), 0.22, 0.03, 0.05)
            paint(seg(x + q * 0.050 * h, foot - 0.008 * h, x + q * 0.075 * h, foot, 0.016 * h, 0.014 * h), 0.13)
        paint(np.minimum(seg(x, neck + 0.05 * h, x, hip, sh * 0.86, sh * 0.72), seg(x - sh, neck + 0.045 * h, x + sh, neck + 0.045 * h, 0.034 * h, 0.034 * h)), 0.25, 0.05, 0.06)
        paint(np.maximum(np.abs(px - x) + (py - neck - 0.10 * h) * 0.30 - 0.008, neck - 0.01 * h - py), 0.72)      # shirt front
        paint(seg(x, neck + 0.01 * h, x, neck + 0.10 * h, 0.005 * h, 0.009 * h), 0.20)
        paint(seg(x - sh, neck + 0.06 * h, x - sh * 1.18, hip - 0.02 * h, 0.034 * h, 0.026 * h), 0.23, 0.03, 0.05)
        paint(seg(x + sh, neck + 0.06 * h, x + sh * 1.30, hip - 0.05 * h, 0.034 * h, 0.026 * h), 0.24, 0.03, 0.05)
        paint(seg(x - sh * 1.18, hip + 0.012 * h, x - sh * 1.16, hip + 0.035 * h, 0.018 * h, 0.014 * h), 0.62)
    else:
        for q in (-1, 1):
            paint(seg(x + q * 0.030 * h, hip + 0.1 * h, x + q * 0.034 * h, foot - 0.03 * h, 0.026 * h, 0.017 * h), 0.58, 0.02)
            paint(seg(x + q * 0.034 * h, foot - 0.030 * h, x + q * 0.044 * h, foot - 0.006 * h, 0.020 * h, 0.020 * h), 0.62 if kind == "girl" else 0.18)
        dress = {"woman": 0.64, "girl": 0.50, "small": 0.44}[kind]
        waist, hem = neck + 0.17 * h, hip + (0.24 if kind == "woman" else 0.16) * h
        paint(seg(x, neck + 0.045 * h, x, waist, sh * 0.80, sh * 0.62), dress, 0.04, 0.05)
        t = np.clip((py - waist) / (hem - waist), 0, 1)
        flare = np.abs(px - x) - (sh * 0.62 + (0.075 if kind != "small" else 0.035) * h * t ** 0.8)
        paint(np.maximum(flare, np.maximum(waist - py, py - hem - 0.006 * np.sin(px * 160))), dress * 0.94 + 0.05 * np.sin((px - x) / (0.4 + t) * 260) * t, 0.05, 0.04)
        for q in (-1, 1):
            paint(seg(x + q * sh * 0.86, neck + 0.05 * h, x + q * sh * 1.12, neck + 0.13 * h, 0.030 * h, 0.028 * h), dress * 1.02, 0.03)
            paint(seg(x + q * sh * 1.12, neck + 0.14 * h, x + q * sh * 1.28, hip + 0.02 * h, 0.018 * h, 0.014 * h), 0.62, 0.02)
    paint(seg(x, top + head * 1.5, x, neck + 0.01 * h, 0.030 * h, 0.034 * h), 0.55)
    hair = 0.17 if kind != "small" else 0.40
    if kind in ("woman", "girl"):
        paint(np.hypot((px - x) / 1.08, (py - top - head * 1.12) * 0.94) - head * 1.12, hair, 0.03, 0.05)
    paint(np.hypot((px - x) * 1.22, py - top - head * 1.14) - head, 0.70, 0.04)
    paint(np.maximum(np.hypot((px - x) * 1.12, py - top - head * 1.02) - head * 1.06, py - top - head * (0.72 + 0.35 * np.abs(px - x) / head)), hair, 0.03, 0.05)
    for q in (-1, 1):      # eyes in the shade of the brow
        tone -= 0.30 * np.exp(-((px - x - q * head * 0.33) / (head * 0.17)) ** 2 - ((py - top - head * 1.16) / (head * 0.10)) ** 2)
    tone -= 0.12 * np.exp(-((px - x - head * 0.06) / (head * 0.10)) ** 2 - ((py - top - head * 1.45) / (head * 0.14)) ** 2)
    tone -= 0.20 * np.exp(-((px - x) / (head * 0.28)) ** 2 - ((py - top - head * 1.70) / (head * 0.07)) ** 2)
    return x, top + head * 1.14, head


person(0.235, 0.215, 0.635, "man")
person(0.405, 0.265, 0.590, "woman")
person(0.545, 0.455, 0.410, "girl")
fx, fy, fr = person(0.665, 0.545, 0.325, "small")
# What the smallest has by the arm, even then.
for d in (np.hypot(px - 0.722, (py - 0.728) * 0.85) - 0.019, np.hypot(px - 0.724, py - 0.700) - 0.0135, np.hypot(px - 0.713, py - 0.688) - 0.0055, np.hypot(px - 0.735, py - 0.688) - 0.0055,
          seg(0.712, 0.745, 0.704, 0.768, 0.0075, 0.007), seg(0.730, 0.746, 0.738, 0.768, 0.0075, 0.007), seg(0.735, 0.718, 0.748, 0.732, 0.006, 0.006)):
    paint(d, 0.33, 0.02, 0.05)
r = np.hypot(px - fx, py - fy) / fr
rub = step(2.1, 0.7, r + 1.0 * (cloud(PH, PW, 18, 3) - 0.5))      # one face touched until the paper gave
tone = tone * (1 - rub) + (0.83 + 0.06 * (cloud(PH, PW, 60, 2) - 0.5)) * rub
grain = cloud(PH, PW, 128, 2) - 0.5
edge = np.minimum(np.minimum(px, wide - px), np.minimum(py, 1 - py))
fade = 0.62 + 0.38 * step(0.0, 0.22, edge + 0.12 * (cloud(PH, PW, 5, 3) - 0.3))
damp = step(0.60, 0.66, cloud(PH, PW, 3, 4) + 0.35 * step(0.75, 1.0, py))
tone = np.clip(tone * 0.80 + 0.10 + 0.05 * grain, 0, 1) * (1 - 0.22 * damp)
white = edge < 0.022      # the border they were printed with
tone = np.where(white, 0.80, tone)
save_png(os.path.join(OUT, "photo.png"), np.dstack([tone * 0.88 * fade, tone * 0.77 * fade, tone * 0.59 * fade, np.ones((PH, PW))]))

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

# ---------------------------------------------------------------- the frills: wet dark root, cream face, burnt rim, gills all the way

FH, FW = 256, 512
v = (np.arange(FH) + 0.5)[::-1, None] / FH * np.ones((1, FW))      # 1 at the rim, which is the top of the picture
u = (np.arange(FW) + 0.5)[None, :] / FW * np.ones((FH, 1))
warp = cloud(FH, FW, 6, 3) - 0.5
gills = 0.5 + 0.5 * np.sin((u + warp * 0.012) * math.tau * 46.0)
fork = 0.5 + 0.5 * np.sin((u + warp * 0.02) * math.tau * 92.0)
gill = np.where(v > 0.45, 0.55 * gills + 0.45 * fork, gills)
patch = cloud(FH, FW, 5, 4)
at = np.clip(v + warp * 0.16, 0, 1)
stops = [(0.0, (0.13, 0.035, 0.04)), (0.18, (0.3, 0.1, 0.085)), (0.42, (0.56, 0.36, 0.25)), (0.66, (0.7, 0.57, 0.41)), (0.84, (0.7, 0.47, 0.27)), (0.94, (0.58, 0.25, 0.09)), (1.0, (0.36, 0.13, 0.05))]
rgb = np.dstack([np.interp(at, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)])
rgb = rgb * (0.72 + 0.36 * gill * step(1.0, 0.55, v) + 0.2 * step(0.55, 1.0, v))[..., None] * (0.72 + 0.56 * patch)[..., None]
spots = step(0.62, 0.7, cloud(FH, FW, 22, 2)) * step(0.3, 0.6, v)
rgb = rgb * (1 - 0.14 * spots[..., None])
save_png(os.path.join(OUT, "frill.png"), np.dstack([rgb, np.ones((FH, FW))]))

# ---------------------------------------------------------------- its threads on a wall: a fan that forks and joins, thick at the foot

M = 512
felt = np.zeros((M, M))
heads = [(M * 0.5 + rng.normal(0, 16), M - 4.0, rng.normal(0, 0.95), 2.3, 420) for _ in range(34)]
steps = 0
while heads and steps < 260000:
    x, y, a, r, left = heads.pop()
    while left > 0 and 2 < x < M - 3 and 2 < y < M - 3 and r > 0.32:
        steps += 1
        left -= 1
        a = a * 0.996 + rng.normal(0, 0.075)
        x, y = x + math.sin(a), y - math.cos(a)
        r *= 0.9972
        k = int(r + 1)
        iy, ix = int(y), int(x)
        sub = felt[iy - k:iy + k + 1, ix - k:ix + k + 1]
        if sub.shape == (2 * k + 1, 2 * k + 1):
            gy, gx = np.mgrid[-k:k + 1, -k:k + 1]
            np.maximum(sub, np.clip(r + 0.6 - np.hypot(gx - (x - ix), gy - (y - iy)), 0, 1) * min(0.35 + r * 0.4, 1.0), out=sub)
        if rng.random() < 0.028:
            heads.append((x, y, a + rng.choice((-1, 1)) * rng.uniform(0.35, 1.0), r * rng.uniform(0.55, 0.85), int(left * 0.8)))
soft = felt.copy()
for _ in range(5):
    soft = (soft + np.roll(soft, 1, 0) + np.roll(soft, -1, 0) + np.roll(soft, 1, 1) + np.roll(soft, -1, 1)) / 5
alpha = np.clip(felt * 0.8 + soft * 0.45, 0, 1) * (0.42 + 0.6 * cloud(M, M, 9, 3))
tone = 0.62 + 0.22 * cloud(M, M, 12, 3)
save_png(os.path.join(OUT, "spread.png"), np.dstack([tone, tone * 0.88, tone * 0.72, np.clip(alpha, 0, 1)]))
