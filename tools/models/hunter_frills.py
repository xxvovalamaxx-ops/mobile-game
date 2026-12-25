"""The shelves of fungus that have come out of the hunter's skull, as numbers.

Each one is a thick closed shell. A middle sheet is laid out from a few measures
(where it leaves the cleft, which way, how long, how many lobes); then its rim is
made longer than there is room for and the sheet is relaxed, so that it buckles
by itself as real bracket fungus and lettuce do. Round that sheet goes a skin:
an upper face, a fat rolled lip, an underside with gills.

A place on a shelf is (u, w): u runs across the fan from -1 to 1; w runs from the
root over the upper face (0..1), round the lip (1..2) and back underneath (2..3).
The dense and the phone version are the same function of (u, w), so their maps
can be painted straight across without casting a single ray.
"""
from hunter_kit import *      # noqa: F401,F403

LIP = v3(0.0, -0.196, 1.668)           # where the cleft splits the upper lip
GU, GV = 141, 29                         # the sheet that is relaxed
UNDER = 0.90                            # how far back underneath the skin goes

# x, z of the root (z above the split lip), `fore` metres in front of the cleft's
# floor; dir: the way it grows, seen from the front (0 = his left, 90 = up); long:
# its reach; low, high: how wide it is on its lower and upper side; broad: how far
# out it is widest (0..1); foot: half the length of its hold on the cleft; lean: how
# much it leans back as it rises (metres a metre); over: it stands up and shows its
# gills; lift: how far it swells towards you at once; hang: how far the rim folds
# over; lobe: metres from lobe to lobe; grow: how much too long the rim is; fat:
# thickness of the lip in metres; orange: colour of the rim; bone.
KEYS = "name x z fore dir long low high broad foot lean over lift hang lobe grow fat orange bone".split()
SHELVES = [
    # his right (left in the picture), front to back
    ("r1", -0.013, 0.017, 0.004, 183, 0.138, 0.026, 0.042, 0.62, 0.010, 0.95, 0, 0.24, 0.13, 0.036, 0.30, 0.0162, 0.55, 0),
    ("r2", -0.013, 0.038, 0.032, 166, 0.108, 0.027, 0.024, 0.58, 0.011, 1.00, 0, 0.34, 0.13, 0.036, 0.14, 0.0130, 0.18, 1),
    ("r3", -0.014, 0.060, 0.038, 145, 0.152, 0.038, 0.037, 0.68, 0.019, 0.74, 0, 0.30, 0.14, 0.039, 0.32, 0.0178, 0.75, 2),
    ("r4", -0.014, 0.086, 0.036, 118, 0.140, 0.020, 0.022, 0.80, 0.013, 0.40, 0, 0.24, 0.12, 0.036, 0.34, 0.0138, 0.85, 3),
    ("r5", -0.045, 0.056, -0.034, 184, 0.152, 0.042, 0.036, 0.66, 0.018, 1.10, 0, 0.10, 0.14, 0.038, 0.32, 0.0178, 1.00, 4),
    ("r6", -0.058, 0.120, -0.050, 176, 0.126, 0.030, 0.030, 0.66, 0.014, 0.42, 0, 0.08, 0.14, 0.036, 0.30, 0.0158, 0.95, 5),
    ("r7", -0.098, 0.132, -0.040, 128, 0.094, 0.050, 0.046, 0.74, 0.016, -0.30, 1, 0.05, 0.28, 0.060, 0.24, 0.0170, 0.90, 6),
    ("r8", -0.026, 0.172, -0.044, 93, 0.100, 0.066, 0.064, 0.70, 0.042, -0.40, 1, 0.05, 0.34, 0.080, 0.20, 0.0245, 0.95, 6),
    ("r9", -0.086, 0.160, -0.030, 100, 0.066, 0.019, 0.018, 0.70, 0.009, 0.20, 0, 0.12, 0.20, 0.040, 0.20, 0.0142, 0.75, 5),
    # his left
    ("l1", 0.012, 0.015, 0.004, 0, 0.110, 0.026, 0.036, 0.64, 0.010, 0.82, 0, 0.28, 0.13, 0.031, 0.32, 0.0146, 0.95, 7),
    ("l2", 0.014, 0.040, 0.024, 27, 0.194, 0.039, 0.030, 0.55, 0.021, 0.94, 0, 0.24, 0.13, 0.038, 0.32, 0.0178, 0.80, 8),
    ("l3", 0.016, 0.072, 0.054, 37, 0.098, 0.010, 0.011, 0.60, 0.008, 0.60, 0, 0.20, 0.16, 0.055, 0.12, 0.0116, 0.18, 9),
    ("l4", 0.034, 0.110, 0.034, 41, 0.150, 0.022, 0.040, 0.74, 0.018, 0.40, 0, 0.20, 0.12, 0.039, 0.32, 0.0162, 0.80, 10),
    ("l5", 0.050, 0.096, -0.050, 24, 0.158, 0.036, 0.036, 0.68, 0.018, 0.60, 0, 0.08, 0.14, 0.038, 0.32, 0.0174, 1.00, 11),
    ("l6", 0.050, 0.050, -0.046, 1, 0.146, 0.038, 0.034, 0.66, 0.018, 1.12, 0, 0.10, 0.14, 0.037, 0.32, 0.0170, 1.00, 11),
]
SHELVES = [dict(zip(KEYS, s), seed=i * 17 + 5, dish=-0.10 if s[11] else 0.125) for i, s in enumerate(SHELVES)]


