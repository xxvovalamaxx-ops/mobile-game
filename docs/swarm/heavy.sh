#!/bin/bash
# heavy.sh SECONDS command...   Queue for heavy jobs: two that draw (GPU), two that only think (--headless Godot).
L="C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm/locks"; T=$1; shift; slot=""
case " $* " in *" --headless "*) set_="h1 h2";; *) set_="1 2";; esac
for i in $(seq 1 900); do
  for n in $set_; do
    if mkdir "$L/$n" 2>/dev/null; then slot=$n; break 2; fi
    [ -n "$(find "$L/$n" -maxdepth 0 -mmin +10 2>/dev/null)" ] && rmdir "$L/$n" 2>/dev/null
  done; sleep 1
done
[ -z "$slot" ] && { echo "heavy.sh: no slot after 15 minutes"; exit 75; }
trap 'rmdir "$L/$slot" 2>/dev/null' EXIT INT TERM
[ "$T" -gt 540 ] && T=540
timeout "$T" "$@" </dev/null; r=$?; [ $r = 124 ] && echo "heavy.sh: timed out after $T s"; exit $r
