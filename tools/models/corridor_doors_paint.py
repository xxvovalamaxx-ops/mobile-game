"""One shared 2k set of old wood and old oil paint for every door and casing of the
corridor (assets/models/own/corridor/wood_*.png). Numpy only:

  python tools/models/corridor_doors_paint.py [--look FOLDER]

The picture is a plank 1.024 m long (across the image, 0.5 mm a pixel, the way the
grain runs) and 0.512 m wide (down the image, 0.25 mm a pixel), and it tiles.

  wood_albedo.png  rgb: grey weathered wood. a: how well the paint holds here, spread
                   evenly from 0 to 1, so "bare where a < wear" loses that share of the
                   paint. It lets go in slivers between the cracks that follow the grain.
  wood_normal.png  rg: relief of the bare wood (growth rings, fibres, checks, knots)
  wood_coat.png    rg: relief of the paint (brush marks, cracks, cupped flakes). b: its cracks
"""
import os
import sys
import zlib
import struct

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "corridor")
N = 2048
LONG, WIDE = 1024.0, 512.0          # millimetres
DU, DV = LONG / N, WIDE / N
F4 = np.float32

U = (np.arange(N, dtype=F4) * DU)[None, :]
V = (np.arange(N, dtype=F4) * DV)[:, None]
_FU = np.fft.rfftfreq(N, DU).astype(F4)[None, :]
_FV = np.fft.fftfreq(N, DV).astype(F4)[:, None]


def noise(su, sv, seed):
    """Smooth random relief that tiles: features about `su` mm along the grain and `sv` across it."""
    white = np.random.default_rng(seed).standard_normal((N, N), dtype=F4)
    spec = np.fft.rfft2(white) * np.exp(-2 * np.pi ** 2 * ((_FU * su) ** 2 + (_FV * sv) ** 2))
    out = np.fft.irfft2(spec, s=(N, N)).astype(F4)
    return (out - out.mean()) / out.std()


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lines(rng, mean, spread, total):
    """Positions of lines that cross a strip `total` wide, about `mean` apart, and tile."""
    gaps = mean * np.exp(rng.normal(0, spread, int(total / mean * 1.1)))
    gaps *= total / gaps.sum()
    return np.concatenate([[0.0], np.cumsum(gaps)]).astype(np.float64)


def slope(h, axis, d):
    return (np.roll(h, -1, axis) - np.roll(h, 1, axis)) / (2 * d)


def png(path, img):
    img = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, c = img.shape
    raw = np.concatenate([np.full((h, 1), 2, np.uint8), np.diff(img.reshape(h, -1).astype(np.int16), axis=0, prepend=0).astype(np.uint8)], 1).tobytes()

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 8)) + chunk(b"IEND", b""))


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def normal(h):
    """Relief in millimetres -> tangent-space normal, green up the image."""
    nx, ny = -slope(h, 1, DU), slope(h, 0, DV)
    k = 1 / np.sqrt(nx * nx + ny * ny + 1)
    return np.stack([nx * k, ny * k, k], -1) * 0.5 + 0.5


