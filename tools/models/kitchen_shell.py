"""What is left of the kitchen's plaster and paint: walls and ceiling as real sheets.

  blender -b --factory-startup -P tools/models/kitchen_shell.py -- [--only walls|ceiling]

True positions in the game's metres. The flat boxes of the building stay behind them.
On every wall a coat of plaster (9 mm, blown off in places down to the laths or the
brick), and over it oil paint and skim in plates that crack, lift and curl; on the ceiling
paint in big flakes, some hanging by one edge. No atlas: src/shaders/kitchen_shell.gdshader
paints it by position, and each corner's colour says what it is (see Body.bare).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, cells, distance, fbm, flat, jag, perlin, smooth, turned   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "kitchen")
KINDS = dict(ceiling=0, paint=1, coat=2, lath=3, dark=4, board=5)
H = 3.0

kit.reset()


def hole(g, holes, grow=0.0):
    """Metres outside every opening."""
    out = np.full(g.x.shape, 9.0, np.float32)
    for x0, y0, x1, y1 in holes:
        out = np.minimum(out, np.maximum(np.maximum(x0 - grow - g.x, g.x - x1 - grow), np.maximum(y0 - grow - g.y, g.y - y1 - grow)))
    return out


def wall(name, origin, along, length, holes, seed, blown=(), torn=(), kept=(), dry=0.0, step=0.14, tol=0.0052, y0=0.0, bare=0.0, plate=0.30):
    """One wall: `origin` its left foot as you face it, `along` to the right. `blown`: plaster down
    to the laths; `torn`: paint gone; `kept`: paint that held. All (x, y, half width, half height)."""
    b = Body(name)
    at = flat(origin, along, (0, 1, 0))
    g = Grid(0.0, y0, length, H, 0.004)
    wx, wy = jag(g.x, g.y, seed, 1.0)
    whole = np.minimum(g.inside(0.0) + 0.0005, hole(g, holes))
    def ragged(cx, cy, rx, ry, k):
        r = min(rx, ry)
        return (1 - np.hypot((wx - cx) / rx, (wy - cy) / ry) + 0.75 * fbm(wx + k, wy, 0.55 / r, 4, seed + 70)) * r
    # The coat, and where it has come away from what it was thrown on.
    off = np.full(g.x.shape, -1.0, np.float32)
    for cx, cy, rx, ry in blown:
        off = np.maximum(off, ragged(cx, cy, rx, ry, cx * 3))
    swell = 0.0035 * fbm(g.x, g.y, 0.9, 3, seed + 5)
    coat = np.minimum(whole, -off)
    b.sheet(coat, g, at, 0.009, "coat", depth=lambda p: g.read(swell, p) + 0.0012 * perlin(p[:, 0] * 19, p[:, 1] * 19, seed), step=step * 2.2, tol=tol * 1.5, small=0.004, ring=0, wob=0.004)
    rng = np.random.default_rng(seed)
    for cx, cy, rx, ry in blown:
        v = np.array([(cx - rx * 1.6, cy - ry * 1.6), (cx + rx * 1.6, cy - ry * 1.6), (cx + rx * 1.6, cy + ry * 1.6), (cx - rx * 1.6, cy + ry * 1.6)])
        v = np.clip(v, (0.001, y0), (length - 0.001, H))
        b.add(at(v, np.full(4, 0.0008)), [(0, 1, 2), (0, 2, 3)], "dark", v)
        y = cy - ry * 1.55
        while y < cy + ry * 1.55:                    # laths, nailed up by eye, two of them snapped
            x0, x1 = max(cx - rx * 1.6, 0.002), min(cx + rx * 1.6, length - 0.002)
            tilt = rng.normal(0, 0.012)
            cut = x0 + (x1 - x0) * rng.uniform(0.3, 0.7) if rng.random() < 0.28 else None
            for s0, s1 in ([(x0, x1)] if cut is None else [(x0, cut - rng.uniform(0.0, 0.05)), (cut + rng.uniform(0.0, 0.07), x1)]):
                c = at(np.array([[(s0 + s1) / 2, y]]), np.array([0.0052]))[0]
                m = np.stack([np.array(along, float), np.array((0, 1.0, 0)), np.cross(along, (0, 1, 0))], 1) @ turned(0, 0, tilt + (rng.normal(0, 0.05) if cut else 0))
                hx, hy = (s1 - s0) / 2, 0.0145 + rng.uniform(-0.002, 0.002)
                k = len(b.parts)
                b.block((-hx, -hy, -0.0036), (hx, hy, 0.0036), "lath", 0.001, grain=0, wob=0.0016, seed=int(y * 900) % 97, step=0.16, mask=(0, 0, float(rng.random()), 0))
                q, t, mat, flow, mask = b.parts[k]
                b.parts[k] = (c + q @ m.T, t, mat, flow, mask)
            y += 0.0385
    # Paint and skim: continents, cracked across, every shore of them curling.
    cx_, cy_, own, crack = cells(wx, wy, plate, seed + 40)
    F = 0.030 + 0.075 * fbm(wx, wy, 1.7, 4, seed + 50) + 0.016 * fbm(wx, wy, 9, 3, seed + 51) + dry * 0.05 - bare
    F = F - 0.055 * (1 - smooth(0.0, 0.45, g.y)) - 0.03 * smooth(2.5, 3.0, g.y)
    for cx, cy, rx, ry in torn:
        F = np.minimum(F, -ragged(cx, cy, rx, ry, cx * 5) + 0.012 * fbm(wx, wy, 12, 3, seed + 52))
    for cx, cy, rx, ry in kept:
        F = np.maximum(F, ragged(cx, cy, rx, ry, cx * 7) + 0.012 * fbm(wx, wy, 12, 3, seed + 53))
    gap = 0.0016 + 0.0070 * smooth(0.45, 0.95, own)
    F = np.minimum(np.minimum(F, coat - 0.003 - 0.006 * smooth(-0.2, 0.6, fbm(wx, wy, 6, 3, seed + 54))), np.where(own > 0.35, crack - gap, 1.0))
    near = distance(F > 0, g.g, 0.10)
    loose = smooth(0.35, 0.95, own) * smooth(-0.5, 0.35, fbm(g.x, g.y, 2.3, 2, seed + 60))

    def curl(p):
        k = 1 - np.clip(g.read(near, p) / 0.055, 0, 1)
        return 0.0092 + g.read(swell, p) + 0.0008 + (0.0030 + 0.026 * g.read(loose, p)) * k ** 2.0
    b.sheet(F, g, at, 0.0024, "paint", depth=curl, step=step, tol=tol, small=0.0035, ring=0.016, own=lambda p: g.read(own, p), under=None,
            lift=lambda p: g.read(loose, p) * (1 - np.clip(g.read(near, p) / 0.055, 0, 1)), wob=0.0005)
    return b


def walls():
    out = []
    # Far wall (z 13.9), facing the door: laths above the leaning door, the window on its right half.
    out.append(wall("far_wall", (13.35, 0, 13.9), (-1, 0, 0), 4.25, [(1.17, 1.17, 2.83, 2.42), (-0.01, 1.035, 1.375, 1.503)], 11,
                    blown=[(0.66, 1.90, 0.27, 0.21), (3.63, 1.25, 0.24, 0.3)],
                    torn=[(0.90, 1.95, 0.55, 0.42), (1.25, 0.75, 0.42, 0.34), (3.35, 1.6, 0.4, 0.5), (2.05, 0.8, 0.5, 0.2)],
                    kept=[(0.53, 2.35, 0.24, 0.26), (0.97, 0.9, 0.16, 0.12), (0.5, 0.62, 0.2, 0.16), (1.7, 0.52, 0.17, 0.2), (1.15, 2.62, 0.3, 0.16), (3.3, 2.35, 0.32, 0.24), (3.75, 0.6, 0.28, 0.3), (2.6, 0.55, 0.26, 0.22)], step=0.12, bare=0.012, plate=0.40))
    # The partition above and beside the units (x 13.35), and its little end past the opening.
    out.append(wall("side_wall", (13.35, 0, 8.1), (0, 0, 1), 5.8, [(4.2, -1, 5.3, 2.1), (0.0, -1, 4.2, 1.50), (0.1, 1.49, 0.72, 2.2), (0.71, 1.66, 1.33, 2.2), (1.32, 1.49, 2.2, 2.2)], 23,
                    blown=[(3.3, 2.05, 0.2, 0.17)], torn=[(3.2, 2.0, 0.5, 0.4), (1.3, 2.62, 0.4, 0.16)], kept=[(2.7, 2.55, 0.3, 0.25), (0.6, 2.6, 0.35, 0.22), (2.45, 1.75, 0.16, 0.2), (3.75, 1.9, 0.2, 0.3)], step=0.12, bare=0.008, plate=0.38))
    # Door wall (z 8.1) seen from inside, and the west wall.
    out.append(wall("door_wall", (9.1, 0, 8.1), (1, 0, 0), 4.25, [(1.73, -1, 3.17, 2.28)], 37, blown=[(0.95, 1.1, 0.25, 0.3)], torn=[(0.85, 1.2, 0.55, 0.55), (3.6, 1.5, 0.3, 0.6)], dry=0.6, step=0.24, tol=0.0100))
    out.append(wall("west_wall", (9.1, 0, 13.9), (0, 0, -1), 5.8, [], 41, blown=[(4.55, 1.35, 0.24, 0.3)], torn=[(1.0, 0.8, 0.7, 0.5), (2.6, 2.3, 0.8, 0.35), (4.5, 1.4, 0.55, 0.65)], dry=0.4, step=0.24, tol=0.0100))
    # The pantry: drier, so more of it still holds.
    out.append(wall("pantry_east", (15.9, 0, 8.1), (0, 0, 1), 5.8, [], 53, blown=[(3.05, 0.75, 0.22, 0.26)], torn=[(2.9, 0.9, 0.55, 0.6), (4.9, 2.2, 0.5, 0.4)], dry=0.55, step=0.26, tol=0.0110))
    out.append(wall("pantry_door", (13.5, 0, 8.1), (1, 0, 0), 2.4, [], 59, torn=[(1.9, 2.5, 0.5, 0.35)], dry=0.6, step=0.26, tol=0.0110))
    out.append(wall("pantry_side", (13.45, 0, 13.9), (0, 0, -1), 5.8, [(0.5, -1, 1.6, 2.1)], 61, torn=[(3.0, 1.0, 0.7, 0.5)], dry=0.55, step=0.26, tol=0.0110))
    out.append(wall("pantry_far", (15.9, 0, 13.9), (-1, 0, 0), 2.4, [(0.72, 1.17, 2.38, 2.42)], 67, blown=[(1.45, 0.62, 0.3, 0.2)], torn=[(1.4, 0.7, 0.75, 0.42), (0.35, 2.4, 0.3, 0.4)], step=0.2, tol=0.0085))
    return out


def ceiling():
    b = Body("flakes")
    at = flat((9.1, H, 8.1), (1, 0, 0), (0, 0, 1))              # looks down
    g = Grid(0.0, 0.0, 4.25, 5.8, 0.0045)
    wx, wy = jag(g.x, g.y, 5, 0.55, 1.5)
    cx, cz, own, crack = cells(wx, wy, 0.44, 9)
    whole = g.inside(0.0) - 0.004
    F = 0.15 + 0.17 * fbm(wx, wy, 0.95, 4, 60) + 0.010 * fbm(wx, wy, 7, 3, 61)
    # Bare over the sink, where the pipe sweated, and by the window.
    for x, z, rx, rz in ((3.3, 2.1, 0.7, 0.5), (1.9, 4.9, 0.8, 0.5), (1.2, 1.4, 0.45, 0.6)):
        F = np.minimum(F, (np.hypot((wx - x) / rx, (wy - z) / rz) - 1) * min(rx, rz) + 0.012 * fbm(wx, wy, 8, 3, 62))
    F = np.minimum(np.minimum(F, whole), crack - 0.0035 - 0.012 * smooth(0.45, 1.0, own) * smooth(-0.3, 0.5, fbm(wx, wy, 3, 3, 63)))
    F = np.where(own > 0.93, -1.0, F).astype(np.float32)
    near = distance(F > 0, g.g, 0.20)
    way = own * 47.0                                             # each plate droops towards its own side
    # Half of them have let go along one side and hang by the other: flat where they hold, then steeper and steeper.
    free = smooth(0.66, 0.70, own)
    out_ = np.clip((wx - cx) * np.cos(way) + (wy - cz) * np.sin(way) + 0.13, 0, 0.5)
    hang = np.clip(out_ * 0.012 * (1 - free) + free * (0.10 + 1.5 * np.mod(own * 13.7, 1.0)) * out_ ** 1.7, 0, 0.21).astype(np.float32)
    soft = smooth(0.2, 0.8, fbm(g.x, g.y, 2.6, 2, 64))

    def droop(p):
        k = 1 - np.clip(g.read(near, p) / 0.13, 0, 1)
        return 0.002 + g.read(hang, p) + (0.0035 + 0.020 * g.read(soft, p)) * k ** 2.0
    b.sheet(F, g, at, 0.003, "ceiling", depth=droop, step=0.10, tol=0.0052, small=0.009, ring=(0.016, 0.044), own=lambda p: g.read(own, p), under="coat",
            lift=lambda p: np.clip(droop(p) / 0.08, 0, 1), wob=0.0008)
    out = [b]
    for k in range(10):
        size = float(np.random.default_rng(700 + k).uniform(0.045, 0.15))
        s = Body("slab_%d" % k)
        q = Grid(k * 1.0 - size * 1.4, -size * 1.2, k * 1.0 + size * 1.4, size * 1.2, 0.003)
        ax, ay = jag(q.x, q.y, 710 + k, 0.8, 0.5)
        F = (1 - np.maximum(np.abs(ax - k) / size, np.abs(ay) / (size * 0.75)) + 0.22 * fbm(ax, ay, 3.0 / size * 0.2, 3, 720 + k)) * size
        s.sheet(F, q, lambda p, d, k=k: np.stack([p[:, 0] - k, np.reshape(np.broadcast_to(d, (len(p),)), -1), -p[:, 1]], 1), 0.0075, "ceiling" if k % 3 else "coat", edge="coat",
                depth=lambda p: 0.0012 * perlin(p[:, 0] * 22, p[:, 1] * 22, 3), step=size * 0.9, tol=0.0045, small=2e-4, ring=0.0, own=(k * 0.37) % 1.0, wob=0.0015, plain=True)
        out.append(s)
    return out


bodies = (walls() if ONLY in ("", "walls") else [])
if bodies:
    obs = [b.bare(KINDS) for b in bodies]
    kit.pick(obs)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "walls.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
    print("total", sum(len(o.data.polygons) for o in obs), "tris walls")
if ONLY in ("", "ceiling"):
    obs = [b.bare(KINDS, 62) for b in ceiling()]
    kit.pick(obs)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "ceiling.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
    print("total", sum(len(o.data.polygons) for o in obs), "tris ceiling")
