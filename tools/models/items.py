"""Everything the player can pick up (assets/models/own/items), as real objects at true size.

  blender -b --factory-startup -P tools/models/items.py -- [--only bottle,jar] [--cache DIR]

One GLB with a node per piece, called <item>-<kind>, and one page of texture per set:
  wares   what has glass or plastic round it, with its labels, lids and contents
  metal   tins, keys, the battery
  cloth   paper, bandage, rope
`solid` is ordinary matter (colour, normal, occlusion-roughness-metal; vertex colour multiplies the
colour). `glass` is drawn by src/shaders/item_glass.gdshader: there the colour is the dirt on it and
the metal channel how thick that dirt lies; vertex colour red is the inner radius as a share of the
outer, green how full it is behind that spot, blue the outer radius in decimetres.
`label`, `lid` and `peach` are what is left over when src/world/shatter.gd breaks the glass.
"""
import argparse
import math
import os
import random
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import items_kit as K  # noqa: E402
from items_kit import F, TAU, Mesh, Page, Turned, Chart, fillet, flat, lerp, rgb, smooth, fbm, noise, cells, ridged, blur  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--only", default="", help="repaint only charts whose name starts so")
ap.add_argument("--cache", default="")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "items")
os.makedirs(OUT, exist_ok=True)

wares, metal, cloth = Page("wares"), Page("metal"), Page("cloth")
pieces = []          # (item, kind, page, Mesh)


def piece(item, kind, page, crease=38):
    m = Mesh("%s-%s" % (item, kind), crease)
    pieces.append((item, kind, page, m))
    return m


# Real albedo, linear. Old paper is far darker than it looks in the hand.
PAPER = rgb(0.315, 0.255, 0.158)
INK = rgb(0.035, 0.03, 0.03)
DIRT = rgb(0.115, 0.088, 0.058)
DUST = rgb(0.26, 0.235, 0.19)
STEEL = rgb(0.33, 0.325, 0.31)


def filth(c, k=0.35, low=0.0):
    """What the air, hands and damp left on everything alike: a brown film in patches, black in every hollow,
    more of it towards the foot (`low`: metres up from the bottom that stood in the wet)."""
    n = fbm(c.P, 34, 4, c.seed + 101)
    film = k * (0.30 + 0.85 * smooth(-0.30, 0.45, n + 0.35 * c.n2))
    if low:
        film = film + smooth(low, 0.0, c.P[..., 1] + c.n1 * low * 0.45) * 0.45
    # Dirt darkens. What is darker than dirt already (rust, old rubber) stays as it is.
    c.layer(np.clip(film, 0, 0.9), np.minimum(c.col, lerp(DIRT * 0.55, DIRT * 0.95, smooth(-0.5, 0.5, c.n3)[..., None])), None, None, 0.00003)
    c.rough = np.clip(c.rough + film * 0.45, 0, 1).astype(F)
    deep = np.clip((blur(c.h, 4) - c.h) * c.pits * 2, 0, 1)
    c.stain(deep * 0.75, (0.30, 0.235, 0.17))


# ---------------------------------------------------------------- glass

def glass_dirt(c, film=0.16, dust=0.7, splash=0.03, seams=True, drops=1.0, ripple=0.00007):
    """Fifty years on a shelf: a greasy film, dust where it could lie, dried drops, mud at the foot."""
    c.base(DUST * 0.8, 0.13, 0.0)
    ht = c.P[..., 1]
    k = film * (0.75 + 0.9 * c.n1 + 0.7 * c.n2)
    # Runs: water found the same ways down again and again, and left them cleaner in the middle.
    streak = fbm(c.P, (150, 9, 150), 4, c.seed + 3)
    k = k + film * 0.9 * smooth(0.1, 0.7, streak) - film * 0.5 * smooth(0.15, 0.6, -streak)
    settled = smooth(0.18, 0.85, c.up) * dust * (0.72 + 0.5 * c.n2 + 0.35 * c.n3)
    k = np.maximum(k, settled)
    # Dried drops: a ring of lime round a clean middle.
    d1, d2, who = cells(c.P, 95, c.seed)
    d1 = d1 + 0.10 * c.n2 + 0.05 * c.n3
    size = 0.05 + 0.26 * who ** 3
    ring = np.exp(-(((d1 - size) / 0.05) ** 2)) * (who > 0.62)
    k = k + ring * 0.16 * drops * np.clip(0.5 + 1.1 * c.n3 + 0.6 * c.n2, 0, 1.4)
    fine = smooth(0.32, 0.6, fbm(c.P, 900, 2, c.seed + 5))
    k = k + fine * 0.10 * (0.6 + c.n1)
    c.col = c.col * (1 + 0.25 * c.n2[..., None])
    # Mud thrown up from whatever it stood on.
    foot = smooth(splash * 1.6, 0.0, ht + c.n2 * splash * 0.5 + c.n3 * 0.004)
    c.layer(foot, DIRT * 1.25, 0.9)
    k = np.maximum(k, foot * (0.55 + 0.4 * c.n2 + 0.3 * c.n3))
    c.metal = np.clip(k, 0.015, 0.96).astype(F)
    c.rough = np.clip(0.07 + c.metal * 0.75 + 0.05 * c.n1, 0.05, 1).astype(F)
    # Pressed in an iron mould: never quite flat, and the mould's own seam up both sides.
    c.h += fbm(c.P, 42, 2, c.seed + 9) * ripple * 3.2 + fbm(c.P, 130, 2, c.seed + 13) * ripple * 0.7
    c.h += c.metal * (c.n3 * 0.00002 + 0.00002)
    if seams:
        for s in (0.25, 0.75):
            c.h += np.exp(-((c.dx(s * c.wm) / 0.0006) ** 2)) * 0.00016


def bottle_outline():
    sh = []
    for i in range(11):
        t = i / 10
        k = 0.5 + 0.5 * math.cos(math.pi * t ** 0.94)
        sh.append((0.0146 + 0.0212 * k ** 0.86, 0.170 + 0.064 * t))
    return fillet([(0.0, 0.0125), (0.013, 0.0100, 0.006), (0.0255, 0.0016, 0.003), (0.0300, 0.0, 0.002), (0.0352, 0.0010, 0.004), (0.0360, 0.012, 0.004), (0.0360, 0.060), (0.0357, 0.115)], 2) \
        + sh + fillet([(0.0142, 0.243), (0.0136, 0.2655, 0.001), (0.0158, 0.2668, 0.0014), (0.0160, 0.2762, 0.002), (0.0148, 0.2782, 0.001), (0.0150, 0.2885, 0.0022), (0.0128, 0.2900, 0.0012), (0.0102, 0.2890, 0.002), (0.0097, 0.279), (0.0095, 0.262)], 2)


def wonky(amount, seed=0.0, sag=0.0):
    """Nothing turned out of a mould perfectly round, or stayed so."""
    def warp(q):
        a = math.atan2(q[0], q[2])
        k = 1 + amount * (math.sin(2 * a + seed) + 0.6 * math.sin(3 * a - seed * 2 + q[1] * 25))
        return np.array([q[0] * k + sag * q[1] * math.sin(seed), q[1], q[2] * k + sag * q[1] * math.cos(seed)])
    return warp


def wrap_label(m, chart, r, y0, y1, a0, a1, nu, nv, inside, lift, thick=0.00022, col=None, seed=0, warp=None):
    """A paper label glued round something of radius `r`, from angle a0 to a1. `lift(u, v)`: how far it has come away."""
    def place(u, v):
        a = lerp(a0, a1, u)
        d = r + 0.0003 + max(lift(u, v), 0.0)
        q = np.array([math.sin(a) * d, lerp(y0, y1, v), math.cos(a) * d])
        return warp(q) if warp else q
    m.sheet(chart, nu, nv, inside, place, thick, col, seed)


def label_chart(name, r, y0, y1, a0, a1, dens):
    def pos(u, v):
        a = lerp(a0, a1, u)
        return np.stack([np.sin(a) * r, lerp(y0, y1, v), np.cos(a) * r], -1)
    return Chart(name, r * (a1 - a0), y1 - y0, pos, dens)


def n1d(x, y, f, seed=0):
    return float(noise(np.array([[x, y, seed * 1.7]], F), f, seed)[0])


def old_paper(c, col=PAPER, damp=0.7, fox=0.6, seed=0, thin=0.0):
    """Paper that has been wet and dried for fifty years: tide lines, foxing, cockles, torn threads at the edge."""
    c.base(col, 0.93, 0.0)
    fib = fbm(c.P, 1500, 2, seed + 2)
    c.col = c.col * (1 + 0.10 * c.n3 + 0.07 * fib + 0.10 * c.n1)[..., None]
    # Water crept in from an edge and dried: clean behind, brown at the line where it stopped, nothing past it.
    low = fbm(c.P, 13, 3, seed + 60) + 0.10 * c.n2 + 0.03 * c.n3
    for lv, s_ in ((0.12, 0.8), (-0.22, 0.55), (0.42, 0.45)):
        wet = np.clip((lv - low) / 0.45, 0, 1)
        line = np.where(low < lv, (1 - wet) ** 9, 0) * smooth(0.0, 0.012, lv - low)
        c.stain((low < lv) * (0.22 + 0.45 * (1 - wet) ** 3) * damp * s_ * smooth(0.0, 0.02, lv - low), (0.70, 0.54, 0.36))
        c.stain(line * damp * s_, (0.42, 0.27, 0.14))
    c.stain(smooth(-0.15, 0.55, fbm(c.P, 34, 4, seed + 77)) * damp * 0.55, (0.60, 0.47, 0.31))
    d1, _d2, who = cells(c.P, 120, seed + 8)
    c.stain(smooth(0.30, 0.08, d1) * (who > 0.68) * fox, (0.5, 0.27, 0.12))
    c.stain(smooth(0.1, 0.7, c.n2) * 0.35, (0.72, 0.62, 0.48))
    c.h += fbm(c.P, 60, 3, seed + 5) * 0.00035 + ridged(c.P, 95, 2, seed + 71) * 0.00010 + fib * 0.000012


def torn_edge(c, inside, width=0.0022):
    """Where the paper tore the fibres show paler; the rim is dirty."""
    f = np.vectorize(inside)(c.u, c.v).astype(F)
    c.layer(smooth(width * 1.6, width * 0.5, f + c.n3 * width * 0.5) * 0.65, PAPER * 1.15, 0.97)
    c.stain(smooth(width * 4.5, 0.0, f) * 0.45, (0.55, 0.42, 0.28))
    return f


def make_bottle():
    t = Turned("bottle_wall", bottle_outline(), 0.86)
    warp = wonky(0.006, 1.1, 0.012)

    def col(u, v, q):
        r, y = math.hypot(q[0], q[2]), q[1]
        k = 0.905
        if y < 0.022:
            k = lerp(0.52, 0.905, float(smooth(0.004, 0.022, y)))
        if y > 0.205:
            k = lerp(0.905, 0.70, float(smooth(0.205, 0.245, y)))
        if y > 0.264:
            k = 0.60
        return (k, 0.0, max(r, 0.004) * 10, 1)
    g = piece("bottle", "glass", wares)
    g.turned(t, 28, warp, col)

    def paint(c):
        glass_dirt(c, film=0.12, dust=0.62, splash=0.026)
        # Inside: what was left in it dried down in rings.
        ht = c.P[..., 1]
        for y, w, s in ((0.047, 0.0011, 0.5), (0.0405, 0.0008, 0.32), (0.033, 0.0014, 0.4)):
            c.layer(np.exp(-(((ht - y - c.n1 * 0.0022) / w) ** 2)) * s * (c.up < 0.4), DIRT * 0.7)
            c.metal = np.maximum(c.metal, np.exp(-(((ht - y - c.n1 * 0.0022) / w) ** 2)) * s * (0.6 + c.n3))
        # Where somebody's hand last held it.
        for x, y, s in ((0.10, 0.135, 1.0), (0.118, 0.112, 0.9), (0.113, 0.090, 0.8), (0.012, 0.125, 1.1)):
            e = ((c.dx(x) / 0.0085) ** 2 + ((c.y - y - 0.03) / 0.0115) ** 2) / s
            print_ = 0.5 + 0.5 * np.sin(np.sqrt(np.maximum(e, 0)) * 21 + c.n2 * 2)
            c.metal = c.metal * (1 - smooth(1.15, 0.7, e) * (0.35 + 0.35 * print_))
        # A row of dots and a plain ring pressed into the heel: a mould's marks, nobody's name.
        band = np.exp(-(((ht - 0.0225) / 0.0007) ** 2))
        c.h += band * 0.00016 * (c.up < 0.5)
        d = np.abs(((c.x / c.wm * 46) % 1.0) - 0.5)
        c.h += smooth(0.30, 0.18, np.hypot(d, (ht - 0.0175) / 0.0032)) * 0.00025 * (c.up < 0.5) * (c.x < c.wm * 0.36)
    wares.add(t.chart, paint)

    s = piece("bottle", "solid", wares, 50)
    # Silt in the bottom.
    silt = Turned("bottle_silt", [(0.0318, 0.0045), (0.0322, 0.010), (0.0320, 0.0170), (0.0295, 0.0168), (0.020, 0.0150), (0.010, 0.0148), (0.0, 0.0150)], 0.5)

    def settle(q):
        r = math.hypot(q[0], q[2])
        if q[1] > 0.012:
            q = q + np.array([0, 0.0034 * n1d(q[0], q[2], 55, 3) + 0.0011 * (r / 0.032) + 0.05 * q[0], 0])
        return warp(q)
    s.turned(silt, 20, settle)

    def paint_silt(c):
        c.base(DIRT * 0.75, 0.96)
        c.layer(smooth(-0.1, 0.5, c.n2), DIRT * 0.4)
        c.layer(smooth(0.25, 0.6, fbm(c.P, 260, 2, 4)), DIRT * 1.5)
        c.h += c.n2 * 0.0012 + c.n3 * 0.0005
    silt.chart.occlude = False
    wares.add(silt.chart, paint_silt)

    # The label: more gone than left.
    r, y0, y1, a0, a1 = 0.0360, 0.052, 0.138, -1.25, 1.22

    def inside(u, v):
        x, y = u * 0.089, v * 0.086
        n = n1d(x, y, 55, 5) * 0.55 + n1d(x, y, 160, 6) * 0.25 + n1d(x, y, 520, 7) * 0.09
        edge = min(x, 0.089 - x, y, 0.086 - y) / 0.012
        bite = min(math.hypot(x - 0.082, y - 0.070) / 0.040, math.hypot(x - 0.012, y - 0.006) / 0.030, math.hypot(x - 0.055, y - 0.0) / 0.018)
        return min(edge * 0.55 + n * 0.35, (bite - 0.8) * 1.4 + n * 0.8) * 0.012

    def lift(u, v):
        f = inside(u, v) / 0.012
        n = 0.5 + n1d(u * 0.089, v * 0.086, 38, 21)
        loose = float(smooth(0.42, 0.0, f)) * max(n, 0) ** 1.5
        return 0.0060 * loose + 0.00025 * max(n1d(u * 0.089, v * 0.086, 90, 22), 0)
    lab = label_chart("bottle_label", r, y0, y1, a0, a1, 1.0)
    for part in (s, piece("bottle", "label", wares)):
        wrap_label(part, lab, r, y0, y1, a0, a1, 22, 20, inside, lift, warp=warp, seed=3)

    def paint_label(c):
        old_paper(c, PAPER * 0.95, damp=0.95, seed=4)
        w, h = c.wm, c.hm
        # What the printer drew: two rules, an oval with a sprig in it, lines of small print. The ink has mostly gone.
        ink = c.lines([(0.004, h - 0.005, w - 0.004, h - 0.005), (0.004, h - 0.0066, w - 0.004, h - 0.0066), (0.004, 0.005, w - 0.004, 0.005), (0.004, 0.0066, w - 0.004, 0.0066)], 0.0006)
        e = np.hypot((c.x - w * 0.42) / 0.024, (c.y - h * 0.60) / 0.017)
        ink = np.maximum(ink, smooth(0.045, 0.02, np.abs(e - 1.0)))
        ink = np.maximum(ink, smooth(0.03, 0.012, np.abs(e - 0.9)) * 0.8)
        sprig = [(w * 0.42, h * 0.60 - 0.011, w * 0.42 + 0.001, h * 0.60 + 0.010, 0.0006)]
        r_ = random.Random(3)
        for i in range(7):
            y = h * 0.60 - 0.008 + i * 0.0026
            for sgn in (-1, 1):
                sprig.append((w * 0.42, y, w * 0.42 + sgn * r_.uniform(0.005, 0.0085), y + r_.uniform(0.002, 0.005), 0.0014))
        ink = np.maximum(ink, c.lines(sprig, 0.001) * 0.9)
        ink = np.maximum(ink, c.lines(K.greek(c, 0.010, w - 0.014, 0.0255, 5, 0.0036, 0.0022, 8), 0.0004) * 0.85)
        keep = smooth(-0.75, -0.05, fbm(c.P, 70, 4, 91)) * (0.65 + 0.35 * smooth(-0.3, 0.3, c.n3))
        c.layer(ink * keep * 0.95, rgb(0.030, 0.050, 0.030), 0.85)
        torn_edge(c, inside)
        c.stain(smooth(0.03, 0.0, c.y) * 0.6, (0.5, 0.36, 0.22))
        filth(c, 0.34)
        c.dust(0.2)
    wares.add(lab, paint_label)


# ---------------------------------------------------------------- the jar

