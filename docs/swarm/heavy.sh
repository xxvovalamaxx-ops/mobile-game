#!/bin/bash
# heavy.sh SECONDS command...   The PC's job queue. Never edit this file in place while jobs wait in it: write a new one and move it over.
#   lane 1  anything, one at a time: all that draws or bakes on the graphics card goes here (put GPU=1 in front if a Blender script does)
#   lane 2  processor-only work beside it (Godot --headless, Blender without GPU), only while 9 GB of memory are free. SWARM_LANES=1 closes it.
# SWARM_LOCKS=folder moves the queue; all who share a PC must use the same one. LEAD=1 in front: next in line, for the join and what others wait for. `heavy.sh line` shows who runs, who waits and for how long.
# Two lanes since 23 December, 23:50: ten at once came before the blue screen, one at a time kept eight teams waiting six minutes a job.
# Nothing starts under 6 GB of free memory (SWARM_MIN_MB), or after five minutes of waiting for it.
# First come, first served: everyone who waits holds a ticket in line/, and a free lane goes to the first ticket that may use it.
L="${SWARM_LOCKS:-${LOCALAPPDATA//\\//}/Temp/claude/s/304821813885/scratchpad/swarm/locks}"; W="$L/../line"; mkdir -p "$L" "$W"
ram(){ local k v; M=0; while read -r k v _; do [ "$k" = MemFree: ] && { M=$((v / 1024)); return; }; done < /proc/meminfo; }
free_dead(){ # LANE. A killed job leaves its lock behind: free it once neither its queue script nor its program lives, or after ten minutes if it left no numbers.
  local p c=""; read -r p c _ < "$L/$1/pid" 2>/dev/null
  if [ -n "$c" ]; then kill -0 "$p" 2>/dev/null || kill -0 "$c" 2>/dev/null && return
  else [ -n "$(find "$L/$1" -maxdepth 0 -mmin +10 2>/dev/null)" ] || return; fi
  rm -rf "${L:?}/$1"; }
if [ "$1" = line ]; then
  now=$(date +%s); i=0
  for n in 1 2; do [ -d "$L/$n" ] && { c=""; read -r p c s w < "$L/$n/pid" 2>/dev/null; [ -n "$c" ] && echo "lane $n: running for $((now - s)) s, $w" || echo "lane $n: busy"; }; done
  for t in "$W"/*; do [ -f "$t" ] || continue; IFS=- read -r _ s p k <<< "${t##*/}"; kill -0 "$p" 2>/dev/null || continue
    i=$((i + 1)); echo "$i. waiting for $((now - s / 1000)) s, lane $([ "$k" = g ] && echo 1 || echo "1 or 2"), $(cat "$t")"; done
  [ $i = 0 ] && echo "nobody waits"; exit 0
fi
T=$1; shift; slot=""; child=""
kind=g
case " $* " in *" --headless "*) kind=h;; *[Bb]lender*" -b "*) kind=b;; *heavens.py*|*bake/run.py*) kind=g;; *python*) kind=b;; esac
[ "${GPU:-0}" = 1 ] && kind=g
what="$(basename "$PWD") $(echo "$*" | grep -oE '[A-Za-z_]+\.(py|tscn|gd)|--import|--only[= ][^ ]+' | tr '\n' ' ' | cut -c1-90)"
[ "${LEAD:-0}" = 1 ] && first=0 || first=1
asked=$(date +%s); me="$W/$first-$(date +%s%3N)-$$-$kind"; echo "$what" > "$me"
trap 'rm -f "$me"; [ -n "$slot" ] && rm -rf "${L:?}/$slot"' EXIT
trap '[ -n "$child" ] && kill "$child" 2>/dev/null; exit 143' INT TERM
for i in $(seq 1 1500); do
  a1=""; a2=""   # is somebody ahead of me who may use lane 1, lane 2?
  ram; [ -d "$L/1" ] && f1=0 || f1=1; [ ! -d "$L/2" ] && [ "$M" -ge 9000 ] && [ "${SWARM_LANES:-2}" != 1 ] && f2=1 || f2=0
  for t in "$W"/*; do
    [ "$t" = "$me" ] && break
    [ -f "$t" ] || continue
    IFS=- read -r _ _ p k <<< "${t##*/}"; kill -0 "$p" 2>/dev/null || { rm -f "$t"; continue; }
    a1=1; [ "$k" != g ] && a2=1   # those ahead choose first
    if [ "$k" != g ] && [ $f2 = 1 ]; then f2=0; else f1=0; fi
  done
  [ -z "$a1" ] && [ -d "$L/1" ] && { free_dead 1; [ -d "$L/1" ] || f1=1; }
  [ "$kind" != g ] && [ -z "$a2" ] && [ -d "$L/2" ] && free_dead 2
  lanes=""; [ "$kind" != g ] && [ $f2 = 1 ] && lanes="2"; [ $f1 = 1 ] && lanes="$lanes 1"
  for n in $lanes; do if mkdir "$L/$n" 2>/dev/null; then slot=$n; break 2; fi; done
  sleep 1
done
rm -f "$me"
[ -z "$slot" ] && { echo "heavy.sh: no slot after 25 minutes"; exit 75; }
echo $$ > "$L/pid$slot"; echo "$$ $$ $(date +%s) $what" > "$L/$slot/pid"
for i in $(seq 1 60); do ram; [ "$M" -ge "${SWARM_MIN_MB:-6000}" ] && break; sleep 5; touch "$L/$slot"; done
[ "$T" -gt 540 ] && T=540
s=$(date +%s); timeout "$T" "$@" </dev/null & child=$!; echo "$$ $child $s $what" > "$L/$slot/pid"
wait "$child"; r=$?; [ $r = 124 ] && echo "heavy.sh: timed out after $T s"
echo "$(date +%T) $slot $(( $(date +%s) - s ))s exit $r $what waited $((s - asked))s" >> "$L/../jobs.log"
exit $r
