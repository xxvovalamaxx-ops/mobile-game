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
# half fan in degrees, lobes, how much it cups, rolls and ruffles; `over` ones
# stand up and curl forward, so what you see of them is gills. Last: its bone.
SHELVES = [
    # his right (left of the picture), front to back
    ("r1", -0.019, 0.022, 0.004, 184, 0.118, 40, 4, 0.10, 0.20, 1.0, 0, 0),
    ("r2", -0.018, 0.046, 0.026, 164, 0.092, 38, 3, 0.10, 0.18, 0.9, 0, 1),
    ("r3", -0.020, 0.074, 0.018, 146, 0.122, 40, 4, 0.18, 0.22, 1.2, 0, 2),
    ("r4", -0.022, 0.104, 0.012, 124, 0.104, 34, 4, 0.16, 0.26, 1.1, 0, 3),
    ("r5", -0.062, 0.044, -0.020, 180, 0.124, 40, 5, 0.12, 0.22, 1.1, 0, 4),
    ("r6", -0.066, 0.086, -0.028, 162, 0.118, 38, 4, 0.12, 0.24, 1.1, 0, 4),
    ("r7", -0.062, 0.122, -0.036, 140, 0.112, 40, 5, 0.06, 0.42, 1.0, 1, 5),
    ("r8", -0.036, 0.150, -0.064, 102, 0.108, 56, 6, 0.04, 0.46, 1.1, 1, 6),
    ("r9", -0.056, 0.142, -0.046, 122, 0.078, 40, 4, 0.06, 0.34, 0.9, 1, 6),
    # his left
    ("l1", 0.019, 0.022, 0.002, -4, 0.098, 40, 4, 0.10, 0.20, 1.0, 0, 7),
    ("l2", 0.020, 0.048, 0.022, 20, 0.126, 38, 5, 0.14, 0.20, 1.3, 0, 8),
    ("l3", 0.018, 0.084, 0.030, 40, 0.088, 22, 3, 0.10, 0.36, 0.7, 1, 9),
    ("l4", 0.030, 0.104, 0.004, 48, 0.128, 38, 5, 0.18, 0.24, 1.2, 0, 9),
    ("l5", 0.068, 0.082, -0.024, 24, 0.120, 40, 5, 0.12, 0.22, 1.1, 0, 10),
    ("l6", 0.062, 0.042, -0.022, 0, 0.120, 38, 4, 0.12, 0.20, 1.0, 0, 11),
    ("l7", 0.038, 0.156, -0.060, 72, 0.094, 48, 5, 0.05, 0.40, 1.0, 1, 6),
]
KEYS = "name x z fore dir length fan lobes cup roll ruffle over bone".split()
SHELVES = [dict(zip(KEYS, s), seed=i * 17 + 3) for i, s in enumerate(SHELVES)]
BONES = 12
ROWS = [0, 0.40, 0.72, 0.88, 0.955, 0.985, 1.0]       # rings of points from root to rim
STEP = [4, 4, 2, 1, 1, 1, 1]                          # and how many rim points one point there stands for


def wave(x, seed, n=5):
    """Smooth, repeatable wobble along one number."""
    r = np.random.default_rng(seed)
    return sum(np.sin(x * r.uniform(1.0, 2.0) * (k + 1) + r.uniform(0, 6.28)) / (k + 1) for k in range(n)) / 1.6


def place(s):
    """Root point and axes: A out along the shelf, B across it, N off its upper face."""
    up = unit(v3(0, 0.42, 1.0))                         # the brow leans back
    t = np.clip(s["z"] / 0.17, 0, 1)
    root = CLEFT + v3(s["x"], 0.050 * t ** 1.5, s["z"])
    a = math.radians(s["dir"])
    A = unit(v3(math.cos(a), 0, 0) + up * math.sin(a))
    N = unit(v3(0, -1.0, 0.80 if not s["over"] else 0.30))
    N = unit(N - A * (N @ A) + v3(0, 0, 0.34 if not s["over"] else 0.20))
    N = unit(N - A * (N @ A))
    if s["over"]:
        N = -N
    B = np.cross(N, A)
    return root + unit(v3(0, -1, 0.3)) * s["fore"], A, B, N


