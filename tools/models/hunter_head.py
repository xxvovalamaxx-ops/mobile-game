#!/usr/bin/env python3
"""What has grown out of the hunter's head: shelves of fungus either side of a
wet cleft, a dome of cracked skull, broken teeth, a tongue, strings of spit.

    blender -b --factory-startup -P tools/models/hunter_head.py -- WORK_DIR look|bake|export

Needs WORK_DIR/body.pkl from build_hunter.py (stage shape). Its own mesh, its own
1024 maps and its own small skeleton: a jaw and one bone for each large shelf.
The growth on the shoulders and arms borrows its maps (growth.pkl).

Same space as the body: he faces -Y, Z up, metres.
"""
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hunter_kit import *      # noqa: E402,F403
from hunter_kit import _node  # noqa: E402  (underscores do not come with *)

ARGS = sys.argv[sys.argv.index("--") + 1:]
WORK = ARGS[0]
STAGE = ARGS[1] if len(ARGS) > 1 else "look"
BODY = pickle.load(open(os.path.join(WORK, "body.pkl"), "rb"))
JOINT, SRC = BODY["T"], BODY["S"]
JAW_OPEN = 0.60
CLEFT = v3(0.0, -0.196, 1.674)          # where the cleft meets the lip


def jawed(p, a=JAW_OPEN):
    q = np.asarray(p, float) - JOINT["jaw"]
    y, z = q[..., 1] * math.cos(a) - q[..., 2] * math.sin(a), q[..., 1] * math.sin(a) + q[..., 2] * math.cos(a)
    return np.stack([q[..., 0], y, z], -1) + JOINT["jaw"]


# ------------------------------------------------------------------ one shelf of fungus

# x, z of the root (z above the lip end of the cleft), how far in front (+) or
# behind the stack it sits, direction in degrees (0 = his left, 90 = up), length,
# half fan in degrees, lobes, how far its upper face looks up (degrees), how much
# it arches, how far the rim hangs, how much it ruffles, `over`: it stands up
# and shows its gills; how much orange the rim has. Last: its bone.
# They leave the split between brow and lip and lie over each other like tiles.
KEYS = "name x z fore dir length fan lobes face arch hang ruffle over orange bone".split()
SHELVES = [
    # his right (left of the picture), front to back
    ("r1", -0.014, 0.014, 0.004, 188, 0.124, 52, 4, 60, 0.16, 0.20, 0.9, 0, 0.45, 0),
    ("r2", -0.014, 0.036, 0.020, 176, 0.106, 56, 3, 60, 0.16, 0.30, 1.0, 0, 0.12, 1),
    ("r3", -0.018, 0.066, 0.020, 154, 0.134, 50, 4, 44, 0.18, 0.24, 1.2, 0, 0.35, 2),
    ("r4", -0.030, 0.096, 0.008, 126, 0.122, 36, 3, 28, 0.16, 0.24, 1.2, 0, 0.75, 3),
    ("r5", -0.052, 0.046, -0.014, 178, 0.128, 44, 5, 54, 0.12, 0.26, 1.1, 0, 1.00, 4),
    ("r6", -0.054, 0.100, -0.034, 156, 0.128, 48, 4, 26, 0.10, 0.28, 1.1, 0, 0.90, 5),
    ("r7", -0.034, 0.140, -0.066, 110, 0.106, 60, 5, 26, 0.05, 0.30, 1.0, 1, 1.00, 6),
    # his left
    ("l1", 0.014, 0.014, 0.002, -7, 0.106, 52, 4, 60, 0.16, 0.20, 0.9, 0, 0.70, 7),
    ("l2", 0.016, 0.036, 0.016, 15, 0.158, 42, 5, 54, 0.15, 0.22, 1.3, 0, 0.45, 8),
    ("l3", 0.017, 0.074, 0.030, 32, 0.090, 34, 3, 48, 0.20, 0.30, 0.9, 0, 0.15, 9),
    ("l4", 0.034, 0.094, 0.004, 44, 0.142, 40, 4, 30, 0.16, 0.22, 1.3, 0, 0.75, 10),
    ("l5", 0.056, 0.056, -0.014, 9, 0.130, 44, 5, 50, 0.12, 0.26, 1.1, 0, 1.00, 11),
    ("l6", 0.044, 0.138, -0.064, 60, 0.094, 58, 4, 26, 0.05, 0.28, 1.0, 1, 0.90, 6),
]
SHELVES = [dict(zip(KEYS, s), seed=i * 17 + 3) for i, s in enumerate(SHELVES)]
# the little ones on his shoulders and arms, baked beside the head and placed by build_hunter.py
SMALL = [dict(name="s%d" % i, length=0.042, wide=1.75, flesh=0.35, fan=70, lobes=k, face=0, arch=a, hang=h, ruffle=w, over=0, orange=o, bone=0, foot=0.030, seed=401 + i * 13,
              frame=(v3(3.0 + i * 0.2, 0, 0), v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)))
         for i, (k, a, h, w, o) in enumerate(((3, 0.16, 0.26, 1.0, 1.0), (4, 0.20, 0.22, 0.9, 0.9), (3, 0.12, 0.28, 1.2, 0.65)))]
SHEETS = SHELVES + SMALL
ASIDE = ["cord", "lock"] + [s["name"] for s in SMALL]        # baked here, worn elsewhere
BONES = 12
ROWS = [0, 0.40, 0.72, 0.88, 0.955, 0.985, 1.0]       # rings of points from root to rim
STEP = [4, 4, 2, 1, 1, 1, 1]                          # and how many rim points one point there stands for


def wave(x, seed, n=5):
    """Smooth, repeatable wobble along one number."""
    r = np.random.default_rng(seed)
    return sum(np.sin(x * r.uniform(1.0, 2.0) * (k + 1) + r.uniform(0, 6.28)) / (k + 1) for k in range(n)) / 1.6


def place(s):
    """Root point and axes: A out along the shelf, B across it, N off its upper face."""
    up = unit(v3(0, 0.36, 1.0))                         # the brow leans back
    t = np.clip(s["z"] / 0.17, 0, 1)
    root = CLEFT + v3(s["x"], 0.010 + 0.050 * t ** 1.5, s["z"])
    a = math.radians(s["dir"])
    A = unit(v3(math.cos(a), 0, 0) + up * math.sin(a))
    e = math.radians(s["face"])
    N = v3(0, -math.cos(e), math.sin(e))
    N = unit(N - A * (N @ A))
    if s["over"]:
        N = -N
    return root + unit(v3(0, -1, 0.3)) * s["fore"], A, np.cross(N, A), N


