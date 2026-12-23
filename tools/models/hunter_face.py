"""What is left of the hunter's face under the fungus, as numbers: the burst skull,
the wet cleft, the mouth with its torn lips, cheeks that are strands of flesh
stretched between the shelves and the jaw, teeth, tongue.

Every piece is a function (u, w, fine) -> points and, when fine, colour,
roughness and thinness; the phone version and the dense one share (u, w).
Modelled with the jaw already open by JAW_OPEN.
"""
from hunter_kit import *      # noqa: F401,F403
from hunter_frills import LIP, floor_y, wave, ridges

JAW_OPEN = 0.60
JAW = v3(0.0, -0.080, 1.682)


def jawed(p, a=JAW_OPEN):
    q = np.asarray(p, float) - JAW
    y, z = q[..., 1] * math.cos(a) - q[..., 2] * math.sin(a), q[..., 1] * math.sin(a) + q[..., 2] * math.cos(a)
    return np.stack([q[..., 0], y, z], -1) + JAW


def cells(P, scale, seed):
    """Cells: (distance to the wall between two of them, a number for each)."""
    from mathutils import noise
    off = Vector((seed * 7.1, seed * 3.3, seed * 5.7))
    wall, lot = np.empty(len(P)), np.empty(len(P))
    for i, p in enumerate((np.asarray(P) / scale).tolist()):
        d, at = noise.voronoi(Vector(p) + off)
        wall[i], lot[i] = d[1] - d[0], noise.noise(at[0] * 7.7)
    return wall, lot


def sheet_normals(P):
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


# ------------------------------------------------------------------ skull and cleft

DOME = v3(0.022, -0.114, 1.812)
DOME_R = v3(0.074, 0.076, 0.070)


def dome(u, w, fine):
    """The top of the skull, burst: plates of bone pushed apart. u round, w down."""
    a, t = np.meshgrid(u * 2 * np.pi, 0.02 + 1.75 * w, indexing="ij")
    axis = unit(v3(0.10, -0.66, 0.74))
    e1 = unit(np.cross(axis, v3(0, 0, 1)))
    e2 = np.cross(axis, e1)
    d = axis * np.cos(t)[..., None] + (e1 * np.cos(a)[..., None] + e2 * np.sin(a)[..., None]) * np.sin(t)[..., None]
    P = DOME + d * DOME_R
    q = P.reshape(-1, 3)
    P = P + d * (0.0030 * nz(q, 0.05, 301, 2).reshape(a.shape))[..., None]
    if not fine:
        return P
    warp = np.stack([nz(q, 0.020, 302 + k, 3) for k in range(3)], 1) * 0.0085
    crack, lift = cells(q + warp, 0.066, 0.62)
    small, tiny = nz(q, 0.012, 306, 3), nz(q, 0.0030, 307, 3)
    hair = np.abs(nz(q, 0.022, 308, 3))
    gap = smooth(0.075 + 0.03 * small, 0.02, crack)
    pits = smooth(0.25, 0.60, nz(q, 0.0042, 310, 2))
    h = lift * 0.0050 * (1 - gap) - 0.0080 * gap + 0.0014 * smooth(0.22, 0.09, crack) * (1 - gap) - 0.0013 * smooth(0.030, 0.0, hair) + 0.0014 * small + 0.0005 * tiny - 0.0008 * pits
    P = P + d * h.reshape(a.shape)[..., None]
    col = mix(np.tile(v3(0.430, 0.350, 0.270), (len(q), 1)), (0.270, 0.205, 0.150), smooth(-0.3, 0.5, nz(q, 0.026, 309, 3)))
    col = mix(col, (0.580, 0.500, 0.400), smooth(0.05, 0.5, small + 0.4 * tiny) * 0.6)
    col = mix(col, (0.090, 0.050, 0.034), np.maximum(smooth(0.034, 0.0, hair), pits * 0.6) * 0.8)
    col = mix(col, (0.170, 0.034, 0.030), smooth(0.20, 0.06, crack) * 0.80)
    col = mix(col, (0.050, 0.005, 0.007), gap)
    col = mix(col, (0.110, 0.015, 0.020), smooth(1.05, 1.50, t.ravel() + 0.35 * small))
    film = nz(q, 0.010, 311, 3)
    rough = 0.55 + 0.12 * small + 0.12 * tiny - gap * 0.36 - smooth(0.12, 0.34, film) * 0.26 - smooth(0.3, 0.1, crack) * 0.12
    return P, col, np.clip(rough, 0.08, 1), np.zeros(len(q))


