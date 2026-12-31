"""Paint the skin of the roots that came up through the corridor's floor.

    blender -b --factory-startup -P tools/models/roots_bark.py            (or any python with numpy)

Writes assets/textures/roots/bark_diff.png (rgb = colour, a = how deep in a split) and bark_nor.png (rg = slope,
b = roughness), 0.20 m round the root by 0.40 m along it, seamless, 0.2 mm a dot. Grain runs down the picture.

Worked out the way it grows, no scan: fibres flow along the root and part round old knots; the bark over them has
split into long braided strands as the root thickened; the strands have cracked across, and in patches they have
come away and left the bare wood with its own finer grain. Then dirt in whatever lies deep, and grey on what stands proud.
"""
import os
import struct
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "textures", "roots")
os.makedirs(OUT, exist_ok=True)

W, H = 1024, 2048                # dots round, dots along
MM = 200.0 / W                   # one dot in millimetres (the same both ways)
U, V = np.meshgrid(np.arange(W, dtype=np.float32) * MM, np.arange(H, dtype=np.float32) * MM)      # millimetres
LU, LV = W * MM, H * MM


def png(name, a):
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, c = a.shape
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    out = b"\x89PNG\r\n\x1a\n"
    for tag, body in ((b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)), (b"IDAT", zlib.compress(raw, 6)), (b"IEND", b"")):
        out += struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    with open(os.path.join(OUT, name + ".png"), "wb") as f:
        f.write(out)
    print("wrote", name, a.shape)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


FU = np.fft.rfftfreq(W)[None, :] / MM        # waves per millimetre
FV = np.fft.fftfreq(H)[:, None] / MM


def noise(seed, round_, along, beta=1.2, finest=12.0):
    """Seamless noise of spread 1. `round_`, `along`: its largest shapes in mm; `finest`: how many times smaller the smallest are."""
    f = np.sqrt((FU * round_) ** 2 + (FV * along) ** 2)
    gain = np.where((f > 0.35) & (f < finest), np.power(np.maximum(f, 0.7), -beta), 0) * np.exp(-(f / finest) ** 2)
    white = np.random.default_rng(seed).standard_normal((H, W))
    a = np.fft.irfft2(np.fft.rfft2(white) * gain, (H, W))
    return ((a - a.mean()) / a.std()).astype(np.float32)


def blur(a, mm):
    g = np.exp(-2 * (np.pi * mm) ** 2 * (FU ** 2 + FV ** 2))
    return np.fft.irfft2(np.fft.rfft2(a) * g, (H, W)).astype(np.float32)


def look(a, u, v):
    """Read a seamless picture at (u, v) millimetres."""
    x, y = u / MM, v / MM
    ix, iy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    fx, fy = (x - ix).astype(np.float32), (y - iy).astype(np.float32)
    x0, x1, y0, y1 = ix % W, (ix + 1) % W, iy % H, (iy + 1) % H
    return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy


def cells(u, v, wide, long, seed):
    """Long cells side by side: distance to the nearest border (0 there, about 1 in the middle) and a number for each cell."""
    nu, nv = int(round(LU / wide)), int(round(LV / long))
    r = np.random.default_rng(seed)
    ju, jv, tag = r.uniform(0.08, 0.92, (nv, nu)), r.uniform(0, 1, (nv, nu)), r.uniform(0, 1, (nv, nu)).astype(np.float32)
    # Neighbours are pushed along by half a length, like bricks, so that the splits braid instead of lining up.
    jv = jv * 0.8 + (np.arange(nu)[None, :] % 2) * 0.5
    x, y = u / LU * nu, v / LV * nv
    cx, cy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    best = np.full(u.shape, 9.0, np.float32)
    second = best.copy()
    who = np.zeros(u.shape, np.float32)
    for dy in (-2, -1, 0, 1):
        for dx in (-1, 0, 1):
            i, k = (cy + dy) % nv, (cx + dx) % nu
            d = np.hypot(x - (cx + dx + ju[i, k]), y - (cy + dy + jv[i, k])).astype(np.float32)
            near = d < best
            second = np.where(near, best, np.minimum(second, d))
            who = np.where(near, tag[i, k], who)
            best = np.minimum(best, d)
    return second - best, who