def shelf(s, nu, vs, frame=None):
    """Middle surface, its normal and half thickness on a grid.

    u runs across the fan (-1..1), vs from root to rim (0..1). One broad soft
    sheet: it arches off the root, waves more and more towards the rim, and the
    rim, thick and round, hangs over."""
    frame = frame or s.get("frame")
    root, A, B, N = frame or place(s)
    u = np.linspace(-1, 1, nu) if np.ndim(nu) == 0 else np.asarray(nu, float)
    U, V = np.meshgrid(u, np.asarray(vs, float), indexing="ij")
    k, seed, R0 = s["lobes"], s["seed"], s["length"]
    R, warp, scallop = rim_shape(s, U)
    fan = np.radians(s["fan"]) * U + 0.10 * V ** 2 * wave(U * 1.3, seed + 3)
    rho = R * V
    foot = s.get("foot", 0.014 + 0.11 * R0)
    P = root + (A[None, None] * np.cos(fan)[..., None] + B[None, None] * (np.sin(fan) * s.get("wide", 1.0))[..., None]) * rho[..., None] + B * (U * foot * (1 - 0.6 * V))[..., None]
    arch = 1.45 * s["arch"] * (1 - (1 - V) ** 2.4) - 1.35 * s["hang"] * V ** 6 * (0.75 + 0.35 * wave(U * 2.3, seed + 6))
    # every other lobe rides up, the ones between dip: a ruffle, not a pleat
    ruffle = s["ruffle"] * (0.135 * V ** 5.0 * np.sin(np.pi * 0.5 * k * (U + warp) + seed) + 0.060 * V ** 1.7 * wave(U * 1.4, seed + 4) + 0.056 * V ** 8 * np.sin(np.pi * 1.25 * k * (U + 1.4 * warp) + 2.0 * seed))
    puff = 0.075 * (scallop - 0.75) * V ** 7            # the notches between lobes stay at the rim
    P = P + N * (R0 * (arch + ruffle + puff))[..., None]
    if frame is None:                                   # on the head: wrapped round the skull
        P[..., 1] += (1.7 if not s["over"] else 0.9) * P[..., 0] ** 2 * smooth(0.01, 0.08, np.abs(P[..., 0]))
    du, dv = np.gradient(P, axis=0), np.gradient(P, np.asarray(vs, float), axis=1)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    if (n.reshape(-1, 3) @ N).mean() < 0:
        n = -n
    # like an ear lobe: thin across the middle, fat at the rim
    thick = 0.0150 - 0.0060 * smooth(0.0, 0.45, V) + 0.0070 * smooth(0.62, 0.93, V) + 0.0012 * wave(U * 4 + V * 2, seed + 5)
    thick *= min(R0 / 0.125, 1.0) ** 0.8
    half = thick * 0.5
    gap = (1 - V) * R
    half = np.where(gap < half, np.sqrt(np.maximum(half ** 2 - (half - gap) ** 2, 0)), half)
    half = half * np.sqrt(np.maximum(1 - np.clip((np.abs(U) - 0.965) / 0.035, 0, 1) ** 2, 0))          # shut at the sides too
    return P, n, half, U, V, R


def winds_up(P, n):
    """True when going across, then out, turns the way the normal points."""
    c = np.cross(P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1])
    return float((c * n[:-1, :-1]).sum()) > 0


def rim_shape(s, U):
    """Reach and angle of the rim across the fan (what shelf() uses)."""
    k, seed, R0 = s["lobes"], s["seed"], s["length"]
    warp = 0.15 * wave(U * 1.5, seed)
    turn = k * (U + warp) / 2 + 0.3 + seed * 0.37
    scallop = (np.sin(np.pi * turn) ** 2 + 0.03) ** 0.42      # broad round lobes, soft notches
    deep = 0.115 + 0.050 * wave(U * 2.1, seed + 1)
    minor = (np.sin(np.pi * (turn * 2.4 + 0.5 * wave(U * 2.7, seed + 8))) ** 2 + 0.05) ** 0.5
    outline = np.maximum(1 - np.abs(U) ** 3.2, 0) ** 0.5
    R = R0 * np.maximum(outline, 0.20) * (1 + deep * (scallop - 0.76) + 0.048 * (minor - 0.7) + 0.12 * wave(U * 1.6, seed + 2))
    return R, warp, scallop


def lobe_samples(s, n=None):
    """Places across the fan, even along the rim and closer where it bends."""
    n = n or (45 if s["length"] > 0.130 else 37 if s["length"] > 0.080 else 17)       # 4 k + 1, see shelf_low
    U = np.linspace(-1, 1, 4001)
    R, _, _ = rim_shape(s, U)
    fan = np.radians(s["fan"]) * U
    c = np.stack([np.cos(fan) * R, np.sin(fan) * R], 1)
    d = np.diff(c, axis=0)
    step = np.linalg.norm(d, axis=1)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    bend = np.abs(np.convolve(np.gradient(a), np.ones(41) / 41, "same"))
    w = np.concatenate([[0], np.cumsum(step + 0.0100 * bend)])
    return np.interp(np.linspace(0, w[-1], n), w, U).tolist()


def rim_spacing(n, power=1.9):
    return 1 - (1 - np.linspace(0, 1, n)) ** power


