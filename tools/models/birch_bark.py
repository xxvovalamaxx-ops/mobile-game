"""Draw birch bark that repeats without a seam: colour and normal map.

Paper-white skin in bands, dark breathing pores that run round the trunk, a few
strips where it has peeled back to orange. Plain maths, Blender's own numpy.

    blender -b --factory-startup -P tools/models/birch_bark.py
"""
import os

import bpy
import numpy as np

N = 512
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures", "birch_bark")
rng = np.random.default_rng(23)
FY = np.fft.fftfreq(N)[:, None]
FX = np.fft.fftfreq(N)[None, :]


def noise(sx, sy):
    """Seamless noise, -1..1, smooth over sx by sy pixels."""
    out = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * np.exp(-((FX * sx) ** 2 + (FY * sy) ** 2) * 3)))
    return out / np.abs(out).max()


def pore(img, cx, cy, rx, ry, depth):
    """A lens-shaped slit, wrapped round the edges of the picture."""
    xs = np.arange(int(cx - rx) - 1, int(cx + rx) + 2)
    ys = np.arange(int(cy - ry) - 2, int(cy + ry) + 3)
    u = (xs - cx) / rx
    v = (ys - cy) / ry
    m = np.clip((1 - np.hypot(u[None, :] ** 2 * np.sign(u[None, :]), v[:, None])) * 1.8, 0, 1) * depth
    at = np.ix_(ys % N, xs % N)
    img[at] = np.maximum(img[at], m)


def save(name, rgb):
    img = bpy.data.images.new(name, N, N, alpha=False)
    img.pixels.foreach_set(np.dstack([np.clip(rgb, 0, 1)[::-1], np.ones((N, N))]).astype(np.float32).ravel())
    bpy.context.scene.render.image_settings.quality = 90
    img.filepath_raw = os.path.abspath(os.path.join(OUT, name + ".jpg"))
    img.file_format = "JPEG"
    img.save()


def main():
    dark = np.zeros((N, N))
    for _ in range(420):
        pore(dark, rng.uniform(0, N), rng.uniform(0, N), rng.lognormal(1.9, 0.7), rng.uniform(0.7, 1.7), rng.uniform(0.35, 0.9))
    for _ in range(20):                       # the long ones
        pore(dark, rng.uniform(0, N), rng.uniform(0, N), rng.uniform(30, 95), rng.uniform(1.6, 4.5), rng.uniform(0.7, 1.0))
    for _ in range(4):                        # scars where branches were
        pore(dark, rng.uniform(0, N), rng.uniform(0, N), rng.uniform(20, 36), rng.uniform(9, 16), 1.0)
    dark *= np.clip(0.85 + 0.6 * noise(3, 3), 0.3, 1)
    peel = np.clip((noise(70, 9) - 0.34) * 9, 0, 1)
    lips = np.clip(np.roll(peel, 3, 0) - peel, 0, 1)
    band = noise(160, 14) * 0.6 + noise(24, 3) * 0.4
    skin = np.array((0.80, 0.77, 0.69)) * (1 + 0.2 * band + 0.05 * noise(2, 2))[..., None]
    skin *= 1 - 0.3 * np.clip(noise(60, 60), 0, 1)[..., None] * np.array((0.5, 0.35, 0.8))      # green-grey where it stays damp
    under = np.array((0.52, 0.39, 0.27)) * (1 + 0.25 * noise(40, 2))[..., None]
    col = skin * (1 - peel[..., None]) + under * peel[..., None]
    col *= 1 - 0.45 * lips[..., None]
    col = col * (1 - dark[..., None]) + np.array((0.13, 0.105, 0.085)) * dark[..., None]
    save("birch_bark_diff", col)
    high = 1.2 * band - 2.6 * dark - 2.2 * peel + 0.35 * noise(2, 2)
    dx = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) * 0.5
    dy = (np.roll(high, -1, 0) - np.roll(high, 1, 0)) * 0.5
    n = np.dstack([-dx * 0.9, dy * 0.9, np.ones((N, N))])
    save("birch_bark_nor_gl", n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5)
    print("wrote birch_bark")


main()
