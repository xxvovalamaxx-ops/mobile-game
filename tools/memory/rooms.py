#!/usr/bin/env python3
"""What has to lie on the graphics card at each spot of the building, if only what can be seen from there (or two steps on) does.

    python tools/memory/rooms.py DIR [--ahead=2.0] [--lines=1440]      (after census.gd --arrays)

Two rules, both without any loss:
  room      nothing that wears a picture can be seen from here: its large levels are not read by any pixel
  distance  a picture laid out by plain UV, on a thing no nearer than d: the graphics chip cannot ask for a level finer than
            the smallest patch one pixel covers there. Taken at the corner of the picture, where a pixel covers least.
"""
import json
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import census as c

TAIL = 64           # what always stays: levels of this size and smaller
FOV = 62.0
WIDE = 20 / 9
SURE = 1.0          # levels to spare: chips round the steepness of a surface up in their own ways


def opt(name, other):
    return next((type(other)(a.split("=")[1]) for a in sys.argv if a.startswith("--%s=" % name)), other)


def plain_uses(code):
    """sampler name -> bias, for the pictures a shader reads only as texture(name, UV) or texture(name, UV, bias)."""
    code = re.sub(r"//[^\n]*", "", code)
    out, bad = {}, set()
    for m in re.finditer(r"\btexture(Lod|Grad)?\(\s*(\w+)\s*,\s*([^;]*)", code):
        name, rest = m[2], m[3]
        plain = re.match(r"UV\s*(?:,\s*(-?[\d.]+)\s*)?\)", rest) if not m[1] else None
        if plain:
            out[name] = min(out.get(name, 0.0), float(plain[1] or 0.0))
        else:
            bad.add(name)
    return {k: v for k, v in out.items() if k not in bad}


