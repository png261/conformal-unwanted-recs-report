#!/bin/sh
# Regenerate the chart data and compile the slides. Needs uv and tectonic.
# KuaiRand statistics (data/hist_*, table_behaviour.*, beta_property.dat, strip_beta.dat) come from
# scripts/published_kuairand_data.py. With --raw they are recomputed from the raw logs instead:
# that streams 9.9 GB from Zenodo and takes about an hour.
set -e
cd "$(dirname "$0")"
PY="uv run --no-project --with numpy --with pandas --with pyarrow python"
$PY scripts/make_result_data.py --kuairand ../mitigating-harm-recsys/results --yambda data/yambda_results
$PY scripts/make_illustrative_data.py
if [ "$1" = "--raw" ]; then
  $PY scripts/kuairand_stats.py --zenodo
  sed -n 2p data/table_behaviour.tex > data/table_behaviour_oknot.tex
fi
tectonic main.tex
[ -f main_full.tex ] && tectonic main_full.tex   # full deck, not in the repository
true
