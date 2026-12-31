"""Lace: the cloth on the table, the throw that slid off the sofa's arm, and the
curtains. The first two really fall over boxes the size of what is under them.

  blender -b --factory-startup -P tools/models/living_lace.py

Writes assets/models/own/living/lace.glb. No maps: src/shaders/lace.gdshader
tiles lace_field and lace_edge. UV is metres of cloth; UV2 is metres along the
hem and metres in from it (the edging is drawn where that is under 0.15).
Curtains hang from y 0 (the rod), against the wall at z 0, running to +x.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_kit as kit
from home_kit import V, wob

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "models", "own", "living")
kit.reset()
MAT = bpy.data.materials.new("lace")


def hems(ob, w, d):
    """From the 0..1 of the flat sheet to metres of cloth and metres from its nearest edge."""
    me = ob.data
    uv = me.uv_layers.active
    uv.name = "UVMap"
    hem = me.uv_layers.new(name="hem")
    for p in me.polygons:
        pts = [((uv.data[i].uv.x - 0.5) * w, (uv.data[i].uv.y - 0.5) * d) for i in p.loop_indices]
        cx, cy = sum(a for a, _ in pts) / 3, sum(b for _, b in pts) / 3
        across = w / 2 - abs(cx) < d / 2 - abs(cy)      # one edge for the whole triangle
        for i, (x, y) in zip(p.loop_indices, pts):
            uv.data[i].uv = (x, y)
            hem.data[i].uv = (y, w / 2 - abs(x)) if across else (x, d / 2 - abs(y))


def cloth(name, w, d, at, solids, **kw):
    ob = kit.drape(name, MAT, w, d, at, solids, faces=0, **kw)
    hems(ob, w, d)
    return ob


def table_cloth():
    top = 0.752
    # Pulled crooked by whoever got up first, and caught on the corner of a chair.
    return cloth("table_cloth", 1.74, 1.24, (0.02, top + 0.02, 0.015), [((-0.64, 0.0, -0.40), (0.64, top, 0.40))], frames=70, turn=0.05, res=64, stiff=0.35, seed=2, soft=1)


def throw():
    arm = [((0.822, 0.0, -0.39), (0.955, 0.640, 0.40)), ((-0.2, 0.0, -0.32), (0.822, 0.50, 0.42)), ((-0.9, 0, -0.42), (0.98, 0.84, -0.22)), ((-1.5, -0.03, -1.5), (2.5, 0.0, 1.5))]
    return cloth("throw", 0.86, 0.66, (0.93, 0.67, 0.10), arm, frames=75, turn=0.35, res=46, stiff=0.25, seed=6, soft=1, start=lambda u, v: 0.02 * math.sin(u * 9) * math.cos(v * 7))


def curtain(name, wide, gathered, drop, folds, seed, lost=None, torn=None):
    """`lost`: from this share of its width on, the rings have let go. `torn`: (share, metres) a rip up from the hem."""
    nu, nv = 84, 30
    s = kit.Shape(name, ['lace'])
    top = []
    grid = []
    for i in range(nu + 1):
        u = i / nu
        col = []
        for j in range(nv + 1):
            v = j / nv
            y = v * drop
            spread = 1 + 0.16 * v ** 1.6
            phase = u * folds * math.tau
            deep = (0.020 + 0.016 * v) * (0.75 + 0.5 * wob(u * 3, 0, seed, 1.0))
            x = u * gathered * spread + 0.010 * math.sin(phase * 2 + v * 2) + 0.012 * wob(u * 4, v * 3, seed, 1.0) * v
            z = 0.045 + deep * math.cos(phase + 0.8 * math.sin(v * 2.4 + seed)) + 0.006 * wob(u * 12, v * 9, seed, 1.0)
            sag = 0.012 * (1 - math.cos(u * folds * 2 * math.tau)) * 0.5 * max(1 - v * 5, 0)
            yy = -y - sag
            if lost is not None and u > lost:          # hanging by a corner: it folds down over itself
                k = (u - lost) / (1 - lost)
                yy -= 0.62 * k ** 1.25 * drop * 0.55 * (1 - 0.35 * v)
                x -= 0.10 * k * (1 - v)
                z += 0.035 * k * math.sin(3 * k + v)
            if torn is not None:
                gap = 0.028 * max(1 - (1 - v) * drop / torn[1], 0)
                x += math.copysign(gap, u - torn[0]) if gap > 0 else 0.0
            col.append((x, yy, max(z, 0.012)))
        grid.append(col)
    uv, hem = s.uv, s.bm.loops.layers.uv.new("hem")
    vs = [[s.bm.verts.new(V(*p)) for p in col] for col in grid]
    rip = int(torn[0] * nu) if torn else -1
    twin = {}
    for i in range(nu):
        for j in range(nv):
            quad = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            corner = []
            for a, b in quad:
                if a == rip and i == rip and (1 - b / nv) * drop < torn[1]:       # the far lip of the rip
                    if (a, b) not in twin:
                        x, y, z = grid[a][b]
                        twin[(a, b)] = s.bm.verts.new(V(x + 0.05 * (1 - (1 - b / nv) * drop / torn[1]), y, z + 0.012))
                    corner.append(twin[(a, b)])
                else:
                    corner.append(vs[a][b])
            f = s.bm.faces.new(corner)
            f[s.own] = 1
            for loop, (a, b) in zip(f.loops, quad):
                loop[uv].uv = (a / nu * wide, b / nv * drop)
                loop[hem].uv = (a / nu * wide, (1 - b / nv) * drop)
    return s.finish({'lace': MAT}, 180, fix=False)


pieces = [table_cloth(), throw(), curtain("curtain_a", 0.80, 0.36, 1.92, 7.0, 1.0), curtain("curtain_b", 0.80, 0.42, 1.86, 7.0, 4.0, None, (0.42, 0.55)),
          curtain("curtain_c", 0.80, 0.40, 1.90, 7.0, 8.0, 0.52, (0.30, 0.30)),
          curtain("drape_a", 1.20, 0.36, 2.39, 6.0, 13.0, None, (0.36, 0.80)), curtain("drape_b", 1.20, 0.33, 2.40, 6.0, 21.0, 0.80, (0.55, 0.45))]
for o in pieces:
    own = o.data.attributes.get("own")
    if own:
        o.data.attributes.remove(own)
kit.export(pieces, os.path.join(OUT, "lace.glb"))
