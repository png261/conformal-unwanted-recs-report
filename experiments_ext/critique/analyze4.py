"""User-split versions of the Chapter 5 tables, the per-user-threshold limit case, and the risk of an all-replacement list."""
import json, os, sys
import numpy as np
from lib import *
from analyze import by_run, T10

def agg(vals):
    p = np.array([np.mean(v, 0) for v in vals.values()])
    return p.mean(0), T10 * p.std(0, ddof=1) / np.sqrt(len(p))

def one(d, method, mode, weight=1.0):
    L = d[f"{method}_calib_watch"]
    ch, th = d["calib_hard"].astype(bool), d["test_hard"].astype(bool)
    h0 = d["base_risk"].mean() / K
    risk, size, nd, rp = d[f"{method}_risk"], d[f"{method}_size"], d[f"{method}_ndcg"], d[f"{method}_repl"]
    n = len(th); ar = np.arange(n); G = L.shape[1]
    rows = []
    for fr in FRACS:
        a = h0 * fr
        if mode == "common": g = np.full(n, pick(crc_bound(L, weight=weight), a))
        elif mode == "group": g = np.where(th, pick(crc_bound(L[ch], weight=weight), a), pick(crc_bound(L[~ch], weight=weight), a))
        else: g = np.full(n, G - 1)          # per-user thresholds when 1/(Q_u+1) > alpha for every user: no solution, strictest level
        r = risk[ar, g] / K; s = size[ar, g]; q = nd[ar, 2, g].astype(float)
        rows.append([a, r.mean(), r[th].mean(), r[~th].mean(), q.mean(), q[th].mean(), q[~th].mean(), s.mean(), s[th].mean(), s[~th].mean(), rp[ar, g].mean(), h0])
    return np.array(rows)

def summ(model, proto, method, mode, weight=1.0):
    vals = {}
    for run, fs in by_run(files(model, proto)).items():
        vals[run] = [one(np.load(f), method, mode, weight) for f in fs]
    if not vals: return None
    m, h = agg(vals); lv = slice(0, 24)
    ex = lambda c: [int((m[lv, c] > m[lv, 0]).sum()), int((m[lv, c] - h[lv, c] > m[lv, 0]).sum())]
    i = 12
    return dict(alpha=m[i, 0] * 100, h0=m[i, 11] * 100, risk=m[i, 1] * 100, risk_hard=m[i, 2] * 100, risk_easy=m[i, 3] * 100,
                reduction=100 * (1 - m[i, 1] / m[i, 11]), ndcg25=m[6, 4], ndcg=m[i, 4], ndcg75=m[18, 4], ci_ndcg=h[i, 4],
                ndcg_hard=m[i, 5], ndcg_easy=m[i, 6], size=m[i, 7], size_hard=m[i, 8], size_easy=m[i, 9], repl=m[i, 10],
                exceed_all=ex(1), exceed_hard=ex(2), mean_excess_pct_h0=float(((m[lv, 1] - m[lv, 0]) / m[lv, 11]).mean() * 100),
                last_risk=m[23, 1] * 100, last_alpha=m[23, 0] * 100, last_size=m[23, 7], last_repl=m[23, 10], nsplits=sum(len(v) for v in vals.values()))

out = {}
jobs = [(m, p, "hybrid", md, 1.0) for m in ("lightgcl", "userprior", "useritem", "userlgcl") for p in ("inter", "user") for md in ("common", "group")]
jobs += [(m, p, "remove", "common", 1.0) for m in ("lightgcl", "userprior", "useritem", "userlgcl") for p in ("inter", "user")]
jobs += [("lightgcl", "inter", "hybrid", "peruser", 1.0), ("lightgcl", "inter", "remove", "peruser", 1.0)]
jobs += [("yb-" + m, p, meth, "common", 1.0) for m in ("lightgcl", "userprior", "useritem") for p in ("inter", "user") for meth in ("hybrid", "remove")]
jobs += [("yb-lightgcl", "user", "hybrid", "peruser", 1.0), ("lightgcl", "user", "hybrid", "peruser", 1.0)]
for j in jobs:
    r = summ(*j)
    if r is None: continue
    out["/".join(map(str, j[:4]))] = r
    print("/".join(map(str, j[:4])), {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
json.dump(out, open(os.path.join(RAW, "../groups2.json"), "w"), indent=1)
