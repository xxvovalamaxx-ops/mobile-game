#!/bin/bash
# heavy_test.sh [heavy.sh]   Half a minute, only sleeping jobs, a queue of its own in a temporary folder: run this on the PC (Git Bash) before a new heavy.sh goes live.
H="$(realpath "${1:-$(dirname "$0")/heavy.sh}")"; export SWARM_MIN_MB=0 SWARM_LOCKS="$(mktemp -d)/locks"; D="$(dirname "$SWARM_LOCKS")"; cd "$D" || exit 1; bad=0
ok(){ if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1: got '$2', wanted '$3'"; bad=1; fi; }
job(){ GPU=1 bash "$H" 60 bash -c "$1" & }   # GPU=1: lane 1 only, so everything here has to take turns
job 'sleep 4'; sleep 1; for n in 1 2 3; do job "echo $n >> order; mkdir alone || echo two at once >> order; sleep 1; rmdir alone"; sleep .3; done; wait
ok "first come, first served, one at a time" "$(tr '\n' ' ' < order)" "1 2 3 "
job 'echo $$ > prog; exec sleep 50'; h=$!; until [ -s prog ]; do sleep .2; done; job 'date +%s > next'; n=$!; sleep 1; kill -9 $h "$(cat prog)"; k=$(date +%s); wait $n 2>/dev/null
ok "a killed job frees the lane within 5 s" "$([ $(( $(cat next) - k )) -le 5 ] && echo yes)" yes
rm -f prog; job 'echo $$ > prog; sleep 8; date +%s > ended'; h=$!; sleep 2; until [ -s prog ]; do sleep .2; done; job 'date +%s > next2'; n=$!; sleep 1; kill -9 $h; wait $n 2>/dev/null
ok "but not while its program still runs" "$([ -f ended ] && [ "$(cat next2)" -ge "$(cat ended)" ] && echo yes)" yes
GPU=1 bash "$H" 1 sleep 5 > out; ok "the time limit still cuts" "$?" 124
GPU=1 bash "$H" 9 bash -c 'exit 3'; ok "the exit code comes through" "$?" 3
ok "nothing is left behind" "$(ls -d locks/[12] line/* 2>/dev/null)" ""
rm -rf "$D"; exit $bad
