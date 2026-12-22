"""Draw the lobby's paper: forms, letters, a child's drawing, photographs.

Eight sheets on one 1024 x 512 picture (4 across, 2 down), drawn from plain
maths: nothing on them can be read, only recognised. Uses Blender's own numpy.

    blender -b --factory-startup -P tools/models/papers.py

    0 typed form      1 letter by hand   2 child's drawing   3 portrait
    4 two of them     5 fever chart      6 ledger page       7 sight chart
"""
import os

import bpy
import numpy as np

S = 256
SS = 2            # drawn at twice the size, then averaged down
N = S * SS
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures", "papers", "papers_diff.png")
rng = np.random.default_rng(1847)
yy, xx = np.mgrid[0:N, 0:N]
X = (xx + 0.5) / N
Y = (yy + 0.5) / N          # 0 at the top


def cloud(scale):
    """Soft noise, -1..1."""
    spec = np.fft.fft2(rng.standard_normal((N, N)))
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None, :])
    out = np.real(np.fft.ifft2(spec * np.exp(-(f * scale) ** 2)))
    return out / np.abs(out).max()


def ink(img, mask, colour, strength=1.0):
    m = (np.clip(mask, 0, 1) * strength)[..., None]
    img[:] = img * (1 - m) + np.array(colour) * m


