"""The torch: its outline as a turned part, and the paint, wear and dirt on it.

Lengths here are millimetres: `s` runs back from the front rim, `r` is the radius.
Run alone it writes the three maps to a folder: python torch_metal.py OUT
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paint import F, noise, png, step, strokes, tint, to_srgb  # noqa: E402

GRIP = 16.5
# (s, r, how sharp the edge is worn). Bezel, two fine grooves, bell, collar, grip, tail rings, tail grip, cap.
PROFILE = [
    (3.2, 22.4), (0.5, 22.9), (0.0, 23.5), (0.0, 25.9), (0.5, 26.7), (1.5, 27.5), (2.6, 27.8), (9.6, 27.8), (10.1, 27.4), (10.2, 26.9),
    (11.4, 26.9), (11.5, 27.4), (12.0, 27.8), (15.6, 27.8), (16.1, 27.4), (16.2, 26.9), (17.4, 26.9), (17.5, 27.4), (18.0, 27.8),
    (30.4, 27.8), (30.9, 27.5), (31.1, 26.8), (32.2, 26.8), (32.4, 27.2), (33.0, 27.4), (36.5, 26.8), (40.0, 25.6), (43.5, 23.9), (47.0, 21.9),
    (50.0, 20.4), (52.6, 19.6), (53.2, 19.1), (53.3, 18.3), (54.5, 18.3), (54.6, 19.0), (55.1, 19.4), (60.2, 19.4), (60.8, 19.0),
    (61.2, 17.6), (62.0, 16.9), (64.0, 16.5), (96.0, 16.5), (128.0, 16.5), (128.3, 15.7), (129.8, 15.7), (130.1, 16.9), (130.6, 17.3), (134.6, 17.3),
    (135.1, 16.9), (135.3, 16.2), (136.7, 16.2), (136.9, 17.3), (137.5, 17.8), (144.0, 17.8), (145.0, 17.9), (163.0, 17.9), (164.0, 17.9),
    (171.4, 17.9), (172.6, 17.4), (174.2, 15.9), (174.4, 15.0), (173.2, 14.6), (172.8, 14.0), (172.6, 7.0), (172.6, 0.0)]
KNURLED = ((64.6, 127.6), (145.2, 162.8))
SIDES = 56
W, H = 1024, 2048
STRIP = 0.90                    # the turned part fills the page up to here; small parts sit above it
TURNS = 2                       # the page goes round twice: nobody sees both sides at once
SWITCH = (0.015, 0.915, 0.40, 0.075)            # u, v, width, height of the switch plate on the page
BOWL = (0.45, 0.915, 0.53, 0.075)               # the reflector
PLATE = (13.0, 24.0)            # the switch plate, across and along, mm


def runs():
    p = np.array(PROFILE)
    return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])


def pingpong(v):
    v = v % 1.0
    return np.minimum(v, 1 - v) * 2


def surface(rng):
    """Paint the turned part. Returns colour, height (mm), roughness, metal, and texel sizes."""
    rows = int(H * STRIP)
    prof, run = np.array(PROFILE), runs()
    t = (np.arange(rows) + 0.5) / rows * run[-1]
    s, r = np.interp(t, run, prof[:, 0]), np.interp(t, run, prof[:, 1])
    u = (np.arange(W) + 0.5) / W
    mm_v = run[-1] / rows
    mm_u = np.maximum(math.pi * r, 6.0) / W         # half a turn is one page
    # a round page: noise has to meet itself after half a turn
    ang = u * math.tau
    P = np.stack([np.outer(r * 0.5, np.cos(ang)), np.repeat(t[:, None], W, 1), np.outer(r * 0.5, np.sin(ang))], -1).reshape(-1, 3).astype(F)
    n = lambda size, seed, octaves=1, gain=0.5, squash=(1, 1, 1): noise(P * np.array(squash, F), size, seed, octaves, gain).reshape(rows, W)
    S, R, U = np.repeat(s[:, None], W, 1), np.repeat(r[:, None], W, 1), np.repeat(u[None], rows, 0)

    # diamond knurl
    zone = np.zeros(rows)
    for a, b in KNURLED:
        zone = np.maximum(zone, step(s, a, a + 0.5) * step(s, b, b - 0.5))
    around = 32
    pitch = math.pi * GRIP / around * 1.25
    dia = np.minimum(pingpong(U * around + S / pitch), pingpong(U * around - S / pitch))
    Z = zone[:, None]
    knurl = np.clip(dia / 0.72, 0, 1)

    # where hands, shelves and floors have knocked it: outward edges
    edge = np.zeros(rows)
    d = np.diff(prof, axis=0)
    for i in range(1, len(prof) - 1):
        a, b = d[i - 1], d[i]
        turn = math.atan2(-(a[0] * b[1] - a[1] * b[0]), a @ b)          # positive when the edge sticks out
        if turn > 0.12 and prof[i, 1] > 15:
            wide = 0.55 if turn > 0.5 else 0.8
            edge = np.maximum(edge, np.exp(-((t - run[i]) / wide) ** 2) * min(1.0, 0.45 + turn))
    edge *= np.where(s < 8, 1.15, np.where((s > 165), 1.2, 0.92))
    broad, mid, fine, grain = n(21, 1, 3), n(5.5, 2, 4, 0.6), n(1.3, 3, 3), n(0.35, 4, 2)
    rough_line = mid * 0.55 + fine * 0.42 + grain * 0.22
    wear = edge[:, None] * 1.25 + rough_line * 0.70 + broad * 0.62 - 1.12
    # knocks: a dent with the coat gone round it
    dents = np.zeros((rows, W), F)
    for i in range(70):
        k = rng.integers(rows)
        if zone[k] > 0 or r[k] < 15:
            continue
        size = 0.35 + 1.3 * rng.random() ** 3
        if rng.random() < 0.6:                                          # most sit on an edge
            k = int(np.clip(run[1 + np.argmin(np.abs(run[1:-1] - t[k]))] / run[-1] * rows, 4, rows - 5))
        c = rng.integers(W)
        y0, y1 = max(k - 28, 0), min(k + 28, rows)
        x = np.arange(c - 44, c + 44)
        dx, dy = (x - c) * mm_u[k], (np.arange(y0, y1) - k)[:, None] * mm_v
        turn = rng.random() * 3.1
        q = np.hypot(dx * math.cos(turn) + dy * math.sin(turn), (dy * math.cos(turn) - dx * math.sin(turn)) * (1.2 + rng.random())) / size
        cols = x % W
        dents[y0:y1, cols] = np.maximum(dents[y0:y1, cols], np.clip(1.25 - q, 0, 1))
    wear = np.maximum(wear, dents * 1.3 + rough_line * 0.5 - 0.62)
    # the tips of the knurl shine where the palm has rubbed them
    rubbed = Z * step(knurl, 0.70, 0.97) * step(broad * 0.8 + mid * 0.35, -0.35, 0.55)
    bare = step(wear * (1 - Z), 0.0, 0.05)

    def scratch(count, longest, wide, seed, flat=0.0):
        g, lines = np.random.default_rng(seed), []
        for _ in range(count):
            k = g.integers(rows)
            if r[k] < 15 or (zone[k] > 0 and g.random() < 0.75):
                continue
            a = g.normal(flat, 0.55) if g.random() < 0.7 else g.random() * 3.1
            long_ = longest * g.random() ** 2 + 1.2
            m = 5
            bend = np.cumsum(g.normal(0, 0.10, m)) + a
            pts = np.cumsum(np.stack([np.cos(bend) * long_ / m / mm_u[k], np.sin(bend) * long_ / m / mm_v], 1), 0) + [g.integers(W), k]
            w_ = wide * (0.5 + g.random()) / ((mm_u[k] + mm_v) / 2)
            lines.append((pts, np.array([0.3, 1, 1, 0.8, 0.2]) * w_, 0.35 + 0.65 * g.random()))
        return strokes((rows, W), lines, wrap=True)
    hair = scratch(520, 14, 0.09, 11) * (0.65 + 0.35 * np.clip(fine + 0.4, 0, 1))
    deep = scratch(46, 11, 0.20, 12, 0.5) * step(fine * 0.6 + grain, -0.42, -0.1)
    hair *= 1 - 0.8 * Z

    # dirt: packed in the grooves, thin film on top, skin and soot between the diamonds
    groove = np.zeros(rows)
    for i in range(1, len(prof) - 1):
        a, b = d[i - 1], d[i]
        turn = math.atan2(-(a[0] * b[1] - a[1] * b[0]), a @ b)
        if turn < -0.3 and prof[i, 1] > 14:
            groove = np.maximum(groove, np.exp(-((t - run[i]) / 0.75) ** 2))
    packed = groove[:, None] * step(mid * 0.7 + broad * 0.5 + fine * 0.3, -0.55, 0.15)
    valley = Z * step(knurl, 0.42, 0.02) * step(broad + mid * 0.6, -0.7, 0.35)
    film = step(n(16, 7, 5, 0.6) + 0.25 * fine, 0.10, 0.85) * 0.20 + step(n(3.0, 8, 4, 0.65), 0.35, 0.8) * 0.20
    dirt = np.maximum(np.maximum(packed, valley * 0.6), film * (1 - bare * 0.7))
    # grease: long smears that polish the coat
    grease = step(n(9, 9, 3, 0.5, (1, 0.35, 1)), 0.05, 0.5)
    # rust from the steel spring bleeds out of the tail thread, white bloom on bare metal
    bleed_ = np.exp(-np.abs(s - 136.0) / 2.6) + 0.8 * np.exp(-np.abs(s - 129.0) / 1.6) + np.where(s > 172.4, 0.8, 0) * step(r, 15, 14.4)
    rust = np.clip(bleed_[:, None], 0, 1) * step(n(5, 13, 4, 0.6) + 0.2 * fine, -0.05, 0.6)
    bloom = bare * step(n(2.2, 14, 3, 0.6), 0.15, 0.6)

    col = tint((0.068, 0.067, 0.063), (0.122, 0.119, 0.112), step(broad + mid * 0.4, -0.6, 0.7))
    col = col * (1 + 0.55 * Z)[..., None]            # the cut faces of the knurl took the coat worse
    # the coat has gone brownish-grey and thin next to where it is lost
    rim = step(wear, -0.16, 0.0) * (1 - bare) * (1 - Z)
    col = tint(col, (0.100, 0.088, 0.074), rim * 0.7)
    steel = tint((0.56, 0.55, 0.53), (0.36, 0.34, 0.31), step(fine + 0.6 * grain, -0.3, 0.6))
    steel = tint(steel, (0.50, 0.50, 0.48), bloom * 0.6)
    col = tint(col, steel, bare)
    col = tint(col, (0.52, 0.51, 0.48), rubbed * 0.85)
    col = tint(col, (0.40, 0.39, 0.37), np.clip(hair * 0.55 + deep * 0.85, 0, 1) * (1 - bare * 0.6))
    col = tint(col, (0.100, 0.082, 0.060), dirt * 0.62)
    col = tint(col, (0.115, 0.042, 0.014), rust * 0.75)
    metal = np.clip(0.80 + bare * 0.2 + rubbed * 0.4 + deep * 0.4, 0, 1) * (1 - np.clip(dirt * 0.8 + rust, 0, 1))
    rough = 0.43 + 0.07 * broad + 0.05 * mid - grease * 0.10 + bare * (0.02 + 0.1 * bloom) + dirt * 0.36 + rust * 0.35 + hair * 0.08 + Z * 0.05
    high = Z * np.minimum(knurl, 0.92) * 0.42 - bare * 0.035 * (1 - Z) - dents * 0.16 - hair * 0.012 - deep * 0.05
    high += packed * 0.10 * (0.6 + 0.4 * fine) + valley * 0.05 + grain * 0.0035 + fine * 0.004 + rust * 0.02 * (1 + grain)
    # rubber disc let into the tail cap
    disc = step(R, 14.4, 13.9) * (S > 171)
    rib = 0.5 + 0.5 * np.cos(R * math.tau / 2.2)
    col = tint(col, tint((0.020, 0.019, 0.018), (0.055, 0.047, 0.037), step(fine + rib * 0.5 + mid, 0.6, -0.4)), disc)
    rough, metal, high = rough + (0.80 - rough) * disc, metal * (1 - disc), high * (1 - disc) + disc * rib * 0.25
    return col, high, np.clip(rough, 0.12, 0.95), metal, mm_u, mm_v


def switch(shape):
    """A pressed plate with a soft rubber button let into it. Planar page, x across, y along, in mm."""
    h, w = shape
    x, y = np.meshgrid(((np.arange(w) + 0.5) / w - 0.5) * (PLATE[0] + 4), ((np.arange(h) + 0.5) / h - 0.5) * (PLATE[1] + 4))
    P = np.stack([x, y, np.zeros_like(x)], -1).reshape(-1, 3).astype(F)
    n = lambda size, seed, octaves=1: noise(P, size, seed, octaves, 0.6).reshape(h, w)
    def inside(a, b, corner):               # distance in from a rounded outline, negative outside
        qx, qy = np.abs(x) - a / 2 + corner, np.abs(y) - b / 2 + corner
        return corner - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
    plate, rubber = inside(PLATE[0], PLATE[1], 3.0), inside(PLATE[0] - 5.0, PLATE[1] - 9.0, 3.0)
    mid, fine, grain = n(4, 41, 4), n(1.1, 42, 3), n(0.3, 43, 2)
    wear = np.exp(-(plate / 0.55) ** 2) * 1.2 + np.exp(-((rubber + 0.9) / 0.35) ** 2) * 0.55 + mid * 0.45 + fine * 0.35 - 0.92
    bare = step(wear, 0, 0.05) * (rubber < 0)
    pad = step(rubber, -0.1, 0.1)
    gap = np.exp(-((rubber + 0.15) / 0.45) ** 2)
    dot = np.cos(x * math.tau / 1.5) * np.cos(y * math.tau / 1.5)       # little pips so a thumb can find it
    shine = np.exp(-((x + 0.6) ** 2 + (y - 1.0) ** 2) / 9)              # polished by one thumb
    col = tint((0.090, 0.090, 0.093), (0.150, 0.146, 0.140), step(mid, -0.4, 0.5))
    col = tint(col, (0.36, 0.35, 0.33), bare)
    col = tint(col, tint((0.017, 0.0165, 0.016), (0.040, 0.035, 0.029), step(mid + fine * 0.5, -0.1, 0.7) * (1 - shine)), pad)
    col = tint(col, (0.105, 0.085, 0.060), np.clip(gap * step(mid, -0.7, 0.2) * 0.8 + pad * step(dot, 0.1, -0.7) * 0.30, 0, 1))
    rough = 0.42 + mid * 0.05 + bare * 0.03 + pad * (0.34 - 0.26 * shine) + gap * 0.3
    high = -bare * 0.03 + pad * step(dot, 0.1, 0.8) * 0.13 * (1 - 0.6 * shine) + grain * 0.006 + gap * 0.05 * fine
    return col, high, np.clip(rough, 0.15, 0.95), np.clip((0.80 + bare * 0.2) * (1 - pad) * (1 - gap), 0, 1), (PLATE[0] + 4) / w, (PLATE[1] + 4) / h


def bowl(shape):
    """The reflector: bright metal with a skin of dust, dull at the bottom where the lamp has cooked it."""
    h, w = shape
    v, u = np.meshgrid((np.arange(h) + 0.5) / h, (np.arange(w) + 0.5) / w, indexing="ij")
    P = np.stack([np.cos(u * math.tau) * 12, v * 40, np.sin(u * math.tau) * 12], -1).reshape(-1, 3).astype(F)
    n = lambda size, seed, octaves=1: noise(P, size, seed, octaves, 0.6).reshape(h, w)
    dust = step(n(7, 51, 4), -0.1, 0.7)
    peel = n(1.3, 52, 1)
    cooked = step(v, 0.55, 0.85)
    col = tint(tint((0.72, 0.72, 0.69), (0.42, 0.37, 0.28), dust * 0.7), (0.20, 0.15, 0.09), cooked * 0.7)
    return col, peel * 0.05, 0.16 + dust * 0.3 + cooked * 0.2, 1 - dust * 0.5, 0.15, 0.15


def slope(high, mm_u, mm_v, wrap):
    mm_u = np.broadcast_to(np.asarray(mm_u, F).reshape(-1, 1), high.shape)
    du = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) / (2 * mm_u)
    dv = np.zeros_like(high)
    dv[1:-1] = (high[2:] - high[:-2]) / (2 * mm_v)
    if not wrap:
        du[:, [0, -1]] = 0
    n = np.stack([-du, -dv, np.ones_like(du)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def paint():
    """Returns albedo (linear), normal (-1..1) and orm for the whole page, row 0 at the bottom."""
    rng = np.random.default_rng(5)
    alb, nor, orm = np.full((H, W, 3), 0.03, F), np.zeros((H, W, 3), F), np.ones((H, W, 3), F)
    nor[..., 2] = 1
    rows = int(H * STRIP)

    def put(y, x, part, wrap):
        col, high, rough, metal, mu, mv = part
        h, w = high.shape
        alb[y:y + h, x:x + w] = col
        nor[y:y + h, x:x + w] = slope(high, mu, mv, wrap)
        orm[y:y + h, x:x + w, 1], orm[y:y + h, x:x + w, 2] = rough, metal
    put(0, 0, surface(rng), True)
    for (u, v, w, h), make in ((SWITCH, switch), (BOWL, bowl)):
        put(int(v * H), int(u * W), make((int(h * H), int(w * W))), False)
    alb[rows:int(SWITCH[1] * H)] = alb[rows - 1]
    return alb, nor, orm


if __name__ == "__main__":
    out = sys.argv[1]
    a, n_, o = paint()
    png(os.path.join(out, "torch_albedo.png"), to_srgb(a))
    png(os.path.join(out, "torch_normal.png"), n_ * 0.5 + 0.5)
    png(os.path.join(out, "torch_orm.png"), o)
