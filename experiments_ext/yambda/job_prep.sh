#!/bin/bash
#SBATCH -J yb_prep
#SBATCH -p defq
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -t 04:00:00
#SBATCH -o logs/prep_%j.log
set -euo pipefail
cd ~/webmining_yambda
export PATH=$HOME/.local/bin:$PATH
[ -d .venv ] || uv venv --python 3.11 .venv
uv pip install -q --python .venv/bin/python "torch==2.5.1" --index-url https://download.pytorch.org/whl/cu118
uv pip install -q --python .venv/bin/python "torch_geometric==2.6.1" "numpy<2.3" networkx torchsparsegradutils pandas pyarrow scikit-learn scipy tqdm
PY=$PWD/.venv/bin/python
CSV=$PWD/repo/data/training/single_and_repeated_items_yambda_50m.csv.gzip
date; [ -f $CSV ] || $PY preprocess_yambda.py data50m $CSV
date; cd repo/methods
$PY train_rec.py --dataset yambda --data-path $CSV --runs 10 --reduced-training --build-only-dataset
date; ls -la yambda/training | head -30; wc -l yambda/training/*_0_*
