"""Where water stands: the low places of the real floors, filled from where it comes in.

    python tools/water/hollows.py

Reads the sculpted floors (tools/water/ground.py) and writes assets/textures/standing_water/:
  <place>_hollow.png   r = depth, -8 .. 24 mm (0.25 is the water's edge), g = how wet the ground beside it is, b = silt left behind
  hollows.json         per place: its rectangle, how high the water stands, the cells that are wet, leaves caught in it, and
                       strips to walk through (src/world/standing_water.gd)
The outline is nobody's drawing: it is where a level sheet of water cuts the slabs as they lie.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ground as g

OUT = os.path.join(g.ROOT, "assets", "textures", "standing_water")
CELL = 0.01
FRONT, OWN = "assets/models/own/front/", "assets/models/own/"

# name: model, nodes, x, z, width, depth (m), texels across, what the floor is where no triangle lies,
#       how deep the middle of a full pool is, how much of the slabs' own unevenness counts,
#       pools [x, z, half across, half along, how full, turn]
PLACES = {
    # The path: worn down the middle, sunk along its kerbs, a gutter at the foot of the steps.
    "yard": (FRONT + "ground.glb", lambda n: n.startswith("near"), 1.6, 15.05, 6.6, 7.2, 660, -0.18, 15.0, 0.55, [
        (4.35, 16.42, 1.05, 0.40, 1.05, 0.10), (3.55, 16.85, 0.60, 0.34, 0.95, -0.5), (5.30, 17.70, 0.80, 0.42, 1.0, 0.35), (4.72, 17.15, 0.40, 0.30, 0.80, 0.0),
        (4.50, 19.05, 0.72, 0.34, 1.0, -0.2), (3.25, 18.40, 0.42, 0.62, 0.95, 0.2), (5.95, 16.30, 0.24, 0.80, 0.85, 0.1), (3.02, 15.95, 0.30, 0.55, 0.75, 0.0),
        (4.55, 15.92, 1.25, 0.15, 0.80, 0.02), (5.85, 19.70, 0.55, 0.42, 0.9, 0.5), (3.75, 20.55, 0.70, 0.40, 0.95, 0.3), (5.10, 21.50, 0.55, 0.30, 0.85, 0.0)]),
    # The corridor: under the hole, under the burst pipe, and what has crept along the sunk tiles from both.
    "corridor": (OWN + "corridor/floor.glb", lambda n: True, 0.0, 4.6, 16.0, 3.4, 1024, -0.03, 11.0, 0.50, [
        (7.80, 6.30, 1.15, 0.78, 1.10, 0.15), (8.85, 6.95, 0.62, 0.40, 0.90, 0.4), (6.85, 6.62, 0.55, 0.34, 0.85, -0.2), (9.55, 6.35, 0.45, 0.28, 0.7, 0.0),
        (13.45, 7.15, 1.05, 0.55, 1.05, -0.25), (12.55, 7.50, 0.60, 0.28, 0.8, 0.0), (14.45, 6.70, 0.55, 0.36, 0.8, 0.5),
        (4.35, 6.72, 0.85, 0.42, 1.05, 0.12), (3.35, 7.02, 0.62, 0.34, 0.95, -0.3), (4.30, 5.72, 0.52, 0.27, 0.95, 0.0), (2.35, 6.12, 0.46, 0.25, 0.80, 0.5),
        (3.95, 7.72, 0.42, 0.14, 0.75, 0.0), (1.75, 7.12, 0.36, 0.20, 0.70, 0.3), (10.35, 5.30, 0.30, 0.20, 0.55, 0.0)]),
    # The lobby: the rain that comes through the skylight has nowhere to go but round the mound of the birch.
    "lobby": (OWN + "lobby/floor.glb", lambda n: n != "soil", 0.0, 8.0, 9.0, 6.0, 640, 0.0, 14.0, 0.42, [
        (3.80, 10.95, 1.00, 0.90, 1.10, 0.2), (4.35, 10.05, 0.95, 0.52, 1.0, -0.15), (4.25, 12.30, 1.15, 0.48, 1.10, 0.10), (3.15, 11.85, 0.60, 0.50, 0.95, 0.6),
        (5.75, 12.55, 0.85, 0.36, 1.0, -0.12), (6.85, 12.05, 0.50, 0.42, 0.85, 0.3), (2.35, 12.75, 0.55, 0.26, 0.75, -0.4), (4.55, 13.55, 0.72, 0.20, 0.85, 0.0),
        (2.55, 9.55, 0.52, 0.32, 0.75, 0.5), (5.05, 13.05, 0.40, 0.26, 0.8, 0.0)]),
    # The kitchen: the sunk tiles before the sink, and what has run on from there towards the door.
    "kitchen": (OWN + "kitchen/floor.glb", lambda n: n != "floor_water", 9.0, 8.0, 4.4, 6.0, 440, -0.02, 12.0, 0.55, [
        (12.02, 10.55, 0.86, 1.05, 1.05, 0.0), (11.35, 9.55, 0.60, 0.40, 0.9, 0.5), (10.65, 8.95, 0.45, 0.28, 0.75, 0.3), (11.30, 11.85, 0.50, 0.36, 0.8, -0.4),
        (12.55, 12.75, 0.42, 0.50, 0.75, 0.0)]),
    # The store: a slab is through to the rain above (flat tiles, so the sag of the screed alone decides).
    "store": (None, None, 11.9, -0.3, 3.4, 4.6, 340, 0.0, 9.0, 0.0, [
        (13.62, 1.30, 0.72, 0.80, 1.05, 0.2), (13.32, 2.72, 0.46, 0.60, 0.95, -0.2), (14.25, 0.55, 0.42, 0.34, 0.8, 0.0), (12.80, 1.95, 0.38, 0.30, 0.75, 0.4)]),
}


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def noise(X, Z, size, seed, octaves=4):
    """-1..1, bends about `size` metres apart."""
    out, amp, total = 0.0, 1.0, 0.0
    lattice = np.random.default_rng(seed).uniform(-1, 1, (128, 128))
    for k in range(octaves):
        u, v = X / size * 2 ** k + 17.3 * k, Z / size * 2 ** k + 9.1 * k
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        f, h = u - i, v - j
        f, h = f * f * (3 - 2 * f), h * h * (3 - 2 * h)
        at = lambda a, b: lattice[(j + b) & 127, (i + a) & 127]
        out = out + amp * ((at(0, 0) * (1 - f) + at(1, 0) * f) * (1 - h) + (at(0, 1) * (1 - f) + at(1, 1) * f) * h)
        total += amp
        amp *= 0.55
    return out / total * 1.5


def blur(a, r):
    """Box, three times over: near enough to round."""
    for _ in range(3):
        for axis in (0, 1):
            pad = [(r + 1, r) if k == axis else (0, 0) for k in (0, 1)]
            c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis)
            n = a.shape[axis]
            a = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis) - np.take(c, np.arange(0, n), axis=axis)) / (2 * r + 1)
    return a


def islands(mask, least):
    """Takes out patches of fewer than `least` cells."""
    seen = np.zeros(mask.shape, bool)
    out = mask.copy()
    h, w = mask.shape
    for z0, x0 in zip(*np.nonzero(mask)):
        if seen[z0, x0]:
            continue
        stack, patch = [(z0, x0)], []
        seen[z0, x0] = True
        while stack:
            z, x = stack.pop()
            patch.append((z, x))
            for a, b in ((z + 1, x), (z - 1, x), (z, x + 1), (z, x - 1)):
                if 0 <= a < h and 0 <= b < w and mask[a, b] and not seen[a, b]:
                    seen[a, b] = True
                    stack.append((a, b))
        if len(patch) < least:
            p = np.array(patch)
            out[p[:, 0], p[:, 1]] = False
    return out


def fill(name, seed):
    model, nodes, x0, z0, wide, deep, across, bare, full, uneven, pools = PLACES[name]
    nx, nz = int(round(wide / CELL)), int(round(deep / CELL))
    X, Z = np.meshgrid(x0 + (np.arange(nx) + 0.5) * CELL, z0 + (np.arange(nz) + 0.5) * CELL)
    h = g.heights(g.meshes(model, nodes), x0, z0, nx, nz, CELL, bare) if model else np.zeros((nz, nx))
    # What the pools fill, by how near and how generous their springs are; crooked, for water creeps along what it finds.
    bend = noise(X, Z, 0.55, seed, 4) * 0.30 + noise(X, Z, 1.9, seed + 1, 2) * 0.16
    got = np.zeros_like(h)
    for cx, cz, a, b, share, turn in pools:
        dx, dz = X - cx, Z - cz
        u, v = dx * np.cos(turn) + dz * np.sin(turn), -dx * np.sin(turn) + dz * np.cos(turn)
        r = np.sqrt((u / a) ** 2 + (v / b) ** 2)
        got = 1 - (1 - got) * (1 - np.clip(share * np.exp(-(r * (1 + bend)) ** 2 * 0.95), 0, 0.985))      # two that touch run together
    low = got > 0.45
    level = float(np.median(h[low]))
    d = (got - 0.40) / 0.60 * full - (np.clip(h - level, -0.03, 0.05) * 1000.0) * uneven + noise(X, Z, 0.11, seed + 2, 3) * 0.9
    d = np.where(got > 0.12, d, np.minimum(d, -1.0 - (0.12 - got) * 60))
    wet = islands(d > 0, 90)
    d = np.where((d > 0) & ~wet, -0.8, d)
    # The stone round it has drawn it up, further along joints than through a face, and dries unevenly.
    near = blur(wet.astype(float), 7) * 0.55 + blur(wet.astype(float), 17) * 0.75
    damp = smooth(near + noise(X, Z, 0.16, seed + 3, 4) * 0.12 + np.clip(-(h - level) * 14, -0.1, 0.12), 0.10, 0.62)
    # It has been higher: a tide line of silt round the edge, thickest in the still corners.
    edge = np.exp(-((d - 0.6) / 1.5) ** 2) * smooth(near, 0.08, 0.30)
    silt = np.clip(edge * smooth(noise(X, Z, 0.45, seed + 4, 3), -0.35, 0.55) + 0.45 * smooth(d, 1, 6) * smooth(noise(X, Z, 0.30, seed + 5, 4), 0.15, 0.7), 0, 1)
    # Down to the size it is kept in.
    tx = across
    tz = int(round(across * deep / wide))
    lo = lambda a: a[np.ix_(np.clip(((np.arange(tz) + 0.5) * nz / tz).astype(int), 0, nz - 1), np.clip(((np.arange(tx) + 0.5) * nx / tx).astype(int), 0, nx - 1))]
    soft = max(0, int(round(wide / tx / CELL / 2 - 0.5)))
    take = (lambda a: lo(blur(a, soft))) if soft else lo
    g.save(os.path.join(OUT, name + "_hollow.png"), np.stack([take(np.clip(d, -8, 24)) / 32 + 0.25, take(damp), take(silt)], 2))
    # The cells the sheet is made of: rows of 20 cm, joined along x.
    size = 0.2
    cells = []
    any_wet = (d > -2) | (damp > 0.02)
    for j in range(int(np.ceil(deep / size))):
        run = None
        for i in range(int(np.ceil(wide / size)) + 1):
            z1, x1 = int(j * size / CELL), int(i * size / CELL)
            on = i * size < wide and any_wet[z1:z1 + int(size / CELL), x1:x1 + int(size / CELL)].any()
            if on and run is None:
                run = i
            if not on and run is not None:
                cells.append([round(x0 + run * size, 3), round(z0 + j * size, 3), round(min((i - run) * size, wide - run * size), 3), round(min(size, deep - j * size), 3)])
                run = None
    # Strips that sound like water underfoot: where most of it is ankle... sole deep.
    step = 0.25
    walk = []
    for j in range(int(deep / step)):
        run = None
        for i in range(int(wide / step) + 1):
            z1, x1, n = int(j * step / CELL), int(i * step / CELL), int(step / CELL)
            on = (i + 1) * step <= wide and (d[z1:z1 + n, x1:x1 + n] > 2.0).mean() > 0.5
            if on and run is None:
                run = i
            if not on and run is not None:
                walk.append([round(x0 + run * step, 3), round(z0 + j * step, 3), round(x0 + i * step, 3), round(z0 + (j + 1) * step, 3)])
                run = None
    # Leaves that blew in float until they reach a shore, and most of them the same one.
    rng = np.random.default_rng(seed + 9)
    many = {"yard": 95, "corridor": 60, "lobby": 70, "kitchen": 14, "store": 6}[name]
    slope_z, slope_x = np.gradient(blur(np.clip(d, -4, 10), 3))
    shore = np.exp(-((d - 1.4) / 1.6) ** 2) * (0.25 + np.clip(slope_x * 0.8 + slope_z * 0.6, 0, 1) * 6) * wet + 0.012 * (d > 3)
    shore *= smooth(noise(X, Z, 0.7, seed + 6, 2), -0.5, 0.5)
    pick = rng.choice(shore.size, many, replace=False, p=(shore / shore.sum()).ravel())
    leaves = [[round(float(X.ravel()[k]), 3), round(float(Z.ravel()[k]), 3), round(float(rng.uniform(0, 6.283)), 2), round(float(rng.uniform(0.75, 1.25)), 2)] for k in pick]
    print("%-9s level %.4f  water %.2f m2 of %.1f  deepest %.1f mm  %d cells %d strips" % (name, level, wet.sum() * CELL * CELL, wide * deep, d.max(), len(cells), len(walk)))
    return {"rect": [x0, z0, wide, deep], "level": round(level, 4), "cells": cells, "walk": walk, "leaves": leaves}, d, damp, silt


if __name__ == "__main__":
    all_of_it = {}
    for i, name in enumerate(PLACES):
        all_of_it[name], d, damp, silt = fill(name, 40 + i * 20)
        if len(sys.argv) > 1:
            look = np.stack([0.55 - 0.3 * damp - 0.25 * (d > 0), 0.52 - 0.3 * damp - 0.18 * (d > 0) - 0.1 * silt, 0.45 - 0.28 * damp + 0.02 * np.clip(d, 0, 20) - 0.2 * silt], 2)
            for x, z, _, _ in all_of_it[name]["leaves"]:
                r = PLACES[name]
                look[int((z - r[3]) / CELL) - 2:int((z - r[3]) / CELL) + 3, int((x - r[2]) / CELL) - 2:int((x - r[2]) / CELL) + 3] = (0.8, 0.4, 0.1)
            g.save(os.path.join(sys.argv[1], "look_" + name + ".png"), look)
    with open(os.path.join(OUT, "hollows.json"), "w", newline="\n") as f:
        json.dump(all_of_it, f, separators=(",", ":"))
