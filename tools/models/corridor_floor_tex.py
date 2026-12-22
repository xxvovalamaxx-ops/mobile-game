"""Paint the corridor floor's own textures: the stone of its tiles and eight dead leaves.

    blender -b --factory-startup -P tools/models/corridor_floor_tex.py -- [stone] [bark] [leaves]

Writes assets/textures/corridor_floor/: stone_{diff,nor,hra} (1.2 m of floor, seamless; hra = height, roughness,
occlusion), root_{diff,nor} and leaves_{diff,nor} (4 x 2 cells, stalk at the bottom). Everything is worked out from noise and the
rules of how stone splits and leaves are veined; the finest colour of the stone is from our plaster scan (CC0).
"""
import math
import os
import struct
import sys
import zlib

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX = os.path.join(ROOT, "assets", "textures")
OUT = os.path.join(TEX, "corridor_floor")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
os.makedirs(OUT, exist_ok=True)


def png(name, a):
    """8-bit PNG from an array of 0..1, row 0 at the top."""
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    if a.ndim == 2:
        a = a[..., None]
    h, w, c = a.shape
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    out = b"\x89PNG\r\n\x1a\n"
    for tag, body in ((b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0)), (b"IDAT", zlib.compress(raw, 6)), (b"IEND", b"")):
        out += struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    with open(os.path.join(OUT, name + ".png"), "wb") as f:
        f.write(out)
    print("wrote", name, a.shape)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def linear(x):
    return np.where(x < 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))


def scan(name, n):
    img = bpy.data.images.load(os.path.join(TEX, name, name + "_diff.jpg"))
    img.scale(n, n)
    a = np.empty(n * n * 4, np.float32)
    img.pixels.foreach_get(a)
    return linear(a.reshape(n, n, 4)[::-1, :, :3])


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ring(n):
    f = np.fft.fftfreq(n) * n
    return np.sqrt(f[:, None] ** 2 + f[None, :] ** 2)


def noise(n, beta, lo, hi, seed, stretch=1.0):
    """Seamless noise of spread 1: power falls as frequency^-beta between lo and hi waves per tile."""
    fy = np.fft.fftfreq(n)[:, None] * n
    fx = np.fft.fftfreq(n)[None, :] * n
    f = np.sqrt((fy * stretch) ** 2 + (fx / stretch) ** 2)
    gain = np.where((f >= lo) & (f <= hi), np.power(np.maximum(f, 1e-3), -beta), 0)
    white = np.random.default_rng(seed).standard_normal((n, n))
    a = np.fft.ifft2(np.fft.fft2(white) * gain).real
    return (a / a.std()).astype(np.float32)


def blur(a, px):
    n = a.shape[0]
    g = np.exp(-2 * (math.pi * px * ring(n) / n) ** 2)
    if a.ndim == 3:
        return np.stack([blur(a[..., i], px) for i in range(a.shape[2])], -1)
    return np.fft.ifft2(np.fft.fft2(a) * g).real.astype(np.float32)


