"""The shape of the torch's light at night: assets/textures/cookie/torch_cookie_night.png (the day keeps torch_cookie.png).

An old bulb in a dented reflector: a warm core a little off the middle and not quite round, a skirt that thins out to
nothing, faint blotches and scratches from the glass. No ring anywhere: every falloff is smooth, and the 8 bits are
dithered so that they cannot make rings of their own.

  python tools/gen_cookie.py
"""
import os, struct, zlib
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "textures", "cookie")
N = 512
rng = np.random.default_rng(7)


def blur(a, s):
    k = np.exp(-0.5 * (np.fft.fftfreq(N) * N * 2 * np.pi * s / N) ** 2)
    return np.real(np.fft.ifft2(np.fft.fft2(a) * k[:, None] * k[None, :]))


def noise(s):
    a = blur(rng.standard_normal((N, N)), s)
    return a / a.std()


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


y, x = np.mgrid[0:N, 0:N] / (N - 1) * 2 - 1
wob = noise(46) * 0.022
u, v = x - 0.030 + wob, y + 0.022 + noise(46) * 0.022
turn = 0.5
p, q = u * np.cos(turn) + v * np.sin(turn), -u * np.sin(turn) + v * np.cos(turn)
r = np.hypot(p / 1.07, q / 0.94)
core = np.exp(-(r / 0.20) ** 2)                        # the filament's image, spread by the glass
skirt = 0.44 * np.exp(-(r / 0.50) ** 2)                # what the reflector throws round it
stray = 0.11 * np.exp(-(r / 0.80) ** 2)
light = (core * 0.50 + skirt + stray) * (1.0 - smooth(0.55, 0.985, np.hypot(x, y)))
light *= 1.0 + 0.045 * noise(20) + 0.030 * noise(7) * smooth(0.05, 0.4, r)      # dents and dirt
for _ in range(9):                                     # scratches in the glass, out of focus
    a, off, c = rng.uniform(0, np.pi), rng.uniform(-0.45, 0.45), rng.uniform(-0.3, 0.3)
    line = np.exp(-((x * np.sin(a) - y * np.cos(a) - off) / 0.012) ** 2) * np.exp(-((x * np.cos(a) + y * np.sin(a) - c) / 0.22) ** 2)
    light *= 1.0 - 0.10 * blur(line, 2.5)
light = np.clip(light / np.percentile(light, 99.9), 0, 1)
tone = smooth(0.0, 0.75, light)[..., None]             # the skirt is browner than the core
rgb = light[..., None] * (np.array([1.0, 0.90, 0.77]) * (1 - tone) + np.array([1.0, 0.985, 0.95]) * tone)
srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.maximum(rgb, 1e-9) ** (1 / 2.4) - 0.055)
srgb[np.hypot(x, y) > 0.985] = 0
px = np.clip(srgb * 255 + np.where(srgb > 0, rng.uniform(0, 1, srgb.shape), 0), 0, 255).astype(np.uint8)
raw = b"".join(b"\0" + row.tobytes() for row in px)


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


with open(os.path.join(OUT, "torch_cookie_night.png"), "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
