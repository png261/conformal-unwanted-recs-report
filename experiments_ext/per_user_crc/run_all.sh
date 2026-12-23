#!/bin/bash
# Usage: run_all.sh [python]   (about 1 minute per split and strategy on an 8-core Apple M1)
set -euo pipefail
cd "$(dirname "$0")"
PY=${1:-../../mitigating-harm-recsys/.venv/bin/python}
export OMP_NUM_THREADS=1
OUT=../../results/per_user_crc
for m in hybrid remove; do
  $PY ranker_per_user_crc.py --run-ids 0 1 2 3 4 5 6 7 8 9 --method $m --cores 8 --out $OUT
done
for m in hybrid remove; do
  $PY ranker_per_user_crc.py --run-ids 0 1 2 3 4 5 6 7 8 9 --method $m --cores 8 --calib-rank watch --out $OUT/calib_rank_watch
done