def wave(x, seed, n=5):
    """Smooth, repeatable wobble along one number, about -1..1."""
    r = np.random.default_rng(seed)
    return sum(np.sin(x * r.uniform(1.0, 2.0) * (k + 1) + r.uniform(0, 6.28)) / (k + 1) for k in range(n)) / 1.6


def floor_y(z):
    """How deep the cleft lies at a height above the split lip."""
    return np.interp(z, [-0.02, 0.0, 0.05, 0.10, 0.14, 0.19, 0.24], [-0.192, -0.196, -0.190, -0.176, -0.160, -0.120, -0.070])


def frame_of(s):
    """Root; the way out A and across (to its upper side) B, a metre long as seen
    from the front whatever its lean; N off the upper face."""
    root = v3(s["x"], floor_y(s["z"]) - s["fore"], LIP[2] + s["z"])
    a = math.radians(s["dir"])
    side = 1.0 if math.cos(a) >= 0 else -1.0
    A, B = v3(math.cos(a), 0, math.sin(a)), v3(-math.sin(a), 0, math.cos(a)) * side
    A[1], B[1] = A[2] * s["lean"], B[2] * s["lean"]
    N = unit(np.cross(A, B))
    N = N if (N[1] < 0) != bool(s["over"]) else -N
    return root, A, B, N


OUTLINE = {}


def outline(s, u):
    """The rim, flat: (out, across) in metres for u from its lower to its upper
    corner, how much of a lobe is there, and how free it is to ruffle."""
    if s["name"] not in OUTLINE:
        x = 0.10 + 0.90 * (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, 1500)))
        q = math.log(0.5) / math.log(s["broad"])
        half = np.sin(np.pi * np.clip(x, 1e-9, 1) ** q) ** 0.62
        a = np.concatenate([x, x[::-1][1:]]) * s["long"]
        b = np.concatenate([-half * s["low"], half[::-1][1:] * s["high"]])
        b = b + s["foot"] * np.concatenate([-(1 - x), (1 - x)[::-1][1:]]) * 0.8
        k = np.concatenate([[0], np.cumsum(np.hypot(np.diff(a), np.diff(b)))])
        OUTLINE[s["name"]] = (k / k[-1] * 2 - 1, a, b, k[-1])
    k, a0, b0, arc = OUTLINE[s["name"]]
    e = 2e-3
    a, b = np.interp(u, k, a0), np.interp(u, k, b0)
    lo, hi = np.clip(u - e, -1, 1), np.clip(u + e, -1, 1)
    ta, tb = np.interp(hi, k, a0) - np.interp(lo, k, a0), np.interp(hi, k, b0) - np.interp(lo, k, b0)
    t = np.maximum(np.hypot(ta, tb), 1e-9)
    na, nb = tb / t, -ta / t                                   # off the rim, outwards
    free = smooth(0.18, 0.50, a / s["long"])
    n, seed = max(round(arc * 0.80 / s["lobe"]), 1), s["seed"]
    turn = n * (u + 0.19 * wave(u * 2.6, seed) + 1) / 2 + 0.13 * seed
    lobe = (np.sqrt(np.sin(np.pi * turn) ** 2 + 0.05) - 0.22) / 0.80          # broad round lobes, soft notches
    small = (np.sin(np.pi * (turn * 2.7 + 0.5 * wave(u * 5.1, seed + 8))) ** 2 + 0.05) ** 0.5
    big = wave(u * 2.2, seed + 1, 3)
    slim = smooth(0.0, 0.034, min(s["low"], s["high"]))              # a narrow one has no room for deep lobes
    grow = free * slim * (s["lobe"] * (0.29 + 0.12 * wave(u * 6.0, seed + 3)) * (lobe - 0.62) + s["lobe"] * 0.035 * (small - 0.7)) + 0.065 * s["long"] * big * smooth(0.0, 0.5, a / s["long"])
    return a + na * grow, b + nb * grow, np.sin(np.pi * turn) ** 2, free, arc


