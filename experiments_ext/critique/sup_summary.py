"""Supervised risk scores against the closed-form ones: same splits, same threshold rule. Usage: sup_summary.py [--yambda]"""
import sys, json, re
import numpy as np
from lib import *
from analyze import by_run, guarantee, T10

YB = "--yambda" in sys.argv
PRE = "yb-" if YB else ""
MODELS = ["lightgcl", "userprior", "useritem", "suplr", "supgbdt"] + ([] if YB else ["ncfharm"])
MAIN = "remove" if YB else "hybrid"
LV = {25: 6, 50: 12, 75: 18}


def curve(model, proto, method, envelope=False, users=None):
    """Per run: mean over its splits of (rows of evaluate). Returns runs x levels x cols."""
    out = []
    for run, fs in by_run(files(PRE + model, proto)).items():
        rs = []
        for f in fs:
            d = np.load(f)
            rs.append(evaluate(d, method, "watch", users=None if users is None else users(d), envelope=envelope)[0])
        out.append(np.mean(rs, 0))
    return np.array(out)


res = {}
for m in MODELS:
    if not files(PRE + m, "inter"):
        continue
    r = {}
    for tag, proto, env in (("main", "inter", False), ("envelope", "inter", True), ("user", "user", False), ("user+envelope", "user", True)):
        c = curve(m, proto, MAIN, env)
        g = guarantee(PRE + m, proto, MAIN, "watch", envelope=env)
        r[tag] = dict(ndcg={k: round(float(c[:, i, 6].mean()), 3) for k, i in LV.items()},
                      ci50=round(float(T10 * c[:, 12, 6].std(ddof=1) / np.sqrt(len(c))), 3),
                      risk50_pct=round(float(100 * c[:, 12, 1].mean()), 4), alpha50_pct=round(float(100 * c[:, 12, 0].mean()), 4),
                      size50=round(float(c[:, 12, 2].mean()), 2), over=g["levels_over"], sig_over=g["levels_sig_over"], n_splits=g["n_splits"])
    for grp, fn in (("hard", lambda d: d["test_hard"].astype(bool)), ("easy", lambda d: ~d["test_hard"].astype(bool))):
        c = curve(m, "inter", MAIN, users=fn)
        r[grp] = dict(risk50_pct=round(float(100 * c[:, 12, 1].mean()), 4), ndcg50=round(float(c[:, 12, 6].mean()), 3), size50=round(float(c[:, 12, 2].mean()), 2))
    res[m] = r
    print(m, json.dumps(r), flush=True)
json.dump(res, open(f"../../results/critique/sup_summary{'_yb' if YB else ''}.json", "w"), indent=1)