def make_jar():
    body = fillet([(0.0, 0.0062), (0.030, 0.0050, 0.006), (0.0385, 0.0, 0.003), (0.0465, 0.0004, 0.005), (0.0500, 0.010, 0.006), (0.0500, 0.045), (0.0499, 0.080), (0.0496, 0.0985, 0.007), (0.0465, 0.1105, 0.007), (0.0428, 0.1165, 0.003), (0.0432, 0.1200, 0.001), (0.0452, 0.1212, 0.0008), (0.0452, 0.1236, 0.0008), (0.0425, 0.1252, 0.001), (0.0425, 0.130)], 2)
    t = Turned("jar_wall", body, 0.80)
    warp = wonky(0.004, 2.3)
    fill = 0.1035

    def col(u, v, q):
        r, y = math.hypot(q[0], q[2]), q[1]
        k = lerp(0.70, 0.925, float(smooth(0.004, 0.018, y)))
        return (k, float(smooth(fill + 0.0012, fill - 0.0012, y)), max(r, 0.004) * 10, 1)
    g = piece("jar_peaches", "glass", wares)
    g.turned(t, 28, warp, col)

    def paint(c):
        glass_dirt(c, film=0.10, dust=0.62, splash=0.016, drops=0.8)
        ht = c.P[..., 1]
        # Scum where the syrup used to reach.
        mark = np.exp(-(((ht - fill - 0.0035 - c.n1 * 0.0012) / 0.0022) ** 2)) * (0.65 + 0.4 * c.n2 + 0.3 * c.n3) * (c.up < 0.75)
        c.layer(mark, rgb(0.09, 0.045, 0.018))
        c.metal = np.maximum(c.metal, mark * 0.8)
        # Rust that ran down from under the lid.
        rr = random.Random(12)
        for _ in range(15):
            x, ln, w = rr.uniform(0, c.wm), rr.choice([0.012, 0.02, 0.03, 0.055]) * rr.uniform(0.6, 1.2), rr.uniform(0.0008, 0.0026)
            d = c.drip(x, c.hm * 0.872, ln, w, rr.randint(0, 99)) * (0.55 + 0.5 * c.n3 + 0.3)
            c.layer(d, rgb(0.13, 0.052, 0.020), 0.9)
            c.metal = np.maximum(c.metal, d * 0.85)
        # Pressed in the glass on the far side: an oval and a branch with two fruit.
        cx, cy = c.wm * 0.5, 0.115
        e = np.hypot(c.dx(cx) / 0.030, (c.y - cy) / 0.021)
        rel = smooth(0.06, 0.02, np.abs(e - 1.0)) * 0.7
        for fx, fy, fr in ((-0.007, -0.003, 0.0072), (0.0078, 0.001, 0.0066)):
            rel = np.maximum(rel, np.sqrt(np.clip(1 - ((c.dx(cx + fx)) ** 2 + (c.y - cy - fy) ** 2) / fr ** 2, 0, 1)))
        rel = np.maximum(rel, c.lines([(cx - 0.007, cy + 0.004, cx, cy + 0.012), (cx + 0.0078, cy + 0.007, cx, cy + 0.012), (cx, cy + 0.012, cx + 0.012, cy + 0.0145), (cx, cy + 0.012, cx - 0.013, cy + 0.0135)], 0.0022) * 0.8)
        c.h += blur(rel.astype(F), 1) * 0.0007
    wares.add(t.chart, paint)

    s = piece("jar_peaches", "solid", wares, 44)
    # Lid: a pressed steel cap, its enamel mostly lifted off by rust.
    lid = Turned("jar_lid", fillet([(0.0448, 0.1222), (0.0478, 0.1224, 0.0011), (0.0480, 0.1252, 0.001), (0.0466, 0.1268, 0.0008), (0.0466, 0.1468, 0.0026), (0.0424, 0.1494, 0.0012), (0.0405, 0.1494, 0.0012), (0.0392, 0.1478, 0.0010), (0.0290, 0.1478, 0.0010), (0.0275, 0.1488, 0.0010), (0.0, 0.1490)], 1), 1.0)
    dents = [((0.030, 0.150, 0.032), 0.014, 0.0022), ((-0.047, 0.140, 0.012), 0.010, 0.0016), ((0.005, 0.150, -0.012), 0.022, 0.0012)]

    def bash(q):
        q = warp(q)
        for at, size, deep in dents:
            d = np.linalg.norm(q - np.array(at))
            w = math.exp(-(d / size) ** 2) * deep
            n = np.array([q[0] * 8, 1.0 if q[1] > 0.1455 else 0.0, q[2] * 8])
            q = q - n / max(np.linalg.norm(n), 1e-6) * w
        return q
    s.turned(lid, 28, bash)
    piece("jar_peaches", "lid", wares, 44).turned(lid, 24, bash)

    def paint_lid(c):
        ht, r = c.P[..., 1], np.hypot(c.P[..., 0], c.P[..., 2])
        c.base(STEEL, 0.5, 0.55)
        paint_ = rgb(0.34, 0.27, 0.12) * (1 + 0.15 * c.n1[..., None])
        c.layer(np.ones_like(ht), paint_, 0.5, 0.0, 0.00012)
        # The grip rolled into its side.
        side = smooth(0.128, 0.130, ht) * smooth(0.1450, 0.1430, ht) * (r > 0.0458)
        c.h += side * (np.abs(((c.x / c.wm * 84) % 1.0) - 0.5) * 2) ** 1.4 * 0.00055
        edge = np.exp(-(((ht - 0.1475) / 0.0018) ** 2)) * (r > 0.041) + np.exp(-(((ht - 0.1235) / 0.0025) ** 2)) * 1.2
        c.rust(0.42 + 0.42 * edge + 0.22 * smooth(0.020, 0.042, r) * (ht > 0.1465) + 0.20 * side, 3, 1.0, 0.0003)
        c.layer(c.scratches(26, 0.02, 0.00025, 5) * smooth(0.3, -0.1, c.n2) * 0.5, STEEL * 0.8, 0.45, 0.4)
        filth(c, 0.30)
        c.dust(0.5)
    wares.add(lid.chart, paint_lid)

    # Peaches, halved, gone brown in their own syrup. Deeper in, the syrup swallows the light.
    half = Turned("jar_peach", [(0.0, -0.0225), (0.0105, -0.0208), (0.0185, -0.0155), (0.0238, -0.0085), (0.0252, -0.0030), (0.0243, 0.0), (0.0180, 0.0016), (0.0125, 0.0020), (0.0098, 0.0004), (0.0070, -0.0040), (0.0035, -0.0066), (0.0, -0.0072)], 1.0)
    rr = random.Random(5)
    k = 0
    for layer_, (y, turn) in enumerate(((0.0275, 0.15), (0.0545, 1.2), (0.0800, 2.35))):
        for j in range(3):
            a = turn + TAU * j / 3 + rr.uniform(-0.12, 0.12)
            cut_out = [1, 0, 1, 0, 1, 1, 1, 0, 0][k]
            k += 1
            out = np.array([math.sin(a), 0, math.cos(a)])
            axis = out * (1 if cut_out else -1) + np.array([rr.uniform(-0.22, 0.22), rr.uniform(-0.25, 0.3), rr.uniform(-0.22, 0.22)])
            axis /= np.linalg.norm(axis)
            sx = np.cross([0.1, 1, 0.05], axis)
            sx /= np.linalg.norm(sx)
            sz = np.cross(sx, axis)
            size = rr.uniform(0.93, 1.06)
            at = out * (0.0372 if cut_out else 0.0215) + np.array([0, y + rr.uniform(-0.003, 0.003), 0])
            seed = rr.randint(0, 99)
            spin = rr.uniform(0, TAU)

            def put(q, at=at, sx=sx, axis=axis, sz=sz, size=size, seed=seed, spin=spin):
                a_ = math.atan2(q[0], q[2])
                rad = math.hypot(q[0], q[2])
                q = q * size * (1 + 0.05 * n1d(q[0], q[2], 60, seed) - 0.045 * math.exp(-((math.sin(a_ * 0.5)) / 0.12) ** 2) * (rad / 0.025))
                x, z = q[0] * math.cos(spin) - q[2] * math.sin(spin), q[0] * math.sin(spin) + q[2] * math.cos(spin)
                w = at + sx * x + axis * q[1] + sz * z
                rr_ = math.hypot(w[0], w[2])
                if rr_ > 0.0455:
                    w[0], w[2] = w[0] * 0.0455 / rr_, w[2] * 0.0455 / rr_
                w[1] = min(max(w[1], 0.0085), 0.1015)
                return w

            def deep(u, v, q, put=put):
                w = put(q)
                d = 0.0458 - math.hypot(w[0], w[2])
                return (math.exp(-d * 38), math.exp(-d * 85), math.exp(-d * 170), 1)
            s.turned(half, 13, put, deep)

    piece("jar_peaches", "peach", wares, 50).turned(half, 12, None, lambda u, v, q: (0.62, 0.50, 0.42, 1))

    def paint_peach(c):
        r = np.hypot(c.P[..., 0], c.P[..., 2])
        ang = c.u * TAU
        flesh = lerp(rgb(0.315, 0.135, 0.030), rgb(0.150, 0.054, 0.014), smooth(-0.4, 0.5, c.n1 + c.n2 * 0.5)[..., None])
        c.base(flesh, 0.42)
        fibre = noise(np.stack([np.sin(ang) * 0.02, r * 0.10, np.cos(ang) * 0.02], -1), 900, 6) + 0.6 * noise(np.stack([np.sin(ang) * 0.02, r * 0.05, np.cos(ang) * 0.02], -1), 2100, 7)
        face = smooth(-0.004, -0.001, c.P[..., 1]) * smooth(0.0095, 0.013, r)
        c.col *= (1 + 0.07 * fibre * (0.4 + face) + 0.16 * c.n2 + 0.10 * c.n3)[..., None]
        pit = smooth(0.0118, 0.0070, r + 0.0011 * fibre + 0.0022 * c.n2) * (c.P[..., 1] > -0.009)
        c.layer(pit * 0.9, rgb(0.105, 0.020, 0.010), 0.5)
        c.layer(smooth(0.0205, 0.0125, r + 0.002 * fibre) * (1 - pit) * (c.P[..., 1] > -0.003) * 0.4, rgb(0.17, 0.045, 0.013))
        c.layer(smooth(0.3, 0.7, c.n2) * 0.5, rgb(0.10, 0.040, 0.014))
        c.layer(np.exp(-(((r - 0.0245) / 0.0012) ** 2)) * 0.35, rgb(0.50, 0.27, 0.085))
        c.h += fibre * 0.00006 * (0.3 + face) + c.n2 * 0.0010 + c.n3 * 0.0002 + pit * c.n3 * 0.0012
    half.chart.occlude = False
    wares.add(half.chart, paint_peach)

    # What shows between them: syrup too deep to see into, and the skin that dried on top of it.
    core = Turned("jar_syrup", [(0.030, 0.0070), (0.0325, 0.012), (0.0325, 0.100), (0.0455, 0.1015), (0.0458, fill + 0.0004), (0.0440, fill - 0.0008), (0.030, fill - 0.0016), (0.0, fill - 0.0010)], 0.5)
    s.turned(core, 18, None, lambda u, v, q: (1, 1, 1, 1) if q[1] > 0.1005 else (0.30, 0.17, 0.10, 1))

    def paint_core(c):
        c.base(rgb(0.115, 0.042, 0.012), 0.35)
        c.layer(smooth(0.0, 0.6, c.n2), rgb(0.055, 0.020, 0.007), 0.5)
        top = c.P[..., 1] > 0.1005
        mould = smooth(0.12, 0.42, fbm(c.P, 95, 4, 6)) * top
        c.layer(mould, rgb(0.20, 0.205, 0.165), 0.98, 0, 0.0008)
        c.layer(mould * smooth(0.4, 0.75, c.n3 + c.n2 * 0.6), rgb(0.08, 0.095, 0.07), 0.98)
        c.h += (ridged(c.P, 130, 3, 2) * 0.0009 + c.n3 * 0.0003) * top
    core.chart.occlude = False
    wares.add(core.chart, paint_core)

    # A strip of paper, written on by whoever cooked them.
    r, y0, y1, a0, a1 = 0.0500, 0.030, 0.074, -0.72, 0.70

    def inside(u, v):
        x, y = u * 0.071, v * 0.044
        n = n1d(x, y, 90, 31) * 0.5 + n1d(x, y, 260, 32) * 0.3 + n1d(x, y, 700, 33) * 0.12
        edge = min(x, 0.071 - x, y, 0.044 - y) / 0.006
        bite = min(math.hypot(x - 0.071, y - 0.002) / 0.017, math.hypot(x - 0.002, y - 0.044) / 0.012)
        return min(edge * 0.6 + 0.03 + n * 0.14, (bite - 0.8) * 1.2 + n * 0.5) * 0.006

    def lift(u, v):
        corner = max(1 - math.hypot((1 - u) * 1.3, (1 - v)) / 0.52, 0) ** 1.6
        low = max(1 - math.hypot(u * 1.2, v) / 0.33, 0) ** 1.6
        return 0.0088 * corner + 0.0035 * low + 0.0002 * max(n1d(u * 0.071, v * 0.044, 120, 22), 0)
    lab = label_chart("jar_label", r, y0, y1, a0, a1, 1.25)
    for part in (s, piece("jar_peaches", "label", wares)):
        wrap_label(part, lab, r, y0, y1, a0, a1, 18, 12, inside, lift, warp=warp, seed=8)

    def paint_label(c):
        old_paper(c, PAPER * 1.05, damp=0.8, seed=14)
        c.layer(c.lines([(0.004, 0.0125 + i * 0.0095, 0.067, 0.0125 + i * 0.0095) for i in range(3)], 0.0003) * 0.45, rgb(0.16, 0.17, 0.2))
        segs, _ = K.write("Peaches", 0.009, 0.0225, 0.0068, 4, width=0.00072)
        more, _ = K.write("aug", 0.040, 0.0085, 0.0045, 6, width=0.0006)
        c.layer(c.lines(segs + more, 0.0007) * (0.80 + 0.2 * c.n2) * smooth(-0.75, -0.1, c.n1 + c.n2 * 0.4), rgb(0.050, 0.045, 0.075), 0.8)
        rr = random.Random(4)
        for _ in range(4):
            c.stain(c.drip(rr.uniform(0.005, 0.066), 0.046, rr.uniform(0.02, 0.05), rr.uniform(0.0012, 0.003), rr.randint(0, 50)) * 0.85, (0.50, 0.24, 0.10))
        torn_edge(c, inside, 0.0014)
        filth(c, 0.26)
        c.dust(0.15)
    wares.add(lab, paint_label)


# ---------------------------------------------------------------- the small brown bottle

