#!/bin/bash
# heavy.sh SECONDS command...   One job that draws (GPU) and one that only thinks (--headless Godot) at a time.
# A second lane of each kind opens by itself while the PC has room for it; nothing starts under 1.8 GB of free
# memory (waits up to 5 minutes for it, then goes ahead).
L="C:/Users/xxvov/AppData/Local/Temp/claude/s/304821813885/scratchpad/swarm/locks"; mkdir -p "$L"; T=$1; shift; slot=""
ram(){ awk '/MemFree/{print int($2/1024)}' /proc/meminfo; }
vram(){ nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1; }
case " $* " in *" --headless "*) kind=h;; *) kind=g;; esac
for i in $(seq 1 1500); do
  if [ $kind = h ]; then lanes="h1"; [ "$(ram)" -ge 4000 ] && lanes="h1 h2"
  else lanes="1"; [ $((i % 5)) = 1 ] && { [ "$(ram)" -ge 5000 ] && [ "$(vram)" -ge 3000 ] && wide=1 || wide=0; }; [ "${wide:-0}" = 1 ] && lanes="1 2"; fi
  for n in $lanes; do
    if mkdir "$L/$n" 2>/dev/null; then slot=$n; break 2; fi
    [ -n "$(find "$L/$n" -maxdepth 0 -mmin +10 2>/dev/null)" ] && rmdir "$L/$n" 2>/dev/null
  done; sleep 1
done
[ -z "$slot" ] && { echo "heavy.sh: no slot after 25 minutes"; exit 75; }
trap 'rmdir "$L/$slot" 2>/dev/null' EXIT INT TERM
for i in $(seq 1 60); do [ "$(ram)" -ge 1800 ] && break; sleep 5; touch "$L/$slot"; done
[ "$T" -gt 540 ] && T=540
timeout "$T" "$@" </dev/null; r=$?; [ $r = 124 ] && echo "heavy.sh: timed out after $T s"; exit $r
