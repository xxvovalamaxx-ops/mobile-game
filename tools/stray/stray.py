"""Step 2 of 2 (see dump.gd): how much does each simpler version of a mesh really differ from the full one?

The importer's own figure mixes distances, normals and seams and is wrong by anything from five to a
thousand times. Here points spread over the full surface look for the nearest point of the simpler one.
Three things are kept for every version:
  mm      the distance that 97 % of the surface stays under, looked at from both sides
  degrees how far the normal turns, on average: tile joints, dents, grain that is modelled
  paint   how far the corner colours are off, on average, 0 to 1: our shaders keep dirt, bare brick and water there
  rim     mm at the worst place of all, open edges above all: where a wall meets the next one, that is a gap you see through
Meshes already in the table are left alone, so after a change only the new ones take time. It stops after
two minutes; run it again until it says "done".
"""
import json, os, sys, time
import numpy as np
from mathutils.bvhtree import BVHTree

SHARE, POINTS, PATIENCE = 0.97, 1500, 120.0
src, dst = sys.argv[-2:]


def spread(verts, tris, rng):
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    pick = rng.choice(len(tris), POINTS, p=area / area.sum()) if area.sum() > 0 else np.zeros(POINTS, int)
    u, v = rng.random(POINTS), rng.random(POINTS)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    w = np.stack([1 - u - v, u, v], 1)
    return pick, w, (verts[tris[pick]] * w[:, :, None]).sum(1)


def tree(verts, tris):
    used, inv = np.unique(tris, return_inverse=True)
    return BVHTree.FromPolygons(verts[used].tolist(), inv.reshape(tris.shape).tolist())


def nearest(points, t):
    found = [t.find_nearest(p) for p in points.tolist()]
    where = np.array([f[0] if f[0] is not None else (0, 0, 0) for f in found])
    return where, np.array([f[2] if f[2] is not None else 0 for f in found]), np.array([f[3] if f[3] is not None else 9.0 for f in found])


def rim(verts, tris):
    """Points along the open edges of a surface. Corners split by a seam are one corner here."""
    _, inv = np.unique(np.round(verts, 5), axis=0, return_inverse=True)
    w = inv.reshape(-1)[tris]
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    k = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), 1)
    _, first, count = np.unique(k, axis=0, return_index=True, return_counts=True)
    open_ = e[first[count == 1]]
    return (verts[open_[:, 0]] + verts[open_[:, 1]]) * 0.5


def weights(p, tri):
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1), (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.where(np.abs(d00 * d11 - d01 * d01) < 1e-18, 1e-18, d00 * d11 - d01 * d01)
    v, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    out = np.clip(np.stack([1 - v - w, v, w], 1), 0, 1)
    return out / out.sum(1, keepdims=True)


old = json.load(open(dst)) if os.path.exists(dst) else {}
table, rng, began, left = {}, np.random.default_rng(1), time.time(), 0
with open(src, "rb") as f:
    while line := f.readline():
        head = json.loads(line)
        raw = [f.read(n) for n in head["bytes"]]
        # A new import can cut other levels from the same mesh.
        if head["key"] in old and all(len(r) > 5 and abs(r[0] - says) < 1e-5 for r, says in zip(old[head["key"]], head["says"])):
            table[head["key"]] = old[head["key"]]
            continue
        if time.time() - began > PATIENCE:
            left += 1
            if head["key"] in old:
                table[head["key"]] = old[head["key"]]
            continue
        verts = np.frombuffer(raw[0], np.float32).reshape(-1, 3).astype(float)
        full = np.frombuffer(raw[1], np.int32).reshape(-1, 3)
        norm = np.frombuffer(raw[2], np.float32).reshape(-1, 3).astype(float) if raw[2] else None
        paint = np.frombuffer(raw[3], np.float32).reshape(-1, 4).astype(float) if raw[3] else None
        whole = tree(verts, full)
        pick, w, on = spread(verts, full, rng)
        rows = []
        edge = rim(verts, full)
        if len(edge) > 4000:
            edge = edge[rng.choice(len(edge), 4000, replace=False)]
        for says, data in zip(head["says"], raw[5:]):
            tris = np.frombuffer(data, np.uint16 if head["wide"] == 2 else np.uint32).astype(int).reshape(-1, 3)
            simple = tree(verts, tris)
            where, hit, gap = nearest(on, simple)
            drawn = max(float(nearest(edge, simple)[2].max()) if len(edge) else 0.0, float(gap.max())) * 1000.0
            back = nearest(spread(verts, tris, rng)[2], whole)[2]
            mm = max(np.quantile(gap, SHARE), np.quantile(back, SHARE)) * 1000.0
            wl = weights(where, verts[tris[hit]])
            deg = shade = 0.0
            if norm is not None:
                n0, n1 = (norm[full[pick]] * w[:, :, None]).sum(1), (norm[tris[hit]] * wl[:, :, None]).sum(1)
                dot = (n0 * n1).sum(1) / np.maximum(np.linalg.norm(n0, axis=1) * np.linalg.norm(n1, axis=1), 1e-9)
                deg = float(np.degrees(np.arccos(np.clip(dot, -1, 1))).mean())
            if paint is not None:
                shade = float(np.abs((paint[full[pick]] * w[:, :, None]).sum(1) - (paint[tris[hit]] * wl[:, :, None]).sum(1)).max(1).mean())
            was = rows[-1] if rows else [0, 0, 0, 0, 0, 0]
            rows.append([round(says, 6), round(max(mm, was[1]), 1), round(max(deg, was[2]), 1), round(max(shade, was[3]), 3), len(tris), round(max(drawn, was[5]), 1)])
            if mm > 400:
                break
        table[head["key"]] = rows
        print("STRAY", head["called"].split("/")[-1], len(full), " | ".join(f"{len(d) // (head['wide'] * 3)}: {r[1]} mm {r[2]} deg {r[3]} paint {r[5]} rim" for r, d in zip(rows[:4], raw[5:])), flush=True)
with open(dst, "w", newline="\n") as f:
    f.write("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(table.items())) + "\n}\n")
print("STRAY done" if left == 0 else f"STRAY {left} left", len(table))