def rest_sheet(s):
    """The sheet as it would lie if its rim were not too long."""
    root, A, B, N = s.get("frame") or frame_of(s)
    u = np.linspace(-1, 1, GU)
    a, b, lobe, free, arc = outline(s, u)
    V = np.linspace(0, 1, GV)[None]
    a, b, lobe, free = a[:, None], b[:, None], lobe[:, None], free[:, None]
    foot = u[:, None] * s["foot"]
    # veins leave the root together, then bend apart to meet the rim square on
    p0, p1, p2 = (1 - V) ** 2, 2 * V * (1 - V), V ** 2
    x, y = a * 0.80 * p1 + a * p2, foot * p0 + (foot * 0.6 + b * 0.32) * p1 + b * p2
    L = s["long"]
    gap = np.hypot(a, b - foot) * (1 - V)
    up = np.clip(y / max(s["high"], s["low"]), -1, 1)           # +1 on its upper side
    t = np.clip(x / L, 0, 1)
    # out of the cleft in one swell, then a dish: hollow in the middle, its edge standing up
    # towards you, and only the last centimetre rolls over
    dish = s["dish"] * smooth(0.25, 1.0, V) ** 1.5 * free
    h = L * s["lift"] * (1 - (1 - t) ** 2.4) * 0.80 + 0.10 * L * up ** 2 * np.sin(np.pi * t ** 0.8)
    h = h + L * dish - L * s["hang"] * (1.0 if s["over"] else 0.50) * np.exp(-gap / 0.0095) * (1 - 0.35 * up) * free
    h = h + s["lobe"] * 0.19 * smooth(0.0, 0.034, min(s["low"], s["high"])) * (lobe - 0.50) * np.exp(-gap / 0.0125) * free
    h = h - 0.030 * np.maximum(1 - V / 0.20, 0) ** 2 + L * 0.05 * wave(u * 1.9, s["seed"] + 14, 3)[:, None] * V ** 2 * free
    P = root + A * x[..., None] + B * y[..., None] + N * h[..., None]
    if "frame" not in s:                                        # it goes round the head
        P[..., 1] += 2.6 * np.maximum(np.abs(P[..., 0]) - 0.045, 0) ** 2
    return P, gap, free, N


