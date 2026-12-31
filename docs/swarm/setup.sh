#!/bin/bash
# setup.sh  Run once from the root of your worktree: right base commit, warm import cache.
BASE=$1; M="/d/GitHub Projects/mobile game"
git merge-base --is-ancestor $BASE HEAD || git merge --ff-only $BASE || { echo "cannot reach base $BASE"; exit 1; }
[ -d .godot ] || cp -r "$M/.godot" .godot
git log --oneline -1; git branch --show-current; pwd
