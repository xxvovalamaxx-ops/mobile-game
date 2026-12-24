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
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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


def one_air(what):
    """The light grid of one layer, ready to write, and its blocks for the eye."""
    folder, layer, draft = what
    at = lambda *n: os.path.join(folder, *n)
    nx, ny, nz = json.load(open(at("scene.json")))["grid"]["cells"]
    open_air = np.fromfile(at("open.u8"), np.uint8).reshape(nz, ny, nx).astype(bool)
    count = int(open_air.sum())
    if draft and not os.path.exists(at(f"h_air_{layer}.npy")):
        return bytes(6 * nz * ny * nx * 4), bytes(4 * int(np.prod([-(-s // 4) for s in (nz, ny, nx)])))
    px = np.load(at(f"h_air_{layer}.npy")).reshape(-1, 3)[:count * 6]
    flat = np.zeros((nz, ny, nx, 18), np.float32)
    flat[open_air] = np.minimum(px, np.percentile(px, 99.97)).reshape(count, 18)
    flat = quiet_air(flat, open_air)
    air = np.stack([pack.fill_walls(flat[..., k * 3:k * 3 + 3], open_air, d) for k, d in enumerate(pack.DIRS)])
    level = (air.mean(axis=0) @ LUM) * open_air
    pad = [(0, -s % 4) for s in level.shape]
    level, there = np.pad(level, pad), np.pad(open_air.astype(float), pad)
    blocks = [s // 4 for s in level.shape]
    into = lambda a: a.reshape(blocks[0], 4, blocks[1], 4, blocks[2], 4).sum(axis=(1, 3, 5))
    return rgbe(air, 6 if layer.startswith("sun") else 8).tobytes(), (into(level) / np.maximum(into(there), 1.0)).astype(np.float32).tobytes()


def one_wall(what):
    """The lightmap of one layer at half size."""
    folder, layer, charts, known, small_owner, small = what
    # A face's hidden parts, behind frames and boards, came out black: they take on what lies round them.
    for i, (x, y, w, h) in enumerate(charts):
        if w > 0:
            part = np.s_[y // 2:(y + h + 1) // 2, x // 2:(x + w + 1) // 2]
            mine = known[part] & (small_owner[part] == i)
            small[part] = np.where(mine[..., None], quiet(small[part] * mine[..., None], mine), small[part])
    return rgb9e5(pack.spread(small, known, small_owner, 8)).tobytes()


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
    with Pool(8) as many, open(at("heavens", "air.bin"), "wb") as f, open(at("heavens", "seen.bin"), "wb") as g:
        for air, seen in many.imap(one_air, [(folder, layer, draft) for layer in layers]):
            f.write(air)
            g.write(seen)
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
    jobs = []
    for layer in layers[:6]:
        img = np.load(at(f"h_shell_{layer}.npy")).astype(np.float64)
        hit = corner(inner & np.isfinite(img).all(axis=-1)) & same
        small = (corner(img) * hit[..., None]).sum(axis=2) / np.maximum(hit.sum(axis=2), 1)[..., None]
        jobs.append((folder, layer, charts, hit.any(axis=2), small_owner, small))
    with Pool(6) as many, open(at("heavens", "walls.bin"), "wb") as f:
        for got in many.imap(one_wall, jobs):
            f.write(got)
    json.dump({"layout": info["layout"], "size": half, "cells": [nx, ny, nz], "cell": grid["cell"], "origin": grid["origin"], "layers": layers,
               "directions": [list(d) for d in hd.directions()]}, open(at("heavens", "heavens.json"), "w"))
    for n in ("air.bin", "seen.bin", "walls.bin", "spots.bin"):
        print(f"{n}: {os.path.getsize(at('heavens', n)) / 1e6:.1f} MB")


def box(a, r):
    """Sum over a square of 2r + 1 round each point, clipped at the edges."""
    for axis in (0, 1):
        n = a.shape[axis]
        c = np.concatenate([np.zeros_like(np.take(a, [0], axis)), np.cumsum(a, axis=axis)], axis=axis)
        i = np.arange(n)
        a = np.take(c, np.minimum(i + r + 1, n), axis) - np.take(c, np.maximum(i - r, 0), axis)
    return a


def sure(err):
    return np.clip((0.22 - err) / 0.14, 0.0, 1.0)[..., None]


def quiet(img, known):
    """One face. In a dim room few rays find a texel, and most stay black though the light is there: each spot takes the mean of as
    wide a square as it needs for a sure value. Where many rays land that is the spot itself, and shadows stay sharp."""
    k = known.astype(float)
    if not known.any() or not img.any():
        return img
    lum = (img @ LUM) * k
    # The grain alone, not the light's own slopes: how much neighbours differ.
    grain = np.zeros_like(lum)
    for axis in (0, 1):
        if lum.shape[axis] > 1:
            d = np.diff(lum, axis=axis) ** 2 * 0.25
            grain += np.pad(d, [(0, 1) if i == axis else (0, 0) for i in (0, 1)]) + np.pad(d, [(1, 0) if i == axis else (0, 0) for i in (0, 1)])
    out = np.broadcast_to((img * k[..., None]).sum(axis=(0, 1)) / k.sum(), img.shape).copy()
    for r in (96, 48, 24, 12, 6, 3, 1, 0):
        if r > max(lum.shape):
            continue
        n = np.maximum(box(k, r), 1e-9)
        mean = box(img * k[..., None], r) / n[..., None]
        wide = max(r, 4)
        noise = box(grain * k, wide) / np.maximum(box(k, wide), 1e-9)
        ok = sure(np.sqrt(noise / n) / np.maximum(mean @ LUM, 1e-12)) * (n > 0.5)[..., None]
        out = out * (1 - ok) + mean * ok
    return out


def quiet_air(a, known):
    """The same for the air, all six ways at once: it spreads from open cell to open cell, never through a wall."""
    share = known[..., None].astype(float)
    ways = [(d, pack.step(known, d) & known) for d in pack.DIRS]
    weight = 1.0 + sum(ok for _, ok in ways) * 0.5
    levels, noise = [a], np.zeros(known.shape)
    lum = a.reshape(*a.shape[:3], 6, 3) @ LUM
    for d, ok in ways:
        noise += ((pack.step(lum, d) - lum) ** 2).mean(axis=-1) * ok / 12.0 * 2.0
    now, took = a, 0
    for want in (1, 2, 4, 8, 16, 32):
        while took < want:
            now = (now + sum(pack.step(now, d) * ok[..., None] * 0.5 for d, ok in ways)) / weight[..., None] * share
            noise_now = noise
            took += 1
        levels.append(now)
    for _ in range(3):
        noise = (noise + sum(pack.step(noise, d) * ok * 0.5 for d, ok in ways)) / weight
    out = levels[-1]
    for i, reach in ((5, 60.0), (4, 24.0), (3, 11.0), (2, 5.0), (1, 2.6), (0, 1.0)):
        mean = (levels[i].reshape(*a.shape[:3], 6, 3) @ LUM).mean(axis=-1)
        ok = sure(np.sqrt(noise / reach) / np.maximum(mean, 1e-12))
        out = out * (1 - ok) + levels[i] * ok
    return out


if __name__ == "__main__":
    main()