def relax(P0, gap, free, s, times=360):
    """Lengthen the rim and let the sheet find room for it."""
    P, V = P0.copy(), np.linspace(0, 1, GV)
    g = 1 + 0.62 * s["grow"] * np.exp(-gap / 0.0125) * free
    g = 0.5 * (g[1:] + g[:-1])
    eu, ev = P0[1:] - P0[:-1], P0[:, 1:] - P0[:, :-1]
    ru, rv = np.linalg.norm(eu, axis=-1) * g, np.linalg.norm(ev, axis=-1)
    a, b = eu[:, :-1] * g[:, :-1, None], ev[:-1]
    rd1 = np.sqrt((a * a).sum(-1) + (b * b).sum(-1) + 2 * (a * b).sum(-1))
    a = eu[:, :-1] * g[:, :-1, None]
    b = ev[1:]
    rd2 = np.sqrt(np.maximum((a * a).sum(-1) + (b * b).sum(-1) - 2 * (a * b).sum(-1), 1e-12))
    b2u, b2v = ru[1:] + ru[:-1], np.linalg.norm(P0[:, 2:] - P0[:, :-2], axis=-1)
    hold = (0.30 * (1 - V) ** 3 + 0.0040)[None, :, None]
    def pull(i, j, rest, k):
        """i, j: two views on P that do not share points."""
        d = j - i
        n = np.maximum(np.linalg.norm(d, axis=-1), 1e-9)
        c = d * (0.5 * k * (n - rest) / n)[..., None]
        i += c
        j -= c
    for _ in range(times):
        for o in (0, 1):
            m = (GU - o) // 2 * 2 + o
            pull(P[o:m - 1:2], P[o + 1:m:2], ru[o:m - 1:2], 0.9)
            m = (GV - o) // 2 * 2 + o
            pull(P[:, o:m - 1:2], P[:, o + 1:m:2], rv[:, o:m - 1:2], 0.9)
        for o in (0, 1):
            m = (GU - o) // 2 * 2 + o
            pull(P[o:m - 1:2, :-1], P[o + 1:m:2, 1:], rd1[o:m - 1:2], 0.4)
            pull(P[o + 1:m:2, :-1], P[o:m - 1:2, 1:], rd2[o:m - 1:2], 0.4)
        for o in range(4):
            i = np.arange(o, GU - 2, 4)
            x, y = P[i], P[i + 2]
            pull(x, y, b2u[i], 0.32)
            P[i], P[i + 2] = x, y
            j = np.arange(o, GV - 2, 4)
            x, y = P[:, j], P[:, j + 2]
            pull(x, y, b2v[:, j], 0.35)
            P[:, j], P[:, j + 2] = x, y
        P += (P0 - P) * hold
        P[:, :2] = P0[:, :2]
    # flesh this thick cannot be folded sharply: the tight creases at the rim open again
    k = (0.35 + 0.65 * smooth(0.45, 0.9, V))[None, :, None]
    for _ in range(6):
        P[1:-1] += k * (0.25 * (P[2:] + P[:-2]) - 0.5 * P[1:-1])
    calm = (smooth(0.97, 0.30, free) * smooth(0.4, 0.8, V)[None])[1:-1, :, None]          # and where the lip runs back into the cleft it is plain
    for _ in range(44):
        P[1:-1] += calm * (0.25 * (P[2:] + P[:-2]) - 0.5 * P[1:-1])
    return P


def cubic(old, new):
    """Matrix that reads a smooth curve through values at `old` at the places `new`."""
    n = len(old)
    M = np.zeros((len(new), n))
    k = np.clip(np.searchsorted(old, new, side="right") - 1, 0, n - 2)
    t = (new - old[k]) / (old[k + 1] - old[k])
    row = np.arange(len(new))
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    M[row, k] += h00
    M[row, k + 1] += h01
    d = old[k + 1] - old[k]
    for c, h in ((k, h10), (k + 1, h11)):
        lo, hi = np.maximum(c - 1, 0), np.minimum(c + 1, n - 1)
        w = h * d / (old[hi] - old[lo])
        np.add.at(M, (row, hi), w)
        np.add.at(M, (row, lo), -w)
    return M


CACHE = {}


def sheet(s):
    key = s["name"]
    if key not in CACHE:
        P0, gap, free, N = rest_sheet(s)
        CACHE[key] = (relax(P0, gap, free, s), np.linspace(-1, 1, GU), N)
    return CACHE[key]


def ridges(turns, spacing_turns, fork):
    """Ridges that split in two as they spread: 0 in the furrows, 1 on the backs.
    `turns`: place across, in ridges of the first level; `fork`: how many times
    they have split by here (a number that grows outwards)."""
    k = np.floor(np.maximum(fork, 0))
    t = smooth(0.15, 0.85, np.maximum(fork, 0) - k)
    a = np.abs(np.sin(np.pi * turns * 2 ** k))
    b = np.minimum(a * 1.0, 1) * np.abs(np.cos(np.pi * turns * 2 ** k)) * 2.0
    return a * (1 - t) + np.minimum(b, 1) * t


