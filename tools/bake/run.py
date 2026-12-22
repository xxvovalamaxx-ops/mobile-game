#!/usr/bin/env python3
"""The whole light bake in one go. Run it after moving a wall, window or fixed prop.

    python tools/bake/run.py [--samples 1024]

Finds Godot and Blender on PATH, in GODOT / BLENDER, or where this PC keeps them.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def find(name, env, *places):
    for c in [os.environ.get(env, ""), shutil.which(name) or ""] + [p for pat in places for p in sorted(glob.glob(os.path.expandvars(pat)), reverse=True)]:
        if c and os.path.exists(c):
            return c
    sys.exit(f"{name} not found: put it on PATH or set {env}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=1024)
    args = ap.parse_args()
    godot = find("godot", "GODOT", r"%LOCALAPPDATA%\Programs\Godot\4.6*\*_console.exe")
    blender = find("blender", "BLENDER", r"C:\Program Files\Blender Foundation\Blender *\blender.exe")
    with tempfile.TemporaryDirectory(prefix="afterward-bake-") as d:
        d = d.replace("\\", "/")
        run([godot, "--headless", "res://tools/bake/export_scene.tscn", "--", f"--out={d}"])
        # The two layers do not depend on each other: trace them side by side.
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda layer: run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "bake.py"),
                "--", d, "--layer", layer, "--samples", str(args.samples)]), ("day", "door")))
        run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "pack.py"), "--", d])
        run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "age.py"), "--", d])
        run([godot, "--headless", "--script", "res://tools/bake/build_res.gd", "--", f"--in={d}"])


def run(cmd):
    p = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8", errors="replace")
    for line in p.stdout.splitlines():
        if any(k in line for k in ("lightmap", "sculpted", "still things", "tracing", " day:", " door:", "packed", "aged", ".res:", "ERROR", "Error", "Traceback")):
            print(line, flush=True)
    if p.returncode:
        sys.exit(p.stdout[-3000:] + f"\nfailed: {cmd[0]}")


main()
