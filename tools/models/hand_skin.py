"""The skin of the player's hand, painted texel by texel over the posed sculpt.

Every texel knows where on the finger it lies (how far from the tip, which way
round), so folds sit on joints, nails on nails, dirt in the folds. Heights are
millimetres. Colours are linear.
"""
import numpy as np

from hand_form import FINGERS, LONG, WRIST, near_segment, unit
from paint import F, cells, noise, par, raster, step, strokes, tint

# Where the sculpt has its nails: middle and half width (degrees round the finger), front and back edge (mm from the tip), oval or domed
NAILS = {"thumb": (-16, 80, -0.6, 12.8, True), "index": (-3, 74, -1.4, 10.0, False), "middle": (-4, 90, -1.2, 10.8, False),
         "ring": (0, 90, -1.8, 10.6, False), "pinky": (11, 61, -0.6, 8.7, True)}
NAMES = list(FINGERS)
SCAR = ((58, 20), (47, 27), (35, 24))


def pack_uv(hand):
    """The body's own unwrap in four pieces; give the hand most of the page."""
    uv, q, co = hand.uv.astype(float).reshape(-1, 2).copy(), hand.q, hand.co
    key = np.concatenate([q.reshape(-1, 1).astype(np.int64), np.round(uv * 1e4).astype(np.int64)], 1)
    _, corner = np.unique(key, axis=0, return_inverse=True)
    corner = corner.reshape(-1, 4)
    lab = np.arange(corner.max() + 1)
    while True:
        low = lab[corner].min(1)
        new = lab.copy()
        np.minimum.at(new, corner.ravel(), np.repeat(low, 4))
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    isle = lab[corner[:, 0]]
    names = np.unique(isle)
    assert len(names) == 4, "expected back, palm, wrist and forearm, got %d" % len(names)
    mid = {n: co[q[isle == n]].reshape(-1, 3).mean(0) for n in names}
    rows = sorted(names, key=lambda n: mid[n][2])
    hands = sorted(rows[:2], key=lambda n: mid[n][0])       # the back of the hand faces out (-x)
    boxes = [(hands[0], 0.008, 0.325, 0.53, 0.667), (hands[1], 0.545, 0.40, 0.447, 0.592), (rows[2], 0.008, 0.008, 0.46, 0.305), (rows[3], 0.48, 0.008, 0.512, 0.38)]
    out = np.zeros(len(q), int)
    for i, (n, x, y, w, h) in enumerate(boxes):
        c = np.repeat(isle == n, 4)
        lo, size = uv[c].min(0), np.ptp(uv[c], axis=0)
        s = min(w / size[0], h / size[1])
        uv[c] = (uv[c] - lo) * s + (x, y)
        out[isle == n] = i
    return uv.reshape(-1, 4, 2), out


def place(hand, p):
    """Which finger a point is on, how far from its tip (mm along the bones), and which way round (0 = nail side)."""
    out = {"finger": np.full(len(p), -1, np.int8), "gap": np.full(len(p), 9e3, F), "s": np.full(len(p), 200, F), "turn": np.zeros(len(p), F), "w": np.zeros(len(p), F)}
    for i, name in enumerate(NAMES):
        c = hand.chains[name]
        run = np.concatenate([[0], np.cumsum([np.linalg.norm(c[3 - k] - c[2 - k]) for k in range(3)])]) * 1000
        up = -hand.thumb_pad if name == "thumb" else -hand.facing
        for k in range(3):                  # from the tip bone back
            a, b = c[3 - k], c[2 - k]
            d, t = near_segment(p, a, b)
            d = d * 1000
            if k == 0:                      # beyond the tip, count on along the bone
                d = np.where(t < 0, np.linalg.norm(p - a - np.outer(t, b - a), axis=1) * 1000, d)
            near = d < out["gap"] - 1e-6
            ax = unit(b - a)
            bk = unit(up - ax * (up @ ax))
            q = p - a
            wide = q @ np.cross(-ax, bk) * 1000
            s = run[k] + (t if k == 0 else np.maximum(t, 0)) * (run[k + 1] - run[k])
            for key, v in (("gap", d), ("finger", i), ("s", s), ("turn", np.degrees(np.arctan2(wide, q @ bk * 1000))), ("w", wide)):
                out[key] = np.where(near, v, out[key]).astype(out[key].dtype)
    return out


