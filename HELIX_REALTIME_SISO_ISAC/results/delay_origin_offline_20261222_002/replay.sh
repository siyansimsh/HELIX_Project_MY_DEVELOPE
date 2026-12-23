#!/usr/bin/env bash
# From this folder use: nice -n 19 bash replay.sh replay_001
# Output argument must be a fresh child directory. Original 001 inputs are SHA pinned.
# Common seed 20261222. Same burst weights for both sides and for odd/full checks.
# Tables contain all methods; report and graph refer to the odd-window evaluation.
set -eu
cd -- "$(dirname -- "$0")"
run=${1:-replay_001}
[[ "$run" =~ ^[A-Za-z0-9_-]+$ && ! -e "$run" && ! -L "$run" ]]
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for task in clock_grid profile bootstrap verify chart page; do
  nice -n 19 python3 -B "${task}.py" "$run"
done

