"""The arm as numbers: joints, skinning, and closing the fingers round a barrel.

Works on arrays taken from Blender's CC0 "Human Base Meshes" (GEO-body_male_realistic),
whose finest sculpt level already has nails, tendons and folds: everything here
moves that sculpt, nothing flattens it. Plain numpy. Metres, in the body's own space.
"""
import heapq
import math

import numpy as np

from paint import F

# tip (roughly), then how far back along the skin the joints lie, then the length of the first bone
FINGERS = {
    "index": ((-0.4147, -0.1703, 0.7443), 0.027, 0.054, 0.040),
    "middle": ((-0.4300, -0.1446, 0.7208), 0.029, 0.058, 0.044),
    "ring": ((-0.4247, -0.1057, 0.7140), 0.028, 0.057, 0.041),
    "pinky": ((-0.4150, -0.0636, 0.7242), 0.024, 0.045, 0.033),
    "thumb": ((-0.3659, -0.1744, 0.8032), 0.034, 0.062, 0.0),
}
LONG = ("index", "middle", "ring", "pinky")
WRIST = np.array([-0.378, -0.070, 0.872])
THUMB_ROOT = np.array([-0.381, -0.103, 0.862])
BONES = ["fore", "hand"] + ["%s_%d" % (n, i) for n in FINGERS for i in (1, 2, 3)]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def rot(axis, angle, at=(0, 0, 0)):
    x, y, z = unit(np.asarray(axis, float))
    c, s = math.cos(angle), math.sin(angle)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    m = np.eye(4)
    m[:3, :3] = np.eye(3) * c + s * k + (1 - c) * np.outer((x, y, z), (x, y, z))
    m[:3, 3] = np.asarray(at) - m[:3, :3] @ np.asarray(at)
    return m


def between(a, b, at):
    """The shortest turn about `at` that brings direction a onto b."""
    a, b = unit(a), unit(b)
    return rot(np.cross(a, b), math.acos(np.clip(a @ b, -1, 1)), at)


def put(m, p):
    return p @ m[:3, :3].T + m[:3, 3]


def tris(quads):
    return np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])


def normals(co, tri):
    fn = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]])
    out = np.stack([sum(np.bincount(tri[:, i], fn[:, k], len(co)) for i in range(3)) for k in range(3)], 1)
    return unit(out)


class Net:
    """Neighbours in a mesh, for smoothing values over its skin."""

    def __init__(self, quads, count):
        e = np.sort(np.concatenate([quads[:, [i, (i + 1) % quads.shape[1]]] for i in range(quads.shape[1])]), 1)
        e = np.unique(e, axis=0)
        self.a, self.b, self.n = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]), count
        self.deg = np.maximum(np.bincount(self.a, minlength=count), 1)

    def mean(self, v):
        if v.ndim == 1:
            return np.bincount(self.a, v[self.b], self.n) / self.deg
        return np.stack([np.bincount(self.a, v[self.b, k], self.n) / self.deg for k in range(v.shape[1])], 1)

    def smooth(self, v, rounds, amount=0.5):
        for _ in range(rounds):
            v = v + (self.mean(v) - v) * amount
        return v


def near_segment(p, a, b):
    """Distance to a segment and where along it (0..1, unclamped)."""
    d = b - a
    t = (p - a) @ d / (d @ d)
    c = np.clip(t, 0, 1)
    return np.linalg.norm(p - a - c[:, None] * d, axis=1), t


