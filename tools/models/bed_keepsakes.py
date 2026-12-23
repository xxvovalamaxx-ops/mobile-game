"""What the family left in the bedroom, one thing at a time (assets/models/own/bedroom/keepsakes.glb).

  blender -b --factory-startup -P tools/models/bed_keepsakes.py -- [--look DIR]

Toys, shoes, the music box and its key, a jewellery box turned out in a hurry, a lamp, a
photograph, a doll's house in the carton it was going to travel in. Each stands on its own
origin (the middle of its foot), looks along +z, and is at true size. All share one 1k set.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bed_kit import OUT, fbm, mix, save, srgb, step      # noqa: E402
from bed_forms import (DUST, Shape, V, bake, baked_look, cloth, look, material, pick, reset, settle, stained, tin, unwrap,      # noqa: E402
                      varnished, wob)

ap = argparse.ArgumentParser()
ap.add_argument("--look", default="")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


# ---------------------------------------------------------------- matter

def plush(color, bald, seed=0.0, dust=0.6):
    """Mohair: loved bare on the nose, the belly and the ends of the arms."""
    def recipe(g):
        curl = g.noise(330, 4, 0.75, offset=seed)
        tuft = g.wide(g.noise(70, 4, 0.6, offset=seed + 2))
        col = g.shade(g.mix(tuft * 0.55, color, tuple(c * 0.5 for c in color)), 0.72 + curl * 0.56)
        worn = g.step(g.edge(0.02) * 0.8 + g.wide(g.noise(16, 4, offset=seed + 5)) * 0.75, 0.72, 0.95)
        col = stained(g, g.mix(worn, col, bald), 0.5, 11.0, seed)
        col = g.shade(col, 1.0 - g.crease(0.02) * 0.55)
        r = settle(g, col, 1.0, dust, 0.0, seed)
        r['height'] = r['height'] + curl * 0.0011 * (1.0 - worn * 0.7)
        return r
    return recipe


def plain(color, rough=0.6, dust=0.6, seed=0.0, grain=30.0, dirt=0.4, metal=0.0, bump=0.0002):
    def recipe(g):
        n = g.wide(g.noise(grain, 5, 0.6, offset=seed))
        col = g.shade(g.mix(n * dirt, color, tuple(c * 0.45 for c in color)), 1.0 - g.crease(0.012) * 0.6)
        r = settle(g, stained(g, col, dirt * 0.8, 13.0, seed), rough + n * 0.12, dust, n * bump, seed)
        r['metal'] = metal
        return r
    return recipe


def leather(color, seed=0.0):
    """Best shoes: patent once, cracked where the toes bent."""
    def recipe(g):
        n = g.wide(g.noise(40, 5, 0.65, offset=seed))
        crack = g.step(g.cells(190, 'DISTANCE_TO_EDGE', seed, 0.002), 0.09, 0.0) * g.step(g.noise(22, 4, offset=seed + 1), 0.40, 0.62)
        col = g.mix(n * 0.45, color, tuple(c * 0.55 for c in color))
        col = g.mix(crack * 0.8, col, (0.115, 0.075, 0.045))
        rub = g.step(g.edge(0.006) + n * 0.3, 0.45, 0.8)
        col = g.mix(rub * 0.7, col, (0.22, 0.165, 0.11))
        return settle(g, g.shade(col, 1.0 - g.crease(0.01) * 0.6), 0.42 + crack * 0.4 + rub * 0.3, 0.62, crack * -0.0003, seed)
    return recipe


def carton(seed=0.0):
    def recipe(g):
        n = g.wide(g.noise(9, 5, 0.6, offset=seed))
        rib = g.sin(g.x * 1050.0)
        col = g.mix(n * 0.6, (0.205, 0.138, 0.080), (0.125, 0.080, 0.044))
        col = g.shade(stained(g, col, 0.9, 5.0, seed), 0.97 + rib * 0.03)
        soft = g.step(g.edge(0.008), 0.4, 0.8)
        col = g.mix(soft * 0.5, col, (0.36, 0.28, 0.19))
        return settle(g, g.shade(col, 1.0 - g.crease(0.05) * 0.45), 0.95, 0.7, rib * 0.00008 + n * 0.0003, seed)
    return recipe


def pictured(img, u, v, frame, rough=0.35, dust=0.45):
    """A printed or painted picture; `u`, `v` turn a place on the object into 0..1."""
    def recipe(g):
        t = g.image(img, u(g), v(g))
        return settle(g, t, rough, dust, 0.0, 3.0)
    return recipe


# ---------------------------------------------------------------- pictures drawn here

def family_photo():
    """Four people on a doorstep, sixty years in the sun: the paper has kept their shapes and let go of their faces."""
    h, w = 320, 240
    v, u = np.meshgrid((np.arange(h) + 0.5) / h, (np.arange(w) + 0.5) / w, indexing="ij")      # rows from the bottom
    grain = fbm(u, v, 0.006, 0.006, 3, 5, 0.7)
    lum = 0.42 + 0.10 * v + 0.06 * (fbm(u, v, 0.2, 0.2, 4, 6) - 0.5)
    door = (np.abs(u - 0.5) < 0.21) & (v > 0.16) & (v < 0.92)
    lum = np.where(door, 0.17 + 0.05 * v, lum)
    lum = np.where((np.abs(np.abs(u - 0.5) - 0.225) < 0.018) & (v < 0.94), 0.55, lum)
    lum = np.where(v < 0.16, 0.34 + 0.05 * np.sin(u * 9), lum)
    for x, tall, wide, tone, head in ((0.34, 0.74, 0.105, 0.10, 0.052), (0.60, 0.66, 0.098, 0.36, 0.047), (0.77, 0.45, 0.066, 0.24, 0.041), (0.475, 0.335, 0.055, 0.50, 0.037)):
        neck = tall - head * 2.0
        body = (v > 0.07) & (v < neck) & (np.abs(u - x) < wide * (1.0 - 0.45 * np.clip((v - neck + 0.10) / 0.10, 0, 1) ** 2) * (0.80 + 0.35 * np.exp(-((v - neck * 0.35) / 0.16) ** 2)))
        lum = np.where(body, tone + 0.05 * (grain - 0.5) + 0.05 * np.sin((u - x) * 90), lum)
        dist = np.hypot((u - x) / head, (v - neck - head * 0.85) / (head * 1.32))
        lum = lum * (1 - step(dist, 1.12, 0.95)) + step(dist, 1.12, 0.95) * 0.53
        hair = step(dist, 1.28, 1.1) * step(v - neck - head * 0.85, head * 0.35, head * 0.7)
        lum = lum * (1 - hair) + hair * (tone * 0.5 + 0.08)
    bleach = step(fbm(u, v, 0.35, 0.4, 4, 9) + 0.25 * v, 0.45, 0.85)
    lum = lum * (1 - 0.62 * bleach) + 0.60 * 0.62 * bleach
    fox = step(fbm(u, v, 0.03, 0.03, 4, 11), 0.70, 0.78)
    col = np.dstack([lum * 1.06, lum * 0.93, lum * 0.70]) * (0.92 + 0.16 * grain[..., None])
    col = mix(col, (0.20, 0.12, 0.055), fox * 0.6)
    edge = np.minimum(np.minimum(u, 1 - u) * w / h, np.minimum(v, 1 - v))
    col = np.where((edge < 0.035)[..., None], np.array((0.50, 0.45, 0.35)), col)
    return keep("photo", col)


def landscape():
    """The picture everybody's grandmother had: a pond, a wood, evening."""
    h, w = 288, 384
    v, u = np.meshgrid((np.arange(h) + 0.5) / h, (np.arange(w) + 0.5) / w, indexing="ij")
    dab = fbm(u, v, 0.02, 0.012, 3, 21)
    col = mix((0.34, 0.27, 0.15), (0.17, 0.20, 0.20), np.clip((v - 0.5) * 2 + (dab - 0.5) * 0.5, 0, 1))
    far = 0.52 + 0.05 * fbm(u, v * 0, 0.12, 1, 4, 22)
    col = np.where((v < far)[..., None], np.array((0.075, 0.085, 0.060)) * (0.7 + 0.7 * dab[..., None]), col)
    shore = 0.36 + 0.06 * fbm(u, v * 0, 0.3, 1, 4, 23)
    pond = v < shore
    mirror = mix((0.21, 0.175, 0.10), (0.060, 0.070, 0.052), np.clip(1.4 - np.abs(v - shore) * 7 + (fbm(u, v, 0.15, 0.008, 3, 24) - 0.5) * 1.6, 0, 1))
    col = np.where(pond[..., None], mirror, col)
    bank = v < 0.05 + 0.24 * np.clip(1 - u * 1.5, 0, 1) + 0.05 * fbm(u, v * 0, 0.08, 1, 4, 25)
    col = np.where(bank[..., None], np.array((0.085, 0.075, 0.035)) * (0.5 + 1.0 * dab[..., None]), col)
    for x, top, r in ((0.14, 0.86, 0.13), (0.27, 0.74, 0.09), (0.88, 0.80, 0.12)):
        trunk = (np.abs(u - x - 0.01 * np.sin(v * 9)) < 0.009) & (v < top) & (v > 0.18)
        col = np.where(trunk[..., None], np.array((0.040, 0.028, 0.017)), col)
        crown = np.hypot((u - x) / r, (v - top + r * 0.9) / (r * 1.25)) + (fbm(u, v, 0.035, 0.03, 4, 26) - 0.5) * 1.3
        col = mix(col, np.array((0.070, 0.066, 0.026)) * (0.5 + 1.1 * dab[..., None]), step(crown, 1.0, 0.86))
    return keep("scene", col * 1.15)


