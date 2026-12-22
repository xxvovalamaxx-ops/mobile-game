"""One shared 2k set of old wood and old oil paint for every door and casing
(assets/models/own/corridor/wood_*.png), cut from two scans of real boards. Needs numpy and ffmpeg.

  python tools/models/corridor_doors_paint.py --scans FOLDER [--look FOLDER]

The scans are Poly Haven's (CC0): "blue_painted_planks", a wall whose paint hangs off in long flakes, and
"rough_wood", one old split plank. What is missing from FOLDER is fetched there first (about 33 MB at 4k); the
scans themselves do not ship.

The picture is a board 1.024 m long (across the image, 0.5 mm a pixel, the way the grain runs) and 0.512 m wide
(down the image, 0.25 mm a pixel): four planks of the wall side by side, two that have kept their paint and two
that have not. It tiles.

  wood_albedo.png  rgb: bare wood. a: how well the paint holds here. Up to 0.30 the scan itself is bare, the
                   deepest inside first; from 0.42 it has paint, the loosest first. So "bare where a < wear"
                   gives a whole coat at 0, the very edges somebody scanned at 0.36, and bare wood at 1.
  wood_normal.png  rg: relief of the bare wood
  wood_coat.png    rg: relief of the paint, lifted edges and all. b: its light and dark, 0.5 on average
"""
import json
import os
import struct
import subprocess
import sys
import urllib.request
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "corridor")
N, SCAN = 2048, 4096
DU, DV = 0.5, 0.25                    # millimetres a pixel
F4 = np.float32
PLANKS = [2632, 1266, 3302, 1950]     # rows where the flat face of each chosen plank begins: worn, whole, worn, whole
SEAM = 28                             # rows over which one plank passes into the next
AGENT = {"User-Agent": "asset-fetch-script/1.0"}


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else ""


def scan(name, kind):
    """A 4k map as floats, fetched once."""
    path = os.path.join(arg("--scans"), "%s_%s_4k.jpg" % (name, {"Diffuse": "diff"}.get(kind, kind)))
    if not os.path.exists(path):
        ask = urllib.request.Request("https://api.polyhaven.com/files/" + name, headers=AGENT)
        url = json.load(urllib.request.urlopen(ask, timeout=60))[kind]["4k"]["jpg"]["url"]
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=300) as got, open(path, "wb") as f:
            f.write(got.read())
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdin=subprocess.DEVNULL, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(SCAN, SCAN, 3).astype(F4) / 255


def linear(x):
    return np.where(x < 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(F4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def blur(img, su, sv):
    """Smooth over `su` mm along the grain and `sv` mm across; wraps round."""
    fu, fv = np.fft.rfftfreq(N, DU)[None, :], np.fft.fftfreq(N, DV)[:, None]
    return np.fft.irfft2(np.fft.rfft2(img) * np.exp(-2 * np.pi ** 2 * ((fu * su) ** 2 + (fv * sv) ** 2)), s=(N, N)).astype(F4)


def noise(su, sv, seed):
    out = blur(np.random.default_rng(seed).standard_normal((N, N), dtype=F4), su, sv)
    return (out - out.mean()) / out.std()


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def boards(img):
    """The chosen planks laid side by side, 512 rows each, two scan pixels to one along the grain."""
    img = (img[:, 0::2] + img[:, 1::2]) / 2
    out = np.zeros((N,) + img.shape[1:], F4)
    fade = step(0, 1, (np.arange(SEAM, dtype=F4) + 0.5) / SEAM).reshape(SEAM, *([1] * (img.ndim - 1)))
    for k, row in enumerate(PLANKS):
        part = img[row:row + 512 + SEAM].copy()
        part[:SEAM] *= fade
        part[-SEAM:] *= 1 - fade
        for i, line in ((np.arange(512 + SEAM) + k * 512) % N, part), :
            out[i] += line
    return out


def planed(img):
    """The old plank turned so its grain runs along, twice, the second time the other way round."""
    img = np.swapaxes(img, 0, 1)
    img = img.reshape(N, 2, 1024, 4, -1).mean((1, 3))
    other = np.roll(img, 700, 0)[:, ::-1]
    u = np.arange(N) * DU
    k = (step(-22, 22, u - 512 + 9 * np.sin(np.arange(N)[:, None] * 0.011)) * step(-22, 22, 1002 - u + 7 * np.sin(np.arange(N)[:, None] * 0.017)))[..., None]
    return np.tile(img, (1, 2, 1)) * (1 - k) + np.tile(other, (1, 2, 1)) * k, k


def ranked(key, at, lo, hi, out):
    """Spread `key` evenly from lo to hi over the pixels `at`."""
    order = np.argsort(key[at])
    got = np.empty(len(order), F4)
    got[order] = np.linspace(lo, hi, len(order), dtype=F4)
    out[at] = got


def png(path, img):
    img = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, c = img.shape
    raw = np.concatenate([np.full((h, 1), 2, np.uint8), np.diff(img.reshape(h, -1).astype(np.int16), axis=0, prepend=0).astype(np.uint8)], 1).tobytes()

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 8)) + chunk(b"IEND", b""))