def cleft(u, w, fine):
    """The split from the skull down between the brows, through the upper lip."""
    s, t = np.meshgrid(u, w * 2 - 1, indexing="ij")
    z = -0.016 + 0.150 * s
    half = np.interp(s, [0, 0.10, 0.30, 0.7, 1], [0.013, 0.050, 0.086, 0.089, 0.082])
    sway = 0.0030 * np.sin(s * 9 + 1) + 0.012 * smooth(0.6, 1.0, s)
    vee = np.clip(np.abs(t) * half / 0.034, 0, 1)
    deep = 0.030 * (1 - vee) ** 1.3 * np.interp(s, [0, 0.12, 0.5, 0.85, 1], [0.35, 0.8, 1.0, 0.8, 0.4])
    x = t * half + sway
    P = np.stack([x, floor_y(z) + 0.012 + deep + 0.125 * (1 - np.sqrt(np.maximum(1 - (x / 0.094) ** 2, 0))), LIP[2] + z], -1)
    if not fine:
        return P
    n = sheet_normals(P)
    n = n * np.sign(-n[..., 1:2])
    q = P.reshape(-1, 3)
    a, b, c = nz(q, 0.020, 401, 3).reshape(s.shape), nz(q, 0.0060, 402, 3).reshape(s.shape), nz(q, 0.0022, 403, 2).reshape(s.shape)
    folds = np.sin((s * 24 + vee * 5.5 * (0.8 + 0.4 * np.sign(t))) + 2.6 * a + 0.9 * np.sign(t))
    P = P + n * (0.0036 * folds * smooth(0.10, 0.5, vee) + 0.0030 * b + 0.0006 * c)[..., None]
    F = lambda x: np.asarray(x).ravel()
    col = mix(np.tile(v3(0.170, 0.018, 0.024), (len(q), 1)), (0.085, 0.008, 0.020), F(smooth(-0.3, 0.4, a)))
    col = mix(col, (0.300, 0.065, 0.060), F(smooth(0.3, 1.0, folds) * smooth(0.3, 0.8, vee) * 0.6))
    col = mix(col, (0.022, 0.002, 0.004), F((1 - smooth(0.05, 0.45, vee)) * 0.85))
    col = mix(col, (0.050, 0.005, 0.009), F(smooth(-0.2, -0.9, folds)) * 0.6)
    rough = 0.24 + 0.16 * b.ravel() + 0.10 * c.ravel()
    return P, col, np.clip(rough, 0.07, 1), np.full(len(q), 0.10)


# ------------------------------------------------------------------ lips, cheeks, chin

# Rings round the mouth, from the throat out to the edge of the jaw, each given at
# seven places from the top (12 o'clock) down his left side to the chin.
RINGS = [
    [(0, -0.062, 1.6262), (0.0008, -0.062, 1.6260), (0.0014, -0.062, 1.6255), (0.0016, -0.062, 1.6250), (0.0014, -0.062, 1.6245), (0.0008, -0.062, 1.6240), (0, -0.062, 1.6238)],
    [(0, -0.140, 1.674), (0.020, -0.140, 1.670), (0.035, -0.128, 1.652), (0.039, -0.116, 1.624), (0.036, -0.110, 1.600), (0.020, -0.112, 1.582), (0, -0.114, 1.577)],
    [(0, -0.186, 1.670), (0.022, -0.184, 1.665), (0.0405, -0.170, 1.650), (0.0445, -0.156, 1.620), (0.0415, -0.148, 1.592), (0.025, -0.149, 1.577), (0, -0.150, 1.572)],
    [(0, -0.197, 1.674), (0.024, -0.195, 1.669), (0.0430, -0.177, 1.651), (0.0470, -0.163, 1.620), (0.0445, -0.158, 1.587), (0.027, -0.163, 1.569), (0, -0.165, 1.564)],
    [(0, -0.200, 1.682), (0.027, -0.197, 1.676), (0.0455, -0.177, 1.653), (0.0495, -0.161, 1.619), (0.0475, -0.156, 1.582), (0.029, -0.160, 1.557), (0, -0.162, 1.552)],
    [(0, -0.196, 1.692), (0.033, -0.192, 1.686), (0.0515, -0.172, 1.657), (0.0555, -0.153, 1.616), (0.0520, -0.146, 1.576), (0.031, -0.146, 1.549), (0, -0.147, 1.544)],
    [(0, -0.190, 1.702), (0.050, -0.182, 1.696), (0.080, -0.148, 1.670), (0.080, -0.126, 1.612), (0.063, -0.127, 1.561), (0.035, -0.148, 1.536), (0, -0.155, 1.531)],
    [(0, -0.180, 1.715), (0.066, -0.160, 1.716), (0.101, -0.098, 1.690), (0.095, -0.080, 1.606), (0.069, -0.084, 1.549), (0.038, -0.114, 1.519), (0, -0.124, 1.514)],
    [(0, -0.160, 1.720), (0.064, -0.130, 1.720), (0.097, -0.070, 1.691), (0.092, -0.054, 1.604), (0.065, -0.070, 1.540), (0.036, -0.100, 1.503), (0, -0.106, 1.500)],
    [(0, -0.150, 1.720), (0.060, -0.110, 1.720), (0.086, -0.045, 1.690), (0.080, -0.030, 1.600), (0.054, -0.030, 1.500), (0.032, -0.026, 1.446), (0, -0.022, 1.436)],
]
REACH = 1.14                            # w runs on past the edge of the jaw (1.0) down the throat, where it sinks into his neck
RING_AT = np.array([0.0, 0.10, 0.20, 0.27, 0.34, 0.42, 0.62, 0.88, 1.0, REACH])