# ---------------------------------------------------------------- how the fibres run

rnd = np.random.default_rng(58)
su = 3.2 * noise(1, 60, 190, 1.7, 5) + 0.6 * noise(2, 15, 70, 1.5, 5)          # sideways, in mm
sv = 2.0 * noise(3, 40, 60, 1.5, 6)
knot = np.zeros((H, W), np.float32)
eye = np.zeros((H, W), np.float32)
for ku, kv, size in ((46, 88, 6.0), (150, 214, 8.5), (96, 335, 4.5)):
    x = (U - ku + LU / 2) % LU - LU / 2
    y = ((V - kv + LV / 2) % LV - LV / 2) / 1.9
    q = np.maximum(x * x + y * y, 1e-3)
    d = np.sqrt(q) / size
    su -= x * np.minimum(1.0 / (d * d), 1.0) * np.exp(-np.maximum(d - 2.2, 0)) * 0.85
    knot = np.maximum(knot, np.exp(-((d - 1.0) / 0.34) ** 2))
    eye = np.maximum(eye, 1 - step(0.55, 0.95, d))
G, A = U + su, V + sv                                                       # across the grain, along it

# ---------------------------------------------------------------- what has happened to them

wide = noise(10, 70, 160, 1.6, 5)                                             # where the bark is thick and old
edge, who = cells(G + 1.0 * noise(11, 8, 42, 1.3, 7), A, 12.5, 96, 21)
fine_edge, fine_who = cells(G + 0.45 * noise(12, 4, 24, 1.2, 7), A, 5.0, 60, 22)
fibre = look(noise(13, 3.4, 80, 0.95, 16), G, A)
hair = look(noise(14, 0.8, 22, 0.5, 5), G, A)
gap = 0.105 + 0.045 * wide + 0.05 * noise(15, 20, 50, 1.3, 6)              # some splits gape, some have closed
split = np.exp(-(edge / np.maximum(gap, 0.022)) ** 2) * step(-1.5, -0.1, wide + 0.6 * noise(16, 12, 40, 1.2, 6))
small = np.exp(-(fine_edge / 0.12) ** 2) * step(-0.4, 0.7, noise(17, 14, 45, 1.3, 6))
dome = np.minimum(edge * 1.5, 1.0) ** 0.55

# The strands crack across, short of the splits either side, now and then a whole piece lifts.
line = np.abs(((A + 3.0 * noise(18, 8, 14, 1.3, 8) + who * 37.0) % 23.0) - 11.5)
across = np.exp(-(line / 0.33) ** 2) * step(0.45, 0.75, (who * 7.3) % 1.0) * step(0.1, 0.35, edge) * step(-0.3, 0.5, noise(19, 10, 20, 1.2, 6))

# Where the bark has come away: long tongues that follow the grain.
lost = look(noise(24, 26, 130, 1.5, 9), G, A) * 0.8 + 0.5 * wide * -1 + 0.42 * look(noise(25, 4, 46, 1.0, 8), G, A) + 0.25 * (who - 0.5)
bare = step(0.62, 0.72, lost)
rim = np.exp(-((lost - 0.60) / 0.07) ** 2)

# ---------------------------------------------------------------- heights in millimetres