def shelf(s, nu, vs, frame=None):
    """Middle surface, its normal and half thickness on a grid.

    u runs across the fan (-1..1), vs from root to rim (0..1)."""
    root, A, B, N = frame or place(s)
    u = np.linspace(-1, 1, nu) if np.ndim(nu) == 0 else np.asarray(nu, float)
    U, V = np.meshgrid(u, np.asarray(vs, float), indexing="ij")
    k, seed, R0 = s["lobes"], s["seed"], s["length"]
    R, warp, scallop = rim_shape(s, U)
    fan = np.radians(s["fan"]) * 1.32 * U + 0.05 * V * wave(U, seed + 3)
    rho = R * V
    foot = s.get("foot", 0.012 + 0.10 * R0)
    P = root + (A[None, None] * np.cos(fan)[..., None] + B[None, None] * np.sin(fan)[..., None]) * rho[..., None] + B * (U * foot * (1 - 0.6 * V))[..., None]
    side = 1.0 - 2.0 * s["over"]
    lift = s["cup"] * rho ** 2 / R0 * 2.0
    # broad swells across the sheet, a quicker wave only at the rim, and a rim
    # that lips up on the front ones, curls over on the ones that stand behind
    ruffle = s["ruffle"] * R0 * (0.105 * V ** 1.6 * wave(U * 1.7, seed + 4) + 0.034 * V ** 3 * np.sin(np.pi * 0.5 * k * (U + warp) + seed))
    roll = (0.055 if not s["over"] else -s["roll"]) * R0 * smooth(0.60, 1.0, V) ** 1.6 * (0.6 + 0.5 * wave(U * 3.1, seed + 6))
    # flesh swells between the folds, and the folds run in to the root
    puff = 0.060 * R0 * (scallop - 0.80) * V ** 3.2
    P = P + N * (lift + ruffle + roll + puff)[..., None]
    if frame is None:                                   # on the head: wrapped round the skull
        P[..., 1] += 2.7 * (P[..., 0] ** 2) * smooth(0.02, 0.10, np.abs(P[..., 0])) * (0.55 if side > 0 else 0.35)       # wraps round the skull
    du, dv = np.gradient(P, axis=0), np.gradient(P, np.asarray(vs, float), axis=1)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    if (n.reshape(-1, 3) @ N).mean() < 0:
        n = -n
    thick = 0.0160 + (0.0108 - 0.0160) * smooth(0.0, 0.6, V) + 0.0050 * smooth(0.60, 0.92, V) + 0.0010 * wave(U * 5 + V * 3, seed + 5)
    thick *= 0.75 + 0.25 * min(R0 / 0.14, 1.1)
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
    warp = 0.16 * wave(U * 1.7, seed)
    turn = k * (U + warp) / 2 + 0.3 + seed * 0.37
    scallop = (np.sin(np.pi * turn) ** 2 + 0.006) ** 0.34      # round lobes, soft notches
    deep = 0.092 + 0.040 * wave(U * 2.1, seed + 1)
    outline = np.maximum(1 - np.abs(U) ** 2.8, 0) ** 0.45
    R = R0 * np.maximum(outline, 0.16) * (1 + deep * (scallop - 0.76) + 0.11 * wave(U * 1.9, seed + 2))
    return R, warp, scallop


def lobe_samples(s, n=None):
    """Places across the fan, even along the rim and closer where it bends."""
    n = n or (41 if s["length"] > 0.100 else 33)       # 4 k + 1, see shelf_low
    U = np.linspace(-1, 1, 4001)
    R, _, _ = rim_shape(s, U)
    fan = np.radians(s["fan"]) * 1.32 * U
    c = np.stack([np.cos(fan) * R, np.sin(fan) * R], 1)
    d = np.diff(c, axis=0)
    step = np.linalg.norm(d, axis=1)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    bend = np.abs(np.convolve(np.gradient(a), np.ones(41) / 41, "same"))
    w = np.concatenate([[0], np.cumsum(step + 0.0100 * bend)])
    return np.interp(np.linspace(0, w[-1], n), w, U).tolist()