def make_antiseptic():
    t = Turned("antiseptic_wall", fillet([(0.0, 0.0045), (0.012, 0.0036, 0.004), (0.0168, 0.0, 0.002), (0.0210, 0.0004, 0.003), (0.0220, 0.006, 0.003), (0.0220, 0.034), (0.0219, 0.0610, 0.007), (0.0160, 0.0725, 0.006), (0.0112, 0.0765, 0.003), (0.0108, 0.0810), (0.0108, 0.088)], 3), 1.0)
    warp = wonky(0.005, 0.7)
    fill = 0.0215

    def col(u, v, q):
        r, y = math.hypot(q[0], q[2]), q[1]
        return (lerp(0.55, 0.88, float(smooth(0.003, 0.012, y))) - 0.14 * float(smooth(0.066, 0.076, y)), float(smooth(fill + 0.0008, fill - 0.0008, y)), max(r, 0.003) * 10, 1)
    g = piece("antiseptic", "glass", wares)
    g.turned(t, 24, warp, col)

    def paint(c):
        glass_dirt(c, film=0.12, dust=0.75, splash=0.008, drops=0.7)
        ht = c.P[..., 1]
        # Ribs down the back, so that a hand in the dark knows what it holds.
        back = smooth(0.30, 0.34, c.u) * smooth(0.70, 0.66, c.u) * smooth(0.010, 0.013, ht) * smooth(0.059, 0.056, ht)
        c.h += back * (0.5 + 0.5 * np.cos(c.x / c.wm * TAU * 44)) ** 0.8 * 0.00055
        for y, s in ((fill + 0.0012, 0.75), (0.031, 0.45), (0.039, 0.3)):
            m = np.exp(-(((ht - y - c.n1 * 0.0009) / 0.0009) ** 2)) * s * (c.up < 0.4) * (0.7 + 0.5 * c.n3)
            c.layer(m, rgb(0.05, 0.022, 0.008))
            c.metal = np.maximum(c.metal, m)
        rr = random.Random(2)
        for _ in range(5):
            d = c.drip(rr.uniform(0, c.wm), c.hm * 0.93, rr.uniform(0.02, 0.05), rr.uniform(0.0008, 0.0018), rr.randint(0, 99)) * 0.7
            c.layer(d, rgb(0.045, 0.020, 0.008), 0.35)
            c.metal = np.maximum(c.metal, d)
    wares.add(t.chart, paint)

    s = piece("antiseptic", "solid", wares, 44)
    # A moulded black cap, sat a little crooked, with what leaked past it dried round its foot.
    cap = Turned("antiseptic_cap", fillet([(0.0118, 0.0800), (0.0142, 0.0800, 0.0007), (0.0146, 0.0815, 0.0006), (0.0146, 0.0990, 0.0016), (0.0125, 0.1030, 0.002), (0.0108, 0.1034, 0.0005), (0.0100, 0.1026, 0.0005), (0.0, 0.1032)], 2), 1.0)

    def crooked(q):
        y = q[1] - 0.08
        return warp(np.array([q[0] + y * 0.045, 0.08 + y + q[0] * 0.045, q[2]]))
    s.turned(cap, 24, crooked)
    piece("antiseptic", "lid", wares, 44).turned(cap, 18, crooked)

    def paint_cap(c):
        ht, r = c.P[..., 1], np.hypot(c.P[..., 0], c.P[..., 2])
        c.base(rgb(0.022, 0.018, 0.016), 0.38)
        c.layer(smooth(0.0, 0.6, c.n2) * 0.6, rgb(0.052, 0.034, 0.024), 0.62)
        side = smooth(0.0818, 0.0828, ht) * smooth(0.0985, 0.0970, ht)
        rib = (0.5 + 0.5 * np.cos(c.x / c.wm * TAU * 30)) ** 0.7
        c.h += side * rib * 0.0007
        c.layer(side * smooth(0.75, 1.0, rib) * smooth(-0.3, 0.3, c.n2) * 0.35, rgb(0.055, 0.042, 0.033), 0.5)
        c.h += smooth(0.0072, 0.0066, r) * (ht > 0.1015) * 0.0004 - smooth(0.0040, 0.0036, r) * (ht > 0.1015) * 0.0004
        crack = c.lines([(c.wm * 0.1, c.hm * 0.30, c.wm * 0.115, c.hm * 0.52), (c.wm * 0.115, c.hm * 0.52, c.wm * 0.105, c.hm * 0.66), (c.wm * 0.105, c.hm * 0.66, c.wm * 0.15, c.hm * 0.82)], 0.0004)
        c.layer(crack, rgb(0.006, 0.005, 0.004), 0.95, 0, -0.0004)
        c.layer(smooth(0.0835, 0.0805, ht + c.n2 * 0.002) * 0.8, rgb(0.075, 0.032, 0.012), 0.6, 0, 0.0003)
        c.dust(0.42)
    wares.add(cap.chart, paint_cap)

    r, y0, y1, a0, a1 = 0.0220, 0.0105, 0.0575, -1.95, 1.75

    def inside(u, v):
        x, y = u * 0.0814, v * 0.047
        n = n1d(x, y, 130, 41) * 0.5 + n1d(x, y, 420, 42) * 0.3 + n1d(x, y, 900, 43) * 0.12
        edge = min(x, 0.0814 - x, y, 0.047 - y) / 0.005
        bite = min(math.hypot(x - 0.080, y - 0.040) / 0.021, math.hypot(x - 0.030, y - 0.0) / 0.0085)
        return min(edge * 0.7 + 0.02 + n * 0.10, (bite - 0.85) * 1.2 + n * 0.5) * 0.005

    def lift(u, v):
        end = max(u - 0.72, 0) / 0.28
        return 0.0075 * end ** 1.8 * (0.6 + 0.6 * v) + 0.0014 * float(smooth(0.35, 0.0, inside(u, v) / 0.005)) * max(n1d(u, v, 7, 3) + 0.4, 0)
    lab = label_chart("antiseptic_label", r, y0, y1, a0, a1, 1.35)
    for part in (s, piece("antiseptic", "label", wares)):
        wrap_label(part, lab, r, y0, y1, a0, a1, 22, 12, inside, lift, 0.0002, warp=warp, seed=6)

    def paint_label(c):
        old_paper(c, PAPER * 1.1, damp=0.75, fox=0.8, seed=24)
        w, h = c.wm, c.hm
        mid = w * (1.95 / 3.7)
        red = rgb(0.13, 0.028, 0.018)
        fade = smooth(-0.6, 0.2, fbm(c.P, 60, 3, 17)) * (0.6 + 0.4 * smooth(-0.2, 0.3, c.n3))
        ink = c.lines([(0.002, h - 0.0028, w - 0.002, h - 0.0028), (0.002, 0.0028, w - 0.002, 0.0028)], 0.0011)
        bar = smooth(h * 0.66, h * 0.66 + 0.0004, c.y) * smooth(h * 0.86, h * 0.86 - 0.0004, c.y)
        cut_ = c.lines(K.greek(c, mid - 0.0175, mid + 0.019, h * 0.72, 1, 1, 0.0048, 5, 0.0), 0.0008)
        c.layer(np.maximum(ink, bar * (1 - cut_)) * fade * 0.85, red, 0.8)
        c.layer(c.lines(K.greek(c, mid - 0.019, mid + 0.019, h * 0.54, 6, 0.0035, 0.0018, 12), 0.0003) * fade * 0.75, INK, 0.85)
        # What ran down when it was last poured.
        for x, ln, wd, sd in ((mid + 0.004, 0.055, 0.0042, 3), (mid - 0.0105, 0.030, 0.0018, 5), (mid + 0.014, 0.043, 0.0016, 9)):
            d = c.drip(x, h + 0.002, ln, wd, sd)
            c.stain(d * 0.9, (0.36, 0.17, 0.07))
            c.stain(np.exp(-(((d - 0.35) / 0.14) ** 2)) * 0.5, (0.5, 0.3, 0.16))
        torn_edge(c, inside, 0.0010)
        filth(c, 0.34)
        c.dust(0.15)
    wares.add(lab, paint_label)


# ---------------------------------------------------------------- water

def make_water():
    prof = [(0.0, 0.0075), (0.014, 0.0040), (0.0255, 0.0, 0.004), (0.0315, 0.0004, 0.004), (0.0352, 0.0080, 0.005), (0.0358, 0.022, 0.003)]
    for i in range(6):
        y = 0.036 + i * 0.0165
        prof += [(0.0358, y, 0.0015), (0.0336, y + 0.0030, 0.0015), (0.0336, y + 0.0048, 0.0015), (0.0358, y + 0.0078, 0.0015)]
    prof += [(0.0360, 0.150, 0.004), (0.0358, 0.184, 0.010)]
    for i in range(1, 8):
        k = i / 8
        prof.append((0.0132 + 0.0226 * math.cos(k * math.pi / 2) ** 0.85, 0.186 + 0.068 * math.sin(k * math.pi / 2) ** 1.05))
    prof += [(0.0128, 0.2560), (0.0128, 0.2600, 0.0005), (0.0162, 0.2606, 0.0005), (0.0162, 0.2624, 0.0005), (0.0128, 0.2632, 0.0005), (0.0128, 0.2700)]
    t = Turned("water_wall", fillet(prof, 1), 0.72)
    fill = 0.158
    # The air inside went out through the plastic over the years, and the sides were sucked in.
    pulls = [((0.030, 0.118, 0.022), (0.024, 0.040), 0.0120, (0.75, 0.0, 0.66)), ((-0.034, 0.082, 0.010), (0.022, 0.034), 0.0085, (-0.95, 0.0, 0.3)), ((0.004, 0.175, -0.036), (0.022, 0.026), 0.0070, (0.1, 0.0, -1.0)),
             ((-0.020, 0.205, 0.026), (0.016, 0.016), 0.0050, (-0.6, 0.0, 0.8))]

    def warp(q):
        r0 = math.hypot(q[0], q[2])
        q = np.array(q)
        for at, (wide, tall), deep, way in pulls:
            d = q - np.array(at)
            e = math.exp(-((d[0] ** 2 + d[2] ** 2) / wide ** 2 + d[1] ** 2 / tall ** 2)) * deep * min(r0 / 0.03, 1)
            q = q - np.array(way) * e
        return q + np.array([0.02 * q[1] * 0.4, 0, 0])

    def col(u, v, q):
        y = q[1]
        return (lerp(0.955, 0.982, float(smooth(0.0, 0.02, y))) - 0.05 * float(smooth(0.25, 0.262, y)), float(smooth(fill + 0.0015, fill - 0.0015, y)), max(math.hypot(q[0], q[2]), 0.004) * 10, 1)
    g = piece("water_bottle", "glass", wares)
    g.turned(t, 22, warp, col)

    def paint(c):
        glass_dirt(c, film=0.17, dust=0.62, splash=0.02, seams=True, drops=0.5, ripple=0.00003)
        ht = c.P[..., 1]
        # Plastic goes milky where it was bent, and scratches white.
        crease = ridged(c.P, (46, 30, 46), 2, 5)
        fold = smooth(0.70, 0.95, crease + 0.10 * c.n2)
        c.h += fold * 0.0006
        c.layer(fold * 0.5, rgb(0.27, 0.265, 0.23), 0.6)
        c.metal = np.maximum(c.metal, fold * np.clip(0.13 + 0.22 * c.n3 + 0.15 * c.n1, 0, 0.4))
        s = c.scratches(150, 0.03, 0.00028, 5) * 0.4
        c.layer(s, rgb(0.45, 0.45, 0.42))
        c.metal = np.maximum(c.metal, s * 0.7)
        # Something grew in the water where light reached it.
        green = smooth(fill, fill * 0.25, ht) * smooth(-0.2, 0.5, fbm(c.P, 55, 4, 8)) * 0.42 + np.exp(-(((ht - fill - c.n1 * 0.001) / 0.0018) ** 2)) * 0.5
        c.layer(green, rgb(0.050, 0.060, 0.022), 0.4)
        c.metal = np.maximum(c.metal, green)
        c.rough = np.clip(c.rough + 0.10, 0, 1)
    wares.add(t.chart, paint)

    # The top of the water.
    top = flat("water_top", 0.072, 0.072, 0.35, fill)
    n = 20
    rings = []
    for k in (1.0, 0.86, 0.5, 0.0):
        row = []
        for i in range(n + 1):
            a = TAU * i / n
            q = warp(np.array([math.sin(a) * 0.0352, fill, math.cos(a) * 0.0352])) * np.array([k, 1, k])
            q[1] = fill + (0.0016 if k == 1.0 else 0.0)
            row.append(g.p(q, top, 0.5 + q[0] / 0.076, 0.5 - q[2] / 0.076, (0.995, 0.25, 0.36, 1)))
        rings.append(row)
    g.rows(rings)

    def paint_top(c):
        c.base(rgb(0.09, 0.085, 0.045), 0.06)
        c.metal = np.clip(0.16 + 0.5 * smooth(0.1, 0.5, fbm(c.P, 110, 4, 3)) + 0.5 * smooth(0.028, 0.035, np.hypot(c.P[..., 0], c.P[..., 2])), 0, 0.85).astype(F)
        c.rough = np.clip(0.05 + c.metal * 0.8, 0, 1).astype(F)
    top.occlude = False
    wares.add(top, paint_top)

    s = piece("water_bottle", "solid", wares, 44)
    cap = Turned("water_cap", fillet([(0.0142, 0.2636), (0.0151, 0.2636, 0.0003), (0.0151, 0.2664, 0.0003), (0.0145, 0.2670, 0.0003), (0.0145, 0.2676, 0.0003), (0.0152, 0.2682, 0.0004), (0.0152, 0.2812, 0.0014), (0.0132, 0.2832, 0.001), (0.0, 0.2834)], 1), 1.0)
    s.turned(cap, 22, warp)

    def paint_cap(c):
        ht = c.P[..., 1]
        c.base(rgb(0.050, 0.088, 0.120) * (1 + 0.2 * c.n1[..., None]), 0.55)
        c.layer(smooth(-0.4, 0.6, c.n2 + c.up * 0.3) * 0.55, rgb(0.140, 0.165, 0.170), 0.8)
        side = smooth(0.2690, 0.2700, ht) * smooth(0.2808, 0.2796, ht)
        rib = (0.5 + 0.5 * np.cos(c.x / c.wm * TAU * 60)) ** 0.7
        c.h += side * rib * 0.0005
        c.layer(side * smooth(0.5, 0.0, rib) * 0.5, DIRT * 0.6, 0.95)
        c.layer(smooth(0.2688, 0.2655, ht + 0.001 * c.n2) * 0.6, DIRT * 0.7, 0.95)
        filth(c, 0.40)
        c.dust(0.7)
    wares.add(cap.chart, paint_cap)

    silt = Turned("water_silt", [(0.0335, 0.0058), (0.0338, 0.0096), (0.026, 0.0072), (0.012, 0.0084), (0.0, 0.0100)], 0.4)
    s.turned(silt, 18, lambda q: warp(q + np.array([0, 0.0025 * n1d(q[0], q[2], 60, 5) if q[1] > 0.007 else 0, 0])))

    def paint_silt(c):
        c.base(rgb(0.042, 0.046, 0.020), 0.9)
        c.layer(smooth(-0.1, 0.5, c.n2), DIRT * 0.6)
        c.h += c.n2 * 0.0008 + c.n3 * 0.0004
    silt.chart.occlude = False
    wares.add(silt.chart, paint_silt)

    # What is left of the printed sleeve: brittle film, bleached, split and curling.
    r, y0, y1, a0, a1 = 0.0366, 0.146, 0.186, 0.75, 3.55

    def inside(u, v):
        x, y = u * 0.1025, v * 0.040
        n = n1d(x, y, 70, 51) * 0.6 + n1d(x, y, 240, 52) * 0.2
        edge = min(x, 0.1025 - x) / 0.006
        side = min(y + 0.0004, 0.0404 - y) / 0.0012
        split = abs(x - 0.070 - 0.010 * n - y * 0.28) / 0.0030 + (0.0 if y > 0.013 else 5.0)
        return min(edge * 0.6 + n * 0.9, side, split - 0.45) * 0.004

    def lift(u, v):
        end = max(max(0.30 - u, 0) / 0.30, max(u - 0.78, 0) / 0.22)
        return 0.011 * end ** 1.7 * (0.55 + 0.9 * abs(v - 0.35))
    lab = label_chart("water_sleeve", r, y0, y1, a0, a1, 1.0)
    wrap_label(s, lab, r, y0, y1, a0, a1, 22, 8, inside, lift, 0.00012, warp=warp, seed=16)

    def paint_sleeve(c):
        w, h = c.wm, c.hm
        c.base(rgb(0.245, 0.255, 0.235) * (1 + 0.12 * c.n1[..., None]), 0.42)
        wave = c.y - h * (0.42 + 0.10 * np.sin(c.x * 95) + 0.05 * np.sin(c.x * 210 + 1))
        c.layer(smooth(0.0005, -0.0005, wave) * 0.85, rgb(0.080, 0.125, 0.145), 0.42)
        c.layer(np.exp(-(((wave - 0.0032) / 0.0009) ** 2)) * 0.7, rgb(0.10, 0.145, 0.16), 0.42)
        c.layer(c.lines(K.greek(c, 0.030, w - 0.03, h * 0.70, 1, 1, 0.0075, 9, 0.0), 0.0012) * 0.7, rgb(0.06, 0.11, 0.17), 0.42)
        c.layer(c.lines(K.greek(c, 0.004, w * 0.36, h * 0.27, 4, 0.0026, 0.0014, 3), 0.0003) * 0.6, rgb(0.33, 0.36, 0.36), 0.42)
        craze = ridged(c.P, 240, 2, 4)
        c.layer(smooth(0.72, 0.92, craze) * 0.6, rgb(0.40, 0.41, 0.38), 0.7)
        c.h += craze * 0.00012
        c.stain(smooth(-0.1, 0.6, c.n2) * 0.4, (0.62, 0.52, 0.38))
        filth(c, 0.36)
        c.dust(0.3)
    wares.add(lab, paint_sleeve)


# ---------------------------------------------------------------- pressed steel

class Can:
    """A box of thin steel: an outline carried round a rounded rectangle, a lid and a bottom."""

    def __init__(self, name, w, d, r, outline, page, dens=0.8, cuts=4):
        self.w, self.d = w, d
        self.line, self.len, self.us = K.rounded_rect(w, d, r, 4, cuts)
        self.side = Turned(name + "_side", outline, dens, self.line, self.len)
        self.name, self.page = name, page

    def ring(self, off):
        x, z, nx, nz = self.line(np.array(self.us[:-1], F))
        return x + nx * off, z + nz * off

    def plate(self, m, chart, y, off, up, warp=None, steps=(1.0, 0.72, 0.40, 0.0), dome=0.0):
        x, z = self.ring(off)
        n = len(x)
        rows = []
        for k in steps:
            row = []
            for i in list(range(n)) + [0]:
                q = np.array([x[i] * k, y + dome * (1 - k * k), z[i] * k])
                row.append(m.p(warp(q) if warp else q, chart, 0.5 + q[0] / chart.wm, 0.5 - q[2] / chart.hm * (1 if up else -1)))
            rows.append(row)
        m.rows(rows, flip=not up)


def dented(dents, wob=0.0004, seed=0):
    """`dents`: (where, how wide, how deep, which way it was pushed)."""
    def warp(q):
        q = np.array(q, float)
        for at, size, deep, way in dents:
            d = np.linalg.norm(q - np.array(at))
            q = q + np.array(way, float) / np.linalg.norm(way) * deep * math.exp(-(d / size) ** 2)
        return q + np.array([n1d(q[1] * 1.3 + q[2], q[0], 30, seed), n1d(q[2], q[0], 28, seed + 1), n1d(q[0], q[1] - q[2], 30, seed + 2)]) * wob
    return warp


def enamel(c, col, wear, edge, seed, primer=(0.17, 0.075, 0.045), rough=0.42, chips=1.0):
    """Paint baked on steel: chipped where it was knocked, rust creeping out from under it. Gives back where paint is left."""
    c.base(STEEL * 0.8, 0.55, 0.5)
    c.layer(np.ones_like(c.x), rgb(*primer), 0.7, 0.0, 0.00004)
    f = fbm(c.P, 85, 4, seed) + 0.45 * fbm(c.P, 330, 3, seed + 7)
    gone = wear + edge * 0.85 + f * 0.48
    left = 1 - smooth(0.42, 0.45, gone)
    under = 1 - smooth(0.50, 0.53, gone)
    paint_ = np.asarray(col, F) * (1 + 0.16 * c.n1 + 0.10 * c.n2 + 0.05 * c.n3)[..., None]
    grey = (paint_ @ rgb(0.3, 0.5, 0.2))[..., None] * 0.85 + 0.028
    paint_ = lerp(paint_, grey, (0.10 + 0.32 * smooth(-0.1, 0.6, fbm(c.P, 50, 3, seed + 19)))[..., None])
    c.rust(np.clip(0.25 + (gone - 0.42) * 2.2, -0.4, 1.0) * chips, seed + 3, 1.0, 0.00025)
    c.layer(under * (1 - left) * 0.8, rgb(*primer), 0.75, 0.0)
    # Rust got in under it and pushed: every edge stands proud, and has gone pale and dirty by turns.
    lip = smooth(0.30, 0.41, gone) * left
    c.layer(left, paint_, rough + 0.1 * c.n2, 0.0, 0.00018)
    c.h += lip * 0.00028
    # It bleeds: every bare spot has stained the paint round it.
    c.stain(left * smooth(0.10, 0.42, gone) * 0.9, (0.55, 0.31, 0.16))
    c.stain(left * smooth(-0.25, 0.5, c.n1 + 0.4 * c.n2) * 0.6, (0.62, 0.50, 0.35))
    return left


