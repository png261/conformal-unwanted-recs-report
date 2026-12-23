import sys, json
sys.argv = [sys.argv[0]] + sys.argv[1:]
import numpy as np
from lib import *
from analyze import by_run, T10
PFX = sys.argv[1] if len(sys.argv) > 1 else ""
out = {}
for model in ["lightgcl", "gformer", "siren", "sigformer", "random", "userprior", "useritem", "userlgcl"]:
    for proto in ("inter", "user"):
        fs = files(PFX + model, proto)
        if not fs: continue
        for method in ("remove", "hybrid"):
            for name, kw in dict(crc=dict(rank="watch"), naive=dict(rank="watch", correct=False)).items():
                acc = {}
                for run, ff in by_run(fs).items():
                    for f in ff:
                        d = np.load(f); d = {k: d[k] for k in d.files}
                        r, h0 = evaluate(d, method, **kw)
                        acc.setdefault(run, []).append((r[:-1, 1] - r[:-1, 0]) / h0 * 100)
                p = np.array([np.mean(v, 0) for v in acc.values()])
                m, ci = p.mean(0), T10 * p.std(0, ddof=1) / np.sqrt(len(p))
                out[f"{model}/{proto}/{method}/{name}"] = dict(over=int((m > 0).sum()), sig_over=int((m - ci > 0).sum()), sig_under=int((m + ci < 0).sum()),
                                                               max_pct_alpha=round(float(np.max(m / (100 * FRACS[:-1])) * 100), 1), mean_excess_pct_H0=round(float(m.mean()), 2))
                print(f"{model}/{proto}/{method}/{name}".ljust(34), out[f"{model}/{proto}/{method}/{name}"], flush=True)
json.dump(out, open(f"../../results/critique/guarantee_all{'_yb' if PFX else ''}.json", "w"), indent=1)