class Hand:
    def __init__(self, base):
        self.co1, self.q1 = base["co1"].astype(float), base["q1"]
        self.co, self.q, self.uv = base["co3"].astype(float), base["q3"], base["uv3"]
        self.tri = tris(self.q)
        self.net = Net(self.q, len(self.co))
        self.no = normals(self.co, self.tri)
        self.joints()
        kn = [self.chains[n][0] for n in LONG]
        self.ahead = unit(np.mean(kn, 0) - WRIST)
        r = kn[0] - kn[3]
        self.radial = unit(r - self.ahead * (r @ self.ahead))
        self.facing = np.cross(self.ahead, self.radial)
        if self.facing[0] < 0:          # the palm of a hanging arm faces the body
            self.facing = -self.facing
        self.elbow = self.co[self.co[:, 2] > 0.99].mean(0)
        c = self.chains["thumb"]
        d = unit(c[3] - c[1])
        self.thumb_side = unit(np.cross(d, unit(self.facing * 0.45 + self.ahead * 0.35 - self.radial * 0.8)))
        self.thumb_pad = unit(np.cross(self.thumb_side, d))
        self.skin()

    def joints(self):
        co, near = self.co1, {}
        links = [[] for _ in co]
        for f in self.q1:
            for i in range(4):
                a, b = f[i], f[(i + 1) % 4]
                w = float(np.linalg.norm(co[a] - co[b]))
                links[a].append((b, w))
                links[b].append((a, w))
        self.chains = {}
        for name, (tip, dip, pip, first) in FINGERS.items():
            near = np.argsort(np.linalg.norm(co - np.array(tip), axis=1))[:40]
            t = near[np.argmin(co[near] @ unit(WRIST - np.array(tip)))]
            d = np.full(len(co), 1e9)
            d[t], heap = 0, [(0.0, int(t))]
            while heap:
                x, i = heapq.heappop(heap)
                if x > d[i] or x > 0.1:
                    continue
                for j, w in links[i]:
                    if x + w < d[j] - 1e-9:
                        d[j] = x + w
                        heapq.heappush(heap, (x + w, int(j)))
            ring = lambda s: co[np.abs(d - s) < 0.0045].mean(0)
            a, b = ring(dip), ring(pip)
            root = THUMB_ROOT if name == "thumb" else b + unit(ring(pip + 0.017) - b) * first
            self.chains[name] = [root, b, a, co[t] + unit(a - co[t]) * 0.003]

    def skin(self):
        """Weights: sure in the middle of every bone, and spread over the skin in between like heat."""
        co, nb = self.co1, len(BONES)
        gap, where, along = np.full(len(co), 9.0), np.zeros(len(co), int), np.zeros(len(co))
        rows = [(BONES.index("fore"), WRIST, self.elbow)]
        rows += [(BONES.index("hand"), WRIST, self.chains[n][0]) for n in LONG]
        rows += [(BONES.index("%s_%d" % (n, i + 1)), c[i], c[i + 1]) for n, c in self.chains.items() for i in range(3)]
        for bone, a, b in rows:
            d, t = near_segment(co, a, b)
            closer = d < gap
            gap, where, along = np.where(closer, d, gap), np.where(closer, bone, where), np.where(closer, t, along)
        name = np.array(BONES)[where]
        sure = np.zeros(len(co), bool)
        for i, n in enumerate(name):
            t = along[i]
            if n == "fore":
                sure[i] = t > 0.30
            elif n == "hand":
                sure[i] = 0.24 < t < 0.72
            elif n == "thumb_1":
                sure[i] = 0.45 < t < 0.72 and gap[i] < 0.0145
            elif n.endswith("_1"):
                sure[i] = 0.45 < t < 0.68
            else:
                sure[i] = 0.34 < t < (0.66 if n.endswith("_2") else 9)
        w = np.zeros((len(co), nb))
        w[np.arange(len(co)), where] = 1
        held, net = w.copy(), Net(self.q1, len(co))
        for _ in range(900):
            w = net.mean(w)
            w[sure] = held[sure]
        # onto the fine mesh: a few nearest coarse points, then smoothed
        fine = np.zeros((len(self.co), nb))
        for i in range(0, len(self.co), 4000):
            d = ((self.co[i:i + 4000, None] - co[None]) ** 2).sum(2)
            k = np.argpartition(d, 4, 1)[:, :4]
            g = 1 / (np.take_along_axis(d, k, 1) + 1e-8)
            fine[i:i + 4000] = (w[k] * (g / g.sum(1, keepdims=True))[:, :, None]).sum(1)
        self.w = self.net.smooth(fine, 24)

    def bend(self, mats):
        """Dual quaternion skinning: joints fold without going thin. mats: one 4x4 per bone."""
        q, t = np.zeros((len(mats), 4)), np.zeros((len(mats), 4))
        for i, m in enumerate(mats):
            r = m[:3, :3]
            w = math.sqrt(max(0, 1 + r[0, 0] + r[1, 1] + r[2, 2])) / 2
            if w > 1e-3:
                v = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]) / (4 * w)
            else:
                v = np.sqrt(np.maximum(0, 1 + 2 * np.diag(r) - np.trace(r))) / 2
            q[i] = (w, *v)
            x = m[:3, 3]
            t[i] = 0.5 * np.array([-x @ v, *(x * w + np.cross(x, v))])
        base = q[BONES.index("hand")]
        flip = np.where(q @ base < 0, -1.0, 1.0)[:, None]
        q, t = q * flip, t * flip
        a, b = self.w @ q, self.w @ t
        n = np.linalg.norm(a, axis=1, keepdims=True)
        a, b = a / n, b / n
        v, aw = a[:, 1:], a[:, :1]
        p = self.co + 2 * np.cross(v, np.cross(v, self.co) + aw * self.co)
        return p + 2 * (aw * b[:, 1:] - b[:, :1] * v + np.cross(v, b[:, 1:]))

    def matrices(self, moves, fore):
        out = [fore, np.eye(4)]
        for n in FINGERS:
            out += list(moves.get(n, [np.eye(4)] * 3))
        return out