def shelf_high(s, nu=300, nv=130, frame=None):
    """Both faces with gills, wrinkles and drops, and their colours."""
    P, n, half, U, V, R = shelf(s, lobe_samples(s, nu), rim_spacing(nv), frame)
    r = np.random.default_rng(s["seed"])
    out = []
    q = P.reshape(-1, 3)
    broad = nz(q, 0.050, s["seed"], 2).reshape(U.shape)
    mid = nz(q, 0.014, s["seed"] + 1, 3).reshape(U.shape)
    fine = nz(q, 0.0042, s["seed"] + 2, 2).reshape(U.shape)
    rad = np.maximum(R * V, 1e-4)
    count = max(int(math.radians(s["fan"]) * 2 * s["length"] / 0.0046), 8)     # gills under it
    cu, cv = U.ravel() * math.radians(s["fan"]) * 2, V.ravel()
    # wrinkles that run out from the root but stay a few millimetres apart there: metres across, not degrees
    across, out_ = cu * 0.5 * s["length"] * s.get("wide", 1.0) * (0.34 + 0.66 * cv), cv * s["length"]
    lines = lambda w, l, k: nz(np.stack([across / w, out_ / l, np.full(U.size, s["seed"] * 1.3)], 1) + 0.35 * np.stack([broad.ravel()] * 3, 1), 1.0, s["seed"] + k, 2).reshape(U.shape)
    fold, crease, hair = lines(0.024, 0.090, 7), lines(0.0085, 0.050, 8), lines(0.0030, 0.030, 12)
    crinkle = np.sin(np.pi * s["lobes"] * 5.2 * (U + 0.10 * wave(U * 4, s["seed"] + 13)))
    small = min(s["length"] / 0.12, 1.0)
    for face in (1, -1):
        gap = (1 - V) * R
        rim = smooth(0.026 * small, 0.008 * small, gap + 0.006 * broad)
        if face < 0:
            ang = U * count / 2 + 0.45 * wave(V * 4 + U * 3, s["seed"] + 6) + 0.35 * mid
            g1, g2 = np.abs(np.sin(np.pi * ang)) ** 0.9, np.abs(np.sin(np.pi * ang * 2 + 0.6)) ** 0.9
            split = smooth(0.35, 0.65, V)
            gill = (g1 * (1 - split) + np.minimum(g1, g2) * split) * (1 - rim) * smooth(0.02, 0.15, V)
            h = -gill * 0.0026 * small + 0.0006 * mid
            deep = gill * 0.75
        else:
            # flesh: a few fat folds that run in to the root and die out half way, then only soft wrinkles
            near = 1 - smooth(0.16, 0.62, V + 0.12 * broad)
            furrow = smooth(0.20, 0.0, np.abs(fold))
            h = near * (0.0044 * (0.5 - furrow) + 0.0016 * crease) * small + (0.0015 * crease + 0.0007 * hair) * smooth(0.2, 0.5, V) * (1 - 0.6 * rim) * small + 0.0020 * broad * V + 0.0016 * mid
            deep = near * furrow * 0.55
        h = h + 0.00040 * fine + rim * small * (0.0022 * nz(q, 0.0100, s["seed"] + 9, 2).reshape(U.shape) + 0.0009 * crinkle * smooth(0.0, 0.012, gap))
        # drops standing on the wet face
        drops = np.zeros_like(h)
        for _ in range(int(30 * (s["length"] / 0.14) ** 2) if face > 0 else 4):
            i, j = r.integers(4, nu - 4), int(nv * r.uniform(0.06, 0.93) ** 0.8)
            c, dr = P[i, j], r.uniform(0.0008, 0.0026)
            d = np.linalg.norm(P[max(i - 24, 0):i + 24, max(j - 24, 0):j + 24] - c, axis=-1) / dr
            block = drops[max(i - 24, 0):i + 24, max(j - 24, 0):j + 24]
            np.maximum(block, np.sqrt(np.maximum(1 - d * d, 0)) * dr * 0.5, out=block)
        co = P + n * (face * (half + h * smooth(0.0, 0.0022, half) + drops))[..., None]
        # colour: raw red flesh at the root, then mauve, then cream; the rim turns orange in its last two centimetres
        cream = mix(np.tile(v3(0.610, 0.565, 0.400), (U.size, 1)), (0.530, 0.425, 0.265), smooth(-0.05, 0.65, broad.ravel() + 0.25 * mid.ravel()))
        cream = mix(cream, (0.690, 0.650, 0.490), smooth(0.05, 0.6, crease.ravel() + 0.4 * hair.ravel()) * 0.35)
        cream = mix(cream, (0.400, 0.245, 0.140), smooth(-0.12, -0.55, crease.ravel() + 0.6 * hair.ravel()) * 0.24)
        if face < 0:
            cream = mix(cream, (0.500, 0.290, 0.150), np.full(U.size, 0.55))
        orange = mix(np.tile(v3(0.600, 0.250, 0.080), (U.size, 1)), (0.410, 0.125, 0.040), smooth(0.05, 0.55, mid.ravel()))
        orange = mix(orange, (0.680, 0.420, 0.200), smooth(0.05, 0.50, fine.ravel() + 0.5 * crease.ravel()) * 0.6)
        edge = smooth(0.034 * small, 0.012 * small, gap + 0.0090 * broad * small + 0.0080 * mid * small + 0.0060 * crease * small) * (0.30 + 0.65 * s["orange"])
        col = mix(cream, orange, edge.ravel())
        col = mix(col, (0.520, 0.250, 0.110), (smooth(0.30, 0.95, V + 0.2 * crease) * s["orange"] * 0.50).ravel())
        if s["length"] < 0.08:
            col = mix(col, (0.450, 0.265, 0.125), np.full(U.size, 0.45))
        flesh = (1 - smooth(0.10, 0.44, V + 0.14 * broad + 0.10 * crease)) * s.get("flesh", 1.0)
        col = mix(col, (0.430, 0.190, 0.160), (np.exp(-((V - 0.42 - 0.12 * broad) / 0.14) ** 2) * 0.60 * s.get("flesh", 1.0)).ravel())
        col = mix(col, (0.265, 0.036, 0.042), (flesh * 0.93).ravel())
        col = mix(col, (0.360, 0.085, 0.080), (flesh * smooth(0.0, 0.5, crease) * 0.55).ravel())
        col = mix(col, (0.240, 0.085, 0.040) if face < 0 else (0.130, 0.018, 0.022), np.clip(deep.ravel(), 0, 1))
        spots = smooth(0.46, 0.62, nz(co.reshape(-1, 3), 0.0065, s["seed"] + 10, 2))
        col = mix(col, (0.240, 0.080, 0.030), spots * (0.1 + 0.9 * rim.ravel()) * 0.45)
        runs = smooth(0.12, 0.42, nz(np.stack([cu * 2.4, cv * 0.8, np.full(U.size, 3.3)], 1), 1.0, s["seed"] + 11, 2)).reshape(U.shape)
        wet = 0.72 + 0.10 * mid + 0.08 * fine - 0.36 * runs - 0.34 * flesh
        wet = np.where(drops > 1e-5, 0.09, wet)
        thin = np.clip(0.30 + 0.70 * smooth(0.35, 0.92, V), 0, 1) * (1 - 0.6 * flesh) * (1 - 0.3 * deep)
        out.append((co, col, np.clip(wet, 0.09, 1).ravel(), thin.ravel()))
    return out


