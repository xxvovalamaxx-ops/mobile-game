"""The plaster ceilings of the kitchen, the exam room and the ward, by the corridor's own recipe.

  blender -b --factory-startup -P tools/models/room_ceilings.py -- [--room kitchen,exam,ward]

Same house, same plasterer, same leaks: battens, laths, 15 mm of plaster in plates, and on
it the paint. Two files each, in assets/models/own/<room>/:
  lid.glb     stands in for the flat ceiling. Level: nothing in it hangs more than 3 cm.
              (The ward's is ceiling.glb and hangs just under the flat one, which also covers
              the rooms next door and has to stay.)
  flakes.glb  plates of paint and skim 20 to 50 cm across that have let go along one side and
              hang 2 to 5 cm by the other. They are stiff as card: a plate tips, it does not
              drape. And `bars`, the steel of the slab where its cover has burst off.
and lid_marks.png, the stains, hairlines and grime of that lid.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import corridor_ceiling as cc                                      # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--room", default="kitchen,exam,ward")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Nobody gets his eye closer than 1.3 m to these, so an edge is one step, not two.
FINE = dict(tol=0.0078, ring=0.018, grid=0.30, rows=1, near=True, small=0.0034, coat=0.0044)
PLAIN = dict(tol=0.0090, ring=0.0, grid=0.36, rows=1, small=0.006, coat=0.0044)
WARD = dict(tol=0.0145, ring=0.0, grid=0.60, rows=1, near=True, small=0.014, coat=0.0050)

ROOMS = {
    "kitchen": dict(
        walls=(9.1, 15.9), sides=(8.1, 13.9), bays=[(9.02, 13.43), (13.40, 15.98)], detail=[FINE, PLAIN],
        spread=(9.0, 8.0, 7.0, 6.0), size=(896, 768), seed=1000,
        # Down to the laths over the sink, where the pipe sweated, and by the window; the pantry had its own leak.
        bare=[(12.55, 10.05, 0.34, 0.22), (12.25, 10.42, 0.20, 0.24), (14.75, 11.6, 0.36, 0.24), (11.05, 12.72, 0.52, 0.30)],
        burst=[3],
        # Only the paint has gone: x, z, half length, half width.
        torn=[(10.35, 9.50, 0.55, 0.42), (12.30, 10.35, 0.90, 0.60), (11.15, 12.75, 0.80, 0.55), (9.65, 11.6, 0.42, 0.60), (14.6, 11.4, 0.8, 0.55), (15.2, 9.2, 0.4, 0.5)],
        wet=[(12.6, 10.3, 0.9, 0.7, 0.9), (13.0, 12.4, 0.5, 0.9, 0.7), (11.0, 13.3, 0.9, 0.5, 0.8)],
        clear=[(11.7, 9.9, 0.16, 0.75)], flakes=24, heads=[(11.0, 12.1, 2.1, 8.0, 8.1)]),
    "exam": dict(
        walls=(0.1, 5.9), sides=(-0.8, 4.5), bays=[(0.02, 5.98)], detail=[FINE],
        spread=(0.0, -0.9, 6.0, 5.5), size=(768, 704), seed=2000,
        # The corner the rain comes in at; round the drip over the bucket only the paint has gone.
        bare=[(0.50, -0.44, 0.50, 0.32), (0.95, -0.12, 0.34, 0.24), (4.95, 3.02, 0.17, 0.13), (1.75, 0.62, 0.50, 0.30)],
        burst=[3],
        torn=[(0.80, -0.10, 1.15, 0.80), (4.90, 3.00, 0.55, 0.46), (5.45, 0.40, 0.42, 0.60), (2.30, 3.55, 0.55, 0.36), (3.05, 1.35, 0.40, 0.30)],
        wet=[(0.6, -0.4, 1.3, 1.0, 1.0), (4.9, 3.0, 0.6, 0.5, 1.0), (2.3, 3.6, 0.6, 0.5, 0.7)],
        clear=[(3.15, 1.95, 0.22, 0.22)], flakes=22, heads=[]),
    # Rain comes in by the crack (ward_roof.py), creeps to the north wall and goes down behind the first bed.
    "ward": dict(
        file="ceiling", lid=6.2 - 0.026, walls=(0.1, 5.9), sides=(-0.8, 4.5), bays=[(0.06, 5.94)], detail=[WARD],
        spread=(0.0, -0.9, 6.0, 5.5), size=(768, 704), seed=3000, crack=(3.3, 1.9),
        bare=[(4.55, -0.30, 0.52, 0.32), (1.55, 3.40, 0.32, 0.22), (1.45, 0.75, 0.46, 0.28)],
        burst=[2],
        torn=[(3.35, 1.85, 1.45, 0.95), (4.40, -0.10, 0.95, 0.75), (1.60, 3.35, 0.65, 0.45), (1.40, 0.70, 0.75, 0.50), (5.30, 3.30, 0.45, 0.60)],
        wet=[(3.3, 1.9, 1.45, 1.05, 1.0), (3.95, 0.65, 0.55, 0.75, 0.9), (4.5, -0.40, 0.75, 0.55, 1.0)],
        clear=[(4.75, 1.0, 0.12, 0.12), (3.3, 1.9, 1.0, 0.66)], flakes=20, heads=[]),
}


def crack_at(room, x, z):
    """Distance inside (+) or outside (-) the crack in the roof; ward_roof.py makes its lip, which hangs turned by 0.25."""
    dx, dz = x - room["crack"][0], z - room["crack"][1]
    c, s = math.cos(0.25), math.sin(0.25)
    return (1 - np.hypot((dx * c - dz * s) / 1.03, (dx * s + dz * c) / 0.61)) * 0.61 + 0.06 * cc.fbm(x, z, 1.8, 3, 77) + 0.07 * cc.fbm(x, z, 6.5, 3, 78)


def laths(b, L, wood):
    """Split by hand and nailed up by eye: no two as wide, none quite straight, some gone, some
    snapped and hanging by one nail. They run across the joists, over what has fallen."""
    o, rng = b["o"], np.random.default_rng(b["seed"] + 9)
    zs = np.arange(cc.Z0, cc.Z1, 0.006)
    x, end = cc.BAYS[b["k"]][0] + 0.02, cc.BAYS[b["k"]][1]
    while x < end:
        wide = rng.uniform(0.022, 0.035)
        r, skew, high = rng.random(3), rng.normal(0, 0.012), rng.normal(0, 0.0012)
        line = np.stack([x + skew * (zs - 0.5 * (cc.Z0 + cc.Z1)) + 0.004 * cc.perlin(zs * 0.9 + 40 * r[1], zs * 0 + x, 21), zs], 1)
        x += wide + rng.uniform(0.004, 0.021)
        if r[0] < 0.11:
            continue
        show = (cc.samp(b["bare"], o, line) > -0.03) & (cc.samp(b["hole"], o, line) < 0.0)
        cut = np.flatnonzero(np.diff(np.concatenate([[0], show.astype(int), [0]])))
        for a, c in zip(cut[::2], cut[1::2] - 1):
            if zs[c] - zs[a] < 0.03:
                continue
            free = [bool(cc.samp(b["hole"], o, np.array([line[max(a - 2, 0)]]))[0] > -0.005), bool(cc.samp(b["hole"], o, np.array([line[min(c + 2, len(zs) - 1)]]))[0] > -0.005)]
            parts = [(a, c, free[0], free[1])]
            if not any(free) and c - a > 40 and rng.random() < 0.30:          # it broke: two stubs, and what was between them is on the floor
                m = int(rng.uniform(a + 12, c - 12))
                w = int(rng.uniform(0, min(14, c - m - 4)))
                parts = [(a, m, False, True), (m + w, c, True, False)]
            for p, q, f0, f1 in parts:
                if q - p < 4 or (f0 and f1):
                    continue
                A, B = np.array((line[p][0], 0.0, zs[p])), np.array((line[q][0], 0.0, zs[q]))
                n = zs[q] - zs[p]
                fall = min(rng.uniform(0.0, 0.10) * n if rng.random() < 0.6 else rng.uniform(0.05, 0.2) * n, 0.026) if f0 or f1 else 0.0
                over = rng.uniform(0.0, 0.07) if (f0 or f1) and n < 0.3 else 0.0
                y = cc.LID + 0.0150 + high
                A[1], B[1] = y - (fall if f0 else 0.0), y - (fall if f1 else 0.0)
                d = cc.unit(B - A)
                A, B = A - d * (over if f0 else 0.0), B + d * (over if f1 else 0.0)
                if f0:
                    A, B, d = B, A, -d
                tp = (0.55, rng.uniform(-0.3, 0.3), rng.uniform(-0.4, 0.4), rng.uniform(-0.02, 0.02)) if f0 or f1 else None
                skip = ((0, -1), (1, 1)) if tp is not None else ((0, -1), (0, 1), (1, 1))
                cc.box(wood, (A + B) / 2, (float(np.linalg.norm(B - A)), 0.0062, wide), (float(r[1]), 0.0, 0.62, 0), uv=(r[2] * 5, x * 3 + r[0], 0),
                       turn=cc.basis(d) @ cc.rot(0, rng.normal(0, 0.05)), taper=tp, skip=skip)


def burst(room, b, L, stone, steel):
    """Where the slab behind the plaster has thrown its cover off: rust swells, the concrete lets go
    in one plate, and the net of bars it was cast round hangs in the open."""
    G, o, X, Z = cc.G, b["o"], b["X"], b["Z"]
    flat = "file" in room                 # the ward's lid hangs close under a flat slab: a shallower wound
    for i in room["burst"]:
        e = room["bare"][i]
        rng = np.random.default_rng(room["seed"] + 31 + i)
        mine = np.hypot((X - e[0]) / (e[2] * 2.4), (Z - e[1]) / (e[3] * 2.4)) < 1
        for q in room["bare"][:i] + room["bare"][i + 1:]:          # the patch next door keeps its laths
            mine &= cc.ellipse(X, Z, e) > cc.ellipse(X, Z, q)
        hole = np.where(mine, b["bare"], -1.0).astype(np.float32)
        b["hole"] = np.maximum(b["hole"], hole - 0.030)
        rough = lambda p, f, s: cc.fbm(p[:, 0], p[:, 1], f, 3, s)
        wound = hole - 0.03 + 0.06 * cc.fbm(X, Z, 4.5, 3, 95)
        deep, top = (0.0200, 0.0040) if flat else (0.060, 0.012)
        if not flat:
            soffit = np.minimum(hole + 0.22, -wound)
            cc.sheet(stone, cc.CEILING, soffit, o, lambda p: np.full(len(p), -0.034), dict(L, tol=0.010, ring=0.0, grid=0.4, small=0.004), thick=0.030,
                     colour=(float(rng.random()), 0.0, 0.42, cc.CONCRETE))
            cc.box(stone, (e[0], cc.LID + 0.088, e[1]), (e[2] * 2 + 0.7, 0.002, e[3] * 2 + 0.7), (0.3, 0, 0.1, cc.CONCRETE), skip=((1, 1), (0, 1), (0, -1), (2, 1), (2, -1)))      # or the sky shows in the chinks
        # The bed it broke from: hollows between the stones, deepest along the bars.
        F = np.minimum(hole + (0.10 if flat else 0.16), wound + (0.2 if flat else 0.05))
        cc.sheet(stone, cc.CEILING, F, o, lambda p: -deep - top * np.clip(1.3 * rough(p, 9.0, 96) + 0.5 * rough(p, 24.0, 97), -1, 1), dict(L, tol=0.02, ring=0.0, grid=0.062, small=0.01), rows=0,
                 colour=(float(rng.random()), 1.0, 0.6, cc.CONCRETE))
        p = stone.v[-1][:, [0, 2]]
        c = np.array(stone.c[-1])
        c[:, 2] = np.clip(0.68 + 0.5 * rough(p, 11.0, 98) - 0.25 * cc.smooth(0.06, -0.02, cc.samp(hole, o, p)), 0.22, 0.95)
        stone.c[-1] = c
        # The bars: cast in straight, two ways, a hand and a half apart.
        level = cc.LID + (0.0105 if flat else 0.036)
        turn = rng.normal(0, 0.035)
        for way, pitch, r in ((0, 0.135, 0.0058), (1, 0.21, 0.0046)):
            u = np.array((math.cos(turn), math.sin(turn))) if way == 0 else np.array((-math.sin(turn), math.cos(turn)))
            v = np.array((-u[1], u[0]))
            long, across = (e[2], e[3]) if way == 0 else (e[3], e[2])
            for s in np.arange(-across * 1.25, across * 1.25, pitch) + rng.uniform(0, pitch):
                s += rng.normal(0, 0.012)
                t = np.arange(-long * 1.7, long * 1.7, 0.02)
                q = np.array(e[:2]) + t[:, None] * u + s * v
                got = np.flatnonzero(cc.samp(hole, o, q) > -0.07)
                if len(got) < 8:
                    continue
                a, z = got[0], got[-1]
                k = np.unique(np.linspace(a, z, max(3, int((z - a) * 0.02 / 0.13))).astype(int))
                inside = np.clip(cc.samp(hole, o, q[k]) / 0.12, 0, 1)
                sag = (0.004 if flat else 0.016) * rng.random() ** 2
                y = level - (r * 1.8 if way else 0.0) - sag * inside + rng.normal(0, 0.0012, len(k))
                path = np.stack([q[k][:, 0], y, q[k][:, 1]], 1)
                if rng.random() < (0.42 if way else 0.30) and len(k) > 3:       # rusted through; the end has come down
                    m = len(k) // 2 + (rng.random() < 0.5)
                    keep = path[:m] if rng.random() < 0.5 else path[::-1][:m]
                    d = cc.unit(keep[-1] - keep[-2])
                    n, bend, side = rng.uniform(0.10, 0.24), rng.uniform(0.9, 1.45), rng.normal(0, 0.25)
                    out = np.array((-d[2], 0, d[0]))
                    pts = [keep[-1]]
                    for j in range(4):
                        a_ = bend * min(1.0, (j + 1) / 2.6)
                        pts.append(pts[-1] + (d * math.cos(a_) + out * side * math.sin(a_) - np.array((0, 1.0, 0)) * math.sin(a_)) * n / 4)
                    path = np.vstack([keep, pts[1:]])
                cc.rebar(steel, path, r, sides=5, ribs=False)


def plates(x, z, size, seed):
    """Cracked paint: which plate, its middle, a number of its own, and how far to the nearest crack."""
    gx, gz = np.floor(x / size), np.floor(z / size)
    d1, d2 = np.full(x.shape, 9.0, np.float32), np.full(x.shape, 9.0, np.float32)
    lab = np.zeros(x.shape, np.int64)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            h = cc._hash((gx + i).astype(np.int64), (gz + j).astype(np.int64), seed)
            d = np.hypot(x - (gx + i + 0.1 + 0.8 * cc._RA[h]) * size, z - (gz + j + 0.1 + 0.8 * cc._RB[h]) * size)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d))
            lab = np.where(m, ((gx + i).astype(np.int64) + 500) * 4096 + (gz + j).astype(np.int64) + 500, lab)
            d1 = np.where(m, d, d1)
    return lab, cc._RA[cc._hash(lab // 4096, lab % 4096, seed + 1)], (d2 - d1) * 0.5


def let_go(room, b, pile, L, count):
    """Pick the plates of paint that hang, take them off the lid, and hang them."""
    G, o, X, Z, keep = cc.G, b["o"], b["X"], b["Z"], b["keep"]
    rng = np.random.default_rng(room["seed"] + 77 + b["k"])
    wx, wz = cc.jag(X, Z, room["seed"] % 97 + 5, 0.7)
    lab, own, crack = plates(wx, wz, 0.36, room["seed"] % 89 + 3)
    b["craze"] = np.where(own > 0.62, crack - 0.0003 - 0.0036 * cc.smooth(0.4, 1.0, own) * cc.smooth(-0.3, 0.5, cc.fbm(X, Z, 3, 2, 87)), 1.0)
    held = (keep > 0) & (b["bare"] < -0.02)
    near = np.minimum(np.minimum(X - room["walls"][0], room["walls"][1] - X), np.minimum(Z - cc.WALL_N, cc.WALL_S - Z))
    for x, z, rx, rz in room["clear"]:
        near = np.minimum(near, np.maximum(np.abs(X - x) - rx, np.abs(Z - z) - rz))
    spots, shaded = [], np.zeros(X.shape, bool)
    ids, at, size = np.unique(lab, return_inverse=True, return_counts=True)
    at = at.ravel()
    share = np.bincount(at, held.ravel()) / size
    close = np.full(len(ids), 9.0)
    np.minimum.at(close, at, near.ravel())
    mx, mz = np.bincount(at, X.ravel()) / size, np.bincount(at, Z.ravel()) / size
    # Those by the wet go first, where the paint has already lost its neighbour.
    for i in range(len(ids)):
        if share[i] < 0.72 or size[i] * G * G < 0.022 or close[i] < 0.10:
            continue
        wet = max(math.exp(-max(0.0, math.hypot((mx[i] - e[0]) / e[2], (mz[i] - e[1]) / e[3]) - 1) / 0.7) for e in room["torn"] + room["bare"])
        spots.append((-(wet * 0.8 + rng.random() * 0.75), i))
    for _, i in sorted(spots)[:count]:
        mine = (lab == ids[i]) & held
        ii, jj = np.nonzero(mine)
        a0, a1, b0, b1 = max(0, ii.min() - 3), min(X.shape[0], ii.max() + 4), max(0, jj.min() - 3), min(X.shape[1], jj.max() + 4)
        w = (slice(a0, a1), slice(b0, b1))
        ow = (o[0] + a0 * G, o[1] + b0 * G)
        E = cc.edt(np.pad(mine[w], 1, constant_values=False))[1:-1, 1:-1] - 0.5 * G
        F = np.where(mine[w], E - 0.0022, -0.004)
        c = np.array([X[w][mine[w]].mean(), Z[w][mine[w]].mean()])
        # It holds on where the paint beyond it still holds.
        best, way = -9.0, None
        for a in rng.uniform(0, 0.6) + np.arange(10) * 2 * math.pi / 10:
            d = np.array([math.cos(a), math.sin(a)])
            q = cc.samp(keep, o, np.array([c + d * r for r in (0.22, 0.32)])).mean() + rng.uniform(0, 0.08)
            if q > best:
                best, way = q, d
        side = (X[w][mine[w]] - c[0]) * way[0] + (Z[w][mine[w]] - c[1]) * way[1]
        hinge, reach = np.quantile(side, 0.97), np.ptp(side)
        low = float(rng.uniform(0.028, 0.045))
        twist = float(rng.normal(0, 0.018))
        edge = np.clip(E, 0, 0.1)

        def tip(p, c=c, way=way, hinge=hinge, reach=reach, low=low, twist=twist, edge=edge, ow=ow):
            q = p - c
            t = np.clip((hinge - q @ way) / reach, 0, 1)
            across = q @ np.array([-way[1], way[0]])
            return np.clip(cc.droop(p) + 0.0100 + low * t + twist * across * t, 0.004, 0.056)

        cc.sheet(pile, cc.CEILING, F, ow, tip, L, thick=0.0120, colour=(float(rng.random()), 0, 1, cc.SKIN), rows=1, both=True, tol=L["tol"] * 0.8)
        # What hung beside it has fallen already, so it stands pale against the bare plaster.
        a0, a1, b0, b1 = max(0, a0 - 26), min(X.shape[0], a1 + 26), max(0, b0 - 26), min(X.shape[1], b1 + 26)
        w = (slice(a0, a1), slice(b0, b1))
        lost = cc.edt(~mine[w], reach=0.10) < 0.095 * np.clip(0.30 + 1.5 * cc.fbm(X[w], Z[w], 3.4, 3, 99), 0, 1)
        lost &= (X[w] - c[0]) * way[0] + (Z[w] - c[1]) * way[1] < hinge - 0.015
        keep[w] = np.where(lost, np.minimum(keep[w], -0.1), keep[w])
        keep[mine] = -0.2
        shaded |= mine
    # It is dark up behind them, and the dark reaches out from under their edges.
    b["under"] = np.maximum(shaded, 1 - cc.edt(~shaded, reach=0.05) / 0.030).clip(0, 1) if shaded.any() else np.zeros_like(X)
    b["skin"] = np.where(keep > 0, cc.edt(keep > 0, reach=0.05), -cc.edt(keep <= 0, reach=0.05))


def quarters(pile, xs, zs):
    """The same triangles in parts, by where each one lies: no seam, but the far parts can be drawn
    simpler and those behind you not at all."""
    v, n, t, c, u = np.vstack(pile.v), np.vstack(pile.n), np.vstack(pile.t), np.vstack(pile.c), np.vstack(pile.u)
    mid = v[t].mean(1)
    part = np.searchsorted(xs, mid[:, 0]) * (len(zs) + 1) + np.searchsorted(zs, mid[:, 2])
    out = []
    for k in range((len(xs) + 1) * (len(zs) + 1)):
        q = cc.Pile()
        if (part == k).any():
            used, back = np.unique(t[part == k], return_inverse=True)
            q.add(v[used], n[used], back.reshape(-1, 3), c[used], u[used])
        out.append(q)
    return out


def make_room(name):
    room = ROOMS[name]
    cc.OUT = os.path.join(HOME, "assets", "models", "own", name)
    cc.WALL_N, cc.WALL_S = room["sides"]
    cc.Z0, cc.Z1 = cc.WALL_N - 0.08, cc.WALL_S + 0.08
    cc.BAYS, cc.BEAMS, cc.HOLES, cc.BARE, cc.SKY_BAY, cc.SEED, cc.RAGGED = room["bays"], [], [], room["bare"], -1, room["seed"], 2.0
    cc.LID = room.get("lid", 3.0)
    cc.CEILING = cc.Face((0, cc.LID, 0), (1, 0, 0), (0, 0, 1))
    obs, bays, loose, steel = [], [], cc.Pile(), cc.Pile()
    for k, L in enumerate(room["detail"]):
        b = cc.bay_plates(k)
        # Paint gone and nothing else: ragged, never an oval.
        gone = cc.holes_at(b["X"], b["Z"], room["torn"], room["seed"] % 83 + 7, 1.3)
        b["keep"] = np.minimum(b["keep"] + 0.10, -gone * 1.6 + 0.09 * cc.fbm(b["X"], b["Z"], 5, 3, 88))
        if "crack" in room:
            open_ = crack_at(room, *cc.jag(b["X"], b["Z"], 33, 1.4))
            b["bare"], b["hole"] = np.maximum(b["bare"], open_), np.maximum(b["hole"], open_ + 0.05)
        let_go(room, b, loose, L, room["flakes"] if k == 0 else 4)
        plaster, timber = cc.Pile(), cc.Pile()
        if k == 0:
            burst(room, b, L, plaster, steel)
        b["laths"], b["seed"] = laths, room["seed"]
        cc.build_bay(b, L, plaster, timber)
        for x0, x1, y, za, zb in room["heads"] if k == 0 else []:
            cc.box(plaster, ((x0 + x1) / 2, y - 0.0015, (za + zb) / 2), (x1 - x0, 0.002, zb - za), (0.4, 0, 0.8, cc.CONCRETE), skip=((1, 1),))
        (x0, x1), (z0, z1) = room["bays"][k], room["sides"]
        cuts = ([(x0 + x1) / 2], [z0 + (z1 - z0) / 3, z0 + (z1 - z0) * 2 / 3]) if L is FINE else ([], [])
        for j, (p, w) in enumerate(zip(quarters(plaster, *cuts), quarters(timber, *cuts))):
            obs.append(cc.make("lid_%d%s" % (k, "abcdef"[j]) if len(cuts[0]) or k else "lid", [("plaster", p), ("timber", w)]))
        bays.append(b)
    cc.marks(bays, "lid_marks", room["spread"], room["size"], room["walls"], room["wet"], leaky=9, lines=10, piped=False)
    down = np.concatenate([np.array([q.co for q in ob.data.vertices])[:, 2] for ob in obs])
    low = cc.LID - down[down > cc.LID - 0.5].min()          # the heads of doorways do not count
    cc.export(os.path.join(cc.OUT, room.get("file", "lid") + ".glb"), obs)
    cc.export(os.path.join(cc.OUT, "flakes.glb"), [cc.make("flakes", [("plaster", loose)]), cc.make("bars", [("metal", steel)])])
    print("%s: %d triangles in all" % (name, sum(len(q.data.polygons) for q in bpy.data.objects)))
    v = np.vstack(loose.v)
    print("%s: lid hangs at most %.1f cm, flakes %.1f cm" % (name, low * 100, (cc.LID - v[:, 1].min()) * 100))


bpy.ops.wm.read_factory_settings(use_empty=True)
for which in A.room.split(","):
    make_room(which)
    for ob in list(bpy.data.objects):
        bpy.data.meshes.remove(ob.data)