def seg(a, b, w):
    """Coverage of a line from a to b, w wide."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    d = np.hypot(X - ax - t * dx, Y - ay - t * dy)
    return np.clip((w * 0.5 - d) * N + 0.5, 0, 1)


def path(points, w):
    m = np.zeros((N, N))
    for a, b in zip(points[:-1], points[1:]):
        m = np.maximum(m, seg(a, b, w))
    return m


def rect(x0, y0, x1, y1):
    return ((X > x0) & (X < x1) & (Y > y0) & (Y < y1)).astype(float)


def blob(cx, cy, rx, ry):
    d = np.hypot((X - cx) / rx, (Y - cy) / ry)
    return np.clip((1 - d) * min(rx, ry) * N + 0.5, 0, 1)


def sheet(colour):
    img = np.ones((N, N, 3)) * np.array(colour)
    img *= (1 + 0.06 * cloud(30) + 0.03 * cloud(6))[..., None]
    return img


def typed(img, x0, x1, y, w=0.011):
    x = x0
    while x < x1:
        run = rng.uniform(0.02, 0.09)
        ink(img, rect(x, y, min(x + run, x1), y + w), (0.16, 0.15, 0.14), rng.uniform(0.5, 0.85))
        x += run + 0.014


def scrawl(img, x0, x1, y, size=0.017, colour=(0.12, 0.14, 0.25)):
    x, pts = x0, []
    while x < x1:
        x += rng.uniform(0.004, 0.011)
        up = rng.uniform(-1, 1) * size * (1.8 if rng.random() < 0.14 else 0.7)
        pts.append((x, y + up))
        if rng.random() < 0.09:
            ink(img, path(pts, 0.0045), colour, 0.8)
            pts = []
            x += 0.022
    if len(pts) > 1:
        ink(img, path(pts, 0.0045), colour, 0.8)


def form():
    img = sheet((0.78, 0.74, 0.62))
    ink(img, rect(0.1, 0.07, 0.42, 0.1), (0.2, 0.24, 0.22), 0.8)
    ink(img, rect(0.8, 0.06, 0.9, 0.09) + rect(0.835, 0.025, 0.865, 0.125), (0.14, 0.36, 0.24), 0.8)
    for y in np.arange(0.17, 0.5, 0.055):
        typed(img, 0.1, 0.3, y)
        ink(img, seg((0.34, y + 0.016), (0.9, y + 0.016), 0.003), (0.25, 0.25, 0.22), 0.8)
        if rng.random() < 0.7:
            scrawl(img, 0.36, rng.uniform(0.5, 0.85), y + 0.004)
    for y in np.arange(0.56, 0.86, 0.034):
        typed(img, 0.1, rng.uniform(0.6, 0.9), y, 0.009)
    scrawl(img, 0.55, 0.86, 0.92, 0.03)
    return img


def letter():
    img = sheet((0.8, 0.75, 0.6))
    for y in np.arange(0.1, 0.86, 0.052):
        ink(img, seg((0.0, y + 0.016), (1.0, y + 0.016), 0.002), (0.35, 0.45, 0.55), 0.4)
        scrawl(img, 0.12, rng.uniform(0.72, 0.92), y)
    scrawl(img, 0.58, 0.85, 0.93, 0.026)
    return img


def drawing():
    img = sheet((0.84, 0.8, 0.68))
    wob = lambda a, b, k=9: [(a[0] + (b[0] - a[0]) * t + rng.normal(0, 0.004), a[1] + (b[1] - a[1]) * t + rng.normal(0, 0.004)) for t in np.linspace(0, 1, k)]
    crayon = lambda m, c: ink(img, m * np.clip(0.72 + 0.6 * cloud(3), 0, 1), c, 0.85)
    for i in range(22):                                              # grass
        x = i / 22 + rng.uniform(0, 0.03)
        crayon(path(wob((x, 0.95), (x + 0.02, 0.84 + rng.uniform(0, 0.04)), 4), 0.012), (0.2, 0.42, 0.14))
    house = [((0.1, 0.86), (0.1, 0.56)), ((0.1, 0.56), (0.42, 0.56)), ((0.42, 0.56), (0.42, 0.86)), ((0.1, 0.86), (0.42, 0.86)),
             ((0.06, 0.57), (0.26, 0.36)), ((0.26, 0.36), (0.46, 0.57)), ((0.22, 0.86), (0.22, 0.7)), ((0.22, 0.7), (0.31, 0.7)), ((0.31, 0.7), (0.31, 0.86))]
    for a, b in house:
        crayon(path(wob(a, b), 0.013), (0.5, 0.16, 0.1))
    crayon(path(wob((0.8, 0.88), (0.78, 0.5)), 0.03), (0.32, 0.2, 0.1))   # a tree, bigger than the house
    for i in range(9):
        a = i / 9 * 6.28
        crayon(path([(0.78 + np.cos(a + t) * (0.05 + 0.1 * (i % 3) / 2), 0.34 + np.sin(a + t) * (0.05 + 0.11 * (i % 3) / 2)) for t in np.linspace(0, 2.4, 9)], 0.014), (0.16, 0.45, 0.16))
    crayon(blob(0.14, 0.14, 0.07, 0.07), (0.85, 0.6, 0.1))
    for i in range(8):
        a = i / 8 * 6.28
        crayon(seg((0.14 + 0.09 * np.cos(a), 0.14 + 0.09 * np.sin(a)), (0.14 + 0.13 * np.cos(a), 0.14 + 0.13 * np.sin(a)), 0.01), (0.85, 0.6, 0.1))
    for x, h, c in ((0.53, 0.24, (0.15, 0.2, 0.5)), (0.63, 0.15, (0.55, 0.15, 0.35))):    # a tall one and a small one, hand in hand
        crayon(path(wob((x, 0.87 - h * 0.35), (x, 0.87 - h * 0.8), 5), 0.012), c)
        crayon(path(wob((x, 0.87 - h * 0.35), (x - 0.03, 0.88), 4), 0.011), c)
        crayon(path(wob((x, 0.87 - h * 0.35), (x + 0.03, 0.88), 4), 0.011), c)
        crayon(blob(x, 0.87 - h, 0.03, 0.03) - blob(x, 0.87 - h, 0.02, 0.02), c)
    crayon(path(wob((0.53, 0.74), (0.63, 0.79), 4), 0.01), (0.2, 0.2, 0.25))
    return img


def photo(people):
    img = sheet((0.8, 0.77, 0.68))
    tone = 0.44 + 0.13 * cloud(60) + 0.1 * (0.5 - Y)
    for cx, cy, r in people:
        body = np.maximum(blob(cx, cy + r * 3.4, r * 2.2, r * 2.35), blob(cx, cy + r * 1.1, r * 0.5, r * 0.8))
        tone = tone * (1 - body) + (0.2 + 0.05 * cloud(25)) * body
        head = blob(cx, cy, r * 0.82, r)
        shade = 0.62 - 0.22 * np.clip((X - cx) / r, -1, 1) - 0.06 * np.clip((Y - cy) / r, -1, 1)
        eyes = np.maximum(blob(cx - r * 0.3, cy - r * 0.05, r * 0.16, r * 0.09), blob(cx + r * 0.3, cy - r * 0.05, r * 0.16, r * 0.09))
        shade = shade * (1 - 0.5 * eyes) * (1 - 0.35 * blob(cx, cy + r * 0.5, r * 0.26, r * 0.06))
        tone = tone * (1 - head) + shade * head
        hair = np.clip(blob(cx, cy - r * 0.35, r * 0.95, r * 0.85) - blob(cx, cy + r * 0.25, r * 0.78, r * 0.95), 0, 1)
        tone = tone * (1 - hair) + 0.14 * hair
    # Damp has eaten into the emulsion.
    eaten = np.clip((cloud(28) - 0.32) * 5, 0, 1)
    pic = tone[..., None] * np.array((1.0, 0.86, 0.66))
    pic = pic * (1 - eaten[..., None]) + np.array((0.7, 0.63, 0.48)) * eaten[..., None]
    m = rect(0.07, 0.07, 0.93, 0.86)[..., None]
    return img * (1 - m) + pic * m


def chart():
    img = sheet((0.79, 0.76, 0.64))
    for i in range(17):
        t = 0.1 + i * 0.05
        ink(img, seg((0.1, t), (0.9, t), 0.0022) + seg((t, 0.1), (t, 0.9), 0.0022), (0.3, 0.5, 0.45), 0.55)
    x, y, pts = 0.1, 0.7, []
    while x < 0.72:
        pts.append((x, y))
        x += 0.03
        y = float(np.clip(y - 0.018 + rng.normal(0, 0.05), 0.14, 0.86))
    ink(img, path(pts, 0.008), (0.6, 0.1, 0.08), 0.9)
    typed(img, 0.1, 0.6, 0.045, 0.014)
    return img


def ledger():
    img = sheet((0.76, 0.7, 0.55))
    for y in np.arange(0.12, 0.95, 0.045):
        ink(img, seg((0.05, y), (0.95, y), 0.002), (0.3, 0.4, 0.45), 0.6)
    for x in (0.16, 0.6, 0.78):
        ink(img, seg((x, 0.05), (x, 0.95), 0.003), (0.55, 0.2, 0.16), 0.7)
    for i, y in enumerate(np.arange(0.105, 0.7, 0.045)):           # the entries stop part way down
        scrawl(img, 0.06, 0.12, y, 0.009)
        scrawl(img, 0.18, rng.uniform(0.35, 0.56), y, 0.011)
        scrawl(img, 0.63, 0.72, y, 0.009)
    return img


def sight():
    img = sheet((0.82, 0.8, 0.7))
    y, size = 0.06, 0.2
    for row in range(7):
        n = row + 1 if row < 5 else 6
        gap = size * 0.7
        x = 0.5 - (n * size + (n - 1) * gap) / 2
        for i in range(n):
            u, v = (X - x) / size, (Y - y) / size
            for _ in range(rng.integers(0, 4)):
                u, v = v, 1 - u
            e = ((u > 0) & (u < 1) & (v > 0) & (v < 1)) & ((u < 0.2) | (np.floor(np.clip(v, 0, 0.999) * 5) % 2 == 0))
            ink(img, e.astype(float), (0.1, 0.1, 0.1), 0.92)
            x += size + gap
        y += size + 0.045
        size *= 0.68
    return img


def age(img, heavy):
    """Damp rings, foxing, a dark edge."""
    edge = np.minimum(np.minimum(X, 1 - X), np.minimum(Y, 1 - Y))
    img = img * (0.72 + 0.28 * np.clip(edge / 0.07 + 0.35 * cloud(22), 0, 1))[..., None]
    for _ in range(3):
        cx, cy, r = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(0.15, 0.4)
        d = np.hypot(X - cx, Y - cy) + 0.05 * cloud(35)
        ring = np.exp(-((d - r) / 0.012) ** 2) * 0.5 + (d < r) * 0.22
        img = img * (1 - (ring * heavy)[..., None] * np.array((0.45, 0.6, 0.85)))
    spots = np.clip((cloud(7) - 0.42) * 6, 0, 1) * heavy
    return img * (1 - spots[..., None] * np.array((0.35, 0.5, 0.65)))


def main():
    cells = [form(), letter(), drawing(), photo([(0.5, 0.36, 0.15)]), photo([(0.36, 0.33, 0.115), (0.66, 0.47, 0.085)]), chart(), ledger(), sight()]
    big = np.zeros((S * 2, S * 4, 3))
    for i, c in enumerate(cells):
        c = np.clip(age(c, 0.8), 0, 1).reshape(S, SS, S, SS, 3).mean(axis=(1, 3))
        big[(i // 4) * S:(i // 4 + 1) * S, (i % 4) * S:(i % 4 + 1) * S] = c
    img = bpy.data.images.new("papers", S * 4, S * 2, alpha=False)
    img.pixels.foreach_set(np.dstack([big[::-1], np.ones((S * 2, S * 4))]).astype(np.float32).ravel())
    img.filepath_raw = os.path.abspath(OUT)
    img.file_format = "PNG"
    img.save()
    print("wrote", img.filepath_raw)


main()
