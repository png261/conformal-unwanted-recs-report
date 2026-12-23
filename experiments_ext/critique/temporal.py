"""Temporal split on Yambda-50M (train on the earliest 70%, evaluate on the latest 30%): AUC, split sizes and the
trade-off of every risk score. Raw curves: engine.py --dataset yambda_time. Output: results/critique/temporal.json"""
import json, os, sys
import numpy as np
from sklearn.metrics import roc_auc_score
import engine
from lib import *
from analyze import by_run

T = 2.776          # t quantile, 4 d.o.f. (5 training runs; all runs share the one temporal split, so this only reflects training and calibration/test noise)
MODELS = ["random", "lightgcl", "userprior", "useritem", "userlgcl"]
out = {"auc": {}, "splits": {}, "scores": {}}

for m in MODELS:
    g = []
    for run in range(5):
        R = engine.load_run(run, m, "yambda_time")
        g.append(roc_auc_score(R["hate"], -R["harm"]))
    out["auc"][m] = [round(float(np.mean(g)), 3), round(float(np.std(g)), 3)]
R = engine.load_run(0, "random", "yambda_time")
train = __import__("pandas").read_table(f"{engine.DATASETS['yambda_time'][0]}/training/train_0_False_0.3.txt", header=None, sep=" ", names=engine.COLS)
held_users = set(np.unique(R["uid"]).tolist()); train_users = set(train.user_id.unique().tolist())
out["data"] = dict(train_rows=len(train), heldout_rows=len(R["uid"]), train_users=len(train_users), heldout_users=len(held_users),
                   heldout_users_seen_in_train=len(held_users & train_users), train_dislike_pct=round(100 * train.is_hate.mean(), 3),
                   heldout_dislike_pct=round(100 * float(R["hate"].mean()), 3), hard_users=len(R["hard"]))

def agg(vals):
    p = np.array([np.mean(v, 0) for v in vals.values()])
    return p.mean(0), T * p.std(0, ddof=1) / np.sqrt(len(p))

for proto in ("inter", "user"):
    fs = files("ybt-lightgcl", proto)
    st = np.array([[len(np.load(f)["test_users"]), len(np.load(f)["calib_users"]), np.nanmean(np.load(f)["base_ndcg"].astype(float)),
                    100 * np.load(f)["base_risk"].mean() / K, 100 * np.load(f)["base_risk"][np.load(f)["test_hard"]].mean() / K,
                    100 * np.load(f)["base_risk"][~np.load(f)["test_hard"]].mean() / K, 100 * np.load(f)["test_hard"].mean()] for f in fs])
    out["splits"][proto] = dict(zip(["n_splits", "test_users", "calib_users", "base_ndcg", "base_risk_pct", "base_risk_hard_pct", "base_risk_easy_pct", "hard_share_pct"],
                                    [len(fs)] + st.mean(0).round(3).tolist()))
    for m in MODELS:
        for method in ("remove", "hybrid"):
            vals = {}
            for run, ff in by_run(files("ybt-" + m, proto)).items():
                for f in ff:
                    d = np.load(f); d = {k: d[k] for k in d.files}
                    r, h0 = evaluate(d, method, "watch")
                    rh, _ = evaluate(d, method, "watch", users=d["test_hard"]); re_, _ = evaluate(d, method, "watch", users=~d["test_hard"])
                    touched = (K - r[:, 2]) + r[:, 3]
                    vals.setdefault(run, []).append(np.column_stack([r[:, 0], r[:, 1], r[:, 6], r[:, 2], 100 * (1 - r[:, 1] / h0), rh[:, 1], re_[:, 1],
                                                                     rh[:, 6], re_[:, 6], rh[:, 2], touched, np.full(len(r), h0)]))
            if not vals:
                continue
            a, c = agg(vals)
            lv = slice(0, 24)
            ex = a[lv, 1] - a[lv, 0]
            at = lambda i: dict(alpha_pct=round(100 * a[i, 0], 3), risk_pct=round(100 * a[i, 1], 3), ndcg=round(a[i, 2], 3), ndcg_ci=round(c[i, 2], 3), size=round(a[i, 3], 2),
                                reduction=round(a[i, 4], 1), risk_hard_pct=round(100 * a[i, 5], 3), risk_easy_pct=round(100 * a[i, 6], 3),
                                ndcg_hard=round(a[i, 7], 3), ndcg_easy=round(a[i, 8], 3), size_hard=round(a[i, 9], 2),
                                per_avoided=round(float(a[i, 10] / max((a[i, 11] - a[i, 1]) * K, 1e-9)), 1))
            out["scores"][f"{m}/{proto}/{method}"] = dict(n_splits=sum(len(v) for v in vals.values()), over=int((ex > 0).sum()), sig_over=int((ex - c[lv, 1] > 0).sum()),
                                                          max_excess_pct_alpha=round(float(np.max(ex / a[lv, 0])) * 100, 1),
                                                          hard_over=int((a[lv, 5] > a[lv, 0]).sum()), **{f"at{r}": at(i) for r, i in ((25, 6), (50, 12), (75, 18))})
            s = out["scores"][f"{m}/{proto}/{method}"]
            print(f"{m}/{proto}/{method}".ljust(26), "over", s["over"], s["sig_over"], "max", s["max_excess_pct_alpha"], "hard_over", s["hard_over"],
                  "| nDCG 25/50/75", s["at25"]["ndcg"], s["at50"]["ndcg"], "±", s["at50"]["ndcg_ci"], s["at75"]["ndcg"], "| @50 red", s["at50"]["reduction"],
                  "hard", s["at50"]["risk_hard_pct"], "easy", s["at50"]["risk_easy_pct"], "a", s["at50"]["alpha_pct"], "nd h/e", s["at50"]["ndcg_hard"], s["at50"]["ndcg_easy"],
                  "S_hard", s["at50"]["size_hard"], "per-avoided", s["at50"]["per_avoided"], flush=True)
json.dump(out, open(os.path.join(RAW, "../temporal.json"), "w"), indent=1)
print(json.dumps({k: out[k] for k in ("auc", "data", "splits")}, indent=1))
