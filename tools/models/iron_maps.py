"""Relief, colour and wear of the door iron, worked out texel by texel (numpy only).

Every part of the iron is a chart: a small flat map in millimetres, u to the
right and v up, drawn three times finer than it is kept. Rust is modelled in the
order it happens: a coat of grey primer, water getting in at edges and screws,
iron swelling under the coat, scale coming away in layers, crumbs, and the
brown water that runs down from all of it. tools/models/iron.py lays the charts
out in one sheet and bends the same relief into the meshes, so what the light
sees in the texture is also there in the outline.
"""
import numpy as np

FINE = 3            # worked out this many times finer than the sheet

# Linear colours, from the light meter on the owner's pictures. Old rust is brown, nearly black where it is
# thick; its red is under twice its green. Orange is only where something broke or ran lately.
BLACKIRON = np.array([0.0125, 0.0092, 0.0080])
DARK = np.array([0.0200, 0.0134, 0.0106])
RUST = np.array([0.0500, 0.0315, 0.0228])
ORANGE = np.array([0.0880, 0.0480, 0.0290])
FRESH = np.array([0.1750, 0.0700, 0.0300])
OCHRE = np.array([0.1050, 0.0650, 0.0350])
PRIMER = np.array([0.0420, 0.0490, 0.0510])
PAINT = np.array([0.1850, 0.1900, 0.1500])        # the door's own, slapped over the iron with the same brush
MOSS_LOW = np.array([0.0090, 0.0110, 0.0045])
MOSS_TIP = np.array([0.0780, 0.0880, 0.0290])
BRASS_OLD = np.array([0.0330, 0.0245, 0.0162])
BRASS = np.array([0.225, 0.160, 0.085])
VERDIGRIS = np.array([0.055, 0.082, 0.064])


# ---------------------------------------------------------------- noise

_DICE = np.random.default_rng(1).random((4, 1 << 16), np.float32)       # a repeat every 256 blobs is never seen
_COS, _SIN = np.cos(_DICE * 2 * np.pi), np.sin(_DICE * 2 * np.pi)


def at(ix, iy, seed):
    """Which throw of the dice belongs to this square of the grid."""
    return ((iy + seed * 57) & 255) * 256 + ((ix + seed * 131) & 255)


def noise(x, y, size, seed):
    """Gradient noise, about -1..1, blobs `size` mm across."""
    x, y = x / size, y / size
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = (x - ix).astype(np.float32), (y - iy).astype(np.float32)
    ix, iy = ix.astype(np.int32), iy.astype(np.int32)
    ux, uy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)

    def corner(dx, dy):
        k = at(ix + dx, iy + dy, seed)
        return _COS[seed & 3].take(k) * (fx - dx) + _SIN[seed & 3].take(k) * (fy - dy)
    low = corner(0, 0) * (1 - ux) + corner(1, 0) * ux
    high = corner(0, 1) * (1 - ux) + corner(1, 1) * ux
    return (low * (1 - uy) + high * uy) * 1.5


def fbm(x, y, size, seed, octaves=5, gain=0.5):
    out, amp, total = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * noise(x + 17.3 * o, y - 9.1 * o, size / 2 ** o, seed + o * 13)
        total += amp
        amp *= gain
    return out / total * 1.35