def main():
    rng = np.random.default_rng(1974)

    # ------------------------------------------------------------ the tree
    # `y` is which growth ring we are in: across the plank, bent along it, and parting round the knots.
    bend = 15 * noise(230, 60, 1) + 6 * noise(130, 24, 2) + 1.0 * noise(50, 6, 3)
    y = V + bend
    knot = np.zeros((N, N), F4)
    knot_ring = np.zeros((N, N), F4)
    for _ in range(3):
        ku, kv, r = rng.uniform(0, LONG), rng.uniform(0, WIDE), rng.uniform(5, 12)
        du = (U - ku + LONG / 2) % LONG - LONG / 2
        dv = (V - kv + WIDE / 2) % WIDE - WIDE / 2
        d2 = (du / 1.9) ** 2 + dv ** 2
        # Rings flow round a knot as water does round a post.
        y -= dv * np.minimum((r * 1.25) ** 2 / np.maximum(d2, r * r), 1.0)
        inside = step(r * 1.25, r * 0.9, np.sqrt(d2))
        knot = np.maximum(knot, inside)
        knot_ring = np.where(inside > 0, np.sqrt(d2), knot_ring)
    ring_at = lines(rng, 4.2, 0.33, WIDE)
    yw = np.mod(y, WIDE).astype(np.float64)
    ring = np.clip(np.searchsorted(ring_at, yw, "right") - 1, 0, len(ring_at) - 2)
    width = (ring_at[1:] - ring_at[:-1])[ring].astype(F4)
    f = ((yw - ring_at[ring]) / width).astype(F4)
    steep = np.clip(np.abs(slope(np.unwrap(y, axis=0), 0, DV)), 0.12, 4)       # how tightly the rings are cut here
    late = f ** 3 * step(1.0, 0.9, f)                     # the hard dark edge of each year
    late = late * (1 - knot) + knot * (0.5 + 0.5 * np.sin(knot_ring * 3.1))
    fibre = 0.5 * noise(38, 0.45, 5) + 0.35 * noise(9, 0.3, 6) + 0.3 * noise(3, 0.16, 7)
    # Checks: it dried, and split along the rings. Some run for half a metre.
    hashes = rng.random((len(ring_at), 1)).astype(F4)[ring][..., 0]
    away = np.minimum(f, 1 - f) * width / steep
    open_ = step(1.15, 2.1, noise(130, 7, 8) + (hashes - 0.5) * 3.4)
    check = np.exp(-(away / (0.22 + 0.55 * open_ * hashes)) ** 2) * open_
    check = np.maximum(check, knot * step(0.7, 1.4, noise(12, 0.6, 9)))
    relief = 0.34 * late + 0.15 * fibre + 0.1 * noise(70, 9, 10) + 0.13 * np.abs(noise(16, 1.1, 38)) - 1.1 * check - 0.25 * knot * (1 - late)

    # ------------------------------------------------------------ its colour (linear)
    silver = np.array([0.212, 0.198, 0.164], F4)
    brown = np.array([0.128, 0.108, 0.079], F4)
    tan = np.array([0.188, 0.15, 0.104], F4)
    fade = noise(200, 50, 11)
    k = np.clip(0.18 + 0.62 * late + 0.13 * noise(90, 12, 12) + 0.35 * knot, 0, 1)[..., None]
    col = silver * (1 - k) + brown * k
    fresh = (0.45 * step(0.7, 1.9, fade + 0.5 * noise(45, 8, 13)))[..., None]     # lost its paint last, still warm
    col = col * (1 - fresh) + tan * (0.45 + 0.75 * (1 - k)) * fresh
    col *= (1 + 0.24 * fibre + 0.17 * noise(20, 2.2, 14))[..., None]
    col *= (1 - 0.8 * check)[..., None]
    stain = step(0.9, 2.2, noise(90, 26, 15))[..., None]
    col *= 1 - stain * np.array([0.22, 0.24, 0.28], F4)

    # ------------------------------------------------------------ the paint
    # Cracks follow the grain; short jagged ones join them. Between them sit the slivers.
    py = V + bend * 0.92 + 0.8 * noise(26, 2.2, 20) + 0.4 * noise(6, 1.1, 21) + 0.13 * noise(1.6, 0.6, 33)
    cuts = lines(rng, 9.5, 0.8, WIDE)
    pw = np.mod(py, WIDE).astype(np.float64)
    strip = np.clip(np.searchsorted(cuts, pw, "right") - 1, 0, len(cuts) - 2)
    wide = (cuts[1:] - cuts[:-1])
    across = np.minimum(pw - cuts[strip], cuts[strip + 1] - pw).astype(F4)
    jag = np.mod(U + 0.7 * noise(1.3, 0.7, 22) + 1.5 * noise(3.2, 1.6, 32) + 4.5 * noise(9, 3, 23), LONG).astype(np.float64)
    ends, owner = [], []
    for s, w in enumerate(wide):
        at = lines(rng, 66 * (w / 8) ** 0.5, 0.75, LONG)
        ends.append(s * (LONG + 1) + at)
    ends = np.concatenate(ends)
    key = strip * (LONG + 1) + jag
    cell = np.clip(np.searchsorted(ends, key, "right") - 1, 0, len(ends) - 2)
    along = np.minimum(key - ends[cell], np.maximum(ends[cell + 1] - key, 0)).astype(F4)
    luck = rng.standard_normal(len(ends)).astype(F4)[cell]
    luck += 0.8 * rng.standard_normal(len(wide)).astype(F4)[strip]
    grain = np.convolve(rng.standard_normal(len(ring_at) + 8), np.ones(5) / 5 ** 0.5, "same").astype(F4)[ring]
    hold = 1.3 * noise(50, 12, 24) + 0.75 * noise(130, 30, 39) + 0.4 * noise(17, 5, 25) + 0.16 * noise(6, 3.0, 36) + 0.2 * luck + 0.12 * grain + 0.12 * noise(5, 0.8, 26) + 0.05 * noise(1.4, 0.4, 34)
    hold -= 0.3 * np.exp(-across / 0.6) + 0.25 * np.exp(-along / 1.6)       # edges go first
    hold -= 0.1 * check + 0.6 * knot
    order = np.argsort(hold, axis=None)
    rank = np.empty(N * N, F4)
    rank[order] = np.linspace(0, 1, N * N, dtype=F4)
    rank = rank.reshape(N, N)

    crack = np.exp(-(across / 0.34) ** 2) * step(0.0, 1.0, noise(70, 6, 27)) + 0.7 * np.exp(-(along / 0.9) ** 2)
    crack = np.clip(crack, 0, 1)
    curl = np.exp(-across / 1.7) * step(-0.5, 1.5, luck)
    coat = 0.022 * noise(45, 0.7, 28) + 0.009 * noise(14, 1.7, 40) + 0.03 * noise(150, 2.5, 29) + 0.034 * noise(0.8, 0.55, 30) + 0.05 * np.maximum(noise(2.4, 1.8, 37) - 1.1, 0) + 0.06 * noise(30, 9, 31) + 0.05 * np.minimum(noise(1.7, 1.2, 35) + 1.3, 0)
    coat += 0.2 * curl - 0.42 * crack + 0.05 * late

    os.makedirs(OUT, exist_ok=True)
    png(os.path.join(OUT, "wood_albedo.png"), np.concatenate([srgb(col), rank[..., None]], -1))
    png(os.path.join(OUT, "wood_normal.png"), normal(relief))
    skin = normal(coat)
    skin[..., 2] = crack
    png(os.path.join(OUT, "wood_coat.png"), skin)
    if LOOK:
        # Raked by a torch from the top left, more paint gone in each band.
        w = np.linspace(0.05, 0.75, 6)[np.minimum((np.arange(N) * 6) // N, 5)][:, None]
        gone = step(-0.015, 0.015, w - rank)[..., None]
        base = col * gone + np.array([0.45, 0.445, 0.41], F4) * (1 - 0.5 * crack[..., None]) * (1 - gone)
        h = relief * gone[..., 0] + (coat + 0.8) * (1 - gone[..., 0])
        n = normal(h) * 2 - 1
        lit = np.clip(n @ np.array([-0.5, 0.6, 0.62], F4), 0, 1)[..., None]
        png(os.path.join(LOOK, "wood_look.png"), srgb(base * lit * 1.6)[:1400, :1400])


LOOK = sys.argv[sys.argv.index("--look") + 1] if "--look" in sys.argv else ""
if __name__ == "__main__":
    main()
