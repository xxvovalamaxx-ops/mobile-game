#!/usr/bin/env python3
"""Step 3 of the light bake: turn the traced light into what the shaders read.

    blender -b --factory-startup -P pack.py -- SCENE_DIR      (or any Python with numpy)

Reads shell_/air_ day and door .npy files and writes raw images beside them for
build_res.gd: atlas.rgbah, lean.rgb8, air.rgbah and pack.json.
"""
import json
import os
import sys

import numpy as np

STREET = np.array((0.93, 1.0, 0.95))
LUM = np.array((0.2126, 0.7152, 0.0722))
DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def main():
    folder = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])[0]
    at = lambda name: os.path.join(folder, name)
    info = json.load(open(at("scene.json")))
    faces = np.fromfile(at("shell.f32"), np.float32).reshape(-1, 19).astype(np.float64)
    charts = faces[:, 12:16].astype(int)

    # ---- the air: a grid of light arriving from six sides
    grid = info["grid"]
    nx, ny, nz = grid["cells"]
    open_air = np.fromfile(at("open.u8"), np.uint8).reshape(nz, ny, nx).astype(bool)
    air = np.zeros((6, nz, ny, nx, 4))
    count = int(open_air.sum())
    for layer in ("day", "door"):
        px = np.load(at(f"air_{layer}.npy")).reshape(-1, 3)[:count * 6].reshape(count, 6, 3).astype(np.float64)
        for k in range(6):
            if layer == "day":
                air[k][open_air, :3] = px[:, k]
            else:
                air[k][open_air, 3] = px[:, k] @ LUM / (STREET @ LUM)
    for k, d in enumerate(DIRS):
        air[k] = fill_walls(air[k], open_air, d)
    # Single bright samples (a speck right against a window) would show as dots.
    air = np.minimum(air, np.percentile(air[:, open_air], 99.97))

    # ---- the walls
    size = info["atlas"]
    atlas = np.zeros((size, size, 4))
    atlas[:, :, :3] = np.load(at("shell_day.npy"))
    atlas[:, :, 3] = np.load(at("shell_door.npy")) @ LUM / (STREET @ LUM)
    owner = np.full((size, size), -1)
    inner = np.zeros((size, size), bool)
    for i, (x, y, w, h) in enumerate(charts):
        if w > 0:
            owner[max(y - 2, 0):y + h + 2, max(x - 2, 0):x + w + 2] = i
            inner[y:y + h, x:x + w] = True
    lit = inner & (atlas[:, :, :3].sum(axis=2) > 0.0)
    atlas = spread(soften(atlas, lit, owner), lit, owner, 40)

    # ---- which way the light leans at each spot on the walls
    lean = np.full((size, size, 3), 0.5)
    lum = air[..., :3] @ LUM + air[..., 3] * 0.25
    pull = np.stack([lum[0] - lum[1], lum[2] - lum[3], lum[4] - lum[5]], -1)
    pull /= np.maximum(lum.sum(axis=0) / 3.0, 1e-5)[..., None]
    pull /= np.maximum(np.linalg.norm(pull, axis=-1, keepdims=True), 1.0)
    origin, cell = np.array(grid["origin"]), grid["cell"]
    for row, (x, y, w, h) in zip(faces, charts):
        if w <= 0:
            continue
        a, b = np.meshgrid(np.clip(np.arange(-2, w + 2) / (w - 1), 0, 1), np.clip(np.arange(-2, h + 2) / (h - 1), 0, 1))
        p = row[0:3] + row[3:6] * a[..., None] + row[6:9] * b[..., None] + row[9:12] * 0.16
        v = sample(pull, (p - origin) / cell - 0.5)
        lean[y - 2:y + h + 2, x - 2:x + w + 2] = 0.5 + 0.5 * v

    np.minimum(atlas, 60000).astype(np.float16).tofile(at("atlas.rgbah"))
    (np.clip(lean, 0, 1) * 255.0 + 0.5).astype(np.uint8).tofile(at("lean.rgb8"))
    np.minimum(air.reshape(6 * nz, ny, nx, 4), 60000).astype(np.float16).tofile(at("air.rgbah"))
    json.dump({"layout": info["layout"], "atlas": size, "zones": info["zones"], "charts": charts.tolist(), "grid": grid}, open(at("pack.json"), "w"))
    print(f"packed: walls mean {atlas[lit][:, :3].mean():.4f}, {100 * (inner & ~lit).sum() / inner.sum():.1f}% of texels filled in, air mean {air[:, open_air].mean():.4f}")


