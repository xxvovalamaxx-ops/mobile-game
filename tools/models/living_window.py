"""The apartment's windows: a box frame, two casements with glazing bars, a row of lights over
them, a stone-hard putty line, panes that are whole, cracked or gone.

  blender -b --factory-startup -P tools/models/living_window.py

Writes assets/models/own/living/window.glb: "frame_a", "glass_a" (nearly whole) and "frame_b",
"glass_b" (the one the rain comes through; its left casement has dropped). Origin: the middle of
the 1.5 by 1.7 m opening on the wall's face, +z into the room. Vertex colours as in living_shell.py.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, flat, perlin, turned           # noqa: E402

OUT = os.path.join(kit.ROOT, "assets", "models", "own", "living")
KINDS = dict(ceiling=0, paper=1, coat=2, lath=3, dark=4, board=5, plank=6, joist=7, under=8)
W, H = 0.75, 0.85
kit.reset()


def bar(b, lo, hi, own, m=None, seed=0, about=(0, 0, 0)):
    """One length of painted wood, its grain along its longest side."""
    size = np.array(hi) - np.array(lo)
    k = len(b.parts)
    b.block(lo, hi, "board", 0.0035, grain=int(np.argmax(size)), wob=0.0014, seed=seed % 90, step=0.16)
    q, t, mat, flow, _ = b.parts[k]
    if m is not None:
        q = np.array(about) + (q - np.array(about)) @ np.array(m).T
    b.parts[k] = (q, t, mat, flow, np.broadcast_to(np.array((0, 0, own, 0)), (len(q), 4)))


def pane(b, x0, y0, x1, y1, z, how, rng, m=None, about=(0, 0, 0)):
    """`how`: 0 whole, 1 cracked with a corner out, 2 a star knocked through it, 3 only teeth left in the putty."""
    g = Grid(x0, y0, x1, y1, 0.003)
    F = g.inside(0.0)
    if how:
        cx, cy = rng.uniform(x0 + 0.1, x1 - 0.1), rng.uniform(y0 + 0.12, y1 - 0.12)
        if how == 1:
            cx, cy = rng.choice([x0, x1]), rng.choice([y0, y1])
        n = 11 if how != 1 else 7
        a = np.sort(np.arange(n) / n * math.tau + rng.uniform(-0.2, 0.2, n))
        half = min(x1 - x0, y1 - y0) / 2
        r = {1: rng.uniform(0.35, 0.8, n), 2: rng.uniform(0.45, 1.0, n), 3: rng.uniform(0.75, 1.75, n)}[how] * half
        # Glass breaks in straight lines from one spoke to the next.
        px, py = cx + np.cos(a) * r, cy + np.sin(a) * r
        inside = np.zeros(g.x.shape, bool)
        d = np.full(g.x.shape, 9.0)
        for i in range(n):
            ax, ay, bx, by = px[i], py[i], px[(i + 1) % n], py[(i + 1) % n]
            inside ^= (g.y > min(ay, by)) & (g.y <= max(ay, by)) & (g.x < (g.y - ay) * (bx - ax) / (by - ay + 1e-9) + ax)
            t = np.clip(((g.x - ax) * (bx - ax) + (g.y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            d = np.minimum(d, np.hypot(g.x - ax - t * (bx - ax), g.y - ay - t * (by - ay)))
        F = np.minimum(F, np.where(inside, -d, d))
        for i in range(0, n, 2):          # cracks that run on to the frame
            q, w = np.cos(a[i]), np.sin(a[i])
            along, off = (g.x - cx) * q + (g.y - cy) * w, np.abs(-(g.x - cx) * w + (g.y - cy) * q + 0.01 * np.sin(((g.x - cx) * q + (g.y - cy) * w) * 14 + i))
            F = np.where(along > r[i] * 0.9, np.minimum(F, off - 0.0016), F)
    s = Body("s")
    s.sheet(F.astype(np.float32), g, flat((0, 0, z), (1, 0, 0), (0, 1, 0)), 0.0028, "dark", step=0.12, tol=0.0016, small=3e-4, ring=0, own=float(rng.random()), under=None, plain=True)
    for q, t, mat, flow, mask in s.parts:
        if m is not None:
            q = np.array(about) + (q - np.array(about)) @ np.array(m).T
        b.parts.append((q, t, mat, flow, mask))


def window(tag, seed, state, drop):
    """`state`: how each of the twelve panes is, row by row from the bottom left. `drop`: how far the left casement hangs."""
    rng = np.random.default_rng(seed)
    f, g = Body("frame_" + tag), Body("glass_" + tag)
    o = lambda: float(rng.random())
    # Architrave: flat boards round the opening, a bead inside, mitres that have opened.
    for lo, hi in (((-W - 0.095, -H - 0.02, 0.0), (-W + 0.004, H + 0.095, 0.026)), ((W - 0.004, -H - 0.02, 0.0), (W + 0.095, H + 0.095, 0.026)), ((-W, H - 0.004, 0.0), (W, H + 0.093, 0.0245)),
                   ((-W - 0.022, -H, 0.0), (-W + 0.012, H + 0.02, 0.040)), ((W - 0.012, -H, 0.0), (W + 0.022, H + 0.02, 0.040)), ((-W, H - 0.012, 0.0), (W, H + 0.022, 0.039)), ((-W - 0.115, H + 0.093, 0.0), (W + 0.115, H + 0.117, 0.052))):
        bar(f, lo, hi, o(), turned(0, 0, rng.normal(0, 0.0015)), int(rng.integers(90)))
    transom = 0.36
    for lo, hi in (((-0.034, -H, 0.004), (0.034, transom, 0.052)), ((-0.030, transom, 0.004), (0.030, H, 0.046)), ((-W, transom - 0.034, 0.004), (W, transom + 0.034, 0.056)), ((-W, -H, 0.004), (W, -H + 0.030, 0.050))):
        bar(f, lo, hi, o(), None, int(rng.integers(90)))
    k = 0
    for side, x0, x1 in ((0, -W + 0.012, -0.030), (1, 0.030, W - 0.012)):
        y0, y1 = -H + 0.030, transom - 0.034
        hang = turned(0, 0, -drop if side == 0 else 0.002)
        about = (x0 if side == 0 else x1, y1, 0.0)
        st, br = 0.040, 0.0105
        for lo, hi in (((x0, y0, 0.010), (x0 + st, y1, 0.042)), ((x1 - st, y0, 0.010), (x1, y1, 0.042)), ((x0 + st, y0, 0.010), (x1 - st, y0 + 0.058, 0.041)), ((x0 + st, y1 - st, 0.010), (x1 - st, y1, 0.041))):
            bar(f, lo, hi, o(), hang, int(rng.integers(90)), about)
        xm, ym = (x0 + x1) / 2, (y0 + 0.058 + y1 - st) / 2
        bar(f, (xm - br, y0 + 0.05, 0.014), (xm + br, y1 - st + 0.005, 0.036), o(), hang, 3, about)
        bar(f, (x0 + st - 0.004, ym - br, 0.014), (x1 - st + 0.004, ym + br, 0.0355), o(), hang, 5, about)
        for (a0, a1) in ((y0 + 0.058, ym - br), (ym + br, y1 - st)):
            for (c0, c1) in ((x0 + st, xm - br), (xm + br, x1 - st)):
                pane(g, c0 - 0.003, a0 - 0.003, c1 + 0.003, a1 + 0.003, 0.0165, state[k], rng, hang, about)
                k += 1
        # The stay and the turn-buckle.
        bar(f, ((x1 - 0.030) if side == 0 else (x0 + 0.010), -0.16, 0.041), ((x1 - 0.010) if side == 0 else (x0 + 0.030), -0.06, 0.049), 0.95, hang, 7, about)
    for x0, x1 in ((-W + 0.012, -0.028), (0.028, W - 0.012)):
        y0, y1, br = transom + 0.034, H - 0.012, 0.0105
        xm = (x0 + x1) / 2
        bar(f, (xm - br, y0, 0.012), (xm + br, y1, 0.035), o(), None, 11)
        for c0, c1 in ((x0, xm - br), (xm + br, x1)):
            pane(g, c0, y0, c1, y1, 0.0165, state[k], rng)
            k += 1
    return [f, g]


def balcony():
    """The door to the balcony with the window beside it: from outside left to the wall, as in the owner's picture.
    The same frame as the others' above; the door goes down to the floor, H + 0.60 below the middle."""
    rng = np.random.default_rng(63)
    f, g = Body("frame_c"), Body("glass_c")
    o = lambda: float(rng.random())
    foot, sill = -1.447, -0.700
    for lo, hi in (((-W - 0.095, foot, 0.0), (-W + 0.004, H + 0.095, 0.026)), ((W - 0.004, sill - 0.02, 0.0), (W + 0.095, H + 0.095, 0.026)), ((-W, H - 0.004, 0.0), (W, H + 0.093, 0.0245)), ((-W - 0.115, H + 0.093, 0.0), (W + 0.115, H + 0.117, 0.052)),
                   ((-W - 0.022, foot, 0.0), (-W + 0.012, H + 0.02, 0.040)), ((W - 0.012, sill, 0.0), (W + 0.022, H + 0.02, 0.040)), ((-W, H - 0.012, 0.0), (W, H + 0.022, 0.039)),
                   ((-0.030, foot, 0.002), (0.045, H, 0.054)), ((-W, foot, 0.002), (-0.03, foot + 0.022, 0.075)), ((0.045, sill, 0.002), (W, sill + 0.030, 0.050))):
        bar(f, lo, hi, o(), turned(0, 0, rng.normal(0, 0.0012)), int(rng.integers(90)))
    for x0, x1, y0, y1, st, low, state in ((-W + 0.014, -0.032, foot + 0.024, H - 0.014, 0.068, 0.150, 0), (0.047, W - 0.014, sill + 0.032, H - 0.014, 0.052, 0.062, 1)):
        hang, about = turned(0, 0, 0.0035 if state == 0 else -0.002), (x0, y1, 0.0)
        for lo, hi in (((x0, y0, 0.010), (x0 + st, y1, 0.046)), ((x1 - st, y0, 0.010), (x1, y1, 0.046)), ((x0 + st, y0, 0.010), (x1 - st, y0 + low, 0.045)), ((x0 + st, y1 - st, 0.010), (x1 - st, y1, 0.045))):
            bar(f, lo, hi, o(), hang, int(rng.integers(90)), about)
        for lo, hi in (((x0 + st, y0 + low, 0.012), (x0 + st + 0.009, y1 - st, 0.034)), ((x1 - st - 0.009, y0 + low, 0.012), (x1 - st, y1 - st, 0.034)), ((x0 + st, y0 + low, 0.012), (x1 - st, y0 + low + 0.009, 0.034)), ((x0 + st, y1 - st - 0.009, 0.012), (x1 - st, y1 - st, 0.034))):
            bar(f, lo, hi, o(), hang, int(rng.integers(90)), about)          # the beads that hold the glass
        pane(g, x0 + st - 0.003, y0 + low - 0.003, x1 - st + 0.003, y1 - st + 0.003, 0.0185, state, rng, hang, about)
        # Its handle: a plate and a lever that points down when shut.
        hx, hy = (x1 - st * 0.5 if state == 0 else x0 + st * 0.5), (-0.41 if state == 0 else -0.02)
        bar(f, (hx - 0.014, hy - 0.075, 0.044), (hx + 0.014, hy + 0.075, 0.050), 0.95, hang, 7, about)
        bar(f, (hx - 0.007, hy - 0.095, 0.074), (hx + 0.007, hy + 0.012, 0.088), 0.97, hang, 9, about)
        bar(f, (hx - 0.007, hy - 0.007, 0.048), (hx + 0.007, hy + 0.007, 0.080), 0.96, hang, 9, about)
    return [f, g]


