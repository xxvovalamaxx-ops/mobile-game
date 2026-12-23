#!/usr/bin/env python3
"""The whole light bake in one go. Run it after moving a wall, window or fixed prop.

    python tools/bake/run.py [--samples 1024]
    python tools/bake/run.py --dir D --step export     then day, door, air, finish: each keeps its result

Finds Godot and Blender on PATH, in GODOT / BLENDER, or where this PC keeps them.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile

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
    ap.add_argument("--dir", help="keep the working files here, so that the steps can be run one at a time")
    ap.add_argument("--step", choices=["export", "day", "door", "air", "finish"], help="only this step (needs --dir); in this order")
    args = ap.parse_args()
    if args.step and not args.dir:
        sys.exit("--step needs --dir")
    if args.dir:
        os.makedirs(args.dir, exist_ok=True)
        steps(args.dir.replace("\\", "/"), args)
        return
    with tempfile.TemporaryDirectory(prefix="afterward-bake-") as d:
        steps(d.replace("\\", "/"), args)


def steps(d, args):
    godot = find("godot", "GODOT", r"%LOCALAPPDATA%\Programs\Godot\4.6*\*_console.exe")
    blender = find("blender", "BLENDER", r"C:\Program Files\Blender Foundation\Blender *\blender.exe")

    def in_blender(script, *rest):
        run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, script), "--", d, *rest])

    def trace(layer, only):
        in_blender("bake.py", "--layer", layer, "--only", only, "--samples", str(args.samples))

    def want(step):
        return args.step in (None, step)

    if want("export"):
        run([godot, "--headless", "res://tools/bake/export_scene.tscn", "--", f"--out={d}"])
    # One at a time: two scenes at once do not fit in the graphics memory of a PC that is also doing other work.
    for layer in ("day", "door"):
        if want(layer):
            trace(layer, "shell")
    if want("air"):
        trace("day", "air")
        trace("door", "air")
    if want("finish"):
        in_blender("pack.py")
        in_blender("age.py")
        run([godot, "--headless", "--script", "res://tools/bake/build_res.gd", "--", f"--in={d}"])
        run([godot, "--headless", "--script", "res://tools/bake/repack.gd"])


def run(cmd):
    p = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8", errors="replace")
    for line in p.stdout.splitlines():
        if any(k in line for k in ("lightmap", "sculpted", "still things", "tracing", " day:", " door:", "packed", "aged", ".res:", "ERROR", "Error", "Traceback")):
            print(line, flush=True)
    if p.returncode:
        sys.exit(p.stdout[-3000:] + f"\nfailed: {cmd[0]}")


main()