def shelf_low(s, nu, frame=None):
    """The phone version: many points round the rim, few at the root.

    Returns points, faces, flat petal coordinates, and for every corner its
    place (upper or under, column, row) so baked coordinates can be looked up."""
    P, n, half, U, V, R = shelf(s, nu, ROWS, frame)
    nu, nv = len(U), len(ROWS)
    up = winds_up(P, n)
    fan = np.radians(s["fan"]) * U
    foot = s.get("foot", 0.014 + 0.11 * s["length"])
    flat = np.stack([np.cos(fan) * R * V, np.sin(fan) * s.get("wide", 1.0) * R * V + U * foot * (1 - 0.6 * V)], -1)
    rim = flat[:, -1]
    t = np.gradient(rim, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    off = np.stack([t[:, 1], -t[:, 0]], 1)
    off *= np.sign((off * (rim - rim.mean(0))).sum())
    ends = np.stack([-np.sin(fan[:, 0]), np.cos(fan[:, 0])], 1) * (np.sign(U[:, 0]) * smooth(0.90, 1.0, np.abs(U[:, 0])) * 0.0080 * min(s["length"] / 0.125, 1.0))[:, None]
    flat = flat + ends[:, None, :]
    flat = flat + off[:, None, :] * (np.array([0, 0, 0, 0.0005, 0.0030, 0.0062, 0.0105]) * min(s["length"] / 0.125, 1.0) ** 0.8)[None, :, None]
    co, index, faces, uvs, keys = [], {}, [], [], []
    def point(under, i, j):
        k = (0 if j == nv - 1 else under, i, j)
        if k not in index:
            index[k] = len(co)
            co.append(P[i, j] + n[i, j] * half[i, j] * (-1 if under and j < nv - 1 else 1))
        return index[k]
    def face(under, *at):
        at = at if up != bool(under) else at[::-1]
        faces.append(tuple(point(under, *a) for a in at))
        uvs.append([(flat[a][0], flat[a][1] * (-1 if under else 1) + under) for a in at])
        keys.append([(under, a[0], a[1]) for a in at])
    for under in (0, 1):
        small = s["length"] < 0.08
        rows = ([0, 2, 3, 5, 6] if small else [0, 1, 2, 3, 4, 5, 6]) if not under else [0, 2, 6] if small else [0, 2, 3, 5, 6]
        for a, b in zip(rows, rows[1:]):
            sa, sb = STEP[a], STEP[b]
            for i in range(0, nu - 1, sa):
                if sa == sb:
                    face(under, (i, a), (i + sa, a), (i + sa, b), (i, b))
                else:                                  # one step inside, sa / sb outside
                    m = i + sa // 2
                    k = i
                    while k < i + sa:
                        face(under, ((i if k < m else i + sa), a), (k + sb, b), (k, b))
                        k += sb
                    face(under, (i, a), (i + sa, a), (m, b))
    return np.array(co), faces, uvs, keys


# ------------------------------------------------------------------ skull, cleft, mouth

def grid_faces(nu, nv, wrap=False):
    a = np.arange(nu * nv).reshape(nu, nv)
    out = []
    for i in range(nu if wrap else nu - 1):
        k = (i + 1) % nu
        for j in range(nv - 1):
            out.append((int(a[i, j]), int(a[k, j]), int(a[k, j + 1]), int(a[i, j + 1])))
    return out


DOME = v3(0.008, -0.116, 1.812)
DOME_R = v3(0.066, 0.060, 0.058)


def dome(nu, nv, fine):
    """The top of the skull, burst: plates of bone pushed apart."""
    a, t = np.meshgrid(np.linspace(0, 2 * np.pi, nu), np.linspace(0.02, 1.95, nv), indexing="ij")
    axis = unit(v3(0.05, -0.62, 0.78))
    e1 = unit(np.cross(axis, v3(0, 0, 1)))
    e2 = np.cross(axis, e1)
    d = axis * np.cos(t)[..., None] + (e1 * np.cos(a)[..., None] + e2 * np.sin(a)[..., None]) * np.sin(t)[..., None]
    P = DOME + d * DOME_R
    q = P.reshape(-1, 3)
    P = P + d * (0.0030 * nz(q, 0.05, 301, 2).reshape(a.shape))[..., None]
    if not fine:
        return P, a, t, None
    from mathutils import noise
    warp = np.stack([nz(q, 0.020, 302 + k, 3) for k in range(3)], 1) * 0.0075
    crack, lift = np.empty(len(q)), np.empty(len(q))
    for i, p in enumerate((q + warp).tolist()):
        dd, pts = noise.voronoi(Vector(p) / 0.046)
        crack[i] = dd[1] - dd[0]
        lift[i] = noise.noise(pts[0] * 7.7)
    small, tiny = nz(q, 0.012, 306, 3), nz(q, 0.0035, 307, 2)
    hair = np.abs(nz(q, 0.024, 308, 3))
    gap = smooth(0.13 + 0.05 * small, 0.03, crack)
    h = lift * 0.0040 * (1 - gap) - 0.0085 * gap + 0.0022 * smooth(0.30, 0.14, crack) * (1 - gap) - 0.0010 * smooth(0.030, 0.0, hair) + 0.0011 * small + 0.0004 * tiny
    P = P + d * h.reshape(a.shape)[..., None]
    col = mix(np.tile(v3(0.450, 0.380, 0.275), (len(q), 1)), (0.310, 0.240, 0.165), smooth(-0.3, 0.5, nz(q, 0.030, 309, 3)))
    col = mix(col, (0.520, 0.470, 0.380), smooth(0.1, 0.5, small) * 0.5)
    col = mix(col, (0.070, 0.035, 0.024), smooth(0.030, 0.0, hair) * 0.75)
    col = mix(col, (0.200, 0.045, 0.038), smooth(0.30, 0.10, crack) * 0.70)
    col = mix(col, (0.090, 0.009, 0.012), gap)
    col = mix(col, (0.110, 0.018, 0.022), smooth(1.05, 1.6, t.ravel() + 0.3 * small))
    rough = 0.42 + 0.14 * small + 0.12 * tiny - gap * 0.26 - smooth(0.3, 0.1, crack) * 0.10
    return P, a, t, (col, np.clip(rough, 0.1, 1), np.zeros(len(q)))


def cleft(ns, nt, fine):
    """The split from the skull down between the brows to the lip."""
    s, t = np.meshgrid(np.linspace(0, 1, ns), np.linspace(-1, 1, nt), indexing="ij")
    mid = curve([CLEFT + v3(0, 0.002, -0.012), CLEFT + v3(-0.001, -0.004, 0.008), CLEFT + v3(0.001, 0.006, 0.045), CLEFT + v3(0.003, 0.020, 0.090), CLEFT + v3(0.010, 0.050, 0.142)], ns)
    wide = 0.014 + 0.046 * smooth(0.0, 0.45, s)
    sway = 0.0035 * np.sin(s * 11 + 1)
    N = unit(v3(0, -1, 0.35))
    vee = np.abs(t)
    P = mid[:, None, :] + v3(1, 0, 0) * (t * wide + sway)[..., None] + N * (0.014 - 0.021 * (1 - vee) ** 1.6 * (0.55 + 0.45 * np.sin(np.pi * np.clip(s * 1.05, 0, 1))))[..., None]
    P[..., 1] += 9.0 * np.maximum(np.abs(P[..., 0]) - 0.020, 0) ** 2
    if not fine:
        return P, s, t, None
    q = P.reshape(-1, 3)
    a, b, c = nz(q, 0.020, 401, 3).reshape(s.shape), nz(q, 0.0055, 402, 3).reshape(s.shape), nz(q, 0.0020, 403, 2).reshape(s.shape)
    folds = np.sin((s * 26 + vee * 5.5 * (0.8 + 0.4 * np.sign(t))) + 2.4 * a + 0.9 * np.sign(t))
    h = 0.0036 * folds * smooth(0.10, 0.5, vee) + 0.0024 * b + 0.0004 * c
    P = P + N * h[..., None] + v3(1, 0, 0) * (0.0025 * b * (1 - vee))[..., None]
    col = mix(np.tile(v3(0.300, 0.036, 0.040), (len(q), 1)), (0.160, 0.016, 0.034), smooth(-0.3, 0.4, a.ravel()))
    col = mix(col, (0.420, 0.105, 0.085), (smooth(0.3, 1.0, folds) * smooth(0.3, 0.8, vee) * 0.6).ravel())
    col = mix(col, (0.060, 0.006, 0.009), ((1 - smooth(0.0, 0.16, vee)) * 0.60).ravel())
    col = mix(col, (0.110, 0.013, 0.018), smooth(-0.2, -0.9, folds).ravel() * 0.6)
    rough = 0.17 + 0.10 * b.ravel() + 0.06 * c.ravel()
    return P, s, t, (col, np.clip(rough, 0.07, 1), np.full(len(q), 0.12))


def arch(k, lower):
    """A place along a row of teeth, k from -1 to 1: point, outward, along."""
    a = k * 1.28
    c = v3(0, -0.150, 1.6545) if not lower else v3(0, -0.144, 1.6455)
    r = v3(0.0395, 0.042, 0) if not lower else v3(0.0365, 0.038, 0)
    p = c + v3(math.sin(a) * r[0], -math.cos(a) * r[1], 0)
    out = unit(v3(math.sin(a) / r[0], -math.cos(a) / r[1], 0))
    return p, out, np.cross(v3(0, 0, 1), out)


def teeth():
    """Brown, chipped, some gone. (points, rings, sides, lower, seed) each."""
    r = np.random.default_rng(66)
    out = []
    for lower in (False, True):
        n = 12 if not lower else 12
        for i in range(n):
            k = (i - (n - 1) / 2) / ((n - 1) / 2)
            if (not lower and i in (0, 6, 10, 11)) or (lower and i in (0, 9, 11)):
                continue
            p, o, along = arch(k * 0.98 + r.normal(0, 0.012), lower)
            back = abs(k) > 0.62
            w = (0.0055 if not back else 0.0066) * r.uniform(0.84, 1.10)
            d = 0.0040 if not back else 0.0056
            long = r.uniform(0.0150, 0.0195) if not back else r.uniform(0.0105, 0.0135)
            if r.random() < 0.30:
                long *= r.uniform(0.55, 0.78)
            down = unit(v3(0, 0, 1.0 if lower else -1.0) + o * r.normal(0.10, 0.10) + along * r.normal(0, 0.14))
            out.append((p, o, along, down, w, d, long, lower, int(r.integers(1000)), back))
    return out


def tooth(t, ns, nr, fine):
    p, o, along, down, w, d, long, lower, seed, back = t
    a, v = np.meshgrid(np.linspace(0, 2 * np.pi, ns, endpoint=False), 1 - (1 - np.linspace(0, 1, nr)) ** 2.2, indexing="ij")
    r = np.random.default_rng(seed)
    tip, slope = r.uniform(0.62, 0.92), r.normal(0, 0.28)
    sq = 1 / np.maximum(np.abs(np.cos(a)) ** 3.2 + np.abs(np.sin(a)) ** 3.2, 1e-6) ** (1 / 3.2)
    taper = (0.80 + 0.30 * np.sin(np.pi * np.clip(v * 0.75 + 0.12, 0, 1))) * (1 + (tip - 1) * smooth(0.55, 1.0, v))
    close = np.sqrt(np.maximum(1 - np.clip((v - 0.84) / 0.16, 0, 1) ** 2, 0.0004))
    x, y = np.cos(a) * sq * w * taper * close, np.sin(a) * sq * d * (taper * (1 - 0.45 * v) if not back else taper) * close
    z = v * long + slope * x * smooth(0.6, 1.0, v) - 0.004
    P = p + along * x[..., None] + o * y[..., None] + down * z[..., None]
    if not fine:
        return P, None
    q = P.reshape(-1, 3)
    n1, n2 = nz(q, 0.005, seed, 3), nz(q, 0.0014, seed + 1, 2)
    chip = smooth(0.80, 1.0, v.ravel()) * nz(q, 0.0035, seed + 2, 2)
    P = (q + (o * np.sin(a).ravel()[:, None] + along * np.cos(a).ravel()[:, None]) * (0.00035 * n1 + 0.00012 * n2)[:, None] + down * (0.0022 * chip)[:, None]).reshape(P.shape)
    col = mix(np.tile(v3(0.560, 0.440, 0.265), (len(q), 1)), (0.340, 0.215, 0.100), smooth(-0.1, 0.6, n1))
    col = mix(col, (0.170, 0.075, 0.032), smooth(0.48, 0.10, v.ravel() + 0.2 * n1) * 0.9)
    col = mix(col, (0.110, 0.055, 0.025), smooth(0.35, 0.6, nz(q * v3(1, 1, 0.3), 0.0022, seed + 3, 2)) * 0.8)
    return P, (col, np.clip(0.26 + 0.12 * n1 + 0.1 * n2, 0.1, 1), np.full(len(q), 0.05))


def gum(lower, n, m, fine):
    s, a = np.meshgrid(np.linspace(-1.12, 1.12, n), np.linspace(0, 2 * np.pi, m), indexing="ij")
    P = np.empty(s.shape + (3,))
    for i in range(n):
        p, o, along = arch(s[i, 0], lower)
        z = v3(0, 0, -1.0 if lower else 1.0)
        P[i] = p + z * 0.0035 - o * 0.001 + o * (np.cos(a[i]) * 0.0062)[:, None] + z * (np.sin(a[i]) * 0.0085)[:, None]
    if not fine:
        return P, None
    q = P.reshape(-1, 3)
    b, c = nz(q, 0.009, 501 + lower, 3), nz(q, 0.0025, 503, 2)
    out = P - P.mean(1, keepdims=True)
    P = P + out * (0.16 * b + 0.05 * c).reshape(s.shape)[..., None]
    col = mix(np.tile(v3(0.300, 0.050, 0.050), (len(q), 1)), (0.150, 0.020, 0.024), smooth(-0.2, 0.4, b))
    return P, (col, np.clip(0.16 + 0.08 * c, 0.08, 1), np.full(len(q), 0.2))


def tongue(n, m, fine):
    t, a = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 2 * np.pi, m), indexing="ij")
    mid = curve([v3(0, -0.085, 1.612), v3(0.001, -0.115, 1.628), v3(0.003, -0.145, 1.633), v3(0.004, -0.166, 1.626)], n)
    w = 0.0245 * np.sin(np.pi * np.clip(0.30 + 0.70 * t, 0, 1)) ** 0.5
    P = mid[:, None] + v3(1, 0, 0) * (np.cos(a) * w)[..., None] + v3(0, 0.15, 1) * (np.sin(a) * w * 0.42 - 0.0040 * np.exp(-(np.cos(a) / 0.18) ** 2) * (np.sin(a) > 0))[..., None]
    if not fine:
        return P, None
    q = P.reshape(-1, 3)
    b, c = nz(q, 0.010, 511, 3), nz(q, 0.0016, 512, 2)
    P = P + v3(0, 0, 1) * (0.0012 * b + 0.0006 * c).reshape(t.shape)[..., None]
    col = mix(np.tile(v3(0.340, 0.075, 0.070), (len(q), 1)), (0.190, 0.034, 0.038), smooth(-0.2, 0.5, b))
    return P, (col, np.clip(0.15 + 0.10 * c, 0.08, 1), np.full(len(q), 0.3))