# Where the cheeks have given way: place (along the cheek from the nose, height), half width, half length, slant
TEARS = {1: [(0.063, 1.646, 0.0055, 0.022, -0.10), (0.082, 1.650, 0.0085, 0.027, 0.12), (0.102, 1.632, 0.0060, 0.030, 0.16), (0.071, 1.594, 0.0046, 0.021, 0.26), (0.090, 1.588, 0.0072, 0.022, 0.32), (0.057, 1.606, 0.0026, 0.014, 0.10)],
         -1: [(0.060, 1.640, 0.0040, 0.026, 0.02), (0.078, 1.632, 0.0070, 0.034, 0.18), (0.097, 1.650, 0.0085, 0.022, 0.10), (0.092, 1.592, 0.0050, 0.020, 0.36), (0.068, 1.578, 0.0036, 0.014, 0.30)]}


def around(pts, u):
    """A closed smooth ring through the seven places and their mirror images."""
    half = np.array(pts, float)
    ring = np.concatenate([half, (half * v3(-1, 1, 1))[-2:0:-1]])            # 12 of them
    x = np.asarray(u) * 12
    i = np.floor(x).astype(int)
    t = (x - i)[:, None]
    a, b, c, d = (ring[(i + k) % 12] for k in (-1, 0, 1, 2))
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