def rim_spacing(n, power=1.9):
    return 1 - (1 - np.linspace(0, 1, n)) ** power


def shelf_high(s, nu=210, nv=88, frame=None):
    """Both faces with gills, wrinkles and drops, and their colours."""
    P, n, half, U, V, R = shelf(s, lobe_samples(s, nu), rim_spacing(nv), frame)
    r = np.random.default_rng(s["seed"])
    out = []
    q = P.reshape(-1, 3)
    broad = nz(q, 0.050, s["seed"], 2).reshape(U.shape)
    mid = nz(q, 0.014, s["seed"] + 1, 3).reshape(U.shape)
    fine = nz(q, 0.0042, s["seed"] + 2, 2).reshape(U.shape)
    rad = np.maximum(R * V, 1e-4)
    count = int(math.radians(s["fan"]) * 2.4 * s["length"] / 0.0042)
    for face in (1, -1):
        ang = U * count / 2 + 0.55 * wave(V * 5 + U * 3, s["seed"] + 6) + 0.5 * mid
        g1 = np.abs(np.sin(np.pi * ang)) ** 0.8
        g2 = np.abs(np.sin(np.pi * ang * 2 + 0.6)) ** 0.8
        split = smooth(0.35, 0.65, V)
        ridge = 1 - (g1 * (1 - split) + np.minimum(g1, g2) * split)             # 1 on the crest of a gill
        rim = smooth(0.74, 0.92, V + 0.07 * broad)
        if face < 0:
            depth = 0.0032 * smooth(0.03, 0.20, V) * (1 - rim)
            h = ridge * depth + 0.0006 * mid
            dark = (1 - ridge) * (1 - rim) * smooth(0.02, 0.15, V)
        else:
            fold = np.abs(nz(np.stack([U.ravel() * count * 0.16, V.ravel() * 0.9, np.full(U.size, s["seed"] * 1.3)], 1), 1.0, s["seed"] + 7, 2)).reshape(U.shape)
            root = 1 - smooth(0.30, 0.86, V + 0.16 * broad)
            h = root * (0.0034 * (1 - smooth(0.0, 0.34, fold)) + 0.0011 * ridge) + 0.0012 * mid + 0.0022 * broad * V
            dark = root * smooth(0.22, 0.0, fold) * 0.45 + root * (1 - ridge) * 0.22
        h = h + 0.00035 * fine + 0.0011 * rim * nz(q, 0.0085, s["seed"] + 8, 2).reshape(U.shape)
        # drops standing on the wet face
        drops = np.zeros_like(h)
        for _ in range(int(26 * (s["length"] / 0.14) ** 2)):
            i, j = r.integers(4, nu - 4), int(nv * r.uniform(0.08, 0.93) ** 0.8)
            c, dr = P[i, j], r.uniform(0.0010, 0.0030)
            d = np.linalg.norm(P[max(i - 24, 0):i + 24, max(j - 24, 0):j + 24] - c, axis=-1) / dr
            block = drops[max(i - 24, 0):i + 24, max(j - 24, 0):j + 24]
            np.maximum(block, np.sqrt(np.maximum(1 - d * d, 0)) * dr * 0.55, out=block)
        co = P + n * (face * (half + h * smooth(0.0, 0.0022, half) + drops))[..., None]
        # colour: raw at the root, cream across, burnt orange on the rim
        X = co.reshape(-1, 3)
        cream = mix(np.tile(v3(0.590, 0.470, 0.315), (U.size, 1)), (0.470, 0.335, 0.205), smooth(-0.1, 0.6, broad.ravel()))
        if face < 0:
            cream = mix(cream, (0.500, 0.250, 0.095), np.full(U.size, 0.50))
        orange = mix(np.tile(v3(0.560, 0.215, 0.062), (U.size, 1)), (0.390, 0.105, 0.028), smooth(0.05, 0.55, mid.ravel()))
        orange = mix(orange, (0.600, 0.330, 0.140), smooth(0.15, 0.55, fine.ravel()) * 0.6)
        gap = (1 - V) * R + 0.0075 * broad + 0.0030 * mid                 # metres in from the rim
        col = mix(cream, orange, (smooth(0.026 if face > 0 else 0.040, 0.006, gap) * 0.92).ravel())
        flesh = 1 - smooth(0.10, 0.46, V + 0.12 * broad + 0.05 * mid)
        col = mix(col, (0.190, 0.026, 0.034), (flesh * 0.93).ravel())
        col = mix(col, (0.250, 0.060, 0.050), (np.exp(-((V - 0.42 - 0.10 * broad) / 0.13) ** 2) * 0.55).ravel())
        blush = np.abs(np.sin(U.ravel() * count * 0.21 + 2.0 * mid.ravel()))
        col = mix(col, (0.520, 0.270, 0.150), smooth(0.35, 0.0, blush) * smooth(0.25, 0.6, V.ravel()) * smooth(-0.3, 0.3, broad.ravel()) * 0.42)
        col = mix(col, (0.150, 0.045, 0.022) if face < 0 else (0.150, 0.040, 0.028), np.clip(dark.ravel() * 0.80, 0, 1))
        spots = smooth(0.42, 0.60, nz(X, 0.0065, s["seed"] + 9, 2))
        col = mix(col, (0.170, 0.050, 0.018), spots * rim.ravel() * 0.6)
        wet = 0.52 + 0.08 * mid + 0.08 * fine - 0.26 * smooth(0.05, 0.40, nz(q, 0.040, s["seed"] + 11, 2).reshape(U.shape)) - 0.16 * flesh
        wet = np.where(drops > 1e-5, 0.07, wet)
        thin = np.clip(0.30 + 0.70 * smooth(0.35, 0.92, V), 0, 1) * (1 - 0.6 * flesh) * (1 - 0.35 * dark)
        out.append((co, col, np.clip(wet, 0.06, 1).ravel(), thin.ravel()))
    return out