def tendril(n, m, fine, length=0.20, rad=0.0055):
    """One straight cord: the map every cord and tendril on him wears."""
    t, a = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 2 * np.pi, m), indexing="ij")
    r = rad * (1 - 0.35 * t)
    P = np.stack([np.cos(a) * r + 2.0, np.sin(a) * r, t * length], -1)
    if not fine:
        return P, None
    q = P.reshape(-1, 3)
    b, c, d = nz(q * v3(1, 1, 0.35), 0.006, 601, 3), nz(q, 0.0018, 602, 2), nz(q, 0.020, 603, 2)
    rings = np.abs(np.sin(t.ravel() * length * 640 + 2.2 * b))
    h = 0.00070 * b + 0.00018 * c - 0.00045 * smooth(0.35, 0.0, rings) * smooth(-0.2, 0.3, d)
    P = P + (np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], -1)) * h.reshape(t.shape)[..., None]
    col = mix(np.tile(v3(0.570, 0.430, 0.300), (len(q), 1)), (0.440, 0.255, 0.170), smooth(-0.3, 0.4, d))
    col = mix(col, (0.620, 0.500, 0.350), smooth(0.1, 0.6, b) * 0.6)
    col = mix(col, (0.150, 0.045, 0.030), np.clip(smooth(0.30, 0.0, rings) * 0.5 + smooth(0.16, 0.0, t.ravel()) * 0.8, 0, 1))
    return P, (col, np.clip(0.42 + 0.16 * c, 0.1, 1), np.full(len(q), 0.45) + 0.4 * t.ravel())


def lock(n, m, fine):
    """A few dry hairs stuck together: the map of what is left on his scalp."""
    a, t = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m), indexing="ij")
    P = np.stack([a * 0.018 + 2.4, np.zeros_like(a), t * 0.050], -1)
    if not fine:
        return P, None
    q = P.reshape(-1, 3)
    hairs = nz(q * v3(1, 1, 0.06), 0.0011, 701, 2)
    P = P + v3(0, -1, 0) * (0.0004 * hairs).reshape(a.shape)[..., None]
    col = mix(np.tile(v3(0.460, 0.420, 0.345), (len(q), 1)), (0.170, 0.145, 0.115), smooth(0.25, -0.25, hairs))
    return P, (col, np.clip(0.62 + 0.15 * hairs, 0.3, 1), np.full(len(q), 0.05))


