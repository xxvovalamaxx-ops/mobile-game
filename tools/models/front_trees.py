"""The trees round the clinic's yard: birch and lime, bare and wet, a few leaves still on them.

    python tools/models/front_trees.py

Grown, not drawn: a trunk that leaned after the light, boughs from it, twigs from those. Two of each kind stand
near enough to walk round; pictures of others, taken from the side, make the forest in the mist.
Writes assets/models/own/front/: trees.glb and forest.png (four cells across: three trees, then two bushes).
Vertex colour: r moss, g wet, b tone, a sky it sees. Leaves are cut from the corridor's sheet of leaves.
"""
import math
import os

import numpy as np

import front_kit as kit
from front_kit import n3, smooth

TAU = math.tau
UP = np.array([0.0, 1.0, 0.0])


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


class Tree:
    """Limbs as (points, radii, level), and leaves as (place, tip, face, size)."""

    def __init__(self, seed, high, thick, kind, low, reach, lean, dense=1.0, leafy=1.0):
        self.leafy = leafy
        self.rng = np.random.default_rng(seed)
        self.kind, self.high, self.thick = kind, high, thick
        self.limbs, self.leaves, self.dense = [], [], dense
        r = self.rng
        n = 46
        f = np.linspace(0, 1, n) ** 1.25
        a = r.uniform(0, TAU)
        s = f * high
        wob = 0.05 * high * 0.12
        q = np.stack([lean[0] * high * f ** 1.5 + wob * (n3(s, seed, 0, 1.6, seed) - n3(0, seed, 0, 1.6, seed)), s - 0.12, lean[1] * high * f ** 1.5 + wob * (n3(s, seed, 7, 1.7, seed) - n3(0, seed, 7, 1.7, seed))], 1)
        rad = thick * (1 - 0.92 * f) ** 0.85 + 0.006
        self.limbs.append((q, rad, 0))
        count = int((15 if kind == "birch" else 13) * (1 + 0.8 * (dense - 1)))
        for k in range(count):
            g = low + (0.97 - low) * (k / (count - 1)) ** 0.9
            a += 2.4 + r.normal(0, 0.35)
            i = int(np.searchsorted(f, g))
            up = r.uniform(0.7, 1.4) if kind == "birch" else r.uniform(0.25, 0.9)
            d = unit([math.cos(a), up, math.sin(a)])
            long = reach * (1.15 - g) ** 0.7 * r.uniform(0.75, 1.2)
            self.bough(q[i], d, long, min(rad[i] * 0.55, 0.012 + 0.018 * long), 1)
        # One old bough low down that died and broke short.
        for _ in range(2):
            g = r.uniform(low * 0.4, low * 0.9)
            i = int(np.searchsorted(f, g))
            a = r.uniform(0, TAU)
            self.bough(q[i], unit([math.cos(a), 0.2, math.sin(a)]), r.uniform(0.25, 0.8), 0.016, 2, dead=True)

    def bough(self, p, d, long, thick, level, dead=False):
        r = self.rng
        step = {1: 0.17, 2: 0.10, 3: 0.055}[level]
        n = max(int(long / step), 3)
        pts, at = [np.array(p, float)], np.array(d, float)
        turn = r.normal(0, 0.10, 3)
        for i in range(n):
            left = 1 - i / n
            if self.kind == "birch":
                pull = UP * (0.05 if left > 0.45 else -0.20) * (1.0 if level < 3 else 1.5)      # up, then hanging at the ends
            else:
                pull = UP * (0.06 if level == 1 else 0.02) - UP * 0.10 * (left < 0.3) * (level == 1)
            turn = 0.7 * turn + r.normal(0, 0.075 if level < 3 else 0.10, 3)
            at = unit(at + turn + pull)
            pts.append(pts[-1] + at * step)
        pts = np.array(pts)
        if dead:
            pts = pts[: max(len(pts) * 2 // 3, 3)]
        rad = thick * np.linspace(1, 0.22, len(pts)) ** 0.9
        self.limbs.append((pts, np.maximum(rad, 0.0016), level))
        if dead:
            return
        if level < 3:
            side = r.choice([-1, 1])
            i = max(int(0.18 * n), 1)
            while i < len(pts) - 1:
                along = unit(pts[i + 1] - pts[i])
                out = unit(np.cross(along, UP if abs(along[1]) < 0.9 else [1, 0, 0])) * side
                d2 = unit(along * r.uniform(0.5, 1.0) + out * r.uniform(0.6, 1.1) + UP * r.normal(0.12 if level == 1 else 0.0, 0.35))
                left = long * (1 - i / n)
                self.bough(pts[i], d2, max(left * r.uniform(0.35, 0.7) * self.dense ** 0.5, 0.22) if level == 1 else r.uniform(0.12, 0.38), rad[i] * 0.55, level + 1)
                side = -side
                i += max(int(r.uniform(0.22, 0.42) / step / self.dense), 1) if level == 1 else max(int(r.uniform(0.09, 0.22) / step / self.dense), 1)
        if level >= 2:
            for i in range(1, len(pts)):
                if r.random() < (0.32 if self.kind == "birch" else 0.20) * self.leafy * (1.0 if level == 3 else 0.5):
                    out = unit(r.normal(0, 1, 3) - UP * 1.4)
                    self.leaves.append((pts[i], out, unit(r.normal(0, 1, 3) + UP * 0.6), r.uniform(0.040, 0.066) if self.kind == "birch" else r.uniform(0.055, 0.085)))


def flare(tree):
    r = tree.rng
    ph, k = r.uniform(0, TAU), int(r.integers(4, 7))

    def f(a, along):
        h = max(along - 0.12, 0.0)
        out = 1 + 0.75 * math.exp(-h / 0.17) * (0.30 + 0.70 * np.clip(np.cos(a * k + ph + 0.4 * np.sin(a)), 0, 1)) + 0.05 * np.sin(a * 3 + along * 1.1 + ph) + 0.035 * np.sin(a * 5 - along * 2.3)
        return out
    return f


def write(tree, name, parts, roots=True):
    r = tree.rng
    main, twigs, leaves = kit.Mesh(), kit.Mesh(), kit.Mesh()
    birch = tree.kind == "birch"
    for pts, rad, level in tree.limbs:
        thick = rad.max()
        if level == 0:
            sides, squash = 16, flare(tree)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
            fine = np.concatenate([np.linspace(0, 1.0, 14), np.arange(1.15, s[-1], 0.24), [s[-1]]])
            pts, rad = np.stack([np.interp(fine, s, pts[:, k]) for k in range(3)], 1), np.interp(fine, s, rad)
        else:
            sides, squash = (7 if thick > 0.03 else (5 if thick > 0.012 else 3)), None
            if level == 3 and len(pts) > 4:
                pts, rad = pts[::2], rad[::2]
        p, n, t, uv = kit.tube(pts, rad, sides, squash)
        big = max(round(TAU * thick / 0.5), 1) if birch else max(round(TAU * thick / 0.55), 1)
        uv = np.stack([uv[:, 0] * big, -uv[:, 1] / 1.0], 1)
        if level == 0:
            n = kit.normals(p, t)
            w = sides + 1
            for i in range(0, len(p), w):           # the seam down its back
                n[i] = n[i + w - 1] = unit(n[i] + n[i + w - 1])
        low = smooth(p[:, 1], 1.1, 0.0)
        north = np.clip(-n[:, 2] * 0.4 - n[:, 0] * 0.5 + 0.35, 0, 1)
        moss = np.clip(low * 0.9 + 0.35 * north * smooth(p[:, 1], 5, 1) + 0.25 * np.clip(n[:, 1], 0, 1) * (level > 0), 0, 1) * (0.7 if birch else 1.0)
        c = np.stack([moss, np.full(len(p), 0.6), np.full(len(p), r.random()), np.clip(0.80 - 0.25 * low, 0, 1)], 1)
        (main if thick > 0.026 else twigs).add(p, n, c, t, uv)
    if roots:
        a = r.uniform(0, TAU)
        for k in range(7):
            a += TAU / 7 + r.normal(0, 0.25)
            long = r.uniform(0.6, 1.5) * tree.thick / 0.14
            n = 16
            turn = a + np.cumsum(r.normal(0, 0.11, n))
            s = np.linspace(0, 1, n)
            x = np.cos(a) * tree.thick * 0.75 + np.concatenate([[0], np.cumsum(np.cos(turn))[:-1]]) * long / n
            z = np.sin(a) * tree.thick * 0.75 + np.concatenate([[0], np.cumsum(np.sin(turn))[:-1]]) * long / n
            rad = tree.thick * 0.42 * (1 - s) ** 0.8 + 0.008
            y = tree.thick * 0.55 * np.exp(-s * 5) - rad * (0.15 + 1.0 * s) + 0.010 * np.sin(s * 14 + k)
            p, nn, t, uv = kit.tube(np.stack([x, y, z], 1), rad, 7, lambda q, at, k=k: 1 + 0.12 * np.sin(q * 2 + k) + 0.08 * np.sin(q * 3 + at * 9))
            c = np.stack([np.clip(0.55 + 0.5 * nn[:, 1], 0, 1), np.full(len(p), 0.7), np.full(len(p), 0.3), np.full(len(p), 0.6)], 1)
            twigs.add(p, nn, c, t, np.stack([uv[:, 0], uv[:, 1] / 0.7], 1))
    for at, tip, face, size in tree.leaves:
        face = unit(face - tip * (face @ tip))
        side = np.cross(tip, face)
        cell = 2 if birch else (3 if r.random() < 0.8 else 5)
        u0, v0 = (cell % 4) * 0.25, (cell // 4) * 0.5
        foot = at + tip * size * 0.35
        q, uv = [], []
        for v in (0.0, 0.5, 1.0):               # folded a little and drooping
            for s in (-0.5, 0.5):
                q.append(foot + tip * size * v + side * size * s + face * size * (0.10 * abs(s) * 2 - 0.22 * v * v))
                uv.append((u0 + 0.25 * (0.5 + s), v0 + 0.5 * (1.0 - v)))
        col = (r.random(), r.beta(2, 2.2), r.random(), r.uniform(0.6, 1.0))
        leaves.add(q, face, col, [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)], uv)
    parts += [(name + "_trunk", "birch" if birch else "bark", main), (name + "_twigs", "bark", twigs), (name + "_leaves", "leaf", leaves)]
    print("%-8s trunk %5d twigs %5d leaves %5d" % (name, main.tris(), twigs.tris(), leaves.tris()))


# ---------------------------------------------------------------- pictures for the mist

def picture(limbs, leaves, w, h, span, high, rng, turn=0.0):
    """A tree seen from the side: r how lit, a how much of the pixel it fills. Drawn at twice the size."""
    k = 2
    W, H = w * k, h * k
    img = np.zeros((H, W), np.float32)
    tone = np.zeros((H, W), np.float32)
    sc = H / high
    c, s = math.cos(turn), math.sin(turn)

    def line(x0, y0, x1, y1, r0, r1, lit):
        r0, r1 = r0 * sc, r1 * sc
        weight = min(max(r0, r1) / 0.55, 1.0)
        r0, r1 = max(r0, 0.55), max(r1, 0.55)
        m = max(r0, r1) + 1.5
        i0, i1 = int(max(min(x0, x1) - m, 0)), int(min(max(x0, x1) + m, W - 1)) + 1
        j0, j1 = int(max(min(y0, y1) - m, 0)), int(min(max(y0, y1) + m, H - 1)) + 1
        if i1 <= i0 or j1 <= j0:
            return
        X, Y = np.arange(i0, i1)[None, :], np.arange(j0, j1)[:, None]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        d = np.hypot(X - x0 - dx * t, Y - y0 - dy * t)
        a = np.clip(r0 + (r1 - r0) * t + 0.5 - d, 0, 1) * weight
        box = (slice(j0, j1), slice(i0, i1))
        side = np.clip(0.5 + 0.5 * (X - x0 - dx * t) / np.maximum(r0, 1), 0, 1)
        tone[box] = np.where(a > img[box] * 0.9, lit * (0.7 + 0.5 * (1 - side)), tone[box])
        img[box] = np.maximum(img[box], a)
    for pts, rad, level in limbs:
        q = pts[:, 0] * c + pts[:, 2] * s
        X, Y = W / 2 + q * sc * (W / H) * (high / span), H - 1 - pts[:, 1] * sc
        for i in range(len(pts) - 1):
            line(X[i], Y[i], X[i + 1], Y[i + 1], rad[i], rad[i + 1], 0.35)
    for at, tip, face, size in leaves:
        q = at[0] * c + at[2] * s
        x, y = W / 2 + q * sc * (W / H) * (high / span), H - 1 - at[1] * sc
        if rng.random() < 0.55:
            line(x, y, x + rng.normal(0, 1), y + size * sc * 0.4, size * 0.30, size * 0.18, 0.62)
    cut = lambda a: a.reshape(h, k, w, k).mean((1, 3))
    a = cut(img)
    return cut(tone * img) / np.maximum(a, 1e-3), a


def bush(seed, high):
    t = Tree.__new__(Tree)
    t.rng, t.kind, t.limbs, t.leaves, t.dense, t.leafy = np.random.default_rng(seed), "lime", [], [], 1.3, 1.0
    for _ in range(16):
        a = t.rng.uniform(0, TAU)
        t.bough(np.array([t.rng.normal(0, 0.16), 0, t.rng.normal(0, 0.16)]), unit([math.cos(a) * 0.55, 1.0, math.sin(a) * 0.55]), high * t.rng.uniform(0.6, 1.05), 0.016, 1)
    return t


def birch_sheet():
    """Birch bark, half a metre round and one along, tiling both ways: papery sheets that peel sideways, dashed with
    pores, scarred black where boughs were, and rough black where the trunk outgrew it."""
    S = kit.Sheet(1024, 2048, 0.5 / 1024, (0.0, 0.0))
    rng = np.random.default_rng(12)
    v = lambda r, g, b: np.array([r, g, b], np.float32)
    mix = lambda a, b, t: a + (b - a) * t[..., None]
    broad, band, fine = S.noise(0.30, 0.01, 1, sy=0.8), S.noise(0.16, 0.002, 2, sx=7.0, sy=1.0, slope=0.4), S.noise(0.02, 0.001, 3, slope=0.2)
    wave = S.noise(0.12, 0.01, 4, sx=1.5) * 0.004
    pores = np.zeros((S.h, S.w), np.float32)

    def stamp(cx, cy, wide, high, soft):
        dx = np.abs((S.x - cx + 0.25) % 0.5 - 0.25)
        dy = np.abs((S.y - cy + wave + 0.5) % 1.0 - 0.5)
        return 1 - smooth(np.hypot(dx / wide, dy / high), soft, 1.0)
    for _ in range(620):
        cx, cy, wide, high = rng.random() * 0.5, rng.random(), rng.uniform(0.004, 0.012) * (3.2 if rng.random() < 0.22 else 1), rng.uniform(0.0008, 0.0022)
        pores = np.maximum(pores, stamp(cx, cy, wide, high, 0.3) * rng.uniform(0.5, 1.0))
    # A sheet lets go along a level line and rolls up: under it the bark is tan and clean.
    peel = smooth(S.noise(0.13, 0.004, 5, sx=3.6, sy=0.8, slope=0.7) + 0.25 * band, 1.75, 1.85)
    rim = np.clip(peel - np.roll(peel, 5, 0), 0, 1)
    # Black: a few old boughs' brows, and torn plates.
    scar = np.zeros_like(pores)
    for _ in range(6):
        cx, cy, w = rng.random() * 0.5, rng.random(), rng.uniform(0.035, 0.07)
        dx = (S.x - cx + 0.25) % 0.5 - 0.25
        dy = (S.y - cy + 0.5) % 1.0 - 0.5
        brow = np.abs(dy + np.abs(dx) * 0.42 - 0.010) / (0.012 * np.clip(1 - np.abs(dx) / w, 0.02, 1)) + 0.25 * fine
        scar = np.maximum(scar, (1 - smooth(brow, 0.6, 1.2)) * (np.abs(dx) < w))
        scar = np.maximum(scar, 1 - smooth(np.hypot(dx / 0.013, dy / 0.010) + 0.2 * fine, 0.7, 1.1))
    torn = np.maximum(smooth(S.noise(0.17, 0.003, 6, sx=1.0, sy=1.5, slope=0.75) + 0.12 * fine, 1.25, 1.5), smooth(S.noise(0.05, 0.003, 8, sx=1.4, slope=0.6) + 0.5 * S.noise(0.3, 0.03, 9), 1.7, 1.95))
    black = np.maximum(scar, torn)
    col = mix(np.broadcast_to(v(0.46, 0.44, 0.375), (S.h, S.w, 3)), v(0.66, 0.64, 0.575), smooth(broad * 0.8 + band * 0.18, -1.2, 1.3))
    col = mix(col, v(0.30, 0.31, 0.235), 0.55 * smooth(S.noise(0.22, 0.004, 7), 0.4, 1.8))        # algae, soot
    col = mix(col, v(0.44, 0.335, 0.235) * (0.85 + 0.15 * band)[..., None], 0.8 * peel)
    col = mix(col, v(0.10, 0.082, 0.066), 0.85 * rim)
    col = mix(col, v(0.135, 0.105, 0.082), 0.82 * pores)
    col = mix(col, v(0.032, 0.028, 0.024) * (1.0 + 0.45 * fine)[..., None], black)
    col *= (1 + 0.05 * fine)[..., None]
    h = 0.0002 * np.clip(band, -2, 2) - 0.0009 * pores - 0.0045 * black * (1 + 0.35 * fine) - 0.0012 * peel + 0.0012 * rim + 0.00025 * fine
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * S.cell), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * S.cell)
    ln = np.sqrt(1 + gx * gx + gy * gy)
    kit.write_jpg(os.path.join(kit.OUT, "birch_albedo.jpg"), kit.to_srgb(col[::-1]), 3)
    kit.write_jpg(os.path.join(kit.OUT, "birch_normal.jpg"), np.stack([-gx / ln * 0.5 + 0.5, -gy / ln * 0.5 + 0.5, 1 / ln * 0.5 + 0.5], -1)[::-1], 3)
    kit.stub(os.path.join(kit.OUT, "birch_albedo.jpg"))
    kit.stub(os.path.join(kit.OUT, "birch_normal.jpg"), True)


