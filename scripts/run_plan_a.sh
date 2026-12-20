#!/bin/bash
# Phương án A: chạy lại 15 cấu hình của 3 script trong experiments/ với 1 run (run 0).
# Chạy từ thư mục gốc repo bài thu hoạch: bash scripts/run_plan_a.sh
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$ROOT/mitigating-harm-recsys"
OUT="$ROOT/results/plan_a"
PY="$REPO/.venv/bin/python"
CORES=${CORES:-4}
mkdir -p "$OUT"
cd "$REPO"
run() {  # args: model method beta users
  local f="results_kuairand_$2_$1_harm_1_$3_0.3_100_False_$4.csv"
  if [ -f "$OUT/$f" ]; then echo "skip $f"; return; fi
  echo "[$(date +%H:%M:%S)] start $f"
  local extra=""; [ "$4" != "all" ] && extra="--users $4"
  PYTHONPATH=. "$PY" ranker_kuairand.py --runs 1 --score-model "$1" --score-type harm --method "$2" --cores "$CORES" --beta "$3" --epoch 100 $extra > "$OUT/$f.log" 2>&1 \
    && mv "$f" "$OUT/$f" && echo "[$(date +%H:%M:%S)] done $f" || echo "FAILED $f"
}
for m in lightgcl gformer siren sigformer; do for s in hybrid remove; do run $m $s 0.0 all; done; done
for b in 0.5 1.0; do run lightgcl hybrid $b all; done
run lightgcl hybrid -1.0 all
for u in easy hard; do for s in hybrid remove; do run lightgcl $s 0.0 $u; done; done
echo ALL_DONE
