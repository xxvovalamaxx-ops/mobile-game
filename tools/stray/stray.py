"""Step 2 of 2 (see dump.gd): how far does each simpler version of a mesh really stray from the full one?

The importer's own figure mixes in normals and seams and is wrong by anything from five to a thousand times.
Here points spread over the full surface look for the nearest point of the simpler one, and the other way
round; what counts is the distance that 97 % of the surface stays under. Written in millimetres.
"""
import json, sys
import numpy as np
from mathutils.bvhtree import BVHTree

SHARE, POINTS = 0.97, 2500
src, dst = sys.argv[-2:]


def spread(verts, tris, rng):
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if area.sum() <= 0:
        return a[:1]
    pick = rng.choice(len(tris), POINTS, p=area / area.sum())
    u, v = rng.random(POINTS), rng.random(POINTS)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    return a[pick] + (b - a)[pick] * u[:, None] + (c - a)[pick] * v[:, None]


def tree(verts, tris):
    used, inv = np.unique(tris, return_inverse=True)
    return BVHTree.FromPolygons(verts[used].tolist(), inv.reshape(tris.shape).tolist())


def far(points, t):
    d = [t.find_nearest(p)[3] for p in points.tolist()]
    return float(np.quantile([x if x is not None else 9.0 for x in d], SHARE)) * 1000.0


table, rng = {}, np.random.default_rng(1)
with open(src, "rb") as f:
    while line := f.readline():
        head = json.loads(line)
        raw = [f.read(n) for n in head["bytes"]]
        verts = np.frombuffer(raw[0], np.float32).reshape(-1, 3).astype(float)
        full = np.frombuffer(raw[1], np.int32).reshape(-1, 3)
        whole, on_whole = tree(verts, full), spread(verts, full, rng)
        rows = []
        for says, data in zip(head["says"], raw[2:]):
            tris = np.frombuffer(data, np.uint16 if head["wide"] == 2 else np.uint32).astype(int).reshape(-1, 3)
            worst = max(far(on_whole, tree(verts, tris)), far(spread(verts, tris, rng), whole))
            rows.append([round(says, 6), round(max(worst, rows[-1][1] if rows else 0.0), 1), len(tris)])
            if worst > 400:
                break
        table[head["key"]] = rows
        print("STRAY", head["called"].split("/")[-1], len(full), " ".join(f"{r[2]}:{r[1]}mm(says {r[0]*1000:.0f})" for r in rows[:5]), flush=True)
with open(dst, "w", newline="\n") as f:
    f.write("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps([r[:2] for r in v])}" for k, v in sorted(table.items())) + "\n}\n")
print("STRAY done", len(table))
