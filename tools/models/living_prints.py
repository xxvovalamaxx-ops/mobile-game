"""Everything flat in the family's living room: the two pictures still hanging,
the photographs, the drawing on the fridge, the road map, the newspaper round
the plates, the coffee label, the radio's dial, the lace, and two small
tiling details (paper grain, weave) that src/shaders/home.gdshader lays over the atlases.

  blender -b --factory-startup -P tools/models/living_prints.py

All of it is drawn here, stroke by stroke, with numpy. Nothing is copied from
anywhere. Writes assets/models/own/living/prints_diff_1k.jpg (an atlas, cells in
CELLS, repeated in src/world/dress_flat_living.gd) and lace_field / lace_edge.
"""
import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "living")
R = np.random.default_rng(1974)
SS = 2      # drawn at twice the size, then averaged down

# x, y, w, h in the 1024 atlas, from the top left
CELLS = {
    "landscape": (0, 0, 512, 384), "ancestor": (512, 0, 256, 320), "family": (768, 0, 256, 192), "children": (768, 192, 192, 192),
    "drawing": (0, 384, 320, 256), "map": (320, 384, 448, 320), "news": (768, 384, 256, 320),
    "label": (0, 704, 512, 128), "dial": (512, 704, 256, 96), "wedding": (0, 832, 160, 192), "house": (160, 832, 144, 176), "spines": (320, 832, 256, 160),
}


def fbm(h, w, cell, octaves=5, rough=0.5):
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        gh, gw = int(h / cell) + 3, int(w / cell) + 3
        g = R.random((gh, gw)).astype(np.float32)
        y, x = np.arange(h) / cell, np.arange(w) / cell
        yi, xi = y.astype(int), x.astype(int)
        fy, fx = y - yi, x - xi
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
        a = g[np.ix_(yi, xi)] * (1 - fx) + g[np.ix_(yi, xi + 1)] * fx
        b = g[np.ix_(yi + 1, xi)] * (1 - fx) + g[np.ix_(yi + 1, xi + 1)] * fx
        out += (a * (1 - fy) + b * fy) * amp
        total += amp
        amp *= rough
        cell = max(cell / 2, 1.0)
    return out / total


def blur(a, r):
    r = int(r)
    if r < 1:
        return a
    k = np.hanning(2 * r + 3)[1:-1]
    k /= k.sum()
    for axis in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (r, r)
        p = np.pad(a, pad, mode="edge")
        a = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), axis, p)
    return a.astype(np.float32)