def shifted(a, dy, dx):
    """a[y + dy, x + dx], with zeros past the edge."""
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)] = a[max(dy, 0):h - max(-dy, 0), max(dx, 0):w - max(-dx, 0)]
    return out


AROUND = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def soften(img, lit, owner):
    """Take the last of the tracer's grain out without crossing real edges."""
    total, weight = img.copy(), np.ones(lit.shape)
    here = np.log(img[:, :, :3] @ LUM + 1e-4)
    for dy, dx in AROUND:
        other = shifted(img, dy, dx)
        same = shifted(lit, dy, dx) & lit & (shifted(owner + 1, dy, dx) == owner + 1)
        w = same * np.exp(-((np.log(other[:, :, :3] @ LUM + 1e-4) - here) / 0.35) ** 2) * (1.0 if dx == 0 or dy == 0 else 0.7)
        total += other * w[..., None]
        weight += w
    return total / weight[..., None]


def spread(img, known, owner, rounds):
    """Grow each patch into its texels behind walls and its own padding."""
    known = known.copy()
    img = img * known[..., None]
    for _ in range(rounds):
        want = (owner >= 0) & ~known
        if not want.any():
            break
        total, n = np.zeros_like(img), np.zeros(known.shape)
        for dy, dx in AROUND:
            ok = shifted(known, dy, dx) & (shifted(owner + 1, dy, dx) == owner + 1)
            total += shifted(img, dy, dx) * ok[..., None]
            n += ok
        new = want & (n > 0)
        if not new.any():
            break
        img[new] = total[new] / n[new][:, None]
        known |= new
    return img


def step(a, d, n=1):
    """The neighbour `n` cells along direction d = (x, y, z) of an array indexed z, y, x."""
    out = np.zeros_like(a)
    src, dst = [], []
    for axis, s in ((0, d[2] * n), (1, d[1] * n), (2, d[0] * n)):
        size = a.shape[axis]
        src.append(slice(max(s, 0), size + min(s, 0)))
        dst.append(slice(max(-s, 0), size + min(-s, 0)))
    out[tuple(dst)] = a[tuple(src)]
    return out


def fill_walls(a, known, d):
    """Cells inside walls copy the open air their side of the wall faces, so a
    surface never blends in light from the room behind it."""
    a, known = a.copy(), known.copy()
    for _ in range(2):
        new = ~known & step(known, d)
        a[new] = step(a, d)[new]
        known |= new
    for _ in range(2):
        total, n = np.zeros_like(a), np.zeros(known.shape)
        for e in DIRS:
            ok = step(known, e)
            total += step(a, e) * ok[..., None]
            n += ok
        new = ~known & (n > 0)
        a[new] = total[new] / n[new][:, None]
        known |= new
    return a


def sample(a, p):
    """Trilinear lookup of a[z, y, x] at points p = (x, y, z)."""
    size = np.array(a.shape[2::-1])
    p = np.clip(p, 0, size - 1.001)
    i = p.astype(int)
    f = p - i
    out = 0.0
    for c in range(8):
        o = np.array((c & 1, c >> 1 & 1, c >> 2 & 1))
        w = np.prod(np.where(o, f, 1 - f), axis=-1)
        q = i + o
        out = out + a[q[..., 2], q[..., 1], q[..., 0]] * w[..., None]
    return out


if __name__ == "__main__":
    main()