skin = 1.5 * dome - 2.1 * split - 0.60 * small - 0.8 * across + 0.15 * fibre + 0.07 * hair + 0.35 * (who - 0.5) + 0.26 * look(noise(26, 4.5, 30, 0.9, 10), G, A) + 0.12 * noise(32, 3, 5, 0.8, 8) + 0.25 * rim
# Bare wood: no strands, only fibres, and a few checks that opened as it dried.
check_edge, _ = cells(G + 0.4 * noise(27, 6, 12, 1.2, 8), A, 13, 95, 31)
check = np.exp(-(check_edge / 0.045) ** 2) * step(0.0, 0.8, noise(28, 16, 60, 1.3, 6))
wood = -0.55 + 0.13 * fibre + 0.09 * hair - 1.3 * check + 0.25 * noise(29, 30, 80, 1.5, 6)
h = skin * (1 - bare) + wood * bare
h = h * (1 - eye) + eye * (-0.9 + 0.3 * noise(30, 4, 4, 1.0, 8)) + 1.1 * knot
h = h.astype(np.float32)

# ---------------------------------------------------------------- colour (linear)

deep = np.clip((blur(h, 2.2) - h) / 1.5, 0, 1)                               # below what lies round it
proud = np.clip((h - blur(h, 1.4)) / 0.7, -1, 1)
tone = noise(40, 45, 110, 1.5, 6)
rust = noise(41, 25, 80, 1.4, 8)
c = lambda *v: np.array(v, np.float32)
lay = lambda col, on, k: col * (1 - k[..., None]) + on * k[..., None]
col = np.broadcast_to(c(0.150, 0.104, 0.064), (H, W, 3))
col = lay(col, c(0.205, 0.158, 0.108), step(-0.6, 0.9, tone + 0.5 * fibre))
col = lay(col, c(0.170, 0.098, 0.048), 0.55 * step(0.4, 1.7, rust))                       # reddish where the bark is young
col = lay(col, c(0.300, 0.255, 0.190), step(0.10, 0.62, proud + 0.10 * tone) * 0.80)         # weathered grey on the crests
col = lay(col, c(0.262, 0.193, 0.118) * 1.0, bare * 0.85)
col = lay(col, c(0.350, 0.283, 0.192), bare * step(0.0, 1.6, fibre + 0.4 * tone) * 0.6)
col = lay(col, c(0.085, 0.052, 0.028), rim * (1 - bare) * 0.6)                             # the inner edge of the bark
dirt = np.clip(np.maximum(step(0.10, 0.65, deep), split * 0.95 * (1 - bare)) + 0.8 * check * bare + 0.6 * across * (1 - bare), 0, 1)
col = lay(col, c(0.022, 0.014, 0.008), np.clip(dirt * 0.93 + eye * 0.5, 0, 0.96))
grain = 1 + 0.13 * hair * (0.6 + 0.6 * bare) + 0.09 * fibre + 0.10 * noise(42, 1.2, 2.0, 0.4, 4) + 0.10 * noise(43, 8, 14, 1.0, 10)
col = col * np.clip(grain, 0.45, 1.6)[..., None]
rough = np.clip(0.80 + 0.10 * dirt - 0.10 * bare + 0.04 * hair, 0, 1)

slope = lambda a, axis: (np.roll(a, -1, axis) - np.roll(a, 1, axis)) / (2 * MM)
nx, ny = -slope(h, 1), slope(h, 0)                                           # +y of the picture is up
nl = np.sqrt(nx * nx + ny * ny + 1)
png("bark_diff", np.concatenate([srgb(col), np.clip(dirt * 0.85 + deep * 0.5, 0, 1)[..., None]], -1))
png("bark_nor", np.stack([nx / nl * 0.5 + 0.5, ny / nl * 0.5 + 0.5, rough], -1))
print("albedo", col.mean((0, 1)), "relief mm", float(np.quantile(h, 0.99) - np.quantile(h, 0.01)), "bare %.2f" % bare.mean())

if os.environ.get("LOOK"):
    # The same skin under a lamp from the upper left, for the eye.
    light = np.clip((nx * -0.62 + ny * 0.42 + 0.66) / nl, 0, None)
    shade = np.clip(1 - 0.8 * deep, 0, 1)
    pic = srgb(col * (light * 2.6 * shade + 0.12)[..., None])
    OUT = os.environ["LOOK"]
    png("bark_look", pic)
