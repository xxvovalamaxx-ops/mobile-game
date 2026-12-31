#!/usr/bin/env python3
"""What packing does to the meshes that Godot keeps at full precision: how far corners move, how much memory it saves.

    python tools/memory/corners.py DIR        (after census.gd --arrays)

Packed (Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES): a corner's place in 16 bits a side of the mesh's own box, normal and tangent as one
turn, UV in 16 bits of its range. Half a step is the most a corner can move.
"""
import json
import os
import sys

import numpy as np

folder = sys.argv[1]
data = json.load(open(os.path.join(folder, "census.json")))
raw = np.memmap(os.path.join(folder, "arrays.bin"), np.uint8, "r")
size = {t["id"]: max(t["width"], t["height"]) for t in data["textures"]}
paint = {m["id"]: max([size.get(t, 0) for t in m["textures"].values()] or [0]) for m in data["materials"]}
worn = {}
for d in data["draws"]:
    if d["material"]:
        worn[d["mesh"], d["surface"]] = max(worn.get((d["mesh"], d["surface"]), 0), paint[d["material"]])
rows, wide, cannot = [], 0, 0
for m in data["meshes"]:
    for i, s in enumerate(m["surfaces"]):
        if int(s["format"]) & (1 << 29) or "at" not in s:
            continue
        bytes_now = s["vertex"] + s["attribute"]
        wide += bytes_now
        if not s["parts"][1] or not s["parts"][2] or s["skin"]:
            cannot += bytes_now
            continue
        v = np.frombuffer(raw, np.float32, s["parts"][0] // 4, s["at"]).reshape(-1, 3)
        side = float((v.max(0) - v.min(0)).max())
        uv = 0.0
        if s["parts"][4]:
            u = np.frombuffer(raw, np.float32, s["parts"][4] // 4, s["at"] + sum(s["parts"][:4])).reshape(-1, 2)
            uv = float(np.abs(u).max()) / 32767 / 2 * worn.get((m["id"], i), 0) if np.abs(u).max() > 1 else 1 / 65535 / 2 * worn.get((m["id"], i), 0)
        rows.append((side / 65535 / 2 * 1000, uv, bytes_now, s["corners"], side, m["path"] or m["name"]))
rows.sort(key=lambda r: -r[0])
b = np.array([r[2] for r in rows]); e = np.array([r[0] for r in rows]); u = np.array([r[1] for r in rows])
print("at full precision: %.1f MB, of which %.1f MB cannot be packed as they are (bones, or no tangents)" % (wide / 1048576, cannot / 1048576))
print("can be packed: %.1f MB in %d surfaces" % (b.sum() / 1048576, len(rows)))
print("a corner moves at most: middle %.4f mm, worst %.4f mm; share of the memory below 0.05 mm: %.1f %%" % (np.median(e), e.max(), 100 * b[e < 0.05].sum() / b.sum()))
print("a picture slides on it by at most: middle %.3f dots, worst %.2f dots" % (np.median(u), u.max()))
for r in rows[:6]:
    print("   %.3f mm  %5.1f m wide  %s" % (r[0], r[4], r[5][-80:]))
