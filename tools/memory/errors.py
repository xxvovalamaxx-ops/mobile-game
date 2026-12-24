#!/usr/bin/env python3
"""The table of errors.gd: for every picture, what each format of the graphics chip does to it, and the smallest one that is as
good as what the full game shows today.      python tools/memory/errors.py DIR [--all]"""
import glob
import json
import os
import sys
from collections import defaultdict

folder = sys.argv[1]
rows = [r for f in sorted(glob.glob(os.path.join(folder, "errors_*.json"))) for r in json.load(open(f)) if r.get("trials")]
names = ["BC1/3/5", "BC7", "ETC2", "ASTC 4x4", "ASTC 8x8"]
for kind, pick in (("colour and data", lambda r: not r["normal"] and not r["alpha"]), ("with alpha", lambda r: r["alpha"] and not r["normal"]), ("normals", lambda r: r["normal"])):
    some = [r for r in rows if pick(r)]
    print("%s: %d pictures.  error (root mean square, of 255): middle picture / worst tenth / worst; largest single error" % (kind, len(some)))
    for n in names:
        got = sorted(r["trials"][n]["rms"] for r in some if n in r["trials"])
        if got:
            big = sorted(r["trials"][n]["max"] for r in some if n in r["trials"])
            bits = sorted(r["trials"][n]["bytes"] * 8 / r["width"] / r["height"] for r in some if n in r["trials"])
            print("   %-9s %.0f bits  %5.2f %5.2f %5.2f   largest %3.0f (middle picture)" % (n, bits[len(bits) // 2], got[len(got) // 2], got[int(len(got) * 0.9)], got[-1], big[len(big) // 2]))
worse = [r for r in rows if "ETC2" in r["trials"] and "BC1/3/5" in r["trials"] and r["trials"]["ETC2"]["rms"] > r["trials"]["BC1/3/5"]["rms"] * 1.02]
print("worse in ETC2 (a phone today) than on this PC today: %d of %d" % (len(worse), len(rows)))
print("ASTC 4x4 at least as good as this PC today: %d of %d" % (sum(r["trials"]["ASTC 4x4"]["rms"] <= r["trials"]["BC1/3/5"]["rms"] for r in rows if "BC1/3/5" in r["trials"] and "ASTC 4x4" in r["trials"]), len(rows)))
ok8 = [r for r in rows if "ASTC 8x8" in r["trials"] and r["trials"]["ASTC 8x8"]["rms"] <= r["trials"].get("BC1/3/5", {"rms": 0})["rms"]]
print("ASTC 8x8 (a quarter) at least as good as this PC today: %d, %.1f million dots" % (len(ok8), sum(r["width"] * r["height"] for r in ok8) / 1e6))
if "--all" in sys.argv:
    for r in sorted(rows, key=lambda r: -r["width"] * r["height"]):
        print("%-70s %5dx%-5d %s" % (r["path"].replace("res://assets/", "")[-70:], r["width"], r["height"], "  ".join("%s %.2f/%d" % (n, r["trials"][n]["rms"], r["trials"][n]["max"]) for n in names if n in r["trials"])))