def edges_of(ht, marks):
    """Heights where the metal is folded, and gets knocked: (height, how wide, how much)."""
    return sum((np.exp(-(((ht - y) / w) ** 2)) * s for y, w, s in marks), np.zeros_like(ht))


def cross(c, x, y, arm, wide):
    a = np.maximum(np.abs(c.x - x) - arm, np.abs(c.y - y) - wide)
    b = np.maximum(np.abs(c.x - x) - wide, np.abs(c.y - y) - arm)
    return smooth(0.00025, -0.00025, np.minimum(a, b))


def corner_wear(c, w, d, r, reach=0.012):
    """Near the corners of a plate."""
    x, y = np.abs(c.x - w / 2) - (w / 2 - r), np.abs(c.y - d / 2) - (d / 2 - r)
    out = np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0)
    return smooth(r - reach, r, out)


def make_antibiotics():
    w, d, r = 0.150, 0.102, 0.012
    can = Can("antibiotics", w, d, r, fillet([(-0.006, 0.0), (-0.0015, 0.0, 0.002), (0.0, 0.002, 0.0015), (0.0, 0.0290), (-0.0008, 0.0300, 0.0004), (-0.0008, 0.0306, 0.0004), (0.0014, 0.0312, 0.0004), (0.0014, 0.0322, 0.0004), (0.0010, 0.0330, 0.0004), (0.0010, 0.0452, 0.0026), (-0.0022, 0.0480, 0.0012), (-0.0050, 0.0476, 0.001), (-0.0062, 0.0466)], 2), metal, 0.72)
    warp = dented([((0.075, 0.047, 0.050), 0.016, 0.0040, (-1, -0.7, -1)), ((-0.020, 0.047, 0.010), 0.030, 0.0022, (0, -1, 0)), ((-0.075, 0.020, -0.01), 0.020, 0.0022, (1, 0, 0))], 0.0006, 3)
    m = piece("tin_antibiotics", "solid", metal, 42)
    m.skin(can.side.chart, can.us, [float(v) for v in can.side.t], warp)
    top, under = flat("antibiotics_top", w, d, 1.0, 0.0466), flat("antibiotics_under", w, d, 0.3, 0.0)
    can.plate(m, top, 0.0466, -0.0062, True, warp, (1.0, 0.86, 0.6, 0.3, 0.0), 0.0006)
    can.plate(m, under, 0.0, -0.006, False, warp, (1.0, 0.0))
    paint_ = rgb(0.120, 0.128, 0.092)

    def paint_side(c):
        ht = c.P[..., 1]
        enamel(c, paint_, 0.33, edges_of(ht, ((0.001, 0.0022, 0.7), (0.0305, 0.0012, 0.55), (0.0470, 0.0020, 0.45))) + smooth(0.012, 0.0, np.minimum(np.hypot(np.abs(c.P[..., 0]) - w / 2, np.abs(c.P[..., 2]) - d / 2), 1)) * 0.30 + smooth(0.014, 0.0, ht + c.n1 * 0.006) * 0.16, 21)
        filth(c, 0.52, 0.014)
        c.dust(0.3)
    metal.add(can.side.chart, paint_side)

    def paint_top(c):
        left = enamel(c, paint_, 0.28, corner_wear(c, w, d, r) * 0.6, 27)
        x, y = c.x, c.y
        fade = smooth(-0.55, 0.25, fbm(c.P, 45, 3, 12)) * left * (0.7 + 0.3 * smooth(-0.3, 0.2, c.n3))
        e = np.hypot(x - 0.040, y - 0.053)
        green = rgb(0.030, 0.075, 0.050)
        c.layer(smooth(0.0225, 0.0221, e) * fade * 0.9, green, 0.45)
        c.layer(cross(c, 0.040, 0.053, 0.0145, 0.0048) * fade * 0.95, rgb(0.235, 0.225, 0.165), 0.45)
        c.layer(c.lines([(0.070, 0.084, 0.139, 0.084), (0.070, 0.0265, 0.139, 0.0265)], 0.0010) * fade * 0.85, green)
        c.layer(c.lines(K.greek(c, 0.071, 0.139, 0.0705, 1, 1, 0.0082, 3, 0.0), 0.0014) * fade * 0.9, green)
        c.layer(c.lines(K.greek(c, 0.071, 0.139, 0.0600, 5, 0.0062, 0.0031, 6), 0.0005) * fade * 0.85, green * 0.8)
        c.layer(c.lines(K.greek(c, 0.071, 0.112, 0.0200, 2, 0.0040, 0.0020, 8), 0.0004) * fade * 0.8, green * 0.8)
        # A bead pressed round the edge, and what lay on it: a ring from a glass.
        rim = np.minimum(np.minimum(x, w - x), np.minimum(y, d - y))
        c.h += np.exp(-(((rim - 0.0085) / 0.0011) ** 2)) * 0.0005
        ring = np.abs(np.hypot(x - 0.104, y - 0.038) - 0.031 - c.n1 * 0.0006)
        c.stain(np.exp(-((ring / 0.0013) ** 2)) * (0.65 + 0.4 * c.n2), (0.38, 0.22, 0.12))
        c.layer(c.scratches(60, 0.03, 0.0003, 9) * left * 0.35, rgb(0.10, 0.06, 0.04), 0.8, 0.0, -0.00005)
        filth(c, 0.55)
        c.dust(0.45)
    metal.add(top, paint_top)

    def paint_under(c):
        enamel(c, paint_ * 0.9, 0.22, corner_wear(c, w, d, r), 33)
    under.occlude = False
    metal.add(under, paint_under)

    # Still sealed: cloth tape right round the join, its end come away.
    band = Turned("antibiotics_tape", [(0.0016, 0.0245), (0.0019, 0.0247), (0.0022, 0.0310), (0.0024, 0.0322), (0.0019, 0.0385), (0.0015, 0.0387)], 1.0, can.line, can.len)
    us = [u for u in can.us]

    def tape(q):
        a = math.atan2(q[0], q[2])
        return warp(q) + np.array([0, 0.0010 * math.sin(a * 2 + 1) + 0.0005 * n1d(a, 0, 5, 3), 0])
    m.skin(band.chart, us, [float(v) for v in band.t], tape)

    def cloth_tape(c):
        c.base(rgb(0.120, 0.082, 0.043) * (1 + 0.12 * c.n1[..., None]), 0.72)
        weave = np.sin(c.x * TAU / 0.00095) * np.sin(c.y * TAU / 0.00095)
        c.h += weave * 0.00006 + c.n2 * 0.00022 + ridged(c.P, 60, 2, 9) * 0.00025
        c.stain(smooth(-0.2, 0.5, c.n1 + 0.5 * c.n2) * 0.7, (0.52, 0.36, 0.20))
        c.stain(smooth(0.0016, 0.0, np.minimum(c.y, c.hm - c.y)) * 0.7, (0.35, 0.25, 0.17))
        c.stain(smooth(0.35, 0.7, fbm(c.P, 200, 3, 2)) * 0.6, (0.42, 0.24, 0.13))
        filth(c, 0.85)
        c.dust(0.18)
    metal.add(band.chart, cloth_tape)
    flap = Chart("antibiotics_flap", 0.034, 0.0145, lambda u, v: np.stack([0.045 + u * 0.034, 0.0245 + v * 0.0145, np.zeros_like(u) + d / 2 + 0.003], -1), 1.0)

    def flap_at(u, v):
        out = 0.0024 + 0.016 * max(u - 0.15, 0) ** 1.7 - 0.006 * max(u - 0.6, 0)
        return np.array([0.018 + u * 0.033, 0.0252 + v * 0.0140 - 0.010 * max(u - 0.2, 0) ** 1.6, d / 2 + out + 0.002 * math.sin(v * 3 + u * 3) * u])
    m.sheet(flap, 9, 4, lambda u, v: min(0.985 - u + 0.05 * n1d(v, 0, 9, 4), 0.5) * 0.02 + 0.0001, flap_at, 0.00035, seed=4)
    metal.add(flap, cloth_tape)


def make_first_aid():
    w, d, r = 0.200, 0.132, 0.016
    can = Can("aid", w, d, r, fillet([(-0.008, 0.0), (-0.002, 0.0, 0.003), (0.0, 0.003, 0.002), (0.0, 0.0425), (0.0012, 0.0432, 0.0005), (0.0012, 0.0446, 0.0005), (-0.0004, 0.0450, 0.0003), (-0.0004, 0.0456, 0.0003), (0.0014, 0.0460, 0.0004), (0.0014, 0.0625, 0.005), (-0.0050, 0.0680, 0.003), (-0.0100, 0.0684)], 2), metal, 0.62)
    warp = dented([((-0.100, 0.066, 0.066), 0.024, 0.0075, (1, -0.8, -1)), ((0.030, 0.068, -0.015), 0.045, 0.0030, (0, -1, 0)), ((0.10, 0.030, 0.02), 0.024, 0.0030, (-1, 0, 0)), ((-0.045, 0.022, 0.066), 0.02, 0.0022, (0, 0, -1))], 0.0007, 8)
    m = piece("first_aid", "solid", metal, 42)
    m.skin(can.side.chart, can.us, [float(v) for v in can.side.t], warp)
    top, under = flat("aid_top", w, d, 0.9, 0.0684), flat("aid_under", w, d, 0.22, 0.0)
    can.plate(m, top, 0.0684, -0.0100, True, warp, (1.0, 0.8, 0.55, 0.28, 0.0), 0.0012)
    can.plate(m, under, 0.0, -0.008, False, warp, (1.0, 0.0))
    white = rgb(0.245, 0.228, 0.172)

    def paint_side(c):
        ht = c.P[..., 1]
        near = smooth(0.020, 0.0, np.hypot(np.abs(c.P[..., 0]) - w / 2, np.abs(c.P[..., 2]) - d / 2))
        enamel(c, white, 0.32, edges_of(ht, ((0.0015, 0.003, 0.75), (0.0452, 0.0016, 0.62), (0.0665, 0.004, 0.32))) + near * 0.34 + smooth(0.018, 0.0, ht + c.n1 * 0.008) * 0.20, 41, rough=0.38)
        rr = random.Random(6)
        for _ in range(22):
            c.stain(c.drip(rr.uniform(0, c.wm), c.hm * rr.choice([0.58, 0.58, 0.9]), rr.uniform(0.012, 0.04), rr.uniform(0.0010, 0.0035), rr.randint(0, 90)) * 0.85, (0.50, 0.25, 0.11))
        filth(c, 0.52, 0.018)
        c.dust(0.3)
    metal.add(can.side.chart, paint_side)

    def paint_top(c):
        left = enamel(c, white, 0.28, corner_wear(c, w, d, r, 0.018) * 0.55 + np.exp(-((np.hypot(c.x - 0.13, c.y - 0.081) / 0.017) ** 2)) * 0.42, 47, rough=0.34)
        fade = smooth(-0.6, 0.25, fbm(c.P, 40, 3, 19)) * left
        green = rgb(0.034, 0.068, 0.046)
        c.layer(cross(c, w / 2, d / 2, 0.036, 0.0122) * fade * 0.92, green, 0.4, None, 0.00006)
        rim = np.minimum(np.minimum(c.x, w - c.x), np.minimum(c.y, d - c.y))
        c.layer(smooth(0.0010, 0.0006, np.abs(rim - 0.0155)) * fade * 0.8, green, 0.4)
        c.layer(c.scratches(70, 0.045, 0.00035, 19) * left * 0.5, rgb(0.13, 0.10, 0.08), 0.6, 0.1, -0.00006)
        c.stain(smooth(0.05, 0.45, fbm(c.P, 26, 4, 71)) * 0.5, (0.66, 0.50, 0.33))
        filth(c, 0.52)
        c.dust(0.5)
    metal.add(top, paint_top)
    under.occlude = False
    metal.add(under, lambda c: enamel(c, white * 0.8, 0.25, corner_wear(c, w, d, r), 53) is None)

    # Latch, hinges and a wire handle: bare steel, gone further than the paint.
    bare = Chart("aid_iron", 0.030, 0.034, lambda u, v: np.stack([(u - 0.5) * 0.030, 0.030 + v * 0.034, np.zeros_like(u) + 0.069], -1), 1.0)

    def paint_iron(c):
        c.base(STEEL * 0.75, 0.5, 0.5)
        c.rust(0.46 + 0.1 * c.n1, 61, 1.2, 0.0004)
        c.dust(0.25)
    metal.add(bare, paint_iron)
    front = d / 2

    def uv(x, z):
        return (0.5 + x / 0.030, 0.5 + z / 0.034)

    def on_front(q):
        return warp(np.array([q[0], 0.0445 - q[2], front + q[1]]))
    # A tongue of spring steel over a peg.
    m.slab(bare, [(-0.0085, -0.013), (0.0085, -0.013), (0.0085, 0.006), (0.0060, 0.0095), (0.0030, 0.0120), (-0.0030, 0.0120), (-0.0060, 0.0095), (-0.0085, 0.006)], [[(-0.0035, 0.0035), (0.0035, 0.0035), (0.0035, 0.0065), (-0.0035, 0.0065)]], 0.0022, 0.0034, 0.0004, on_front, uv)
    m.slab(bare, [(-0.0030, 0.0040), (0.0030, 0.0040), (0.0030, 0.0062), (-0.0030, 0.0062)], [], -0.0005, 0.0056, 0.0004, on_front, uv)
    m.slab(bare, [(-0.0095, -0.0150), (0.0095, -0.0150), (0.0095, -0.0040), (-0.0095, -0.0040)], [], 0.0004, 0.0024, 0.0004, on_front, uv)
    m.tube(bare, [on_front(np.array([x, 0.0036, -0.0135])) for x in (-0.0100, 0.0, 0.0100)], 0.0014, 6)
    for hx in (-0.058, 0.058):
        m.tube(bare, [np.array([hx + x, 0.0452, -d / 2 - 0.0022]) for x in (-0.0125, 0.0, 0.0125)], 0.0024, 7)
    arc = [np.array([w / 2 + 0.0018 + 0.0085 * math.sin(t * math.pi) ** 0.5, 0.030 - 0.014 * math.sin(t * math.pi) ** 0.7, lerp(-0.030, 0.030, t)]) for t in np.linspace(0.02, 0.98, 13)]
    m.tube(bare, arc, 0.0016, 6)
    for z in (-0.030, 0.030):
        m.tube(bare, [np.array([w / 2 - 0.001, 0.0305, z]), np.array([w / 2 + 0.0022, 0.0305, z]), np.array([w / 2 + 0.0040, 0.0305, z])], [0.0045, 0.0045, 0.0036], 8)


