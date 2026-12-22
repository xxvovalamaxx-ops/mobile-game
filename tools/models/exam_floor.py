"""The exam room's floor: the corridor's tiles, water, mud and leaves (corridor_floor.py), laid in another room.

    blender -b --factory-startup -P tools/models/exam_floor.py

Rain comes in at the north-west corner: there the tiles have been thrown up, bricks and plaster lie in a heap that has
turned to soil, and leaves have blown in on top. The damp runs from there to the middle; the second pool is the one
under the drip, where the bucket stands. Writes floor.glb, debris.glb and floor_map.png into assets/models/own/exam/.
"""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "corridor_floor.py"), encoding="utf8").read().replace("\r\n", "\n")
src = src[:src.index("\nholes = tiles()\n")]


def swap(old, new, times=1):
    """Another plan for the same mason. Fails loudly if the corridor's script has moved on."""
    global src
    assert src.count(old) == times, (src.count(old), old)
    src = src.replace(old, new)


def line(start, new):
    global src
    i = src.index("\n" + start) + 1
    src = src[:i] + new + src[src.index("\n", i):]


swap('MODELS = os.path.join(ROOT, "assets", "models", "own", "corridor")', 'MODELS = os.path.join(ROOT, "assets", "models", "own", "exam")')
swap('TEX = os.path.join(ROOT, "assets", "textures", "corridor_floor")', "TEX = MODELS")
swap("default_rng(1964)", "default_rng(1966)")
line("X0, X1, Z0, Z1 =", "X0, X1, Z0, Z1 = 0.0, 6.0, -0.9, 4.6")
line("NORTH, SOUTH, MIDDLE =", "NORTH, SOUTH, MIDDLE = -0.8, 4.5, 1.85\nWEST, EAST = 0.1, 5.9")
line("DOORS_N =", "DOORS_N = []")
line("DOORS_S =", "DOORS_S = [(3.5, 4.6)]")
line("PILLARS, PILLAR_WIDE", "PILLARS, PILLAR_WIDE, PILLAR_PROUD = [], 0.32, 0.16")
i, j = src.index("\nBASINS = ["), src.index("\n# Roots have come up")
src = src[:i] + """
BASINS = [(4.85, 3.05, 0.75, 0.60, 0.0110, 0.0012), (2.95, 2.55, 0.62, 0.36, 0.0080, 0.0010), (1.55, 0.35, 0.55, 0.40, 0.0095, 0.0010), (3.70, 0.85, 0.46, 0.30, 0.0065, 0.0012), (2.1, 3.6, 0.42, 0.30, 0.0055, 0.0014)]""" + src[j:]
line("HEAPS =", "HEAPS = [(0.48, -0.42, 0.62, 0.48, 0.078)]")
line("HOLLOWS =", "HOLLOWS = [(1.20, 0.02, 0.36, 0.24, 0.016)]")
line("MISSING =", "MISSING = [(2.5, -0.5), (3.2, 1.3), (0.4, 1.7), (5.5, 1.9)]")
line("SLID =", "SLID = [(1.9, 1.7, -0.06, 0.08, 7.0, 0.6, 1.5, 0.0030), (3.0, 3.4, -0.05, 0.04, -5.0, 1.1, 0.3, 0.0025), (5.2, 0.9, 0.03, 0.07, 5.0, 0.2, 1.7, 0.0030)]")
line("KEPT_CLEAR =", "KEPT_CLEAR = [(5.46, -0.45, 0.24), (4.9, 3.0, 0.18), (1.30, 0.33, 0.16)]     # scales, bucket, the lamp's foot")
swap("np.minimum(GZ - NORTH, SOUTH - GZ)", "np.minimum(np.minimum(GZ - NORTH, SOUTH - GZ), np.minimum(GX - WEST, EAST - GX))", src.count("np.minimum(GZ - NORTH, SOUTH - GZ)"))
swap("(GX > 0.12) & (GX < 15.88)", "(GX > 0.12) & (GX < 5.88)")
swap("min(max(x, 0.15), 15.85)", "min(max(x, 0.15), 5.85)")
swap("[0.03] + [0.1 + TILE * i for i in range(1, 45)] + [15.97]", "[0.03] + [0.1 + TILE * i for i in range(1, 17)] + [5.96]")
swap("range(-4, 5)", "range(-7, 8)")
swap("near = [(ex[13], ex[20], Z0, ez[4]), (ex[13], ex[20], ez[6], Z1)]", "near = [(ex[0], ex[5], Z0, ez[4])]")
swap("rects = [(5.0, 7.0, NORTH - 0.03, 5.75), (5.0, 7.0, 6.85, SOUTH + 0.03)]", "rects = [(0.06, 2.2, NORTH - 0.03, 0.9)]")
swap("((0.055, None), (0.034, rects[0]), (0.034, rects[1]))", "((0.055, None), (0.030, rects[0]))")
swap("rect or (0.05, 15.96, NORTH - 0.03, SOUTH + 0.03)", "rect or (0.06, 5.94, NORTH - 0.03, SOUTH + 0.03)")
swap("busy = 0.5 + 0.7 * smooth(1.6, 2.4, GX) * (1 - smooth(6.8, 8.2, GX))", "busy = 0.35 + 0.65 * np.exp(-(np.hypot(GX - 0.4, GZ + 0.4) / 2.2) ** 2) + 0.35 * np.exp(-(np.hypot(GX - 3.8, GZ - 4.2) / 0.8) ** 2)")
swap("w, h = 2048, 436", "w, h = 1024, 939")
swap("for m in floor_parts", "for m in floor_parts if m.count", src.count("for m in floor_parts"))
src = src.replace("max(m.arrays()[0][:, 1].max() for m in floor_parts if m.count if m.count", "max(m.arrays()[0][:, 1].max() for m in floor_parts if m.count")
exec(compile(src, "corridor_floor.py", "exec"), globals())

