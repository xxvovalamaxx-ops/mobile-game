#!/usr/bin/env python3
"""Packs what heavens.py traced for the game's own mixer (src/world/real_light.gd).

    python heavens_pack.py SCENE_DIR [--draft]       (any Python with numpy)

Writes into SCENE_DIR/heavens/:
  walls.bin   six pictures of the lightmap at half size (side0..4, ground), shared-exponent RGB (4 bytes)
  spots.bin   for each of those texels where on the building it lies and which way it faces, 4 half floats
  air.bin     the light grid of every layer, cells x, then y, then z, then the six ways; `rgbe` below
  seen.bin    how bright each layer makes the air in blocks of 4 cells, half floats: what the eye asks
  heavens.json  sizes, directions
"""
import json
import os
import sys

import numpy as np

import pack
import heavens_dirs as hd

LUM = pack.LUM


def rgb9e5(c):
    """The graphics card's shared-exponent format: three 9-bit fractions and one 5-bit power."""
    c = np.clip(np.nan_to_num(c), 0.0, 65408.0)
    most = c.max(axis=-1)
    power = np.maximum(-16, np.floor(np.log2(np.maximum(most, 1e-12)))) + 16
    step = 2.0 ** (power - 24)
    over = np.floor(most / step + 0.5) >= 512
    power = np.where(over, power + 1, power)
    step = np.where(over, step * 2, step)
    q = np.minimum(np.floor(c / step[..., None] + 0.5), 511).astype(np.uint32)
    return q[..., 0] | q[..., 1] << 9 | q[..., 2] << 18 | power.astype(np.uint32) << 27


def rgbe(c, bits):
    """Three fractions and a power, a byte each: value = rgb / 256 * 2^(a - 128). With fewer `bits` it packs to a third on the disk."""
    c = np.where(c.max(axis=-1, keepdims=True) < 2e-5, 0.0, c)
    most = np.maximum(c.max(axis=-1), 1e-9)
    power = np.ceil(np.log2(most))
    drop = 2 ** (8 - bits)
    q = np.minimum(np.floor(c / 2.0 ** (power - bits)[..., None] + 0.5), 2 ** bits - 1) * drop
    return np.concatenate([q, np.where(q.max(axis=-1) > 0, power + 128, 0)[..., None]], axis=-1).astype(np.uint8)