def scalp_hair(uv, body):
    """Thin wisps, most of them at the back and over the ears."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    r = np.random.default_rng(77)
    uv = uv.reshape(4, 4, 2)
    co, faces, uvs = [], [], []
    heart = v3(0, 0.010, 1.750)
    for _ in range(40):
        az, el = r.normal(0, 0.95), r.uniform(-0.05, 1.15)                  # 0 = straight back
        d = v3(math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))
        for _ in range(int(r.integers(2, 5))):
            hit = tree.ray_cast(Vector(heart + unit(d + r.normal(0, 0.05, 3)) * 0.4), Vector(-d))
            if hit[0] is None or hit[0][1] < -0.055:
                continue
            p, n = np.array(hit[0]), np.array(hit[1])
            step, wide, stray = r.uniform(0.008, 0.021), r.uniform(0.0007, 0.0015), r.uniform(0.0015, 0.0170) ** 1.0
            go = unit(v3(r.normal(0, 0.35), 0.25, -1.0))
            base, slot = len(co), r.uniform(0.25, 0.75)
            for k in range(5):
                go = unit(go + r.normal(0, 0.16, 3) + v3(0, 0, -0.25))
                along = unit(go - n * (go @ n))
                side = np.cross(along, n)
                w = wide * (1 - 0.8 * (k / 4) ** 1.5)
                lift = p + n * (0.0004 + stray * (k / 4) ** 1.3)
                co += [lift - side * w, lift + side * w]
                q = tree.find_nearest(Vector(p + along * step))
                p, n = np.array(q[0]), np.array(q[1])
            for k in range(4):
                faces.append((base + 2 * k, base + 2 * k + 1, base + 2 * k + 3, base + 2 * k + 2))
                u = [uv[k][0] + (uv[k][1] - uv[k][0]) * x for x in (slot - 0.03, slot + 0.03)] + [uv[k][3] + (uv[k][2] - uv[k][3]) * x for x in (slot + 0.03, slot - 0.03)]
                uvs.append([tuple(x) for x in u])
    print("hair triangles", len(faces) * 2)
    ob = object_from("hair", co, faces, uvs)
    give_weights(ob, ["head", "jaw"], np.tile([1.0, 0.0], (len(co), 1)))
    return ob


# ------------------------------------------------------------------ meshes

def object_from(name, co, faces, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(co, float).reshape(-1, 3).tolist(), [], faces)
    if uvs is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([x for f in uvs for x in f], np.float32).ravel())
    ob = show(me, name)
    return ob


def skin_attrs(ob, col, rough, thin):
    for n, v in (("c_r", col[:, 0]), ("c_g", col[:, 1]), ("c_b", col[:, 2]), ("c_rough", rough), ("c_thin", thin)):
        ob.data.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.clip(v, 0.0, 1.0).astype(np.float32))


def grid_uv(nu, nv, P, wrap=False):
    """Flat coordinates in metres, near enough for even texels."""
    du = np.linalg.norm(np.diff(P, axis=0), axis=-1).mean(1)
    dv = np.linalg.norm(np.diff(P, axis=1), axis=-1).mean(0)
    x, y = np.concatenate([[0], np.cumsum(du)]), np.concatenate([[0], np.cumsum(dv)])
    out = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            out.append([(x[i], y[j]), (x[i + 1], y[j]), (x[i + 1], y[j + 1]), (x[i], y[j + 1])])
    return out


def parts():
    """name, maker of the dense one, the phone one, bone. Made one at a time to save memory."""
    out = []
    for s in SHEETS:
        nu = lobe_samples(s)
        def high(s=s):
            sheets = shelf_high(s)
            n = sheets[0][0].shape[0] * sheets[0][0].shape[1]
            f = grid_faces(*sheets[0][0].shape[:2])
            up = winds_up(*shelf(s, 40, np.linspace(0, 1, 20))[:2])
            faces = [q if up else q[::-1] for q in f] + [tuple(i + n for i in (q[::-1] if up else q)) for q in f]
            ob = object_from("high", np.concatenate([x[0].reshape(-1, 3) for x in sheets]), faces)
            skin_attrs(ob, *(np.concatenate([x[k] for x in sheets]) for k in (1, 2, 3)))
            return ob
        out.append((s["name"], high, lambda s=s, nu=nu: shelf_low(s, nu)[:3], "frill_%d" % s["bone"]))
    def simple(name, fn, hi, lo, bone, jaw=False):
        def high():
            r = fn(*hi, True)
            P, extra = r[0], r[-1]
            P = jawed(P) if jaw else P
            ob = object_from("high", P, grid_faces(*P.shape[:2], wrap=name.startswith("tooth")))
            skin_attrs(ob, *extra)
            return ob
        def low():
            P = fn(*lo, False)[0]
            P = jawed(P) if jaw else P
            if name.startswith("tooth"):
                P = np.concatenate([P, P[:1]])
            return P.reshape(-1, 3), grid_faces(*P.shape[:2]), grid_uv(*P.shape[:2], P)
        out.append((name, high, low, bone))
    simple("dome", dome, (420, 220), (22, 10), "head")
    simple("cleft", cleft, (360, 220), (16, 11), "head")
    for lower in (False, True):
        simple("gum%d" % lower, lambda n, m, f, l=lower: gum(l, n, m, f), (220, 60), (15, 7), "jaw" if lower else "head", lower)
    simple("tongue", tongue, (160, 90), (8, 9), "jaw", True)
    for i, t in enumerate(teeth()):
        simple("tooth%d" % i, lambda n, m, f, t=t: tooth(t, n, m, f), (48, 40), (7, 5), "jaw" if t[7] else "head", t[7])
    simple("cord", tendril, (400, 60), (13, 8), "cord")
    simple("lock", lock, (90, 160), (2, 5), "lock")
    return out


def outward(ob):
    """Make sure closed parts face out (grids do not know which way they wind)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def face_front(ob, towards):
    """Open sheets: wind so that the mean normal agrees with a direction."""
    n = np.empty(len(ob.data.polygons) * 3)
    ob.data.polygons.foreach_get("normal", n)
    if n.reshape(-1, 3).mean(0) @ np.asarray(towards) < 0:
        ob.data.flip_normals()


def fix_normals(name, ob):
    if name in ("cleft", "lock"):
        face_front(ob, (0, -1, 0.3))
    elif name == "dome":
        face_front(ob, (0, -0.6, 0.8))
    else:
        outward(ob)


def low_parts():
    obs = []
    for name, high, low, bone in parts():
        co, faces, uvs = low()
        ob = object_from(name, co, faces, uvs)
        if name not in [s["name"] for s in SHEETS]:
            fix_normals(name, ob)
        ob["bone"] = bone
        obs.append((name, high, ob))
    return obs


# ------------------------------------------------------------------ maps

def bake_mat(what):
    mat = bpy.data.materials.new("b_" + what)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    A = lambda n: _node(nt, "ShaderNodeAttribute", {"attribute_name": n}).outputs["Fac"]
    if what == "normal":
        d = nt.nodes.new("ShaderNodeBsdfDiffuse")
        nt.links.new(d.outputs[0], out.inputs[0])
        return mat
    e, c = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeCombineColor")
    if what == "color":
        for i, n in enumerate(("c_r", "c_g", "c_b")):
            nt.links.new(A(n), c.inputs[i])
    else:
        ao = _node(nt, "ShaderNodeAmbientOcclusion", {"samples": 12})
        ao.inputs["Distance"].default_value = 0.05
        nt.links.new(ao.outputs["AO"], c.inputs[0])
        nt.links.new(A("c_rough"), c.inputs[1])
        nt.links.new(A("c_thin"), c.inputs[2])
    nt.links.new(c.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], out.inputs[0])
    return mat