def make_lamp_oil():
    w, d, r = 0.138, 0.078, 0.011
    h = 0.196
    can = Can("oil", w, d, r, fillet([(-0.006, 0.0014), (-0.0012, 0.0014, 0.0008), (-0.0006, 0.0, 0.0006), (0.0016, 0.0002, 0.0008), (0.0020, 0.0032, 0.0010), (0.0006, 0.0050, 0.0008), (0.0, 0.0064, 0.0008), (0.0, 0.060), (0.0, 0.100), (0.0, 0.145), (0.0, h - 0.0060, 0.0008), (0.0006, h - 0.0046, 0.0008), (0.0020, h - 0.0030, 0.001), (0.0016, h, 0.0008), (-0.0008, h, 0.0006), (-0.0012, h - 0.0022, 0.0005), (-0.0030, h - 0.0026)], 1), metal, 0.62, 5)
    warp = dented([((0.012, 0.085, d / 2), 0.034, 0.0070, (0.1, 0, -1)), ((-w / 2, 0.150, 0.0), 0.030, 0.0050, (1, 0, 0)), ((0.069, 0.004, 0.039), 0.016, 0.0055, (-1, 0.5, -1)), ((-0.035, 0.135, -d / 2), 0.040, 0.0050, (0, 0, 1)), ((-0.069, 0.196, 0.039), 0.014, 0.0050, (1, -1, -0.8))], 0.0009, 5)
    m = piece("lamp_oil", "solid", metal, 42)
    m.skin(can.side.chart, can.us, [float(v) for v in can.side.t], warp)
    top, under = flat("oil_top", w, d, 0.9, h - 0.0026), flat("oil_under", w, d, 0.25, 0.0014)
    can.plate(m, top, h - 0.0026, -0.0030, True, warp, (1.0, 0.7, 0.35, 0.0), 0.0014)
    can.plate(m, under, 0.0014, -0.006, False, warp, (1.0, 0.0))
    red = rgb(0.098, 0.021, 0.014)
    cream = rgb(0.215, 0.170, 0.100)
    spout = 0.040          # where the cap stands, to the right of the middle

    def paint_side(c):
        x, y, z = c.P[..., 0], c.P[..., 1], c.P[..., 2]
        near = smooth(0.016, 0.0, np.hypot(np.abs(x) - w / 2, np.abs(z) - d / 2))
        foot = smooth(0.030, 0.0, y + c.n1 * 0.012)
        front = (c.N[..., 2] > 0.7).astype(F)
        left = enamel(c, red, 0.36, edges_of(y, ((0.002, 0.0035, 0.8), (h - 0.002, 0.0035, 0.55))) + near * 0.26 + foot * 0.34, 61, rough=0.42)
        fade = smooth(-0.42, 0.35, fbm(c.P, 34, 4, 29) + 0.3 * c.n2) * left * front * (0.75 + 0.25 * smooth(-0.3, 0.2, c.n3))
        # An oval with a lamp flame in it, a band under it and lines of print, all in one tired cream.
        e = np.hypot(x / 0.041, (y - 0.122) / 0.047)
        c.layer(smooth(1.0, 0.985, e) * fade * 0.9, cream, 0.45)
        fl = y - 0.112
        flame = np.abs(x - 0.0035 * np.sin(fl * 90)) - 0.0145 * np.sqrt(np.clip((fl + 0.017) / 0.020, 0, 1)) * np.clip((0.042 - fl) / 0.042, 0, 1) ** 0.85
        c.layer(smooth(0.0004, -0.0004, flame) * (fl > -0.017) * (fl < 0.042) * fade * 0.95, red * 0.9, 0.4)
        core = np.abs(x) - 0.0062 * np.sqrt(np.clip((fl + 0.013) / 0.012, 0, 1)) * np.clip((0.018 - fl) / 0.022, 0, 1)
        c.layer(smooth(0.0004, -0.0004, core) * (fl > -0.013) * (fl < 0.018) * fade * 0.95, cream, 0.4)
        c.layer(smooth(0.0006, 0.0002, np.abs(e - 1.09) * 0.03) * fade * 0.8, cream, 0.45)
        half = c.x - c.wm * (1 - (w - 2 * r) / 2 / can.len - (r * math.pi / 2) / can.len)      # metres from the middle of the front
        save_x = c.x
        c.x = half + w / 2
        ink = c.x * 0
        for s in (K.greek(c, 0.020, w - 0.018, 0.0520, 1, 1, 0.0105, 4, 0.0), K.greek(c, 0.022, w - 0.022, 0.0390, 4, 0.0056, 0.0027, 11)):
            off = (c.wm * (1 - (w - 2 * r) / 2 / can.len - (r * math.pi / 2) / can.len)) - w / 2
            c.x = save_x
            v0 = lambda yy: can.side.v_at(yy) * c.hm            # noqa: E731
            base = v0(0.05) - 0.05
            ink = np.maximum(ink, c.lines([(a + off, b + base, a2 + off, b2 + base, ww) for a, b, a2, b2, ww in s], 0.001))
        c.x = save_x
        c.layer(ink * fade * 0.85, cream, 0.45)
        # Oil: down from the spout for years, dark and still not dry, with the dust stuck in it.
        rr = random.Random(9)
        off = (c.wm * (1 - (w - 2 * r) / 2 / can.len - (r * math.pi / 2) / can.len))
        run = np.zeros_like(x)
        for sx, ln, wd in ((spout, 0.165, 0.0075), (spout - 0.010, 0.080, 0.0030), (spout + 0.011, 0.120, 0.0034), (spout + 0.004, 0.19, 0.0026)):
            run = np.maximum(run, c.drip(off + sx, c.hm * 0.97, ln, wd, rr.randint(0, 80)))
        c.stain(run * 0.88, (0.20, 0.14, 0.09))
        c.rough = lerp(c.rough, 0.24, run * 0.85)
        c.layer(run * smooth(0.0, 0.5, c.n3 + c.n2) * 0.45, DIRT * 0.9, 0.9)
        c.h += run * 0.00025
        c.layer(c.scratches(80, 0.04, 0.00035, 3) * left * 0.35, rgb(0.11, 0.05, 0.03), 0.8, 0.0, -0.00005)
        filth(c, 0.42, 0.04)
        c.dust(0.35)
    metal.add(can.side.chart, paint_side)

    def paint_top(c):
        enamel(c, red, 0.36, corner_wear(c, w, d, r) * 0.6, 67, rough=0.45)
        e = np.hypot(c.x - w / 2 - spout, c.y - d / 2)
        oil = smooth(0.034, 0.017, e + c.n1 * 0.010)
        c.stain(oil * 0.85, (0.22, 0.16, 0.11))
        c.rough = lerp(c.rough, 0.35, oil)
        c.layer(oil * smooth(-0.1, 0.5, c.n2) * 0.6, DIRT * 0.8, 0.95, 0, 0.0003)
        c.dust(0.85)
    metal.add(top, paint_top)
    under.occlude = False
    metal.add(under, lambda c: enamel(c, red * 0.8, 0.3, corner_wear(c, w, d, r), 71) is None)

    yt = h - 0.0018
    cap = Turned("oil_cap", fillet([(0.0185, yt - 0.001), (0.0190, yt + 0.0014, 0.0008), (0.0160, yt + 0.0030, 0.001), (0.0158, yt + 0.0050, 0.0005), (0.0178, yt + 0.0054, 0.0005), (0.0180, yt + 0.0200, 0.0022), (0.0150, yt + 0.0222, 0.001), (0.0138, yt + 0.0212, 0.0008), (0.0, yt + 0.0214)], 2), 1.0)
    m.turned(cap, 24, lambda q: warp(q + np.array([spout, 0, 0])) + np.array([0, (q[0]) * 0.03, 0]))

    def paint_cap(c):
        ht = c.P[..., 1]
        c.base(STEEL, 0.5, 0.5)
        side = smooth(yt + 0.0062, yt + 0.0070, ht) * smooth(yt + 0.0192, yt + 0.0182, ht)
        c.h += side * (0.5 + 0.5 * np.cos(c.x / c.wm * TAU * 40)) * 0.0006
        c.rust(0.42 + 0.16 * smooth(yt + 0.008, yt, ht) + 0.1 * side, 73, 1.1, 0.0003)
        c.stain(smooth(yt + 0.012, yt, ht + c.n2 * 0.004) * 0.8, (0.30, 0.22, 0.15))
        c.dust(0.6)
    cap.chart.pos_shift = spout
    metal.add(cap.chart, paint_cap)

    strap = Chart("oil_strap", 0.085, 0.016, lambda u, v: np.stack([-0.055 + u * 0.07, np.zeros_like(u) + 0.02 + yt, (0.5 - v) * 0.016], -1), 0.9)

    def strap_at(u, v):
        a = math.pi * u
        x = -0.021 - 0.036 * math.cos(a) * (1 + 0.10 * math.sin(a))
        y = yt + 0.0012 + 0.0205 * max(math.sin(a), 0) ** 0.62
        edge = abs(v - 0.5) * 2
        return np.array([x, y - 0.0012 * edge ** 3, (0.5 - v) * 0.0155 + 0.0015 * math.sin(a * 2)])
    m.sheet(strap, 16, 4, lambda u, v: 1.0, strap_at, 0.0014, jitter=0.0)

    def paint_strap(c):
        enamel(c, red, 0.10, smooth(0.0022, 0.0, np.minimum(c.y, c.hm - c.y)) * 0.6 + smooth(0.2, 0.5, c.u) * smooth(0.8, 0.5, c.u) * 0.12, 77)
        c.dust(0.6)
    metal.add(strap, paint_strap)


def make_battery():
    t = Turned("battery_jacket", fillet([(0.0, 0.0006), (0.0110, 0.0006, 0.0006), (0.0122, 0.0, 0.0006), (0.0152, 0.0002, 0.001), (0.0168, 0.0020, 0.0010), (0.0171, 0.0042, 0.001), (0.0171, 0.020), (0.0171, 0.040), (0.0171, 0.0552, 0.001), (0.0164, 0.0574, 0.0008), (0.0150, 0.0578, 0.0004), (0.0142, 0.0566, 0.0006), (0.0100, 0.0564, 0.0006), (0.0094, 0.0578, 0.0006), (0.0088, 0.0580, 0.0006), (0.0052, 0.0588, 0.0006), (0.0046, 0.0608, 0.0007), (0.0, 0.0612)], 2), 1.3)

    def warp(q):
        # It swelled, and its jacket opened a little along the seam.
        a = math.atan2(q[0], q[2])
        r_ = math.hypot(q[0], q[2])
        k = 1 + (0.035 * math.exp(-((a - 0.9) / 0.5) ** 2) * math.exp(-((q[1] - 0.020) / 0.016) ** 2) + 0.012 * math.sin(2 * a)) * (r_ > 0.012)
        return np.array([q[0] * k, q[1] + 0.02 * q[0] * (q[1] > 0.05), q[2] * k])
    m = piece("battery", "solid", metal, 40)
    m.turned(t, 26, warp)

    def paint(c):
        ht, r_ = c.P[..., 1], np.hypot(c.P[..., 0], c.P[..., 2])
        side = smooth(0.0166, 0.0169, r_)
        c.base(STEEL, 0.45, 0.6)
        col = np.where((ht > 0.036)[..., None], rgb(0.200, 0.150, 0.080), rgb(0.032, 0.045, 0.036))
        gone = 0.05 + c.n2 * 0.5 + c.n3 * 0.25 + edges_of(ht, ((0.003, 0.003, 0.6), (0.0565, 0.0025, 0.45))) + smooth(0.030, 0.0, ht) * 0.12
        left = (1 - smooth(0.40, 0.44, gone)) * side
        c.rust(0.36 + (1 - left) * 0.22 + 0.25 * smooth(0.02, 0.0, ht) * side, 83, 1.3, 0.0003)
        c.layer(left, col * (1 + 0.14 * c.n1[..., None]), 0.45, 0.05, 0.00010)
        ink = c.lines([(0, c.hm * 0.0, 0, 0)], 0.0)
        y36 = t.v_at(0.036) * c.hm
        ink = np.maximum(ink, smooth(0.0007, 0.0004, np.abs(c.y - y36 - 0.0022)))
        ink = np.maximum(ink, smooth(0.0007, 0.0004, np.abs(c.y - y36 + 0.0022)) * 1.0)
        # A plus, a zigzag, small print.
        for x0 in (0.018, 0.070):
            ink = np.maximum(ink, c.lines([(x0 - 0.0035, y36 + 0.0105, x0 + 0.0035, y36 + 0.0105), (x0, y36 + 0.0070, x0, y36 + 0.0140)], 0.0016))
            ink = np.maximum(ink, c.lines([(x0 + 0.003, y36 - 0.006, x0 - 0.003, y36 - 0.0145), (x0 - 0.003, y36 - 0.0145, x0 + 0.0028, y36 - 0.0140), (x0 + 0.0028, y36 - 0.0140, x0 - 0.0026, y36 - 0.0235)], 0.0017))
        ink = np.maximum(ink, c.lines(K.greek(c, 0.032, 0.056, y36 - 0.008, 5, 0.0030, 0.0015, 3), 0.0003))
        c.layer(ink * left * smooth(-0.7, 0.0, c.n1 + c.n2 * 0.5) * 0.85, np.where((ht > 0.036)[..., None], rgb(0.04, 0.05, 0.045), rgb(0.30, 0.26, 0.17)), 0.5)
        split = np.exp(-((c.dx(c.wm * 0.143 + c.n1 * 0.0006) / 0.0004) ** 2)) * side * smooth(0.040, 0.030, ht)
        c.layer(split, rgb(0.012, 0.009, 0.007), 0.9, 0, -0.0004)
        # What came out of it: white salt, blue-green where it found copper, brown where it ate the steel.
        leak = smooth(-0.05, 0.35, fbm(c.P, 120, 4, 7) + smooth(0.046, 0.060, ht) * 0.55 + 0.9 * np.exp(-((c.dx(c.wm * 0.143) / 0.0030) ** 2)) * (ht < 0.045) - 0.32)
        c.layer(leak, lerp(rgb(0.46, 0.47, 0.43), rgb(0.150, 0.215, 0.185), smooth(0.0, 0.6, c.n1 + c.n3 * 0.4)[..., None]), 0.95, 0, 0.0005)
        c.h += leak * c.n3 * 0.0005
        filth(c, 0.30)
        c.dust(0.25)
    metal.add(t.chart, paint)

    # The crust itself, thick enough to pick at.
    crust = Chart("battery_crust", 0.075, 0.030, lambda u, v: np.stack([np.sin(u * 4.4 - 0.6) * 0.017, 0.036 + v * 0.026, np.cos(u * 4.4 - 0.6) * 0.017], -1), 1.2)

    def grow(u, v):
        n = n1d(u * 0.075, v * 0.03, 150, 3) * 0.55 + n1d(u * 0.075, v * 0.03, 420, 4) * 0.3
        top_ = float(smooth(0.35, 0.75, v))
        return min(0.35 + top_ * 0.45 + n - 0.45, min(u, 1 - u) * 7 + n * 0.5, (1 - v) * 9 + 0.1 + n * 0.5)

    def crust_at(u, v):
        a = u * 4.4 - 0.6
        k = min(v / 0.62, 1.0)
        r_ = 0.0171 if v < 0.62 else lerp(0.0168, 0.0060, (v - 0.62) / 0.38)
        y = lerp(0.036, 0.0575, k) if v < 0.62 else 0.0577
        big = max(grow(u, v), 0.0) * 0.0028 * (1 + 0.5 * n1d(u * 0.075, v * 0.03, 700, 6)) + 0.0002
        if v < 0.62:
            r_ += big
        else:
            y += big
            r_ += big * 0.5 * (1 - (v - 0.62) / 0.38)
        return warp(np.array([math.sin(a) * r_, y, math.cos(a) * r_]))
    m.sheet(crust, 30, 13, grow, crust_at, 0.0006, seed=9, jitter=0.5)

    def paint_crust(c):
        c.base(rgb(0.37, 0.36, 0.30), 0.96)
        c.layer(smooth(0.05, 0.55, fbm(c.P, 170, 3, 5)) * 0.85, rgb(0.155, 0.225, 0.190))
        c.layer(smooth(0.0, 0.45, fbm(c.P, 210, 3, 15)) * 0.85, rgb(0.165, 0.095, 0.045))
        d1, d2, who = cells(c.P, 900, 2)
        c.h += np.clip(d2 - d1, 0, 0.5) * 0.0007 + c.n3 * 0.0004
        c.col *= (0.7 + 0.6 * np.clip(d2 - d1, 0, 0.5) + 0.2 * who)[..., None]
        c.dust(0.2)
    crust.occlude = False
    metal.add(crust, paint_crust)


# ---------------------------------------------------------------- keys

