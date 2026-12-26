#!/bin/bash
# all the bodies the film needs, two at a time
cd /tmp/claude-0/s/480884139152/scratchpad/flesh
export TH=2
printf '%s\n' "2 1 k1" "11 0 b0" "11 1 b1" "11 2 b2" "11 4 b4" "11 5 b5" "11 6 b6" "12 1 c1" "12 0 c0" "12 5 c5" "13 1 d1" "13 2 d2" "13 4 d4" "13 6 d6" "13 7 d7" "13 0 d0" | xargs -P 2 -L 1 sh -c 'timeout 600 ../bv/bin/python kin.py $0 $1 $2 > kin/$2.log 2>&1; tail -1 kin/$2.log'
