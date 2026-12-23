"""Common vs group-wise thresholds for the supervised risk scores (same computation as analyze3.py). -> results/critique/sup_groups.json"""
import json, os
import numpy as np
from lib import *
from analyze import by_run, T10


def one(d, method, mode):
    L = d[f"{method}_calib_watch"]
    ch, th = d["calib_hard"].astype(bool), d["test_hard"].astype(bool)
    h0 = d["base_risk"].mean() / K
    risk, size, nd, rp = d[f"{method}_risk"], d[f"{method}_size"], d[f"{method}_ndcg"], d[f"{method}_repl"]
    n = len(th); ar = np.arange(n)
    rows = []
    for fr in FRACS:
        a = h0 * fr
        g = np.full(n, pick(crc_bound(L), a)) if mode == "common" else np.where(th, pick(crc_bound(L[ch]), a), pick(crc_bound(L[~ch]), a))
        r = risk[ar, g] / K; s = size[ar, g]; q = nd[ar, 2, g].astype(float)
        rows.append([a, r.mean(), r[th].mean(), r[~th].mean(), q.mean(), q[th].mean(), q[~th].mean(), s.mean(), s[th].mean(), s[~th].mean(), rp[ar, g].mean()])
    return np.array(rows)


out = {}
for model, method in [(m, me) for m in ("suplr", "supgbdt", "ncfharm") for me in ("hybrid", "remove")] + [(m, me) for m in ("yb-suplr", "yb-supgbdt") for me in ("remove", "hybrid")]:
    for mode in ("common", "group"):
        vals = {run: [one(np.load(f), method, mode) for f in fs] for run, fs in by_run(files(model, "inter")).items()}
        p = np.array([np.mean(v, 0) for v in vals.values()]); m, h = p.mean(0), T10 * p.std(0, ddof=1) / np.sqrt(len(p))
        lv = slice(0, 24); ex = lambda c: [int((m[lv, c] > m[lv, 0]).sum()), int((m[lv, c] - h[lv, c] > m[lv, 0]).sum())]
        i = 12
        out[f"{model}/{method}/{mode}"] = dict(alpha=m[i, 0] * 100, risk=m[i, 1] * 100, risk_hard=m[i, 2] * 100, risk_easy=m[i, 3] * 100, ndcg=m[i, 4], ndcg_hard=m[i, 5],
                                               ndcg_easy=m[i, 6], size=m[i, 7], size_hard=m[i, 8], size_easy=m[i, 9], repl=m[i, 10], ci_ndcg=h[i, 4],
                                               exceed_all=ex(1), exceed_hard=ex(2), exceed_easy=ex(3))
        print(model, method, mode, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out[f"{model}/{method}/{mode}"].items()}, flush=True)
json.dump(out, open(os.path.join(RAW, "../sup_groups.json"), "w"), indent=1)
