"""Heights of the sculpted floors, read straight out of the models: the lie of the land for tools/water/hollows.py."""
import json
import os
import struct
import subprocess

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KIND = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def meshes(path, wanted):
    """Corner positions of every triangle of the named nodes, n x 3 x 3."""
    raw = open(os.path.join(ROOT, path), "rb").read()
    size = struct.unpack("<I", raw[12:16])[0]
    top = json.loads(raw[20:20 + size])
    blob = raw[20 + size + 8:]

    def read(i):
        a = top["accessors"][i]
        v = top["bufferViews"][a["bufferView"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        k, w = KIND[a["componentType"]], WIDE[a["type"]]
        step = v.get("byteStride", 0) or w * k().itemsize
        if step == w * k().itemsize:
            return np.frombuffer(blob, k, a["count"] * w, start).reshape(-1, w)
        rows = np.frombuffer(blob, np.uint8, step * (a["count"] - 1) + w * k().itemsize, start)
        return np.stack([np.frombuffer(rows[i * step:i * step + w * k().itemsize].tobytes(), k) for i in range(a["count"])])

    out = []
    for n in top["nodes"]:
        if "mesh" not in n or not wanted(n["name"]):
            continue
        for p in top["meshes"][n["mesh"]]["primitives"]:
            if "indices" not in p:
                continue
            at = read(p["attributes"]["POSITION"]).astype(np.float64)
            out.append(at[read(p["indices"]).reshape(-1).astype(np.int64)].reshape(-1, 3, 3))
    return np.concatenate(out)


def heights(tri, x0, z0, nx, nz, cell, start):
    """The highest surface over every cell of a grid, from the triangles that face up."""
    h = np.full((nz, nx), start, np.float64)
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    up = np.cross(b - a, c - a)[:, 1]
    keep = np.abs(up) > 1e-12
    a, b, c = a[keep], b[keep], c[keep]
    longest = np.maximum(np.maximum(np.linalg.norm((b - a)[:, [0, 2]], axis=1), np.linalg.norm((c - a)[:, [0, 2]], axis=1)), np.linalg.norm((c - b)[:, [0, 2]], axis=1))
    # Points sown over each triangle, closer than the cells: big ones get more.
    for low, high in [(0, 1), (1, 2), (2, 4), (4, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 1024)]:
        some = (longest > low * cell) & (longest <= high * cell) if low else longest <= high * cell
        if not some.any():
            continue
        n = high + 2
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
        u, v = u.ravel(), v.ravel()
        fits = u + v <= 1.0001
        u, v = u[fits], v[fits]
        for part in np.array_split(np.nonzero(some)[0], max(1, some.sum() * len(u) // 4_000_000 + 1)):
            p = a[part, None] + (b - a)[part, None] * u[None, :, None] + (c - a)[part, None] * v[None, :, None]
            p = p.reshape(-1, 3)
            i = np.floor((p[:, 0] - x0) / cell).astype(np.int64)
            k = np.floor((p[:, 2] - z0) / cell).astype(np.int64)
            ok = (i >= 0) & (i < nx) & (k >= 0) & (k < nz)
            np.maximum.at(h, (k[ok], i[ok]), p[ok, 1])
    return h


def picture(path):
    """An image as floats 0..1, h x w x 4."""
    say = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(say[0]), int(say[1])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4) / 255.0


def save(path, img):
    """h x w x 3 or 4, 0..1."""
    img = np.clip(np.rint(np.asarray(img) * 255.0), 0, 255).astype(np.uint8)
    h, w, n = img.shape
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", {3: "rgb24", 4: "rgba"}[n], "-s", "%dx%d" % (w, h), "-i", "-", "-frames:v", "1", "-update", "1", path], input=img.tobytes(), check=True)
