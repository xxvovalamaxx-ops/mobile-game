"""Wallpaper for the family's rooms, as it was printed. What fifty years did to it
is in src/shaders/living_shell.gdshader.

  blender -b --factory-startup -P tools/models/living_paper.py

Writes assets/models/own/living/paper_top.jpg (one repeat, 0.53 m square: posies in
a half drop) and paper_old.jpg (left half: the striped paper of the people before
them; right half: the newspaper both were hung on). All drawn here with numpy.
"""
import os

import bpy
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "living")
R = np.random.default_rng(1961)
N = 1024


def ring_noise(n, lo, hi, m=None):
    m = m or n
    f = np.fft.fft2(R.normal(size=(n, m)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(m) * m, np.fft.fftfreq(n) * n))
    f *= np.exp(-((np.log(np.maximum(k, 0.5)) - np.log(np.sqrt(lo * hi))) / np.log(np.sqrt(hi / lo))) ** 2)
    a = np.fft.ifft2(f).real
    return (a / a.std()).astype(np.float32)


class Roll:
    """A sheet that repeats: what runs off one side comes in at the other."""

    def __init__(self, h, w, colour):
        self.h, self.w = h, w
        self.a = np.empty((h, w, 3), np.float32)
        self.a[:] = colour

    def patch(self, x, y, r):
        xs, ys = np.arange(int(x - r) - 1, int(x + r) + 2), np.arange(int(y - r) - 1, int(y + r) + 2)
        X, Y = np.meshgrid(xs - x, ys - y)
        return np.ix_(ys % self.h, xs % self.w), X, Y

    def lay(self, at, mask, colour, k=1.0):
        m = np.clip(mask, 0, 1)[..., None] * k
        self.a[at] = self.a[at] * (1 - m) + np.asarray(colour, np.float32) * m

    def petal(self, x, y, ln, wd, turn, colour, k=1.0):
        at, X, Y = self.patch(x, y, ln + 3)
        u, v = X * np.cos(turn) + Y * np.sin(turn), -X * np.sin(turn) + Y * np.cos(turn)
        w = wd * np.sqrt(np.clip(1 - (u / ln) ** 2, 0, 1)) * (1 + 0.35 * u / ln)
        self.lay(at, (w - np.abs(v)) * 0.9 * (np.abs(u) < ln), colour, k)

    def stem(self, pts, width, colour, k=1.0):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            r = np.hypot(x1 - x0, y1 - y0) / 2 + width + 2
            at, X, Y = self.patch((x0 + x1) / 2, (y0 + y1) / 2, r)
            dx, dy = (x1 - x0) / 2, (y1 - y0) / 2
            t = np.clip((X * dx + Y * dy) / max(dx * dx + dy * dy, 1e-6), -1, 1)
            self.lay(at, width / 2 + 0.6 - np.hypot(X - t * dx, Y - t * dy), colour, k)


def posy(s, x, y, k, turn):
    """Two roses, a bud and their leaves; three blocks of colour, none quite in register."""
    leaf, leaf2, rose, rose2, heart, dark = (0.42, 0.43, 0.29), (0.52, 0.51, 0.36), (0.60, 0.35, 0.29), (0.73, 0.52, 0.42), (0.72, 0.58, 0.34), (0.40, 0.29, 0.22)
    c, sn = np.cos(turn), np.sin(turn)
    p = lambda a, b: (x + (a * c - b * sn) * k, y + (a * sn + b * c) * k)
    for way in ([(0, 62), (-4, 30), (-2, 2)], [(-2, 40), (20, 14), (34, -14)], [(-3, 48), (-26, 26), (-40, 2)], [(-2, 2), (4, -30), (16, -52)]):
        s.stem([p(*q) for q in way], 2.4 * k, leaf)
    for a, b, ln, wd, t in ((-20, 44, 17, 7, 2.6), (16, 42, 18, 7, 0.5), (44, 6, 14, 5.5, 0.9), (30, 20, 13, 5, 1.6), (-52, 14, 14, 5.5, 2.2), (-30, 6, 12, 5, 1.0), (-2, -36, 12, 5, 2.2), (24, -40, 11, 4.4, 0.4), (4, 66, 12, 4, 1.7)):
        s.petal(*p(a, b), ln * k, wd * k, t + turn, leaf2)
        s.petal(*p(a + 1.6, b + 1.2), ln * 0.8 * k, wd * 0.42 * k, t + turn, leaf)
    for (cx, cy), size in (((-4, 0), 23), ((36, -20), 16), ((-42, -4), 13)):
        for ring, (n, r, ln, col) in enumerate(((6, 0.62, 0.62, rose2), (5, 0.42, 0.5, rose), (4, 0.2, 0.36, rose2), (3, 0.08, 0.2, rose))):
            for i in range(n):
                t = i * np.pi * 2 / n + ring * 0.6 + R.uniform(-0.12, 0.12)
                s.petal(*p(cx + np.cos(t) * r * size, cy + np.sin(t) * r * size), ln * size * k, ln * size * 0.62 * k, t + turn + 1.4, col, 0.88)
        s.petal(*p(cx, cy), size * 0.14 * k, size * 0.12 * k, 0, heart)
        for i in range(5):
            t = i * 1.26 + cx
            s.stem([p(cx + np.cos(t) * size * 0.3, cy + np.sin(t) * size * 0.3), p(cx + np.cos(t + 0.5) * size * 0.62, cy + np.sin(t + 0.5) * size * 0.62)], 1.1 * k, dark, 0.5)
    for cx, cy in ((17, -56), (5, 70)):
        s.petal(*p(cx, cy), 8 * k, 5 * k, 1.2 + turn, rose2)
        s.petal(*p(cx, cy + 3), 5 * k, 3.4 * k, 1.2 + turn, rose)