def main():
    folder = sys.argv[1]
    draft = "--draft" in sys.argv       # parts not traced yet are black
    at = lambda *n: os.path.join(folder, *n)
    os.makedirs(at("heavens"), exist_ok=True)
    info = json.load(open(at("scene.json")))
    layers = hd.layers()
    grid = info["grid"]
    nx, ny, nz = grid["cells"]
    open_air = np.fromfile(at("open.u8"), np.uint8).reshape(nz, ny, nx).astype(bool)
    count = int(open_air.sum())

    # ---- the air
    with open(at("heavens", "air.bin"), "wb") as f, open(at("heavens", "seen.bin"), "wb") as g:
        for layer in layers:
            if draft and not os.path.exists(at(f"h_air_{layer}.npy")):
                f.write(bytes(6 * nz * ny * nx * 4))
                g.write(bytes(4 * int(np.prod([-(-s // 4) for s in (nz, ny, nx)]))))
                continue
            px = np.load(at(f"h_air_{layer}.npy")).reshape(-1, 3)[:count * 6].reshape(count, 6, 3).astype(np.float64)
            air = np.zeros((6, nz, ny, nx, 3))
            for k, d in enumerate(pack.DIRS):
                air[k][open_air] = px[:, k]
                for _ in range(2 if layer.startswith("sun") else 1):
                    air[k] = calm(air[k], open_air)
                air[k] = pack.fill_walls(air[k], open_air, d)
            air = np.minimum(air, np.percentile(air[:, open_air], 99.95))
            f.write(rgbe(air, 6 if layer.startswith("sun") else 8).tobytes())
            level = (air.mean(axis=0) @ LUM) * open_air
            pad = [(0, -s % 4) for s in level.shape]
            level, there = np.pad(level, pad), np.pad(open_air.astype(float), pad)
            blocks = [s // 4 for s in level.shape]
            into = lambda a: a.reshape(blocks[0], 4, blocks[1], 4, blocks[2], 4).sum(axis=(1, 3, 5))
            g.write((into(level) / np.maximum(into(there), 1.0)).astype(np.float32).tobytes())
    # ---- the walls
    faces = np.fromfile(at("shell.f32"), np.float32).reshape(-1, 19).astype(np.float64)
    charts = faces[:, 12:16].astype(int)
    size = info["atlas"]
    owner = np.full((size, size), -1)
    inner = np.zeros((size, size), bool)
    spots = np.zeros((size, size, 4), np.float32)
    for i, (row, (x, y, w, h)) in enumerate(zip(faces, charts)):
        if w <= 0:
            continue
        part = np.s_[max(y - 2, 0):y + h + 2, max(x - 2, 0):x + w + 2]
        owner[part] = i
        inner[y:y + h, x:x + w] = True
        a, b = np.meshgrid(np.clip(np.arange(max(x - 2, 0), x + w + 2) - x, 0, w - 1) / (w - 1), np.clip(np.arange(max(y - 2, 0), y + h + 2) - y, 0, h - 1) / (h - 1))
        spots[part][..., :3] = row[0:3] + row[3:6] * a[..., None] + row[6:9] * b[..., None]
        n = row[9:12]
        spots[part][..., 3] = 1 + np.argmax([n @ np.array(d) for d in pack.DIRS])
    half = size // 2
    # Four texels to one, but only those of the same face.
    corner = lambda a: a.reshape(half, 2, half, 2, *a.shape[2:]).swapaxes(1, 2).reshape(half, half, 4, *a.shape[2:])
    four, first = corner(owner), np.argmax(corner(owner) >= 0, axis=2)
    own = np.take_along_axis(four, first[..., None], 2)
    same = (four == own) & (own >= 0)
    small_owner = own[..., 0]
    sp = corner(spots)
    where = (sp * same[..., None]).sum(axis=2) / np.maximum(same.sum(axis=2), 1)[..., None]
    where[small_owner < 0] = 0
    where.astype(np.float16).tofile(at("heavens", "spots.bin"))
    with open(at("heavens", "walls.bin"), "wb") as f:
        for layer in layers[:6]:
            img = np.load(at(f"h_shell_{layer}.npy")).astype(np.float64)
            hit = corner(inner & np.isfinite(img).all(axis=-1)) & same
            small = (corner(img) * hit[..., None]).sum(axis=2) / np.maximum(hit.sum(axis=2), 1)[..., None]
            known = hit.any(axis=2)
            # A face's hidden parts, behind frames and boards, came out black: they take on what lies round them.
            for _ in range(2):
                small = pack.soften(small, known, small_owner)
            f.write(rgb9e5(pack.spread(small, known, small_owner, 8)).tobytes())
    json.dump({"layout": info["layout"], "size": half, "cells": [nx, ny, nz], "cell": grid["cell"], "origin": grid["origin"], "layers": layers,
               "directions": [list(d) for d in hd.directions()]}, open(at("heavens", "heavens.json"), "w"))
    for n in ("air.bin", "seen.bin", "walls.bin", "spots.bin"):
        print(f"{n}: {os.path.getsize(at('heavens', n)) / 1e6:.1f} MB")


def calm(a, known):
    """A little of the tracer's grain out of the air: each open cell with its open neighbours."""
    total, weight = a * 2.0, np.full(known.shape, 2.0)
    for d in pack.DIRS:
        ok = pack.step(known, d) & known
        total += pack.step(a, d) * ok[..., None] * 0.5
        weight += ok * 0.5
    return np.where(known[..., None], total / weight[..., None], a)


main()