def mask(u, w, fine):
    """u once round the mouth from twelve o'clock over his left; w from the throat outwards."""
    from hunter_frills import cubic
    w = np.asarray(w, float) * REACH
    rings = np.stack([around(r, u) for r in RINGS], 1)
    P = np.einsum("bj,ajk->abk", cubic(RING_AT, w), rings)
    U, Wm = np.meshgrid(u, w, indexing="ij")
    ang = U * 2 * np.pi
    lip = np.exp(-((Wm - 0.285) / 0.075) ** 2)
    low = 0.5 - 0.5 * np.cos(ang)                              # 1 at the chin
    # uneven: torn up on one side, thick here and thin there
    wob = wave(np.sin(ang) * 1.7 + 0.6 * np.cos(ang * 2), 61)
    split = np.exp(-(np.sin(ang / 2) / 0.10) ** 2)               # the cleft goes through the upper lip
    P = P + v3(0, 0, 1)[None, None] * (0.018 * split * smooth(0.14, 0.24, Wm) * smooth(0.60, 0.40, Wm))[..., None]
    P = P + v3(0, 1, 0)[None, None] * (0.010 * split * lip)[..., None]
    n = sheet_normals(P)
    if n[len(u) // 2, int(len(w) * 0.7)] @ v3(0, -1, 0) < 0:
        n = -n
    side = np.abs(np.sin(ang)) ** 0.8
    q0 = P.reshape(-1, 3)
    swell = 0.0034 * lip * smooth(0.55, 0.95, low) + 0.0055 * wob * lip * (1 - 0.6 * split) + 0.0030 * wave(ang * 1.9 + 1, 62) * lip - 0.0035 * lip * side * (1 - low * 0.5)
    P = P + n * swell[..., None]
    if not fine:
        return P
    q = P.reshape(-1, 3)
    sh = U.shape
    F = lambda x: np.asarray(x).ravel()
    R = lambda x: np.asarray(x).reshape(sh)
    big, mid, small, tiny = R(nz(q, 0.030, 501, 2)), R(nz(q, 0.011, 502, 3)), R(nz(q, 0.0042, 503, 3)), R(nz(q, 0.0016, 504, 2))
    # skin stretched over the open jaw until it gave: smooth taut sheets, long tears with
    # rounded edges, dark wet flesh behind them
    along = np.arctan2(q[:, 0], -(q[:, 1] + 0.02)) * 0.115
    bx, bz = np.abs(along) + 0.0042 * F(big) + 0.0016 * F(mid), q[:, 2] + 0.006 * F(big)
    d = np.full(len(q), 9.0)
    for s, rows in TEARS.items():
        m = np.sign(along) == s
        for x, z, hw, hl, slant in rows:
            t = (bz[m] - z) / hl
            d[m] = np.minimum(d[m], np.sqrt(((bx[m] - x - slant * (bz[m] - z)) / hw) ** 2 + np.sign(t) * t ** 3 + 1e-9))      # pointed at both ends
    d = R(d)
    cheek = smooth(0.37, 0.47, Wm) * smooth(1.14, 1.02, Wm) * smooth(0.28, 0.55, side + 0.10 * big)
    neck = smooth(0.92, 1.02, Wm)
    hole = smooth(1.05, 0.62, d) * smooth(0.37, 0.44, Wm)
    edge = np.exp(-((d - 1.30) / 0.30) ** 2) * smooth(0.37, 0.44, Wm)
    pull = R(nz(np.stack([along - 0.22 * np.sign(along) * (q[:, 2] - 1.6), np.full(len(q), 0.3), q[:, 2] * 0.11], 1), 0.0072, 508, 2))           # the way it is stretched
    vein = smooth(0.055, 0.0, np.abs(R(nz(q, 0.026, 509, 3)))) * smooth(-0.1, 0.3, big + 0.5 * mid)
    chin = smooth(0.40, 0.50, Wm) * smooth(0.95, 0.78, Wm) * smooth(0.80, 0.45, side) * smooth(0.6, 0.9, low)
    inside = smooth(0.24, 0.17, Wm)
    crease = np.abs(np.sin(ang * 46 + 2.2 * mid * 3 + big * 4))      # the lips are cracked across
    rip = sum(np.exp(-((U - c - 0.10 * (Wm - 0.30)) / wd) ** 2) * k for c, wd, k in ((0.385, 0.0060, 1.0), (0.455, 0.0035, 0.7), (0.565, 0.0080, 1.0), (0.625, 0.0035, 0.6)))      # and torn through
    h = np.maximum(cheek, neck * 0.7) * (0.0021 * pull + 0.0005 * mid) + 0.0024 * edge - 0.0135 * hole + 0.0007 * vein * cheek + chin * (0.0040 * mid + 0.0008 * small)
    h = h + lip * (0.0020 * mid + 0.0003 * small - 0.0007 * smooth(0.35, 0.0, crease) - 0.0062 * rip) + 0.00025 * small + 0.00012 * tiny + inside * 0.0022 * mid
    P = P + n * h[..., None]
    col = mix(np.tile(v3(0.385, 0.225, 0.165), (len(q), 1)), (0.250, 0.100, 0.082), F(smooth(-0.25, 0.45, big + 0.4 * mid)))
    col = mix(col, (0.540, 0.360, 0.265), F(smooth(0.05, 0.55, pull) * 0.55))
    col = mix(col, (0.215, 0.050, 0.056), F(smooth(-0.05, -0.50, pull) * 0.70))
    col = mix(col, (0.180, 0.040, 0.066), F(vein * 0.55))
    col = mix(col, (0.300, 0.075, 0.066), F(edge * 0.60))
    col = mix(col, (0.150, 0.014, 0.020), F(smooth(1.10, 0.85, d) * smooth(0.37, 0.44, Wm)))
    col = mix(col, (0.040, 0.003, 0.006), F(hole * 0.92))
    col = mix(col, (0.190, 0.042, 0.042), F(neck * (0.45 + 0.35 * smooth(0.2, -0.3, pull))))
    col = mix(col, (0.055, 0.006, 0.010), F(smooth(1.01, 1.09, Wm + 0.03 * pull) * 0.95))          # and is lost in the wound below
    raw = mix(np.tile(v3(0.250, 0.034, 0.034), (len(q), 1)), (0.110, 0.012, 0.018), F(smooth(-0.2, 0.45, mid)))
    raw = mix(raw, (0.360, 0.120, 0.095), F(smooth(0.1, 0.6, small) * 0.45))
    col = col + (raw - col) * F(np.clip(chin * smooth(-0.75, -0.05, big + 0.5 * mid), 0, 1) * 0.94)[:, None]
    red = mix(np.tile(v3(0.330, 0.085, 0.092), (len(q), 1)), (0.150, 0.020, 0.032), F(smooth(-0.3, 0.4, mid + 0.5 * big)))
    red = mix(red, (0.360, 0.120, 0.105), F(smooth(0.1, 0.6, small + 0.4 * mid) * 0.5))
    red = mix(red, (0.070, 0.008, 0.012), F(smooth(0.30, 0.0, crease) * 0.6))
    red = mix(red, (0.060, 0.005, 0.010), F(np.clip(rip, 0, 1) * 0.85))
    lipped = np.clip(smooth(0.46, 0.36, Wm + 0.05 * mid + 0.03 * big + 0.10 * side) * smooth(0.14, 0.20, Wm), 0, 1)
    col = col + (red - col) * F(lipped)[:, None]
    col = mix(col, (0.090, 0.010, 0.014), F(smooth(0.22, 0.12, Wm)))
    col = mix(col, (0.004, 0.001, 0.001), F(smooth(0.13, 0.02, Wm)))
    film = R(nz(q, 0.0085, 505, 3)) + 0.3 * small
    wet = np.clip(smooth(-0.04, 0.20, film + 0.60 * lipped + 0.35 * chin + 0.5 * hole + 0.10 * pull), 0, 1)
    rough = 0.52 + 0.14 * small - 0.42 * wet
    thin = 0.16 + 0.30 * cheek * edge + 0.10 * lipped
    return P, col, np.clip(F(rough), 0.08, 1), F(np.clip(thin * (1 - hole), 0, 1))


# ------------------------------------------------------------------ teeth, gums, tongue

def arch(k, lower):
    """A place along a row of teeth, k from -1 (his right) to 1: point, outward, along."""
    a = k * 1.28
    c = v3(0, -0.150, 1.6565) if not lower else v3(0, -0.140, 1.6455)
    r = v3(0.0400, 0.036, 0) if not lower else v3(0.0375, 0.037, 0)
    p = c + v3(math.sin(a) * r[0], -math.cos(a) * r[1], 0)
    out = unit(v3(math.sin(a) / r[0], -math.cos(a) / r[1], 0))
    return p, out, np.cross(v3(0, 0, 1), out)


# place along the row, half width, half depth, length, how pointed, lean along the row
UPPER = [(-0.86, 0.0042, 0.0046, 0.011, 0.1, 0.05), (-0.66, 0.0040, 0.0044, 0.014, 0.2, 0.0), (-0.48, 0.0042, 0.0042, 0.015, 0.2, -0.05), (-0.25, 0.0070, 0.0040, 0.021, 0.0, 0.10),
         (0.26, 0.0050, 0.0044, 0.024, 0.75, -0.06), (0.47, 0.0052, 0.0044, 0.018, 0.25, 0.04), (0.68, 0.0046, 0.0044, 0.015, 0.35, 0.10), (0.88, 0.0044, 0.0046, 0.010, 0.1, 0.0)]
LOWER = [(-0.92, 0.0050, 0.0050, 0.014, 0.1, -0.10), (-0.70, 0.0052, 0.0048, 0.017, 0.2, -0.12), (-0.49, 0.0048, 0.0042, 0.017, 0.1, 0.05), (-0.29, 0.0042, 0.0038, 0.0145, 0.0, 0.0),
         (-0.10, 0.0044, 0.0038, 0.0135, 0.0, 0.04), (0.095, 0.0044, 0.0038, 0.0145, 0.0, -0.03), (0.28, 0.0043, 0.0038, 0.0155, 0.0, 0.03), (0.50, 0.0056, 0.0044, 0.0185, 0.15, 0.06), (0.75, 0.0052, 0.0048, 0.015, 0.2, 0.10)]


def teeth():
    r = np.random.default_rng(66)
    out = []
    for lower, row in ((False, UPPER), (True, LOWER)):
        for k, w, d, long, point, lean in row:
            if lower:
                w, long = w * 1.27, long * 1.55
            else:
                w, long = w * 1.22, long * 1.28
            p, o, along = arch(k, lower)
            if not lower:                                       # the gum is torn up towards the cleft
                p = p + v3(0, 0, 0.004 * (1 - abs(k)))
            down = unit(v3(0, 0, 1.0 if lower else -1.0) + o * r.normal(0.06, 0.07) + along * (lean + r.normal(0, 0.04)))
            out.append((p, o, along, down, w, d, long, point, lower, int(r.integers(1000))))
    return out


def tooth(t, u, w, fine):
    p, o, along, down, wide, deep, long, point, lower, seed = t
    a, v = np.meshgrid(u * 2 * np.pi, 1 - (1 - w) ** 1.9, indexing="ij")
    r = np.random.default_rng(seed)
    slope = r.normal(0, 0.16)
    sq = 1 / np.maximum(np.abs(np.cos(a)) ** 3.4 + np.abs(np.sin(a)) ** 3.4, 1e-6) ** (1 / 3.4)
    taper = np.interp(v, [0, 0.25, 0.60, 1.0], [0.66, 0.80, 1.0, 1.0 - 0.72 * point])
    close = np.sqrt(np.maximum(1 - np.clip((v - 0.86) / 0.14, 0, 1) ** 2, 0.0004))
    x, y = np.cos(a) * sq * wide * taper * close, np.sin(a) * sq * deep * (1 - 0.35 * v) * close
    z = v * long + slope * x * smooth(0.6, 1.0, v) - 0.004
    P = p + along * x[..., None] + o * y[..., None] + down * z[..., None]
    if not fine:
        return jawed(P) if lower else P
    q = P.reshape(-1, 3)
    n1, n2 = nz(q, 0.005, seed, 3), nz(q, 0.0013, seed + 1, 2)
    lines = nz(q * v3(1, 1, 0.12), 0.0013, seed + 5, 2)
    chip = smooth(0.80, 1.0, v.ravel()) * nz(q, 0.0030, seed + 2, 2)
    P = (q + (o * np.sin(a).ravel()[:, None] + along * np.cos(a).ravel()[:, None]) * (0.00040 * n1 + 0.00012 * n2 + 0.00012 * lines)[:, None] + down * (0.0016 * chip)[:, None]).reshape(P.shape)
    col = mix(np.tile(v3(0.400, 0.310, 0.195), (len(q), 1)), (0.235, 0.155, 0.082), smooth(-0.1, 0.6, n1 + 0.5 * lines))
    col = mix(col, (0.120, 0.048, 0.020), smooth(0.55, 0.12, v.ravel() + 0.25 * n1) * 0.92)
    col = mix(col, (0.110, 0.030, 0.022), smooth(0.24, 0.08, v.ravel() + 0.1 * n1) * 0.8)
    col = mix(col, (0.090, 0.046, 0.020), smooth(0.35, 0.6, nz(q * v3(1, 1, 0.3), 0.0022, seed + 3, 2)) * 0.8)
    col = mix(col, (0.055, 0.022, 0.012), smooth(0.62, 0.98, np.abs(np.cos(a)).ravel()) * 0.55)       # dark between them
    P = jawed(P) if lower else P
    return P, col, np.clip(0.22 + 0.14 * n1 + 0.1 * n2, 0.1, 1), np.full(len(q), 0.05)


def gum(lower, u, w, fine):
    s, a = np.meshgrid(u * 2.36 - 1.18, w * 2 * np.pi, indexing="ij")
    P = np.empty(s.shape + (3,))
    for i in range(len(u)):
        k = s[i, 0]
        p, o, along = arch(k, lower)
        z = v3(0, 0, -1.0 if lower else 1.0)
        torn = 0.0 if lower else math.exp(-(k / 0.15) ** 2)              # the upper one is split too
        P[i] = p + z * ((0.0072 if lower else 0.0055) + 0.012 * torn) - o * (0.001 + 0.008 * torn) + o * (np.cos(a[i]) * 0.0066 * (1 - 0.4 * torn))[:, None] + z * (np.sin(a[i]) * 0.0095)[:, None]
    if not fine:
        return jawed(P) if lower else P
    q = P.reshape(-1, 3)
    b, c = nz(q, 0.007, 511 + lower, 3), nz(q, 0.0022, 513, 2)
    out = P - P.mean(1, keepdims=True)
    P = P + out * (0.26 * b + 0.07 * c).reshape(s.shape)[..., None]
    col = mix(np.tile(v3(0.270, 0.042, 0.044), (len(q), 1)), (0.120, 0.014, 0.020), smooth(-0.2, 0.4, b))
    col = mix(col, (0.390, 0.130, 0.110), smooth(0.1, 0.6, c) * 0.35)
    P = jawed(P) if lower else P
    return P, col, np.clip(0.20 + 0.22 * c + 0.12 * b, 0.08, 1), np.full(len(q), 0.2)


def tongue(u, w, fine):
    t, a = np.meshgrid(u, w * 2 * np.pi, indexing="ij")
    mid = curve([v3(0, -0.076, 1.604), v3(0.000, -0.096, 1.622), v3(0.002, -0.120, 1.624), v3(0.003, -0.142, 1.611), v3(0.003, -0.150, 1.600)], 41)
    mid = np.stack([np.interp(u, np.linspace(0, 1, 41), mid[:, k]) for k in range(3)], 1)
    wide = 0.0270 * np.sin(np.pi * np.clip(0.26 + 0.74 * t, 0, 1)) ** 0.50
    P = mid[:, None] + v3(1, 0, 0) * (np.cos(a) * wide)[..., None] + v3(0, 0.15, 1) * (np.sin(a) * wide * 0.44 - 0.0045 * np.exp(-(np.cos(a) / 0.16) ** 2) * (np.sin(a) > 0))[..., None]
    if not fine:
        return P
    q = P.reshape(-1, 3)
    b, c, e = nz(q, 0.010, 521, 3), nz(q, 0.0013, 522, 2), nz(q, 0.0045, 523, 2)
    P = P + v3(0, 0, 1) * (0.0014 * b + 0.0007 * c + 0.0007 * e).reshape(t.shape)[..., None]
    col = mix(np.tile(v3(0.215, 0.050, 0.052), (len(q), 1)), (0.100, 0.018, 0.024), smooth(-0.2, 0.5, b))
    col = mix(col, (0.330, 0.130, 0.110), smooth(0.0, 0.5, c + 0.5 * e) * 0.4)
    return P, col, np.clip(0.30 + 0.25 * e + 0.10 * c, 0.09, 1), np.full(len(q), 0.3)


# ------------------------------------------------------------------ what the rest of him wears

def cord(u, w, fine, sinew=False, length=0.20, rad=0.0060):
    """One straight root of flesh, far from the head, whose map others wear: tendrils the
    pale one; the bands over his cheeks and the cords in his neck the raw, wet one
    (`sinew`). u along, w round."""
    t, a = np.meshgrid(u, w * 2 * np.pi, indexing="ij")
    r = rad * (1 - 0.25 * t)
    P = np.stack([np.cos(a) * r + (2.2 if sinew else 2.0), np.sin(a) * r, t * length], -1)
    if not fine:
        return P
    q = P.reshape(-1, 3)
    b, c, d = nz(q * v3(1, 1, 0.30), 0.006, 601, 3), nz(q, 0.0018, 602, 2), nz(q, 0.020, 603, 2)
    fibre = np.abs(nz(q * v3(1, 1, 0.10), 0.0034, 604, 2))
    rings = np.abs(np.sin(t.ravel() * length * 520 + 2.6 * b))
    h = 0.00080 * b + 0.00020 * c - (0.00012 if sinew else 0.00055) * smooth(0.12, 0.0, fibre) - (0 if sinew else 0.00040) * smooth(0.35, 0.0, rings) * smooth(-0.1, 0.4, d)
    P = P + (np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], -1)) * h.reshape(t.shape)[..., None]
    ends = smooth(0.16, 0.0, t.ravel()) + (smooth(0.84, 1.0, t.ravel()) if sinew else 0)
    if sinew:
        col = mix(np.tile(v3(0.385, 0.225, 0.165), (len(q), 1)), (0.255, 0.098, 0.082), smooth(-0.25, 0.4, d + 0.5 * b))
        col = mix(col, (0.520, 0.345, 0.255), smooth(0.05, 0.5, b) * 0.50)
        col = mix(col, (0.180, 0.040, 0.062), smooth(0.05, 0.0, np.abs(nz(q * v3(1, 1, 0.5), 0.016, 607, 2))) * 0.50)
        col = mix(col, (0.190, 0.034, 0.036), np.clip(ends * 0.85 + smooth(0.15, 0.5, nz(q, 0.012, 606, 3)) * 0.35, 0, 1))
    else:
        col = mix(np.tile(v3(0.500, 0.325, 0.215), (len(q), 1)), (0.350, 0.165, 0.110), smooth(-0.3, 0.4, d))
        col = mix(col, (0.580, 0.430, 0.300), smooth(0.05, 0.5, b) * 0.6)
        col = mix(col, (0.150, 0.045, 0.030), np.clip(smooth(0.10, 0.0, fibre) * 0.55 + smooth(0.25, 0.0, rings) * 0.3 + ends * 0.8, 0, 1))
    wet = smooth(-0.12 if sinew else 0.05, 0.20, nz(q * v3(1, 1, 0.5), 0.0075, 605, 3))
    return P, col, np.clip(0.52 + 0.14 * c - 0.36 * wet, 0.1, 1), np.full(len(q), 0.25 if sinew else 0.40) + 0.30 * t.ravel()


