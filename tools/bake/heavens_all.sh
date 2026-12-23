#!/bin/bash
# heavens_all.sh SCENE_DIR [samples]   Traces every part of the sky as many short queue jobs, so that others get their turn in between.
Q="C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm"
for i in $(seq 1 80); do
  out=$(LEAD=1 GPU=1 bash "$Q/heavy.sh" 200 "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup --python-exit-code 1 -P tools/bake/heavens.py -- "$1" --samples "${2:-1024}" --seconds 45 2>&1)
  echo "$out" | grep -E "^(air|shell) |ALL DONE|Error|Traceback"
  echo "$out" | grep -q "ALL DONE" && exit 0
  echo "$out" | grep -q "MORE TO DO" || { echo "$out" | tail -5; exit 1; }
  sleep 1
done