# How much has banked up along each wall, 0..1: the wet corner, then wherever nobody walked.
ALONG_N = [(0, 1.0), (0.9, 0.9), (1.7, 0.6), (2.8, 0.42), (3.3, 0.3), (3.5, 0.06), (4.6, 0.06), (4.75, 0.35), (5.2, 0.2), (5.9, 0.5)]
ALONG_W = [(-0.9, 1.0), (0.1, 0.85), (0.9, 0.55), (1.9, 0.36), (2.6, 0.3), (4.0, 0.25), (4.6, 0.45)]
ALONG_S = [(0, 0.45), (1.2, 0.3), (2.4, 0.42), (3.2, 0.62), (3.55, 0.5), (3.9, 0.14), (4.5, 0.05), (4.7, 0.3), (5.9, 0.6)]
ALONG_E = [(-0.9, 0.5), (0.6, 0.36), (1.8, 0.3), (3.0, 0.12), (4.0, 0.2), (4.6, 0.6)]


def bank_height(x, z):
    """Mud, plaster dust and leaf mould above the tiles. 0 = none."""
    best = np.zeros(np.shape(x))
    for table, t, d, seed in ((ALONG_N, x, z - (NORTH - 0.03), 81), (ALONG_S, x, SOUTH + 0.03 - z, 91), (ALONG_W, z, x - (WEST - 0.03), 101), (ALONG_E, z, EAST + 0.03 - x, 111)):
        much = np.interp(t, [q[0] for q in table], [q[1] for q in table])
        wide = (0.07 + 0.62 * much ** 1.4) * (1 + 0.42 * fbm(x * (0.6 if table in (ALONG_W, ALONG_E) else 1), z * (0.6 if table in (ALONG_N, ALONG_S) else 1), 0.55, 3, seed))
        k = np.clip(1 - np.maximum(d, 0) / np.maximum(wide, 0.03), 0, 1)
        best = np.maximum(best, np.where(much > 0.04, (0.006 + 0.040 * much) * k ** 1.25 * (1 + 0.55 * fbm(x, z, 0.24, 3, seed + 5)), 0))
    for b in HEAPS:
        r = radius(x, z, b, 0.30)
        best = np.maximum(best, b[4] * np.clip(1 - r / 1.55, 0, 1) ** 1.1 * (1 + 0.45 * fbm(x, z, 0.2, 3, 97)))
    for b in HOLLOWS:
        best = best * smooth(0.85, 1.35, radius(x, z, b, 0.3))
    for cx, cz, r in KEPT_CLEAR:
        best = best * (0.1 + 0.9 * smooth(0.6, 1.4, np.hypot(x - cx, z - cz) / r))
    return best


holes = tiles()
bed(holes)
print("tiles: %d pieces, %d tiles broken, %d gone" % (pieces, broken, len(holes)))
water, damp = water_maps()
banks()
leaves(1000, 0.0, 0.55)
# Bricks and plaster under the hole and under the bare laths, then what each wall has dropped at its foot.
stones([(0.55, -0.35, 0.24, 26, 0.13), (1.15, 0.15, 0.36, 16, 0.085), (1.9, -0.55, 0.3, 8, 0.07), (2.6, -0.6, 0.16, 9, 0.09), (0.30, 1.4, 0.22, 10, 0.08), (5.65, 1.15, 0.16, 11, 0.09), (4.8, 2.7, 0.42, 9, 0.045),
    (2.7, 4.3, 0.24, 8, 0.07), (5.6, 4.2, 0.2, 7, 0.07), (2.4, 2.2, 0.8, 8, 0.04)])
twigs()
leaves(900, 0.55, 1.0)
settle()
crumbs(1900)
save_map()


def pack(parts):
    out = []
    for name, mat, m in parts:
        if mat == "points":
            if len(m[0]):
                out.append((name, mat, *m, None))
        elif m.count:
            p, n, uv, col, t = m.arrays()
            out.append((name, mat, p, n, uv, col, t))
    return out


floor = pack([("floor_%d" % c, "floor", m) for c, m in enumerate(floor_parts)])
write_glb(os.path.join(MODELS, "floor.glb"), floor)
rest = pack(debris)
write_glb(os.path.join(MODELS, "debris.glb"), rest)
print("floor", sum(len(m[6]) for m in floor), "debris", {k: sum(len(m[6]) for m in rest if m[0].startswith(k) and m[6] is not None) for k in ("soil", "stones", "twigs")})
