#!/bin/bash
#SBATCH -p defq
#SBATCH -c 8
#SBATCH --mem=96G
#SBATCH --gres=gpu:1
#SBATCH -t 24:00:00
#SBATCH -o logs/train_%x_%j.log
# usage: sbatch -J <name> job_train.sh "<model> [extra args]" ...   (each argument is one train_rec.py call)
set -uo pipefail
cd ~/webmining_yambda/repo/methods
PY=~/webmining_yambda/.venv/bin/python
CSV=~/webmining_yambda/repo/data/training/single_and_repeated_items_yambda_50m.csv.gzip
nvidia-smi --query-gpu=name,memory.total --format=csv
for spec in "$@"; do
  echo "=== $spec"; date
  /usr/bin/time -v $PY train_rec.py --dataset yambda --data-path $CSV --runs 10 --epochs 3 --gpu 0 --reduced-training --model $spec 2>&1 | grep -v "it/s\|s/it" | tail -200
  date
done
ls -la yambda/results | tail -70
