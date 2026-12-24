#!/usr/bin/env python3
"""Reads what census.gd wrote and says what fills the graphics card, on this PC and on a phone.

    python tools/memory/census.py DIR [--all]        (any Python with numpy)
"""
import json
import os
import re
import struct
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# RenderingDevice.DATA_FORMAT_* -> (name, bits per texel). Read from the engine by formats.gd.
FORMATS = {int(k): v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "formats.json"))).items()}
IMAGE = {0: ("L8", 8), 1: ("LA8", 16), 2: ("R8", 8), 3: ("RG8", 16), 4: ("RGB8", 32), 5: ("RGBA8", 32), 17: ("DXT1", 4), 18: ("DXT3", 8), 19: ("DXT5", 8), 20: ("RGTC_R", 4), 21: ("RGTC_RG", 8),
         22: ("BPTC_RGBA", 8), 26: ("ETC2_R11", 4), 28: ("ETC2_RG11", 8), 30: ("ETC2_RGB8", 4), 31: ("ETC2_RGBA8", 8), 32: ("ETC2_RGB8A1", 4), 33: ("ETC2_RA_AS_RG", 8), 34: ("DXT5_RA_AS_RG", 8), 35: ("ASTC_4x4", 8), 37: ("ASTC_8x8", 2)}


def chain(w, h, d, layers, mips, bits, block=4):
    total = 0
    for i in range(mips):
        a, b, c = max(w >> i, 1), max(h >> i, 1), max(d >> i, 1)
        if block > 1:
            a, b = (a + block - 1) // block * block, (b + block - 1) // block * block
        total += a * b * c * bits // 8
    return total * layers


def ctex(path):
    """(width, height, mips, format name, bytes on the card) of one imported picture."""
    with open(path, "rb") as f:
        head = f.read(36 + 16)
    _, _, w, h, _, _, _, _, _ = struct.unpack("<4sIIIIIIII", head[:36])
    kind, iw, ih, mips, form = struct.unpack("<IHHII", head[36:52])
    name, bits = IMAGE.get(form, ("?%d" % form, 32))
    return iw, ih, mips + 1, name, chain(iw, ih, 1, 1, mips + 1, bits, 4 if bits <= 8 and name[0] in "DREBA" and name not in ("R8",) else 1)


def variants(res):
    """The files the importer made of one source picture: {"s3tc": path, "etc2": path, ...} or {"": path}."""
    f = os.path.join(HERE, res.replace("res://", "") + ".import")
    if not os.path.exists(f):
        return {}
    text = open(f, encoding="utf8").read()
    return {m[0]: os.path.join(HERE, m[1]) for m in re.findall(r'^path(?:\.([a-z0-9]+))?="res://([^"]+)"', text, re.M)}


def main():
    folder = sys.argv[1]
    data = json.load(open(os.path.join(folder, "census.json")))
    mb = lambda b: b / 1048576.0
    print({k: round(mb(v), 1) if k != "built_ms" else v for k, v in data["level"].items()})
    rows = []
    for t in data["textures"]:
        name, bits = FORMATS.get(t["format"], ("?", 0))
        t["kind"] = name
        t["pc"] = chain(t["width"], t["height"], t["depth"], t["layers"], t["mips"], bits, 4 if name.startswith(("BC", "ETC", "ASTC")) else 1)
        v = variants(t["path"])
        phone = next((v[k] for k in ("astc", "etc2", "") if k in v and os.path.exists(v[k])), None)
        t["phone"] = ctex(phone)[4] if phone else t["pc"]
        t["phone_kind"] = ctex(phone)[3] if phone else name
        rows.append(t)
    rows.sort(key=lambda t: -t["pc"])
    print("textures found: %d, %.0f MB on this PC, %.0f MB on a phone" % (len(rows), mb(sum(t["pc"] for t in rows)), mb(sum(t["phone"] for t in rows))))
    by = defaultdict(lambda: [0, 0, 0])
    for t in rows:
        k = (t["kind"], t["phone_kind"], max(t["width"], t["height"]))
        by[k][0] += 1; by[k][1] += t["pc"]; by[k][2] += t["phone"]
    for k, v in sorted(by.items(), key=lambda kv: -kv[1][1])[:22]:
        print("  %-28s %-14s %5d px  %3d pictures  %7.1f MB  phone %7.1f MB" % (k[0], k[1], k[2], v[0], mb(v[1]), mb(v[2])))
    most = None if "--all" in sys.argv else 45
    for t in rows[:most]:
        print("%7.2f %7.2f  %5dx%-5d m%-2d %-22s %-60s %s" % (mb(t["pc"]), mb(t["phone"]), t["width"], t["height"], t["mips"], t["kind"][:22], t["path"].replace("res://assets/", "")[-60:] or t["class"], " ".join(list(t["by"])[:3])[:90]))
    # ---- meshes
    parts = defaultdict(int)
    ms = []
    twins = defaultdict(list)
    for m in data["meshes"]:
        total = 0
        for s in m["surfaces"]:
            for k in ("vertex", "attribute", "skin", "index", "lods", "shadow"):
                parts[k] += s[k]; total += s[k]
            if s["corners"] and not int(s["format"]) & (1 << 29):
                parts["wide corners"] += s["vertex"] + s["attribute"]
            twins[(s["hash"], s["corners"], s["indices"])].append((m, s))
        ms.append((total, m))
    print("meshes: %d, %.0f MB:" % (len(ms), mb(sum(t for t, _ in ms))), {k: round(mb(v), 1) for k, v in parts.items()})
    print("drawn twice from two copies: %.1f MB" % mb(sum((len(v) - 1) * sum(v[0][1][k] for k in ("vertex", "attribute", "index", "lods", "shadow")) for v in twins.values() if len(v) > 1)))
    ms.sort(key=lambda x: -x[0])
    for total, m in ms[:25]:
        print("%7.2f MB %8d corners %s %s" % (mb(total), sum(s["corners"] for s in m["surfaces"]), "wide " if any(not int(s["format"]) & (1 << 29) for s in m["surfaces"]) else "", (m["path"] or m["name"])[-90:]))


if __name__ == "__main__":
    main()