if __name__ == "__main__":
    birch_sheet()
    parts = []
    # seed, height, radius at the foot, kind, where boughs start, reach, lean
    write(Tree(5, 11.5, 0.135, "birch", 0.30, 3.4, (0.075, -0.045), 1.0, 3.0), "birch_a", parts)
    write(Tree(8, 12.5, 0.120, "birch", 0.42, 2.7, (-0.05, 0.04)), "birch_b", parts)
    write(Tree(12, 13.5, 0.24, "lime", 0.26, 4.4, (0.02, 0.03)), "lime_a", parts)
    write(Tree(17, 12.0, 0.19, "lime", 0.36, 3.8, (-0.03, 0.02)), "lime_b", parts)
    kit.write_glb(os.path.join(kit.OUT, "trees.glb"), parts)
    rng = np.random.default_rng(3)
    sheet = np.zeros((1024, 2048, 2), np.float32)
    for k, (seed, high, thick, kind, low, reach) in enumerate(((31, 14.5, 0.20, "lime", 0.32, 4.0), (32, 15.0, 0.13, "birch", 0.42, 3.0), (33, 15.0, 0.27, "lime", 0.40, 4.2))):
        t = Tree(seed, high, thick, kind, low, reach, (0.02, 0.0), 2.0)
        lit, a = picture(t.limbs, t.leaves, 512, 1024, 8.0, 16.0, rng)
        sheet[:, k * 512:(k + 1) * 512] = np.stack([lit, a], -1)
    for k, seed in enumerate((41, 42)):
        t = bush(seed, 2.0)
        lit, a = picture(t.limbs, t.leaves, 512, 512, 3.2, 3.2, rng)
        sheet[k * 512:(k + 1) * 512, 1536:] = np.stack([lit, a], -1)
    path = os.path.join(kit.OUT, "forest.png")
    kit.write_png(path, np.stack([sheet[..., 0]] * 3 + [sheet[..., 1]], -1))
    kit.stub(path)