def skin(s, u, w, fine):
    """Points of the skin at every (u, w). With `fine`: wrinkles, gills, drops, colours."""
    P, u0, N0 = sheet(s)
    v = np.where(w < 1, w, np.where(w < 2, 1.0, 1 - (w - 2) * UNDER))
    Mu, Mv = cubic(u0, u), cubic(np.linspace(0, 1, GV), v)
    S = np.einsum("ai,bj,ijk->abk", Mu, Mv, P)
    e = 1e-3
    lo, hi = np.maximum(v - e, 0), np.minimum(v + e, 1)
    dv = np.einsum("ai,bj,ijk->abk", Mu, cubic(np.linspace(0, 1, GV), hi) - cubic(np.linspace(0, 1, GV), lo), P)
    ul, uh = np.maximum(u - e, -1), np.minimum(u + e, 1)
    du = np.einsum("ai,bj,ijk->abk", cubic(u0, uh) - cubic(u0, ul), Mv, P)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    if (n[len(u) // 4:-len(u) // 4 or None, :max(len(w) // 4, 2)].reshape(-1, 3) @ N0).mean() < 0:
        n = -n
    out = np.cross(n, du)
    out *= np.sign((out * dv).sum(-1, keepdims=True)) / np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-12)
    square = np.clip((out * dv).sum(-1) / np.maximum(np.linalg.norm(dv, axis=-1), 1e-12), 0.25, 1)
    U, W = np.meshgrid(u, w, indexing="ij")
    _, V = np.meshgrid(u, v, indexing="ij")
    a, b, lobe, free, arc = outline(s, u)
    R = np.hypot(a, b - u * s["foot"])[:, None]
    lobe, L, seed = lobe[:, None], s["long"], s["seed"]
    size = min(L / 0.12, 1.0)
    r = 0.5 * s["fat"] * (1 + 0.10 * wave(U * 7, seed + 5) + 0.10 * (lobe - 0.5)) * (0.55 + 0.45 * free[:, None])
    gap = (1 - V) * R * (square * V + 1 - V)                     # metres to the rim
    swell = 1 - smooth(0.30 * s["fat"], 1.75 * s["fat"], gap)
    half = (0.0052 * size * (1 - 0.35 * smooth(0.0, 0.4, V))) * (1 - swell) + r * swell
    ends = np.sqrt(np.maximum(1 - np.clip((np.abs(U) - 0.975) / 0.025, 0, 1) ** 2, 0))
    half, r = half * (0.25 + 0.75 * ends), r * (0.25 + 0.75 * ends)
    phi = np.clip(W - 1, 0, 1) * np.pi
    side = np.where(W < 1, 1.0, np.where(W < 2, np.cos(phi), -1.0))
    reach = np.where((W >= 1) & (W <= 2), np.sin(phi), 0.0)
    D = n * side[..., None] + out * reach[..., None]             # the way the skin looks
    Q = S + n * (side * np.where((W >= 1) & (W <= 2), r, half))[..., None] + out * (reach * r * 1.15)[..., None]
    if not fine:
        q = Q.reshape(-1, 3)
        return Q + D * (0.0010 * size * swell.ravel() * nz(q, 0.013, seed + 9, 2)).reshape(U.shape)[..., None]
    # ---- the dense version: everything a hand would feel
    q = Q.reshape(-1, 3)
    broad = nz(q, 0.045, seed, 2).reshape(U.shape)
    mid = nz(q, 0.013, seed + 9, 2).reshape(U.shape)
    grain = nz(q, 0.0050, seed + 2, 3).reshape(U.shape)
    pit = nz(q, 0.0018, seed + 3, 2).reshape(U.shape)
    top, under = smooth(1.35, 0.95, W), smooth(1.55, 1.95, W)
    arc = 2 * s["foot"] * (1 - V) + arc * V * 0.85                # how wide the fan is here
    turns = (U * 0.5 + 0.5) + 0.012 * wave(V * 5 + U * 9, seed + 6) + 0.022 * broad + 0.007 * mid
    n0 = max(round(2 * s["foot"] / 0.0125), 2)
    fork = np.log2(np.maximum(arc / (n0 * 0.0165), 1.0))
    fold = ridges(turns * n0, None, fork)                        # fat folds near the cleft
    n1 = max(round(2 * s["foot"] / 0.0050), 3)
    wrinkle = ridges(turns * n1 + 0.31, None, np.log2(np.maximum(arc / (n1 * 0.0062), 1.0)) + 0.45 * mid)
    from_root = R * V                                          # metres from the cleft
    wrinkle = wrinkle * (1 - 0.85 * swell) + 0.60 * 0.85 * swell                # they die out before the lip, which is smooth and lumpy
    root = 1 - smooth(0.020, 0.075, from_root + 0.012 * broad)
    patch = smooth(-0.10, 0.50, broad + 0.6 * mid)                # smooth in places, wrinkled in others
    h_top = root * 0.0042 * (fold ** 0.8 - 0.5) + (1 - 0.72 * swell) * smooth(0.030, 0.062, from_root) * (0.10 + 0.90 * patch) * (1 - 0.45 * smooth(0.06, 0.12, from_root)) * 0.0016 * (wrinkle ** 0.8 - 0.55) + 0.0010 * mid * (1 - root)
    n2 = max(round(2 * s["foot"] / 0.0030), 6)
    blade = ridges(turns * n2 + 0.15, None, np.log2(np.maximum(arc / (n2 * 0.0034), 1.0)))
    gilled = under * smooth(-0.1 * s["fat"], 0.55 * s["fat"], gap + 0.004 * mid)
    h_low = -0.0048 * (1 - smooth(0.0, 0.75, blade)) * gilled
    lump = swell * (0.0010 * mid + 0.0009 * nz(q, 0.0075, seed + 4, 1).reshape(U.shape))
    cross = swell * (1 - under) * free[:, None] * 0.00015 * (np.abs(np.sin(np.pi * turns * n1 * 2 ** np.round(np.log2(np.maximum(arc / (n1 * 0.0046), 1.0))) + 1.7 * mid)) - 0.5)
    h = (h_top * top + h_low + lump * (1 - 0.5 * under)) * size + cross + 0.00050 * grain + 0.00022 * pit
    # drops standing on the wet face, most of them in the hollows
    rng = np.random.default_rng(seed + 40)
    drops = np.zeros_like(h)
    nu, nw = U.shape
    tops = np.where(w < 0.97)[0]
    for _ in range(int(34 * (L / 0.14) ** 2)):
        i, j = int(rng.integers(6, nu - 6)), int(tops[int(len(tops) * rng.uniform(0.25, 1.0) ** 0.8)])
        dr = rng.uniform(0.0007, 0.0024) * (1.4 if rng.random() < 0.12 else 1)
        a, b = slice(max(i - 26, 0), i + 26), slice(max(j - 26, 0), j + 26)
        d = np.linalg.norm(Q[a, b] - Q[i, j], axis=-1) / dr
        drops[a, b] = np.maximum(drops[a, b], np.sqrt(np.maximum(1 - d * d, 0)) * dr * 0.55)
    Q = Q + D * (h * (0.3 + 0.7 * ends) + drops)[..., None]
    # ---- colour: wine at the cleft, mauve, cream, then burnt orange at the rim
    F = lambda x: np.asarray(x).ravel()
    o = s["orange"] * smooth(0.030, 0.090, from_root)          # orange only out at the rim, never down in the cleft
    cream = mix(np.tile(v3(0.740, 0.610, 0.430), (U.size, 1)), (0.560, 0.450, 0.285), F(smooth(-0.1, 0.55, broad + 0.3 * mid)))
    cream = mix(cream, (0.800, 0.710, 0.560), F(smooth(0.55, 1.0, wrinkle) * patch * 0.55))
    cream = mix(cream, (0.300, 0.165, 0.090), F(smooth(0.42, 0.0, wrinkle) * (0.35 + 0.65 * patch) * (1 - 0.6 * swell) * 0.62))
    rust = mix(np.tile(v3(0.530, 0.150, 0.048), (U.size, 1)), (0.340, 0.066, 0.024), F(smooth(0.0, 0.55, mid + 0.4 * grain)))
    rust = mix(rust, (0.720, 0.390, 0.220), F(smooth(0.02, 0.50, grain - 0.4 * mid) * 0.70))
    far = gap + 0.012 * broad * size + 0.006 * mid + 0.004 * (wrinkle - 0.5)
    edge = smooth((0.026 + 0.032 * o) * size, 0.005 * size, far) * (0.20 + 0.80 * o ** 0.8) * smooth(-0.55 - 0.6 * o, 0.05, broad + 0.35 * mid + 0.35 * wave(U * 3.0, seed + 21))
    blush = smooth(0.45, 1.0, V + 0.15 * mid) * o * 0.30
    col = mix(cream, (0.560, 0.255, 0.110), F(blush))
    col = col + (rust - col) * F(edge)[:, None]
    # the root: raw flesh, purple in the furrows, and a bruise where it stops
    raw = 1 - smooth(0.018, 0.048, from_root + 0.014 * broad + 0.007 * mid - 0.008 * (fold - 0.5))
    bruise = np.exp(-((from_root - 0.050 - 0.016 * broad) / 0.022) ** 2)
    col = mix(col, (0.255, 0.130, 0.135), F(bruise * 0.80 * (0.5 + 0.5 * (1 - wrinkle))))
    col = mix(col, (0.140, 0.020, 0.034), F(raw * 0.96))
    col = mix(col, (0.310, 0.100, 0.120), F(raw * smooth(0.55, 1.0, fold + 0.3 * mid) * smooth(0.012, 0.035, from_root) * 0.75))
    col = mix(col, (0.050, 0.006, 0.012), F(np.maximum(raw, root * 0.6) * smooth(0.45, 0.05, fold) * 0.85))
    # underneath: pale blades, brown between them
    belly = mix(np.tile(v3(0.470, 0.255, 0.140), (U.size, 1)), (0.120, 0.030, 0.014), F(1 - smooth(0.05, 0.60, blade)))
    belly = mix(belly, (0.300, 0.060, 0.040), F(smooth(0.55, 0.15, V)))
    col = col + (belly - col) * F(gilled)[:, None]
    spots = smooth(0.40, 0.62, nz(q, 0.0060, seed + 10, 2)) * (0.15 + 0.85 * F(swell)) * 0.28
    col = mix(col, (0.260, 0.070, 0.022), spots)
    # wet in small broken patches, dry between them
    film = nz(q * v3(1, 1, 0.7), 0.011, seed + 11, 3).reshape(U.shape) + 0.30 * grain
    wet = smooth(-0.02, 0.18, film + 0.25 * raw)
    rough = 0.50 + 0.14 * grain - 0.38 * wet - 0.18 * raw * (1 - wet)
    rough = np.where(drops > 1e-5, 0.07, rough)
    thin = np.clip(0.25 + 0.55 * smooth(0.40, 0.85, V) + 0.05 * swell, 0, 1) * (1 - 0.7 * raw)
    return Q, col, np.clip(F(rough), 0.07, 1), F(thin)


def dense(s, scale=1.0):
    """The (u, w) of the dense version: more of them where the skin turns quickly."""
    w = np.concatenate([np.linspace(0, 1, int(150 * scale), endpoint=False), np.linspace(1, 2, int(36 * scale), endpoint=False), np.linspace(2, 3, int(80 * scale))])
    return np.linspace(-1, 1, int(400 * scale)), w


# The little ones on his shoulders and arms: modelled as big as the others, far from
# the head, baked beside them and planted at a third of the size by build_hunter.py.
SMALL = [dict(name="s%d" % i, long=0.120, low=lo, high=hi, broad=br, foot=0.034, lean=0, over=0, lift=0.10, hang=0.18, dish=0.08, lobe=lb, grow=0.32, fat=0.0165, orange=o, bone=0, x=0, z=0, fore=0, dir=0,
              seed=401 + i * 13, frame=(v3(3.0 + i * 0.35, 0, 0), v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)))
         for i, (lo, hi, br, lb, o) in enumerate(((0.085, 0.070, 0.50, 0.050, 1.0), (0.066, 0.092, 0.54, 0.060, 0.8), (0.075, 0.075, 0.60, 0.042, 0.55)))]

