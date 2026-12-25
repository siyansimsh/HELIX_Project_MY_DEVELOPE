#!/bin/bash
# ABBA: old (git HEAD frontend) / new (working tree) with a headless dashboard attached; J60 then T60.
set -u
P=/tmp/claude-1000/s/993947541101/scratchpad/p8
J=/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/joint_tuned_20261225_001
PY=/home/lab609/.venv/bin/python3
export TMPDIR=/tmp/claude-1000/s/993947541101/scratchpad
cd $J
for sc in J60 T60; do
  for step in o1 n1 n2 o2; do
    kind=${step:0:1}; idx=${step:1:1}
    if [ $kind = o ]; then entry=007old; label=abo$idx; extra=nomeasure; else entry=007; label=abn$idx; extra=measure; fi
    n=$(ss -uan | grep -cE ':1000[0-2]\b'); if [ "$n" != 0 ]; then echo "STOP: UDP busy before ${label}_$sc"; exit 1; fi
    $PY -B $P/live_browser.py runs/${label}_$sc/demo.log $P/live_${label}_$sc 20,45 70 $extra > $P/live_${label}_$sc.out 2>&1 &
    bpid=$!
    timeout 400 $PY -B $P/ab_shim.py $entry $label $sc || { echo "run failed ${label}_$sc"; kill $bpid; exit 1; }
    wait $bpid; echo "browser ${label}_$sc rc=$?"
  done
done
echo AB_DONE