def on_skin(hand, seeds, rounds=5):
    """A line laid over the skin through rough points: densified, and drawn onto the surface again and again."""
    pts = np.array(seeds, float)
    for r in range(rounds):
        if r < 3:
            mid = (pts[:-1] + pts[1:]) / 2
            pts = np.insert(pts, np.arange(1, len(pts)), mid, 0)
        pts[1:-1] = pts[1:-1] * 0.5 + (pts[:-2] + pts[2:]) * 0.25
        for i, x in enumerate(pts):
            j = np.argsort(((hand.co - x) ** 2).sum(1))[:6]
            pts[i] = hand.co[j].mean(0)
    return pts


def line_gap(p, pts):
    """Distance in mm to a line, and how far along it (0..1)."""
    best, at, n = np.full(len(p), 1e3), np.zeros(len(p)), len(pts) - 1
    for i in range(n):
        d, t = near_segment(p, pts[i], pts[i + 1])
        k = d * 1000 < best
        best, at = np.where(k, d * 1000, best), np.where(k, (i + np.clip(t, 0, 1)) / n, at)
    return best, at


def hand_point(hand, along, across, dorsal=True):
    """A point on the back (or palm) of the hand: mm from the wrist towards the fingers, mm towards the thumb."""
    q = hand.co - WRIST
    a, r = q @ hand.ahead * 1000, q @ hand.radial * 1000
    side = hand.no @ hand.facing * (-1 if dorsal else 1)
    return hand.co[np.argmin((a - along) ** 2 + (r - across) ** 2 + np.where(side > 0.15, 0, 1e6))]


def sculpt(hand):
    """Broad forms the base lacks, per vertex: veins, and the marks the painter needs. mm."""
    kn = {n: (hand.chains[n][0] - WRIST) for n in LONG}
    A = {n: v @ hand.ahead * 1000 for n, v in kn.items()}
    R = {n: v @ hand.radial * 1000 for n, v in kn.items()}
    mid = lambda a, b, t=0.5: R[a] * (1 - t) + R[b] * t
    hp = lambda a, r: hand_point(hand, a, r)
    vein_lines = [
        ([hp(A["index"] - 6, mid("index", "middle")), hp(58, mid("index", "middle", 0.3)), hp(34, R["index"] - 3), hp(12, R["index"] + 2), hp(-14, R["index"] + 4), hp(-45, R["index"] + 1), hp(-85, R["index"] - 6)], 1.7, 0.85),
        ([hp(A["ring"] - 6, mid("middle", "ring")), hp(60, mid("middle", "ring", 0.6)), hp(40, R["middle"] - 3), hp(20, R["middle"] + 4), hp(12, R["index"] + 2)], 1.4, 0.65),
        ([hp(A["pinky"] - 4, mid("ring", "pinky")), hp(52, mid("ring", "pinky", 0.6)), hp(28, R["ring"]), hp(2, R["ring"] - 4), hp(-40, R["ring"] - 2)], 1.5, 0.7),
        ([hp(60, mid("middle", "ring", 0.6)), hp(55, mid("ring", "pinky", 0.2)), hp(50, mid("ring", "pinky", 0.6))], 1.1, 0.5),
        ([hand.chains["thumb"][1] - hand.thumb_pad * 0.011, hp(38, R["index"] + 16), hp(20, R["index"] + 12), hp(4, R["index"] + 7), hp(-14, R["index"] + 4)], 1.3, 0.6),
    ]
    vein = np.zeros(len(hand.co))
    for seeds, wide, high in vein_lines:
        g, t = line_gap(hand.co, on_skin(hand, seeds))
        vein = np.maximum(vein, np.exp(-(g / wide) ** 2) * high * (0.75 + 0.25 * np.sin(t * 9)))
    # how hollow the sculpt itself is, close up and broadly: dirt and shade gather there
    dent = np.zeros((len(hand.co), 2))
    for k, rounds in enumerate((3, 22)):
        dent[:, k] = ((hand.net.smooth(hand.co, rounds) - hand.co) * hand.no).sum(1) * 1000
    return vein, dent


