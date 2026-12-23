#!/usr/bin/env python3
"""Turn the authors' result CSVs into the .dat files plotted by pgfplots in the slides.

  python slides/scripts/make_result_data.py --kuairand mitigating-harm-recsys/results \\
                                            --yambda path/to/risk-controlling-recommender-systems/results

Each curve has mean and sd over the 10 runs. The risk reduction comes in two versions:
  emp      min-max rescaled per run, exactly as in the authors' plotting code (rescale_group in
           analytics/plot_figure_3_and_4.py); this is what their slides show
  emp_raw  100 * (1 - risk / baseline risk), not rescaled
"""
import argparse, glob, os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data")
GRID = np.linspace(0, 100, 25)
METRICS = {"emp": "emp", "emp_raw": "emp_raw", "ndcg": "nDCG @ k", "size": "|S|", "seen": "seen"}


def load(path):
    out = []
    for _, g in pd.read_csv(path).groupby("run_id"):
        base = g.loc[g.alpha == -1, "H(S,X)"].values[0]
        g = g[g.alpha != base].copy()
        g.loc[g.alpha == -1, "alpha"] = base
        red = 100 * (1 - g.alpha / base)
        g["x"] = [GRID[np.argmin(np.abs(GRID - r))] for r in red]
        h = g["H(S,X)"].copy()
        g["emp_raw"] = 100 * (1 - h / base)
        lo, hi = h.min(), h.max()
        h[g.x == 0] = hi
        g["emp"] = 100 * (1 - (h - lo) / (hi - lo))
        g["seen"] = 100 * g["random_items"] / g["|S|"]
        out.append(g)
    return pd.concat(out)


def curves(path, name):
    d = load(path)
    t = pd.DataFrame(index=sorted(d.x.unique()))
    t.index.name, band = "x", {}
    for k, c in METRICS.items():
        a = d.groupby("x")[c].agg(["mean", "std"]).fillna(0)
        t[k], t[k + "_sd"] = a["mean"], a["std"]
        band[k] = np.r_[a["mean"] + a["std"], (a["mean"] - a["std"])[::-1]]
    pd.DataFrame(band, index=pd.Index(np.r_[t.index, t.index[::-1]], name="x")).round(6).to_csv(
        f"{OUT}/{name}_band.dat", sep=" ", na_rep="nan")       # closed +-1 sd outline
    t.round(6).to_csv(f"{OUT}/{name}.dat", sep=" ", na_rep="nan")
    print(f"{name:32s} runs={d.run_id.nunique()} points={len(t)}")
    return t


def one(folder, pattern):
    f = glob.glob(os.path.join(folder, pattern))
    assert len(f) == 1, (folder, pattern, f)
    return f[0]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kuairand", required=True); p.add_argument("--yambda", required=True)
    a = p.parse_args()
    os.makedirs(OUT, exist_ok=True)
    bars = {}
    for m in ("lightgcl", "gformer", "siren", "sigformer"):
        for s, code in (("replace", "hybrid"), ("remove", "remove")):
            t = curves(one(f"{a.kuairand}/01_results_remove_replace", f"*_{code}_{m}_*.csv"), f"kuairand_{s}_{m}")
            curves(one(f"{a.yambda}/01", f"*_{code}_{m}_*.csv"), f"yambda_{s}_{m}")
            if s == "replace":
                bars[m], bars[m + "_sd"] = t.seen, t.seen_sd
    b = pd.DataFrame(bars).loc[[12.5, 25, 50, 75, 100]].reset_index()
    b.insert(0, "i", range(len(b)))
    b.round(4).to_csv(f"{OUT}/kuairand_seen_bars.dat", sep=" ", index=False)
    for beta, tag in (("-1.0", "none"), ("0.0", "0"), ("0.5", "50"), ("1.0", "100")):
        curves(one(f"{a.kuairand}/02_ablation_beta", f"*_harm_10_{beta}_*.csv"), f"beta_{tag}")
    for u, tag in (("easy", "low"), ("hard", "high")):
        for s, code in (("replace", "hybrid"), ("remove", "remove")):
            curves(one(f"{a.kuairand}/03_results_hard_easy_users", f"*_{code}_*_{u}.csv"), f"users_{s}_{tag}")
    for g in ("1.0", "2.0", "3.0"):
        curves(one(f"{a.yambda}/02_ablation_gformer", f"*_all_{g}.csv"), f"gamma_{g[0]}")
