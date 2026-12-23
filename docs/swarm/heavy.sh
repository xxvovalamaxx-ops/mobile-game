#!/bin/bash
# heavy.sh SECONDS command...   The PC's job queue. Three kinds of lane, picked by what the command is:
#   h  Godot with --headless (tests, imports): processor only
#   b  Blender: processor only. Put GPU=1 in front of heavy.sh if your script renders or bakes on the graphics card
#   g  everything else (Godot with a window, the light bake): graphics card
# At most two jobs run at once on the whole PC: one h or b, and one g. Nothing starts under 6 GB free.
L="C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm/locks"; mkdir -p "$L"; T=$1; shift; slot=""
ram(){ awk '/MemFree/{print int($2/1024)}' /proc/meminfo; }
vram(){ nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1; }
kind=g
case " $* " in *" --headless "*) kind=h;; *[Bb]lender*" -b "*) kind=b;; esac
[ "${GPU:-0}" = 1 ] && kind=g
for i in $(seq 1 1500); do
  m=$(ram)
  # Two jobs in all since the blue screen of 23 December: one on the processor, one on the graphics card.
  case $kind in g) lanes="1";; *) lanes="h1";; esac
  for n in $lanes; do
    if mkdir "$L/$n" 2>/dev/null; then slot=$n; break 2; fi
    [ -n "$(find "$L/$n" -maxdepth 0 -mmin +10 2>/dev/null)" ] && rmdir "$L/$n" 2>/dev/null
  done; sleep 1
done
[ -z "$slot" ] && { echo "heavy.sh: no slot after 25 minutes"; exit 75; }
trap 'rmdir "$L/$slot" 2>/dev/null' EXIT INT TERM
for i in $(seq 1 60); do [ "$(ram)" -ge 6000 ] && break; sleep 5; touch "$L/$slot"; done
[ "$T" -gt 540 ] && T=540
s=$(date +%s); timeout "$T" "$@" </dev/null; r=$?; [ $r = 124 ] && echo "heavy.sh: timed out after $T s"
echo "$(date +%T) $slot $(( $(date +%s) - s ))s exit $r $(basename "$PWD") $(echo "$*" | grep -oE '[A-Za-z_]+\.(py|tscn|gd)|--import|--only[= ][^ ]+' | tr '\n' ' ' | cut -c1-90)" >> "$L/../jobs.log"
exit $r
