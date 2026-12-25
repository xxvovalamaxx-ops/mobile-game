#!/usr/bin/env python3
"""Lets CI keep Godot's imported assets (.godot/imported) from one run to the next.

  import_cache.py key    prints key= and prefix= for actions/cache
  import_cache.py prune  after a restore: throws out everything that may be out of date

A file's import is kept only if nothing in its folder, or below it, has changed since: Godot
itself compares just the file, not its .import settings or the .bin and pictures beside a .gltf.
What is thrown out, or was never there, `godot --import` makes again. If the project's settings
or an import script changed, nothing is kept.

The result is what an import from nothing gives. Nine textures for desktop graphics cards (.bptc)
come out a little differently on Intel and on AMD processors, with or without this; the ones for
phones (.etc2, .astc) do not.
"""
import hashlib
import os
import re
import subprocess
import sys

IMPORTED = ".godot/imported"
LIST = IMPORTED + "/inputs.txt"
# Godot reads these as they are. Any other kind of file counts as something an import may use.
NOT_IMPORTED = (".gd", ".uid", ".gdshader", ".gdshaderinc", ".tscn", ".tres", ".res", ".md", ".py", ".sh", ".yml")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def inputs() -> dict[str, str]:
    """path -> git's hash of its content, for every committed file an import may use"""
    out = subprocess.check_output(["git", "ls-tree", "-r", "-z", "HEAD"], text=True)
    files = {}
    for line in out.split("\0")[:-1]:
        meta, path = line.split("\t", 1)
        files[path] = meta.split()[2]
    return {p: h for p, h in files.items() if not p.endswith(NOT_IMPORTED) and p != "project.godot"}


def settings() -> str:
    """what all imports depend on: project.godot, without the game's shader variables, and the import scripts"""
    with open("project.godot", encoding="utf-8") as f:
        text = re.sub(r"(?ms)^\[shader_globals\]$.*?(?=^\[|\Z)", "", f.read())
    scripts = subprocess.run(["git", "grep", "-hoP", r'^import_script/path="res://\K[^"]+', "--", "*.import"],
                             capture_output=True, text=True).stdout.split("\n")
    for path in sorted(set(filter(None, scripts))):
        with open(path, encoding="utf-8") as f:
            text += path + f.read()
    return sha(text)


def prune() -> None:
    now = inputs()
    before = {}
    if os.path.exists(LIST):
        with open(LIST, encoding="utf-8") as f:
            before = dict(reversed(line.rstrip("\n").split(" ", 1)) for line in f)
    changed = {p for p in now.keys() | before.keys() if now.get(p) != before.get(p)}
    stale = set()                            # folders with a change in them or below them
    for path in changed:
        while path:
            path = os.path.dirname(path)
            stale.add(path)
    keep = {f"{os.path.basename(p)}-{hashlib.md5(b'res://' + p.encode()).hexdigest()}"
            for p in now if os.path.dirname(p) not in stale}
    os.makedirs(IMPORTED, exist_ok=True)
    kept = gone = 0
    for name in os.listdir(IMPORTED):
        if re.sub(r"(-[0-9a-f]{32})\..*$", r"\1", name) in keep:
            kept += 1
        else:
            os.remove(f"{IMPORTED}/{name}")
            gone += 1
    with open(LIST, "w", encoding="utf-8") as f:
        f.writelines(f"{h} {p}\n" for p, h in sorted(now.items()))
    print(f"{len(changed)} changed files; {kept} imported files kept, {gone} thrown out")


if __name__ == "__main__":
    if sys.argv[1:] == ["key"]:
        prefix = f"imports-v1-godot{os.environ['GODOT_VERSION']}-{settings()}-"
        print(f"prefix={prefix}\nkey={prefix}{sha(repr(sorted(inputs().items())))}")
    elif sys.argv[1:] == ["prune"]:
        prune()
    else:
        sys.exit(__doc__)