def pack(obs):
    """All the pieces on one sheet, big ones where the face looks."""
    for o in bpy.data.objects:
        o.select_set(o in [x[2] for x in obs])
    for name, _, ob in obs:
        f = {"dome": 1.0, "cleft": 1.0, "cord": 0.8, "tongue": 0.7}.get(name, 1.35 if name.startswith("tooth") else 0.7 if name.startswith("gum") else 1.0)
        lay = ob.data.uv_layers[0].data
        uv = np.empty(len(lay) * 2)
        lay.foreach_get("uv", uv)
        lay.foreach_set("uv", (uv * f).astype(np.float32))
    bpy.context.view_layer.objects.active = obs[0][2]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake_growth(obs, size=2048, names=None):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
    ims = {w: image("g_" + w, size, fill=(0.5, 0.5, 1, 1) if w == "normal" else (0.35, 0.18, 0.09, 1) if w == "color" else (1, 0.4, 0.3, 1)) for w in ("color", "normal", "surface")}
    mats, targets = {w: bake_mat(w) for w in ims}, {}
    for w, im in ims.items():
        t = bpy.data.materials.new("t_" + w)
        t.use_nodes = True
        n = t.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = im
        t.node_tree.nodes.active = n
        targets[w] = t
    lows = [o for _, _, o in obs]
    s_len = {s["name"]: s["length"] for s in SHEETS}
    def fill(h, ob):
        """The nearest colours first, so that a ray that misses leaves flesh, not a hole."""
        n = len(h.data.vertices)
        co = np.empty(n * 3)
        h.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[::3]
        kd = KDTree(len(co))
        for i, p in enumerate(co.tolist()):
            kd.insert(p, i)
        kd.balance()
        ix = np.array([kd.find(v.co)[1] for v in ob.data.vertices]) * 3
        for a in ("c_r", "c_g", "c_b", "c_rough", "c_thin"):
            ob.data.attributes.new(a, "FLOAT", "POINT").data.foreach_set("value", attr(h.data, a)[ix].astype(np.float32))
        for w in ("color", "surface"):
            own = mats[w].copy()
            t = own.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = ims[w]
            own.node_tree.nodes.active = t
            for o in bpy.data.objects:
                o.hide_render = o is not ob
                o.select_set(o is ob)
            ob.data.materials.clear()
            ob.data.materials.append(own)
            sc.cycles.samples = 2
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.bake(type="EMIT", use_selected_to_active=False, margin=8, use_clear=False)
    for name, high, ob in obs:
        if names and name not in names:
            continue
        h = high()
        if name not in [s["name"] for s in SHEETS]:
            fix_normals(name, h)
        fill(h, ob)
        for w in ims:
            for o in bpy.data.objects:
                o.hide_render = not (o is h or o is ob or (w == "surface" and o in lows and o.name not in ASIDE))
                o.select_set(o in (h, ob))
            for o, m in ((h, mats[w]), (ob, targets[w])):
                o.data.materials.clear()
                o.data.materials.append(m)
            sc.cycles.samples = {"color": 2, "normal": 3, "surface": 8}[w]
            ob.visible_shadow = False
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.bake(type="NORMAL" if w == "normal" else "EMIT", use_selected_to_active=True, cage_extrusion=(0.0125 if s_len.get(name, 0) > 0.08 else 0.0075) if not name.startswith("tooth") else 0.002,
                                max_ray_distance=(0.027 if s_len.get(name, 0) > 0.08 else 0.017) if not name.startswith("tooth") else 0.006, margin=8, use_clear=False, normal_space="TANGENT")
        ob.visible_shadow = True
        me = h.data
        bpy.data.objects.remove(h)
        bpy.data.meshes.remove(me)
    out = {}
    for w, im in ims.items():
        px = np.empty(size * size * 4, np.float32)
        im.pixels.foreach_get(px)
        out[w] = px.reshape(size, size, 4)[..., :3]
    ao = out["surface"][..., 0]
    for axis in (0, 1, 0, 1):                           # eight rays a point leave hard edges where shelves cross
        ao = sum(np.roll(ao, k, axis) for k in range(-6, 7)) / 13
    out["surface"][..., 0] = ao
    out["color"] = out["color"] * (v3(0.66, 0.42, 0.36) + v3(0.34, 0.58, 0.64) * ao[..., None])
    os.makedirs(OUT, exist_ok=True)
    save_png(os.path.join(OUT, "growth_color.png"), out["color"], True)
    save_png(os.path.join(OUT, "growth_normal.png"), out["normal"], False)
    surf = out["surface"].reshape(size // 2, 2, size // 2, 2, 3).mean((1, 3))           # half size is plenty for this one
    save_png(os.path.join(OUT, "growth_surface.png"), surf, False)


def dressed(name, prefix):
    """The baked maps on a plain material, for looking at in Blender."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    def tex(part, space):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(OUT, prefix + "_" + part + ".png"), check_existing=True)
        t.image.colorspace_settings.name = space
        return t.outputs[0]
    nt.links.new(tex("color", "sRGB"), b.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex("surface", "Non-Color"), sep.inputs[0])
    nt.links.new(sep.outputs[1], b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex("normal", "Non-Color"), nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return mat


def studio(energy=1.0):
    """The light of the owner's picture: a hole in the ceiling, a weak front."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.010, 0.014, 0.012, 1)
    sc.world = w
    for name, loc, size, power in (("top", (0.1, -0.35, 3.0), 0.7, 34), ("front", (-0.5, -2.2, 1.9), 0.9, 13), ("rim", (0.5, 1.2, 2.6), 0.6, 16)):
        l = bpy.data.lights.new(name, "AREA")
        l.energy, l.size = power * energy, size
        o = bpy.data.objects.new(name, l)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector((0, -0.1, 1.6)) - o.location).to_track_quat("-Z", "Y").to_euler()


def context_body():
    d = np.load(os.path.join(WORK, "level2.npz"))
    me = bpy.data.meshes.new("ctx")
    T = d["T"][~under_growth(d["P"][d["T"]].mean(1), d["m_head"][d["T"]].mean(1), JOINT["head"], SRC["head"])]
    me.from_pydata(d["P"].tolist(), [], T.tolist())
    ob = show(me, "ctx")
    m = bpy.data.materials.new("ctx")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.27, 0.15, 0.10, 1)
    b.inputs["Roughness"].default_value = 0.35
    me.materials.append(m)
    return ob


