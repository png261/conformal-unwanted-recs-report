"""How well does each risk score separate reported items? AUC on the held-out 30% of each run."""
import sys, numpy as np
from sklearn.metrics import roc_auc_score
from engine import load_run, PRIORS

DS = "yambda" if "--yambda" in sys.argv else "kuairand"
models = [a for a in sys.argv[1:] if a != "--yambda"] or ["lightgcl", "gformer", "siren", "sigformer", "random", *PRIORS]
print(f"{'model':10s} global AUC      within-user AUC   (10 runs, mean ± sd); AUC = P(reported item has LOWER safety score)")
for m in models:
    g, w = [], []
    for run in range(10):
        R = load_run(run, m, DS)
        y, s, u = R["hate"], -R["harm"], R["uid"]
        g.append(roc_auc_score(y, s))
        o = np.argsort(u, kind="stable"); y, s, u = y[o], s[o], u[o]
        b = np.flatnonzero(np.diff(u)) + 1
        a = [roc_auc_score(yy, ss) for yy, ss in zip(np.split(y, b), np.split(s, b)) if 0 < yy.sum() < len(yy)]
        w.append(np.mean(a))
    print(f"{m:10s} {np.mean(g):.3f} ± {np.std(g):.3f}   {np.mean(w):.3f} ± {np.std(w):.3f}", flush=True)