def normal(h, strength):
    """Tangent-space normal map (green up) of a seamless height map in pixels."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * 0.5 * strength
    l = 1 / np.sqrt(dx * dx + dy * dy + 1)
    return np.stack([-dx * l, -dy * l, l], -1) * 0.5 + 0.5


# ---------------------------------------------------------------- stone

def stone():
    n = 2048
    mm = 1200.0 / n
    # Split along its bed: broad low terraces whose edges are ragged, worn smooth where feet went.
    lay = noise(n, 1.75, 2, 420, 11) * 1.5 + noise(n, 1.2, 40, 700, 12) * 0.1
    leaf = np.floor(lay * 1.6) + step(0.8, 1.0, lay * 1.6 - np.floor(lay * 1.6))
    fine = np.floor(lay * 5.3) + step(0.7, 1.0, lay * 5.3 - np.floor(lay * 5.3))
    worn = step(-0.5, 1.1, noise(n, 1.8, 2, 40, 13))
    h = leaf * 0.34 * (1 - 0.75 * worn) + fine * 0.07 * (1 - 0.6 * worn) + lay * 0.10
    h += noise(n, 1.5, 6, 90, 14, 1.5) * 0.10 + noise(n, 0.6, 120, 1000, 15) * 0.030 * (1.3 - worn)
    # Pits where a grain fell out.
    rnd = np.random.default_rng(5)
    pits = np.zeros((n, n), np.float32)
    where = noise(n, 1.8, 2, 30, 16)
    for _ in range(9000):
        x, y = rnd.integers(0, n, 2)
        if where[y, x] + rnd.random() * 1.4 < 0.75:
            continue
        r = 0.7 + 3.4 * rnd.random() ** 4
        k = int(r * 2.2) + 1
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        q = xx * math.cos(x) + yy * math.sin(x)
        dent = np.exp(-((xx ** 2 + yy ** 2 + 1.2 * q * q) / (r * r)) ** 1.5) * (0.12 + 0.07 * r)
        iy, ix = np.ix_((y + yy[:, 0]) % n, (x + xx[0]) % n)
        pits[iy, ix] = np.maximum(pits[iy, ix], dent)
    # Hairlines: the zero line of a noise, only where another says so.
    hair = np.zeros((n, n), np.float32)
    for s, keep in ((22, 1.0),):
        g = noise(n, 2.0, 2, 260, s)
        slope = np.hypot(np.roll(g, -1, 1) - g, np.roll(g, -1, 0) - g) + 1e-4
        hair = np.maximum(hair, np.exp(-(g / slope / 1.1) ** 2) * step(keep, keep + 0.3, noise(n, 2.0, 2, 24, s + 50)))
    h -= pits + hair * 0.45
    h -= blur(h, 260)

    cav = h - blur(h, 9)
    broad = h - blur(h, 45)
    ao = np.clip(1 + np.minimum(cav, 0) * 1.7 + np.minimum(broad, 0) * 0.45, 0.15, 1)

    a, b, c = noise(n, 1.7, 1, 80, 31), noise(n, 1.3, 5, 400, 32), noise(n, 1.9, 2, 200, 33)
    base = np.array([0.275, 0.258, 0.212])
    warm = np.array([0.255, 0.222, 0.166])
    cool = np.array([0.212, 0.210, 0.182])
    k = step(-1.3, 1.3, a + 0.35 * b)[..., None]
    col = cool * (1 - k) + base * k
    k = (step(0.2, 1.5, c + 0.3 * b) * 0.8)[..., None]
    col = col * (1 - k) + warm * k
    raw = scan("grey_plaster_02", n)
    detail = np.clip(raw / np.maximum(blur(raw, 60), 0.02), 0.45, 1.7)
    col = col * (0.35 + 0.65 * detail) * (1 + 0.05 * b[..., None])
    # Fifty years of leaf tea soaked in, and lime that came out where it dried.
    tea = step(0.75, 1.25, noise(n, 1.7, 2, 300, 35) + 0.25 * a)[..., None]
    col *= 1 - tea * np.array([0.40, 0.46, 0.55])
    tide = np.exp(-((noise(n, 1.7, 2, 300, 35) + 0.25 * a - 0.72) / 0.07) ** 2)[..., None]
    col *= 1 - 0.22 * tide
    lime = (step(0.9, 2.2, noise(n, 1.5, 3, 500, 36)) * 0.45)[..., None]
    col = col * (1 - lime) + np.array([0.36, 0.35, 0.31]) * lime
    # Dirt lies in the low places, feet keep the high ones pale.
    col *= (0.42 + 0.58 * np.clip(ao, 0, 1) ** 1.3)[..., None]
    col *= (1 + np.clip(cav, 0, 0.35) * 0.75)[..., None]
    print("stone albedo", col.mean((0, 1)), "height", h.min(), h.max(), h.std())

    rough = 0.72 + 0.10 * (1 - worn) - 0.14 * worn + 0.04 * b - 0.10 * tea[..., 0] + 0.1 * lime[..., 0]
    png("stone_diff", srgb(col))
    png("stone_nor", normal(h / mm, 1.35))
    hra = np.stack([np.clip((h - blur(h, 70)) / 2.4 + 0.5, 0, 1), np.clip(rough, 0.3, 1), ao], -1)
    png("stone_hra", hra.reshape(n // 2, 2, n // 2, 2, 3).mean((1, 3)))


# ---------------------------------------------------------------- roots

def bark():
    """The skin of an old root: long strands that part and close again, grey ridges over dark furrows. Grain runs down."""
    n = 1024
    strand = noise(n, 1.35, 3, 300, 71, 4.2) + 0.22 * noise(n, 1.0, 20, 400, 72, 3.0)
    ridge = 1 - np.abs(np.clip(strand, -2, 2)) ** 0.8                     # sharp furrows where the strands meet
    second = 1 - np.abs(np.clip(noise(n, 1.2, 12, 420, 73, 5.0), -2, 2)) ** 0.8
    h = ridge * -1.0 + second * -0.35 + noise(n, 1.0, 40, 500, 74, 1.6) * 0.09
    cracks = np.exp(-(noise(n, 1.4, 6, 120, 75, 0.7) / 0.07) ** 2) * step(0.5, 1.4, noise(n, 1.8, 2, 20, 76))
    h -= cracks * 0.5
    h -= blur(h, 90)
    low = np.clip(h - blur(h, 14), -1, 1)
    dark, wood_, pale = np.array([0.045, 0.030, 0.019]), np.array([0.190, 0.130, 0.080]), np.array([0.330, 0.262, 0.185])
    k = step(-0.55, 0.12, low)[..., None]
    col = dark * (1 - k) + wood_ * k
    k = (step(0.05, 0.60, low) * (0.55 + 0.45 * step(-1, 1, noise(n, 1.8, 1, 20, 77))))[..., None]
    col = col * (1 - k) + pale * k
    col *= (1 + 0.10 * noise(n, 0.8, 30, 500, 78, 2.0))[..., None]
    print("bark albedo", col.mean((0, 1)))
    # Two turns of the texture side by side would show; it is squeezed to half the width instead.
    half = lambda a: a.reshape(n, n // 2, 2, 3).mean(2)
    png("root_diff", srgb(half(col)))
    png("root_nor", half(normal(h.astype(np.float32), 2.2)))


# ---------------------------------------------------------------- leaves

COPPER, TAN, ROT, OCHRE, GREY, RUST = (np.array(c) for c in
    ((0.200, 0.088, 0.030), (0.265, 0.165, 0.078), (0.050, 0.032, 0.018), (0.300, 0.180, 0.045), (0.180, 0.142, 0.098), (0.135, 0.048, 0.022)))
# kind, half width, colours (main, blotch, vein), pairs of veins, holes, bites
LEAVES = [("beech", 0.54, COPPER, TAN, 8, 1, 1), ("beech", 0.60, ROT * 1.5, COPPER * 0.6, 7, 9, 4), ("birch", 0.74, OCHRE * 0.72, COPPER * 0.8, 6, 1, 0),
    ("linden", 0.86, GREY, ROT * 1.6, 6, 3, 2), ("oak", 0.66, TAN * 0.75, COPPER * 0.7, 5, 2, 1), ("elm", 0.64, TAN * 0.85, OCHRE * 0.7, 10, 2, 2),
    ("willow", 0.30, GREY * 1.15, TAN * 0.7, 14, 0, 1), ("maple", 0.98, RUST * 1.15, COPPER * 0.7, 5, 1, 1)]


def leaf(i, n):
    kind, wide, main, blotch, pairs, holes, bites = LEAVES[i]
    rnd = np.random.default_rng(100 + i)
    nz = lambda beta, lo, hi, s: noise(n, beta, lo, hi, 1000 + i * 40 + s)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    t = 1 - (y + 0.5) / n
    u = ((x + 0.5) / n - 0.5) * 2
    u = u - 0.05 * np.sin(t * 3.1 + i) * t + 0.012 * nz(2.0, 2, 12, 1)
    foot = 0.13
    s = (t - foot) / (0.975 - foot)
    side = np.where(u > 0, 1.0, -1.0)
    ax = np.abs(u) * (1 + 0.07 * side * (1 if i % 2 else -1))
    k = np.clip(s, 1e-4, 1 - 1e-4)
    if kind == "beech":
        w = np.sin(math.pi * k ** 0.92) ** 0.85 * (1 + 0.035 * np.sin(k * pairs * 6.283 + side))
    elif kind == "birch":
        w = np.minimum((k / 0.27) ** 0.55, 1) * np.minimum(((1 - k) / 0.73), 1) ** 0.85 * 1.05
        w *= 1 - 0.13 * np.abs(((k * 9) % 1) - 0.25) - 0.07 * ((k * 31) % 1)
    elif kind == "linden":
        w = np.where(k < 0.2, np.sqrt(np.clip(1 - ((0.2 - k) / 0.21) ** 2, 0, 1)), (1 - ((np.clip(k, 0.2, 1) - 0.2) / 0.8) ** 1.7) ** 0.95)
        w *= 1 - 0.05 * ((k * 26) % 1)
    elif kind == "oak":
        w = np.sin(math.pi * k ** 1.25) ** 0.7 * (1 + 0.30 * np.sin(k * 5.2 * 6.283 + 0.9 * side - 1.2)) * 0.82
    elif kind == "elm":
        w = np.sin(math.pi * k ** 0.85) ** 0.9 * (1 - 0.09 * ((k * pairs * 1.5) % 1) - 0.05 * ((k * 47) % 1))
    elif kind == "willow":
        w = np.sin(math.pi * k ** 0.8) ** 0.8
    else:
        # Five lobes round the end of the stalk.
        ang = np.degrees(np.arctan2(np.abs(u), s - 0.12))
        r = np.hypot(u, (s - 0.12))
        reach = np.zeros_like(r)
        for at, far, slim in ((0, 0.86, 24), (52, 0.88, 22), (112, 0.52, 20)):
            d = np.abs(ang - at)
            reach = np.maximum(reach, far * np.clip(1 - (d / (slim * 1.9)) ** 1.15, 0, 1) ** 0.75 * (1 - 0.12 * np.abs(np.sin(d * 0.33))))
        reach = np.maximum(reach, 0.24)
    if kind == "maple":
        gap = (reach - r) * n * 0.5
    else:
        gap = (w * wide - ax) * n * 0.5 + nz(1.2, 6, 80, 2) * 1.6
        gap = np.where((s > 0) & (s < 1), gap, -9)
    # Something ate here.
    for _ in range(bites + holes):
        hole = _ >= bites
        q = rnd.uniform(0.2, 0.85)
        near = rnd.choice([-1, 1]) * wide * (rnd.uniform(0.15, 0.6) if hole else rnd.uniform(0.75, 1.0)) * math.sin(math.pi * q)
        r0 = rnd.uniform(5, 17) if hole else rnd.uniform(16, 40)
        d = np.hypot((u - near) * n * 0.5, (s - q) * n * 0.85) + nz(1.4, 4, 60, 3) * r0 * 0.22 - r0 * n / 512
        gap = np.minimum(gap, d)
    # Veins: a midrib, pairs that swing up to the margin, and the net between them.
    if kind == "maple":
        rib = np.full_like(u, 9.0)
        for at in (0, 52, 112):
            a = math.radians(at)
            along = np.abs(u) * math.sin(a) + (s - 0.12) * math.cos(a)
            off = np.abs(np.abs(u) * math.cos(a) - (s - 0.12) * math.sin(a))
            rib = np.minimum(rib, np.where(along > 0, off / (0.013 * (1.15 - np.clip(along, 0, 1))), 9))
        q = r * 9 + np.abs(((ang + 26) % 52) - 26) * 0.09
    else:
        rib = np.abs(u) / (0.020 * (1.2 - k))
        q = (s - 0.42 * ax / max(wide, 0.35) * (0.62 if kind != "willow" else 0.3) - 0.10 * (ax / wide) ** 2) * (pairs + 0.8) + 0.28 * side
    q = q + 0.05 * nz(1.6, 3, 40, 4)
    f = np.abs(q - np.round(q))
    sec = np.exp(-(f / 0.045) ** 2) * step(-0.1, 0.05, s)
    net = np.exp(-(np.abs(nz(0.9, 14, 60, 5)) / 0.16) ** 2)
    ribs = np.exp(-rib ** 2)
    line = np.maximum(ribs, np.maximum(sec * 0.75, net * 0.22))
    stalk = np.abs(u) < 0.022 - 0.010 * (t / foot)
    alpha = np.clip(np.maximum(gap / 1.6 + 0.5, np.where(stalk & (t < foot + 0.05) & (t > 0.004), 1.0, 0.0)), 0, 1)

    m1, m2, m3 = nz(1.7, 1, 40, 6), nz(1.2, 4, 160, 7), nz(0.7, 40, 256, 8)
    col = np.broadcast_to(main, (n, n, 3)).copy()
    k1 = step(0.2, 1.1, m1 + 0.4 * m2)[..., None]
    col = col * (1 - k1) + blotch * k1
    rim = np.exp(-np.clip(gap, 0, 999) / (22 * n / 512))[..., None]
    col = col * (1 - 0.55 * rim * step(-0.8, 0.8, m2)[..., None])
    col *= (1 + 0.10 * m2 + 0.07 * m3)[..., None]
    for _ in range(26):
        q0, near = rnd.uniform(0.1, 0.95), rnd.uniform(-wide, wide)
        r0 = rnd.uniform(1.5, 8) * n / 512
        d = np.hypot((u - near) * n * 0.5, (s - q0) * n * 0.85) + m2 * r0 * 0.2
        col *= (1 - 0.6 * step(r0 + 1.5, r0 - 1.5, d) * rnd.uniform(0.3, 1.0))[..., None]
    pale = main * 1.25 + 0.03
    k2 = (np.clip(ribs * 0.8 + sec * 0.35, 0, 1))[..., None]
    col = col * (1 - k2) + pale * k2
    col = np.where((t < foot)[..., None] & stalk[..., None], main * 0.7 + 0.01, col)
    # The blade is blown up between its veins and puckered.
    h = (np.minimum(f, 0.5) * 2) ** 0.7 * 3.2 + nz(1.6, 3, 50, 9) * 1.5 + nz(0.8, 20, 120, 10) * 0.22 - net * 0.35 + ribs * 1.6 - sec * 0.5
    nor = normal(h.astype(np.float32), 0.42 * 512 / n)
    # Colour runs on past the edge so far copies do not turn black there.
    return np.concatenate([srgb(col), alpha[..., None]], -1), nor


def leaves():
    n = 512
    d = np.zeros((2 * n, 4 * n, 4))
    m = np.zeros((2 * n, 4 * n, 3))
    for i in range(8):
        r, c = divmod(i, 4)
        d[r * n:(r + 1) * n, c * n:(c + 1) * n], m[r * n:(r + 1) * n, c * n:(c + 1) * n] = leaf(i, n)
        a = d[r * n:(r + 1) * n, c * n:(c + 1) * n]
        on = a[..., 3] > 0.5
        print(LEAVES[i][0], "albedo", linear(a[..., :3])[on].mean(0).round(3))
    png("leaves_diff", d)
    png("leaves_nor", m.reshape(n, 2, 2 * n, 2, 3).mean((1, 3)))


if not ARGS or "stone" in ARGS:
    stone()
if not ARGS or "bark" in ARGS:
    bark()
if not ARGS or "leaves" in ARGS:
    leaves()
