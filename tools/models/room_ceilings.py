"""The plaster ceilings of the kitchen and the exam room, by the corridor's own recipe.

  blender -b --factory-startup -P tools/models/room_ceilings.py -- [--room kitchen,exam]

Same house, same plasterer, same leaks: battens, laths, 15 mm of plaster in plates, and on
it the paint. Two files each, in assets/models/own/<room>/:
  lid.glb     stands in for the flat ceiling. Level: nothing in it hangs more than 3 cm.
  flakes.glb  plates of paint 20 to 50 cm across that have let go along one side and hang
              2 to 5 cm by the other. Paint on fifty years of distemper is stiff as card:
              a plate tips, it does not drape.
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
ap.add_argument("--room", default="kitchen,exam")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Nobody gets his eye closer than 1.3 m to these, so an edge is one step, not two.
FINE = dict(tol=0.0064, ring=0.018, grid=0.28, rows=1, near=True, small=0.0028)
PLAIN = dict(tol=0.0080, ring=0.0, grid=0.34, rows=1, small=0.005)

ROOMS = {
    "kitchen": dict(
        walls=(9.1, 15.9), sides=(8.1, 13.9), bays=[(9.02, 13.43), (13.40, 15.98)], detail=[FINE, PLAIN],
        spread=(9.0, 8.0, 7.0, 6.0), size=(896, 768), seed=1000,
        # Down to the laths over the sink, where the pipe sweated, and by the window; the pantry had its own leak.
        bare=[(12.55, 10.05, 0.34, 0.22), (12.25, 10.42, 0.20, 0.24), (10.95, 13.10, 0.32, 0.17), (11.32, 12.92, 0.16, 0.20), (14.75, 11.6, 0.36, 0.24)],
        # Only the paint has gone: x, z, half length, half width.
        torn=[(10.35, 9.50, 0.55, 0.42), (12.30, 10.35, 0.90, 0.60), (11.15, 12.75, 0.80, 0.55), (9.65, 11.6, 0.42, 0.60), (14.6, 11.4, 0.8, 0.55), (15.2, 9.2, 0.4, 0.5)],
        wet=[(12.6, 10.3, 0.9, 0.7, 0.9), (13.0, 12.4, 0.5, 0.9, 0.7), (11.0, 13.3, 0.9, 0.5, 0.8)],
        clear=[(11.7, 9.9, 0.16, 0.75)], flakes=17, heads=[(11.0, 12.1, 2.1, 8.0, 8.1)]),
    "exam": dict(
        walls=(0.1, 5.9), sides=(-0.8, 4.5), bays=[(0.02, 5.98)], detail=[FINE],
        spread=(0.0, -0.9, 6.0, 5.5), size=(768, 704), seed=2000,
        # The corner the rain comes in at; round the drip over the bucket only the paint has gone.
        bare=[(0.50, -0.44, 0.50, 0.32), (0.95, -0.12, 0.34, 0.24), (1.52, 0.30, 0.26, 0.17), (4.95, 3.02, 0.17, 0.13)],
        torn=[(0.80, -0.10, 1.15, 0.80), (4.90, 3.00, 0.55, 0.46), (5.45, 0.40, 0.42, 0.60), (2.30, 3.55, 0.55, 0.36), (3.05, 1.35, 0.40, 0.30)],
        wet=[(0.6, -0.4, 1.3, 1.0, 1.0), (4.9, 3.0, 0.6, 0.5, 1.0), (2.3, 3.6, 0.6, 0.5, 0.7)],
        clear=[(3.15, 1.95, 0.22, 0.22)], flakes=15, heads=[]),
}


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
        low = float(rng.uniform(0.020, 0.047))
        twist = float(rng.normal(0, 0.018))
        edge = np.clip(E, 0, 0.1)

        def tip(p, c=c, way=way, hinge=hinge, reach=reach, low=low, twist=twist, edge=edge, ow=ow):
            q = p - c
            t = np.clip((hinge - q @ way) / reach, 0, 1)
            across = q @ np.array([-way[1], way[0]])
            return np.clip(cc.droop(p) + 0.0050 + low * t * (0.86 + 0.14 * t) + twist * across * t + 0.0035 * np.exp(-cc.samp(edge, ow, p) / 0.010) * t, 0.004, 0.056)

        cc.sheet(pile, cc.CEILING, F, ow, tip, L, thick=0.0030, colour=(float(rng.random()), 0, 1, cc.SKIN), rows=1, both=True, tol=L["tol"] * 0.8)
        keep[mine] = -0.2
        shaded |= mine
    b["under"] = np.minimum(cc.edt(shaded, reach=0.05) / 0.035, 1) if shaded.any() else np.zeros_like(X)      # it is dark up behind them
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
    obs, bays, loose = [], [], cc.Pile()
    for k, L in enumerate(room["detail"]):
        b = cc.bay_plates(k)
        # Paint gone and nothing else: ragged, never an oval.
        gone = cc.holes_at(b["X"], b["Z"], room["torn"], room["seed"] % 83 + 7, 1.3)
        b["keep"] = np.minimum(b["keep"] + 0.10, -gone * 1.6 + 0.09 * cc.fbm(b["X"], b["Z"], 5, 3, 88))
        let_go(room, b, loose, L, room["flakes"] if L is FINE else 4)
        plaster, timber = cc.Pile(), cc.Pile()
        cc.build_bay(b, L, plaster, timber)
        for x0, x1, y, za, zb in room["heads"] if k == 0 else []:
            cc.box(plaster, ((x0 + x1) / 2, y - 0.0015, (za + zb) / 2), (x1 - x0, 0.002, zb - za), (0.4, 0, 0.8, cc.CONCRETE), skip=((1, 1),))
        (x0, x1), (z0, z1) = room["bays"][k], room["sides"]
        cuts = ([(x0 + x1) / 2], [z0 + (z1 - z0) / 3, z0 + (z1 - z0) * 2 / 3]) if L is FINE else ([], [])
        for j, (p, w) in enumerate(zip(quarters(plaster, *cuts), quarters(timber, *cuts))):
            obs.append(cc.make("lid_%d%s" % (k, "abcdef"[j]), [("plaster", p), ("timber", w)]))
        bays.append(b)
    cc.marks(bays, "lid_marks", room["spread"], room["size"], room["walls"], room["wet"], leaky=9, lines=10, piped=False)
    down = np.concatenate([np.array([q.co for q in ob.data.vertices])[:, 2] for ob in obs])
    low = cc.LID - down[down > cc.LID - 0.5].min()          # the heads of doorways do not count
    cc.export(os.path.join(cc.OUT, "lid.glb"), obs)
    cc.export(os.path.join(cc.OUT, "flakes.glb"), [cc.make("flakes", [("plaster", loose)])])
    v = np.vstack(loose.v)
    print("%s: lid hangs at most %.1f cm, flakes %.1f cm" % (name, low * 100, (cc.LID - v[:, 1].min()) * 100))


bpy.ops.wm.read_factory_settings(use_empty=True)
for which in A.room.split(","):
    make_room(which)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
