"""Check the engine against the authors' result files on their own splits (seed 0 of every run)."""
import numpy as np, pandas as pd
from lib import *
A = "../../mitigating-harm-recsys/results/01_results_remove_replace/results_kuairand_%s_%s_harm_10_0.0_0.3_100_False_all.csv"
for model in ("lightgcl", "gformer", "siren", "sigformer"):
    for m in ("remove", "hybrid"):
        a = pd.read_csv(A % (m, model))
        a = a[a.alpha >= 0]
        diffs = []
        for f in [f for f in files(model, "inter") if f.endswith("_s0.npz")]:
            run = int(f.split("_run")[1].split("_")[0])
            d = np.load(f)
            r, h0 = evaluate(d, m)
            x = a[a.run_id == run].sort_values("alpha", ascending=False)[["alpha", "H(S,X)", "|S|", "nDCG @ k"]].to_numpy()
            diffs.append(np.abs(r[:, [0, 1, 2, 4]] - x).max(0))
        print(model, m, "max |diff| over 10 runs x 25 levels: alpha %.1e risk %.1e |S| %.1e nDCG %.1e" % tuple(np.max(diffs, 0)))
c = pd.read_table("../../report/latex/figures/fig_c2_ndcg.dat", sep=" ")
print("replace fixed nDCG >= remove at all levels:", bool((c.hybrid_fix >= c.remove_fix - 1e-9).all()))
