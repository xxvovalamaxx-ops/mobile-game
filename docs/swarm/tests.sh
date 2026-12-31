#!/bin/bash
# tests.sh   Run from the root of your worktree. The full automated playthrough.
Q="C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm"; R=$(mktemp)
bash "$Q/heavy.sh" 200 "$LOCALAPPDATA/Programs/Godot/4.6.3/Godot_v4.6.3-stable_win64_console.exe" --path . --headless --fixed-fps 60 res://tests/tests.tscn -- --skip-intro > "$R" 2>&1; echo "exit $?"
grep -E "^FAIL|checks,|SCRIPT ERROR|SHADER ERROR|Parse Error|heavy.sh" "$R" | sort | uniq -c | head -20