# The phone version: rows of points over the skin, and how many rim points one point
# there stands for (few are needed where the folds run together).
ROWS = [0.0, 0.24, 0.48, 0.70, 0.85, 0.95, 1.12, 1.50, 1.88, 2.10, 2.40, 3.0]
EVERY = [2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 2, 2]
ROWS_SMALL = [0.0, 0.50, 0.86, 1.25, 1.80, 2.25, 3.0]
EVERY_SMALL = [2, 2, 1, 1, 1, 2, 2]


def columns(s, n):
    """Places across the fan for the phone version, closer where the rim bends."""
    P = sheet(s)[0][:, -1]
    d = np.diff(P, axis=0)
    step = np.linalg.norm(d, axis=1)
    t = d / step[:, None]
    bend = np.concatenate([[0], np.arccos(np.clip((t[1:] * t[:-1]).sum(1), -1, 1))])
    bend = np.convolve(bend, np.ones(5) / 5, "same")
    w = np.concatenate([[0], np.cumsum(step + 0.0045 * bend)])
    return np.interp(np.linspace(0, w[-1], n), w, np.linspace(-1, 1, GU))


def low(s, n):
    """Points, triangles (as places in the grid of ROWS) and flat coordinates in metres."""
    rows, every = (ROWS_SMALL, EVERY_SMALL) if s in SMALL else (ROWS, EVERY)
    u, w = columns(s, n), np.array(rows)
    P = skin(s, u, w, False)
    wide = np.linalg.norm(np.diff(P, axis=0), axis=-1).sum(0)
    # as wide as the rim from the outer half of the face to well underneath: laid out at its
    # true width there the lip would be sheared and its map combed into streaks
    wide = np.maximum(wide, wide.max() * np.interp(w, [0, 0.30, 0.70, 2.10, 2.50, 3.0], [0.42, 0.70, 1, 1, 0.80, 0.55]))
    tall = np.linalg.norm(np.diff(P, axis=1), axis=-1).mean(0) * np.where(w[1:] > 2, 0.62, 1.0)
    y = np.concatenate([[0], np.cumsum(tall)])
    flat = np.stack([u[:, None] * 0.5 * wide[None], np.broadcast_to(y[None], (n, len(w)))], -1)
    tris = []
    for b in range(len(w) - 1):
        lo, hi = every[b], every[b + 1]
        for i in range(0, n - 1, 2):
            if lo == hi == 2:
                quads = [((i, b), (i + 2, b), (i + 2, b + 1), (i, b + 1))]
            elif lo == hi:
                quads = [((k, b), (k + 1, b), (k + 1, b + 1), (k, b + 1)) for k in (i, i + 1)]
            elif lo > hi:
                tris += [((i, b), (i + 2, b), (i + 1, b + 1)), ((i, b), (i + 1, b + 1), (i, b + 1)), ((i + 2, b), (i + 2, b + 1), (i + 1, b + 1))]
                continue
            else:
                tris += [((i, b), (i + 1, b), (i, b + 1)), ((i + 1, b), (i + 2, b), (i + 2, b + 1)), ((i + 1, b), (i + 2, b + 1), (i, b + 1))]
                continue
            tris += [t for q in quads for t in halves(P, q)]
    # the winding that makes the upper face look the way its normal does
    a, b, c = (np.array([P[t[k]] for t in tris[:n]]) for k in range(3))
    if np.cross(b - a, c - a).sum(0) @ sheet(s)[2] < 0:
        tris = [t[::-1] for t in tris]
    return P, tris, flat, u, w


def halves(P, q):
    """A quad as two triangles, cut along its shorter diagonal."""
    a, b, c, d = q
    if np.linalg.norm(P[a] - P[c]) <= np.linalg.norm(P[b] - P[d]):
        return [(a, b, c), (a, c, d)]
    return [(a, b, d), (b, c, d)]