def packed(nx, ny):
    k = 1 / np.sqrt(nx * nx + ny * ny + 1)
    return np.stack([nx * k, ny * k, k], -1) * 0.5 + 0.5


def slopes(n):
    n = n * 2 - 1
    z = np.maximum(n[..., 2], 0.25)
    return n[..., 0] / z, n[..., 1] / z


def main():
    wall = scan("blue_painted_planks", "Diffuse")
    # Where is paint? It is blue; the wood is brown and its old primer green.
    grey = wall.mean(-1)
    blue = (wall[..., 2] - (wall[..., 0] + wall[..., 1]) / 2) / (grey + 0.03)
    paint = boards(step(0.02, 0.10, blue))
    seen = boards(linear(wall))
    wx, wy = slopes(boards(scan("blue_painted_planks", "nor_gl")))
    for w in (wx, wy):
        w -= blur(w, 30, 22)                                           # the planks were bevelled; ours are not
    old, turned = planed(linear(scan("rough_wood", "Diffuse")))
    nor = scan("rough_wood", "nor_gl")
    ox, oy = slopes(nor)
    flat, _ = planed(np.stack([-oy, -ox], -1))                          # on its side: right was down, up was left
    ox, oy = flat[..., 0] * (1 - 2 * turned[..., 0]), flat[..., 1]
    ox -= blur(ox, 40, 30)
    oy -= blur(oy, 40, 30)

    # ------------------------------------------------------------ how well it holds
    bare = paint < 0.5
    near = 0.55 * blur(1 - paint, 13, 2.6) + 0.45 * blur(1 - paint, 45, 9)
    key = -near + 0.035 * noise(16, 2.0, 1) + 0.02 * noise(3, 0.7, 2)
    hold = np.empty((N, N), F4)
    ranked(key, bare, 0.004, 0.30, hold)
    ranked(key, ~bare, 0.42, 1.0, hold)

    # ------------------------------------------------------------ the wood
    # Beside the paint it is the wall's own, with the shadows of the flakes on it; under paint that the
    # scan still has, it is the old plank's.
    lum = seen @ np.array([0.25, 0.6, 0.15], F4)
    own = np.clip(1.3 * step(0.55, 0.15, paint), 0, 1)[..., None]
    tone = np.array([0.150, 0.132, 0.106], F4)
    mean = lum[bare].mean()
    here = tone * (0.12 + 0.88 * lum[..., None] / mean) * (0.7 + 0.3 * seen / np.maximum(lum[..., None], 0.01) * np.array([1.0, 0.88, 1.1], F4))
    olum = old @ np.array([0.25, 0.6, 0.15], F4)
    there = tone * (olum / olum.mean())[..., None] ** 0.9 * (0.6 + 0.4 * old / np.maximum(olum[..., None], 0.01))
    wood = here * own + there * (1 - own)
    nx = wx * own[..., 0] + ox * (1 - own[..., 0])
    ny = wy * own[..., 0] + oy * (1 - own[..., 0])

    # ------------------------------------------------------------ the paint
    # Its own light and dark where the scan has it; elsewhere the grain of the wood shows through a whole coat.
    coat = lum / lum[~bare].mean()
    through = 1 + 0.22 * (lum / np.maximum(blur(lum, 6, 1.6), 0.01) - 1)
    shade = np.clip(coat * paint + through * (1 - paint), 0.1, 2.0)
    shade /= np.maximum(blur(shade, 60, 22), 0.2) ** 0.7               # the wall hung in uneven light

    os.makedirs(OUT, exist_ok=True)
    png(os.path.join(OUT, "wood_albedo.png"), np.concatenate([srgb(wood), hold[..., None]], -1))
    png(os.path.join(OUT, "wood_normal.png"), packed(nx, ny))
    skin = packed(wx, wy)
    skin[..., 2] = shade * 0.5
    png(os.path.join(OUT, "wood_coat.png"), skin)
    print("bare in the scan %.0f %%" % (bare.mean() * 100))
    if arg("--look"):
        # Raked from the top left; more paint gone in each band along the grain.
        w = np.array([0.0, 0.1, 0.2, 0.36, 0.55, 0.75])[np.minimum((np.arange(N) * 6) // N, 5)][None, :]
        gone = (hold < w)[..., None]
        base = wood * gone + np.array([0.262, 0.274, 0.233], F4) * shade[..., None] * (1 - gone)
        n = packed(np.where(gone[..., 0], nx, wx), np.where(gone[..., 0], ny, wy)) * 2 - 1
        lit = np.clip(n @ np.array([-0.35, 0.62, 0.7], F4), 0, 1)[..., None]
        png(os.path.join(arg("--look"), "wood_look.png"), srgb(base * lit * 2.2))


if __name__ == "__main__":
    main()