def lock(u, w, fine):
    """A few dry hairs stuck together: the map of what is left on his scalp."""
    a, t = np.meshgrid(u * 2 - 1, w, indexing="ij")
    P = np.stack([a * 0.018 + 2.4, np.zeros_like(a), t * 0.050], -1)
    if not fine:
        return P
    q = P.reshape(-1, 3)
    hairs = nz(q * v3(1, 1, 0.06), 0.0011, 701, 2)
    P = P + v3(0, -1, 0) * (0.0004 * hairs).reshape(a.shape)[..., None]
    col = mix(np.tile(v3(0.400, 0.360, 0.290), (len(q), 1)), (0.150, 0.125, 0.095), smooth(0.25, -0.25, hairs))
    return P, col, np.clip(0.62 + 0.15 * hairs, 0.3, 1), np.full(len(q), 0.05)


# ------------------------------------------------------------------ strands and threads

def hanging(a, b, sag, side, n, seed):
    """A thread from a to b that is longer than it needs to be."""
    r = np.random.default_rng(seed)
    t = np.linspace(0, 1, n)[:, None]
    p = np.asarray(a) * (1 - t) + np.asarray(b) * t
    p = p + v3(0, 0, -1) * sag * 4 * t * (1 - t) + np.asarray(side) * 4 * t * (1 - t) * (0.6 + 0.8 * t)
    return p + np.sin(np.pi * t) * np.stack([np.interp(t[:, 0], np.linspace(0, 1, 6), r.normal(0, 0.0006, 6)) for _ in range(3)], 1)