def top():
    s = Roll(N, N, (0.72, 0.665, 0.545))
    # A trellis of dots behind, hardly there.
    for i in range(64):
        for j in range(2):
            t = i / 64 * N
            for x, y in ((t + j * 512, t), (-t + j * 512, t)):
                at, X, Y = s.patch(x, y, 5)
                s.lay(at, 3.2 - np.hypot(X, Y), (0.60, 0.545, 0.425), 0.8)
    for x, y, t, k in ((256, 250, 0.16, 1.0), (768, 762, -0.2, 1.04)):
        posy(s, x, y, k * 1.5, t)
    for x, y, t in ((768, 250, 2.9), (256, 762, 0.3)):
        for a, b, ln, wd, q in ((-16, 12, 15, 5, 2.5), (18, 10, 15, 5, 0.6), (0, 30, 13, 4.5, 1.6)):
            s.petal(x + a, y + b, ln, wd, q, (0.52, 0.51, 0.36))
        for i in range(5):
            s.petal(x + np.cos(i * 1.257 + t) * 11, y - 8 + np.sin(i * 1.257 + t) * 11, 10, 7, i * 1.257 + t, (0.70, 0.485, 0.39))
        s.petal(x, y - 8, 4.5, 4, 0, (0.70, 0.56, 0.33))
    a = s.a
    a *= 1 + (ring_noise(N, 90, 400) * 0.022 + ring_noise(N, 2, 10) * 0.02)[..., None]
    # Pulp shows: straw and the odd dark fleck.
    fleck = np.clip(ring_noise(N, 150, 420) - 2.5, 0, 1)
    return a * (1 - fleck[..., None] * 0.35)


def old():
    h, w = N, N // 2
    s = Roll(h, w, (0.545, 0.56, 0.47))
    x = np.arange(w)[None, :].repeat(h, 0)
    y = np.arange(h)[:, None].repeat(w, 1)
    for c, wd, col, k in ((0, 26, (0.40, 0.43, 0.35), 0.9), (0, 7, (0.66, 0.60, 0.42), 0.9), (128, 4, (0.42, 0.44, 0.36), 0.8), (112, 2, (0.42, 0.44, 0.36), 0.6), (144, 2, (0.42, 0.44, 0.36), 0.6)):
        d = np.abs((x - c + 128) % 256 - 128)
        m = np.clip(wd / 2 - d + 0.5, 0, 1)[..., None] * k
        s.a = s.a * (1 - m) + np.asarray(col, np.float32) * m
    for i in range(8):
        for cx in (64, 192, 320, 448):
            cy = i * 128 + (64 if cx % 256 == 192 else 0)
            for q in range(8):
                t = q * np.pi / 4
                s.petal(cx + np.cos(t) * 13, cy + np.sin(t) * 17, 9, 3.6, t, (0.43, 0.42, 0.31) if q % 2 else (0.66, 0.60, 0.42))
            s.petal(cx, cy, 5, 5, 0, (0.44, 0.31, 0.24))
    left = s.a * (1 + (ring_noise(h, 60, 300, w) * 0.03 + ring_noise(h, 2, 8, w) * 0.03)[..., None])
    # Newspaper, on its side, as it came to hand.
    n = Roll(h, w, (0.64, 0.585, 0.45))
    col = 0
    while col < h:
        deep = 118
        r = 0
        while r < w - 6:
            if R.random() < 0.05 and r < w - 60:            # a headline
                q = col + 6
                while q < col + deep - 14:
                    ln = R.uniform(8, 20)
                    n.stem([(r + 14, q), (r + 14, min(q + ln, col + deep - 12))], 11, (0.16, 0.145, 0.125), 0.8)
                    q += ln + 13
                r += 34
                continue
            q = col + 6
            while q < col + deep - 10:
                ln = R.uniform(3, 13)
                n.stem([(r + 3, q), (r + 3, min(q + ln, col + deep - 8))], 2.4, (0.27, 0.25, 0.215), R.uniform(0.5, 0.85))
                q += ln + 4.5
            r += 7
        n.stem([(0, col + deep + 1), (w / 2, col + deep + 1), (w - 1, col + deep + 1)], 1.2, (0.35, 0.32, 0.27), 0.7)
        col += 128
    right = n.a * (1 + (ring_noise(h, 80, 300, w) * 0.03 + ring_noise(h, 2, 8, w) * 0.05)[..., None])
    return np.concatenate([left, right], 1)


def save(a, name):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(a, 0, 1)
    im.pixels.foreach_set(px[::-1].ravel())
    im.file_format = "JPEG"
    im.filepath_raw = os.path.join(OUT, name + ".jpg")
    im.save(quality=90)
    lin = np.where(a <= 0.04045, a / 12.92, ((np.clip(a, 0, 1) + 0.055) / 1.055) ** 2.4)
    print("saved", name, "mean linear", [[round(float(v), 3) for v in lin[:, i:i + w // k].mean((0, 1))] for k in ((1,) if name == "paper_top" else (2,)) for i in range(0, w, w // k)])


save(top(), "paper_top")
save(old(), "paper_old")
