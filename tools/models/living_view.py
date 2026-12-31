"""What is outside the apartment's windows: the crowns of the trees that have grown up to this floor.

  blender -b --factory-startup -P tools/models/living_view.py

Two pictures. view_far.jpg: mist and foliage a camera focused on the room would leave soft, drawn leaf
by leaf and then put out of focus, wraps sideways. view_near.png: the one bough that taps at the glass.
"""
import math
import os

import bpy
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "living")
rng = np.random.default_rng(1974)
N = 1024


def noise(lo, hi, seed, power=1.0):
    """Tiling noise, 0..1, with features between N/hi and N/lo pixels."""
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.normal(0, 1, (N, N)))
    k = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None]) * N
    q = np.real(np.fft.ifft2(f * ((k >= lo) & (k <= hi)) / np.maximum(k, 1) ** power))
    q = (q - q.mean()) / q.std()
    return np.clip(0.5 + q * 0.22, 0, 1)


def soft(a, r):
    """Out of focus: every point becomes a disc."""
    if r < 0.6:
        return a
    y, x = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")
    d = np.clip(r + 0.5 - np.hypot(x, y), 0, 1)
    F = np.fft.fft2(d / d.sum())
    return np.stack([np.real(np.fft.ifft2(np.fft.fft2(a[..., i]) * F)) for i in range(a.shape[-1])], -1)


class Layer:
    def __init__(self):
        self.c = np.zeros((N, N, 4))         # colour times cover, cover

    def dab(self, x, y, ln, wd, turn, colour, k=1.0, tip=0.8):
        """A leaf: pointed, one half of it a little darker."""
        r = int(ln) + 2
        ys, xs = np.meshgrid(np.arange(-r, r + 1), np.arange(-r, r + 1), indexing="ij")
        u, v = (xs * math.cos(turn) + ys * math.sin(turn)) / ln, (-xs * math.sin(turn) + ys * math.cos(turn)) / wd
        a = np.clip((1 - np.abs(u) ** (2 + tip) - np.abs(v) * (1.25 - 0.45 * u)) * min(ln, wd) * 0.8, 0, 1) * k
        iy, ix = int(y) + ys, (int(x) + xs) % N
        ok = (iy >= 0) & (iy < N) & (a > 0)
        iy, ix, a, v = iy[ok], ix[ok], a[ok][:, None], v[ok][:, None]
        self.c[iy, ix] = self.c[iy, ix] * (1 - a) + np.concatenate([np.array(colour)[None] * (1 - 0.22 * (v > 0)), np.ones_like(a)], 1) * a

    def twig(self, pts, r0, r1, colour):
        for (ax, ay), (bx, by), f in zip(pts, pts[1:], np.linspace(0, 1, len(pts) - 1)):
            n = max(2, int(math.hypot(bx - ax, by - ay)))
            r = max(r0 + (r1 - r0) * f, 0.6)
            for t in np.linspace(0, 1, n):
                self.dab(ax + (bx - ax) * t, ay + (by - ay) * t, r * 1.4 + 0.6, r + 0.5, 0, colour)


def bough(L, x, y, turn, ln, size, tones, wood, thick, full=1.0, hang=0.5):
    """A branch that forks, with leaves in sprays along it."""
    pts = [(x, y)]
    a = turn
    for i in range(9):
        a += rng.normal(0, 0.16) + 0.03 * math.cos(a) * hang
        pts.append((pts[-1][0] + math.cos(a) * ln / 9, pts[-1][1] + math.sin(a) * ln / 9))
    L.twig(pts, thick, thick * 0.25, wood)
    for i, (px, py) in enumerate(pts[1:], 1):
        if ln > size * 12 and rng.random() < 0.85:
            bough(L, px, py, a + rng.choice((-1, 1)) * rng.uniform(0.4, 1.1), ln * rng.uniform(0.32, 0.55), size, tones, wood, thick * 0.5, full, hang)
        for _ in range(int(rng.poisson(3.6 * full))):
            s = size * rng.uniform(0.6, 1.2)
            c = np.array(tones[int(rng.integers(len(tones)))]) * rng.uniform(0.75, 1.25)
            L.dab(px + rng.normal(0, size * 1.5), py + rng.normal(size * 0.5, size * 1.4), s, s * rng.uniform(0.30, 0.62), rng.uniform(0, 6.3), c)