def strands():
    """Real cords in front of the cheeks, from under the shelves to the jaw and the
    corners of the lips, both ends sunk in the flesh: (path, radii, jaw's share)."""
    U, Wm = np.linspace(0, 1, 145), np.linspace(0.30, 1.0, 71)
    M = mask(U, Wm / REACH, False)
    n = sheet_normals(M)
    n = n if n[72, 45] @ v3(0, -1, 0) > 0 else -n
    def on(u, w):
        i, j = np.clip(np.asarray(u) * 144, 0, 143.999), np.clip((np.asarray(w) - 0.30) / 0.01, 0, 69.999)
        i0, j0 = i.astype(int), j.astype(int)
        f, g = (i - i0)[:, None], (j - j0)[:, None]
        rd = lambda X: X[i0, j0] * (1 - f) * (1 - g) + X[i0 + 1, j0] * f * (1 - g) + X[i0, j0 + 1] * (1 - f) * g + X[i0 + 1, j0 + 1] * f * g
        return rd(M), rd(n)
    out = []
    # (from: turn, ring; to: turn, ring; how far it stands off; radius), his left; turn 0 = top, 0.25 = side, 0.5 = chin
    rows = [(0.128, 0.54, 0.330, 0.50, 0.0030, 0.0038), (0.146, 0.74, 0.340, 0.62, 0.0030, 0.0048), (0.158, 0.84, 0.300, 0.52, 0.0042, 0.0021), (0.205, 0.48, 0.265, 0.80, 0.0022, 0.0028)]
    r = np.random.default_rng(7)
    for s in (1, -1):
        for i, (u0, w0, u1, w1, off, rad) in enumerate(rows):
            if s < 0 and i == 2:
                continue
            j = r.normal(0, 1, 4) * (0.008, 0.03, 0.018, 0.03)
            t = np.linspace(0, 1, 9)
            u = u0 + j[0] + (u1 + j[2] - u0 - j[0]) * t + 0.020 * np.sin(np.pi * t * 1.6) * r.normal()
            w = w0 + j[1] + (w1 + j[3] - w0 - j[1]) * t + 0.07 * np.sin(np.pi * t) * r.normal()
            p, m = on(u if s > 0 else 1 - u, np.clip(w, 0.40, 0.97))
            rr = rad * r.uniform(0.9, 1.15) * (0.55 + 2.0 * np.abs(2 * t - 1) ** 3.0)
            p = p + m * (off * np.sin(np.pi * t) ** 0.7 - 0.85 * rr * np.abs(2 * t - 1) ** 4)[:, None]
            out.append((p, rr, smooth(1.668, 1.600, p[:, 2])))
    # loose ends that hang and curl off the lip and the chin
    for a, b, c, d, rad in (((0.040, -0.156, 1.584), (0.050, -0.168, 1.560), (0.046, -0.168, 1.530), (0.043, -0.164, 1.505), 0.0019), ((0.030, -0.158, 1.566), (0.018, -0.174, 1.552), (0.028, -0.174, 1.534), (0.052, -0.150, 1.540), 0.0016),
                            ((-0.084, -0.110, 1.600), (-0.098, -0.112, 1.574), (-0.090, -0.108, 1.548), (-0.097, -0.100, 1.530), 0.0019)):
        p = curve([v3(*a), v3(*b), v3(*c), v3(*d)], 9)
        out.append((p, rad * np.linspace(1.3, 0.55, 9), np.ones(9)))
    return out