def sill(tag, wide, seed):
    """The board under a window: a rounded nose, split along its middle, its paint standing up in flakes."""
    b = Body("sill_" + tag)
    rng = np.random.default_rng(seed)
    cut = rng.uniform(0.085, 0.135)
    for z0, z1, tip in ((0.0, cut - 0.0012, 0.0), (cut + 0.0012, 0.236, 0.006)):
        k = len(b.parts)
        b.block((-wide / 2, -0.034, z0), (wide / 2, 0.0, z1), "board", 0.007, grain=0, wob=0.0024, seed=seed, step=0.13)
        q, t, mat, flow, _ = b.parts[k]
        q = np.array((0, 0, z0)) + (q - np.array((0, 0, z0))) @ np.array(turned(tip, 0, 0)).T
        b.parts[k] = (q, t, mat, flow, np.broadcast_to(np.array((0, 0, float(rng.random()), 0)), (len(q), 4)))
    return b


bodies = [sill("wide", 1.74, 5), sill("half", 0.86, 15)] + balcony() + window("a", 31, [0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0], 0.004) + window("b", 47, [1, 2, 0, 3, 3, 0, 2, 0, 0, 2, 3, 1], 0.017)
obs = [b.bare(KINDS, 40) for b in bodies]
kit.pick(obs)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "window.glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
for ob in obs:
    print("%-8s %6d tris" % (ob.name, len(ob.data.polygons)))