def shelf_low(s, nu, frame=None, stride=1):
    """The phone version: many points round the rim, few at the root.

    Returns points, faces, flat petal coordinates, and for every corner its
    place (upper or under, column, row) so baked coordinates can be looked up."""
    P, n, half, U, V, R = shelf(s, nu, ROWS, frame)
    nu, nv = len(U), len(ROWS)
    up = winds_up(P, n)
    fan = np.radians(s["fan"]) * 1.32 * U
    foot = s.get("foot", 0.012 + 0.10 * s["length"])
    flat = np.stack([np.cos(fan) * R * V, np.sin(fan) * R * V + U * foot * (1 - 0.6 * V)], -1)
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
        rows = [0, 1, 2, 3, 4, 5, 6] if not under and stride == 1 else [0, 2, 3, 5, 6] if stride == 1 else [0, 2, 5, 6]      # every row used here has baked corners
        for a, b in zip(rows, rows[1:]):
            sa, sb = min(STEP[a] * stride, 4), min(STEP[b] * stride, 4)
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


DOME = v3(0.014, -0.112, 1.832)
DOME_R = v3(0.062, 0.060, 0.056)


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
        dd, pts = noise.voronoi(Vector(p) / 0.036)
        crack[i] = dd[1] - dd[0]
        lift[i] = noise.noise(pts[0] * 7.7)
    small, tiny = nz(q, 0.012, 306, 3), nz(q, 0.0035, 307, 2)
    hair = np.abs(nz(q, 0.024, 308, 3))
    gap = smooth(0.13 + 0.05 * small, 0.03, crack)
    h = lift * 0.0040 * (1 - gap) - 0.0085 * gap + 0.0022 * smooth(0.30, 0.14, crack) * (1 - gap) - 0.0010 * smooth(0.030, 0.0, hair) + 0.0011 * small + 0.0004 * tiny
    P = P + d * h.reshape(a.shape)[..., None]
    col = mix(np.tile(v3(0.330, 0.270, 0.195), (len(q), 1)), (0.200, 0.150, 0.105), smooth(-0.3, 0.5, nz(q, 0.030, 309, 3)))
    col = mix(col, (0.430, 0.365, 0.275), smooth(0.1, 0.5, small) * 0.5)
    col = mix(col, (0.070, 0.035, 0.024), smooth(0.030, 0.0, hair) * 0.75)
    col = mix(col, (0.170, 0.035, 0.030), smooth(0.42, 0.12, crack) * 0.75)
    col = mix(col, (0.045, 0.004, 0.006), gap)
    col = mix(col, (0.110, 0.018, 0.022), smooth(1.05, 1.6, t.ravel() + 0.3 * small))
    rough = 0.42 + 0.14 * small + 0.12 * tiny - gap * 0.26 - smooth(0.3, 0.1, crack) * 0.10
    return P, a, t, (col, np.clip(rough, 0.1, 1), np.zeros(len(q)))