def over(back, L, blur):
    c = soft(L.c, blur)
    return back * (1 - c[..., 3:]) + c[..., :3]


# All linear light. Up is row 0 until it is saved.
Y = np.linspace(0, 1, N)[:, None]
sky = np.array((0.80, 0.83, 0.79)) * (1.0 - 0.30 * Y)[..., None] * (0.90 + 0.2 * noise(1, 6, 1, 1.5))[..., None]
pic = sky.copy()
# The far trees are only a darker white.
crown = noise(2, 60, 2, 1.25) + 0.55 * (Y - 0.42)
pic = pic * (1 - 0.42 * np.clip((soft(crown[..., None], 5)[..., 0] - 0.50) * 7, 0, 1)[..., None] * np.array((1.0, 0.93, 1.02)))
WOOD = (0.050, 0.045, 0.036)
# Then crowns with leaves in them, nearer and nearer, each less out of focus. Lit through: dull green, ochre.
for blur, count, size, ln, tones, wood in (
        (13, 26, 9, 230, ((0.36, 0.40, 0.26), (0.30, 0.34, 0.21), (0.44, 0.42, 0.24)), (0.27, 0.26, 0.23)),
        (9, 20, 13, 300, ((0.23, 0.27, 0.115), (0.16, 0.19, 0.085), (0.36, 0.32, 0.12)), (0.13, 0.12, 0.10)),
        (6, 13, 17, 330, ((0.13, 0.155, 0.055), (0.22, 0.25, 0.085), (0.34, 0.26, 0.075), (0.07, 0.085, 0.035)), WOOD)):
    L = Layer()
    for i in range(count):
        side = rng.random() < 0.5
        y = N * (0.30 + 0.75 * rng.random() ** 0.8)
        bough(L, rng.uniform(0, N), y, rng.uniform(-2.7, -0.4), ln * rng.uniform(0.7, 1.3), size, tones, wood, size * 0.35)
    pic = over(pic, L, blur)
pic = pic * (0.94 + 0.12 * noise(1, 5, 7, 1.2))[..., None]


def save(a, name, fmt):
    h, w = a.shape[:2]
    rgb = np.clip(a[..., :3], 0, 1)
    rgb = np.where(rgb < 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
    al = a[..., 3:] if a.shape[-1] == 4 else np.ones((h, w, 1))
    im = bpy.data.images.new(name, w, h, alpha=a.shape[-1] == 4)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.concatenate([rgb, al], -1)[::-1].astype(np.float32).ravel())
    im.filepath_raw = os.path.join(OUT, name)
    im.file_format = fmt
    im.save(quality=90) if fmt == "JPEG" else im.save()
    print("view", name, w, h, "mean", (a[..., :3].mean((0, 1))).round(3))


save(pic, "view_far.jpg", "JPEG")
L = Layer()
NEAR = ((0.060, 0.072, 0.026), (0.105, 0.120, 0.040), (0.175, 0.185, 0.060), (0.26, 0.185, 0.050), (0.036, 0.044, 0.018))
for x, y, turn, ln in ((40, 1010, -1.25, 620), (900, 1015, -1.75, 560), (430, 1020, -1.4, 330), (980, 330, 2.8, 300)):
    bough(L, x, y, turn, ln, 25, NEAR, (0.030, 0.026, 0.021), 6.5, 0.72)
c = soft(L.c, 2.2)
a = np.clip(c[..., 3:], 0, 1)
save(np.concatenate([c[..., :3] / np.maximum(a, 0.02) * (a > 0.004) + np.array((0.09, 0.10, 0.04)) * (a <= 0.004), a], -1), "view_near.png", "PNG")
