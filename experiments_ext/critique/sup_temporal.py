"""Boosted trees under the temporal split of Yambda-50M (same quantities as temporal.py, Remove, interaction split)."""
import json, numpy as np
from sklearn.metrics import roc_auc_score
import engine
from lib import *
from analyze import by_run
T = 2.776
out = {}
for m in ("lightgcl", "userprior", "useritem", "supgbdt"):
    auc = [roc_auc_score((R := engine.load_run(r, m, "yambda_time"))["hate"], -R["harm"]) for r in range(5)]
    vals = {}
    for run, ff in by_run(files("ybt-" + m, "inter")).items():
        for f in ff:
            d = np.load(f); d = {k: d[k] for k in d.files}
            r, h0 = evaluate(d, "remove", "watch")
            rh, _ = evaluate(d, "remove", "watch", users=d["test_hard"]); re_, _ = evaluate(d, "remove", "watch", users=~d["test_hard"])
            vals.setdefault(run, []).append(np.column_stack([r[:, 0], r[:, 1], r[:, 6], r[:, 2], rh[:, 1], re_[:, 1], rh[:, 6], re_[:, 6], rh[:, 2]]))
    p = np.array([np.mean(v, 0) for v in vals.values()])
    a, c = p.mean(0), T * p.std(0, ddof=1) / np.sqrt(len(p))
    ex = a[:24, 1] - a[:24, 0]
    out[m] = dict(auc=round(float(np.mean(auc)), 3), n_splits=sum(len(v) for v in vals.values()), over=int((ex > 0).sum()), sig_over=int((ex - c[:24, 1] > 0).sum()),
                  ndcg={k: round(float(a[i, 2]), 3) for k, i in ((25, 6), (50, 12), (75, 18))}, ci50=round(float(c[12, 2]), 3),
                  alpha50=round(100 * float(a[12, 0]), 3), risk50=round(100 * float(a[12, 1]), 3), size50=round(float(a[12, 3]), 2),
                  risk_hard=round(100 * float(a[12, 4]), 3), risk_easy=round(100 * float(a[12, 5]), 3),
                  ndcg_hard=round(float(a[12, 6]), 3), ndcg_easy=round(float(a[12, 7]), 3), size_hard=round(float(a[12, 8]), 2))
    print(m, json.dumps(out[m]), flush=True)
json.dump(out, open("../../results/critique/sup_temporal.json", "w"), indent=1)