def cleft(ns, nt, fine):
    """The split from the skull down between the brows to the lip."""
    s, t = np.meshgrid(np.linspace(0, 1, ns), np.linspace(-1, 1, nt), indexing="ij")
    mid = curve([CLEFT + v3(0, 0.002, -0.012), CLEFT + v3(-0.001, -0.004, 0.008), CLEFT + v3(0.001, 0.006, 0.045), CLEFT + v3(0.003, 0.020, 0.090), CLEFT + v3(0.010, 0.050, 0.142)], ns)
    wide = 0.030 + 0.030 * smooth(0.0, 0.5, s)
    sway = 0.0035 * np.sin(s * 11 + 1)
    N = unit(v3(0, -1, 0.35))
    vee = np.abs(t)
    P = mid[:, None, :] + v3(1, 0, 0) * (t * wide + sway)[..., None] + N * (0.013 - 0.036 * (1 - vee) ** 1.6 * (0.55 + 0.45 * np.sin(np.pi * np.clip(s * 1.05, 0, 1))))[..., None]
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
    col = mix(col, (0.016, 0.0015, 0.003), ((1 - smooth(0.0, 0.24, vee)) * 0.92).ravel())
    col = mix(col, (0.070, 0.008, 0.012), smooth(-0.2, -0.9, folds).ravel() * 0.6)
    rough = 0.17 + 0.10 * b.ravel() + 0.06 * c.ravel()
    return P, s, t, (col, np.clip(rough, 0.07, 1), np.full(len(q), 0.12))


def arch(k, lower):
    """A place along a row of teeth, k from -1 to 1: point, outward, along."""
    a = k * 1.28
    c = v3(0, -0.150, 1.6545) if not lower else v3(0, -0.144, 1.6455)
    r = v3(0.0345, 0.040, 0) if not lower else v3(0.0320, 0.036, 0)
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
            if (not lower and i in (5, 9)) or (lower and i in (2, 9)) :
                continue
            p, o, along = arch(k * 0.98 + r.normal(0, 0.012), lower)
            back = abs(k) > 0.62
            w = (0.0048 if not back else 0.0060) * r.uniform(0.86, 1.10)
            d = 0.0036 if not back else 0.0052
            long = r.uniform(0.0125, 0.0165) if not back else r.uniform(0.0085, 0.011)
            if r.random() < 0.38:
                long *= r.uniform(0.45, 0.72)
            down = unit(v3(0, 0, 1.0 if lower else -1.0) + o * r.normal(0.10, 0.10) + along * r.normal(0, 0.14))
            out.append((p, o, along, down, w, d, long, lower, int(r.integers(1000)), back))
    return out


