#!/usr/bin/env python3
"""What the torch's light meets in every cell of the building's air (src/world/torch_air.gd).

    python torch_cells.py SCENE_DIR        (a scene written by export_scene.gd; any Python with numpy)
    godot --headless -s tools/bake/build_torch_cells.gd -- --in=SCENE_DIR

cells.rgba8  x, then y, then z: how much light gets through along x, y and z past the furniture; a = 255 where the air is open
tints.rgb8   x, then y, then z, then the six ways (+x -x +y -y +z -z): the colour of the surface light meets going that way out of the cell
"""
import json
import os
import sys

import numpy as np

folder = sys.argv[1]
at = lambda n: os.path.join(folder, n)
info = json.load(open(at("scene.json")))
nx, ny, nz = info["grid"]["cells"]
size, origin = info["grid"]["cell"], np.array(info["grid"]["origin"])
open_air = np.fromfile(at("open.u8"), np.uint8).reshape(nz, ny, nx).astype(bool)
WAYS = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
total = nx * ny * nz
area = np.zeros((total, 6))
color = np.zeros((total, 6, 3))


def add(points, colors, weight=1.0):
    """Every triangle counts in the cell it lies in, for the way it looks. Big ones are cut up first."""
    for _ in range(6):
        long = np.linalg.norm(points[:, [1, 2, 0]] - points, axis=2).max(axis=1) > size
        if not long.any():
            break
        p, c = points[long], colors[long]
        m = (p + p[:, [1, 2, 0]]) / 2
        points = np.concatenate([points[~long]] + [np.stack(t, 1) for t in ((p[:, 0], m[:, 0], m[:, 2]), (m[:, 0], p[:, 1], m[:, 1]), (m[:, 2], m[:, 1], p[:, 2]), (m[:, 0], m[:, 1], m[:, 2]))])
        colors = np.concatenate([colors[~long]] + [c] * 4)
    n = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0]) / 2
    cell = np.floor((points.mean(axis=1) - origin) / size).astype(int)
    ok = ((cell >= 0) & (cell < [nx, ny, nz])).all(axis=1)
    n, cell, colors = n[ok], cell[ok], colors[ok]
    number = cell[:, 0] + nx * (cell[:, 1] + ny * cell[:, 2])
    for k in range(6):
        # Which side is the front is not the same in every file: a surface is taken to look both ways, half each.
        a = np.abs(n @ WAYS[k]) * 0.5
        area[:, k] += np.bincount(number, a * weight, total)
        for i in range(3):
            color[:, k, i] += np.bincount(number, a * colors[:, i], total)


solid = np.fromfile(at("solid.f32"), np.float32).reshape(-1, 12).astype(float)
add(solid[:, :9].reshape(-1, 3, 3), solid[:, 9:12])
through = np.clip(1.0 - np.stack([area[:, 0] + area[:, 1], area[:, 2] + area[:, 3], area[:, 4] + area[:, 5]], 1) / 2 / size ** 2, 0.0, 1.0)      # front and back count once
hero = np.fromfile(at("hero.f32"), np.float32).reshape(-1, 18).astype(float)
add(hero[:, :9].reshape(-1, 3, 3), hero[:, 15:18])
shell = np.fromfile(at("shell.f32"), np.float32).reshape(-1, 19).astype(float)
c, u, v = shell[:, 0:3], shell[:, 3:6], shell[:, 6:9]
add(np.concatenate([np.stack([c, c + u, c + u + v], 1), np.stack([c, c + u + v, c + v], 1)]), np.concatenate([shell[:, 16:19]] * 2))

cells = np.zeros((total, 4), np.uint8)
cells[:, :3] = np.round(through * 255)
cells[:, 3] = open_air.reshape(-1) * 255
cells[~open_air.reshape(-1), :3] = 0
A, K = area.reshape(nz, ny, nx, 6), color.reshape(nz, ny, nx, 6, 3)
usual = K[open_air].sum(axis=(0, 1)) / A[open_air].sum()
print("mean colour of all surfaces", np.round(usual, 3))
tints = np.zeros((6, nz, ny, nx, 3), np.float64)
for k, way in enumerate(WAYS.astype(int)):
    nextdoor = lambda a: np.roll(a, (-way[2], -way[1], -way[0]), (0, 1, 2))
    a = A[..., k] + nextdoor(A[..., k]) + 0.01 * size ** 2
    tints[k] = (K[..., k, :] + nextdoor(K[..., k, :]) + usual * 0.01 * size ** 2) / a[..., None]
cells.tofile(at("cells.rgba8"))
np.round(np.clip(tints, 0, 1) * 255).astype(np.uint8).tofile(at("tints.rgb8"))
inside = open_air & (np.arange(nx) * size + origin[0] < 16)[None, None, :]
print("open", open_air.mean().round(3), " cells with furniture in them", (through.min(axis=1) < 0.9).mean().round(3), " floor of the lobby", np.round(tints[3, int((11 + 0.95) / size), 0, 16], 3),
      " wall of the corridor", np.round(tints[4, int((7.8 + 0.95) / size) - 0, 6, 16], 3))