def threads(rims, webs=()):
    """Slime: from tooth to tooth, never straight, and hanging off the shelves with a
    drop at the end. (path, radii, jaw's share). `rims`: points to hang from."""
    r = np.random.default_rng(12)
    out = []
    def string(a, b, sag, side, rad, wa, wb, n=10, bead=0.65):
        p = hanging(a, b, sag, side, n, int(r.integers(9999)))
        t = np.linspace(0, 1, n)
        rr = rad * 0.72 * (0.42 + 0.9 * np.abs(2 * t - 1) ** 2.2 + 1.5 * np.exp(-((t - bead) / 0.07) ** 2))
        out.append((p, rr, wa + (wb - wa) * t))
    def drip(p, long, rad, w):
        n = 8
        t = np.linspace(0, 1, n)
        q = np.asarray(p) + v3(0, 0, -1) * (t * long)[:, None] + v3(r.normal(0, 0.002), r.normal(0, 0.002), 0) * (t ** 2)[:, None]
        rr = rad * np.array([1.6, 0.8, 0.55, 0.5, 0.5, 0.7, 2.1, 0.3])
        out.append((q, rr, np.full(n, float(w))))
    for i, j, sag, sx, rad in ((1, 1, 0.003, 0.003, 0.00040), (3, 3, 0.001, -0.004, 0.00058), (4, 6, 0.001, 0.004, 0.00078), (5, 7, 0.003, -0.002, 0.00034), (6, 8, 0.002, 0.003, 0.00046), (3, 2, 0.005, 0.002, 0.00028)):
        up, lo = teeth()[i], teeth()[len(UPPER) + j]
        string(up[0] + up[3] * (up[6] - 0.003) + up[1] * 0.002, jawed(lo[0] + lo[3] * (lo[6] - 0.004) + lo[1] * 0.003), sag, (sx, -0.002, 0), rad, 0.0, 1.0)
    for k, long, rad in ((-0.55, 0.066, 0.0008), (0.62, 0.092, 0.0010), (0.10, 0.034, 0.0007), (-0.20, 0.050, 0.0006)):
        p, o, _ = arch(k, True)
        drip(jawed(p + o * 0.019 + v3(0, 0, -0.010)), long, rad, 1.0)
    for p, long, rad in rims:
        drip(p, long, rad, 0.0)
    for a, b, sag, rad in webs:                              # from shelf to shelf
        string(a, b, sag, (0.0, -0.003, 0), rad, 0.0, 0.0, 8, 0.55)
    return out