def tooth(t, ns, nr, fine):
    p, o, along, down, w, d, long, lower, seed, back = t
    a, v = np.meshgrid(np.linspace(0, 2 * np.pi, ns, endpoint=False), np.linspace(0, 1, nr), indexing="ij")
    r = np.random.default_rng(seed)
    tip, slope = r.uniform(0.62, 0.92), r.normal(0, 0.28)
    sq = 1 / np.maximum(np.abs(np.cos(a)) ** 3.2 + np.abs(np.sin(a)) ** 3.2, 1e-6) ** (1 / 3.2)
    taper = (0.80 + 0.30 * np.sin(np.pi * np.clip(v * 0.75 + 0.12, 0, 1))) * (1 + (tip - 1) * smooth(0.55, 1.0, v))
    close = np.where(v > 0.94, 0.55, 1.0) * np.where(v >= 1.0, 0.02, 1.0)
    x, y = np.cos(a) * sq * w * taper * close, np.sin(a) * sq * d * (taper * (1 - 0.45 * v) if not back else taper) * close
    z = v * long + slope * x * smooth(0.6, 1.0, v) - 0.004
    P = p + along * x[..., None] + o * y[..., None] + down * z[..., None]
    if not fine:
        return P, None
    q = P.reshape(-1, 3)
    n1, n2 = nz(q, 0.005, seed, 3), nz(q, 0.0014, seed + 1, 2)
    chip = smooth(0.80, 1.0, v.ravel()) * nz(q, 0.0035, seed + 2, 2)
    P = (q + (o * np.sin(a).ravel()[:, None] + along * np.cos(a).ravel()[:, None]) * (0.00035 * n1 + 0.00012 * n2)[:, None] + down * (0.0022 * chip)[:, None]).reshape(P.shape)
    col = mix(np.tile(v3(0.430, 0.315, 0.165), (len(q), 1)), (0.255, 0.145, 0.060), smooth(-0.1, 0.6, n1))
    col = mix(col, (0.095, 0.040, 0.016), smooth(0.55, 0.12, v.ravel() + 0.2 * n1) * 0.9)
    col = mix(col, (0.050, 0.022, 0.010), smooth(0.35, 0.6, nz(q * v3(1, 1, 0.3), 0.0022, seed + 3, 2)) * 0.8)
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
    w = 0.0215 * np.sin(np.pi * np.clip(0.30 + 0.70 * t, 0, 1)) ** 0.5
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
    col = mix(np.tile(v3(0.480, 0.330, 0.220), (len(q), 1)), (0.380, 0.190, 0.120), smooth(-0.3, 0.4, d))
    col = mix(col, (0.500, 0.360, 0.220), smooth(0.1, 0.6, b) * 0.6)
    col = mix(col, (0.150, 0.045, 0.030), np.clip(smooth(0.30, 0.0, rings) * 0.5 + smooth(0.16, 0.0, t.ravel()) * 0.8, 0, 1))
    return P, (col, np.clip(0.42 + 0.16 * c, 0.1, 1), np.full(len(q), 0.45) + 0.4 * t.ravel())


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
    for s in SHELVES:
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
    if name in ("cleft",):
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
        if name not in [s["name"] for s in SHELVES]:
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


