#!/bin/bash
# shots.sh OUT.jpg name1_,name2_ [columns]   Run from the root of your worktree. Prints counts and errors.
# Imports first when files changed (fresh.sh), in the same turn of the queue.
Q="$(cd "$(dirname "$0")" && pwd)"; rm -f tests/shots/*.png; R=$(mktemp)
bash "$Q/heavy.sh" 350 bash "$Q/fresh.sh" 100 "$LOCALAPPDATA/Programs/Godot/4.6.3/Godot_v4.6.3-stable_win64_console.exe" --path . --rendering-method mobile --audio-driver Dummy --resolution 1600x900 res://tests/shots.tscn -- --skip-intro --only="$2" > "$R" 2>&1
grep -E "^saved|ERROR|rror:|Parse|Baked light|heavy.sh|fresh.sh" "$R" | cut -c1-220 | sort | uniq -c | sort -rn | head -14
D=$(mktemp -d); i=0; for f in tests/shots/*.png; do [ -f "$f" ] && cp "$f" "$D/$(printf %03d $i).png" && i=$((i+1)); done; c=${3:-2}; [ $i = 0 ] && exit 1
timeout 30 ffmpeg -y -v error -framerate 1 -i "$(cygpath -m "$D")/%03d.png" -vf "scale=960:540,tile=${c}x$(( (i+c-1)/c ))" -frames:v 1 -update 1 -q:v 3 "$1" </dev/null; echo "$i views in $1"
