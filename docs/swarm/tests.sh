#!/bin/bash
# tests.sh [--only=name,name]   Run from the root of your worktree. The full automated playthrough, or only the parts you name (see tests/run_tests.gd).
# Imports first when files changed (fresh.sh), in the same turn of the queue: no separate import needed.
Q="$(cd "$(dirname "$0")" && pwd)"; R=$(mktemp)
bash "$Q/heavy.sh" 450 bash "$Q/fresh.sh" 200 "$LOCALAPPDATA/Programs/Godot/4.6.3/Godot_v4.6.3-stable_win64_console.exe" --path . --headless --fixed-fps 60 res://tests/tests.tscn -- --skip-intro "$@" > "$R" 2>&1; echo "exit $?"
grep -E "^FAIL|checks,|SCRIPT ERROR|SHADER ERROR|Parse Error|heavy.sh|fresh.sh" "$R" | sort | uniq -c | head -20