def bake_growth(obs, size=1024, names=None):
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
            bpy.ops.object.bake(type="EMIT", use_selected_to_active=False, margin=5, use_clear=False)
    for name, high, ob in obs:
        if names and name not in names:
            continue
        h = high()
        if name not in [s["name"] for s in SHELVES]:
            fix_normals(name, h)
        fill(h, ob)
        for w in ims:
            for o in bpy.data.objects:
                o.hide_render = not (o is h or o is ob or (w == "surface" and o in lows and o.name != "cord"))
                o.select_set(o in (h, ob))
            for o, m in ((h, mats[w]), (ob, targets[w])):
                o.data.materials.clear()
                o.data.materials.append(m)
            sc.cycles.samples = {"color": 2, "normal": 3, "surface": 8}[w]
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.bake(type="NORMAL" if w == "normal" else "EMIT", use_selected_to_active=True, cage_extrusion=0.0075 if not name.startswith("tooth") else 0.002,
                                max_ray_distance=0.019 if not name.startswith("tooth") else 0.006, margin=5, use_clear=False, normal_space="TANGENT")
        me = h.data
        bpy.data.objects.remove(h)
        bpy.data.meshes.remove(me)
    out = {}
    for w, im in ims.items():
        px = np.empty(size * size * 4, np.float32)
        im.pixels.foreach_get(px)
        out[w] = px.reshape(size, size, 4)[..., :3]
    ao = out["surface"][..., :1]
    out["color"] = out["color"] * (0.40 + 0.60 * ao)
    os.makedirs(OUT, exist_ok=True)
    save_png(os.path.join(OUT, "growth_color.png"), out["color"], True)
    save_png(os.path.join(OUT, "growth_normal.png"), out["normal"], False)
    save_png(os.path.join(OUT, "growth_surface.png"), out["surface"], False)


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
        n = 7
        for i in range(n):
            t = i / (n - 1)
            p = a + (b - a) * t + v3(0, 0, -sag * math.sin(math.pi * t))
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
    for k in (-0.62, -0.40, -0.22, 0.05, 0.30, 0.47, 0.70):
        a, o, _ = arch(k, False)
        b, o2, _ = arch(k * r.uniform(0.75, 1.1), True)
        string(a + v3(0, 0, -0.010) + o * 0.003, jawed(b + v3(0, 0, 0.008) + o2 * 0.004), 0.0, 0.0, 1.0, r.uniform(0.00055, 0.0011))
    for k in (-0.55, 0.15, 0.6):
        b, o2, _ = arch(k, True)
        p = jawed(b + o2 * 0.016 + v3(0, 0, -0.004))
        string(p, p + v3(0, -0.002, -r.uniform(0.025, 0.055)), 0.0, 1.0, 1.0, 0.0010)
    for n, u, v in (("r1", 11, 5), ("r1", 16, 5), ("l1", 8, 5), ("r5", 14, 5), ("l6", 9, 5), ("l2", 6, 5)):
        s = next(x for x in SHELVES if x["name"] == n)
        P = shelf(s, lobe_samples(s), ROWS)[0]
        p = P[min(u * 2, len(P) - 2), -1]
        string(p, p + v3(0, 0, -r.uniform(0.018, 0.060)), 0.0, 0.0, 0.0, 0.0010)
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
            if n == "cord":
                bpy.data.objects.remove(o)
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light, sh.show_cavity, sh.cavity_type, sh.color_type, sh.single_color = "STUDIO", True, "BOTH", "SINGLE", (0.72, 0.52, 0.38)
        render(os.path.join(WORK, "h_front.png"), (0.005, 0, 1.709), 0, 0, 0.62, 860, 700)
        render(os.path.join(WORK, "h_side.png"), (0, -0.08, 1.75), -90, 0, 0.46, 560, 700)
        render(os.path.join(WORK, "h_three.png"), (0, -0.08, 1.75), 38, 12, 0.46, 700, 700)
        render(os.path.join(WORK, "h_back.png"), (0, -0.05, 1.75), 180, 0, 0.46, 560, 700)
        print("triangles", sum(len(p.vertices) - 2 for n, _, o in lows if n != "cord" for p in o.data.polygons))
    if STAGE == "bake":
        lows = low_parts()
        pack(lows)
        saved, corners = {}, {}
        for n, _, o in lows:
            uv = np.empty(len(o.data.loops) * 2)
            o.data.uv_layers[0].data.foreach_get("uv", uv)
            saved[n] = uv.reshape(-1, 2)
        for s in SHELVES:
            keys = shelf_low(s, lobe_samples(s))[3]
            flat = [k for f in keys for k in f]
            corners[s["name"]] = {k: tuple(u) for k, u in zip(flat, saved[s["name"]])}
        bake_growth(lows)
        # last, so that a bake that dies leaves the old maps with their old coordinates
        pickle.dump(dict(uv=saved, corners=corners, shelves=SHELVES, nu={s["name"]: lobe_samples(s) for s in SHELVES}), open(os.path.join(WORK, "growth.pkl"), "wb"))
        ctx = context_body()
        mat = dressed("growth", "growth")
        for n, _, o in lows:
            o.hide_render = n == "cord"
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
            if n == "cord":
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