def page(hand, posed, normal, size):
    """Turn the UV page into points."""
    uv, isle = pack_uv(hand)
    vein, dent = sculpt(hand)
    v = np.concatenate([hand.co, hand.no, posed, normal, vein[:, None], dent], 1).astype(F)
    corner = np.concatenate([uv[:, [0, 1, 2]], uv[:, [0, 2, 3]]])
    img, seen = raster(corner.astype(F), v[hand.tri], size)
    return {"uv": uv, "corner": corner, "isle": isle, "seen": seen, "img": img, "size": size}


def folds(s, turn, w, at, lines, gap, depth, reach, seed, P, soft=0.30, bow=1.0):
    """A stack of skin folds across a finger: each its own depth, length and wander."""
    rng = np.random.default_rng(seed)
    wander = noise(P, 5.0, seed, 2) * 0.55
    out = np.zeros(len(s), F)
    for i in range(lines):
        k = i - (lines - 1) / 2
        mid = at + k * gap + rng.normal(0, 0.16 * gap)
        lean = rng.normal(0, 0.25)
        long_ = reach * (1 - 0.35 * abs(k) / max(lines / 2, 1)) * rng.uniform(0.8, 1.1)
        skew = rng.normal(0, reach * 0.12)
        x = (turn - skew) / 60
        d = s - (mid + bow * 0.35 * k * x * x + lean * x + wander)
        wide = soft * rng.uniform(0.75, 1.3)
        cut = np.exp(-(d / wide) ** 2) - 0.35 * np.exp(-((np.abs(d) - 2.1 * wide) / (1.1 * wide)) ** 2)
        out += cut * step(np.abs(turn - skew), long_, long_ * 0.45) * depth * rng.uniform(0.55, 1.1)
    return out


