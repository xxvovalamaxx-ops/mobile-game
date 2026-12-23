#!/usr/bin/env python3
"""What is inside the APK, and is anything in it that should not be?

    python tools/check_apk.py [build/afterward-debug.apk]

Prints the size, what takes the room and the ten largest files. Fails if working files got in (tests, docs,
tools, look targets, Claude's folders, keys), if an imported file belongs to no asset, if the code is for
anything but 64-bit ARM, or if it asks for more than permission to vibrate.
"""
import collections
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEEP_OUT = ("tests/", "docs/", "tools/", "look_targets/", "build/", ".claude/", ".github/", ".godot_on_d/", "progress.md", "readme.md")
PERMISSIONS = {"android.permission.VIBRATE"}
KINDS = {"ctex": "textures", "scn": "models", "sample": "sounds", "so": "engine", "dex": "engine", "gdc": "scripts"}


def kind(name: str) -> str:
    if "/baked/" in name:
        return "baked light and the shell's lit meshes"
    return KINDS.get(name.rsplit(".", 1)[-1], "everything else")


def badging(apk: Path) -> str:
    sdk = Path(os.environ.get("ANDROID_HOME") or Path(os.environ.get("LOCALAPPDATA", "")) / "Android/Sdk")
    found = sorted((sdk / "build-tools").glob("*/aapt2*"))
    if not found:
        return ""
    return subprocess.run([found[-1], "dump", "badging", apk], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120).stdout


def main() -> int:
    apk = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/afterward-debug.apk"
    wrong: list[str] = []
    with zipfile.ZipFile(apk) as z:
        files = z.infolist()
        # The game sits under assets/ in the APK, so the project's own assets are in assets/assets/.
        inside = {f.filename.removeprefix("assets/"): f for f in files if f.filename.startswith("assets/")}
        wanted = set()
        for name in inside:
            if name.endswith((".import", ".remap")):
                wanted.update(re.findall(r'"res://(\.godot/[^"]+)"', z.read(inside[name]).decode("utf-8", "replace")))
    for name in inside:
        if name.lower().startswith(KEEP_OUT) or name.lower().endswith((".keystore", ".jks", ".pem", ".env")):
            wrong.append(f"should not be packed: {name}")
        elif name.startswith(".godot/imported/") and name not in wanted:
            wrong.append(f"imported, but no packed asset asks for it: {name}")
    cpus = {f.filename.split("/")[1] for f in files if f.filename.startswith("lib/")}
    if cpus != {"arm64-v8a"}:
        wrong.append(f"processors: {sorted(cpus)}")

    print(f"{apk}: {apk.stat().st_size / 1e6:.0f} MB, {len(files)} files")
    room: dict[str, list] = collections.defaultdict(lambda: [0, 0])
    for f in files:
        room[kind(f.filename)][0] += f.compress_size
        room[kind(f.filename)][1] += 1
    for what, (size, count) in sorted(room.items(), key=lambda r: -r[1][0]):
        print(f"{size / 1e6:8.1f} MB {count:5} {what}")
    print("the ten largest:")
    for f in sorted(files, key=lambda f: -f.compress_size)[:10]:
        print(f"{f.compress_size / 1e6:8.1f} MB  {f.filename}")

    about = badging(apk)
    if about:
        asked = set(re.findall(r"uses-permission: name='([^']+)'", about))
        name = re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'", about)
        low = re.search(r"minSdkVersion:'(\d+)'", about) or re.search(r"sdkVersion:'(\d+)'", about)
        print(f"{' '.join(name.groups()) if name else 'no package name'}, Android API {low[1] if low else '?'} and up, asks for {sorted(asked)}")
        if asked - PERMISSIONS:
            wrong.append(f"permissions it does not need: {sorted(asked - PERMISSIONS)}")
    else:
        print("package name and permissions not checked: no Android build tools here")
    print("\n".join(["PROBLEMS:"] + wrong[:40]) if wrong else "nothing in it that should not be")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
