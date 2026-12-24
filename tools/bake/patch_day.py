#!/usr/bin/env python3
"""Give some rooms of the ordinary day new light and leave every other room exactly as it was.

    python patch_day.py NEW_DIR OLD_DIR zone,zone x0,y0,z0,x1,y1,z1

NEW_DIR: a fresh export with its own day and door traces (run.py --dir). OLD_DIR: the working files the game's day was built from.
Into NEW_DIR's traces goes the old light for all faces of other zones and all air outside the box; then run.py --step finish on NEW_DIR.
"""
import json
import os
import sys

import numpy as np

new, old, zones, box = sys.argv[1], sys.argv[2], sys.argv[3].split(","), [float(v) for v in sys.argv[4].split(",")]
info = json.load(open(os.path.join(new, "scene.json")))
was = json.load(open(os.path.join(old, "scene.json")))
assert info["layout"] == was["layout"] and info["grid"] == was["grid"], "the walls have moved: the whole day needs a new trace"
rows = np.fromfile(os.path.join(new, "shell.f32"), np.float32).reshape(-1, 19)
assert np.allclose(rows[:, :16], np.fromfile(os.path.join(old, "shell.f32"), np.float32).reshape(-1, 19)[:, :16])
nx, ny, nz = info["grid"]["cells"]
open_air = np.fromfile(os.path.join(new, "open.u8"), np.uint8).reshape(nz, ny, nx)
z, y, x = np.nonzero(open_air)
at = (np.stack([x, y, z], 1) + 0.5) * info["grid"]["cell"] + np.array(info["grid"]["origin"])
mine = np.repeat(((at >= box[:3]) & (at <= box[3:])).all(axis=1), 6)
for layer in ("day", "door"):
    fresh, kept = (np.load(os.path.join(d, f"shell_{layer}.npy")) for d in (new, old))
    out = kept.copy()
    count = 0
    for i, (cx, cy, w, h) in enumerate(rows[:, 12:16].astype(int)):
        if w > 0 and info["zones"][i] in zones:
            out[max(cy - 2, 0):cy + h + 2, max(cx - 2, 0):cx + w + 2] = fresh[max(cy - 2, 0):cy + h + 2, max(cx - 2, 0):cx + w + 2]
            count += 1
    np.save(os.path.join(new, f"shell_{layer}.npy"), out)
    fresh, kept = (np.load(os.path.join(d, f"air_{layer}.npy")) for d in (new, old))
    flat = kept.reshape(-1, 3).copy()
    flat[:len(mine)][mine] = fresh.reshape(-1, 3)[:len(mine)][mine]
    np.save(os.path.join(new, f"air_{layer}.npy"), flat.reshape(kept.shape))
    print(f"{layer}: {count} faces and {int(mine.sum()) // 6} cells of air are new")