class Sheet:
    """A picture w by h units, whatever its size in pixels."""

    def __init__(self, cell, colour):
        _, _, self.w, self.h = CELLS[cell]
        self.a = np.empty((self.h * SS, self.w * SS, 3), np.float32)
        self.a[:] = colour
        self.y, self.x = np.mgrid[0:self.h * SS, 0:self.w * SS].astype(np.float32) / SS

    def lay(self, mask, colour):
        mask = np.clip(mask, 0, 1)[..., None]
        self.a = self.a * (1 - mask) + np.asarray(colour, np.float32) * mask

    def oval(self, cx, cy, rx, ry, soft=1.0):
        d = np.sqrt(((self.x - cx) / rx) ** 2 + ((self.y - cy) / ry) ** 2)
        return np.clip((1 - d) * min(rx, ry) / soft + 0.5, 0, 1)

    def poly(self, pts, soft=0):
        inside = np.zeros(self.x.shape, bool)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if y0 == y1:
                continue
            cross = (self.y > min(y0, y1)) & (self.y <= max(y0, y1)) & (self.x < (self.y - y0) * (x1 - x0) / (y1 - y0) + x0)
            inside ^= cross
        m = inside.astype(np.float32)
        return blur(m, soft * SS) if soft else m

    def line(self, pts, width, wax=0.0, wobble=0.0):
        """Mask of a stroke. `wax`: how much the paper's tooth shows through."""
        m = np.zeros(self.x.shape, np.float32)
        pts = [(x + R.normal(0, wobble) if wobble else x, y + R.normal(0, wobble) if wobble else y) for x, y in pts]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            r = width * 0.5 + 1.5
            ya, yb = int(max((min(y0, y1) - r) * SS, 0)), int((max(y0, y1) + r) * SS) + 1
            xa, xb = int(max((min(x0, x1) - r) * SS, 0)), int((max(x0, x1) + r) * SS) + 1
            X, Y = self.x[ya:yb, xa:xb], self.y[ya:yb, xa:xb]
            if X.size == 0:
                continue
            dx, dy = x1 - x0, y1 - y0
            t = np.clip(((X - x0) * dx + (Y - y0) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
            d = np.hypot(X - x0 - t * dx, Y - y0 - t * dy)
            m[ya:yb, xa:xb] = np.maximum(m[ya:yb, xa:xb], np.clip(width * 0.5 - d + 0.5, 0, 1))
        if wax:
            tooth = fbm(*self.x.shape, 3 * SS, 2)
            m = m * np.clip((tooth - 0.5 + (1 - wax) * 0.5) * 5 + 0.5, 0, 1)
        return m

    def dabs(self, count, size, turn, jitter):
        """Repaint the sheet with brush strokes that pick up what is under them."""
        src = blur(self.a, 2)
        H, W = self.x.shape
        for _ in range(count):
            cx, cy = R.integers(0, W), R.integers(0, H)
            ang = turn(cx / SS, cy / SS) + R.normal(0, 0.35)
            ln, wd = size * SS * R.uniform(0.7, 1.5), size * SS * R.uniform(0.2, 0.4)
            r = int(ln) + 1
            ya, yb, xa, xb = max(cy - r, 0), min(cy + r, H), max(cx - r, 0), min(cx + r, W)
            Y, X = np.mgrid[ya:yb, xa:xb]
            u = (X - cx) * np.cos(ang) + (Y - cy) * np.sin(ang)
            v = -(X - cx) * np.sin(ang) + (Y - cy) * np.cos(ang)
            m = np.clip((1 - np.sqrt((u / ln) ** 2 + (v / wd) ** 2)) * 3, 0, 1) * (0.72 + 0.28 * np.sin(v * 2.4 + u * 0.05))
            c = src[cy, cx] * (1 + R.normal(0, jitter, 3) * 0.5 + R.normal(0, jitter))
            self.a[ya:yb, xa:xb] = self.a[ya:yb, xa:xb] * (1 - m[..., None]) + c * m[..., None]

    def age(self, yellow=0.25, spots=0.4, edge=0.3):
        H, W = self.x.shape
        n = fbm(H, W, 60 * SS, 5)
        stain = np.clip((n - 0.55) * 6, 0, 1) * spots
        self.lay(stain * 0.5, (0.42, 0.33, 0.2))
        ring = np.clip(1 - np.abs(n - 0.57) * 60, 0, 1) * spots
        self.lay(ring * 0.5, (0.3, 0.22, 0.12))
        near = np.minimum(np.minimum(self.x, self.w - self.x) / self.w, np.minimum(self.y, self.h - self.y) / self.h)
        self.lay(np.clip(1 - near * 9 + (n - 0.5), 0, 1) * edge, (0.35, 0.27, 0.16))
        self.a *= np.asarray([1, 1 - yellow * 0.12, 1 - yellow * 0.42], np.float32)
        self.a *= (0.93 + 0.14 * fbm(H, W, 4, 2))[..., None]

    def crease(self, x=None, y=None, k=0.35):
        d = np.abs(self.x - x) if x is not None else np.abs(self.y - y)
        self.lay(np.clip(1.2 - d, 0, 1) * k, (0.95, 0.93, 0.86))
        self.lay(np.clip(1.6 - np.abs(d - 2.2), 0, 1) * k * 0.4, (0.2, 0.17, 0.12))


GLYPH = {
    "A": "0,6 2,0 4,6|1,4 3,4", "B": "0,0 0,6 3,6 4,5 3,3 0,3|0,0 3,0 4,1.5 3,3", "C": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5", "D": "0,0 0,6 2.5,6 4,4 4,2 2.5,0 0,0",
    "E": "4,0 0,0 0,6 4,6|0,3 3,3", "F": "4,0 0,0 0,6|0,3 3,3", "G": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5 4,3 2.5,3", "H": "0,0 0,6|4,0 4,6|0,3 4,3", "I": "2,0 2,6",
    "K": "0,0 0,6|4,0 0,3.5|1.3,2.6 4,6", "L": "0,0 0,6 4,6", "M": "0,6 0,0 2,3 4,0 4,6", "N": "0,6 0,0 4,6 4,0", "O": "1,0 0,1 0,5 1,6 3,6 4,5 4,1 3,0 1,0",
    "P": "0,6 0,0 3,0 4,1.5 3,3 0,3", "R": "0,6 0,0 3,0 4,1.5 3,3 0,3|2,3 4,6", "S": "4,1 3,0 1,0 0,1 1,2.7 3,3.3 4,5 3,6 1,6 0,5", "T": "0,0 4,0|2,0 2,6",
    "U": "0,0 0,5 1,6 3,6 4,5 4,0", "V": "0,0 2,6 4,0", "W": "0,0 1,6 2,2 3,6 4,0", "Y": "0,0 2,3 4,0|2,3 2,6", "Z": "0,0 4,0 0,6 4,6", "1": "1,1 2,0 2,6", "0": "1,0 0,1 0,5 1,6 3,6 4,5 4,1 3,0 1,0",
    "2": "0,1 1,0 3,0 4,1.5 0,6 4,6", "5": "4,0 0,0 0,2.5 3,2.5 4,4 3,6 0,6", "6": "3,0 1,1 0,4 1,6 3,6 4,4.5 3,3 0,4", "8": "2,0 0,1.5 4,4.5 2,6 0,4.5 4,1.5 2,0", "4": "3,6 3,0 0,4 4,4",
}


def write(s, text, x, y, size, width, colour, k=1.0, space=1.45):
    for ch in text:
        for part in GLYPH.get(ch, "").split("|"):
            if part:
                pts = [tuple(float(q) for q in p.split(",")) for p in part.split()]
                s.lay(s.line([(x + px * size / 6, y + py * size / 6) for px, py in pts], width) * k, colour)
        x += size * space * 4 / 6
    return x


# ---------------------------------------------------------------- the pictures

def landscape():
    """The bought-with-the-frame kind: a pond, a track and firs."""
    s = Sheet("landscape", (0.6, 0.62, 0.55))
    H, W = s.x.shape
    t = np.clip(s.y / 190, 0, 1)[..., None]
    s.a = (1 - t) * np.array([0.42, 0.5, 0.52]) + t * np.array([0.82, 0.74, 0.55])
    s.lay(np.clip((fbm(H, W, 90 * SS, 5) - 0.5) * 5, 0, 1) * np.clip(1 - s.y / 170, 0, 1), (0.86, 0.8, 0.68))
    for base, amp, col in ((168, 60, (0.46, 0.5, 0.5)), (188, 46, (0.33, 0.39, 0.33)), (206, 30, (0.24, 0.3, 0.2))):
        edge = base - amp * (fbm(1, W, 110 * SS, 4)[0] - 0.35)
        s.lay((s.y > edge[None, :]).astype(np.float32), col)
    ground = np.clip((s.y - 214) / 6, 0, 1)
    s.lay(ground, (0.36, 0.36, 0.17))
    s.lay(ground * np.clip((fbm(H, W, 40 * SS, 4) - 0.45) * 4, 0, 1), (0.5, 0.44, 0.2))
    s.lay(s.oval(175, 262, 120, 22, 6), (0.55, 0.58, 0.5))
    s.lay(s.oval(150, 268, 80, 9, 5), (0.78, 0.74, 0.58))
    s.lay(s.poly([(330, 384), (440, 384), (352, 262), (338, 222), (330, 222), (326, 262)], 3), (0.62, 0.52, 0.33))
    for x, base, tall in [(60, 262, 170), (28, 285, 210), (98, 250, 120), (440, 268, 190), (478, 290, 235), (404, 250, 120), (250, 226, 60), (268, 228, 74), (286, 226, 50)]:
        s.lay(s.line([(x, base), (x, base - tall)], tall * 0.03), (0.16, 0.12, 0.08))
        for k in range(int(tall * 0.9)):
            f = R.random()
            half = tall * 0.2 * (1 - f) + 1.5
            px, py = x + R.uniform(-half, half), base - tall * (0.12 + 0.88 * f)
            shade = R.uniform(0.6, 1.25) * (1.25 if px < x else 0.8)
            s.lay(s.oval(px, py, 6 * (1.15 - f), 2.6, 2) * 0.9 if tall > 90 else s.oval(px, py, 3, 2, 2), np.array([0.15, 0.2, 0.1]) * shade)
    s.dabs(9000, 4.5, lambda x, y: 0.1 if y > 215 or y < 150 else 1.2, 0.07)
    s.a *= 0.78
    s.age(0.5, 0.35, 0.5)
    return s


def person(s, x, foot, tall, coat, wide=1.0, skin=0.72, hair=0.2, skirt=False, soft=2.0):
    """Somebody seen through a cheap lens a long time ago."""
    head = tall * 0.075
    top = foot - tall
    sh = tall * 0.125 * wide
    hem = foot - tall * (0.28 if skirt else 0.45)
    if not skirt:
        s.lay(s.poly([(x - sh * 0.7, hem - 4), (x + sh * 0.7, hem - 4), (x + sh * 0.62, foot), (x + sh * 0.1, foot), (x, hem + 8), (x - sh * 0.1, foot), (x - sh * 0.62, foot)], 1), (coat * 0.6,) * 3)
    else:
        s.lay(s.poly([(x - sh * 0.35, hem), (x - sh * 0.1, hem), (x - sh * 0.12, foot), (x - sh * 0.33, foot)], 1) + s.poly([(x + sh * 0.35, hem), (x + sh * 0.1, hem), (x + sh * 0.12, foot), (x + sh * 0.33, foot)], 1), (skin * 0.75,) * 3)
    neck = top + head * 2.3
    s.lay(s.poly([(x - sh * 0.4, neck), (x + sh * 0.4, neck), (x + sh, neck + tall * 0.05), (x + sh * (1.15 if skirt else 0.8), hem), (x - sh * (1.15 if skirt else 0.8), hem), (x - sh, neck + tall * 0.05)], soft), (coat,) * 3)
    for side in (-1, 1):
        s.lay(s.line([(x + side * sh * 0.95, neck + tall * 0.07), (x + side * sh * 1.15, neck + tall * 0.2), (x + side * sh * 0.95, neck + tall * 0.34)], tall * 0.055), (coat * 0.82,) * 3)
    s.lay(s.poly([(x - sh * 0.18, neck - 2), (x + sh * 0.18, neck - 2), (x, neck + tall * 0.09)], 1), (0.85,) * 3)
    cy = top + head * 1.15
    s.lay(s.oval(x, cy + head * 0.75, head * 0.42, head * 0.8, 1.5), (skin * 0.7,) * 3)
    s.lay(s.oval(x, cy - head * 0.22, head * (1.1 if skirt else 0.98), head * 1.12, 1.5), (hair,) * 3)
    if skirt:
        s.lay(s.oval(x, cy + head * 0.35, head * 1.08, head * 0.8, 2), (hair,) * 3)
    s.lay(s.oval(x, cy + head * 0.1, head * 0.74, head * 0.98, 2), (skin,) * 3)
    s.lay(s.oval(x + head * 0.35, cy + head * 0.2, head * 0.35, head * 0.75, 4) * 0.35, (skin * 0.6,) * 3)
    for side in (-1, 1):
        s.lay(s.oval(x + side * head * 0.29, cy, head * 0.15, head * 0.09, 1.5) * 0.8, (0.2,) * 3)
    s.lay(s.oval(x, cy + head * 0.52, head * 0.24, head * 0.06, 1.2) * 0.6, (0.3,) * 3)
    s.lay(s.oval(x + head * 0.05, cy + head * 0.26, head * 0.08, head * 0.12, 1.5) * 0.35, (0.35,) * 3)


def develop(s, grain=0.1, fade=0.35, tone=(1.0, 0.9, 0.72), border=7):
    H, W = s.x.shape
    s.a = blur(s.a, 1)
    s.a = s.a * (1 + (fbm(H, W, 2, 2)[..., None] - 0.5) * grain * 4)
    s.a = s.a * (1 - fade) + 0.62 * fade
    s.a *= np.asarray(tone, np.float32)
    if border:
        near = np.minimum(np.minimum(s.x, s.w - s.x), np.minimum(s.y, s.h - s.y))
        s.lay(np.clip(border - near, 0, 1), (0.84, 0.78, 0.64))
    s.age(0.35, 0.55, 0.3)


def scene(s, ground):
    H, W = s.x.shape
    s.lay(np.clip((fbm(H, W, 34 * SS, 5) - 0.42) * 3, 0, 1), (0.42,) * 3)
    s.lay(np.clip((fbm(H, W, 12 * SS, 4) - 0.55) * 5, 0, 1) * (s.y < ground), (0.72,) * 3)
    s.lay(np.clip((s.y - ground) / 3, 0, 1), (0.5,) * 3)
    s.lay(np.clip((s.y - ground) / 3, 0, 1) * np.clip((fbm(H, W, 8 * SS, 3) - 0.5) * 4, 0, 1), (0.38,) * 3)


def family():
    s = Sheet("family", (0.6,) * 3)
    scene(s, 138)
    person(s, 88, 180, 146, 0.22, 1.1, hair=0.14)
    person(s, 132, 180, 134, 0.5, 0.95, skirt=True, hair=0.24)
    person(s, 172, 180, 104, 0.36, 0.95, hair=0.4)
    person(s, 110, 182, 74, 0.78, 1.1, skin=0.8, hair=0.1)       # the small one, in front, in white
    develop(s)
    return s


def children():
    s = Sheet("children", (0.55,) * 3)
    scene(s, 60)
    person(s, 76, 330, 300, 0.4, 1.0, hair=0.36)
    person(s, 134, 330, 236, 0.78, 1.1, hair=0.5)
    develop(s, border=0)
    return s


def wedding():
    s = Sheet("wedding", (0.45,) * 3)
    scene(s, 150)
    person(s, 58, 182, 152, 0.14, 1.05, hair=0.12)
    person(s, 98, 182, 140, 0.86, 1.05, skirt=True, hair=0.22)
    s.lay(s.oval(97, 58, 26, 34, 8) * 0.35, (0.9,) * 3)
    s.lay(s.oval(80, 104, 12, 10, 4), (0.88,) * 3)
    develop(s, tone=(1.0, 0.88, 0.68), border=0)
    return s


def house():
    """Where they came from, or where they meant to go."""
    s = Sheet("house", (0.66,) * 3)
    scene(s, 122)
    s.lay(s.poly([(30, 134), (30, 84), (102, 80), (102, 136)], 1), (0.74,) * 3)
    s.lay(s.poly([(102, 136), (102, 80), (122, 92), (122, 130)], 1), (0.46,) * 3)
    s.lay(s.poly([(22, 86), (46, 48), (92, 45), (110, 82)], 1), (0.24,) * 3)
    s.lay(s.poly([(78, 48), (78, 32), (88, 32), (88, 48)], 1), (0.4,) * 3)
    for x in (40, 84):
        s.lay(s.poly([(x, 98), (x + 11, 98), (x + 11, 113), (x, 113)], 1), (0.16,) * 3)
    s.lay(s.poly([(61, 134), (61, 101), (74, 101), (74, 134)], 1), (0.2,) * 3)
    for x in range(4, 144, 9):
        s.lay(s.line([(x, 146), (x + 1, 128)], 2.2), (0.8,) * 3)
    s.lay(s.line([(0, 136), (144, 133)], 1.8), (0.8,) * 3)
    s.lay(s.oval(16, 74, 26, 40, 12), (0.22,) * 3)
    develop(s, border=0)
    return s


def ancestor():
    s = Sheet("ancestor", (0.13, 0.11, 0.08))
    s.lay(s.oval(118, 130, 110, 130, 90) * 0.8, (0.27, 0.23, 0.15))
    s.lay(s.poly([(20, 320), (46, 226), (98, 196), (158, 196), (210, 226), (238, 320)], 5), (0.09, 0.08, 0.075))
    s.lay(s.poly([(98, 200), (128, 232), (158, 200), (150, 188), (106, 188)], 3), (0.62, 0.57, 0.45))
    s.lay(s.oval(128, 226, 7, 9, 2), (0.45, 0.34, 0.14))
    s.lay(s.oval(128, 176, 21, 34, 5), (0.4, 0.28, 0.18))
    s.lay(s.oval(128, 112, 57, 62, 5), (0.17, 0.13, 0.1))
    s.lay(s.oval(128, 128, 41, 54, 5), (0.62, 0.46, 0.33))
    s.lay(s.oval(152, 134, 26, 50, 18) * 0.75, (0.3, 0.2, 0.13))
    s.lay(s.oval(110, 112, 22, 20, 16) * 0.5, (0.8, 0.63, 0.47))
    for x, k in ((111, 1.0), (145, 0.9)):
        s.lay(s.oval(x, 121, 11, 7, 6) * 0.7, (0.27, 0.18, 0.12))
        s.lay(s.oval(x, 122, 6.5, 3, 1.5) * k, (0.56, 0.5, 0.42))
        s.lay(s.oval(x + 0.5, 122, 3, 3, 1.2) * k, (0.06, 0.05, 0.04))
        s.lay(s.line([(x - 11, 110), (x, 106), (x + 11, 110)], 3) * 0.7, (0.2, 0.14, 0.1))
    s.lay(s.line([(131, 118), (136, 142), (126, 147)], 4) * 0.5, (0.34, 0.22, 0.14))
    s.lay(s.oval(128, 161, 13, 3, 2) * 0.85, (0.38, 0.18, 0.13))
    s.dabs(4200, 3.2, lambda x, y: np.arctan2(y - 130, x - 128) + 1.57, 0.05)
    s.age(0.5, 0.2, 0.0)
    return s


def drawing():
    """Wax crayon, by somebody about five. Four people, one very small."""
    s = Sheet("drawing", (0.88, 0.85, 0.75))
    scribble = lambda x0, y0, x1, y1, n, col, w=5.0: s.lay(s.line([(x0 + (x1 - x0) * (k / n) + R.normal(0, 1.2), (y0 if k % 2 else y1) + R.normal(0, 2.5)) for k in range(n + 1)], w, 0.75), col)
    red, blue, green, yellow, brown, black = (0.72, 0.13, 0.1), (0.13, 0.22, 0.55), (0.18, 0.43, 0.15), (0.88, 0.66, 0.1), (0.4, 0.22, 0.1), (0.12, 0.1, 0.1)
    scribble(8, 222, 312, 244, 74, green, 4.5)
    s.lay(s.line([(20 + 17 * np.cos(a), 14 + 17 * np.sin(a)) for a in np.linspace(0, 6.6, 24)], 5, 0.6, 0.8), yellow)
    scribble(8, 8, 32, 26, 14, yellow)
    for a in (0.1, 0.5, 0.9, 1.35):
        s.lay(s.line([(20 + 30 * np.cos(a), 14 + 30 * np.sin(a)), (20 + 58 * np.cos(a), 14 + 58 * np.sin(a))], 4.5, 0.6, 1.2), yellow)
    s.lay(s.line([(236, 222), (234, 130), (304, 128), (306, 222)], 5, 0.65, 1.2), brown)
    s.lay(s.line([(224, 134), (268, 92), (315, 131)], 5.5, 0.6, 1.2), red)
    s.lay(s.line([(262, 222), (262, 184), (282, 183), (283, 222)], 4.5, 0.6, 1), blue)
    s.lay(s.line([(246, 150), (246, 166), (262, 166), (262, 150), (246, 150)], 3.5, 0.6, 0.8), black)

    def figure(x, foot, tall, col, dress):
        r = tall * 0.15
        hy = foot - tall + r
        s.lay(s.line([(x + r * np.cos(a), hy + r * np.sin(a)) for a in np.linspace(0.2, 6.7, 18)], 4, 0.55, 0.7), black)
        for side in (-1, 1):
            s.lay(s.oval(x + side * r * 0.38, hy - r * 0.15, 1.9, 2.2, 1), black)
        s.lay(s.line([(x - r * 0.5, hy + r * 0.3), (x, hy + r * 0.62), (x + r * 0.5, hy + r * 0.28)], 2.6, 0.4, 0.3), red)
        body, hip = hy + r, foot - tall * 0.3
        if dress:
            s.lay(s.line([(x, body), (x - tall * 0.17, hip), (x + tall * 0.17, hip), (x, body)], 4.5, 0.6, 0.8), col)
            scribble(x - tall * 0.1, body + tall * 0.1, x + tall * 0.1, hip - 2, 9, col, 4)
        else:
            s.lay(s.line([(x - tall * 0.09, body), (x - tall * 0.09, hip), (x + tall * 0.09, hip), (x + tall * 0.09, body), (x - tall * 0.09, body)], 4.5, 0.6, 0.8), col)
            scribble(x - tall * 0.07, body + 2, x + tall * 0.07, hip - 2, 8, col, 4)
        for side in (-1, 1):
            s.lay(s.line([(x + side * tall * 0.07, hip), (x + side * tall * 0.08, foot), (x + side * tall * 0.15, foot)], 4, 0.55, 0.7), black)
        return x, body + tall * 0.12, tall
    folk = [figure(60, 226, 138, blue, False), figure(118, 226, 122, red, True), figure(158, 228, 52, yellow, True), figure(196, 226, 92, green, False)]
    for (xa, ya, ta), (xb, yb, tb) in zip(folk, folk[1:]):        # all holding hands
        mid = ((xa + ta * 0.15 + xb - tb * 0.15) / 2, max(ya, yb) + 12)
        s.lay(s.line([(xa + ta * 0.08, ya), mid], 3.6, 0.55, 0.6) + s.line([mid, (xb - tb * 0.08, yb)], 3.6, 0.55, 0.6), black)
    s.lay(s.line([(152, 172), (158, 160), (164, 172)], 3, 0.5, 0.5), brown)
    s.crease(y=128, k=0.3)
    s.age(0.35, 0.5, 0.35)
    return s


def road_map():
    s = Sheet("map", (0.83, 0.8, 0.68))
    H, W = s.x.shape
    n = fbm(H, W, 80 * SS, 5)
    s.lay(np.clip((n - 0.54) * 30, 0, 1) * 0.75, (0.62, 0.7, 0.5))
    walk = lambda x, y, a, steps, bend, step=9: [(x := x + step * np.cos(a := a + R.normal(0, bend)), y := y + step * np.sin(a)) for _ in range(steps)]
    s.lay(s.line(walk(0, 210, -0.2, 62, 0.22), 6), (0.55, 0.68, 0.74))
    for _ in range(26):
        s.lay(s.line(walk(R.uniform(0, 448), R.uniform(0, 320), R.uniform(0, 6.3), R.integers(8, 30), 0.25), 1.2) * 0.75, (0.45, 0.4, 0.33))
    for _ in range(6):
        road = walk(R.uniform(40, 400), R.choice([0, 320]), R.choice([1.57, -1.57]), 40, 0.13)
        s.lay(s.line(road, 4.4), (0.35, 0.28, 0.2))
        s.lay(s.line(road, 2.6), (0.85, 0.7, 0.35))
    for _ in range(30):
        x, y = R.uniform(12, 430), R.uniform(12, 306)
        s.lay(s.oval(x, y, 2.4, 2.4, 1), (0.3, 0.25, 0.2))
        write(s, "".join(R.choice(list("ABDEGHKLMNORSTUV"), R.integers(4, 8))), x + 5, y - 3, 6, 1.0, (0.18, 0.15, 0.13), 0.85)
    write(s, "SHEET 12", 372, 306, 8, 1.3, (0.2, 0.17, 0.14))
    for x in range(56, 448, 56):
        s.crease(x=x + R.uniform(-1, 1), k=0.4)
    for y in (107, 213):
        s.crease(y=y, k=0.5)
    # The road they meant to take, gone over and over in red pencil, and round what is at the end of it.
    way = [(96, 262), (128, 240), (150, 206), (188, 190), (214, 160), (262, 150), (292, 112), (338, 96), (366, 58)]
    for _ in range(4):
        s.lay(s.line(way, 2.6, 0.45, 1.3) * 0.85, (0.72, 0.08, 0.06))
    for r in (12, 13.5):
        s.lay(s.line([(374 + r * np.cos(a), 46 + r * 0.85 * np.sin(a)) for a in np.linspace(0, 6.9, 22)], 2.2, 0.4, 0.7), (0.72, 0.08, 0.06))
    s.age(0.3, 0.45, 0.35)
    return s


def news():
    s = Sheet("news", (0.7, 0.66, 0.54))
    write(s, "THE COURIER", 22, 13, 18, 2.6, (0.12, 0.11, 0.1), space=1.62)
    s.lay(s.line([(12, 38), (244, 38)], 1.4), (0.15, 0.13, 0.12))
    write(s, "STAY INDOORS", 13, 48, 23, 4.2, (0.1, 0.09, 0.08), space=1.24)
    s.lay(s.poly([(94, 84), (244, 84), (244, 176), (94, 176)]), (0.42, 0.4, 0.34))
    m = np.clip((fbm(*s.x.shape, 20 * SS, 4) - 0.45) * 4, 0, 1) * s.poly([(94, 84), (244, 84), (244, 176), (94, 176)])
    s.lay(m, (0.2, 0.19, 0.17))
    for col, top in ((12, 84), (94, 184), (172, 184)):
        for y in np.arange(top, 312, 5.4):
            x = col
            while x < col + 70:
                w = min(R.uniform(4, 15), col + 72 - x)
                s.lay(s.line([(x + 1, y), (x + w, y)], 1.9) * R.uniform(0.55, 0.85), (0.22, 0.2, 0.18))
                x += w + 3
            if R.random() < 0.1:
                continue
    s.age(0.6, 0.4, 0.5)
    return s


def label():
    s = Sheet("label", (0.42, 0.1, 0.06))
    for y in (10, 118):
        s.lay(s.line([(0, y), (512, y)], 5), (0.74, 0.58, 0.26))
    for cx in (128, 384):
        s.lay(s.oval(cx, 64, 88, 44, 1.5), (0.8, 0.7, 0.47))
        s.lay(s.oval(cx, 64, 82, 39, 1.5), (0.17, 0.09, 0.05))
        write(s, "COFFEE", cx - 60, 50, 25, 4.6, (0.86, 0.75, 0.5), space=1.28)
        write(s, "500 G", cx - 20, 84, 9, 1.8, (0.8, 0.66, 0.38), space=1.6)
        write(s, "FRESH ROAST", cx - 38, 36, 7, 1.4, (0.8, 0.66, 0.38), space=1.55)
    H, W = s.x.shape
    s.lay(np.clip((fbm(H, W, 26 * SS, 5) - 0.6) * 9, 0, 1), (0.23, 0.12, 0.06))
    s.lay(np.clip((fbm(H, W, 7 * SS, 3) - 0.68) * 9, 0, 1), (0.42, 0.38, 0.32))
    s.age(0.2, 0.3, 0.2)
    return s


def dial():
    s = Sheet("dial", (0.72, 0.62, 0.38))
    s.lay(np.clip(np.abs(s.y - 48) / 60, 0, 1) * 0.5, (0.4, 0.3, 0.15))
    for row, words in ((14, ["OSLO", "BERN", "PRAHA", "WIEN"]), (36, ["LUBLIN", "PARIS", "MINSK", "RIGA"]), (58, ["BRNO", "TALLIN", "LUND", "GRAZ"])):
        x = 12
        for w in words:
            x = write(s, w, x, row, 8, 1.3, (0.16, 0.07, 0.04), space=1.5) + 14
    for x in np.arange(10, 248, 6.0):
        s.lay(s.line([(x, 78), (x, 84 if int(x) % 30 else 89)], 1.1), (0.16, 0.07, 0.04))
    s.lay(s.line([(168, 4), (168, 92)], 2), (0.6, 0.08, 0.05))
    s.age(0.2, 0.3, 0.6)
    return s


def spines():
    s = Sheet("spines", (0.2, 0.17, 0.13))
    x = 0
    for col in ((0.36, 0.13, 0.1), (0.16, 0.22, 0.2), (0.45, 0.36, 0.22), (0.13, 0.15, 0.24), (0.3, 0.24, 0.17), (0.42, 0.2, 0.12), (0.2, 0.25, 0.15), (0.5, 0.44, 0.32)):
        s.lay(s.poly([(x, 0), (x + 32, 0), (x + 32, 160), (x, 160)]), col)
        for y in (14, 20, 132, 138):
            s.lay(s.line([(x + 3, y), (x + 29, y)], 1.4), (0.62, 0.5, 0.25))
        s.lay(s.poly([(x + 9, 40), (x + 23, 40), (x + 23, 108), (x + 9, 108)]) * 0.5, (0.62, 0.52, 0.32))
        s.lay(np.clip(1 - np.abs(s.x - x) / 2.5, 0, 1) * 0.8, (0.05, 0.04, 0.03))
        x += 32
    s.age(0.4, 0.5, 0.4)
    return s


def save(a, name, kind="JPEG", alpha=None):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    im.colorspace_settings.name = "sRGB"
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(a, 0, 1)
    if alpha is not None:
        px[..., 3] = np.clip(alpha, 0, 1)
        im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(px[::-1].ravel())
    im.file_format = kind
    im.filepath_raw = os.path.join(OUT, name + (".jpg" if kind == "JPEG" else ".png"))
    im.save(quality=92) if kind == "JPEG" else im.save()
    print("saved", im.filepath_raw, os.path.getsize(im.filepath_raw) // 1024, "KB")


def down(a):
    h, w = a.shape[:2]
    return a.reshape(h // SS, SS, w // SS, SS, *a.shape[2:]).mean((1, 3))


# ---------------------------------------------------------------- lace

def lace():
    """Machine lace: a knotted net with roses, and a scalloped edge.
    lace_field repeats every 0.30 m both ways; lace_edge is 0.30 by 0.15, hem at the bottom."""
    size, S = 512, 2
    N = size * S
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / S
    cell = size / 34.0

    def net(px, py):
        u, v = (px + py) / cell, (px - py) / cell
        d = np.minimum(np.abs(u - np.round(u)), np.abs(v - np.round(v))) * cell
        return d < 1.5

    def wrap(cx, cy, h=size):
        return (x - cx + size / 2) % size - size / 2, (y - cy + h / 2) % h - h / 2

    def rose(cx, cy, r, petals=6, h=size):
        dx, dy = wrap(cx, cy, h)
        d, a = np.hypot(dx, dy) / r, np.arctan2(dy, dx)
        rim = 0.72 + 0.28 * np.abs(np.cos(a * petals / 2))
        solid = d < rim
        holes = (np.abs(np.sin(a * petals / 2)) < 0.17) & (d > 0.3) | (np.abs(d - 0.3) < 0.05) | (d < 0.1)
        return solid & ~holes

    def leaf(cx, cy, ln, ang, h=size):
        dx, dy = wrap(cx, cy, h)
        u, v = dx * np.cos(ang) + dy * np.sin(ang), -dx * np.sin(ang) + dy * np.cos(ang)
        w = 0.32 * ln * np.sqrt(np.clip(1 - (u / ln * 2) ** 2, 0, 1))
        return (np.abs(v) < w) & (np.abs(v) > 1.4)

    m = net(x, y)
    for cx, cy, r in ((128, 128, 58), (384, 384, 58)):
        m |= rose(cx, cy, r)
        for k in range(6):
            a = k * np.pi / 3 + 0.5
            m |= leaf(cx + np.cos(a) * r * 1.5, cy + np.sin(a) * r * 1.5, r * 0.9, a)
    for cx, cy in ((384, 128), (128, 384)):
        m |= rose(cx, cy, 25, 5)
        for k in range(4):
            a = k * np.pi / 2
            m |= leaf(cx + np.cos(a) * 46, cy + np.sin(a) * 46, 32, a)
    thread = fbm(N, N, 5, 3)

    def cloth(mask):
        k = blur(mask.astype(np.float32), 1)
        tone = 0.72 + 0.24 * thread + 0.1 * k
        col = np.stack([tone * 0.93, tone * 0.87, tone * 0.72], -1)
        return down(col), down(k)
    c, a = cloth(m)
    save(c, "lace_field", "PNG", a)

    # The edge: 512 by 256, y from the net (0) to the tips of the scallops (256).
    y, x = y[:N // 2], x[:N // 2]
    thread = thread[:N // 2]
    wave = size / 8.0
    tip = 236 - 34 * np.abs(((x / wave) % 1.0) * 2 - 1) ** 2.2
    m = net(x, y) & (y < 150)
    m |= (np.abs(y - 96) < 5) | (np.abs(y - 150) < 6)
    for k in range(4):
        cx = 64 + k * 128
        m |= rose(cx, 122, 23, 8, 100000)
    for k in range(8):
        cx = (k + 0.5) * wave
        dx = (x - cx + size / 2) % size - size / 2
        d = np.hypot(dx, y - 176)
        fan = (d < 58) & (y > 150)
        spokes = np.abs(np.sin(np.arctan2(y - 150, dx) * 7)) < 0.42
        m |= fan & (spokes | (np.abs(d - 24) < 4) | (np.abs(d - 42) < 3.4))
    m &= y < tip
    m |= (np.abs(y - tip + 3.5) < 3.5)
    c, a = cloth(m)
    save(c, "lace_edge", "PNG", a)


# ---------------------------------------------------------------- what the atlases are too coarse for

def ring_noise(n, lo, hi):
    """Noise that repeats without a seam, with detail between `lo` and `hi` waves per tile."""
    f = np.fft.fft2(R.normal(size=(n, n)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n))
    f *= np.exp(-((np.log(np.maximum(k, 0.5)) - np.log(np.sqrt(lo * hi))) / np.log(np.sqrt(hi / lo))) ** 2)
    a = np.fft.ifft2(f).real
    return (a / a.std()).astype(np.float32)


def detail(h, name, slope):
    """Red and green lean, blue the height: one read gives all three."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * slope
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * slope
    save(np.stack([0.5 - gx * 0.5, 0.5 + gy * 0.5, np.clip(0.5 + h * 0.16, 0, 1)], -1), name, "PNG")


def details():
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    grain = ring_noise(n, 30, 160) * 0.7 + ring_noise(n, 5, 24) * 0.45
    pits = np.minimum(ring_noise(n, 40, 90) + 1.3, 0) * 1.4
    detail(grain + pits, "detail_grain", 0.22)
    t = n / 64.0
    drift = ring_noise(n, 2, 9) * 0.9
    warp_, weft = np.cos((x + drift) / t * 2 * np.pi), np.cos((y + np.roll(drift, 90, 0)) / t * 2 * np.pi)
    over = np.sign(np.sin((x + drift) / t * np.pi) * np.sin((y + drift) / t * np.pi))
    detail((np.where(over > 0, warp_, weft) * 1.1 + ring_noise(n, 20, 120) * 0.55), "detail_weave", 0.2)


atlas = np.full((1024, 1024, 3), 0.3, np.float32)
for name, draw in (("landscape", landscape), ("ancestor", ancestor), ("family", family), ("children", children), ("drawing", drawing), ("map", road_map),
                   ("news", news), ("label", label), ("dial", dial), ("wedding", wedding), ("house", house), ("spines", spines)):
    x_, y_, w_, h_ = CELLS[name]
    atlas[y_:y_ + h_, x_:x_ + w_] = np.clip(down(draw().a), 0, 1)
save(atlas, "prints_diff_1k")
lace()
details()