def search(cost, start, spread, lo, hi, rng, rounds=3500):
    best = np.clip(np.array(start, float), lo, hi)
    low = cost(best)
    for i in range(rounds):
        k = (1.0 - i / rounds) ** 1.5 + 0.01
        x = np.clip(best + rng.normal(size=best.size) * spread * k, lo, hi)
        c = cost(x)
        if c < low:
            best, low = x, c
    return best, low


FAT = {"index": 1.0, "middle": 1.03, "ring": 0.98, "pinky": 0.86}
SIZE = np.array([0.0120, 0.0108, 0.0100, 0.0094, 0.0090, 0.0083, 0.0075])


def finger(hand, name, x):
    """Turn a finger: x = spread, then the bend of each joint."""
    c = hand.chains[name]
    side = unit(np.cross(unit(c[3] - c[0]), hand.facing))
    m1 = rot(hand.facing, x[0], c[0]) @ rot(side, x[1], c[0])
    m2 = m1 @ rot(side, x[2], c[1])
    return m1, m2, m2 @ rot(side, x[3], c[2])


def thumb(hand, x):
    c = hand.chains["thumb"]
    m0 = rot((1, 0, 0), x[0], c[0]) @ rot((0, 1, 0), x[1], c[0]) @ rot((0, 0, 1), x[2], c[0])
    m1 = m0 @ rot(hand.thumb_side, x[3], c[1])
    return m0, m1, m1 @ rot(hand.thumb_side, x[4], c[2])


def finger_trail(c, m):
    a, b, d = m
    return np.array([put(a, c[0] * 0.55 + c[1] * 0.45), put(a, c[0] * 0.2 + c[1] * 0.8), put(a, c[1]),
                     put(b, (c[1] + c[2]) / 2), put(b, c[2]), put(d, (c[2] + c[3]) / 2), put(d, c[3])])


