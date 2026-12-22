#!/bin/bash
# heavy.sh SECONDS command...   The PC's job queue. Three kinds of lane, picked by what the command is:
#   h  Godot with --headless (tests, imports): processor only
#   b  Blender: processor only. Put GPU=1 in front of heavy.sh if your script renders or bakes on the graphics card
#   g  everything else (Godot with a window, the light bake): graphics card
# More lanes of a kind open by themselves while there is memory for them; nothing starts under 1.8 GB free.
L="C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm/locks"; mkdir -p "$L"; T=$1; shift; slot=""
ram(){ awk '/MemFree/{print int($2/1024)}' /proc/meminfo; }
vram(){ nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1; }
kind=g
case " $* " in *" --headless "*) kind=h;; *[Bb]lender*" -b "*) kind=b;; esac
[ "${GPU:-0}" = 1 ] && kind=g
for i in $(seq 1 1500); do
  m=$(ram)
  case $kind in
    h) lanes="h1"; [ "$m" -ge 4000 ] && lanes="h1 h2"; [ "$m" -ge 7000 ] && lanes="h1 h2 h3";;
    b) lanes="b1"; [ "$m" -ge 4500 ] && lanes="b1 b2"; [ "$m" -ge 6500 ] && lanes="b1 b2 b3"; [ "$m" -ge 9000 ] && lanes="b1 b2 b3 b4";;
    g) if [ $((i % 5)) = 1 ]; then v=$(vram); glanes="1"; [ "$m" -ge 4500 ] && [ "$v" -ge 2200 ] && glanes="1 2"; [ "$m" -ge 6000 ] && [ "$v" -ge 4000 ] && glanes="1 2 3"; [ "$m" -ge 7500 ] && [ "$v" -ge 5500 ] && glanes="1 2 3 4"; fi
       lanes="$glanes";;
  esac
  for n in $lanes; do
    if mkdir "$L/$n" 2>/dev/null; then slot=$n; break 2; fi
    [ -n "$(find "$L/$n" -maxdepth 0 -mmin +10 2>/dev/null)" ] && rmdir "$L/$n" 2>/dev/null
  done; sleep 1
done
[ -z "$slot" ] && { echo "heavy.sh: no slot after 25 minutes"; exit 75; }
trap 'rmdir "$L/$slot" 2>/dev/null' EXIT INT TERM
for i in $(seq 1 60); do [ "$(ram)" -ge 1800 ] && break; sleep 5; touch "$L/$slot"; done
[ "$T" -gt 540 ] && T=540
s=$(date +%s); timeout "$T" "$@" </dev/null; r=$?; [ $r = 124 ] && echo "heavy.sh: timed out after $T s"
echo "$(date +%T) $slot $(( $(date +%s) - s ))s exit $r $(basename "$PWD") $(echo "$*" | grep -oE '[A-Za-z_]+\.(py|tscn|gd)|--import|--only[= ][^ ]+' | tr '\n' ' ' | cut -c1-90)" >> "$L/../jobs.log"
exit $r