def make_keys():
    m = piece("keys", "solid", metal, 34)

    def circle(cx, cz, rx, rz=None, n=12, a0=0.0):
        rz = rz or rx
        return [(cx + math.cos(a0 + TAU * i / n) * rx, cz + math.sin(a0 + TAU * i / n) * rz) for i in range(n)]

    def put(turn, x, z, y, tilt=0.0, roll=0.0):
        """The hole of every key sits on the ring; each has fallen its own way."""
        ca, sa = math.cos(turn), math.sin(turn)

        def xf(q):
            lift = q[2] * tilt + q[0] * roll
            return np.array([x + q[0] * ca + q[2] * sa, y + q[1] + lift, z - q[0] * sa + q[2] * ca])
        return xf

    def key_chart(name, w, ln, x0, z0):
        ch = Chart(name, w, ln, lambda u, v: np.stack([x0 + u * w, np.zeros_like(u) + 0.002, z0 + (1 - v) * ln], -1), 1.6)
        ch.occlude = False
        return ch, (lambda x, z: ((x - x0) / w, 1 - (z - z0) / ln))

    def paint_key(col, seed, worn, grooves=()):
        def go(c):
            c.base(np.asarray(col, F) * (1 + 0.1 * c.n1[..., None]), 0.42, 0.55)
            # Hands polished the high places; the rest went dull.
            c.layer(smooth(-0.75, 0.35, c.n1 + c.n2 * 0.6) * 0.88, np.asarray(col, F) * rgb(0.24, 0.20, 0.16), 0.75, 0.15)
            c.rust(worn + 0.1 * c.n1, seed, 1.6, 0.00018)
            for x0, y0, x1, y1, gw, deep in grooves:
                g_ = blur(c.lines([(x0, y0, x1, y1)], gw), 1)
                c.layer(g_ * 0.7, np.asarray(col, F) * 0.10, 0.95, 0, -deep)
            c.layer(c.scratches(60, 0.012, 0.00016, seed) * 0.3, np.asarray(col, F) * 0.9, 0.4, 0.5)
            filth(c, 0.34)
            c.dust(0.2)
        return go
    brass, steel, dull = rgb(0.36, 0.25, 0.095), rgb(0.34, 0.33, 0.31), rgb(0.25, 0.20, 0.14)

    # One: an old lever key with a round shank. The ring is at the origin of each key, the bit points down +z.
    ch, uv = key_chart("key_lever", 0.026, 0.074, -0.013, -0.010)
    xf = put(0.42, 0.0195, 0.0075, 0.0035, -0.028)
    outer = circle(0, 0.0035, 0.0115, 0.0098, 22)
    m.slab(ch, outer, [circle(0, 0.0035, 0.0066, 0.0055, 14)], -0.0018, 0.0018, 0.0007, xf, uv)
    m.tube(ch, [xf(np.array([0, 0, z])) for z in (0.0118, 0.0135, 0.0136, 0.0160, 0.0161, 0.030, 0.050, 0.0610, 0.0625)], [0.0024, 0.0024, 0.0036, 0.0036, 0.0025, 0.0024, 0.0024, 0.0023, 0.0014], 9)
    m.slab(ch, [(0.0015, 0.0455), (0.0118, 0.0455), (0.0118, 0.0490), (0.0085, 0.0490), (0.0085, 0.0508), (0.0118, 0.0508), (0.0118, 0.0545), (0.0070, 0.0545), (0.0070, 0.0562), (0.0118, 0.0562), (0.0118, 0.0590), (0.0015, 0.0590)], [], -0.0014, 0.0014, 0.0003, xf, uv)
    metal.add(ch, paint_key(steel, 5, 0.48))

    # Two: a flat brass cylinder key, its cuts worn round.
    ch2, uv2 = key_chart("key_flat", 0.024, 0.056, -0.012, -0.007)
    head = [(0.0036, 0.0145), (0.0075, 0.0125), (0.0106, 0.0085), (0.0112, 0.0030), (0.0088, -0.0020), (0.0045, -0.0046), (-0.0045, -0.0046), (-0.0088, -0.0020), (-0.0112, 0.0030), (-0.0106, 0.0085), (-0.0075, 0.0125), (-0.0040, 0.0145)]
    blade = [(-0.0040, 0.0430), (-0.0018, 0.0462), (0.0004, 0.0452), (0.0016, 0.0428), (0.0008, 0.0412), (0.0020, 0.0394), (0.0032, 0.0386), (0.0016, 0.0366), (0.0008, 0.0352), (0.0026, 0.0330), (0.0034, 0.0322), (0.0022, 0.0300), (0.0030, 0.0282), (0.0012, 0.0264), (0.0020, 0.0246), (0.0036, 0.0226), (0.0036, 0.0165)]
    order = [(-x, z) for x, z in reversed(blade)]
    pts = [(-x, z) for x, z in head[::-1]][0:0]
    ring_ = head[::-1]            # counter-clockwise in x, z
    pts = [p for p in ring_] + [(-0.0040, 0.0165)] + blade[0:1] + blade[1:]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    m.slab(ch2, pts, [circle(0, 0, 0.0027, None, 10)], -0.0010, 0.0010, 0.0003, put(-0.55, 0.0175, -0.0105, 0.0030, 0.035, 0.02), uv2)
    metal.add(ch2, paint_key(brass, 11, 0.02, ((0.0097, 0.004, 0.0097, 0.036, 0.0011, 0.0004), (0.0128, 0.002, 0.0128, 0.036, 0.0008, 0.0003), (0.006, 0.0415, 0.018, 0.0415, 0.0006, 0.0002))))

    # Three: a small padlock key, bent.
    ch3, uv3 = key_chart("key_small", 0.018, 0.042, -0.009, -0.006)

    def bent(q, base=put(-1.75, 0.0060, -0.0205, 0.0026, 0.02, -0.03)):
        q = np.array(q)
        q[1] += max(q[2] - 0.016, 0) ** 2 * 9.0
        return base(q)
    head3 = circle(0, 0.0028, 0.0078, 0.0070, 18)
    m.slab(ch3, head3, [circle(0, 0, 0.0022, None, 8)], -0.0008, 0.0008, 0.0003, bent, uv3)
    m.slab(ch3, [(-0.0021, 0.0088), (0.0021, 0.0088), (0.0021, 0.0180), (0.0012, 0.0186), (0.0012, 0.0202), (0.0030, 0.0208), (0.0030, 0.0226), (0.0014, 0.0232), (0.0014, 0.0250), (0.0030, 0.0258), (0.0030, 0.0280), (0.0006, 0.0312), (-0.0016, 0.0308), (-0.0026, 0.0282), (-0.0021, 0.0250)], [], -0.0008, 0.0008, 0.0002, bent, uv3)
    metal.add(ch3, paint_key(dull, 17, 0.36, ((0.009, 0.004, 0.009, 0.026, 0.0008, 0.0003),)))

    # The ring they hang on: wire wound twice, sprung a little open.
    wire = Chart("key_ring", 0.010, 0.060, lambda u, v: np.stack([np.sin(v * TAU) * 0.021, np.sin(u * TAU) * 0.001 + 0.003, np.cos(v * TAU) * 0.021], -1), 0.8)
    wire.occlude = False
    loop = []
    for i in range(49):
        a = i / 48 * TAU * 1.86 + 2.2
        loop.append((math.sin(a) * (0.0208 + 0.0003 * math.sin(a * 3)), 0.0026 + 0.0021 * i / 48 + 0.0012 * math.sin(a + 0.5), math.cos(a) * 0.0208))
    m.tube(wire, loop, 0.00105, 6, 12)
    metal.add(wire, paint_key(steel, 23, 0.47))

    # A tag of card in a tin rim, and on it, in somebody's hand, what they open.
    tag = Chart("key_tag", 0.030, 0.030, lambda u, v: np.stack([(u - 0.5) * 0.030, np.zeros_like(u) + 0.002, (0.5 - v) * 0.030], -1), 2.2)
    tag.occlude = False
    at = put(0.35, -0.0330, 0.0010, 0.0034, 0.05, 0.03)

    def uvt(x, z):
        return (0.5 + x / 0.030, 0.5 - z / 0.030)
    m.slab(tag, circle(0, 0, 0.0142, None, 24), [circle(0.0106, -0.0004, 0.0016, None, 8)], -0.0006, 0.0006, 0.0002, at, uvt)
    rim_ = [at(np.array([math.cos(a) * 0.0142, 0, math.sin(a) * 0.0142])) for a in np.linspace(0, TAU, 25)]
    m.tube(wire, rim_, 0.0010, 5, 12, caps=False)
    thread = [at(np.array([0.0106, 0.0002, 0.0])), at(np.array([0.0122, 0.0024, 0.0])), at(np.array([0.0145, 0.0022, -0.0006])), np.array([-0.0195, 0.0050, 0.0012]), np.array([-0.0214, 0.0040, 0.0020]), np.array([-0.0205, 0.0008, 0.0014]), at(np.array([0.0138, -0.0012, 0.0008])), at(np.array([0.0106, -0.0010, 0.0]))]
    m.tube(wire, thread, 0.0005, 5)

    def paint_tag(c):
        old_paper(c, PAPER * 1.0, damp=0.8, seed=33)
        segs, _ = K.write("store", 0.0036, 0.0132, 0.0036, 3, width=0.00058, gap=0.30)
        c.layer(c.lines(segs, 0.0006) * (0.75 + 0.25 * c.n2), rgb(0.045, 0.04, 0.06), 0.8)
        c.stain(smooth(0.0095, 0.0140, np.hypot(c.x - 0.015, c.y - 0.015)) * 0.75, (0.36, 0.22, 0.13))
        filth(c, 0.28)
        c.dust(0.15)
    metal.add(tag, paint_tag)


# ---------------------------------------------------------------- cloth and rope

def make_bandage():
    m = piece("bandage", "solid", cloth, 40)
    r, h = 0.0365, 0.058
    t = Turned("bandage_roll", [(0.0052, 0.004), (0.0052, 0.0006), (0.012, 0.0002), (0.026, 0.0), (0.0350, 0.0004), (r, 0.0024), (r + 0.0004, 0.020), (r + 0.0004, 0.040), (r, h - 0.0024), (0.0350, h - 0.0004), (0.026, h + 0.0004), (0.012, h - 0.0003), (0.0056, h - 0.0010), (0.0050, h - 0.010), (0.0, h - 0.012)], 0.9)

    def warp(q):
        a = math.atan2(q[0], q[2])
        k = 1 + 0.030 * math.sin(2 * a + 0.4) + 0.010 * math.sin(3 * a)
        return np.array([q[0] * k, q[1] * (1 + 0.012 * math.sin(a)) + 0.0010 * n1d(q[0], q[2], 60, 3) * (q[1] > 0.03), q[2] * k])
    m.turned(t, 26, warp)
    cotton = rgb(0.300, 0.262, 0.188)

    def weave(c, x, y, pitch=0.00125):
        return np.maximum(np.sin(x * TAU / pitch), 0) ** 0.7 + np.maximum(np.sin(y * TAU / pitch), 0) ** 0.7

    def paint(c):
        ht, r_ = c.P[..., 1], np.hypot(c.P[..., 0], c.P[..., 2])
        c.base(cotton * (1 + 0.12 * c.n1[..., None]), 0.97)
        end = smooth(r - 0.0016, r - 0.0030, r_)
        # The end of a roll is a hundred edges.
        spiral = (r_ / 0.00072 + c.u + c.n2 * 0.9 + c.n1 * 1.2)
        edge = np.abs((spiral % 1.0) - 0.5) * 2
        c.h += end * (edge ** 0.8 * 0.00055 + noise(np.stack([spiral * 0.02, c.u * 0.03, c.u * 0], -1), 40, 3) * 0.0008)
        c.col *= (1 - end * (1 - smooth(0.0, 0.5, edge)) * 0.45)[..., None]
        w_ = weave(c, c.x, c.y) * (1 - end)
        c.h += w_ * 0.00012
        c.col *= (0.80 + 0.13 * w_ + end * 0.2)[..., None]
        # Damp came up from the shelf, and something was spilt on it once.
        rise = smooth(0.021, 0.013, ht + c.n1 * 0.010)
        c.stain(rise * 0.65, (0.56, 0.40, 0.23))
        c.stain(np.exp(-(((ht + c.n1 * 0.010 - 0.0185) / 0.0016) ** 2)) * 0.7, (0.45, 0.28, 0.14))
        c.stain(smooth(0.25, 0.5, fbm(c.P, 45, 4, 9)) * 0.6, (0.55, 0.36, 0.20))
        c.layer(smooth(0.42, 0.62, fbm(c.P, 260, 3, 19)) * 0.7, rgb(0.055, 0.058, 0.042), 0.98)
        filth(c, 0.28)
        c.dust(0.35)
    cloth.add(t.chart, paint)

    # The paper it came in: torn open, still round three sides of it.
    R, y0, y1, a0, a1 = 0.0386, 0.0035, 0.0560, -2.55, 2.62
    ln = R * (a1 - a0)

    def inside(u, v):
        x, y = u * ln, v * 0.0525
        n = n1d(x, y, 70, 61) * 0.55 + n1d(x, y, 240, 62) * 0.28 + n1d(x, y, 800, 63) * 0.10
        side = min(y, 0.0525 - y) / 0.0040
        rip = min((ln - x) / 0.012, x / 0.010)
        gash = (abs(x - ln * 0.60 - (y - 0.0525) * 0.35 - n * 0.005) - max(y - 0.018, 0) * 0.42) / 0.006 + (2.0 if y < 0.018 else 0.0)
        return min(side * 0.5 + 0.10 + n * 0.12, rip * 0.6 + n * 0.75, gash) * 0.006

    def lift(u, v):
        f = max(inside(u, v), 0) / 0.006
        x, y = u * ln, v * 0.0525
        lip = max(1 - abs(x - ln * 0.60) / 0.022, 0) * max((y - 0.014) / 0.038, 0)
        ends = max(max(0.16 - u, 0) / 0.16, max(u - 0.84, 0) / 0.16)
        return 0.0115 * lip ** 1.3 + 0.013 * ends ** 1.6 + 0.0010 * max(n1d(x, y, 45, 5), 0) + 0.0008 * (1 - min(f, 1))
    lab = label_chart("bandage_wrap", R, y0, y1, a0, a1, 1.0)
    wrap_label(m, lab, R, y0, y1, a0, a1, 40, 12, inside, lift, 0.00022, warp=warp, seed=26)

    def paint_wrap(c):
        old_paper(c, rgb(0.33, 0.265, 0.165), damp=1.0, seed=44)
        w_, h_ = c.wm, c.hm
        mid = w_ * 0.36
        fade = smooth(-0.6, 0.15, fbm(c.P, 55, 3, 27)) * (0.65 + 0.35 * smooth(-0.3, 0.3, c.n3))
        ink = rgb(0.035, 0.055, 0.085)
        c.layer(smooth(0.0118, 0.0114, np.abs(np.hypot(c.x - mid, c.y - h_ * 0.56) - 0.0)) * fade * 0.85, ink)
        c.layer(cross(c, mid, h_ * 0.56, 0.0078, 0.0026) * fade * 0.95, PAPER * 0.95)
        c.layer(c.lines([(0.0, 0.0045, w_, 0.0045), (0.0, h_ - 0.0045, w_, h_ - 0.0045)], 0.0014) * fade * 0.8, ink)
        c.layer(c.lines(K.greek(c, mid + 0.018, mid + 0.062, h_ * 0.60, 1, 1, 0.0066, 5, 0.0) + K.greek(c, mid + 0.018, mid + 0.062, h_ * 0.46, 4, 0.0042, 0.0021, 2), 0.0004) * fade * 0.8, ink)
        c.layer(c.lines(K.greek(c, mid - 0.055, mid - 0.018, h_ * 0.70, 6, 0.0042, 0.0020, 13), 0.0004) * fade * 0.75, ink)
        c.h += ridged(c.P, 75, 3, 81) * 0.0007
        torn_edge(c, inside, 0.0012)
        filth(c, 0.26)
        c.dust(0.3)
    cloth.add(lab, paint_wrap)

    # The end of the bandage, come loose and hanging.
    tail = Chart("bandage_tail", 0.050, 0.044, lambda u, v: np.stack([u * 0.05, v * 0.044, np.zeros_like(u) + 0.04], -1), 0.8)

    def tail_at(u, v):
        a = 0.60 + min(u, 0.35) * 1.4
        out = R + 0.0012 + 0.020 * max(u - 0.2, 0) ** 1.4
        s = max(u - 0.35, 0) * 0.030
        q = np.array([math.sin(a) * out + math.cos(a) * s, 0.0075 + v * 0.041 - 0.012 * max(u - 0.3, 0) ** 1.5 * (1.2 - v), math.cos(a) * out - math.sin(a) * s])
        return q + np.array([1, 0, 1]) * 0.0016 * math.sin(u * 14 + v * 3) * u

    def frayed(u, v):
        return min((0.93 - u) + 0.055 * n1d(v * 0.04, 0, 900, 5) + 0.05 * n1d(v * 0.04, 0, 200, 7), min(v, 1 - v) * 0.9 + 0.01 + 0.02 * n1d(u, 0, 40, 9)) * 0.05
    m.sheet(tail, 16, 12, frayed, tail_at, 0.00035, seed=12, jitter=0.45)

    def paint_tail(c):
        c.base(cotton * 0.95 * (1 + 0.14 * c.n1[..., None]), 0.97)
        w_ = weave(c, c.x + c.n2 * 0.0004, c.y + c.n1 * 0.0006)
        c.h += w_ * 0.00016
        c.col *= (0.72 + 0.17 * w_)[..., None]
        c.stain(smooth(0.0, 0.5, fbm(c.P, 60, 4, 3)) * 0.65, (0.52, 0.34, 0.19))
        c.stain(smooth(0.4, 1.0, c.u) * 0.65, (0.5, 0.38, 0.25))
        filth(c, 0.36)
        c.dust(0.2)
    cloth.add(tail, paint_tail)


def make_rope():
    m = piece("rope", "solid", cloth, 60)
    rad = 0.0056
    ch = Chart("rope_lay", TAU * rad, 0.084, lambda u, v: np.stack([np.sin(u * TAU) * rad, v * 0.084, np.cos(u * TAU) * rad], -1), 1.5, True)
    ch.occlude = False
    rr = random.Random(21)
    # Six turns let fall on a shelf, one over another, then three turns hitched round the bundle.
    pts, turns = [], 6.35
    n = int(turns * 26)
    for i in range(n + 1):
        t = i / 26
        a = t * TAU + 0.4
        k = int(t)
        f = t - k
        r_ = (0.094, 0.104, 0.099, 0.090, 0.101, 0.096, 0.108, 0.1)[k] * (1 - f) + (0.094, 0.104, 0.099, 0.090, 0.101, 0.096, 0.108, 0.1)[k + 1] * f
        y = (0.0060, 0.0062, 0.0160, 0.0165, 0.0262, 0.0270, 0.0330, 0.0330)[k] * (1 - f) + (0.0060, 0.0062, 0.0160, 0.0165, 0.0262, 0.0270, 0.0330, 0.0330)[k + 1] * f
        r_ += 0.0045 * n1d(math.sin(a), t * 0.6, 1.3, 3) + 0.0014 * math.sin(3 * a + k)
        y += 0.0024 * n1d(math.cos(a), t * 0.9, 1.7, 5)
        pts.append((math.sin(a) * r_ * 1.07, max(y, rad), math.cos(a) * r_ * 0.92))
    # The loose end wanders off across the shelf.
    x, z = pts[-1][0], pts[-1][2]
    y = pts[-1][1]
    dx, dz = pts[-1][0] - pts[-2][0], pts[-1][2] - pts[-2][2]
    s = math.hypot(dx, dz)
    way = math.atan2(dx, dz)
    for i in range(9):
        way += (-0.05, -0.22, -0.30, -0.22, 0.1, 0.35, 0.42, 0.3, 0.1)[i]
        x, z = x + math.sin(way) * s * 0.62, z + math.cos(way) * s * 0.62
        y = max(y - 0.0055, rad)
        pts.append((x, y, z))
    m.tube(ch, pts, rad, 7, 4, caps=False)
    seat = Chart("rope_end", 0.02, 0.02, lambda u, v: np.stack([(u - 0.5) * 0.02, np.zeros_like(u), (v - 0.5) * 0.02], -1), 1.0)
    seat.occlude = False

    def fray(at, way_, seed, n_=22):
        """Where it was cut: the lay opens and every yarn goes its own way."""
        r2 = random.Random(seed)
        f = np.array(way_, float)
        f /= np.linalg.norm(f)
        for _ in range(n_):
            side = np.array([r2.gauss(0, 1), r2.gauss(0, 1), r2.gauss(0, 1)])
            side -= f * side.dot(f)
            side /= np.linalg.norm(side) + 1e-9
            p0 = np.array(at) + side * r2.uniform(0, rad * 0.75) - f * 0.004
            ln = r2.uniform(0.010, 0.026)
            line = []
            for k in range(4):
                t = k / 3
                q = p0 + f * ln * t + side * ln * 0.55 * t * t + np.array([0, -0.006 * t * t, 0])
                q[1] = max(q[1], 0.0006)
                line.append(q)
            m.tube(seat, line, [0.0011, 0.0009, 0.0007, 0.0002], 3, caps=False)
    fray(pts[-1], np.array(pts[-1]) - np.array(pts[-2]), 4)
    fray(pts[0], np.array(pts[0]) - np.array(pts[1]), 6)
    # The hitch.
    a = 2.35
    c0 = np.array([math.sin(a) * 0.099 * 1.07, 0.0195, math.cos(a) * 0.099 * 0.92])
    out = np.array([math.sin(a), 0, math.cos(a)])
    along = np.array([math.cos(a), 0, -math.sin(a)])
    hitch = []
    for i in range(3 * 14 + 1):
        t = i / 14
        b = t * TAU
        hitch.append(c0 + out * math.cos(b) * 0.0205 + np.array([0, 1, 0]) * max(math.sin(b) * 0.0225, -0.0139) + along * (t - 1.5) * 0.0125)
    m.tube(ch, hitch, rad * 0.96, 7, 4)
    fray(hitch[-1], along + out * 0.3, 8, 14)
    # Hairs: hemp is never smooth.
    for _ in range(70):
        i = rr.randrange(4, len(pts) - 2)
        p0 = np.array(pts[i])
        t = np.array(pts[i + 1]) - p0
        t /= np.linalg.norm(t)
        side = np.array([rr.gauss(0, 1), abs(rr.gauss(0, 1)), rr.gauss(0, 1)])
        side -= t * side.dot(t)
        side /= np.linalg.norm(side)
        ln = rr.uniform(0.004, 0.011)
        b0 = p0 + side * rad * 0.9
        w_ = np.cross(side, t) * 0.00022
        tip = b0 + side * ln * 0.6 + t * ln * rr.uniform(-0.8, 0.8)
        q = [m.p(b0 - w_, seat, 0.4, 0.4), m.p(b0 + w_, seat, 0.6, 0.4), m.p(tip, seat, 0.5, 0.6)]
        m.face(*q)
        m.face(*[m.p(m.v[k], seat, 0.5, 0.5) for k in reversed(q)])

    def paint(c):
        # Three strands laid up right-handed, each of them spun from yarns, each yarn from fibre.
        s_ = (c.u * 3 + c.v * 6) % 1.0          # 3 round, and it joins up with itself end to end
        up = np.sqrt(np.clip(1 - ((s_ - 0.5) * 2) ** 2, 0, 1))
        yarn = 0.5 + 0.5 * np.cos((c.u * 3 + c.v * 6) * TAU * 0 + (c.u * 9 - c.v * 30) * TAU)
        hair = noise(np.stack([np.sin(c.u * TAU) * 0.0056, np.cos(c.u * TAU) * 0.0056, np.sin(c.v * TAU) * 0.004], -1), 2600, 3)
        c.base(lerp(rgb(0.150, 0.108, 0.062), rgb(0.225, 0.170, 0.102), (yarn * 0.6 + 0.4 * up)[..., None]), 0.97)
        c.col *= (1 + 0.24 * hair + 0.2 * c.n2)[..., None]
        groove = smooth(0.42, 0.0, up)
        c.layer(groove, rgb(0.030, 0.022, 0.014), 0.98)
        c.h += up * 0.0017 + yarn * 0.00030 * up + hair * 0.00016
        c.ao = np.clip(0.35 + up * 0.7, 0, 1).astype(F)
        c.stain(smooth(0.1, 0.6, fbm(np.stack([np.sin(c.u * TAU) * 0.0056, np.cos(c.u * TAU) * 0.0056, np.sin(c.v * TAU) * 0.014], -1), 90, 3, 5)) * 0.6, (0.40, 0.33, 0.25))
        c.layer(smooth(0.0, 0.5, fbm(np.stack([np.sin(c.u * TAU) * 0.0056, np.cos(c.u * TAU) * 0.0056, np.sin(c.v * TAU) * 0.014], -1), 55, 3, 15)) * 0.5, DIRT * 0.8, 0.98)
    cloth.add(ch, paint)
    cloth.add(seat, lambda c: (c.base(rgb(0.27, 0.20, 0.115), 0.97), c.stain(smooth(-0.2, 0.5, c.n3) * 0.4, (0.5, 0.4, 0.3))) and None)