def render(path, target, yaw, pitch, scale, w, h):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    camera(target, yaw, pitch, scale)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def spit(uv):
    """Strings of spit from the upper teeth to the lower, that stretch with the
    jaw, and a few drips that hang from the shelves."""
    r = np.random.default_rng(12)
    co, faces, uvs, top, low = [], [], [], [], []
    def string(a, b, sag, wa, wb, thick):
        n = 9
        for i in range(n):
            t = i / (n - 1)
            p = a + (b - a) * t
            p[2] = a[2] + (b[2] - a[2]) * (1 - (1 - t) ** (1 + sag * 130)) - sag * 0.4 * math.sin(math.pi * t)
            rad = thick * (0.35 + 0.65 * abs(2 * t - 1) ** 1.6 + (0.9 if 0.55 < t < 0.75 else 0.0) * r.uniform(0, 1))
            for j in range(3):
                q = 2 * math.pi * j / 3
                co.append(p + v3(math.cos(q), math.sin(q), 0) * rad)
                w = wa + (wb - wa) * t
                top.append(1 - w)
                low.append(w)
        base = len(co) - n * 3
        for i in range(n - 1):
            for j in range(3):
                k = (j + 1) % 3
                faces.append(tuple(base + x for x in (i * 3 + j, i * 3 + k, i * 3 + 3 + k, i * 3 + 3 + j)))
                uvs.append([(0.0, i / n), (1.0, i / n), (1.0, (i + 1) / n), (0.0, (i + 1) / n)])
    # from tooth to tooth, never straight across: each sags and thickens where it hangs lowest
    for k, k2, sag, thick in ((-0.66, -0.30, 0.012, 0.0009), (-0.42, -0.55, 0.004, 0.0014), (-0.22, 0.12, 0.016, 0.0007), (0.10, 0.00, 0.003, 0.0015), (0.30, 0.64, 0.013, 0.0008), (0.52, 0.40, 0.005, 0.0013), (0.74, 0.34, 0.018, 0.0007)):
        a, o, _ = arch(k, False)
        b, o2, _ = arch(k2, True)
        string(a + v3(0, 0, -0.014) + o * 0.003, jawed(b + v3(0, 0, 0.011) + o2 * 0.004), sag, 0.0, 1.0, thick * 0.62)
    for k in (-0.55, 0.15, 0.6):
        b, o2, _ = arch(k, True)
        p = jawed(b + o2 * 0.016 + v3(0, 0, -0.004))
        string(p, p + v3(0.002, -0.003, -r.uniform(0.018, 0.045)), 0.0, 1.0, 1.0, 0.0006)
    for n, u, v in (("r1", 11, 5), ("r1", 16, 5), ("l1", 8, 5), ("r5", 14, 5), ("l6", 9, 5), ("l2", 6, 5)):
        s = next(x for x in SHELVES if x["name"] == n)
        P = shelf(s, lobe_samples(s), ROWS)[0]
        p = P[min(u * 2, len(P) - 2), -1]
        string(p, p + v3(0.002, 0, -r.uniform(0.012, 0.045)), 0.0, 0.0, 0.0, 0.0006)
    ob = object_from("spit", co, faces, uvs)
    outward(ob)
    give_weights(ob, ["head", "jaw"], np.stack([top, low], 1))
    return ob


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    if STAGE == "look":                 # shape only, clay, dense meshes at low count
        lows = low_parts()
        ctx = context_body()
        for n, _, o in lows:
            if n in ASIDE:
                bpy.data.objects.remove(o)
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light, sh.show_cavity, sh.cavity_type, sh.color_type, sh.single_color = "STUDIO", True, "BOTH", "SINGLE", (0.72, 0.52, 0.38)
        render(os.path.join(WORK, "h_front.png"), (0.005, 0, 1.709), 0, 0, 0.62, 860, 700)
        render(os.path.join(WORK, "h_side.png"), (0, -0.08, 1.75), -90, 0, 0.46, 560, 700)
        render(os.path.join(WORK, "h_three.png"), (0, -0.08, 1.75), 38, 12, 0.46, 700, 700)
        render(os.path.join(WORK, "h_back.png"), (0, -0.05, 1.75), 180, 0, 0.46, 560, 700)
        P = np.concatenate([np.array([v.co for v in o.data.vertices]) for n, _, o in lows if n in [x["name"] for x in SHELVES]])
        print("frills: wide, deep, high", np.ptp(P, 0).round(3), "from", P.min(0).round(3))
        print("triangles", sum(len(p.vertices) - 2 for n, _, o in lows if n not in ASIDE for p in o.data.polygons))
    if STAGE == "bake":
        lows = low_parts()
        pack(lows)
        saved, corners = {}, {}
        for n, _, o in lows:
            uv = np.empty(len(o.data.loops) * 2)
            o.data.uv_layers[0].data.foreach_get("uv", uv)
            saved[n] = uv.reshape(-1, 2)
        for s in SHEETS:
            keys = shelf_low(s, lobe_samples(s))[3]
            flat = [k for f in keys for k in f]
            corners[s["name"]] = {k: tuple(u) for k, u in zip(flat, saved[s["name"]])}
        bake_growth(lows)
        # last, so that a bake that dies leaves the old maps with their old coordinates
        pickle.dump(dict(uv=saved, corners=corners, small=SMALL, nu={s["name"]: lobe_samples(s) for s in SHEETS}), open(os.path.join(WORK, "growth.pkl"), "wb"))
        ctx = context_body()
        mat = dressed("growth", "growth")
        for n, _, o in lows:
            o.hide_render = n in ASIDE
            o.data.materials.clear()
            o.data.materials.append(mat)
        ctx.hide_render = False
        studio()
        render(os.path.join(WORK, "hb_front.png"), (0.005, 0, 1.709), 0, 0, 0.963, 1344, 756)
        render(os.path.join(WORK, "hb_three.png"), (0, -0.08, 1.75), 38, 10, 0.46, 700, 700)
    if STAGE == "export":
        book = pickle.load(open(os.path.join(WORK, "growth.pkl"), "rb"))
        turn = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation(-Vector(JOINT["head"]))      # its origin is the head joint
        tm = lambda p: np.array(turn @ Vector(p))
        table = {"head": (tm(JOINT["head"]), tm(JOINT["head_end"]), None), "jaw": (tm(JOINT["jaw"]), tm(jawed(JOINT["jaw_end"])), "head")}
        for b in range(BONES):
            s = next(x for x in SHELVES if x["bone"] == b)
            root, A, _, _ = place(s)
            table["frill_%d" % b] = (tm(root - A * 0.012), tm(root + A * s["length"] * 0.8), "head")
        rig = make_armature("Head", table)
        obs = []
        for n, _, o in low_parts():
            if n in ASIDE:
                bpy.data.objects.remove(o)
                continue
            o.data.uv_layers[0].data.foreach_set("uv", book["uv"][n].astype(np.float32).ravel())
            P = np.array([v.co for v in o.data.vertices])
            W = np.zeros((len(P), 2))
            bone = o["bone"]
            if bone.startswith("frill"):             # soft where it leaves the flesh
                s = next(x for x in SHELVES if x["name"] == n)
                root, A, _, _ = place(s)
                k = smooth(0.004, 0.045, (P - root) @ A)
            else:
                k = np.zeros(len(P))
            names = ["head", bone] if bone != "head" else ["head", "jaw"]
            W[:, 0], W[:, 1] = (1 - k, k) if bone.startswith("frill") or bone == "head" else (0.0, 1.0)
            give_weights(o, names, W)
            obs.append(o)
        body = context_body()
        obs.append(scalp_hair(book["uv"]["lock"], body))
        bpy.data.objects.remove(body)
        obs.append(spit(book["uv"]["cord"]))
        for o in obs:
            o.data.transform(turn)
            o.data.materials.clear()
            o.data.materials.append(bpy.data.materials.get("growth") or bpy.data.materials.new("growth"))
            if o.name == "spit":
                o.data.materials.clear()
                o.data.materials.append(bpy.data.materials.new("spit"))
        for o in bpy.data.objects:
            o.select_set(o in obs)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
        near = obs[0]
        sizes = [near]
        for name, n in (("mid", 2500), ("far", 750)):
            c = near.copy()
            c.data = near.data.copy()
            c.name = c.data.name = "head_" + name
            bpy.context.collection.objects.link(c)
            m = c.modifiers.new("d", "DECIMATE")
            m.ratio = n / sum(len(p.vertices) - 2 for p in c.data.polygons)
            m.use_collapse_triangulate = True
            for o in bpy.data.objects:
                o.select_set(o is c)
            bpy.context.view_layer.objects.active = c
            bpy.ops.object.modifier_apply(modifier="d")
            sizes.append(c)
        near.name = near.data.name = "head_near"
        for o in sizes:
            o.parent = rig
            o.modifiers.new("rig", "ARMATURE").object = rig
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
            print(o.name, "triangles", sum(len(p.vertices) - 2 for p in o.data.polygons))
        for o in bpy.data.objects:
            o.select_set(o in sizes or o is rig)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hunter_head.glb"), export_format="GLB", use_selection=True, export_yup=True, export_animations=False,
                                  export_skins=True, export_materials="EXPORT", export_vertex_color="NONE", export_tangents=False, export_apply=False)
