"""The yard in front of the clinic: a path of cast slabs that roots have broken and lifted, the apron along the
wall, and the soil, moss, leaves and water that are taking them back.

    FRONT_SCANS=<folder of 2k scans> blender -b --factory-startup -P tools/models/front_ground.py [-- --maps | --mesh]

Writes assets/models/own/front/: ground.glb (the sculpted ground near and far, and points for leaves and crumbs,
read by src/world/hero_front.gd as hero_floor.gd reads the corridor's), ground_albedo.jpg, ground_normal.png,
ground_data.png (r sky it sees, g wet, over 0.75 standing water, b moss).
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_kit as kit
from front_kit import YARD, blur, smooth

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
S = kit.Sheet(4096, 2048, 0.004, (-3.7, 14.08))
x, z = S.x, S.y
rng = np.random.default_rng(29)
began = time.time()


def say(*a):
    print("%5.1f s" % (time.time() - began), *a, flush=True)


frac = lambda a: a - np.floor(a)
BIRCH = (2.2, 17.0)                       # its roots go under the path (hero_front.gd plants it)
# Water stands here: x, z, half across, half along, how deep.
POOLS = [(3.62, 16.75, 0.62, 0.30, 0.020), (5.25, 17.75, 0.75, 0.40, 0.022), (4.55, 19.1, 0.5, 0.26, 0.016), (6.35, 14.85, 0.42, 0.24, 0.022), (3.2, 18.6, 0.5, 0.34, 0.018), (6.6, 19.6, 0.7, 0.4, 0.018)]
LEVEL = YARD + 0.0085

# ================================================================ what lies where

slow = S.noise(1.6, 0.08, 1, slope=0.8)
grain = S.noise(0.14, 0.008, 2, slope=0.5)
spots = S.noise(0.4, 0.012, 3, slope=0.6)
v1, e1, mx, mz = S.cells(0.72, 11, 0.055, middles=True)
v2, e2 = S.cells(0.33, 12, 0.05)
r1, r2, r3 = frac(v1 * 137.13), frac(v1 * 911.7), frac(v1 * 377.9)
mid_line = lambda zz: 4.5 + 0.14 * np.sin(zz * 0.9 + 1.0)
half_at = lambda zz: 1.45 + 0.22 * np.sin(zz * 1.3) + 0.25 * smooth(zz, 19.0, 22.0)
half = half_at(z)
on_path = (np.abs(mx - mid_line(mz)) < half_at(mz) + (r1 - 0.5) * 0.7) & (mz > 15.25)
apron = (mz < 14.98 + (r2 - 0.5) * 0.25) & (mx > -0.3) & (np.abs(mx - 4.5) > 1.65)
there = (on_path & (v1 < 0.955)) | (apron & (v1 < 0.80))
broken = r3 > 0.52                                # these are in pieces
ragged = 0.0035 * S.noise(0.10, 0.006, 6, slope=0.5)          # a broken edge crumbles
e = np.where(broken, np.minimum(e1, e2), e1) + ragged
gap = 0.0030 + 0.009 * smooth(slow, -0.2, 1.8) + 0.007 * smooth(spots, 0.4, 1.6)
P = np.where(there, e - gap, -np.maximum(gap - e, 0.004)).astype(np.float32)
P = np.where(there & broken & (v2 > 0.93), -0.01, P)       # a piece has gone
say("slabs cover %.2f" % (P > 0).mean())

off = np.abs(x - mid_line(z)) - half              # metres outside the path
r_tree = np.hypot(x - BIRCH[0], z - BIRCH[1])
lift = 0.055 * np.exp(-(r_tree / 0.75) ** 2)
s4 = v2 * 71.3
slab_h = YARD + 0.021 + (r1 - 0.5) * 0.013 + np.clip((x - mx) * (r2 - 0.5) + (z - mz) * (r3 - 0.5), -0.4, 0.4) * 0.042
slab_h = slab_h + broken * (frac(s4) - 0.5) * 0.008 + 0.0022 * slow * 0.5 - 0.007 * np.exp(-np.maximum(P, 0) / 0.010) * (0.6 + 0.4 * smooth(grain, -1, 1)) + 0.0007 * grain
bank = 0.075 * np.exp(-np.maximum(z - 14.12, 0) / 0.30) * smooth(np.abs(x - 4.5), 1.6, 1.9) * (0.6 + 0.5 * smooth(slow, -1, 1)) + 0.026 * smooth(off, 0.3, 1.8) * smooth(slow + 0.3, -1, 1)
soil_h = YARD + 0.004 + bank + 0.006 * slow * 0.6 + 0.0035 * spots * 0.6 + 0.0014 * grain
moss_n = S.noise(0.75, 0.02, 5, slope=0.7)
corner = smooth(np.abs(x - 4.5), 0.9, 1.6)
mossy = smooth(0.50 * moss_n + 0.28 * spots + 0.80 * np.exp(-np.abs(P) / 0.022) + 0.30 * smooth(off, -0.5, 0.1) * smooth(off, 0.8, 0.2) - 0.45 * smooth(off, 0.2, 0.9) + 0.5 * np.exp(-np.maximum(z - 14.1, 0) / 0.5) * corner - 0.25 * (P > 0) - 0.35 * np.exp(-((x - 4.5) / 0.5) ** 2), 0.55, 1.05)
joint = np.clip(-P, 0, 0.02) / 0.02
soil_h = np.where(on_path | apron, np.minimum(soil_h + bank * 0, slab_h - 0.004 - 0.016 * joint), soil_h)
h = np.where(P > 0, slab_h, soil_h) + lift + mossy * (0.004 + 0.010 * smooth(-P, -0.004, 0.01))
dip = np.zeros_like(h)
wobble = np.maximum(1 + 0.22 * slow + 0.10 * spots, 0.25)
for cx, cz, a, b, deep in POOLS:
    dip = np.maximum(dip, deep * np.exp(-((((x - cx) / a) ** 2 + ((z - cz) / b) ** 2) * wobble) ** 1.4 * 1.6))
h = (h - dip * 1.35).astype(np.float32)
water = smooth(LEVEL - h, 0.0, 0.0035) * (dip > 0.0035)
near_water = np.clip(blur((water > 0.5).astype(np.float32), 22) * 2.2, 0, 1)
say("heights, water %.3f" % (water > 0.5).mean())

# ================================================================ pictures

def colour():
    conc, ch = kit.scan("concrete_floor_damaged_01")
    crack_c, kh = kit.scan("cracked_concrete_02")
    leaf_c, lh = kit.scan("leaves_forest_ground")
    mud_c, _ = kit.scan("mud_forest")
    moss_c, mh = kit.scan("concrete_moss", 1024)
    say("scans")
    m = lambda c: c / c.mean((0, 1))
    v = lambda r, g, b: np.array([r, g, b], np.float32)
    mix = lambda a, b, t: a + (b - a) * t[..., None]
    gray = lambda a, k: a.mean(-1, keepdims=True) * (1 - k) + a * k
    # The slabs: each its own mix, worn pale in the middle of the way, green and black at the edges.
    pat = np.clip(S.tile(gray(m(conc), 0.3), 2.6, (0.4, 0.2)), 0.25, 2.0) ** 0.8 * np.clip(S.tile(gray(m(crack_c), 0.3), 1.7, (0.9, 0.5)), 0.3, 1.9) ** 0.7
    worn = np.exp(-((x - mid_line(z)) / 0.95) ** 2)
    stone = mix(np.broadcast_to(v(0.082, 0.074, 0.055), (S.h, S.w, 3)), v(0.172, 0.155, 0.116), np.clip(0.25 + 0.45 * worn + 0.5 * (r1 - 0.5) + 0.16 * spots, 0, 1)) * pat
    lichen = smooth(S.noise(0.10, 0.01, 7, slope=0.4) + 0.4 * moss_n, 1.5, 2.1)
    stone = mix(stone, v(0.30, 0.30, 0.235), 0.45 * lichen)
    film = smooth(0.5 * moss_n + 0.35 * spots + 0.6 * (1 - worn) + 0.6 * np.exp(-np.maximum(P, 0) / 0.05), 0.25, 1.35)
    stone = mix(stone, stone * v(0.46, 0.49, 0.25) + v(0.008, 0.010, 0.002), 0.8 * film)
    stone = stone * (1 - 0.5 * np.exp(-np.maximum(P, 0) / 0.007))[..., None]
    # Off them: black soil, and the leaves of many autumns pressed into it.
    leaf = S.tile(leaf_c, 2.3, (0, 0))
    leaf2 = S.tile(leaf_c, 1.9, (0.77, 0.31), True)
    pick = smooth(S.noise(0.5, 0.06, 8), -0.3, 0.3)[..., None]
    leaf = gray(leaf * (1 - pick) + leaf2 * pick, 0.62) * v(0.52, 0.55, 0.62) * (0.62 + 0.45 * smooth(slow, -1.2, 1.2))[..., None]
    soil = gray(S.tile(mud_c, 1.6, (0.1, 0.3)), 0.7) * v(0.95, 1.05, 1.3) + v(0.006, 0.005, 0.003)
    cover = smooth(0.45 * slow + 0.5 * spots + 1.1 * smooth(off, -0.1, 0.7) - 0.9 * smooth(0.02, 0.0, 0.1) + 0.6 * np.exp(-np.maximum(z - 14.1, 0) / 0.4) * corner, 0.25, 0.9)
    earth = mix(soil, leaf, cover)
    col = mix(earth, stone, smooth(P, -0.0015, 0.0015))
    # Dirt washed over the edges of the slabs, and lying in what is chipped.
    silt = smooth(0.7 * slow + 0.55 * spots + 0.9 * smooth(off, -0.55, 0.0) + 0.6 * near_water - 0.35 * grain, 0.35, 1.35) * (P > 0)
    col = mix(col, earth * 0.8 + 0.2 * stone, 0.85 * silt)
    mt = np.clip(S.tile(gray(m(moss_c), 0.0)[..., 0], 0.42), 0.2, 2.6)
    lush = mix(np.broadcast_to(v(0.028, 0.031, 0.011), (S.h, S.w, 3)), v(0.080, 0.074, 0.026), smooth(S.noise(0.5, 0.02, 9), -0.8, 1.1))
    col = mix(col, lush * mt[..., None] * (0.55 + 0.9 * smooth(S.tile(mh, 0.42), -0.25, 0.25))[..., None], smooth(mossy, 0.25, 0.75))
    damp = np.clip(0.35 * smooth(slow, -0.8, 1.0) + 0.75 * near_water + 0.25 * smooth(spots, 0, 1.5) + 0.3 * (P < 0), 0, 1)
    col = col * (1 - 0.48 * damp * (1 - water))[..., None]
    # A rim of fine silt and dead stuff where each pool shrinks.
    rim = smooth(LEVEL - h, -0.0045, -0.0008) * smooth(LEVEL - h, 0.003, 0.0) * (dip > 0.002)
    col = mix(col, v(0.050, 0.040, 0.026), 0.55 * rim)
    a = np.clip((blur(h, 5) - h) / 0.010, 0, 1) * 0.55 + np.clip((blur(h, 16) - h) / 0.020, 0, 1) * 0.35
    col = col * (1 - a * (1 - water))[..., None]
    return col, damp


def maps():
    col, damp = colour()
    say("colour", col.reshape(-1, 3).mean(0).round(3))
    kit.write_jpg(os.path.join(kit.OUT, "ground_albedo.jpg"), kit.to_srgb(col), 2)
    gx, gz = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * S.cell), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * S.cell)
    ln = np.sqrt(1 + gx * gx + gz * gz)
    kit.write_png(os.path.join(kit.OUT, "ground_normal.png"), np.stack([-gx / ln * 0.5 + 0.5, -gz / ln * 0.5 + 0.5, 1 / ln * 0.5 + 0.5], -1))
    k = 16
    px, pz = np.meshgrid(x[0, k // 2::k], z[k // 2::k, 0])
    pts = np.stack([px.ravel(), np.full(px.size, YARD + 0.02), pz.ravel()], 1)
    boxes = [((-0.1, -1.0, -1.0), (16.1, 6.6, 14.1)), kit.CANOPY, kit.EAVES] + kit.CHEEKS + [((3.12, -0.4, 14.1), (5.88, 0.0, 15.0)), ((3.12, -0.4, 14.9), (5.88, -0.09, 15.36)), ((9.0, 0, 14.1), (11.4, 6.0, 14.35))]
    sees = kit.sky(pts, np.broadcast_to([0, 1.0, 0], pts.shape), boxes).reshape(px.shape)
    sees = sees * (1 - 0.35 * np.exp(-(np.hypot(px - BIRCH[0], pz - BIRCH[1]) / 0.35) ** 2))
    half_ = lambda a: a.reshape(S.h // 2, 2, S.w // 2, 2).mean((1, 3))
    big = np.repeat(np.repeat(sees, k // 2, 0), k // 2, 1)
    big = blur(big.astype(np.float32), 4.0)
    wet = np.where(water > 0.02, 0.62 + 0.38 * water, 0.6 * damp)
    kit.write_png(os.path.join(kit.OUT, "ground_data.png"), np.stack([big, half_(wet), half_(mossy * (1 - water))], -1))
    for name, normal in (("ground_albedo.jpg", False), ("ground_normal.png", True), ("ground_data.png", False)):
        kit.stub(os.path.join(kit.OUT, name), normal)
    say("maps")


# ================================================================ mesh

top = np.maximum(h, LEVEL * (dip > 0.0035) + (YARD - 0.004) * (dip <= 0.0035)).astype(np.float32)


def at(field, px, pz):
    i = np.clip(((px - S.lo[0]) / S.cell).astype(int), 0, S.w - 1)
    j = np.clip(((pz - S.lo[1]) / S.cell).astype(int), 0, S.h - 1)
    return field[j, i]


def rows(gap_, off_, least):
    m = blur(P, 0.8)
    m[0], m[-1], m[:, 0], m[:, -1] = -1, -1, -1, -1
    up, down = [], []
    for c in kit.contours(m):
        if kit.area(c) * S.cell ** 2 < least and kit.area(c) * S.cell ** 2 > -least:
            continue
        c = c * S.cell + np.array(S.lo) + S.cell * 0.5
        d = np.hypot(*(np.roll(c, -1, 0) - c).T)
        run = np.concatenate([[0], np.cumsum(d)])
        s = np.linspace(0, run[-1], max(int(run[-1] / gap_), 4), endpoint=False)
        cc = np.concatenate([c, c[:1]])
        q = np.stack([np.interp(s, run, cc[:, 0]), np.interp(s, run, cc[:, 1])], 1)
        t = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        t /= np.maximum(np.hypot(t[:, 0], t[:, 1])[:, None], 1e-9)
        nrm = np.stack([-t[:, 1], t[:, 0]], 1)
        up.append(q + nrm * off_)
        down.append(q - nrm * off_)
    return np.concatenate(up), np.concatenate(down)


XC, ZC = [-3.7, 2.0, 7.0, 12.684], [14.1, 16.1, 18.1, 20.1, 22.27]


def mesh():
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    out = []
    soft_slab, soft_soil = blur(np.where(P > 0, top, slab_h + lift), 1.5), blur(np.where(P > 0, np.minimum(top, slab_h - 0.02), top), 1.5)
    soft = blur(top, 2.5)
    for lod, (gap_, off_, step, least) in {"near": (0.020, 0.0045, 0.075, 0.0008), "far": (0.055, 0.007, 0.26, 0.004)}.items():
        a, b = rows(gap_, off_, least)
        g = np.stack(np.meshgrid(np.arange(-3.7, 12.7, step), np.arange(14.1, 22.3, step)), -1).reshape(-1, 2)
        g = g + np.random.default_rng(5).uniform(-0.3, 0.3, g.shape) * step
        g = g[np.abs(at(P, *g.T)) > min(0.012, step * 0.2)]
        pts = np.concatenate([a, b, g])
        hh = np.concatenate([at(soft_slab, *a.T), at(soft_soil, *b.T), at(soft, *g.T)])
        total = 0
        for i in range(len(XC) - 1):
            for j in range(len(ZC) - 1):
                x0, x1, z0, z1 = XC[i], XC[i + 1], ZC[j], ZC[j + 1]
                k = (pts[:, 0] > x0 + 0.004) & (pts[:, 0] < x1 - 0.004) & (pts[:, 1] > z0 + 0.004) & (pts[:, 1] < z1 - 0.004)
                n0 = 0.10 if lod == "near" else 0.26
                sx, sz = np.linspace(x0, x1, int((x1 - x0) / n0) + 1), np.linspace(z0, z1, int((z1 - z0) / n0) + 1)
                ring = np.concatenate([np.stack([sx, 0 * sx + z0], 1), np.stack([sx, 0 * sx + z1], 1), np.stack([0 * sz + x0, sz], 1)[1:-1], np.stack([0 * sz + x1, sz], 1)[1:-1]])
                q = np.concatenate([pts[k], ring])
                qh = np.concatenate([hh[k], at(soft, *ring.T)])
                v, _e, f, ov, _a, _b = delaunay_2d_cdt([Vector(p) for p in q.tolist()], [], [], 0, 1e-5, True)
                vv = np.array([(p.x, p.y) for p in v])
                vh = np.array([qh[o[0]] for o in ov])
                t = np.array(f, np.int64).reshape(-1, 3)[:, ::-1]
                m = kit.Mesh()
                m.add(np.stack([vv[:, 0], vh, vv[:, 1]], 1), (0, 1, 0), (0, 0, 0, 1), t)
                out.append(("%s_%d_%d" % (lod, i, j), "ground", m))
                total += len(t)
        say(lod, total, "triangles")
    m = kit.Mesh()
    y = YARD - 0.006
    for x0, x1, z0, z1 in ((-30, 46, 14.1, 46), (-30, -0.1, -16, 14.1), (16.1, 46, -16, 14.1)):
        m.add([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, 1, 0), (0, 0, 0, 1), [(0, 2, 1), (0, 3, 2)])
    out.append(("forest", "forest", m))
    return out


# ================================================================ what lies on it

KINDS = [(0.20, 0.080), (0.22, 0.078), (0.26, 0.056), (0.14, 0.082), (0.04, 0.095), (0.08, 0.078), (0.03, 0.078), (0.05, 0.105)]      # as corridor_floor.py, more birch and lime out here
STEPS = [((3.14, 14.1), (5.86, 14.99), 0.006), ((3.12, 14.99), (5.88, 15.35), -0.083)]


def ground_y(px, pz):
    y = at(blur(top, 2), px, pz)
    for (x0, z0), (x1, z1), hh in STEPS:
        y = np.where((px > x0) & (px < x1) & (pz > z0) & (pz < z1), hh, y)
    return y


def scatter(want, count):
    c = np.cumsum(want.ravel().astype(np.float64))
    k = np.searchsorted(c, rng.uniform(0, c[-1], count))
    j, i = np.unravel_index(np.minimum(k, want.size - 1), want.shape)
    return S.lo[0] + (i + rng.random(count)) * S.cell, S.lo[1] + (j + rng.random(count)) * S.cell


def loose():
    kerb = np.exp(-np.maximum(np.minimum(np.abs(x - 2.84), np.abs(x - 6.16)), 0) / 0.16) * (z < 15.6)
    on_steps = ((np.abs(x - 4.5) < 1.36) & (z < 15.36)).astype(np.float32)
    wall_ = np.exp(-np.maximum(z - 14.1, 0) / 0.28) * smooth(np.abs(x - 4.5), 1.62, 1.7)
    clump = np.clip(0.55 + 0.6 * slow + 0.35 * spots, 0.03, 2.2)
    want = 0.30 * smooth(off, -0.8, 0.2) * clump + 0.10 * clump ** 2 + 0.55 * kerb * clump + 1.0 * wall_ * clump + 0.25 * np.exp(-np.abs(P) / 0.012) * clump
    want = np.where(on_steps > 0, 0.26 * clump * (0.3 + smooth(np.abs(x - 4.5), 0.6, 1.3)) + 0.9 * np.exp(-np.abs(z - 15.04) / 0.05) * smooth(np.abs(x - 4.5), 0.5, 1.2) + 1.2 * np.exp(-(1.36 - np.abs(x - 4.5)) / 0.10), want)
    want = want * ~((np.abs(np.abs(x - 4.5) - 1.5) < 0.17) & (z < 15.55)) * (0.35 + 0.65 * smooth(21.5 - z, 0, 2)) * (0.3 + 0.7 * smooth(9.5 - np.abs(x - 4.5), 0, 3)) * (1 - 0.6 * water)
    parts = []
    count = 7000
    px, pz = scatter(want, count)
    y = ground_y(px, pz)
    kinds = rng.choice(8, count, p=np.array([k[0] for k in KINDS]) / sum(k[0] for k in KINDS))
    size = np.array([k[1] for k in KINDS])[kinds] * rng.uniform(0.7, 1.2, count)
    e_ = 0.012
    slope = np.stack([(ground_y(px + e_, pz) - ground_y(px - e_, pz)) / (2 * e_), (ground_y(px, pz + e_) - ground_y(px, pz - e_)) / (2 * e_)], 1)
    afloat = at(water, px, pz) > 0.5
    lean = rng.normal(0, 0.16, (count, 2)) * ~afloat[:, None]
    slope = np.clip(slope, -0.5, 0.5) + lean
    nor = np.stack([-slope[:, 0], np.ones(count), -slope[:, 1]], 1)
    nor /= np.linalg.norm(nor, axis=1, keepdims=True)
    y = y + 0.0025 + np.abs(lean).max(1) * size * 0.2 + rng.random(count) * 0.004 - afloat * 0.003
    wet = np.clip(np.where(afloat, 1.0, rng.beta(2.2, 1.6, count)), 0, 1)
    curl = np.clip(rng.normal(0.25, 0.8, count), -1.1, 2.0) * (1 - 0.6 * wet)
    fold = np.abs(rng.normal(0.3, 0.28, count)) * (1 - 0.5 * wet)
    down = (rng.random(count) < 0.38).astype(float)
    flag = np.round(wet * 7) + 8 * down
    uv = np.stack([flag + rng.uniform(0, 0.999, count), size], 1)
    lit = kit.sky(np.stack([px, y, pz], 1), np.broadcast_to([0, 1.0, 0], (count, 3)), [((-0.1, -1.0, -1.0), (16.1, 6.6, 14.1)), kit.CANOPY] + kit.CHEEKS, 0.03)
    col = np.stack([kinds / 8 + 1 / 16, (np.clip(curl, -1.5, 2.5) + 1.5) / 4, np.minimum(fold, 1.2) / 1.2, lit * rng.uniform(0.7, 1.0, count)], 1)
    for c in range(4):
        k = np.clip(((px + 3.7) // 4.1).astype(int), 0, 3) == c
        m = kit.Mesh()
        m.add(np.stack([px, y, pz], 1)[k], nor[k], col[k], np.zeros((0, 3)), uv[k])
        parts.append(("leaves_%d" % c, "points", m))
    # Crumbs: render and concrete shed by the wall, the canopy's corner and the slabs; grit in the joints.
    want = 0.8 * np.exp(-np.maximum(z - 14.1, 0) / 0.16) * (0.4 + np.clip(slow, 0, 2)) * smooth(np.abs(x - 4.5), 1.62, 1.7) + 0.9 * np.exp(-(((x - 6.35) / 0.5) ** 2 + ((z - 15.6) / 0.45) ** 2)) + 0.35 * np.exp(-np.abs(P) / 0.008) * (P < 0.004) + 0.012
    want = want + 0.5 * on_steps * np.exp(-(1.36 - np.abs(x - 4.5)) / 0.15) + 0.6 * np.exp(-(((x - 3.0) / 0.35) ** 2 + ((z - 14.3) / 0.3) ** 2))
    count = 1100
    px, pz = scatter(want * (1 - water), count)
    size = 0.005 + 0.055 * rng.random(count) ** 4.5
    kind = rng.choice([0, 2], count, p=[0.45, 0.55])
    squash = rng.uniform(0.4, 0.85, count)
    y = ground_y(px, pz) + size * squash * 0.22
    tilt = rng.normal(0, 0.2, (count, 2))
    nor = np.stack([tilt[:, 0], np.ones(count), tilt[:, 1]], 1)
    nor /= np.linalg.norm(nor, axis=1, keepdims=True)
    lit = kit.sky(np.stack([px, y, pz], 1), np.broadcast_to([0, 1.0, 0], (count, 3)), [((-0.1, -1.0, -1.0), (16.1, 6.6, 14.1)), kit.CANOPY] + kit.CHEEKS, 0.03)
    col = np.stack([kind / 3 + 1 / 6, squash, rng.random(count), lit], 1)
    m = kit.Mesh()
    m.add(np.stack([px, y, pz], 1), nor, col, np.zeros((0, 3)), np.stack([rng.random(count), size], 1))
    parts.append(("crumbs_0", "points", m))
    # Twigs and a few boughs the last storm brought down.
    m = kit.Mesh()
    want = 0.25 * smooth(off, -0.9, 0.2) + 0.03 + 0.4 * np.exp(-(r_tree / 1.1) ** 2) + 0.3 * np.exp(-np.maximum(z - 14.1, 0) / 0.3)
    want = want * ((z > 15.6) | (np.abs(x - 4.5) > 1.7))
    px, pz = scatter(want, 130)
    for k in range(len(px)):
        long = 0.10 + 0.9 * rng.random() ** 2.6
        r = 0.0016 + 0.0075 * long * rng.uniform(0.5, 1.0)

        def twig(ax, az, a, long, r, level, up=0.0):
            n = max(int(long / 0.035), 4)
            turn = np.cumsum(rng.normal(0, 0.16, n)) + a
            qx, qz = ax + np.cumsum(np.cos(turn)) * long / n, az + np.cumsum(np.sin(turn)) * long / n
            keep = (qx > S.lo[0]) & (qx < 12.6) & (qz > 14.13) & (qz < 22.2) & ((np.abs(qx - 4.5) > 1.7) | (qz > 15.5))
            if keep.sum() < 4 or not keep.all():
                return
            rad = np.linspace(r, r * 0.35, n)
            qy = kit.blur1(ground_y(qx, qz), 1) + rad * 0.8 + 0.004 + up * np.abs(np.sin(np.linspace(0, 3, n))) * long * 0.08
            p, nn, t, uv = kit.tube(np.stack([qx, qy, qz], 1), rad, 5 if r > 0.004 else 4)
            tone = rng.uniform(0.55, 1.0)
            m.add(p, nn, (0.35, 0.6, 0.0, 0.85 * tone), t, uv)
            if level < 2:
                for _ in range(rng.poisson(1.6 * long / 0.35)):
                    i = rng.integers(1, n - 1)
                    twig(qx[i], qz[i], turn[i] + rng.choice([-1, 1]) * rng.uniform(0.4, 1.0), long * rng.uniform(0.25, 0.55), rad[i] * 0.65, level + 1, up)
        twig(px[k], pz[k], rng.uniform(0, 6.28), long, r, 0, rng.random())
    parts.append(("twigs", "twigs", m))
    say("loose: twigs", m.tris())
    return parts


if __name__ == "__main__":
    if "--mesh" not in ARGS:
        maps()
    if "--maps" not in ARGS:
        got = mesh() + loose()
        kit.write_glb(os.path.join(kit.OUT, "ground.glb"), got, [p[0] for p in got if p[1] == "points"])
    say("done")