# ---------------------------------------------------------------- paper

def paper(item, w, h, bend, inside, front, back=None, nu=16, nv=12, thick=0.00035, dens=1.6, seed=1):
    """A sheet lying face up, its top edge away from you. `bend(x, z)`: how high each spot has curled."""
    m = piece(item, "solid", cloth, 50)
    ch = flat(item + "_front", w, h, dens)
    bk = flat(item + "_back", w, h, 0.45)
    ch.occlude = bk.occlude = False

    def at(u, v):
        x, z = (u - 0.5) * w, (0.5 - v) * h
        return np.array([x, thick + max(bend(x, z), 0.0), z])
    m.sheet(ch, nu, nv, inside, at, thick, seed=seed, back=bk, jitter=0.2)
    cloth.add(ch, front)
    cloth.add(bk, back or (lambda c: old_paper(c, PAPER * 0.8, damp=1.0, seed=seed + 50)))
    return m


def ragged(w, h, seed, tear=None):
    def inside(u, v):
        x, y = u * w, v * h
        n = n1d(x, y, 60, seed) * 0.0006 + n1d(x, y, 350, seed + 1) * 0.00035
        f = min(x, w - x, y, h - y) + 0.0002 + n
        return min(f, tear(x, y)) if tear else f
    return inside


def crease(c, x0, y0, x1, y1, deep=0.0004, seed=0):
    """An old fold: the fibres broke along it and it took the dirt."""
    ln = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln
    d = (c.x - x0) * nx + (c.y - y0) * ny + c.n1 * 0.0011 + c.n2 * 0.0006
    some = smooth(-0.7, 0.35, fbm(c.P, 60, 3, seed + 88))
    c.h -= np.exp(-((d / 0.0011) ** 2)) * deep * 0.6 * (0.4 + some)
    c.stain(np.exp(-((d / 0.0010) ** 2)) * 0.42 * some, (0.52, 0.38, 0.25))
    c.layer(np.exp(-((d / 0.0003) ** 2)) * smooth(0.0, 0.4, c.n3) * 0.7, PAPER * 1.2)


def handwriting(c, lines, col, seed, width=0.0006):
    segs = []
    for k, (text, x, y, size) in enumerate(lines):
        got, _ = K.write(text, x, y, size, seed + k, width=width * (size / 0.0036) ** 0.5)
        segs += got
    ink = c.lines(segs, width)
    c.layer(ink * (0.86 + 0.14 * c.n3) * smooth(-1.1, -0.35, c.n1), col, 0.75, None, -0.00004)
    return ink


def make_reception():
    w, h = 0.178, 0.124

    def bend(x, z):
        corner = max(1 - math.hypot((x - w / 2) * 1.0, (z - h / 2)) / 0.060, 0)
        other = max(1 - math.hypot((x + w / 2), (z - h / 2) * 1.2) / 0.040, 0)
        return 0.017 * corner ** 1.7 + 0.008 * other ** 1.6 + 0.0016 * max(n1d(x, z, 22, 3), 0) + 0.0010 * math.exp(-((x + 0.004) / 0.012) ** 2)

    def tear(x, y):
        return max(abs(x - 0.151) - (0.030 - (h - y)) * 0.10, y - h + 0.012 + 0.0) if y > h - 0.030 else 1.0

    def front(c):
        old_paper(c, PAPER * 1.0, damp=0.95, seed=71)
        # Torn from a ruled pad.
        c.layer(c.lines([(0.0, 0.010 + i * 0.0118, w, 0.010 + i * 0.0118) for i in range(9)], 0.00035) * 0.42, rgb(0.13, 0.17, 0.24))
        c.layer(c.lines([(0.017, 0, 0.017, h)], 0.0004) * 0.4, rgb(0.30, 0.09, 0.07))
        crease(c, w * 0.49, 0, w * 0.48, h, 0.0005)
        crease(c, 0, h * 0.52, w, h * 0.50, 0.0004)
        ink = rgb(0.028, 0.032, 0.070)
        handwriting(c, [("WARD 2 IS STAYING.", 0.0215, 0.0935, 0.0052), ("Do not send the buses", 0.0215, 0.0705, 0.0043), ("back for us. We have", 0.0215, 0.0587, 0.0043),
                        ("the lamps and we have", 0.0215, 0.0469, 0.0043), ("each other.", 0.0215, 0.0351, 0.0043), ("- M.", 0.118, 0.0175, 0.0052)], ink, 5, 0.00062)
        c.layer(c.lines([(0.022, 0.0895, 0.094, 0.0903), (0.024, 0.0885, 0.082, 0.0892)], 0.0006) * 0.8, ink)
        e = np.abs(np.hypot(c.x - 0.140, c.y - 0.062) - 0.036 - c.n1 * 0.0008)
        c.stain(np.exp(-((e / 0.0014) ** 2)) * (0.6 + 0.5 * c.n1), (0.42, 0.25, 0.12))
        c.stain(smooth(0.010, 0.0, np.minimum(np.minimum(c.x, w - c.x), np.minimum(c.y, h - c.y)) + c.n2 * 0.004) * 0.6, (0.55, 0.40, 0.25))
        filth(c, 0.24)
        c.dust(0.2)
    m = paper("note_reception", w, h, bend, ragged(w, h, 5, tear), front, None, 18, 13, seed=4)
    # Tape across the top corners: gone brown, one end let go.
    tape = Chart("note_tape", 0.052, 0.019, lambda u, v: np.stack([(u - 0.5) * 0.052, np.zeros_like(u), (0.5 - v) * 0.019], -1), 0.8)
    tape.occlude = False

    def paint_tape(c):
        c.base(rgb(0.235, 0.155, 0.070) * (1 + 0.2 * c.n1[..., None]), 0.38)
        c.layer(smooth(0.05, 0.4, fbm(c.P, 130, 3, 5)) * 0.6, rgb(0.34, 0.255, 0.135), 0.5)
        c.stain(smooth(0.0022, 0.0, np.minimum(c.y, c.hm - c.y)) * 0.7, (0.35, 0.25, 0.17))
        c.h += ridged(c.P, 160, 2, 3) * 0.0003
        c.dust(0.35)
    cloth.add(tape, paint_tape)
    for x, z, turn, let in ((-w / 2 + 0.014, -h / 2 + 0.009, 0.72, 0.0), (w / 2 - 0.018, -h / 2 + 0.006, -0.55, 1.0)):
        ca, sa = math.cos(turn), math.sin(turn)

        def place(u, v, x=x, z=z, ca=ca, sa=sa, let=let):
            a, b = (u - 0.5) * 0.050, (0.5 - v) * 0.0185
            px, pz = x + a * ca + b * sa, z - a * sa + b * ca
            on = abs(px) < w / 2 and abs(pz) < h / 2
            return np.array([px, 0.0010 * (1 if on else 0.45) + 0.0004 + 0.013 * let * max(u - 0.62, 0) ** 1.4 * 2.2, pz])
        m.sheet(tape, 12, 3, lambda u, v: min(u, 1 - u) * 0.05 - 0.0006 + 0.0007 * math.sin(v * 40), place, 0.0002, seed=3, jitter=0.0)


def make_kitchen_note():
    w, h = 0.112, 0.150

    def bend(x, z):
        low = max((z - 0.015) / 0.060, 0)
        return 0.0125 * low ** 1.9 * (1 + 7 * x) + 0.0045 * max(-z - 0.052, 0) / 0.02 * abs(x) / 0.05 + 0.0008 * max(n1d(x, z, 25, 7), 0)

    def tear(x, y):
        return math.hypot(x - w * 0.98, y + 0.004) - 0.017 + 0.003 * n1d(x, y, 200, 3)

    def front(c):
        old_paper(c, PAPER * 1.02, damp=0.95, fox=0.9, seed=81)
        ink = rgb(0.040, 0.030, 0.028)
        handwriting(c, [("HOUSE RULES", 0.017, 0.1140, 0.0056), ("Quiet hours are all", 0.010, 0.0925, 0.0039), ("hours now.", 0.010, 0.0838, 0.0039), ("Shoes off inside.", 0.010, 0.0705, 0.0039),
                        ("Hum so we know", 0.010, 0.0572, 0.0039), ("it is you.", 0.010, 0.0485, 0.0039), ("Leave the bottles", 0.010, 0.0352, 0.0039), ("where they stand.", 0.010, 0.0265, 0.0039)], ink, 31, 0.00066)
        c.layer(c.lines([(0.016, 0.1092, 0.088, 0.1100)], 0.0008) * 0.85, ink)
        # The pin rusted and wept; a second hole shows it hung elsewhere once.
        px, py = w / 2, h - 0.0135
        c.stain(np.exp(-((np.hypot(c.x - px, c.y - py) / 0.0062) ** 2)) * 0.9, (0.40, 0.17, 0.07))
        c.stain(c.drip(px + 0.0008, py, 0.052, 0.0030, 5) * 0.85, (0.48, 0.24, 0.11))
        c.stain(c.drip(px - 0.0022, py, 0.026, 0.0014, 15) * 0.7, (0.48, 0.24, 0.11))
        c.layer(smooth(0.0010, 0.0006, np.hypot(c.x - px + 0.012, c.y - py - 0.004)), rgb(0.01, 0.008, 0.006), 0.9)
        crease(c, 0, h * 0.36, w, h * 0.34, 0.0004)
        c.stain(smooth(0.012, 0.0, np.minimum(np.minimum(c.x, w - c.x), np.minimum(c.y, h - c.y)) + c.n2 * 0.005) * 0.6, (0.52, 0.38, 0.23))
        c.stain(smooth(0.030, 0.0, c.y + c.n1 * 0.014) * 0.45, (0.60, 0.46, 0.30))
        filth(c, 0.26)
        c.dust(0.12)
    m = paper("note_kitchen", w, h, bend, ragged(w, h, 15, tear), front, None, 13, 16, 0.0005, seed=14)
    pin = Turned("pin_head", [(0.0046, 0.0006), (0.0050, 0.0012), (0.0044, 0.0024), (0.0026, 0.0033), (0.0, 0.0036)], 2.0)
    m.turned(pin, 12, lambda q: q + np.array([0, 0.0004 + 0.05 * q[0], -h / 2 + 0.0135]))

    def paint_pin(c):
        c.base(rgb(0.33, 0.24, 0.10), 0.4, 0.5)
        c.rust(0.44, 5, 1.8, 0.0002)
    pin.chart.occlude = False
    cloth.add(pin.chart, paint_pin)


def make_polaroid():
    w, h = 0.088, 0.107
    side = 0.079
    x0, y0 = (w - side) / 2, h - 0.0065 - side

    def bend(x, z):
        return 0.0105 * max((x + 0.004) / 0.048, 0) ** 2.1 * (1 - 5 * z) + 0.0045 * max((-x - 0.012) / 0.032, 0) ** 2 + 0.0002

    def scene(px, py):
        """A doorway into a bright room, seen from a passage, and pencil marks up its frame. `px`, `py` 0..1."""
        img = np.zeros(px.shape + (3,), F)
        img[:] = rgb(0.150, 0.130, 0.100)
        img *= (1 + 0.10 * np.sin(px * 95) ** 8)[..., None]                       # striped paper on the wall

        def rect(ax, ay, bx, by, col, soft=0.006, lean=0.0):
            nonlocal img
            q = px + lean * (py - 0.5)
            k = smooth(ax - soft, ax + soft, q) * smooth(bx + soft, bx - soft, q) * smooth(ay - soft, ay + soft, py) * smooth(by + soft, by - soft, py)
            img = img * (1 - k[..., None]) + np.asarray(col, F) * k[..., None]
            return k
        rect(0, 0, 1, 0.13, rgb(0.085, 0.060, 0.040), 0.01)                       # floor of the passage
        rect(0, 0.13, 1, 0.165, rgb(0.36, 0.34, 0.29))                            # skirting
        rect(0.36, 0.06, 0.93, 0.955, rgb(0.44, 0.42, 0.36), 0.005, 0.02)        # the frame
        rect(0.455, 0.03, 0.845, 0.880, rgb(0.55, 0.53, 0.43), 0.005, 0.02)      # the room, burnt out by its window
        rect(0.455, 0.03, 0.845, 0.215, rgb(0.24, 0.17, 0.10), 0.008, 0.02)      # its floor
        rect(0.56, 0.43, 0.765, 0.765, rgb(0.80, 0.82, 0.74), 0.012, 0.02)       # window
        rect(0.655, 0.43, 0.668, 0.765, rgb(0.40, 0.38, 0.32), 0.006, 0.02)
        rect(0.56, 0.585, 0.765, 0.600, rgb(0.40, 0.38, 0.32), 0.006, 0.02)
        rect(0.505, 0.150, 0.790, 0.300, rgb(0.20, 0.235, 0.25), 0.016, 0.02)    # a low bed under it
        rect(0.505, 0.285, 0.600, 0.345, rgb(0.50, 0.48, 0.41), 0.016, 0.02)     # pillow
        glow = np.exp(-(((px - 0.62) / 0.20) ** 2 + ((py - 0.10) / 0.09) ** 2)) * (py < 0.16)
        img += (glow * 0.25)[..., None] * rgb(1, 0.92, 0.72)                      # light on the boards
        for i, y in enumerate((0.235, 0.300, 0.362, 0.420, 0.474, 0.524, 0.568)):
            rect(0.372, y, 0.440 + 0.006 * (i % 2), y + 0.0075, rgb(0.02, 0.018, 0.016), 0.0030, 0.02)
            rect(0.385, y + 0.015, 0.385 + 0.034, y + 0.025, rgb(0.13, 0.12, 0.10), 0.004, 0.02)      # a date beside each
        return img

    def front(c):
        old_paper(c, rgb(0.275, 0.235, 0.158), damp=0.55, fox=0.5, seed=91)
        c.rough *= 0.62
        px, py = (c.x - x0) / side, (c.y - y0) / side
        on = smooth(-0.004, 0.004, px) * smooth(1.004, 0.996, px) * smooth(-0.004, 0.004, py) * smooth(1.004, 0.996, py)
        img = scene(px, py)
        vig = 1 - 0.45 * np.clip(((px - 0.5) ** 2 + (py - 0.5) ** 2) * 1.8, 0, 1)
        img = img * vig[..., None]
        # Fifty years in the light: the blacks went to rust, the whites to cream, the blue went altogether.
        img = lerp(img, (img @ rgb(0.35, 0.5, 0.15))[..., None] * rgb(1.12, 0.96, 0.70), 0.55)
        img = 0.050 * rgb(1.15, 0.90, 0.62) + np.clip((img - 0.20) * 1.35 + 0.20, 0.01, 1) * 0.50
        burn = smooth(0.95, 0.25, py + 0.35 * (1 - px) + c.n1 * 0.06)
        img = lerp(rgb(0.29, 0.245, 0.155), img, (0.72 + 0.28 * burn)[..., None])
        c.layer(on, img, 0.24, 0.0, -0.00010)
        # The gelatine cracked, and lifted where thumbs held it.
        d1, d2, _w = cells(c.P + 0.0006 * np.stack([c.n2, c.n2 * 0, c.n1], -1), 330, 4)
        crackle = smooth(0.055, 0.015, d2 - d1) * smooth(0.02, 0.35, fbm(c.P, 45, 3, 14)) * on
        c.layer(crackle * 0.8, rgb(0.13, 0.085, 0.045), 0.8, 0, -0.00012)
        # Down by the marks it has been touched so often that the picture is worn through to the paper.
        tx, ty = x0 + 0.405 * side, y0 + 0.640 * side
        e = np.hypot((c.x - tx) / 0.0050, (c.y - ty) / 0.0060) + c.n2 * 0.30 + c.n3 * 0.12
        c.layer(smooth(1.0, 0.62, e) * 0.80, rgb(0.30, 0.255, 0.17), 0.9, 0, -0.00008)
        c.stain(smooth(1.6, 1.0, e) * smooth(0.6, 1.0, e) * 0.5, (0.6, 0.45, 0.3))
        c.layer(c.scratches(40, 0.03, 0.00018, 6) * on * 0.5, rgb(0.44, 0.38, 0.27), 0.7)
        for fx, fy, s in ((0.016, 0.0125, 1.0), (0.070, 0.0185, 1.1)):
            q = np.hypot((c.x - fx) / 0.0085, (c.y - fy) / 0.0110) / s
            c.stain(smooth(1.15, 0.5, q + c.n2 * 0.15) * (0.45 + 0.12 * np.sin(q * 34 + c.n1 * 3 + (c.x - fx) * 500)) * smooth(-0.5, 0.2, c.n2) * 0.8, (0.56, 0.42, 0.28))
        c.stain(smooth(0.0035, 0.0, np.minimum(np.minimum(c.x, w - c.x), np.minimum(c.y, h - c.y)) + c.n2 * 0.0015) * 0.7, (0.50, 0.36, 0.23))
        filth(c, 0.15)
        c.dust(0.1)

    def back(c):
        c.base(rgb(0.055, 0.050, 0.046), 0.75)
        c.layer(smooth(0.1, 0.5, c.n1 + c.n2 * 0.5) * 0.6, rgb(0.13, 0.11, 0.085), 0.9)
        c.layer(c.lines(K.greek(c, 0.014, 0.060, 0.020, 2, 0.004, 0.0022, 4), 0.0004) * 0.5, rgb(0.22, 0.20, 0.17))
        c.dust(0.2)
    paper("polaroid", w, h, bend, ragged(w, h, 25), front, back, 14, 12, 0.0007, 1.9, seed=24)