def cells(x, y, size, seed):
    """Distance to the nearest and second nearest grain, and that grain's own number (0..1)."""
    gx, gy = x / size, y / size
    ix, iy = np.floor(gx).astype(np.int32), np.floor(gy).astype(np.int32)
    gx, gy = (gx - ix).astype(np.float32), (gy - iy).astype(np.float32)
    f1 = np.full(x.shape, 9.0, np.float32)
    f2 = f1.copy()
    own = np.zeros(x.shape, np.float32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            k = at(ix + dx, iy + dy, seed)
            ex, ey = _DICE[0].take(k) + dx - gx, _DICE[1].take(k) + dy - gy
            d = np.sqrt(ex * ex + ey * ey)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            own = np.where(near, _DICE[2].take(k), own)
            f1 = np.where(near, d, f1)
    return f1, f2, own


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    if np.ndim(t) == 2 and (np.ndim(a) in (1, 3) or np.ndim(b) in (1, 3)):
        t = t[..., None]
    return a * (1 - t) + b * t


def blur(a, r):
    """Three box blurs of radius r texels: near enough to a soft one."""
    r = max(1, int(round(r)))
    for _ in range(3):
        for axis in (0, 1):
            p = np.concatenate([np.repeat(np.take(a, [0], axis), r + 1, axis), a, np.repeat(np.take(a, [-1], axis), r, axis)], axis)
            s = np.cumsum(p, axis, dtype=np.float64)
            n = 2 * r + 1
            a = ((np.take(s, range(n, s.shape[axis]), axis) - np.take(s, range(0, s.shape[axis] - n), axis)) / n).astype(np.float32)
    return a


def shifted(a, dx, dy):
    """The value `dx` texels to the right and `dy` up, holding the border."""
    h, w = a.shape
    ys = np.clip(np.arange(h) - dy, 0, h - 1)
    xs = np.clip(np.arange(w) + dx, 0, w - 1)
    return a[ys][:, xs]


# ---------------------------------------------------------------- a chart

class Chart:
    def __init__(s, name, w, h, density, u0=0.0, v0=0.0):
        s.name, s.w, s.h = name, w, h
        s.u0, s.v0 = u0, v0         # what the lower left corner is, in the part's own millimetres
        s.nx, s.ny = max(4, round(w * density)), max(4, round(h * density))
        s.fx, s.fy = s.nx * FINE / w, s.ny * FINE / h        # fine texels per millimetre
        gx = (np.arange(s.nx * FINE) + 0.5) / s.fx + u0
        gy = h - (np.arange(s.ny * FINE) + 0.5) / s.fy + v0
        s.x, s.y = np.meshgrid(gx.astype(np.float32), gy.astype(np.float32))
        n = s.x.shape
        s.H = np.zeros(n, np.float32)
        s.col = np.zeros(n + (3,), np.float32)
        s.rough = np.full(n, 0.9, np.float32)
        s.metal = np.zeros(n, np.float32)
        s.order = np.zeros(n, np.float32)       # 0 bare already, 1 the last bit of coat to go
        s.shade = np.ones(n, np.float32)        # shadow of parts that stand in front of this one
        s.at = (0, 0)

    def height(s, u, v):
        """The relief at a point in millimetres."""
        i = np.clip(((s.h - (np.asarray(v) - s.v0)) * s.fy - 0.5), 0, s.H.shape[0] - 1.001)
        j = np.clip(((np.asarray(u) - s.u0) * s.fx - 0.5), 0, s.H.shape[1] - 1.001)
        a, b = np.floor(i).astype(int), np.floor(j).astype(int)
        p, q = i - a, j - b
        H = s.H
        return (H[a, b] * (1 - p) + H[a + 1, b] * p) * (1 - q) + (H[a, b + 1] * (1 - p) + H[a + 1, b + 1] * p) * q

    def uv(s, u, v, size):
        """Where that point sits in the sheet, 0..1, v up."""
        px = s.at[0] + (np.asarray(u) - s.u0) / s.w * s.nx
        py = s.at[1] + (s.h - (np.asarray(v) - s.v0)) / s.h * s.ny
        return px / size, 1.0 - py / size

    def open_sky(s):
        """How much of the sky each spot sees over its own bumps."""
        f = (s.fx + s.fy) * 0.5
        out = np.zeros_like(s.H)
        for k in range(12):
            a = 2 * np.pi * k / 12
            horizon = np.zeros_like(s.H)
            for r in (0.12, 0.25, 0.5, 0.9, 1.6, 2.8, 4.5):
                dx, dy = int(round(np.cos(a) * r * f)), int(round(np.sin(a) * r * f))
                if dx or dy:
                    d = np.hypot(dx, dy) / f
                    rise = (shifted(s.H, dx, dy) - s.H) / d
                    horizon = np.maximum(horizon, rise)
            out += 1.0 - horizon / np.sqrt(1.0 + horizon * horizon)
        return out / 12

    def finish(s):
        """Fine texels down to the sheet's: albedo+order, normal, occlusion/roughness/metal."""
        ao = s.open_sky() * s.shade
        gy, gx = np.gradient(s.H)
        n = np.stack([-gx * s.fx, gy * s.fy, np.ones_like(s.H)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)

        def down(a):
            a = a.reshape(s.ny, FINE, s.nx, FINE, -1).mean((1, 3))
            return a if a.shape[-1] > 1 else a[..., 0]
        n = down(n)
        # Where the fine normals disagree the spot is rougher than any one of them.
        spread = np.clip(1.0 - np.linalg.norm(n, axis=-1), 0, 1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        # Dirt sits where the light does not reach.
        s.albedo = down(s.col * (0.30 + 0.70 * ao ** 1.5)[..., None])
        s.normal = n
        s.orm = np.stack([down(ao), np.clip(down(s.rough) + spread * 0.5, 0, 1), down(s.metal)], -1)
        s.coat = down(s.order)
        return s


# ---------------------------------------------------------------- rust

def run_down(c, source, reach, seed, wander=0.5):
    """Brown water: what `source` lets go of, carried down and wandering, thinner as it goes."""
    out = np.zeros_like(source)
    keep = np.exp(-1.0 / (reach * c.fy))
    side = noise(c.x, c.y, 9.0, seed) * wander + noise(c.x, c.y, 2.5, seed + 1) * wander * 0.6
    row = np.zeros(source.shape[1], np.float32)
    cols = np.arange(source.shape[1], dtype=np.float32)
    for i in range(source.shape[0]):
        row = np.interp(cols + side[i], cols, row) * keep
        row = np.maximum(row, source[i])
        out[i] = row
    return out


def rust(c, cover, seed, scale=1.0, blisters=8, fresh=1.0, primer=PRIMER, runs=None, film=0.13, avoid=()):
    """Cover the chart in what fifty damp years leave of primed iron.
    cover: 0 the coat holds, 1 nothing left of it. scale: how thick the scale has grown, in steps of 0.3 mm."""
    x, y = c.x, c.y
    rng = np.random.default_rng(seed)
    wx, wy = x + 0.9 * noise(x, y, 5.0, seed + 90), y + 0.9 * noise(x, y, 5.0, seed + 91)
    # Damp hangs in upright streaks, so what is left of the coat stands in them too.
    gone = cover + 0.24 * fbm(wx, wy, 11.0, seed, 6, 0.58) + 0.24 * fbm(wx, wy * 0.38, 8.0, seed + 8, 5, 0.5) + 0.10 * noise(x, y, 1.1, seed + 5)
    bare = step(0.485, 0.515, gone)
    deep = step(0.50, 0.95, gone)

    # Scale: sheets of rust one over another, their edges broken, not rounded.
    f1, f2, own = cells(wx, wy, 2.6, seed + 7)
    lift = fbm(wx, wy, 8.0, seed + 20, 6, 0.56) * 1.9 + (own - 0.5) * 0.55 + deep * 0.5
    k = np.floor(lift)
    part = lift - k
    sheet = k + step(0.40, 0.47, part) + 0.18 * (part - 0.5)
    lip = step(0.30, 0.42, part) * step(0.62, 0.47, part)       # where a sheet has just broken off
    # Grain: rust is never smooth, at any size.
    g1, _, o1 = cells(x, y, 0.85, seed + 31)
    g2, _, o2 = cells(x, y, 0.42, seed + 37)
    grain = np.clip(1 - g1 * 1.25, 0, 1) * (0.35 + 0.65 * o1) * 0.13 + np.clip(1 - g2 * 1.2, 0, 1) * (0.4 + 0.6 * o2) * 0.055
    pits = fbm(x, y, 2.4, seed + 41, 4) * 0.11
    hollow = step(0.35, 0.85, noise(x, y, 1.7, seed + 47)) * 0.16
    iron = 0.17 * scale * sheet + 0.16 * deep + (grain + pits) * (0.65 + 0.35 * scale) - hollow
    # The coat: a film with an edge, lifted where the rust pushes under it.
    creep = step(0.33, 0.49, gone)
    coat = film + 0.16 * creep * step(-0.2, 0.5, noise(x, y, 3.2, seed + 51)) + 0.010 * fbm(x, y, 0.8, seed + 53, 3) + 0.02 * noise(x, y, 6.0, seed + 55)
    H = mix(coat, iron, bare)

    fresh_at = lip * bare * step(0.05, 0.6, noise(x, y, 7.0, seed + 61) + 0.25) * 0.75
    # Blisters: the skin domes, and some have burst and show bright rust inside.
    for n in range(blisters):
        for _ in range(30):
            bx, by = rng.uniform(x.min() + 3, x.max() - 3), rng.uniform(y.min() + 3, y.max() - 3)
            i, j = int((c.h - (by - c.v0)) * c.fy), int((bx - c.u0) * c.fx)
            if gone[min(max(i, 0), gone.shape[0] - 1), min(max(j, 0), gone.shape[1] - 1)] > 0.30 and all(np.hypot(bx - a[0], by - a[1]) > a[2] + 1.5 for a in avoid):
                break
        r = rng.uniform(0.9, 2.3)
        q = np.hypot((x - bx) * rng.uniform(0.8, 1.35), y - by) / r + 0.22 * noise(x, y, 1.5, seed + 300 + n) + 0.10 * noise(x, y, 0.6, seed + 330 + n)
        dome = np.sqrt(np.clip(1 - q * q, 0, 1))
        tall = r * rng.uniform(0.22, 0.34)
        if rng.random() < 0.55:
            crater = step(0.74, 0.60, q + 0.16 * noise(x, y, 0.8, seed + 360 + n))
            H = H + dome * tall * (1 - crater) + crater * (-0.12 + 0.12 * fbm(x, y, 0.7, seed + 380 + n, 3))
            fresh_at = np.maximum(fresh_at, crater)
        else:
            H = H + dome * tall
        bare = np.maximum(bare, step(1.05, 0.85, q))
    # Crumbs that came off and stuck again.
    d, _, own = cells(wx, wy, 1.9, seed + 71)
    r = 0.12 + 0.20 * ((own * 7.3) % 1.0)
    crumb = (own < 0.34 * step(0.25, 0.75, gone + 0.25 * noise(x, y, 8, seed + 72))) * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
    H = H + crumb * r * 1.25

    # Colour follows the relief: dark where it is deep and old, orange on what broke last.
    f = (c.fx + c.fy) * 0.5
    proud = np.clip((H - blur(H, 0.55 * f)) / 0.10, -1.5, 1.5)
    broad = fbm(x, y, 13.0, seed + 81, 5)
    fine = fbm(x, y, 1.4, seed + 83, 4)
    t = 0.50 + 0.46 * broad + 0.10 * fine + 0.24 * proud
    col = mix(mix(DARK, RUST, step(0.16, 0.86, t)), ORANGE, step(0.80, 1.35, t) * 0.7)
    col = mix(col, BLACKIRON * 1.7, step(0.10, 0.75, fbm(wx, wy, 15.0, seed + 82, 4) + 0.12 * fine) * 0.72)           # purple black, where scale is thick and sound
    col = mix(col, FRESH * (0.75 + 0.35 * fine[..., None]), np.clip(fresh_at * fresh, 0, 1) * 0.7)
    col = mix(col, RUST * 1.3, crumb * 0.5)
    # Primer: scuffed, stained brown where rust is coming.
    scuff = fbm(x, y * 0.6, 3.0, seed + 85, 5)
    paint = primer * (0.86 + 0.26 * scuff + 0.10 * noise(x, y, 0.5, seed + 86))[..., None]
    paint = mix(paint, BLACKIRON * 2.2, step(0.05, 0.8, noise(x, y * 0.3, 2.6, seed + 87)) * 0.45)
    paint = mix(paint, OCHRE * 0.55, step(0.12, 0.50, gone + 0.12 * fine) * 0.72)
    paint = mix(paint, RUST * 0.8, step(0.55, 0.9, noise(x, y, 0.9, seed + 88) + 0.55 * step(0.2, 0.5, gone)) * 0.8)       # specks through the film
    c.H += H
    c.col[:] = mix(paint, col, bare)
    source = np.clip(bare * step(0.5, 0.8, gone) * 0.55 + fresh_at * 1.2, 0, 1)
    if runs is not None:
        source = np.maximum(source, runs)
    wet = run_down(c, source.astype(np.float32), 20.0, seed + 95) * (0.62 + 0.55 * noise(x, y * 0.12, 1.5, seed + 96)) * (1 - source * 0.5)
    c.col[:] = mix(c.col, mix(OCHRE, FRESH * 0.75, step(-0.1, 0.7, noise(x, y, 5, seed + 97))), np.clip(wet * 1.5, 0, 1) * (0.86 - 0.50 * bare))
    c.rough[:] = mix(0.60 + 0.12 * scuff + 0.2 * creep, 0.66 + 0.12 * fine - 0.14 * step(0.2, 0.9, -broad) - 0.05 * proud, bare)
    c.order[:] = np.where(bare > 0.5, 0.0, np.clip((0.5 - gone) / 0.55, 0.02, 1.0))
    c.gone, c.bare, c.fresh_at = gone, bare, fresh_at
    return c


def painted(c, where, seed, paint=PAINT, gloss=0.55, thick=0.30):
    """The door's paint over iron that was never taken off to paint it: thick in the corners, chipped where it was used."""
    x, y = c.x, c.y
    wx = x + 0.8 * noise(x, y, 4.0, seed + 1)
    hold = where + 0.30 * fbm(wx, y * 0.75, 10.0, seed + 2, 6, 0.6) + 0.05 * noise(x, y, 0.9, seed + 3)
    on = step(0.485, 0.515, hold)
    lip = step(0.40, 0.49, hold) * (1 - on)
    crack = step(0.035, 0.010, np.abs(noise(wx, y, 6.5, seed + 4))) * step(-0.1, 0.4, noise(x, y, 9.0, seed + 5))
    brush = noise(x * 1.8, y * 0.10, 1.2, seed + 6)
    c.H[:] = mix(c.H, 0.45 * c.H + thick + 0.05 * step(0.62, 0.50, hold) + 0.012 * brush - 0.16 * crack, on)
    old = paint * (0.80 + 0.16 * fbm(x, y, 7.0, seed + 7, 4) + 0.06 * brush)[..., None]
    old = mix(old, old * np.array([0.62, 0.50, 0.36]), step(0.10, 0.75, fbm(x, y * 0.3, 6.0, seed + 8, 4) + 0.5 * step(0.62, 0.50, hold)) * 0.75)       # rust weeping through
    c.col[:] = mix(c.col, mix(old, BLACKIRON * 1.6, crack * 0.8), on)
    c.col[:] = mix(c.col, BLACKIRON * 1.3, lip * 0.5)
    c.rough[:] = mix(c.rough, gloss, on)
    c.on = on
    c.order[:] = np.where(on > 0.5, np.clip((hold - 0.5) / 0.5, 0.05, 1.0), c.order)
    return c


def green(c, where, seed):
    """Algae and the first film of moss: colour, and a little nap."""
    x, y = c.x, c.y
    m = step(0.42, 0.66, where + 0.34 * fbm(x, y, 4.5, seed, 5, 0.6))
    d, _, own = cells(x, y, 0.62, seed + 3)
    # Single tufts run ahead of the mat.
    m = np.maximum(m, step(0.24, 0.44, where + 0.34 * fbm(x, y, 4.5, seed, 5, 0.6)) * (own > 0.72) * step(0.62, 0.40, d))
    tuft = np.clip(1 - d * 1.3, 0, 1)
    c.H += m * (0.10 + 0.34 * tuft * (0.4 + 0.6 * own))
    c.col[:] = mix(c.col, mix(MOSS_LOW, MOSS_TIP * 0.8, tuft * (0.25 + 0.75 * own)), m * 0.94)
    c.rough[:] = mix(c.rough, 1.0, m)
    c.order[:] = c.order * (1 - m)
    c.green = m
    return c


# ---------------------------------------------------------------- a look without Blender

def lit(c, sun=(-0.75, 0.35, 0.55), sky=0.10, strength=1.6):
    """The chart as the torch would show it, for a quick look."""
    L = np.array(sun, float)
    L /= np.linalg.norm(L)
    n = c.normal
    nl = np.clip(n @ L, 0, 1)
    H = c.H.reshape(c.ny, FINE, c.nx, FINE).mean((1, 3))
    f = c.nx / c.w
    seen = np.ones_like(H)
    for r in (0.3, 0.6, 1.0, 1.6, 2.5, 4.0):
        dx, dy = L[0] * r * f, L[1] * r * f
        seen = np.minimum(seen, 1 - step(0.0, 0.12, shifted(H, int(round(dx)), int(round(dy))) - H - r * L[2] / np.hypot(L[0], L[1])))
    half = L + np.array([0, 0, 1.0])
    half /= np.linalg.norm(half)
    gloss = (1 - c.orm[..., 1]) ** 2
    spec = np.clip(n @ half, 0, 1) ** (2 + 60 * gloss) * gloss * 0.6
    light = nl * seen * strength
    out = c.albedo * (light[..., None] * np.array([1.0, 0.94, 0.82]) + (sky * c.orm[..., 0])[..., None]) * 1.9 + (spec * seen * strength)[..., None]
    return srgb(out)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


# ---------------------------------------------------------------- the hinge, millimetres

TALL = 110.0            # a four and a half inch butt hinge
OUTER = 40.5            # from the pin to the outer edge of a leaf
INNER = 4.6             # where the leaf dives under the barrel
THICK = 2.6
SKIRT = 2.6             # the edge of the leaf, unfolded outwards
PIN = 7.1               # radius of the barrel
SCREW = 5.3             # radius of a screw's head
SCREWS = {"a": [(28.4, 96.0), (31.2, 55.0), (28.8, 13.0)], "b": [(28.0, 95.4), (30.6, 53.8), (28.6, 13.6)]}
CUTS = [0.0, 21.2, 44.0, 66.6, 88.8, TALL]          # where one knuckle ends and the next begins


def outline(kind, seed):
    """How far the edge of a leaf has been eaten, in mm, at a point on it; used by map and mesh alike."""
    bites = {"r": 1.0, "s": 0.12}[kind]

    def eaten(u, v):
        u, v = np.asarray(u, np.float32), np.asarray(v, np.float32)
        a = 0.40 + 0.75 * fbm(u, v, 9.0, seed, 4, 0.6) + 0.35 * noise(u, v, 2.2, seed + 3)
        b = step(0.42, 0.8, noise(u, v, 11.0, seed + 5)) * 1.6
        return np.clip(a + b, 0.0, 2.4) * bites
    return eaten


def inside(u, v, edge):
    """Signed distance to the edge of the leaf, positive on the iron. edge: which leaf, (kind, seed)."""
    d = np.minimum(np.minimum(OUTER - u, v), TALL - v)
    # Corners a file went over once.
    cu, cv = OUTER - u - 2.0, np.minimum(v, TALL - v) - 2.0
    d = np.where((cu < 0) & (cv < 0), 2.0 - np.hypot(cu, cv), d)
    return d - outline(*edge)(u, v)


def leaf_chart(side, kind, density, seed):
    c = Chart("leaf_%s_%s" % (side, kind), OUTER - INNER + SKIRT, TALL + 2 * SKIRT, density, INNER, -SKIRT)
    x, y = c.x, c.y
    c.edge = (kind, seed)
    d = inside(x, y, c.edge)
    holes = np.min([np.hypot(x - a, y - b) for a, b in SCREWS[side]], 0)
    spots = [(a, b, SCREW + 1.0) for a, b in SCREWS[side]]
    under = np.max([step(4.6, 1.5, np.abs(x - a + 0.8 * noise(x * 0, y, 9.0, seed + 11))) * (y < b) * np.exp(-(b - y) / 16.0) for a, b in SCREWS[side]], 0)
    if kind == "r":
        cover = 0.335 + 0.36 * step(8.5, 0.5, d) + 0.34 * step(10.5, 5.5, holes) + 0.22 * under + 0.24 * step(26.0, 4.0, y) * step(-0.3, 0.5, noise(x, y, 12, seed + 12)) + 0.10 * step(11, 5, x)
        rust(c, cover, seed, scale=1.0, blisters=13, avoid=spots, runs=step(SCREW + 2.2, SCREW + 1.0, holes))
    else:
        cover = -0.16 + 0.50 * step(3.2, 0.0, d) + 0.44 * step(7.6, 5.2, holes) + 0.20 * under + 0.12 * step(12, 5, x)
        rust(c, cover + 0.22, seed, scale=0.45, blisters=5, avoid=spots, runs=0.6 * step(SCREW + 1.6, SCREW + 1.0, holes))
        painted(c, 0.60 - 0.36 * step(4.0, 0.3, d) - 0.30 * step(8.5, 5.5, holes) + 0.10 * step(9, 6, x), seed + 70)
    # Countersunk: a dish, and a dark ring round the head.
    c.H -= 0.75 * step(SCREW + 1.15, SCREW + 0.15, holes)
    ring = step(SCREW + 0.80, SCREW + 0.40, holes)
    c.col[:] = mix(c.col, BLACKIRON * 0.7, ring * 0.92)
    rim = step(1.1, 0.3, np.abs(holes - SCREW - 1.55))
    c.H += rim * 0.10
    c.col[:] = mix(c.col, ORANGE * 0.85, rim * 0.55 * step(-0.5, 0.4, noise(x, y, 3, seed + 14)))
    # The barrel shades what is beside it, and there the damp stays.
    c.shade = 0.30 + 0.70 * step(INNER + 1.0, INNER + 6.5, x)
    if kind == "r":
        lean = 0.88 * step(22.0, 6.0, x) * (step(74, 92, y) * step(112, 104, y) + step(44, 30, y) * step(5, 16, y)) + 0.30 * step(11.5, 7.0, x)
        green(c, lean, seed + 60)
    else:
        green(c, 0.36 * step(10.0, 7.0, x) * step(66, 40, y) + 0.05, seed + 60)
    # Over the edge the iron turns down; the relief there is its side.
    c.H -= 0.55 * step(0.75, 0.0, d) ** 1.5
    off = step(0.0, -0.25, d)
    c.H = np.where(d < 0, -0.55 + 0.35 * (c.H + 0.55), c.H)
    c.col[:] = mix(c.col, mix(BLACKIRON, RUST * 0.8, step(-0.4, 0.8, fbm(x, y, 2.0, seed + 15))), off * 0.8)
    c.order[:] *= 1 - off
    return c.finish()


def barrel_chart(kind, density, seed):
    """The five knuckles unrolled: u runs round (0 faces the room), v up. The ends hold the two tips."""
    round_ = 2 * np.pi * PIN
    c = Chart("barrel_" + kind, round_, TALL, density, -round_ / 2, 0.0)
    x, y = c.x, c.y
    # Wrap the noise: blend the last few millimetres into the first.
    cut = np.min([np.abs(y - v + 0.10 * noise(x, y, 6.0, seed + 40)) for v in CUTS[1:-1]], 0)
    ends = np.minimum(y, TALL - y)
    joint = step(1.5, 0.0, cut)
    each = np.searchsorted(CUTS, y.ravel()).reshape(y.shape)
    tone = np.array([0, 0.05, -0.06, 0.02, -0.03, 0.06, 0.0], np.float32)[np.clip(each, 0, 6)]
    if kind == "r":
        rust(c, 0.52 + tone + 0.25 * joint + 0.18 * step(3, 0, ends), seed, scale=0.62, blisters=5)
    else:
        rust(c, 0.28 + tone + 0.42 * joint + 0.3 * step(2, 0, ends), seed, scale=0.35, blisters=2)
        painted(c, 0.52 - 0.45 * joint - 0.3 * step(3, 0, ends) - 0.16 * step(6, 0, np.abs(x)), seed + 70)
    # Rubbed where one knuckle turns on the next, dark in the gap between them.
    worn = step(2.3, 1.1, cut) * step(0.45, 0.9, cut)
    c.col[:] = mix(c.col, np.array([0.062, 0.052, 0.046]), worn * 0.35 * step(-0.2, 0.5, noise(x, y, 5, seed + 42)))
    c.H -= 0.9 * step(0.55, 0.18, cut) + 0.22 * step(1.2, 0.5, cut)
    c.col[:] = mix(c.col, BLACKIRON * 0.5, step(0.75, 0.25, cut))
    c.order[:] *= 1 - step(0.9, 0.4, cut)
    if kind == "r":
        side = step(3.6, 7.4, np.abs(x)) * step(15, 10, np.abs(x))
        green(c, 0.52 * side * (step(72, 92, y) + step(46, 26, y)) - 0.05, seed + 61)
    return c.finish()


def tip_chart(density, seed):
    """The ball at each end of the pin, seen from its own end."""
    r = PIN + 1.6
    c = Chart("tip", 2 * r, 2 * r, density, -r, -r)
    rust(c, 0.75 + 0 * c.x, seed, scale=0.5, blisters=0)
    c.col[:] = mix(c.col, np.array([0.060, 0.047, 0.040]), step(5.5, 0.0, np.hypot(c.x, c.y)) * 0.25)
    return c.finish()


def screw_chart(n, density, seed, clean=0.0):
    """One slotted head. The slot lies along u; every head has been slipped in its own way."""
    r = SCREW + 0.9
    c = Chart("screw_%d" % n, 2 * r, 2 * r, density, -r, -r)
    x, y = c.x, c.y
    rng = np.random.default_rng(seed)
    q = np.hypot(x, y)
    rust(c, 0.72 - 0.5 * clean + 0 * x, seed, scale=0.32, blisters=0, film=0.05)
    c.H *= 0.75
    c.H += 0.55 * (1 - np.clip(q / SCREW, 0, 1) ** 2)
    wide = 0.66 + 0.10 * noise(x, y, 4.0, seed + 2) + rng.uniform(-0.05, 0.12)
    slot = step(wide + 0.16, wide - 0.10, np.abs(y + 0.12 * noise(x, y, 3.0, seed + 3)))
    # Where a driver slipped out of it.
    burr = step(1.5, 0.5, np.abs(np.abs(y) - wide - 0.25)) * step(1.6, 4.4, np.abs(x)) * (np.sign(x) * np.sign(y) * rng.choice([-1, 1]) > 0)
    c.H += burr * 0.10 - slot * (1.05 + 0.25 * noise(x, y, 2.0, seed + 4))
    c.col[:] = mix(c.col, ORANGE * 0.9, burr * 0.4)
    c.col[:] = mix(c.col, BLACKIRON * 0.55, slot * 0.92)
    side = step(SCREW - 0.28, SCREW + 0.05, q)
    c.H -= side * 0.6
    c.col[:] = mix(c.col, BLACKIRON, side * 0.7 * (1 - slot))
    c.col[:] = mix(c.col, ORANGE, 0.45 * (1 - slot) * step(0.7, 0.2, np.abs(q - SCREW + 0.75)) * step(-0.3, 0.5, noise(x, y, 3.0, seed + 6)))
    c.order[:] = c.order * (1 - slot) * (1 - side)
    return c.finish()


def hole_chart(density, seed):
    """Where a screw has fallen out: the countersink, and a hole into black wood."""
    r = SCREW + 0.9
    c = Chart("hole", 2 * r, 2 * r, density, -r, -r)
    q = np.hypot(c.x, c.y)
    rust(c, 0.9 + 0 * c.x, seed, scale=0.4, blisters=0)
    c.col[:] *= 0.75
    deep = step(2.5, 2.0, q + 0.25 * noise(c.x, c.y, 1.5, seed + 1))
    c.H -= 1.7 * np.clip((SCREW - q) / 3.0, 0, 1) + deep * 2.0
    c.col[:] = mix(c.col, np.array([0.004, 0.003, 0.002]), deep)
    return c.finish()


def moss_chart(density, seed):
    """Moss from close by: thousands of little stars, dark between, light at the tips."""
    c = Chart("moss", 34.0, 34.0, density)
    x, y = c.x, c.y
    d, d2, own = cells(x, y, 1.05, seed)
    e, _, own2 = cells(x + 0.3 * noise(x, y, 1.0, seed + 5), y, 0.46, seed + 1)
    star = np.clip(1 - d * 1.15, 0, 1)
    leaf = np.clip(1 - e * 1.3, 0, 1)
    c.H += 0.55 * star * (0.5 + 0.5 * own) + 0.30 * leaf + 0.35 * fbm(x, y, 6.0, seed + 2, 3)
    t = np.clip(0.10 + 0.55 * star * own + 0.62 * leaf * own2 + 0.18 * noise(x, y, 8.0, seed + 3), 0, 1)
    col = mix(MOSS_LOW, MOSS_TIP, t)
    dry = step(0.15, 0.7, noise(x, y, 7.0, seed + 4))
    c.col[:] = mix(col, col * np.array([1.35, 0.95, 0.75]), dry * 0.8)
    c.rough[:] = 1.0
    return c.finish()


# ---------------------------------------------------------------- everything else on a door

def box(u, v, w, h, r=2.0):
    """Signed distance to a rounded rectangle, positive inside."""
    x, y = np.abs(u) - w / 2 + r, np.abs(v) - h / 2 + r
    return r - np.hypot(np.maximum(x, 0), np.maximum(y, 0)) - np.minimum(np.maximum(x, y), 0)


def keyhole(u, v, r=2.7, long_=8.5):
    """Positive inside the hole: a round eye with a slot under it."""
    return np.maximum(r - np.hypot(u, v), np.minimum(np.minimum(1.35 + 0.05 * np.abs(v) - np.abs(u), v + long_), -v))


def _key_shape(u, v):
    """The tall plate behind a knob: square shouldered, with a step in at each end."""
    return np.maximum(box(u, v, 42, 152, 3.0), box(u, v, 31, 186, 5.0))


def _hook_shape(u, v):
    """Cast: two round pads joined by a waist."""
    pads = np.maximum(13.0 - np.hypot(u, v - 24.0), 11.0 - np.hypot(u, v + 27.0))
    waist = np.minimum(8.0 - np.abs(u) + 0.0045 * v * v, 27.0 - np.abs(v))
    return np.maximum(pads, waist)


# name: width, height, thickness, how far the edge may be eaten, shape, screws [u, v], in millimetres from the middle.
PLATES = {
    "keyplate": (42.0, 186.0, 2.2, 0.45, _key_shape, [(0.0, 84.0), (0.0, -84.0)]),
    "lock": (140.0, 96.0, 20.0, 0.5, lambda u, v: box(u, v, 140, 96, 4.0), [(-62.0, 40.0), (62.0, 40.0), (62.0, -40.0), (-62.0, -40.0)]),
    "strike": (30.0, 134.0, 2.0, 1.0, lambda u, v: box(u, v, 30, 134, 5.0), [(0.0, 55.0), (0.0, -55.0)]),
    "bolt": (36.0, 120.0, 2.2, 1.0, lambda u, v: box(u, v, 36, 120, 2.0), [(-13.0, 52.0), (13.0, 52.0), (13.0, -52.0), (-13.0, -52.0)]),
    "keeper": (36.0, 26.0, 2.2, 0.8, lambda u, v: box(u, v, 36, 26, 2.0), [(-13.0, 0.0), (13.0, 0.0)]),
    "hook": (26.0, 76.0, 4.0, 0.25, _hook_shape, [(0.0, 29.0), (0.0, -30.0)]),
}
STRIKE_HOLE = (-2.0, 0.0, 15.0, 42.0)          # middle, width, height
KEY_AT = {"keyplate": (0.0, -46.0), "lock": (24.0, -18.0)}
KNOB_AT = {"keyplate": (0.0, 28.0), "lock": (24.0, 20.0)}
SMALL = 0.72                                   # screws in the lighter pieces are this much smaller


def plate_sdf(name, u, v):
    """Signed distance to a plate's eaten edge."""
    w, h, _t, bite, shape, _s = PLATES[name]
    seed = 1300 + sorted(PLATES).index(name) * 40
    u, v = np.asarray(u, np.float32), np.asarray(v, np.float32)
    eaten = np.clip(0.45 + 0.8 * fbm(u, v, 8.0, seed, 4, 0.6) + 0.3 * noise(u, v, 2.2, seed + 3), 0, 2.0) * bite
    return shape(u, v) - eaten


def plate_chart(name, density):
    w, h, _t, bite, _shape, screws = PLATES[name]
    seed = 1300 + sorted(PLATES).index(name) * 40
    c = Chart(name, w + 2 * SKIRT, h + 2 * SKIRT, density, -w / 2 - SKIRT, -h / 2 - SKIRT)
    x, y = c.x, c.y
    d = plate_sdf(name, x, y)
    size = SCREW * SMALL
    holes = np.min([np.hypot(x - a, y - b) for a, b in screws], 0)
    spots = [(a, b, size + 0.6) for a, b in screws]
    drip = 0.7 * step(size + 1.8, size + 0.8, holes)
    cover = 0.24 + 0.34 * step(6.0, 0.4, d) + 0.32 * step(8.0, 4.0, holes)
    coat = {"lock": np.array([0.021, 0.0205, 0.0195]), "keyplate": np.array([0.0270, 0.0212, 0.0158]), "hook": np.array([0.024, 0.0235, 0.022])}.get(name, PRIMER)
    relief = np.zeros_like(x)
    if name == "lock":
        # A folded case: a bead round the front, a raised field, rivets.
        relief += 0.55 * step(5.5, 4.3, d) - 0.45 * step(2.6, 0.0, d) ** 2 + 0.35 * step(0.9, 0.2, np.abs(d - 11.0))
        for a, b in ((-62.0, 0.0), (-20.0, 40.0), (-20.0, -40.0)):
            relief += 0.9 * np.sqrt(np.clip(1 - (np.hypot(x - a, y - b) / 2.7) ** 2, 0, 1))
        cover = cover + 0.05 + 0.20 * step(-10, -46, y) + 0.12 * step(4, 0, np.abs(d - 5.0))
    if name == "keyplate":
        relief += 0.45 * step(3.4, 2.4, d) * step(0.6, 1.4, d) + 0.25 * step(0.6, 0.1, np.abs(d - 5.0))
        cover = cover - 0.16 + 0.16 * step(-20, -90, y)
    if name == "hook":
        relief += 1.6 * step(0.0, 7.0, d) - 1.6
        cover = cover - 0.10
    if name == "bolt":
        cover = cover + 0.12 * step(9, 5, np.abs(x))
    rust(c, cover, seed, scale={"lock": 0.75, "keyplate": 0.35, "hook": 0.45}.get(name, 0.9), blisters={"lock": 16, "keyplate": 2, "hook": 2}.get(name, 6), avoid=spots, primer=coat, runs=drip)
    c.H += relief
    c.H -= 0.6 * step(size + 0.9, size + 0.1, holes)
    c.col[:] = mix(c.col, BLACKIRON, step(size + 0.8, size + 0.3, holes) * 0.75)
    if name in KNOB_AT:
        q = np.hypot(x - KNOB_AT[name][0], y - KNOB_AT[name][1])
        c.shade *= 0.35 + 0.65 * step(11.0, 27.0, q)                       # the knob stands over it
        c.H += 0.5 * step(14.0, 13.2, q)
        c.col[:] = mix(c.col, BLACKIRON, 0.6 * step(1.6, 0.4, np.abs(q - 14.0)))
        k = keyhole(x - KEY_AT[name][0], y - KEY_AT[name][1])
        rim = step(-2.4, -1.6, k)
        c.H += 0.45 * rim - 2.4 * step(-0.25, 0.25, k)
        c.col[:] = mix(c.col, BRASS_OLD * 1.6, 0.5 * step(-1.5, -0.4, k))   # rubbed by fifty years of keys, then fifty of nothing
        c.col[:] = mix(c.col, np.array([0.003, 0.0025, 0.002]), step(-0.2, 0.3, k))
        c.order[:] *= 1 - step(-0.6, 0.0, k)
    if name == "strike":
        a, b, w0, h0 = STRIKE_HOLE
        k = box(x - a, y - b, w0, h0, 1.0) + 0.3 * noise(x, y, 3.0, seed + 9)
        c.H -= 3.0 * step(-0.2, 0.35, k) - 0.35 * step(-1.6, -0.6, k)
        # Behind it: a mortice cut in raw wood, black with damp.
        wood = np.array([0.020, 0.013, 0.008]) * (0.5 + 0.9 * step(-0.4, 0.6, noise(x * 5, y * 0.6, 3.0, seed + 10)))[..., None]
        c.col[:] = mix(c.col, wood * (0.25 + 0.75 * step(9.0, 0.0, k))[..., None], step(0.0, 0.4, k))
        c.rough[:] = mix(c.rough, 0.95, step(0.0, 0.4, k))
        c.order[:] *= 1 - step(-0.3, 0.2, k)
        polish = step(2.8, 0.6, np.abs(k + 1.8)) * step(-1, 6, x)
        c.col[:] = mix(c.col, np.array([0.085, 0.075, 0.068]), polish * 0.3)
    c.H -= 0.5 * step(0.8, 0.0, d) ** 1.5
    off = step(0.0, -0.25, d)
    c.H = np.where(d < 0, -0.5 + 0.35 * (c.H + 0.5), c.H)
    c.col[:] = mix(c.col, mix(BLACKIRON, RUST * 0.8, step(-0.4, 0.8, fbm(x, y, 2.0, seed + 15))), off * 0.75)
    c.order[:] *= 1 - off
    return c.finish()


KNOB = [(11.5, 0.0), (11.5, 3.2), (9.0, 4.6), (8.2, 12.0), (10.5, 17.5), (18.5, 21.5), (25.0, 27.5), (27.6, 34.5), (26.6, 41.5), (22.0, 48.0), (13.5, 52.6), (0.0, 54.6)]


def brass(c, seed, rub, foul, at=None):
    """Brass nobody has polished for fifty years. rub: where palms went; foul: where dirt and green stay.
    at: where on the front each spot would be, so that front and side share one skin."""
    x, y = (c.x, c.y) if at is None else at
    blot = fbm(x, y, 11.0, seed, 5, 0.55)
    spot = fbm(x, y, 2.2, seed + 1, 4)
    d, _, own = cells(x, y, 1.3, seed + 2)
    pit = (own < 0.22) * np.clip(1 - d / (0.10 + 0.9 * own), 0, 1)
    clean = np.clip(step(0.15, 0.95, rub + 0.45 * blot + 0.18 * spot), 0, 1)
    col = mix(BRASS_OLD * (0.62 + 0.5 * step(-0.6, 0.6, blot))[..., None], BRASS * 0.72, clean)
    col = mix(col, np.array([0.036, 0.022, 0.014]), step(0.10, 1.0, 0.7 * spot + 0.6 * foul) * (1 - 0.7 * clean) * 0.6)
    sick = step(0.50, 0.95, foul + 0.55 * noise(x, y, 5.0, seed + 5) + 0.25 * spot)
    col = mix(col, VERDIGRIS * (0.65 + 0.5 * noise(x, y, 0.8, seed + 6))[..., None], sick * 0.8)
    # Scratches: rings on the front finger, and each its own way.
    rng = np.random.default_rng(seed)
    cut = np.zeros_like(x)
    for _ in range(26):
        a, bx, by, long_ = rng.uniform(0, np.pi), rng.uniform(x.min(), x.max()), rng.uniform(y.min(), y.max()), rng.uniform(3, 13)
        along, across = (x - bx) * np.cos(a) + (y - by) * np.sin(a), -(x - bx) * np.sin(a) + (y - by) * np.cos(a) + 0.004 * ((x - bx) ** 2)
        cut = np.maximum(cut, step(0.16, 0.04, np.abs(across)) * step(long_, long_ * 0.6, np.abs(along)) * rng.uniform(0.3, 1))
    c.H += -0.05 * cut - 0.14 * pit + 0.02 * spot + 0.10 * sick * (0.5 + 0.5 * noise(x, y, 0.7, seed + 7)) + 0.10 * noise(x, y, 14.0, seed + 8)
    c.col[:] = mix(col, BRASS * 0.6, cut * 0.5 * (1 - sick))
    c.col[:] = mix(c.col, BLACKIRON * 0.7, pit * 0.8)
    c.metal[:] = np.clip(1 - sick - 0.7 * pit, 0, 1) * (0.55 + 0.45 * clean)
    c.rough[:] = mix(0.50 + 0.14 * spot, 0.30, clean) + 0.3 * sick
    return c


def knob_front(density, seed=1501):
    r = 28.5
    c = Chart("knob_front", 2 * r, 2 * r, density, -r, -r)
    q = np.hypot(c.x, c.y)
    brass(c, seed, 0.50 * step(26, 4, np.hypot(c.x - 5, c.y - 4)) + 0.12, 0.22 * step(-6, -26, c.y) + 0.12)
    # A turned ring round the middle, black with old polish.
    ring = step(0.55, 0.1, np.abs(q - 9.5))
    c.H -= 0.25 * ring
    c.col[:] = mix(c.col, BLACKIRON * 0.7, ring * 0.7)
    return c.finish()


def knob_side(density, seed=1531):
    """Unrolled: u round (at 24 mm radius), v from the plate outwards along the profile."""
    c = Chart("knob_side", 150.0, 62.0, density, -75.0, 0.0)
    # The two ends meet: turn the noise round a cylinder by blending.
    x, y = c.x, c.y
    q = np.array(KNOB)
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    r = np.interp(y, run, q[:, 0]).astype(np.float32)
    a = x / 74.5 * np.pi
    brass(c, 1501, 0.12 * step(24, 40, y), 0.12 + 0.68 * step(32, 10, y) + 0.22 * step(6, 26, -np.cos(a) * r) * step(30, 44, y), at=(np.sin(a) * r, np.cos(a) * r))
    c.shade = 0.35 + 0.65 * step(6, 34, y)
    return c.finish()


def bar_chart(name, w, h, density, seed, cover, worn):
    """Round bar unrolled: the bolt's rod, the hook's arms, small knobs."""
    c = Chart(name, w, h, density, -w / 2, 0.0)
    rust(c, cover + 0 * c.x, seed, scale=0.4, blisters=2)
    c.col[:] = mix(c.col, np.array([0.078, 0.068, 0.061]), worn * step(-0.2, 0.6, noise(c.x, c.y * 0.3, 4.0, seed + 60)) * step(w * 0.35, 0.0, np.abs(c.x)))
    return c.finish()


def side_chart(density, seed=1571):
    """The side of the lock's case: one strip serves all four."""
    c = Chart("lock_side", 140.0, 20.0, density, -70.0, 0.0)
    rust(c, 0.34 + 0.30 * step(5, 0, c.y) + 0.22 * step(16, 20, c.y), seed, scale=0.7, blisters=3, primer=np.array([0.021, 0.0205, 0.0195]))
    c.shade = 0.45 + 0.55 * step(0, 9, c.y)
    return c.finish()


def recipes(k=3.8):
    """name -> how to work that chart out."""
    out = {}
    for side, kind, seed in (("a", "r", 101), ("b", "r", 207), ("a", "s", 409), ("b", "s", 503)):
        out["leaf_%s_%s" % (side, kind)] = lambda side=side, kind=kind, seed=seed: leaf_chart(side, kind, k, seed)
    out["barrel_r"] = lambda: barrel_chart("r", k, 311)
    out["barrel_s"] = lambda: barrel_chart("s", k, 607)
    out["tip"] = lambda: tip_chart(4.0, 701)
    for n in range(6):
        out["screw_%d" % n] = lambda n=n: screw_chart(n, 4.8, 800 + 17 * n, clean=(0, 0, 0, 0.35, 0.5, 0.0)[n])
    out["hole"] = lambda: hole_chart(4.0, 951)
    out["moss"] = lambda: moss_chart(3.4, 977)
    for name, density in (("keyplate", 2.3), ("lock", 2.3), ("strike", 2.8), ("bolt", 2.6), ("keeper", 2.6), ("hook", 2.8)):
        out[name] = lambda name=name, density=density: plate_chart(name, density)
    out["lock_side"] = lambda: side_chart(2.0)
    out["knob_front"] = lambda: knob_front(3.2)
    out["knob_side"] = lambda: knob_side(2.2)
    out["rod"] = lambda: bar_chart("rod", 30.0, 104.0, 2.6, 1601, 0.46, 0.45)
    out["arm"] = lambda: bar_chart("arm", 26.0, 120.0, 2.6, 1651, 0.30, 0.25)
    return out


# ---------------------------------------------------------------- the sheet

def pack(charts, size, pad=3):
    """Finds every chart a place, tallest first, each as low as it goes. Fails loudly when they do not fit."""
    top = np.zeros(size, int)             # how far down each column is taken
    for c in sorted(charts, key=lambda c: (-c.ny, -c.nx)):
        w, h = c.nx + 2 * pad, c.ny + 2 * pad
        spots = np.lib.stride_tricks.sliding_window_view(top, w).max(1)
        x = int(np.argmin(spots * 10000 + np.arange(len(spots))))
        y = int(spots[x])
        assert y + h <= size, "the sheet is full at %s (%d by %d, %d down)" % (c.name, w, h, y)
        c.at = (x + pad, y + pad)
        top[x:x + w] = y + h
    return int(top.max())


def paint_sheet(charts, size, pad=3):
    """Every chart in its place with its border drawn outwards, so no seam shows from afar."""
    albedo = np.full((size, size, 4), 0.05, np.float32)
    normal = np.zeros((size, size, 3), np.float32)
    normal[..., 2] = 1.0
    orm = np.full((size, size, 3), 0.9, np.float32)
    orm[..., 2] = 0.0
    for c in charts:
        ys = np.clip(np.arange(-pad, c.ny + pad), 0, c.ny - 1)
        xs = np.clip(np.arange(-pad, c.nx + pad), 0, c.nx - 1)
        i, j = c.at[1] - pad, c.at[0] - pad
        put = np.s_[i:i + len(ys), j:j + len(xs)]
        albedo[put] = np.concatenate([c.albedo, c.coat[..., None]], -1)[ys][:, xs]
        normal[put] = c.normal[ys][:, xs]
        orm[put] = c.orm[ys][:, xs]
    return albedo, normal, orm