def close_hand(hand, grip, slant, thumb_at, seat=0.0045, over=(0.84, 0.52), rng=None, say=print):
    """Wrap the hand round a barrel of radius `grip`. Returns the finger moves and the barrel's place."""
    rng = rng or np.random.default_rng(7)
    c0 = hand.chains
    axis = unit(hand.radial * math.cos(slant) + hand.ahead * math.sin(slant))
    across = unit(hand.radial * math.sin(slant) - hand.ahead * math.cos(slant))
    palm = hand.co[hand.w[:, BONES.index("hand")] > 0.8]
    through = c0["index"][0] + hand.ahead * 0.012
    h = 0.0
    for h in np.arange(0.05, 0.01, -0.0005):        # as deep in the palm as the flesh gives
        q = palm - (through + hand.facing * h)
        q = q - np.outer(q @ axis, axis)
        if (grip - np.linalg.norm(q, axis=1)).max() > seat:
            break
    through = through + hand.facing * h
    say("barrel sits %.1f mm off the knuckles" % (h * 1000))

    def off(p):
        q = p - through
        return np.linalg.norm(q - np.outer(q @ axis, axis), axis=1)
    moves, done, bends = {}, [], {}

    def crowd(pts, size, room, power):
        total = 0.0
        for other, thick in done:
            d = np.linalg.norm(pts[:, None] - other[None], axis=2)
            total += (np.maximum((size[:, None] + thick[None]) * room - d, 0) ** 2).sum() * 1e6 * power
        return total
    for name in LONG:
        size = SIZE * FAT[name]

        def cost(x):
            pts = finger_trail(c0[name], finger(hand, name, x))
            gap = (off(pts) - grip - size) * 1000
            total = (np.where(gap < 0, gap * gap * 14, gap * gap) * np.array([0.5, 0.5, 1, 1, 1, 1, 1])).sum() + crowd(pts, size, 0.90, 3)
            return total + (x[0] * 6) ** 2 + ((x[3] - x[2] * 0.6) * 6) ** 2 + (min(x[1] - 0.25, 0) * 12) ** 2
        x, low = search(cost, [0, 0.7, 0.9, 0.5], np.array([0.12, 0.4, 0.4, 0.3]),
                        np.array([-0.30, 0.0, 0.62 if name == "index" else 0.35, 0.18]), np.array([0.30, 1.5, 1.8, 1.15]), rng)
        moves[name], bends[name] = finger(hand, name, x), x
        pts = finger_trail(c0[name], moves[name])
        say("%-7s spread %4.0f  bends %4.0f %4.0f %4.0f  cost %.1f gaps %s" % ((name,) + tuple(np.degrees(x)) + (low, ((off(pts) - grip - size) * 1000).round(1).tolist())))
        done.append((pts, size))

    # The thumb lies along the barrel, pad down, on the side away from the fingers.
    c = c0["thumb"]
    size = np.array([0.0115, 0.0108, 0.0105, 0.0100, 0.0082])
    where = unit(across * over[0] + hand.facing * over[1])

    def trail(m):
        return np.array([put(m[0], c[1]), put(m[1], (c[1] + c[2]) / 2), put(m[1], c[2]), put(m[2], (c[2] + c[3]) / 2), put(m[2], c[3])])

    def tcost(x):
        m = thumb(hand, x)
        pts = trail(m)
        gap = (off(pts) - grip - size - np.array([0.0005, 0, 0, 0, 0])) * 1000
        total = (np.where(gap < 0, gap * gap * 9, gap * gap) * np.array([1.0, 1.4, 1.0, 2.0, 5.0])).sum() + crowd(pts, size, 0.92, 3)
        total += (1 - unit(pts[4] - pts[2]) @ axis) * 350 + (1 - unit(pts[2] - pts[0]) @ axis) * 120
        q = pts[3] - through
        out = unit(q - axis * (q @ axis))
        total += (1 - out @ where) * 1500 + (1 + (m[2][:3, :3] @ hand.thumb_pad) @ out) * 260
        return total + (x[:3] @ x[:3]) * 22 + ((x[3] - 0.12) ** 2 + (x[4] - 0.32) ** 2) * 45
    x, low = search(tcost, [0, 0, 0, 0.2, 0.3], np.array([0.4, 0.4, 0.4, 0.3, 0.3]),
                    np.array([-1.1, -1.1, -1.1, -0.3, -0.1]), np.array([1.1, 1.1, 1.1, 0.9, 1.0]), rng, 12000)
    moves["thumb"], bends["thumb"] = thumb(hand, x), x
    pts = trail(moves["thumb"])
    say("thumb   %s cost %.1f gaps %s along %.2f" % (np.degrees(x).round().tolist(), low, ((off(pts) - grip - size) * 1000).round(1).tolist(), unit(pts[4] - pts[2]) @ axis))
    lens = through + axis * ((pts[4] - through) @ axis + thumb_at + 0.004)
    return moves, {"axis": axis, "across": across, "lens": lens, "bends": bends}