def drawing():
    """Wax crayon: a house, a big sun, four people holding hands, the smallest with something in the other hand."""
    h, w = 256, 320
    v, u = np.meshgrid((np.arange(h) + 0.5) / h * 0.8, (np.arange(w) + 0.5) / w, indexing="ij")
    col = np.zeros((h, w, 3)) + np.array((0.48, 0.435, 0.33))
    tooth = step(fbm(u, v, 0.004, 0.004, 2, 31, 0.8), 0.36, 0.55)
    r = np.random.default_rng(6)

    def line(p, c, wide=0.0065):
        nonlocal col
        for a, b in zip(p, p[1:]):
            a, b = np.array(a) + r.normal(0, 0.004, 2), np.array(b) + r.normal(0, 0.004, 2)
            d = b - a
            t = np.clip(((u - a[0]) * d[0] + (v - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
            col = mix(col, c, step(np.hypot(u - a[0] - t * d[0], v - a[1] - t * d[1]), wide, wide * 0.5) * tooth * 0.9)
    red, blue, green, yellow, black = (0.32, 0.05, 0.035), (0.045, 0.07, 0.20), (0.05, 0.14, 0.05), (0.46, 0.33, 0.04), (0.04, 0.035, 0.03)
    line([(0.10, 0.20), (0.10, 0.47), (0.42, 0.47), (0.42, 0.20), (0.10, 0.20)], red)
    line([(0.07, 0.47), (0.26, 0.68), (0.45, 0.47)], red)
    line([(0.23, 0.20), (0.23, 0.33), (0.30, 0.33), (0.30, 0.20)], blue)
    for a in np.linspace(0, math.tau, 12):
        line([(0.83 + 0.075 * math.cos(a), 0.65 + 0.075 * math.sin(a)), (0.83 + 0.13 * math.cos(a), 0.65 + 0.13 * math.sin(a))], yellow)
        line([(0.83 + 0.07 * math.cos(a), 0.65 + 0.07 * math.sin(a)), (0.83 + 0.07 * math.cos(a + 0.55), 0.65 + 0.07 * math.sin(a + 0.55))], yellow, 0.012)
    for q in np.linspace(0.03, 0.97, 30):
        line([(q, 0.13), (q + r.uniform(-0.01, 0.01), 0.20)], green)
    for x, t, c in ((0.52, 0.27, blue), (0.62, 0.24, red), (0.71, 0.18, green), (0.785, 0.13, black)):
        line([(x, 0.18), (x, 0.18 + t * 0.7)], c, 0.010)
        line([(x + 0.026 * math.cos(a), 0.18 + t * 0.85 + 0.026 * math.sin(a)) for a in np.linspace(0, math.tau, 9)], c)
        line([(x, 0.18), (x - 0.02, 0.14)], c)
        line([(x, 0.18), (x + 0.02, 0.14)], c)
        line([(x - 0.045, 0.18 + t * 0.35), (x, 0.18 + t * 0.55), (x + 0.045, 0.18 + t * 0.32)], c)
    line([(0.84, 0.20), (0.855, 0.235), (0.87, 0.20), (0.84, 0.20)], (0.16, 0.08, 0.03), 0.013)
    folds = np.minimum(np.abs(u - 0.5), np.abs(v - 0.4))
    col = mix(col, col * 0.6, step(folds, 0.008, 0.001))
    return keep("drawing", col)


def keep(name, col):
    """Into the blend only: it ends up in the shared atlas."""
    h, w = col.shape[:2]
    img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = srgb(col)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


# ---------------------------------------------------------------- shapes

class Thing(Shape):
    def blob(self, c, r, mat, spin=None, n=18, m=12, seed=0.0, lump=0.05, sag=0.0):
        """A stuffed shape: an ellipsoid that is not quite one."""
        first = len(self.bm.verts)
        rings = []
        for i in range(m + 1):
            a = math.pi * i / m
            ring = []
            for k in range(n):
                b = math.tau * k / n
                d = np.array([math.sin(a) * math.cos(b), -math.cos(a), math.sin(a) * math.sin(b)])
                q = 1 + lump * wob(*d, 1.7, seed) - sag * max(0.0, -d[1]) * 0.3
                q = max(q, 0.02)
                rad = np.array(r) * q if 0 < i < m else np.array(r) * q * np.array([0.02, 1, 0.02])
                p = d * rad if 0 < i < m else np.array([d[0] + math.cos(b) * 0.05, d[1], d[2] + math.sin(b) * 0.05]) * np.array(r)
                ring.append(V(*(np.array(c) + p)))
            rings.append(ring)
        self.loft(rings, mat)
        if spin:
            self.turned(c, spin[0], spin[1], first)
        return first


def dog():
    """The bear of this family is not here. This is the dog that sat beside it."""
    s = Thing("toy_dog", ["bear", "pale", "button"])
    s.blob((0, 0.070, 0), (0.058, 0.070, 0.050), "bear", seed=1, sag=0.3)
    s.blob((0.004, 0.160, 0.008), (0.048, 0.045, 0.044), "bear", ((0, 0, 1), 0.16), seed=2)
    s.blob((0.006, 0.148, 0.054), (0.020, 0.016, 0.028), "pale", n=16, m=9, seed=3)
    for k in (-1, 1):
        s.tube([(0.004 + k * 0.026, 0.196 + k * 0.004, -0.002), (0.004 + k * 0.050, 0.194 + k * 0.004, 0.002), (0.004 + k * 0.064, 0.168, 0.008), (0.004 + k * 0.062, 0.138, 0.014)], [0.010, 0.017, 0.020, 0.012], "bear", 12, 0.42, (0, 0, 1))
        s.blob((k * 0.058, 0.092, 0.020), (0.020, 0.043, 0.021), "bear", ((0.4, 0, 1), k * 0.75), 10, 7, 6 + k)
        s.blob((k * 0.040, 0.026, 0.062), (0.024, 0.025, 0.052), "bear", ((0, 1, 0), k * 0.28), 10, 7, 8 + k)
        s.blob((k * 0.054, 0.028, 0.110), (0.021, 0.023, 0.008), "pale", ((0, 1, 0), k * 0.28), 10, 5, 9 + k)
    s.blob((-0.012, 0.172, 0.047), (0.0055, 0.0055, 0.004), "button", n=8, m=5, lump=0)
    s.tube([(0.022, 0.171, 0.049), (0.024, 0.160, 0.058), (0.022, 0.153, 0.062)], 0.0007, "button", 4)      # the other eye hangs by a thread
    s.blob((0.021, 0.150, 0.063), (0.0055, 0.0055, 0.004), "button", n=8, m=5, lump=0)
    s.blob((0.006, 0.156, 0.081), (0.0085, 0.006, 0.005), "button", n=10, m=6, lump=0)
    return s


def rabbit():
    s = Thing("toy_rabbit", ["rabbit", "pale", "button"])
    s.blob((0, 0.060, 0), (0.046, 0.061, 0.042), "rabbit", seed=11, sag=0.3)
    s.blob((-0.004, 0.138, 0.010), (0.036, 0.037, 0.038), "rabbit", ((0, 0, 1), -0.12), seed=12)
    s.blob((-0.004, 0.128, 0.042), (0.017, 0.012, 0.012), "pale", n=10, m=6, seed=13)
    s.blob((-0.026, 0.205, -0.004), (0.012, 0.050, 0.007), "rabbit", ((0, 0, 1), 0.18), 10, 8, 14)
    # One ear has lost its wire.
    s.tube([(0.014, 0.168, 0.0), (0.024, 0.205, 0.0), (0.041, 0.214, 0.010), (0.054, 0.188, 0.020), (0.055, 0.160, 0.024)], [0.008, 0.012, 0.013, 0.012, 0.006], "rabbit", 10, 0.55, (0, 0, 1))
    for k in (-1, 1):
        s.blob((k * 0.044, 0.076, 0.018), (0.014, 0.036, 0.015), "rabbit", ((0.5, 0, 1), k * 0.6), 9, 7, 15 + k)
        s.blob((k * 0.030, 0.018, 0.052), (0.018, 0.018, 0.046), "rabbit", ((0, 1, 0), k * 0.2), 9, 7, 17 + k)
        s.blob((-0.004 + k * 0.015, 0.147, 0.044), (0.0042, 0.0042, 0.003), "button", n=8, m=5, lump=0)
    return s


def elephant():
    s = Thing("toy_elephant", ["felt", "pale", "button"])
    s.blob((0, 0.064, -0.006), (0.050, 0.042, 0.062), "felt", seed=21)
    s.blob((0, 0.094, 0.058), (0.036, 0.036, 0.034), "felt", seed=22)
    s.tube([(0, 0.090, 0.086), (0.002, 0.066, 0.102), (0.006, 0.040, 0.104), (0.012, 0.022, 0.112), (0.018, 0.016, 0.124)], [0.016, 0.0125, 0.0105, 0.009, 0.007], "felt", 10)
    for k in (-1, 1):
        s.blob((k * 0.047, 0.092, 0.044), (0.030, 0.035, 0.005), "felt", ((0, 1, 0), k * -0.75), 12, 7, 23 + k)
        s.blob((k * 0.018, 0.103, 0.088), (0.0038, 0.0038, 0.003), "button", n=8, m=5, lump=0)
        for z in (-0.042, 0.030):
            s.tube([(k * 0.028, 0.055, z), (k * 0.030, 0.0, z)], [0.021, 0.018], "felt", 10)
    s.tube([(0, 0.080, -0.066), (0.004, 0.060, -0.074), (0.002, 0.044, -0.072)], [0.004, 0.003, 0.004], "felt", 6)
    s.sheet(lambda u, v: ((u - 0.5) * 0.112, 0.1085 - 1.05 * abs(u - 0.5) ** 2.1 * 0.24, 0.022 - v * 0.060), 10, 5, "ribbon" if "ribbon" in s.mats else "pale", 0.0016)
    return s


def doll():
    """A rag doll, washed until her face went."""
    s = Thing("toy_doll", ["linen", "frock", "hair"])
    s.blob((0, 0.188, 0.004), (0.035, 0.039, 0.031), "linen", ((0, 0, 1), -0.22), seed=31)
    s.blob((0.002, 0.198, -0.006), (0.039, 0.037, 0.030), "hair", ((0, 0, 1), -0.22), seed=32, lump=0.12)
    for k in (-1, 1):
        s.tube([(k * 0.034, 0.196, -0.004), (k * 0.050, 0.170, 0.002), (k * 0.046, 0.140, 0.010)], [0.012, 0.012, 0.007], "hair", 8)
        s.tube([(k * 0.030, 0.140, 0.004), (k * 0.052, 0.112, 0.014), (k * 0.056, 0.078, 0.034)], [0.013, 0.012, 0.011], "frock", 9)
        s.blob((k * 0.057, 0.069, 0.039), (0.011, 0.013, 0.011), "linen", n=9, m=6, seed=33 + k)
        s.tube([(k * 0.022, 0.030, 0.030), (k * 0.026, 0.018, 0.075), (k * 0.030, 0.013, 0.112)], [0.015, 0.013, 0.011], "linen", 9)
        s.blob((k * 0.031, 0.019, 0.122), (0.013, 0.020, 0.011), "hair", n=9, m=6, seed=35 + k)
    rings = []
    for y, r, w in ((0.155, 0.018, 0.0), (0.146, 0.029, 0.0), (0.105, 0.031, 0.05), (0.070, 0.045, 0.10), (0.030, 0.066, 0.16), (0.004, 0.075, 0.20)):
        rings.append([V(math.cos(a) * r * (1 + w * math.sin(a * 7)), y, 0.006 + math.sin(a) * r * 0.92 * (1 + w * math.sin(a * 7)) + (0.02 if y < 0.05 else 0)) for a in np.linspace(0, math.tau, 24, endpoint=False)])
    s.loft(rings, "frock")
    return s


def shoe(side):
    """A child's strap shoe, 16.5 cm: size 26. `side` -1 left, +1 right."""
    s = Thing("shoe_l" if side < 0 else "shoe_r", ["patent", "sole", "lining", "brass"])
    long, n = 0.165, 22

    def outline(k, grow=1.0):
        t = k / n * math.tau
        z = math.cos(t) * long / 2
        f = (z / long + 0.5)
        half = 0.0235 + 0.0085 * math.sin(math.pi * min(1, f * 1.05)) + 0.004 * f
        x = math.sin(t) * half * (abs(math.sin(t)) ** -0.25 if abs(math.sin(t)) > 0.05 else 1)
        return (x + side * -0.006 * math.sin(math.pi * f) * grow, z)
    base = [outline(k) for k in range(n)]
    s.loft([[V(x * 1.03, 0.0, z * 1.02) for x, z in base], [V(x * 1.05, 0.004, z * 1.025) for x, z in base], [V(x * 1.04, 0.009, z * 1.02) for x, z in base]], "sole")
    s.box((-0.021, 0.0, -0.082), (0.021, 0.013, -0.040), "sole", 0.002)

    def upper(h_mul, shrink):
        out = []
        for x, z in base:
            f = z / long + 0.5
            h = 0.045 - 0.012 * f if f < 0.62 else 0.038 - 0.028 * ((f - 0.62) / 0.38) ** 1.4 + 0.006
            out.append(V(x * shrink, 0.009 + h * h_mul, z * (1 - (1 - shrink) * 0.6)))
        return out
    s.loft([upper(0.0, 1.03), upper(0.4, 1.02), upper(0.75, 0.93), upper(1.0, 0.80)], "patent", False, False)
    # The toe is closed; the rest is open, and dark inside.
    s.sheet(lambda u, v: ((u * 2 - 1) * (0.0245 - 0.0185 * v ** 2.2) + side * -0.003, 0.009 + 0.0370 - 0.020 * v ** 1.6 + 0.007 * (1 - (u * 2 - 1) ** 2) * (1 - v), 0.016 + 0.057 * v), 8, 7, "patent", 0.0015)
    s.loft([upper(0.98, 0.77), upper(0.15, 0.90)], "lining", False, True)
    s.tube([(-0.027, 0.041, -0.010), (-0.020, 0.052, -0.004), (0.0, 0.057, 0.000), (0.020, 0.052, -0.004), (0.027, 0.040, -0.010)], 0.0055, "patent", 6, 0.25, (0, 0, 1))
    s.box((side * 0.0245 - 0.004, 0.040, -0.013), (side * 0.0245 + 0.004, 0.049, -0.0005), "brass", 0.001)
    return s


BOX = (0.158, 0.072, 0.112)


def music_box():
    """Lime wood, inlaid with a wreath; lid back on its stay. The works are under the lid."""
    s = Thing("music_box", ["walnut", "inlay", "velvet", "brass", "steel"])
    w, h, d = BOX
    t = 0.0065
    s.box((-w / 2, 0.004, d / 2 - t), (w / 2, h, d / 2), "walnut", 0.0012)
    s.box((-w / 2, 0.004, -d / 2), (w / 2, h, -d / 2 + t), "walnut", 0.0012)
    for k in (-1, 1):
        s.box((min(k * w / 2, k * (w / 2 - t)), 0.004, -d / 2 + t), (max(k * w / 2, k * (w / 2 - t)), h, d / 2 - t), "walnut", 0.0012)
        for q in (-1, 1):
            s.blob((k * (w / 2 - 0.013), 0.004, q * (d / 2 - 0.013)), (0.008, 0.006, 0.008), "walnut", n=10, m=5, lump=0)
    s.box((-w / 2 + 0.003, 0.004, -d / 2 + 0.003), (w / 2 - 0.003, 0.008, d / 2 - 0.003), "walnut")
    for x0, x1, y0, y1 in ((-w / 2 + 0.009, w / 2 - 0.009, 0.010, 0.0118), (-w / 2 + 0.009, w / 2 - 0.009, h - 0.0098, h - 0.008), (-w / 2 + 0.009, -w / 2 + 0.0108, 0.0118, h - 0.0098), (w / 2 - 0.0108, w / 2 - 0.009, 0.0118, h - 0.0098)):
        s.box((x0, y0, d / 2 - 0.0002), (x1, y1, d / 2 + 0.0005), "inlay")
    # The works: a bedplate, a pinned drum, a comb, a fly; half the box, the rest lined for small things.
    s.box((-w / 2 + t, 0.008, -d / 2 + t), (w / 2 - t, 0.030, d / 2 - t), "velvet", 0.002)
    s.box((-0.062, 0.030, -0.036), (0.030, 0.033, 0.018), "brass", 0.0008)
    first = len(s.bm.verts)
    s.lathe([(0.0, -0.027), (0.0105, -0.027), (0.0110, -0.026), (0.0110, 0.026), (0.0105, 0.027), (0.0, 0.027)], "brass", 20, (0, 0, 0))
    r = np.random.default_rng(2)
    for _ in range(70):
        a, y = r.uniform(0, math.tau), r.uniform(-0.024, 0.024)
        c = (math.cos(a) * 0.0113, y, math.sin(a) * 0.0113)
        s.box((c[0] - 0.0004, y - 0.0004, c[2] - 0.0004), (c[0] + 0.0004, y + 0.0004, c[2] + 0.0004), "steel")
    s.turned((0, 0, 0), (0, 0, 1), math.pi / 2, first)
    for v in list(s.bm.verts)[first:]:
        v.co += V(-0.018, 0.047, -0.014)
    for k in (-1, 1):
        s.box((-0.018 + k * 0.030 - 0.0015, 0.033, -0.020), (-0.018 + k * 0.030 + 0.0015, 0.053, -0.008), "brass", 0.0006)
    s.box((-0.046, 0.0455, 0.004), (0.010, 0.0485, 0.017), "steel", 0.0006)
    for k in range(18):
        x = -0.044 + k * 0.0031
        s.box((x, 0.0468, -0.0035), (x + 0.0022, 0.0478, 0.005), "steel")
    s.box((-0.046, 0.033, 0.006), (0.010, 0.0455, 0.016), "brass", 0.0008)
    s.lathe([(0.0, 0.033), (0.0055, 0.033), (0.0055, 0.050), (0.0030, 0.051), (0.0030, 0.056), (0.0, 0.056)], "brass", 12, (0.046, 0, -0.010))      # where the figure stands
    # The lid, thrown back.
    first = len(s.bm.verts)
    s.box((-w / 2, h, -d / 2), (w / 2, h + 0.011, d / 2), "walnut", 0.0018)
    s.box((-w / 2 + 0.010, h - 0.0008, -d / 2 + 0.010), (w / 2 - 0.010, h + 0.001, d / 2 - 0.010), "velvet")
    for rad, wide in ((0.031, 0.0013), (0.024, 0.0008)):
        ring = [(math.cos(a) * rad * 1.35, h + 0.0112, math.sin(a) * rad) for a in np.linspace(0, math.tau, 33)]
        s.tube(ring, wide, "inlay", 4, 0.3, caps=False)
    for k in range(14):
        a = math.tau * k / 14
        c = (math.cos(a) * 0.0275 * 1.35, h + 0.0113, math.sin(a) * 0.0275)
        s.blob(c, (0.0040, 0.0004, 0.0017), "inlay", ((0, 1, 0), -a + 0.6 * (-1) ** k), 6, 3, lump=0)
    s.turned((0, h, -d / 2), (1, 0, 0), -math.radians(103), first)
    for k in (-1, 1):
        s.tube([(k * 0.045 - 0.008, h + 0.001, -d / 2 - 0.001), (k * 0.045 + 0.008, h + 0.001, -d / 2 - 0.001)], 0.0022, "brass", 8)
    s.tube([(w / 2 - 0.010, h - 0.012, -0.020), (w / 2 - 0.010, h + 0.030, -0.052)], 0.0010, "brass", 5)
    s.tube([(-0.012, 0.030, d / 2 + 0.0008), (0.012, 0.030, d / 2 + 0.0008)], 0.0001, "brass", 4)
    n = len(s.bm.verts)
    s.lathe([(0.0055, 0.0), (0.0082, 0.0004), (0.0082, 0.0014), (0.0050, 0.0018), (0.0048, 0.0004)], "brass", 16, (0, 0, 0))
    s.turned((0, 0, 0), (1, 0, 0), math.pi / 2, n)
    for v in list(s.bm.verts)[n:]:
        v.co += V(0, 0.030, d / 2)
    return s


def turns():
    """What goes round: two children no longer than a thumb joint, holding hands."""
    s = Thing("turns", ["china", "brass", "frock", "hair"])
    s.lathe([(0.0, 0.0), (0.0125, 0.0), (0.0130, 0.0010), (0.0125, 0.0022), (0.0, 0.0024)], "brass", 18)
    for k in (-1, 1):
        x = k * 0.0068
        t = 0.0265 if k < 0 else 0.0215
        s.lathe([(0.0046, 0.0022), (0.0050, 0.004), (0.0026, t * 0.55), (0.0022, t * 0.72), (0.0010, t * 0.78)], "frock" if k > 0 else "hair", 10, (x, 0, 0))
        s.blob((x, t * 0.92, 0.0), (0.0026, 0.0029, 0.0026), "china", n=9, m=6, lump=0)
        s.blob((x, t * 0.96, -0.0006), (0.0028, 0.0026, 0.0026), "hair", n=8, m=5, lump=0.1)
        s.tube([(x + k * 0.002, t * 0.68, 0), (x + k * 0.0062, t * 0.50, 0.001)], 0.0009, "china", 5)
    s.tube([(-0.0050, 0.0265 * 0.68, 0), (0.0002, 0.0128, 0.0015), (0.0050, 0.0215 * 0.68, 0)], 0.0009, "china", 5)
    return s


def key():
    """Turned about its own y: the stem runs into the box, the wings stick out of it."""
    s = Thing("music_box_key", ["brass"])
    s.lathe([(0.0030, -0.004), (0.0030, 0.012), (0.0042, 0.0125), (0.0042, 0.0150), (0.0028, 0.0155), (0.0028, 0.019)], "brass", 12)
    for k in (-1, 1):
        pts = [(math.cos(a) * 0.0082 * k + k * 0.0095, 0.0245 + math.sin(a) * 0.0068, 0) for a in np.linspace(0, math.tau, 15)]
        s.tube(pts, [0.0019] * 15, "brass", 8, 0.8, (0, 0, 1), caps=False)
    s.box((-0.0045, 0.0165, -0.0016), (0.0045, 0.0285, 0.0016), "brass", 0.0006)
    return s


def jewel_box():
    """Turned out on the table: a lid that will not shut again, one tray lifted out, nothing left but beads."""
    s = Thing("jewel_box", ["red", "velvet", "brass", "pearl"])
    w, h, d = 0.215, 0.078, 0.150
    t = 0.006
    for k in (-1, 1):
        s.box((min(k * w / 2, k * (w / 2 - t)), 0, -d / 2), (max(k * w / 2, k * (w / 2 - t)), h, d / 2), "red", 0.0015)
        s.box((-w / 2 + t, 0, min(k * d / 2, k * (d / 2 - t))), (w / 2 - t, h, max(k * d / 2, k * (d / 2 - t))), "red", 0.0015)
        for q in (-1, 1):
            s.box((min(k * w / 2 + k * 0.0008, k * (w / 2 - 0.014)), 0.0, min(q * d / 2 + q * 0.0008, q * (d / 2 - 0.014))), (max(k * w / 2 + k * 0.0008, k * (w / 2 - 0.014)), 0.012, max(q * d / 2 + q * 0.0008, q * (d / 2 - 0.014))), "brass", 0.0008)
    s.box((-w / 2 + t, 0.0, -d / 2 + t), (w / 2 - t, 0.012, d / 2 - t), "velvet")
    for x in (-0.035, 0.035):
        s.box((x - 0.0015, 0.012, -d / 2 + t), (x + 0.0015, h - 0.030, d / 2 - t), "velvet")
    first = len(s.bm.verts)
    s.box((-w / 2, h, -d / 2), (w / 2, h + 0.022, d / 2), "red", 0.004)
    s.box((-w / 2 + 0.008, h - 0.0010, -d / 2 + 0.008), (w / 2 - 0.008, h + 0.004, d / 2 - 0.008), "velvet", 0.002)
    s.turned((0, h, -d / 2), (1, 0, 0), -math.radians(112), first)
    s.box((-0.009, h - 0.018, d / 2 - 0.0005), (0.009, h - 0.002, d / 2 + 0.0015), "brass", 0.0006)
    # The beads run over the front edge, down, and across the table.
    path = [(-0.060, 0.022, 0.010), (-0.045, 0.026, 0.040), (-0.036, 0.060, 0.062), (-0.030, h + 0.005, d / 2 - 0.004), (-0.026, 0.058, d / 2 + 0.008), (-0.022, 0.020, d / 2 + 0.010), (-0.014, 0.004, d / 2 + 0.024),
            (0.020, 0.004, d / 2 + 0.040), (0.062, 0.004, d / 2 + 0.026), (0.086, 0.004, d / 2 + 0.044), (0.060, 0.004, d / 2 + 0.066), (0.018, 0.004, d / 2 + 0.070)]
    pts = np.array(path)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    for q in np.arange(0, seg[-1], 0.0072):
        c = [np.interp(q, seg, pts[:, i]) for i in range(3)]
        s.blob(c, (0.0037, 0.0037, 0.0037), "pearl", n=7, m=5, lump=0)
    return s


def locket():
    """Silver, black in the engraving; its chain in a heap as it fell."""
    s = Thing("silver_locket", ["silver"])
    s.blob((0, 0.0040, 0), (0.0125, 0.0036, 0.0155), "silver", n=20, m=7, lump=0)
    s.tube([(math.cos(a) * 0.0125, 0.0040, math.sin(a) * 0.0155) for a in np.linspace(0, math.tau, 25)], 0.0010, "silver", 5, caps=False)
    s.tube([(math.cos(a) * 0.0030, 0.0040 + 0.0004, -0.0185 + math.sin(a) * 0.0030) for a in np.linspace(0, math.tau, 11)], 0.0007, "silver", 5, caps=False)
    r = np.random.default_rng(4)
    a, p = 0.0, np.array([0.0, -0.022])
    chain = []
    for k in range(120):
        a += r.uniform(-0.45, 0.62)
        if np.hypot(*(p - (0.012, -0.036))) > 0.030:
            a = math.atan2(-0.036 - p[1], 0.012 - p[0]) + r.uniform(-0.5, 0.5)
        p = p + np.array([math.cos(a), math.sin(a)]) * 0.0030
        chain.append((p[0], 0.0010 + 0.0008 * (k % 3 == 0), p[1]))
    s.tube(chain, [0.00085 if k % 2 else 0.0005 for k in range(len(chain))], "silver", 4)
    return s


def folded_drawing():
    """Folded in four and opened a little by the damp."""
    s = Thing("child_drawing", ["drawing", "paper"])
    w, d = 0.105, 0.084
    s.sheet(lambda u, v: ((u - 0.5) * w, 0.0012 + 0.001 * math.sin(u * 4), (0.5 - v) * d), 6, 4, "paper", 0.0008)
    s.sheet(lambda u, v: ((u - 0.5) * w, 0.003 + 0.010 * u ** 2 + 0.002 * math.sin(v * 5), (0.5 - v) * d), 8, 5, "drawing", 0.0008, "paper", "paper")
    return s


def gloves():
    """Knitted, on a string through the sleeves, so as not to lose them."""
    s = Thing("winter_gloves", ["knit", "rib"])
    for k, (x, z, turn) in enumerate(((-0.030, 0.0, 0.25), (0.034, 0.012, -0.5))):
        first = len(s.bm.verts)
        s.blob((0, 0.011, 0.0), (0.033, 0.0115, 0.044), "knit", n=14, m=9, seed=k + 41.0, lump=0.10)
        s.blob((0.036 * (1 if k else -1), 0.010, 0.010), (0.012, 0.009, 0.026), "knit", ((0, 1, 0), (0.55 if k else -0.55)), 10, 7, 43.0 + k)
        rings = [[V(math.cos(a) * r, 0.010 + math.sin(a) * 0.0095, zz) for a in np.linspace(0, math.tau, 14, endpoint=False)] for r, zz in ((0.024, 0.036), (0.023, 0.050), (0.025, 0.070), (0.0255, 0.074))]
        s.loft(rings, "rib")
        s.turned((0, 0, 0), (0, 1, 0), turn, first)
        for v in list(s.bm.verts)[first:]:
            v.co += V(x, 0.006 * k, z)
    s.tube([(-0.040, 0.012, 0.072), (-0.02, 0.003, 0.098), (0.025, 0.003, 0.090), (0.050, 0.004, 0.105), (0.074, 0.014, 0.070)], 0.0016, "rib", 5)
    return s


def torch_battery():
    """A flat 4.5 volt, its two brass tongues bent, one corner weeping."""
    s = Thing("torch_battery", ["wrap", "brass", "salt"])
    s.box((-0.031, 0.0, -0.0105), (0.031, 0.062, 0.0105), "wrap", 0.0022)
    s.box((-0.029, 0.061, -0.0085), (0.029, 0.0640, 0.0085), "salt", 0.001)
    s.sheet(lambda u, v: (-0.020 + 0.007 * u, 0.063 + 0.017 * math.sin(v * 1.9), 0.006 - 0.016 * v), 2, 8, "brass", 0.0005)
    s.sheet(lambda u, v: (0.010 + 0.007 * u, 0.063 + 0.012 * math.sin(v * 2.6), -0.004 + 0.020 * v), 2, 8, "brass", 0.0005)
    s.blob((0.024, 0.006, 0.009), (0.011, 0.009, 0.005), "salt", seed=51.0, lump=0.3, n=10, m=6)
    return s


def spectacles():
    """Folded and put down beside the clock, by somebody who would be back for them."""
    s = Thing("spectacles", ["dark", "brass"])
    for k in (-1, 1):
        ring = [(k * 0.0335 + 0.0225 * math.cos(a) * (1 + 0.05 * math.cos(2 * a)), 0.0215 + 0.0195 * math.sin(a), 0.0) for a in np.linspace(0, math.tau, 25)]
        s.tube(ring, 0.0016, "dark", 6, caps=False)
        x = k * 0.0595
        s.tube([(x - k * 0.004, 0.030, 0.0), (x, 0.031, -0.001), (x + k * 0.001, 0.031, -0.004)], 0.0016, "brass", 6)
        # The arms, folded in behind, one over the other.
        a = 0.004 if k > 0 else 0.0085
        s.tube([(x, 0.031, -0.004), (x - k * 0.008, 0.0305, -a - 0.002), (x - k * 0.060, 0.029, -a - 0.004), (x - k * 0.092, 0.026, -a - 0.004), (x - k * 0.112, 0.012, -a - 0.003)], [0.0014, 0.0013, 0.0012, 0.0014, 0.0017], "dark", 6)
    s.tube([(-0.0115, 0.026, 0.0), (-0.006, 0.0305, 0.001), (0.006, 0.0305, 0.001), (0.0115, 0.026, 0.0)], 0.0015, "dark", 6)
    # Lying on their arms, tipped back.
    s.turned((0, 0.002, 0), (1, 0, 0), -1.12, 0)
    return s


def tumbler():
    """A water glass. The water went in the first month and left its ring."""
    s = Thing("tumbler", ["glass"])
    s.lathe([(0.0, 0.0), (0.0275, 0.0), (0.0290, 0.0016), (0.0345, 0.104), (0.0340, 0.1052), (0.0328, 0.104), (0.0272, 0.0085), (0.0, 0.0075)], "glass", 26)
    return s


def comb():
    s = Thing("comb", ["amber"])
    s.box((-0.075, 0.0, -0.016), (0.075, 0.0034, -0.004), "amber", 0.001)
    r = np.random.default_rng(4)
    for i in range(38):
        if i in (9, 10, 25):      # it had lost a few already
            continue
        x = -0.073 + i * 0.00395
        s.box((x - 0.0010, 0.0006, -0.005), (x + 0.0010, 0.0028, 0.017 - 0.002 * r.random()), "amber")
    return s


def hairbrush():
    s = Thing("hairbrush", ["silver", "bristle", "hair"])
    out = [(0.0, -0.062), (0.022, -0.052), (0.031, -0.028), (0.030, -0.002), (0.018, 0.018), (0.008, 0.030), (0.0065, 0.060), (0.009, 0.090), (0.0075, 0.106), (0.0, 0.110)]
    ring = [(x, z) for x, z in out] + [(-x, z) for x, z in reversed(out[1:-1])]
    rows = [(0.94, 0.014), (1.0, 0.017), (1.0, 0.021), (0.86, 0.0255), (0.5, 0.0275)]
    s.loft([[V(x * k, y, z * (0.97 + 0.03 * k)) for x, z in ring] for k, y in rows], "silver")
    r = np.random.default_rng(9)
    for i in range(9):
        for j in range(5):
            x, z = (j - 2) * 0.0098, -0.050 + i * 0.0070
            if (x / 0.026) ** 2 + ((z + 0.022) / 0.036) ** 2 > 1:
                continue
            s.tube([(x, 0.0145, z), (x * 1.1 + r.uniform(-0.001, 0.001), 0.0, z + r.uniform(-0.002, 0.002))], [0.0030, 0.0036], "bristle", 5)
    # Hair in it, still.
    for k in range(6):
        a = r.uniform(0, 6)
        s.tube([(math.cos(a + t) * (0.014 + 0.004 * k * 0.3), 0.006 + 0.004 * math.sin(t * 2 + k), -0.022 + math.sin(a + t) * 0.028) for t in np.linspace(0, 5, 14)], 0.00035, "hair", 3)
    return s


def lamp():
    s = Thing("lamp", ["walnut", "shade", "brass", "cord"])
    s.lathe([(0.0, 0.0), (0.058, 0.0), (0.060, 0.006), (0.052, 0.014), (0.034, 0.020), (0.020, 0.030), (0.0135, 0.052), (0.021, 0.078), (0.026, 0.100), (0.022, 0.122), (0.012, 0.146), (0.0105, 0.176), (0.015, 0.192), (0.0085, 0.200), (0.0, 0.202)], "walnut", 22)
    s.lathe([(0.0, 0.200), (0.010, 0.200), (0.0115, 0.206), (0.0115, 0.236), (0.0, 0.238)], "brass", 14)
    first = len(s.bm.verts)
    n = 60
    ring = lambda r, y, k: [V(math.cos(math.tau * i / n) * (r + (0.0022 if i % 2 else 0.0)), y + k * math.sin(math.tau * i / n * 3), math.sin(math.tau * i / n) * (r + (0.0022 if i % 2 else 0.0))) for i in range(n)]
    s.loft([ring(0.108, 0.212, 0.002), ring(0.098, 0.262, 0.0), ring(0.078, 0.322, 0.0), ring(0.066, 0.372, 0.001)], "shade", False, False)
    s.loft([ring(0.064, 0.371, 0.001), ring(0.076, 0.322, 0.0), ring(0.096, 0.262, 0.0), ring(0.106, 0.213, 0.002)], "shade", False, False)
    for i in range(0, n, 2):
        a = math.tau * i / n
        if 19 < i < 27:
            continue        # some of the fringe has gone
        s.tube([(math.cos(a) * 0.110, 0.213, math.sin(a) * 0.110), (math.cos(a) * 0.111, 0.190 + 0.004 * math.sin(i), math.sin(a) * 0.111)], 0.0022, "cord", 4)
    s.turned((0, 0.236, 0), (0.6, 0, 1), 0.10, first)
    s.tube([(-0.050, 0.008, -0.03), (-0.085, 0.004, -0.05), (-0.11, 0.003, -0.03)], 0.0028, "cord", 6)
    return s


def photo_frame():
    s = Thing("photo_frame", ["silver", "photo", "walnut"])
    w, h = 0.150, 0.195
    first = len(s.bm.verts)
    for (x0, y0, x1, y1) in ((-w / 2, 0, w / 2, 0.016), (-w / 2, h - 0.016, w / 2, h), (-w / 2, 0.016, -w / 2 + 0.016, h - 0.016), (w / 2 - 0.016, 0.016, w / 2, h - 0.016)):
        s.box((x0, y0, -0.005), (x1, y1, 0.006), "silver", 0.0025)
    s.box((-w / 2 + 0.010, 0.010, -0.004), (w / 2 - 0.010, h - 0.010, 0.0015), "photo")
    s.box((-w / 2 + 0.004, 0.004, -0.0065), (w / 2 - 0.004, h - 0.004, -0.0045), "walnut")
    s.turned((0, 0, 0), (1, 0, 0), -0.24, first)
    s.sheet(lambda u, v: ((u - 0.5) * 0.045, 0.140 * (1 - v), -0.036 - 0.060 * v), 1, 3, "walnut", 0.002)
    return s


def wall_picture():
    s = Thing("wall_picture", ["gilt", "scene", "walnut"])
    w, h = 0.50, 0.40
    prof = [(0.0, 0.0), (0.0, 0.020), (0.006, 0.027), (0.014, 0.026), (0.022, 0.018), (0.034, 0.014), (0.040, 0.009), (0.044, 0.0085), (0.044, 0.0)]
    cs = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    rings = []
    for x, y in cs + cs[:1]:
        sx, sy = (1 if x < 0 else -1), (1 if y < 0 else -1)
        rings.append([V(x + sx * a, y + sy * a, d) for a, d in prof])
    s.loft(rings, "gilt", False, False, False)
    s.box((-w / 2 + 0.036, -h / 2 + 0.036, 0.004), (w / 2 - 0.036, h / 2 - 0.036, 0.0085), "scene")
    s.box((-w / 2 + 0.004, -h / 2 + 0.004, 0.0), (w / 2 - 0.004, h / 2 - 0.004, 0.003), "walnut")
    return s


def scent(which):
    s = Thing("scent_%s" % which, ["glass", "brass", "amber"])
    if which == "a":
        s.box((-0.021, 0.0, -0.013), (0.021, 0.052, 0.013), "glass", 0.004)
        s.lathe([(0.007, 0.050), (0.006, 0.058), (0.006, 0.062), (0.0115, 0.063), (0.0125, 0.075), (0.009, 0.084), (0.0, 0.086)], "glass", 12)
    else:
        s.lathe([(0.0, 0.0), (0.021, 0.0), (0.024, 0.004), (0.0235, 0.030), (0.018, 0.044), (0.008, 0.052), (0.007, 0.060)], "amber", 16)
        s.lathe([(0.0085, 0.058), (0.0085, 0.074), (0.004, 0.077), (0.0, 0.077)], "brass", 12)
        s.tube([(0.008, 0.068, 0), (0.022, 0.070, 0), (0.034, 0.064, 0.004)], 0.0022, "brass", 6)
        s.blob((0.046, 0.057, 0.006), (0.014, 0.010, 0.010), "brass", seed=61.0, n=10, m=7, lump=0.12)
    return s


def powder():
    s = Thing("powder_pot", ["china", "gilt"])
    s.lathe([(0.0, 0.0), (0.040, 0.0), (0.043, 0.004), (0.044, 0.030), (0.0415, 0.032), (0.0, 0.032)], "china", 24)
    s.lathe([(0.0445, 0.031), (0.0455, 0.034), (0.0445, 0.040), (0.030, 0.048), (0.008, 0.051), (0.0065, 0.054), (0.009, 0.060), (0.005, 0.064), (0.0, 0.0645)], "china", 24)
    s.tube([(math.cos(a) * 0.0453, 0.036, math.sin(a) * 0.0453) for a in np.linspace(0, math.tau, 25)], 0.0012, "gilt", 4, caps=False)
    return s


def clock():
    """Ten past four, or near it."""
    s = Thing("alarm_clock", ["mint", "face", "brass", "button"])
    first = len(s.bm.verts)
    s.lathe([(0.0, -0.022), (0.036, -0.022), (0.046, -0.016), (0.048, 0.0), (0.0475, 0.018), (0.044, 0.022), (0.041, 0.0205), (0.041, 0.017)], "mint", 28)
    s.lathe([(0.0, 0.0165), (0.0412, 0.0165), (0.0412, 0.0170), (0.0, 0.0172)], "face", 28)
    s.turned((0, 0, 0), (1, 0, 0), math.pi / 2, first)
    for k in range(12):
        a = math.tau * k / 12
        r0, r1 = 0.032, 0.037 if k % 3 else 0.0385
        s.tube([(math.sin(a) * r0, math.cos(a) * r0, 0.0178), (math.sin(a) * r1, math.cos(a) * r1, 0.0178)], 0.0012 if k % 3 else 0.0018, "button", 4)
    for a, r, w in ((math.radians(125), 0.020, 0.0016), (math.radians(62), 0.031, 0.0011)):
        s.tube([(0, 0, 0.0186), (math.sin(a) * r, math.cos(a) * r, 0.0186)], [w, w * 0.6], "button", 4)
    for v in list(s.bm.verts)[first:]:
        v.co += V(0, 0.058, 0)
    for k in (-1, 1):
        s.tube([(k * 0.030, 0.022, 0.0), (k * 0.040, 0.0, 0.006)], [0.0045, 0.0035], "brass", 7)
        s.lathe([(0.017, 0.0), (0.0175, 0.003), (0.013, 0.011), (0.004, 0.0145), (0.0, 0.015)], "brass", 14, (k * 0.026, 0.103, 0))
    s.tube([(-0.022, 0.118, 0), (0, 0.136, 0), (0.022, 0.118, 0)], 0.0022, "brass", 6)
    return s


def dolls_house():
    s = Thing("dolls_house", ["render", "roof", "trim_", "dark", "brick"])
    w, h, d = 0.33, 0.215, 0.215
    s.box((-w / 2, 0, -d / 2), (w / 2, h, d / 2), "render", 0.002)
    s.box((-w / 2 - 0.012, 0.0, -d / 2 - 0.012), (w / 2 + 0.012, 0.010, d / 2 + 0.012), "trim_", 0.002)
    peak = h + 0.120
    s.loft([[V(-w / 2, h - 0.001, -d / 2), V(-w / 2, h - 0.001, d / 2), V(-w / 2, peak - 0.006, 0)], [V(w / 2, h - 0.001, -d / 2), V(w / 2, h - 0.001, d / 2), V(w / 2, peak - 0.006, 0)]], "render")
    # Tiles in courses, each row a board of its own; two have slid.
    for q in (-1, 1):
        for k in range(8):
            t0, t1 = k / 8, (k + 1.35) / 8
            z0, z1 = q * (d / 2 + 0.016) * (1 - t0), q * (d / 2 + 0.016) * (1 - t1)
            y0, y1 = h - 0.012 + (peak - h + 0.012) * t0, h - 0.012 + (peak - h + 0.012) * min(t1, 1.02)
            slip = 0.010 if (q, k) in ((1, 5), (1, 2)) else 0.0
            s.loft([[V(x, y0 + 0.006 - slip, z0 + q * slip), V(x, y0 + 0.001 - slip, z0 + q * slip), V(x, y1 - 0.001 - slip, z1 + q * slip), V(x, y1 + 0.002 - slip, z1 + q * slip)] for x in (-w / 2 - 0.016 + slip * 2, w / 2 + 0.016)], "roof")
    s.tube([(-w / 2 - 0.016, peak + 0.004, 0), (w / 2 + 0.016, peak + 0.004, 0)], 0.0065, "roof", 8)
    s.box((0.070, peak - 0.055, -0.062), (0.106, peak + 0.040, -0.026), "brick", 0.0015)
    s.box((0.066, peak + 0.038, -0.066), (0.110, peak + 0.046, -0.022), "trim_", 0.0015)
    for x in (-0.105, 0.0, 0.105):
        for y in (0.045, 0.140):
            if x == 0.0 and y < 0.1:
                s.box((-0.024, 0.010, d / 2 - 0.002), (0.024, 0.092, d / 2 + 0.0015), "roof", 0.0005)
                for z in (-0.027, 0.024):
                    s.box((z, 0.010, d / 2), (z + 0.004, 0.096, d / 2 + 0.005), "trim_", 0.0005)
                s.box((-0.030, 0.093, d / 2), (0.030, 0.099, d / 2 + 0.012), "trim_", 0.0008)
                s.blob((0.017, 0.048, d / 2 + 0.003), (0.0022, 0.0022, 0.0022), "trim_", n=6, m=4, lump=0)
                continue
            a, b = 0.026, 0.050
            s.box((x - a, y, d / 2 - 0.004), (x + a, y + b, d / 2 + 0.0006), "dark")
            for x0, x1, y0, y1 in ((x - a - 0.004, x + a + 0.004, y - 0.006, y), (x - a - 0.004, x + a + 0.004, y + b, y + b + 0.005), (x - a - 0.004, x - a, y, y + b), (x + a, x + a + 0.004, y, y + b), (x - 0.0012, x + 0.0012, y, y + b), (x - a, x + a, y + b * 0.55, y + b * 0.55 + 0.0022)):
                s.box((x0, y0, d / 2), (x1, y1, d / 2 + 0.0045), "trim_", 0.0004)
    for z in (-0.045, 0.045):
        s.box((-w / 2 - 0.0006, 0.140, z - 0.022), (-w / 2 + 0.003, 0.186, z + 0.022), "dark")
        for a, b, c, e in ((z - 0.026, z + 0.026, 0.135, 0.140), (z - 0.026, z + 0.026, 0.186, 0.191), (z - 0.026, z - 0.022, 0.14, 0.186), (z + 0.022, z + 0.026, 0.14, 0.186), (z - 0.001, z + 0.001, 0.14, 0.186)):
            s.box((-w / 2 - 0.0045, c, a), (-w / 2, e, b), "trim_", 0.0004)
    return s


def carton_box():
    """The carton it was going to go in. TODO: the living room's cardboard_box will look better."""
    s = Thing("carton", ["card"])
    w, h, d, t = 0.46, 0.27, 0.36, 0.004
    s.box((-w / 2, 0, -d / 2), (w / 2, t, d / 2), "card")
    bow = lambda q: 0.007 * math.sin(math.pi * q)
    for k in (-1, 1):
        s.sheet(lambda u, v: ((u - 0.5) * w * k, v * h, k * (d / 2 + bow(u) * v)), 6, 4, "card", t)
        s.sheet(lambda u, v: (k * (w / 2 + bow(u) * v), v * h, (0.5 - u) * d * k), 6, 4, "card", t)
    for k, a, lift in ((1, 2.35, 0.17), (-1, 1.75, 0.17)):
        s.sheet(lambda u, v: ((u - 0.5) * w * k * (1 - 0.02 * v), h + math.sin(math.pi / 2 - a * min(1, v * 3) + 0.25 * v) * v * lift + 0.004, k * (d / 2 + math.cos(math.pi / 2 - a * min(1, v * 3) + 0.25 * v) * v * lift + bow(u))), 6, 7, "card", t)
    for k, a, lift in ((1, 2.0, 0.17), (-1, 2.6, 0.17)):
        s.sheet(lambda u, v: (k * (w / 2 + math.cos(math.pi / 2 - a * min(1, v * 3) + 0.2 * v) * v * lift + bow(u)), h + math.sin(math.pi / 2 - a * min(1, v * 3) + 0.2 * v) * v * lift + 0.004, (0.5 - u) * d * k), 6, 7, "card", t)
    return s


def hat_box():
    s = Thing("hat_box", ["paper_", "cord"])
    s.lathe([(0.0, 0.0), (0.146, 0.0), (0.148, 0.003), (0.147, 0.130), (0.0, 0.131)], "paper_", 36)
    s.lathe([(0.152, 0.106), (0.153, 0.108), (0.153, 0.142), (0.150, 0.145), (0.0, 0.147)], "paper_", 36)
    s.tube([(-0.153, 0.09, 0), (-0.156, 0.142, 0), (-0.08, 0.150, 0.004), (0.0, 0.151, 0), (0.08, 0.150, -0.004), (0.156, 0.142, 0), (0.153, 0.09, 0)], 0.0030, "cord", 6)
    return s


def hanger():
    s = Thing("hanger", ["wood_", "steel"])
    pts = [(-0.205, -0.058, 0), (-0.150, -0.030, 0.003), (-0.060, -0.006, 0.0), (0.0, 0.0, 0), (0.060, -0.006, 0), (0.150, -0.030, 0.003), (0.205, -0.058, 0)]
    s.tube(pts, [0.010, 0.013, 0.012, 0.013, 0.012, 0.013, 0.010], "wood_", 8, 0.75, (0, 0, 1))
    s.tube([(-0.185, -0.055, 0.0), (0.185, -0.055, 0.0)], 0.0045, "wood_", 6)
    hook = [(0, 0.0, 0), (0, 0.030, 0)] + [(0.016 - 0.018 * math.cos(a) - 0.0 + (-0.014 if False else 0) - 0.0, 0.046 + 0.018 * math.sin(a), 0) for a in np.linspace(-0.5, math.pi * 1.1, 10)]
    s.tube(hook, 0.0017, "steel", 6)
    return s


def pot():
    """A geranium that waited to be watered."""
    s = Thing("dead_plant", ["clay", "soil", "stalk"])
    s.lathe([(0.0, 0.0), (0.040, 0.0), (0.042, 0.003), (0.052, 0.072), (0.058, 0.073), (0.060, 0.092), (0.057, 0.094), (0.053, 0.090), (0.051, 0.078)], "clay", 22)
    s.lathe([(0.0, 0.074), (0.030, 0.076), (0.0515, 0.072)], "soil", 14)
    r = np.random.default_rng(12)
    for k in range(7):
        a = r.uniform(0, math.tau)
        lean, tall = r.uniform(0.02, 0.09), r.uniform(0.10, 0.19)
        pts = [(math.cos(a) * 0.02, 0.072, math.sin(a) * 0.02), (math.cos(a) * (0.02 + lean * 0.4), 0.072 + tall * 0.6, math.sin(a) * (0.02 + lean * 0.4)), (math.cos(a) * (0.02 + lean), 0.072 + tall, math.sin(a) * (0.02 + lean)),
               (math.cos(a) * (0.035 + lean), 0.072 + tall - 0.018, math.sin(a) * (0.035 + lean))]
        s.tube(pts, [0.0032, 0.0024, 0.0016, 0.0010], "stalk", 5)
        for q in range(3):
            c = np.array(pts[1 + q % 2]) + r.normal(0, 0.008, 3)
            s.sheet(lambda u, v: (c[0] + (u - 0.5) * 0.026 * math.sin(math.pi * (0.15 + 0.8 * v)), c[1] - v * 0.026 + 0.006 * math.sin(u * 7), c[2] + 0.010 * math.cos(u * 6) * v), 3, 3, "stalk", 0.0007)
    return s


def book(name, w, h, t, mat):
    s = Thing(name, [mat, "leaves"])
    s.box((-w / 2, 0.0, -h / 2), (w / 2, 0.0022, h / 2), mat, 0.0008)
    s.box((-w / 2, t - 0.0022, -h / 2), (w / 2, t, h / 2), mat, 0.0008)
    s.box((-w / 2 - 0.001, 0.0, -h / 2), (-w / 2 + 0.004, t, h / 2), mat, 0.0015)
    s.box((-w / 2 + 0.003, 0.0022, -h / 2 + 0.004), (w / 2 - 0.004, t - 0.0022, h / 2 - 0.004), "leaves")
    return s


def fur(ob, many, long_, seed):
    """Mohair, a thread at a time: slivers that take their colour from where they are rooted.
    None on the bald places, which are the ones a hand has been."""
    me = ob.data
    me.calc_loop_triangles()
    lay = me.uv_layers.active.data
    hairy = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("bear", "rabbit")}
    tris = [t for t in me.loop_triangles if t.material_index in hairy]
    area = np.array([t.area for t in tris])
    r = np.random.default_rng(seed)
    vs, fs, uvs, ns = [], [], [], []
    for t in r.choice(len(tris), many, p=area / area.sum()):
        t = tris[t]
        a, b = sorted(r.random(2))
        w = (a, b - a, 1 - b)
        p = sum((me.vertices[v].co * k for v, k in zip(t.vertices, w)), V(0, 0, 0))
        n = sum((me.vertices[v].normal * k for v, k in zip(t.vertices, w)), V(0, 0, 0)).normalized()
        if n.z < -0.75 and p.z < 0.02:
            continue
        uv = sum((np.array(lay[l].uv) * k for l, k in zip(t.loops, w)), np.zeros(2))
        lie = V(*(r.normal(0, 0.62, 3))) - V(0, 0.42, 0)
        d = (n + lie * 0.75).normalized()
        side = d.cross(n)
        side = (side if side.length > 0.05 else d.cross(V(1, 0, 0))).normalized() * long_ * 0.11
        k = len(vs)
        end = p + d * long_ * r.uniform(0.5, 1.25)
        vs += [p - side - n * 0.0006, p + side - n * 0.0006, end]
        fs.append((k, k + 1, k + 2))
        uvs += [uv, uv, uv]
        ns += [n, n, n]      # lit like the pelt it stands in, not like a splinter of its own
    hair = bpy.data.meshes.new("fur")
    hair.from_pydata(vs, [], fs)
    hair.uv_layers.new(name=me.uv_layers.active.name).data.foreach_set("uv", np.array(uvs, np.float32).ravel())
    hair.materials.append(me.materials[sorted(hairy)[0]])
    hair.shade_smooth()
    hair.normals_split_custom_set([tuple(n) for n in ns])
    o = bpy.data.objects.new("fur", hair)
    bpy.context.scene.collection.objects.link(o)
    pick([ob, o])
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()


def main():
    reset(20)
    photo, scene, draw = family_photo(), landscape(), drawing()
    tilt = math.cos(0.24)
    r = {
        "bear": plush((0.30, 0.175, 0.075), (0.27, 0.20, 0.125), 1), "rabbit": plush((0.34, 0.31, 0.26), (0.33, 0.27, 0.20), 2), "felt": cloth((0.17, 0.185, 0.20), None, 3, 0.6, 0.3), "pale": plush((0.36, 0.30, 0.21), (0.30, 0.24, 0.16), 4),
        "button": plain((0.018, 0.014, 0.012), 0.25, 0.4), "linen": cloth((0.38, 0.30, 0.225), None, 5, 0.6, 0.3), "frock": cloth((0.30, 0.085, 0.075), (0.36, 0.29, 0.22), 6, 0.55, 0.4), "hair": plain((0.12, 0.062, 0.028), 0.95, 0.5, 7, 260, 0.6, 0, 0.0006),
        "patent": leather((0.40, 0.375, 0.32), 8), "sole": plain((0.14, 0.085, 0.05), 0.85, 0.5, 9), "lining": plain((0.20, 0.155, 0.10), 0.95, 0.3, 10),
        "brass": tin((0.42, 0.29, 0.11), 0.22, 0.4, 11, 0.36), "steel": tin((0.36, 0.36, 0.35), 0.35, 0.35, 12, 0.34), "silver": tin((0.50, 0.485, 0.45), 0.10, 0.4, 13, 0.30), "gilt": tin((0.40, 0.28, 0.11), 0.25, 0.65, 14, 0.5),
        "walnut": varnished((0.095, 0.042, 0.018), 'x', 15, 0.6), "inlay": plain((0.38, 0.28, 0.15), 0.5, 0.35, 16), "velvet": cloth((0.088, 0.034, 0.030), None, 17, 0.45, 0.3, 1500), "red": leather((0.074, 0.030, 0.023), 18),
        "pearl": plain((0.42, 0.39, 0.33), 0.28, 0.3, 19), "china": plain((0.46, 0.44, 0.39), 0.25, 0.65, 20, 22, 0.25), "paper": plain((0.44, 0.39, 0.29), 0.95, 0.5, 21, 18, 0.35), "knit": cloth((0.115, 0.15, 0.20), (0.36, 0.33, 0.27), 22, 0.45, 0.3, 420), "rib": cloth((0.34, 0.31, 0.25), None, 23, 0.45, 0.3, 420),
        "wrap": plain((0.21, 0.055, 0.035), 0.7, 0.55, 24, 40, 0.7), "salt": plain((0.40, 0.42, 0.40), 1.0, 0.2, 25, 90, 0.5, 0, 0.0014), "bristle": plain((0.05, 0.035, 0.022), 0.9, 0.35, 26), "shade": cloth((0.40, 0.315, 0.19), None, 27, 0.8, 0.4, 700), "cord": cloth((0.25, 0.185, 0.105), None, 28, 0.7, 0.3, 700),
        "glass": plain((0.23, 0.245, 0.225), 0.10, 0.75, 29, 26, 0.3), "amber": plain((0.20, 0.095, 0.025), 0.10, 0.75, 30, 26, 0.3), "mint": plain((0.20, 0.27, 0.235), 0.38, 0.7, 31, 40, 0.5), "face": plain((0.42, 0.385, 0.29), 0.3, 0.3, 32, 60, 0.45),
        "render": plain((0.40, 0.355, 0.255), 0.85, 0.6, 33, 24, 0.5), "roof": plain((0.215, 0.050, 0.034), 0.6, 0.7, 34, 40, 0.6), "trim_": plain((0.43, 0.41, 0.35), 0.6, 0.6, 35, 40, 0.4), "dark": plain((0.030, 0.030, 0.030), 0.2, 0.3, 36), "brick": plain((0.20, 0.085, 0.055), 0.9, 0.6, 37, 60, 0.6),
        "card": carton(38), "paper_": plain((0.265, 0.225, 0.20), 0.85, 0.85, 39, 12, 0.6), "wood_": varnished((0.22, 0.13, 0.06), 'x', 40, 0.5), "clay": plain((0.265, 0.115, 0.062), 0.95, 0.6, 41, 20, 0.6, 0, 0.0005), "soil": plain((0.055, 0.040, 0.028), 1.0, 0.5, 42, 80, 0.6, 0, 0.002), "stalk": plain((0.17, 0.115, 0.055), 1.0, 0.4, 43, 60, 0.6),
        "blue": cloth((0.075, 0.11, 0.155), None, 44, 0.8, 0.4), "green": cloth((0.10, 0.135, 0.085), None, 45, 0.8, 0.4), "leaves": plain((0.40, 0.345, 0.24), 0.95, 0.5, 46, 300, 0.35),
        "photo": pictured(photo, lambda g: (g.x + 0.065) / 0.130, lambda g: ((g.y * tilt - g.z * math.sin(0.24)) - 0.010) / 0.175, None, 0.3, 0.35),
        "scene": pictured(scene, lambda g: (g.x + 0.214) / 0.428, lambda g: (g.y + 0.164) / 0.328, None, 0.55, 0.3),
        "drawing": pictured(draw, lambda g: (g.x + 0.0525) / 0.105, lambda g: 0.5 - g.z / 0.084, None, 0.95, 0.15),
    }
    mats = {k: material(k, v, 0.06) for k, v in r.items()}
    shapes = [dog(), rabbit(), elephant(), doll(), shoe(-1), shoe(1), music_box(), turns(), key(), jewel_box(), locket(), folded_drawing(), gloves(), torch_battery(), hairbrush(), lamp(), photo_frame(), wall_picture(), scent("a"), scent("b"),
              powder(), clock(), spectacles(), tumbler(), comb(), dolls_house(), carton_box(), hat_box(), hanger(), pot(), book("book_a", 0.19, 0.25, 0.018, "blue"), book("book_b", 0.14, 0.20, 0.026, "green")]
    obs = [s.finish(mats, 100 if s.name.startswith("toy_") else 48) for s in shapes]
    for o in obs:
        bpy.context.view_layer.objects.active = o
        used = {f.material_index for f in o.data.polygons}
        for i in reversed(range(len(o.data.materials))):
            if i not in used:
                o.active_material_index = i
                bpy.ops.object.material_slot_remove()
    unwrap(obs, {"music_box": 1.9, "turns": 2.2, "music_box_key": 2.0, "silver_locket": 1.8, "child_drawing": 1.6, "photo_frame": 1.5, "wall_picture": 0.8, "carton": 0.33, "hat_box": 0.5, "dolls_house": 0.85, "hanger": 0.5, "torch_battery": 1.4, "hairbrush": 1.2,
                 "book_a": 0.7, "book_b": 0.7, "lamp": 0.9, "dead_plant": 0.8, "shoe_l": 1.3, "shoe_r": 1.3, "toy_dog": 1.15, "toy_rabbit": 1.15, "toy_elephant": 1.15, "toy_doll": 1.15}, 0.003, 78)
    # Spread out, so that none throws its shade on another.
    for i, o in enumerate(obs):
        o.location = ((i % 6) * 2.0, (i // 6) * 2.0, 0)
    bpy.context.view_layer.update()
    prefix = os.path.join(OUT, "keepsakes")
    bake(obs, prefix, 1024, 20, tag="")
    for o in obs:
        o.location = (0, 0, 0)
    for i, (toy, many, long_) in enumerate((("toy_dog", 4200, 0.0036), ("toy_rabbit", 3500, 0.0034))):
        fur(next(o for o in obs if o.name == toy), many, long_, 70 + i)
    pick(obs)
    bpy.ops.export_scene.gltf(filepath=prefix + ".glb", export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='NONE', export_attributes=False, export_yup=True, export_apply=True)
    for o in obs:
        print("%-14s %5d tris" % (o.name, len(o.data.polygons)))
    print("total", sum(len(o.data.polygons) for o in obs))
    if A.look:
        baked_look(obs, prefix, "")
        L = lambda f: os.path.join(A.look, f)
        tab = Shape("tab", ["t"])
        tab.box((-1, -0.02, -1), (1, 0, 1), "t")
        t = bpy.data.materials.new("t")
        t.use_nodes = True
        t.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.12, 0.08, 0.05, 1)
        tab.finish({"t": t})
        spots = {"toy_dog": (-0.30, 0), "toy_rabbit": (-0.13, 0), "toy_elephant": (0.12, 0.0), "toy_doll": (0.29, 0), "shoe_l": (-0.06, 0.26), "shoe_r": (0.03, 0.27)}
        for o in obs:
            o.hide_render = o.name not in spots
            if o.name in spots:
                o.location = V(spots[o.name][0], 0, spots[o.name][1])
        look(L("keep_toys.jpg"), (0.05, 0.34, 0.95), (0.0, 0.09, 0.05), 40, (900, 560), 20)
        spots = {"music_box": (-0.13, 0), "turns": None, "music_box_key": None, "jewel_box": (0.13, -0.02), "scent_a": (0.27, 0.02), "scent_b": (0.33, 0.07), "powder_pot": (0.28, 0.13), "hairbrush": (-0.02, 0.17), "silver_locket": (0.11, 0.19), "child_drawing": (-0.30, 0.15), "torch_battery": (-0.32, -0.02)}
        for o in obs:
            o.hide_render = o.name not in spots
            if spots.get(o.name):
                o.location = V(spots[o.name][0], 0, spots[o.name][1])
        T = bpy.data.objects
        T["turns"].location = V(-0.13 + 0.046, 0.056, -0.010)
        T["music_box_key"].location = V(-0.13, 0.030, BOX[2] / 2)
        T["music_box_key"].rotation_euler = (math.pi / 2, 0, 0)
        look(L("keep_box.jpg"), (-0.04, 0.33, 0.52), (-0.03, 0.03, 0.03), 40, (900, 560), 24)
        spots = {"dolls_house": (-0.32, 0.0), "carton": (0.30, -0.15), "lamp": (0.02, 0.22), "photo_frame": (0.2, 0.33), "alarm_clock": (-0.1, 0.36), "hat_box": (-0.62, -0.2), "dead_plant": (-0.52, 0.25), "winter_gloves": (0.36, 0.42), "book_a": (0.52, 0.30), "wall_picture": None, "hanger": None}
        for o in obs:
            o.hide_render = o.name not in spots
            if spots.get(o.name):
                o.location = V(spots[o.name][0], 0, spots[o.name][1])
        T["wall_picture"].location = V(-0.05, 0.42, -0.5)
        T["hanger"].location = V(0.55, 0.55, -0.4)
        look(L("keep_big.jpg"), (0.05, 0.75, 1.55), (0.0, 0.16, 0.0), 36, (900, 560), 20)


main()
