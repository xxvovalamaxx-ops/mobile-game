"""Paint tiling birch bark: papery white, dashed with lenticels, split black where the trunk outgrew it.

    blender -b --factory-startup -P tools/models/birch_bark.py

Worked out from noise, no photo behind it. U runs round the trunk, V along it.
Writes birch_diff.jpg and birch_nor_gl.jpg to assets/textures/street.
"""
import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR = os.path.join(ROOT, "assets", "textures", "street")
N = 512
rng = np.random.default_rng(12)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)


def smooth(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def noise(across, along, octaves=4):
    """Tiling value noise with that many cells across and along the tile."""
    out, amp, total = np.zeros((N, N), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((along, across)).astype(np.float32)
        fy, fx = yy / N * along, xx / N * across
        iy, ix = fy.astype(int), fx.astype(int)
        ty, tx = smooth(0, 1, fy - iy), smooth(0, 1, fx - ix)
        a, b = g[iy % along, ix % across], g[iy % along, (ix + 1) % across]
        c, d = g[(iy + 1) % along, ix % across], g[(iy + 1) % along, (ix + 1) % across]
        out += amp * ((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty)
        total += amp
        amp *= 0.55
        across, along = min(across * 2, N), min(along * 2, N)
    return out / total


def wrapped(cx, cy):
    dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    return np.minimum(dx, N - dx), np.minimum(dy, N - dy)


wobble = (noise(6, 6) - 0.5) * 14
dash = np.zeros((N, N), np.float32)
for _ in range(210):
    dx, dy = wrapped(rng.random() * N, rng.random() * N)
    w, h = rng.uniform(5, 42) * (1.5 if rng.random() < 0.15 else 1.0), rng.uniform(0.9, 2.4)
    dash = np.maximum(dash, 1 - smooth(0.7, 1.1, np.hypot(dx / w, (dy + wobble * 0.12) / h)))
split = np.zeros((N, N), np.float32)
ragged = noise(16, 24, 4)
for _ in range(9):
    # Black diamonds, wider than tall, rough at the rim.
    dx, dy = wrapped(rng.random() * N, rng.random() * N)
    w, h = rng.uniform(30, 90), rng.uniform(10, 34)
    split = np.maximum(split, 1 - smooth(0.75, 0.95, dx / w + dy / h + (ragged - 0.5) * 0.9))
curl = smooth(0.6, 0.66, noise(3, 14, 4))           # where a sheet of bark has peeled
band = noise(2, 40, 3)
col = np.array([0.74, 0.72, 0.65]) * (0.78 + 0.34 * noise(5, 9, 5))[..., None]
col = col * (1 - 0.35 * curl[..., None]) + np.array([0.62, 0.45, 0.31]) * 0.35 * curl[..., None]
col *= (0.86 + 0.24 * band)[..., None]
col = col * (1 - 0.8 * dash[..., None]) + np.array([0.13, 0.11, 0.095]) * 0.8 * dash[..., None]
black = np.array([0.075, 0.068, 0.06]) * (0.6 + 1.1 * noise(30, 20, 3))[..., None]
col = col * (1 - split[..., None]) + black * split[..., None]
height = -0.55 * dash - 1.6 * split * (0.6 + 0.8 * ragged) + 0.45 * curl + 0.35 * band
gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 1.5
gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 1.5
nor = np.stack([-gx, gy, np.ones_like(gx)], axis=-1)
nor /= np.linalg.norm(nor, axis=-1, keepdims=True)


def save(a, name):
    img = bpy.data.images.new(name, N, N)
    full = np.ones((N, N, 4), np.float32)
    full[..., :3] = np.clip(a, 0, 1)
    img.pixels.foreach_set(full[::-1].ravel())
    bpy.context.scene.render.image_settings.quality = 90
    img.filepath_raw = os.path.join(DIR, name)
    img.file_format = "JPEG"
    img.save()


save(col, "birch_diff.jpg")
save(nor * 0.5 + 0.5, "birch_nor_gl.jpg")