# ---------------------------------------------------------------- the player's own pack

def make_pack():
    """An old canvas rucksack, dropped: it has slumped to one side, its flap half over, its straps where they fell."""
    m = piece("pack", "solid", cloth, 65)
    w, d, h = 0.300, 0.165, 0.385
    line, ln, us = K.rounded_rect(w, d, 0.062, 5, 5)
    body = Turned("pack_body", [(-0.050, 0.010), (-0.022, 0.001), (0.000, 0.014), (0.012, 0.050), (0.018, 0.100), (0.016, 0.150), (0.012, 0.200), (0.006, 0.250), (-0.004, 0.300), (-0.018, 0.328), (-0.036, 0.348), (-0.052, 0.354), (-0.060, 0.348)], 0.27, line, ln)

    def slump(q):
        x, y, z = q
        t = y / h
        # Weight has gone to the bottom right; the top has folded towards you.
        x = x * (1 + 0.10 * math.sin(t * 3.0)) + 0.034 * t * t + 0.010 * n1d(y * 2, z, 9, 3)
        z = z + 0.050 * t ** 2.2 + 0.012 * n1d(x, y, 14, 5) + 0.006 * n1d(x, y, 32, 6)
        y = y * (1 - 0.10 * t) + 0.012 * n1d(x, z, 12, 7) * t
        x += 0.007 * n1d(y, z, 26, 8) * (1 if x > 0 else -1)
        return np.array([x, max(y, 0.0008), z])
    m.skin(body.chart, us, [float(v) for v in body.t], slump)
    x, z, nx, nz = line(np.array(us, F))
    # Its mouth, drawn in under the flap.
    mid = slump(np.array([0.0, 0.336, 0.0]))
    top_ring = [slump(np.array([x[i] - nx[i] * 0.060, 0.348, z[i] - nz[i] * 0.060])) for i in range(len(us))]
    hub = m.p(mid, body.chart, 0.5, 0.97)
    ids = [m.p(q, body.chart, us[i], 0.99) for i, q in enumerate(top_ring)]
    for i in range(len(ids) - 1):
        m.face(ids[i], ids[i + 1], hub)
    canvas = rgb(0.118, 0.105, 0.066)

    def cloth_of(c, seed, wear=0.0):
        c.pits = 130.0
        c.base(canvas * (1 + 0.20 * c.n1 + 0.10 * c.n2)[..., None], 0.96)
        thread = np.sin(c.x * TAU / 0.0030) * np.sin(c.y * TAU / 0.0030)
        # Old canvas lies in long soft folds and breaks along a few sharp ones.
        warp_ = c.P + 0.05 * np.stack([noise(c.P, 7, seed), noise(c.P, 6, seed + 1), noise(c.P, 7, seed + 2)], -1)
        soft = fbm(warp_, (5, 15, 5), 3, seed + 3)
        sharp = np.exp(-((noise(warp_, (8, 19, 8), seed + 4) / 0.055) ** 2)) * smooth(-0.1, 0.4, noise(c.P, 9, seed + 6))
        c.h += thread * 0.00010 + soft * 0.0075 + sharp * 0.0011 + c.n2 * 0.0006
        c.layer(sharp * 0.34 + smooth(0.25, 0.8, soft + wear) * 0.20, canvas * 1.6, 0.97)
        c.stain(smooth(0.1, -0.6, soft) * 0.35, (0.6, 0.55, 0.47))
        c.stain(smooth(0.10, 0.0, c.P[..., 1] + 0.05 * c.n1) * 0.75, (0.42, 0.33, 0.24))
        c.layer(smooth(0.15, 0.5, fbm(c.P, 9, 3, seed + 9)) * 0.30, rgb(0.060, 0.050, 0.034), 0.98)
        filth(c, 0.12)

    def seam(c, xs=(), ys=()):
        for x_ in xs:
            d_ = np.abs(c.dx(x_))
            c.h += np.exp(-((d_ / 0.0035) ** 2)) * 0.0018
            c.layer((np.abs(d_ - 0.006) < 0.0011) * (((c.y / 0.007) % 1.0) < 0.6), canvas * 0.35, 0.95)
        for y_ in ys:
            d_ = np.abs(c.y - y_)
            c.h += np.exp(-((d_ / 0.0035) ** 2)) * 0.0018
            c.layer((np.abs(d_ - 0.006) < 0.0011) * (((c.x / 0.007) % 1.0) < 0.6), canvas * 0.35, 0.95)

    def paint_body(c):
        cloth_of(c, 3)
        seam(c, (c.wm * 0.07, c.wm * 0.93, c.wm * 0.43, c.wm * 0.57), (c.hm * 0.16,))
        c.stain(smooth(0.80, 0.95, c.v) * 0.7, (0.35, 0.3, 0.25))
    cloth.add(body.chart, paint_body)

    flap = Chart("pack_flap", 0.330, 0.300, lambda u, v: np.stack([(u - 0.5) * 0.33, np.zeros_like(u) + 0.36, (0.5 - v) * 0.30], -1), 0.31)

    def over(u, v):
        """From the back seam (v 1) over the top and down the front (v 0)."""
        s = (1 - v) * 0.330
        a = min(s / 0.150, 1.0)
        round_ = math.sin(a * math.pi / 2)
        z_ = -0.070 + 0.150 * a ** 1.15 + 0.010 * max(s - 0.15, 0) / 0.15
        y_ = 0.352 + 0.024 * math.sin(a * math.pi) - max(s - 0.105, 0) * 0.80 * round_
        x_ = (u - 0.5) * (0.300 + 0.030 * a)
        side = (abs(u - 0.5) * 2) ** 5
        q = np.array([x_ * (1 - 0.05 * side), y_ - 0.050 * side, z_ + 0.016 * (1 - side) * a])
        q = slump(q)
        q[2] += 0.006 + 0.022 * max(0.35 - v, 0) / 0.35 * float(smooth(0.5, 1.0, u)) + 0.006 * n1d(u * 0.33, v * 0.3, 15, 21)
        q[1] += 0.005 * n1d(u * 0.33, v * 0.3, 22, 23)
        return q
    m.sheet(flap, 16, 14, lambda u, v: min(u, 1 - u, 1.0) * 0.3 + 0.002 if v > 0.02 else 0.004, over, 0.0022, seed=5, jitter=0.12)

    def paint_flap(c):
        cloth_of(c, 13, 0.12)
        for x_ in (0.010, c.wm - 0.010):
            seam(c, (x_,))
        seam(c, (), (0.010,))
        c.dust(0.32)
    cloth.add(flap, paint_flap)

    leather = Chart("pack_leather", 0.024, 0.200, lambda u, v: np.stack([(u - 0.5) * 0.024, np.zeros_like(u) + 0.1, v * 0.2], -1), 0.8)

    def paint_leather(c):
        c.base(rgb(0.046, 0.026, 0.015) * (1 + 0.3 * c.n1[..., None]), 0.62)
        crack = ridged(c.P, 260, 2, 5)
        c.layer(smooth(0.6, 0.95, crack) * 0.8, rgb(0.150, 0.095, 0.055), 0.9, 0, -0.0002)
        c.stain(smooth(0.0030, 0.0, np.minimum(c.x, c.wm - c.x)) * 0.6, (0.4, 0.35, 0.3))
        c.layer((np.abs(np.minimum(c.x, c.wm - c.x) - 0.0032) < 0.0004) * (((c.y / 0.0035) % 1.0) < 0.6), rgb(0.16, 0.13, 0.08), 0.9)
        for y_ in np.arange(0.110, 0.19, 0.016):
            c.layer(smooth(0.0022, 0.0016, np.hypot(c.x - 0.012, c.y - y_)), rgb(0.008, 0.006, 0.004), 0.95, 0, -0.0006)
        filth(c, 0.3)
        c.dust(0.2)
    leather.occlude = False
    cloth.add(leather, paint_leather)

    def strap(points, wide=0.022, thick=0.0026, ups=None):
        """A strap through points, flat side to `ups` (which way is out, one per point)."""
        pts = np.array(points, float)
        t_ = np.linspace(0, 1, len(pts))
        n_ = max(len(pts) * 3, 10)
        fine = np.stack([np.interp(np.linspace(0, 1, n_), t_, blur_line(pts[:, k])) for k in range(3)], 1)
        up_ = np.array([np.interp(np.linspace(0, 1, n_), t_, np.array(ups, float)[:, k]) for k in range(3)]).T
        tan = np.gradient(fine, axis=0)
        tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9
        side = np.cross(up_, tan)
        side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
        out_ = np.cross(tan, side)
        rows = []
        for i in range(n_):
            v_ = i / (n_ - 1)
            row = [m.p(fine[i] + side[i] * wide * a + out_[i] * thick * b, leather, u_, v_) for a, b, u_ in ((-0.5, 1, 1), (0.5, 1, 0), (0.5, 0, 0.05), (-0.5, 0, 0.95), (-0.5, 1, 1))]
            rows.append(row)
        m.rows(rows, flip=True)

    def blur_line(a):
        b = np.pad(a, 1, mode="edge")
        return 0.2 * b[:-2] + 0.6 * a + 0.2 * b[2:]
    iron = Chart("pack_buckle", 0.030, 0.034, lambda u, v: np.stack([(u - 0.5) * 0.03, np.zeros_like(u) + 0.15, v * 0.034], -1), 0.8)
    iron.occlude = False

    def paint_buckle(c):
        c.base(STEEL * 0.7, 0.5, 0.5)
        c.rust(0.46, 5, 1.2, 0.0003)
    cloth.add(iron, paint_buckle)
    for sx, loose in ((-0.078, False), (0.076, True)):
        u_ = 0.5 + sx / 0.33
        pts, ups = [], []
        for v_ in (0.62, 0.53, 0.44, 0.35, 0.26, 0.17, 0.08):
            q = over(u_, v_)
            e = 0.01
            n_ = np.cross(over(u_ + e, v_) - q, over(u_, v_ + e) - q)
            n_ /= np.linalg.norm(n_)
            pts.append(q + n_ * 0.0050)
            ups.append(n_)
        end = pts[-1]
        for k in range(1, 5):
            if loose:
                pts.append(end + np.array([0.004 * k, -0.026 * k, 0.012 * k - 0.0022 * k * k]))
            else:
                f = slump(np.array([sx, 0.200 - 0.024 * k, d / 2 + 0.019]))
                pts.append(np.array([f[0], min(end[1] - 0.020 * k, f[1]), f[2] + 0.004]))
            ups.append(np.array([0.05, 0.25, 1.0]) / 1.03)
        strap(pts, ups=ups)
        at = pts[-3] if not loose else slump(np.array([sx, 0.150, d / 2 + 0.018])) + np.array([0, 0, 0.004])
        for a, b in (((-0.016, 0.012), (0.016, 0.012)), ((-0.016, -0.012), (0.016, -0.012)), ((-0.016, 0.012), (-0.016, -0.012)), ((0.016, 0.012), (0.016, -0.012)), ((0.0, -0.012), (0.001, 0.014))):
            m.tube(iron, [at + np.array([p_[0], p_[1], 0.0045]) for p_ in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b)], 0.0017, 5)
    # A pocket on the front, buttoned.
    pocket = Chart("pack_pocket", 0.170, 0.130, lambda u, v: np.stack([(u - 0.5) * 0.17, 0.035 + v * 0.13, np.zeros_like(u) + 0.1], -1), 0.28)

    def pocket_at(u, v):
        q = slump(np.array([(u - 0.5) * 0.165, 0.038 + v * 0.122, d / 2 + 0.017]))
        bulge = (1 - (abs(u - 0.5) * 2) ** 4) * (1 - (abs(v - 0.45) * 1.8) ** 4 if v < 0.98 else 0.4)
        return q + np.array([0, 0, 0.002 + 0.022 * max(bulge, 0)])
    m.sheet(pocket, 9, 7, lambda u, v: 1.0, pocket_at, 0.002, jitter=0.0)

    def paint_pocket(c):
        cloth_of(c, 23, 0.1)
        seam(c, (0.007, c.wm - 0.007), (0.007, c.hm * 0.70))
        c.stain(smooth(0.004, 0.0, np.abs(c.y - c.hm * 0.68)) * 0.8, (0.25, 0.2, 0.16))
    cloth.add(pocket, paint_pocket)
    # The two it was carried by, lying where they fell.
    for sgn in (-1, 1):
        base = slump(np.array([sgn * 0.045, 0.300, -d / 2 - 0.006]))
        pts = [base, base + np.array([sgn * 0.030, -0.040, -0.050]), base + np.array([sgn * 0.085, -0.150, -0.075]), np.array([sgn * 0.170, 0.050, -0.120]), np.array([sgn * 0.205, 0.006, -0.050]), np.array([sgn * 0.200, 0.004, 0.030]), np.array([sgn * 0.168, 0.010, 0.040]), np.array([sgn * 0.140, 0.020, 0.000])]
        ups = [np.array([0, 0.3, -1.0]), np.array([0, 0.5, -0.9]), np.array([sgn * 0.6, 0.3, -0.7]), np.array([sgn * 0.7, 0.6, -0.4]), np.array([sgn * 0.2, 1.0, 0]), np.array([0, 1.0, 0.1]), np.array([0, 1.0, 0.1]), np.array([0, 1.0, 0])]
        strap(pts, 0.030, 0.003, ups)


# ---------------------------------------------------------------- all together

def finish():
    t0 = time.time()
    only = [o for o in A.only.split(",") if o]
    for page in (wares, metal, cloth):
        if not page.charts:
            continue
        page.pack()
        trees = {}
        for item in {p[0] for p in pieces if p[2] is page}:
            tree = K.tree_of([p[3] for p in pieces if p[0] == item and p[1] == "solid"])
            for _i, kind, _pg, m in [p for p in pieces if p[0] == item]:
                for c, _u, _v in m.uv:
                    if kind == "solid":
                        trees[c.name] = tree
        cache = os.path.join(A.cache, "items_%s.npz" % page.name) if A.cache else None
        diff, nor, arm = page.render(only, trees, cache)
        K.save(K.to_srgb(diff), os.path.join(OUT, "items_%s_diff.jpg" % page.name))
        K.save(nor, os.path.join(OUT, "items_%s_nor.jpg" % page.name), 95)
        K.save(arm, os.path.join(OUT, "items_%s_arm.jpg" % page.name))
        print("painted %s in %.0f s" % (page.name, time.time() - t0))
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    mats = {}
    total = {}
    for item, kind, page, m in pieces:
        key = "%s_%s" % (page.name, kind)
        if key not in mats:
            mats[key] = bpy.data.materials.new(key)
        m.to_blender(mats[key], lambda q, page=page: page.uv(*q))
        total.setdefault(item, []).append("%s %d" % (kind, m.tris()))
    for item in total:
        print("tris", item, ", ".join(total[item]))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "items.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True,
                              export_tangents=False, export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_active_vertex_color_when_no_material=True, export_animations=False)


if __name__ == "__main__":
    make_bottle()
    make_jar()
    make_antiseptic()
    make_water()
    make_antibiotics()
    make_first_aid()
    make_lamp_oil()
    make_battery()
    make_keys()
    make_bandage()
    make_rope()
    make_reception()
    make_kitchen_note()
    make_polaroid()
    make_pack()
    finish()