def paint(hand, pg, bends, say=print):
    """bends: how far each finger joint is closed, degrees, {name: (knuckle, middle, end)}."""
    size, seen = pg["size"], pg["seen"]
    v = pg["img"][seen]
    rest, rn = v[:, :3], v[:, 3:6]
    vein, dent, hollow = v[:, 12], v[:, 13], v[:, 14]
    P = rest * 1000                 # mm
    pl = par(lambda p: place(hand, p), rest)
    s, turn, w, gap, who = pl["s"], pl["turn"], pl["w"], pl["gap"], pl["finger"]
    face = rn @ hand.facing.astype(F)               # 1 palm side, -1 back
    along = (rest - WRIST.astype(F)) @ hand.ahead.astype(F) * 1000
    back = step(-face, -0.25, 0.55)
    arm = (rest - WRIST.astype(F)) @ unit(hand.elbow - WRIST).astype(F) * 1000
    chain = {n: np.cumsum([0] + [np.linalg.norm(c[3 - k] - c[2 - k]) * 1000 for k in range(3)]) for n, c in hand.chains.items()}
    finger = np.zeros(len(P), F)            # 1 on free fingers, 0 on the hand
    for i, n in enumerate(NAMES):
        root = chain[n][2] + (2 if n == "thumb" else 18)
        finger = np.where(who == i, step(s, root + 14, root - 4) * step(gap, 17, 14), finger)
    n1, n2, n3 = noise(P, 24, 1, 3), noise(P, 7, 2, 4, 0.55), noise(P, 1.9, 3, 3, 0.6)
    n4 = noise(P, 0.55, 4, 2)
    say("noise")

    # ---- nails
    nail, edge, moon, ridge, rim = (np.zeros(len(P), F) for _ in range(5))
    for i, n in enumerate(NAMES):
        mid, half, front, end, oval = NAILS[n]
        me = (who == i) & (s < end + 6)
        a, y = (turn - mid) / half, (s - front) / (end - front)
        e = np.abs(a) ** 3.2 + np.abs(2 * y - 1) ** 3.4 if oval else np.abs(a) ** 2.3 + np.maximum(y, 0) ** 2.5 + np.where(y < 0, (y * 9) ** 2, 0)
        inside = step(e, 1.08, 0.86) * me
        nail = np.maximum(nail, inside)
        rim = np.maximum(rim, np.exp(-((e - 1.0) / 0.20) ** 2) * me)
        lip = s - front - 1.25 - 0.45 * np.abs(a) ** 2 - 0.18 * n3          # where the free edge leaves the bed
        edge = np.maximum(edge, inside * step(lip, 0.35, -0.15))
        moon = np.maximum(moon, inside * step((y - 0.80) + 0.35 * a * a * -1 + 0.03 * n3, 0.02, 0.10) * (1.0 if n == "thumb" else 0.5))
        ridge = np.where(me, np.sin(turn * 0.9 + 3 * noise(P, 9, 70 + i)) * inside, ridge)
    skin = 1 - nail

    # ---- folds
    fold = np.zeros(len(P), F)
    for i, n in enumerate(NAMES):
        L, b, me = chain[n], bends[n], (who == i) & (gap < 19)
        idx = np.nonzero(me)[0]
        S_, T_, W_, Q = s[idx], turn[idx], w[idx], P[idx]
        got = np.zeros(len(idx), F)
        if n == "thumb":
            got += folds(S_, T_ + 16, W_, L[1] - 0.5, 8, 1.75, 0.19, 74, 11, Q, 0.30)
            got += folds(S_, T_ + 16, W_, L[1] - 1, 11, 1.25, 0.065, 95, 12, Q, 0.16)
            got += folds(S_, T_ + 10, W_, L[2] + 1, 7, 2.6, 0.085, 70, 13, Q, 0.34)
            got += folds(S_, T_ + 16, W_, 15.2, 3, 1.2, 0.07, 62, 14, Q, 0.18)
            got += folds(S_, np.abs(T_) - 180, W_, L[1] + 1, 2, 2.4, 0.42, 105, 15, Q, 0.36, 0.2)
        else:
            for j, (at, bend) in enumerate(((L[1], b[2]), (L[2], b[1]))):
                taut = np.clip(bend / 75, 0, 1)
                got += folds(S_, T_, W_, at + 0.5, 6 if j else 4, 1.9, 0.24 * (1 - 0.7 * taut), 62, 21 + 7 * i + j, Q, 0.28)
                got += folds(S_, T_, W_, at + 0.5, 11, 1.05, 0.075, 75, 41 + 7 * i + j, Q, 0.15)
                got += folds(S_, np.abs(T_) - 180, W_, at + 1, 2 if j else 1, 2.2, 0.40, 108, 61 + 7 * i + j, Q, 0.36, 0.2)
            got += folds(S_, T_, W_, 13.0, 3, 1.1, 0.05, 55, 81 + i, Q, 0.16)
        fold[idx] = np.maximum(fold[idx], 0) * 0 + got
    # the wrist: long creases on the palm side, finer ones where it bends back
    around = noise(P, 16, 91, 2)
    ring = np.zeros(len(P), F)
    for at, deep, side in ((1, 0.15, 1), (7.5, 0.13, 1), (12.5, 0.08, 1), (-5, 0.10, 0), (3, 0.13, 0), (9, 0.09, 0)):
        d = arm - at - around * 2.3 - 0.35 * n3
        ring += (np.exp(-(d / 0.34) ** 2) + 0.35 * np.exp(-((d - 0.9 - 0.4 * n2) / 0.2) ** 2)) * deep * (step(face, -0.35, 0.35) if side else step(face, 0.4, -0.3)) * step(noise(P, 9, 92 + int(at), 2) + 0.5 * n2 + deep, -0.25, 0.35)
    fold += ring * (gap > 12)

    # long fine creases where the skin folds with the thumb and the wrist: two families that cross
    ex, ey = hand.ahead * 0.55 + hand.radial * 0.83, hand.ahead * 0.80 - hand.radial * 0.60
    crease = np.zeros(len(P), F)
    bent = np.stack([n1, n2, n1 + n2], 1)
    for d_, size_, seed_, power in ((ex, 3.6, 111, 1.0), (ey, 4.4, 112, 0.7), (hand.ahead * 0.97 + hand.radial * 0.25, 6.0, 113, 0.55)):
        d_ = unit(d_).astype(F)
        c_ = cells(P - np.outer(P @ d_, d_) * 0.84 + bent * 0.8, size_, seed_)
        crease = np.maximum(crease, step(c_["edge"], 0.055, 0.005) * step(noise(P, 9, seed_ + 9, 3), -0.15, 0.45) * power * (0.4 + 0.6 * c_["id"]))
    crease = crease * (1 - finger * 0.75) * step(gap, 6, 9) * step(arm, 34, 14)
    fold += crease * 0.10

    # ---- the grain of the skin: little plates between fine lines, stretched across the joints
    say("folds")
    warp = np.stack([noise(P, 3.2, 101), noise(P, 3.2, 102), noise(P, 3.2, 103)], 1)
    Q = P + warp * 0.55
    plate = cells(Q, 1.15, 5)
    small = cells(Q, 0.58, 6)
    lines = step(plate["edge"], 0.17, 0.0) * 0.62 + step(small["edge"], 0.20, 0.0) * 0.38
    puff = np.clip(plate["edge"], 0, 0.6)
    pore = cells(P + warp * 0.2, 1.25, 9)
    pit = step(pore["near"], 0.24, 0.05) * (pore["id"] > 0.35)
    palmar = step(face, 0.1, 0.6)
    print_ = np.sin((s * (0.4 + 0.6 * step(np.abs(turn), 60, 150)) + np.abs(w) * 0.6 + n2 * 1.8) * 6.2832 / 0.62) * finger * palmar
    grain = -lines * (0.030 + 0.018 * back) + puff * 0.022 - pit * 0.045 * back + n4 * 0.012 + print_ * 0.018

    # ---- marks: an old stitched scar over the root of the thumb, newer scratches
    R0 = (hand.chains["index"][0] - WRIST) @ hand.radial * 1000
    scar_line = on_skin(hand, [hand_point(hand, a, R0 + r - 8) for a, r in SCAR])
    near = np.linalg.norm(rest - scar_line.mean(0), axis=1) < 0.045
    scar, stitch, scab = (np.zeros(len(P), F) for _ in range(3))
    g, t = line_gap(rest[near], scar_line)
    g = g + 0.25 * n3[near]
    ends = step(np.minimum(t, 1 - t), 0.0, 0.12)
    scar[near] = step(g, 1.25, 0.35) * ends
    tick = np.abs(((t * 6.5) % 1) - 0.5) * 2
    stitch[near] = np.exp(-((g - 2.3) / 0.75) ** 2) * step(tick, 0.38, 0.1) * step(t, 0.05, 0.1) * step(t, 0.95, 0.9)
    pg["scar"] = scar_line

    # ---- colour
    say("marks")
    blood = 0.38 + 0.52 * n2 + 0.50 * n1
    tipred = finger * step(s, 20, 4) * 0.45
    knuckle = np.zeros(len(P), F)
    for i, n in enumerate(NAMES):
        for j, at in enumerate(chain[n][1:]):
            knuckle = np.maximum(knuckle, np.where(who == i, np.exp(-((s - at) / (5.0 + 2 * j)) ** 2) * step(np.abs(turn), 95, 40) * (0.8 if j < 2 else 0.5), 0))
    blood = np.clip(blood + tipred + knuckle * 0.45 + palmar * 0.18, 0, 1.3)
    col = tint((0.335, 0.200, 0.117), (0.300, 0.130, 0.077), blood)
    col = tint(col, (0.225, 0.132, 0.081), back * 0.40 * (1 - finger * 0.4))               # weather
    col = tint(col, (0.180, 0.135, 0.100), np.clip(vein * 0.40, 0, 0.4) * skin)
    col = tint(col, (0.345, 0.225, 0.150), step(-hollow, 0.10, 0.75) * 0.35 * skin)              # skin drawn over bone is paler
    spot = cells(P, 7.5, 12)
    col = tint(col, (0.17, 0.085, 0.05), step(spot["near"], 0.105, 0.05) * (spot["id"] > 0.62) * 0.55 * back * skin)
    col = col * (1 + 0.15 * n3 + 0.11 * n4 + 0.12 * n2)[:, None]
    deep = np.clip(fold / 0.19, 0, 1)
    col = tint(col, (0.135, 0.058, 0.038), np.clip(deep * 0.70 + step(dent, 0.04, 0.22) * 0.35 * skin, 0, 0.85))
    col = tint(col, (0.27, 0.11, 0.07), pit * back * 0.35)
    col = tint(col, col * 0.80, lines * 0.75)
    col = tint(col, (0.35, 0.215, 0.155), scar * 0.75)
    col = tint(col, (0.30, 0.135, 0.10), np.clip(stitch * 0.65 + (scar > 0) * np.exp(-((scar - 0.45) / 0.25) ** 2) * 0.35, 0, 1))
    # nails: pink bed, pale moon, yellowed free edge
    bed = tint((0.335, 0.208, 0.156), (0.240, 0.138, 0.098), np.clip(0.5 + 0.5 * n2 + 0.2 * ridge, 0, 1))
    bed = tint(bed, (0.34, 0.240, 0.175), moon * 0.6)
    bed = tint(bed, (0.30, 0.230, 0.150), edge * 0.85)
    grey = (col * np.array([0.35, 0.50, 0.15], F)).sum(1, keepdims=True)
    col = tint(grey + (col - grey) * 0.94, bed, nail)

    # ---- dirt: days of it. In every fold and round every nail, rubbed off where the hand works.
    worn = step(-hollow, 0.0, 0.5)
    where = np.clip(0.42 + 0.55 * noise(P, 30, 31, 3) + finger * step(s, 34, 6) * 0.40 + knuckle * 0.3 + palmar * 0.15, 0, 1)
    smear = step(noise(P * np.array([1, 1, 0.45], F), 8, 32, 5, 0.6) + 0.25 * n3, 0.05, 0.75)
    crust = step(noise(P, 2.2, 33, 3, 0.6) + 0.3 * n4, 0.25, 0.75)
    dirt = np.maximum.reduce([
        smear * np.clip(where * 0.75 + 0.12, 0, 1) * 0.80 * (1 - 0.4 * worn),
        crust * where * 0.40,
        lines * where * 0.75,
        np.clip(deep * 1.05 + crease * 0.8 + step(dent, 0.03, 0.20) * 0.6, 0, 1) * (0.35 + 0.60 * where),
        pit * back * where * 0.5]) * skin
    under = nail * step(edge + 0.3 * n2 + 0.2 * n3, 0.62, 1.05) * 0.55
    front = np.zeros(len(P), F)
    for i, n in enumerate(NAMES):
        mid, half, fr, end, _ = NAILS[n]
        d = s - fr + 0.10 - 0.12 * n3
        front = np.maximum(front, np.where((who == i) & (np.abs(turn - mid) < half * 1.02), np.exp(-(d / 0.62) ** 2), 0))
    dirt = np.maximum.reduce([dirt, step(rim + 0.45 * n3 + 0.30 * n4 + 0.25 * n2, 0.55, 1.35) * (rim > 0.05) * 0.80, under, front * 0.97,
                              nail * step(noise(P, 3.5, 35, 4, 0.6), -0.4, 0.8) * 0.55])
    col = tint(col, tint((0.070, 0.048, 0.032), (0.030, 0.023, 0.018), step(n2, -0.3, 0.6)), np.clip(dirt, 0, 0.97))

    # ---- feel
    rough = 0.56 + 0.05 * n2 + 0.03 * n3 + lines * 0.07 - palmar * 0.04 - tipred * 0.06 - scar * 0.12
    rough = rough + (0.50 + 0.05 * n3 + 0.03 * ridge - rough) * nail
    rough = rough + (0.78 - rough) * np.clip(dirt * 0.85, 0, 1)
    thin = np.clip(0.16 + finger * 0.34 + finger * step(s, 26, 2) * 0.5 + nail * 0.1, 0, 1) * (1 - 0.8 * dirt)
    high = (vein * back * 0.9 - fold + grain - scar * 0.05 + scar * n4 * 0.02 - stitch * 0.10) * skin
    high += np.where(scar > 0, 0.14 * scar * (1 - scar) * 4, 0) * skin
    high += nail * (ridge * 0.012 + n4 * 0.004) - edge * 0.05 + dirt * 0.03 * (0.5 + n4) * skin - rim * 0.05
    say("colour")

    def full(a):
        out = np.zeros((size, size) + a.shape[1:], F)
        out[seen] = a
        return out
    pg.update(colour=full(np.clip(col, 0, 1).astype(F)), high=full(high.astype(F)), rough=full(np.clip(rough, 0.2, 0.95).astype(F)), thin=full(thin.astype(F)),
              dirt=full(dirt.astype(F)))
    hairs(hand, pg, full(back), full(finger), full(arm), full(s), full(who.astype(F)))
    return pg


