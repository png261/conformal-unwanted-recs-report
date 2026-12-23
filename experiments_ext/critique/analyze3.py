"""Per-group cost of a common threshold, and group-wise thresholds, in the same 200-split framework.
Usage: python analyze3.py  -> writes results/critique/groups.json"""
import json, os
import numpy as np
from lib import *
from analyze import by_run, T10

def agg(vals):
    p = np.array([np.mean(v, 0) for v in vals.values()])
    return p.mean(0), T10 * p.std(0, ddof=1) / np.sqrt(len(p))

def one(d, method, mode):
    L = d[f"{method}_calib_watch"]
    ch, th = d["calib_hard"].astype(bool), d["test_hard"].astype(bool)
    h0 = d["base_risk"].mean() / K
    risk, size, nd = d[f"{method}_risk"], d[f"{method}_size"], d[f"{method}_ndcg"]
    bn = d["base_ndcg"]
    n = len(th); ar = np.arange(n)
    rows = []
    for fr in FRACS:
        a = h0 * fr
        if mode == "common":
            g = np.full(n, pick(crc_bound(L), a))
        else:
            gh, ge = pick(crc_bound(L[ch]), a), pick(crc_bound(L[~ch]), a)
            g = np.where(th, gh, ge)
        r = risk[ar, g] / K; s = size[ar, g]; q = nd[ar, 2, g].astype(float)
        rows.append([a, r.mean(), r[th].mean(), r[~th].mean(), q.mean(), q[th].mean(), q[~th].mean(),
                     s.mean(), s[th].mean(), s[~th].mean(), bn[th].mean(), bn[~th].mean(), bn.mean()])
    return np.array(rows)

out = {}
for model in ("lightgcl", "userprior", "useritem", "userlgcl"):
    for method in ("remove", "hybrid"):
        for mode in ("common", "group"):
            vals = {}
            for run, fs in by_run(files(model, "inter")).items():
                vals[run] = [one(np.load(f), method, mode) for f in fs]
            m, h = agg(vals)
            lv = slice(0, 24)
            ex = lambda c: [int((m[lv, c] > m[lv, 0]).sum()), int((m[lv, c] - h[lv, c] > m[lv, 0]).sum())]
            i = 12
            out[f"{model}/{method}/{mode}"] = dict(
                alpha=m[i, 0] * 100, risk=m[i, 1] * 100, risk_hard=m[i, 2] * 100, risk_easy=m[i, 3] * 100,
                ndcg=m[i, 4], ndcg_hard=m[i, 5], ndcg_easy=m[i, 6], size=m[i, 7], size_hard=m[i, 8], size_easy=m[i, 9],
                base_ndcg_hard=m[i, 10], base_ndcg_easy=m[i, 11], base_ndcg=m[i, 12],
                ci_ndcg=h[i, 4], ci_risk_hard=h[i, 2] * 100,
                exceed_all=ex(1), exceed_hard=ex(2), exceed_easy=ex(3), nruns=len(vals), nsplits=sum(len(v) for v in vals.values()))
            print(model, method, mode, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out[f"{model}/{method}/{mode}"].items()}, flush=True)
json.dump(out, open(os.path.join(RAW, "../groups.json"), "w"), indent=1)
