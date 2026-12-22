#!/bin/bash
# heavy.sh SECONDS command...   One job that draws (GPU) and one that only thinks (--headless Godot) at a time,
# and none starts while the PC has under 1.8 GB of memory free (waits up to 5 minutes for it, then goes ahead alone).
L="C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm/locks"; mkdir -p "$L"; T=$1; shift; slot=""
case " $* " in *" --headless "*) set_="h1";; *) set_="1";; esac
for i in $(seq 1 1500); do
  for n in $set_; do
    if mkdir "$L/$n" 2>/dev/null; then slot=$n; break 2; fi
    [ -n "$(find "$L/$n" -maxdepth 0 -mmin +10 2>/dev/null)" ] && rmdir "$L/$n" 2>/dev/null
  done; sleep 1
done
[ -z "$slot" ] && { echo "heavy.sh: no slot after 25 minutes"; exit 75; }
trap 'rmdir "$L/$slot" 2>/dev/null' EXIT INT TERM
for i in $(seq 1 60); do free=$(awk '/MemFree/{print int($2/1024)}' /proc/meminfo); [ "$free" -ge 1800 ] && break; sleep 5; touch "$L/$slot"; done
[ "$T" -gt 540 ] && T=540
timeout "$T" "$@" </dev/null; r=$?; [ $r = 124 ] && echo "heavy.sh: timed out after $T s"; exit $r
