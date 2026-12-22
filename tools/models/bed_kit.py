"""Pictures worked out as numbers, for the bedroom and the hall of the flat (bed_*.py):
noise in metres, strokes, blurs, and heights turned into normal maps. The shapes come
from bed_forms.py, which the living room's scripts share.
"""
import math
import os

import bpy
import numpy as np

from bed_forms import ROOT

OUT = os.path.join(ROOT, "assets", "models", "own", "bedroom")
os.makedirs(OUT, exist_ok=True)


# ---------------------------------------------------------------- noise

def value(u, v, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((257, 257))
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    a, b = g[iu % 257, iv % 257], g[(iu + 1) % 257, iv % 257]
    c, d = g[iu % 257, (iv + 1) % 257], g[(iu + 1) % 257, (iv + 1) % 257]
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def fbm(u, v, su, sv, octaves=5, seed=0, rough=0.52):
    """0..1. `su`, `sv`: metres to one bend along and across the board."""
    out, amp, total = 0.0, 1.0, 0.0
    for k in range(octaves):
        out = out + amp * value(u / su * 2 ** k + 13.7 * k, v / sv * 2 ** k + 5.1 * k, seed * 31 + k)
        total += amp
        amp *= rough
    return out / total


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, k):
    k = np.asarray(k)[..., None]
    return np.asarray(a) * (1 - k) + np.asarray(b) * k


def seg_dist(u, v, p, q):
    """Distance to a stroke and how far along it, 0..1."""
    d = np.array(q) - np.array(p)
    t = np.clip(((u - p[0]) * d[0] + (v - p[1]) * d[1]) / max(d @ d, 1e-12), 0, 1)
    return np.hypot(u - p[0] - t * d[0], v - p[1] - t * d[1]), t


def normal(height, du, dv):
    """Tangent u runs across (texture right), v up the board (texture up)."""
    gy, gx = np.gradient(height, du, dv)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def save(name, rgb, alpha=None):
    """`rgb` rows run from the bottom up, as Blender keeps its pictures."""
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    img.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    if alpha is not None:
        px[..., 3] = np.clip(alpha, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(OUT, name)
    img.file_format = 'PNG' if name.endswith("png") else 'JPEG'
    img.save(quality=93)
    print("wrote", name, w, h)


def blur(a, r):
    k = np.ones(2 * r + 1) / (2 * r + 1)
    a = np.apply_along_axis(lambda c: np.convolve(np.pad(c, r, mode="edge"), k, "valid"), 0, a)
    return np.apply_along_axis(lambda c: np.convolve(np.pad(c, r, mode="edge"), k, "valid"), 1, a)


# ---------------------------------------------------------------- block prints: paper and cotton

def wrap(d, size):
    return (d + size / 2) % size - size / 2


def printed(px, size, ground, sprigs, seed, stripe=0.0):
    """A block print that repeats every `size` metres. Returns linear colour."""
    y, x = np.meshgrid((np.arange(px) + 0.5) / px * size, (np.arange(px) + 0.5) / px * size, indexing="ij")
    r = np.random.default_rng(seed)
    col = np.zeros((px, px, 3)) + np.array(ground)
    if stripe:
        k = np.cos(x / size * math.tau * 5)
        col = mix(col, np.array(ground) * 0.86, step(k, 0.72, 0.80) * stripe)
        col = mix(col, np.array(ground) * 0.72, step(np.abs(k - 0.62), 0.05, 0.02) * stripe)
    soft = size / px * 1.3
    for sx, sy, big, turn, kind in sprigs:
        rose, dark, leaf = kind
        dx, dy = wrap(x - sx * size, size), wrap(y - sy * size, size)
        if np.min(np.hypot(dx, dy)) > 1:
            continue
        near = np.hypot(dx, dy) < big * 2.1
        c, s = math.cos(turn), math.sin(turn)
        a, b = dx * c + dy * s, -dx * s + dy * c
        # Stems first, then leaves, then the flowers over them.
        for q in range(4):
            end = (r.uniform(-0.8, 0.8) * big, r.uniform(-1.5, -0.5) * big if q else -1.6 * big)
            d, t = seg_dist(a + 0.12 * big * np.sin(b / big * 2.2 + q), b, (0, 0), end)
            col = mix(col, leaf, step(d, 0.0011 + soft, 0.0009) * near * 0.85)
            for w in range(3):
                g = 0.35 + 0.3 * w
                lx, ly = end[0] * g - 0.12 * big * math.sin(end[1] * g / big * 2.2 + q), end[1] * g
                ang = r.uniform(0, math.tau)
                u, v = (a - lx) * math.cos(ang) + (b - ly) * math.sin(ang), -(a - lx) * math.sin(ang) + (b - ly) * math.cos(ang)
                u = u / (big * 0.34)
                shape = np.abs(v) / (big * 0.12) - np.clip(1 - (u - 1) ** 2, 0, 1) ** 0.8
                k = step(shape, soft / big * 6, -soft / big * 6) * (u > 0) * (u < 2) * near
                col = mix(col, leaf, k * 0.9)
                col = mix(col, np.array(leaf) * 0.55, k * step(np.abs(v), 0.0008, 0.0002) * 0.8)
        for q in range(3):
            fx, fy = [(0, 0), (0.75, -0.55), (-0.62, -0.72)][q]
            rad = big * [0.52, 0.34, 0.28][q]
            u, v = a - fx * big, b - fy * big
            ang, d = np.arctan2(v, u), np.hypot(u, v)
            petals = rad * (0.80 + 0.20 * np.cos(ang * 5 + q * 1.3)) * (1 + 0.05 * np.cos(ang * 13 + q))
            k = step(d, petals + soft, petals - soft) * near
            col = mix(col, rose, k)
            whorl = np.cos(ang * 2.5 + d / rad * 9.0 + q) * step(d, rad * 0.12, rad * 0.35)
            col = mix(col, dark, k * step(whorl, 0.35, 0.75) * 0.75)
            col = mix(col, dark, k * step(d, rad * 0.24, rad * 0.14))
    # The block never took evenly, and light has had it since.
    ink = 0.78 + 0.22 * np.tile(np.random.default_rng(seed + 1).random((px // 8, px // 8)), (8, 8))
    grain = np.random.default_rng(seed + 2).random((px, px))
    grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1) + np.roll(grain, 2, 0)) / 4
    ink = blurwrap(ink, 9)
    return mix(np.zeros_like(col) + np.array(ground), col, ink) * (0.92 + 0.16 * grain[..., None])


def blurwrap(a, r):
    out = np.zeros_like(a)
    for i in range(-r, r + 1):
        out += np.roll(a, i, 0)
    b = np.zeros_like(a)
    for i in range(-r, r + 1):
        b += np.roll(out, i, 1)
    return b / (2 * r + 1) ** 2