def density(mesh_surface, raw, wide, high):
    """Dots per metre in the direction and at the place where they lie thinnest, but for the thinnest hundredth of the surface."""
    s = mesh_surface
    if "at" not in s or not s["parts"][4] or not s["parts"][0]:
        return None
    at = s["at"]
    off = np.concatenate([[0], np.cumsum(s["parts"])]) + at
    v = np.frombuffer(raw, np.float32, s["parts"][0] // 4, off[0]).reshape(-1, 3).astype(np.float64)
    uv = np.frombuffer(raw, np.float32, s["parts"][4] // 4, off[4]).reshape(-1, 2).astype(np.float64) * [wide, high]
    idx = np.frombuffer(raw, np.int32, s["parts"][6] // 4, off[6]).reshape(-1, 3) if s["parts"][6] else np.arange(len(v) // 3 * 3).reshape(-1, 3)
    a, b, d = v[idx[:, 0]], v[idx[:, 1]], v[idx[:, 2]]
    e1, e2 = b - a, d - a
    n = np.cross(e1, e2)
    area = np.linalg.norm(n, axis=1) / 2
    ok = area > 1e-9
    if not ok.any():
        return None
    e1, e2, n, area, idx = e1[ok], e2[ok], n[ok], area[ok], idx[ok]
    x = e1 / np.linalg.norm(e1, axis=1)[:, None]
    y = np.cross(n / np.linalg.norm(n, axis=1)[:, None], x)
    m = np.stack([np.stack([(e1 * x).sum(1), (e2 * x).sum(1)], 1), np.stack([(e1 * y).sum(1), (e2 * y).sum(1)], 1)], 1)
    t = np.stack([uv[idx[:, 1]] - uv[idx[:, 0]], uv[idx[:, 2]] - uv[idx[:, 0]]], 2)
    j = t @ np.linalg.inv(m)
    small = np.linalg.svd(j, compute_uv=False)[:, 1]
    order = np.argsort(small)
    share = np.cumsum(area[order]) / area.sum()
    return float(small[order][np.searchsorted(share, 0.01)])


def main():
    folder = sys.argv[1]
    ahead, lines = opt("ahead", 2.0), opt("lines", 1440)
    data = json.load(open(os.path.join(folder, "census.json")))
    rooms = json.load(open(os.path.join(folder, "rooms.json")))
    raw = np.memmap(os.path.join(folder, "arrays.bin"), np.uint8, "r")
    T = {t["id"]: t for t in data["textures"]}
    M = {m["id"]: m for m in data["materials"]}
    S = {m["id"]: m for m in data["meshes"]}
    codes = {}
    uses, lost, found = {}, 0, 0
    for d in data["draws"]:
        if not d["material"]:
            continue
        mat = M[d["material"]]
        cells, moves = d["cells"], d["moves"]
        lost += cells is None; found += cells is not None
        sh = mat["shader"]
        if sh and sh not in codes:
            codes[sh] = plain_uses(open(os.path.join(c.HERE, sh.replace("res://", ""))).read())
        for name, tex in mat["textures"].items():
            plain = codes.get(sh, {}).get(name) if sh else None
            uses.setdefault(tex, []).append((cells, d, plain, moves))
    print("things: %d placed, %d not in the room list (hands, torch, creature, cards): always kept" % (found, lost))
    eyes = np.array([e["at"] for e in rooms["eyes"]])
    pix = 2 * math.tan(math.radians(FOV / 2)) / lines
    corner = 1 / (1 + math.tan(math.radians(FOV / 2)) ** 2 * (1 + WIDE ** 2))
    rows = []
    memo = {}
    for tid, us in uses.items():
        t = T[tid]
        if t["path"] == "" or t["width"] < 128 or t["depth"] > 1:
            continue
        one = []
        for cells, d, plain, moves in us:
            thin = None
            if plain is not None:
                key = (d["mesh"], d["surface"], t["width"], t["height"])
                if key not in memo:
                    memo[key] = density(S[d["mesh"]]["surfaces"][d["surface"]], raw, t["width"], t["height"])
                if memo[key] is not None:
                    thin = memo[key] / max(d["scale"], 1e-6) * 2.0 ** plain
            one.append((None if cells is None else sum(1 << x for x in cells), np.array(d["min"]), np.array(d["max"]), thin, moves))
        rows.append((t, one))
    kept = [t for t in data["textures"] if t["id"] not in {r[0]["id"] for r in rows}]
    name = lambda t: c.FORMATS.get(t["format"], ("?", 0))
    size = lambda t, drop, bits: c.chain(max(t["width"] >> drop, 1), max(t["height"] >> drop, 1), 1, 1, max((t["mips"] if t["mips"] > 1 else 1) - drop, 1), bits, 4)
    out = {}
    near = [np.nonzero((np.abs(eyes[:, 1] - e[1]) < 0.5) & (np.linalg.norm(eyes - e, axis=1) <= ahead + 0.01))[0] for e in eyes]
    for doors in ("shut", "open"):
        bits = np.array([e[doors] for e in rooms["eyes"]], dtype=np.int64)
        total = {"raw as it is": np.zeros(len(eyes)), "room": np.zeros(len(eyes)), "room + distance": np.zeros(len(eyes))}
        for t, one in rows:
            b = name(t)[1]
            b = 8 if b == 32 else b              # the raw pictures as ASTC 4x4 or BC7
            top = max(int(math.log2(max(t["width"], t["height"]) / TAIL)), 0)
            by_room = np.zeros(len(eyes), bool)
            level = np.full(len(eyes), float(top))
            for cells, lo, hi, thin, moves in one:
                seen = np.ones(len(eyes), bool) if cells is None else (bits & cells) != 0
                by_room |= seen
                if thin is None:
                    level = np.where(seen, 0.0, level)
                else:
                    head = eyes + [0, 1.28, 0]
                    gap = np.linalg.norm(np.maximum(np.maximum(lo - head, head - hi), 0) * [1, 1, 1], axis=1)
                    gap = np.maximum(gap - 0.4, 0.02) if cells is not None and not moves else np.full(len(eyes), 0.02)
                    need = np.floor(np.log2(np.maximum(gap * pix * corner * thin, 1e-6)) - SURE)
                    level = np.where(seen, np.minimum(level, np.clip(need, 0, top)), level)
            sizes = np.array([size(t, k, b) for k in range(top + 1)])
            total["raw as it is"] += size(t, 0, b)
            ahead_room = np.array([by_room[n].any() for n in near])
            total["room"] += np.where(ahead_room, sizes[0], sizes[top])
            ahead_level = np.array([level[n].min() for n in near]).astype(int)
            total["room + distance"] += sizes[ahead_level]
            t.setdefault("need", {})[doors] = ahead_level
        out[doors] = total
        print("doors %s, %d pictures (%0.f m ahead, %d lines):" % (doors, len(rows), ahead, lines))
        for k, v in total.items():
            v = v / 1048576
            print("  %-18s mean %6.1f  most %6.1f MB" % (k, v.mean(), v.max()))
        names = rooms["cells"]
        cell = np.array([e["cell"] for e in rooms["eyes"]])
        print("   by room, most:", ", ".join("%s %.0f/%.0f" % (names[i], (total["room"][cell == i] / 1048576).max(), (total["room + distance"][cell == i] / 1048576).max()) for i in range(len(names)) if (cell == i).any()))
    print("not streamed: %.1f MB" % (sum(c.chain(t["width"], t["height"], t["depth"], t["layers"], t["mips"], name(t)[1], 4 if name(t)[0].startswith("BC") else 1) for t in kept) / 1048576))
    return rows, rooms


if __name__ == "__main__":
    main()
