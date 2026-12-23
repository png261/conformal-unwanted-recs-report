#!/bin/bash
#SBATCH -J yb_time
#SBATCH -p defq
#SBATCH -c 8
#SBATCH --mem=96G
#SBATCH --gres=gpu:1
#SBATCH -t 06:00:00
#SBATCH -o logs/time_%j.log
# Temporal split of Yambda-50M: train on the earliest 70% of the interactions, hold out the latest 30%.
# Works on a copy of the authors' methods/ directory; only the import of train_test_split is redirected.
set -uo pipefail
cd ~/webmining_yambda
RUNS=${RUNS:-5}
export YB_CSV=$PWD/repo/data/training/single_and_repeated_items_yambda_50m.csv.gzip
PY=$PWD/.venv/bin/python
if [ ! -d repo_time/methods ]; then
  mkdir -p repo_time
  rsync -a --exclude '__pycache__' --exclude 'yambda/results/*' --exclude 'yambda/training/*' --exclude 'kuairand' repo/ repo_time/
  cp temporal_split.py repo_time/methods/
  sed -i 's/^from sklearn.model_selection import train_test_split/from temporal_split import train_test_split/' repo_time/methods/train_rec.py
fi
grep -n "train_test_split" repo_time/methods/train_rec.py | head -3
cd repo_time/methods
mkdir -p yambda/results yambda/training
nvidia-smi --query-gpu=name,memory.total --format=csv
for spec in "ncf" "lightgcl"; do
  echo "=== $spec"; date
  $PY train_rec.py --dataset yambda --data-path $YB_CSV --runs $RUNS --epochs 3 --gpu 0 --reduced-training --model $spec 2>&1 | grep -v "it/s\|s/it" | tail -80
  date
done
ls -la yambda/results yambda/training