def hairs(hand, pg, back, finger, arm, s, who):
    """Fine hair on the forearm, the wrist and the backs of the fingers, drawn along the skin."""
    size, seen, rest = pg["size"], pg["seen"], pg["img"][..., :3] * 1000
    pu, pv = (np.roll(rest, -1, 1) - np.roll(rest, 1, 1)) / 2, (np.roll(rest, -1, 0) - np.roll(rest, 1, 0)) / 2
    rng = np.random.default_rng(3)
    want = seen * back * np.clip(step(arm, -8, 30), 0, 1) * (1 - finger)
    first = 0.0
    for i, n in enumerate(NAMES[:4]):
        c = hand.chains[n]
        l2 = (np.linalg.norm(c[3] - c[2]) + np.linalg.norm(c[2] - c[1])) * 1000
        first = np.maximum(first, np.where(who == i, np.exp(-((s - l2 - 16) / 6) ** 2), 0))
    want = np.clip(want + first * back * seen * 0.5, 0, 1)
    prob = want.ravel() / want.sum()
    at = rng.choice(size * size, 1300, p=prob)
    pos = np.stack([at % size, at // size], 1).astype(float) + rng.random((len(at), 2))
    down = -unit(hand.elbow - WRIST)
    across = np.cross(down, hand.facing)
    lean = rng.normal(0.5, 0.35, len(at))
    way = unit(down[None] + across[None] * lean[:, None])
    long_ = rng.uniform(8, 19, len(at)) * np.where(finger.ravel()[at] > 0.5, 0.45, 1)
    path, alive = [pos.copy()], np.ones(len(at), bool)
    curl = rng.normal(0, 0.13, len(at))
    for k in range(14):
        x, y = np.clip(pos[:, 0].astype(int), 0, size - 1), np.clip(pos[:, 1].astype(int), 0, size - 1)
        alive &= seen[y, x]
        a, b = pu[y, x], pv[y, x]
        g = way + np.cross(way, hand.facing[None]) * (curl * k)[:, None]
        aa, ab, bb, ga, gb = (a * a).sum(1), (a * b).sum(1), (b * b).sum(1), (a * g).sum(1), (b * g).sum(1)
        det = np.maximum(aa * bb - ab * ab, 1e-9)
        move = np.stack([ga * bb - gb * ab, gb * aa - ga * ab], 1) / det[:, None] * (long_ / 14)[:, None]
        big = np.linalg.norm(move, axis=1, keepdims=True)
        pos = pos + np.where(alive[:, None], move * np.minimum(1, 14 / np.maximum(big, 1e-6)), 0)
        path.append(pos.copy())
    path = np.stack(path, 1)
    wide = np.linspace(1.0, 0.25, path.shape[1]) * 0.95
    ink = strokes((size, size), [(p, wide, 0.6 + 0.4 * rng.random()) for p in path]) * seen
    pg["colour"] = tint(pg["colour"], (0.060, 0.036, 0.022), ink * 0.85)
    pg["high"] = pg["high"] + ink * 0.05
    pg["hair"] = ink


def bump(pg):
    """The posed surface normal with every height painted on it, in space (size, size, 3)."""
    seen, img, size = pg["seen"], pg["img"], pg["size"]
    P, N, H = img[..., 6:9] * 1000, img[..., 9:12], pg["high"]
    def slope(a, ax):
        f, b = np.roll(seen, -1, ax), np.roll(seen, 1, ax)
        ahead, behind = np.roll(a, -1, ax), np.roll(a, 1, ax)
        if a.ndim == 3:
            f, b = f[..., None], b[..., None]
        return np.where(f & b, (ahead - behind) / 2, np.where(f, ahead - a, np.where(b, a - behind, 0)))
    pu, pv, hu, hv = slope(P, 1), slope(P, 0), slope(H, 1), slope(H, 0)
    N = unit(N)
    c1, c2 = np.cross(pv, N), np.cross(N, pu)
    det = (N * np.cross(pu, pv)).sum(-1)
    det = np.where(np.abs(det) < 1e-7, 1e-7, det)
    return unit(N - (hu[..., None] * c1 + hv[..., None] * c2) / det[..., None]).astype(F)
