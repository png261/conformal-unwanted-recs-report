"""Figure data (report/latex/figures/fig_c*.dat) and results/critique/summary.json from the stored curves.

Usage: figs.py [kuairand|yambda]
"""
import json, os, re, sys
import numpy as np
import pandas as pd
from lib import *
from analyze import by_run, T10

DS = sys.argv[1] if len(sys.argv) > 1 else "kuairand"
PFX = {"kuairand": "", "yambda": "yb-"}[DS]
TAG = {"kuairand": "", "yambda": "_yb"}[DS]
WEIGHT = {"kuairand": 1.0, "yambda": 1.2}[DS]     # only used for the "authors" variants on Yambda
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
FIG = f"{ROOT}/report/latex/figures"
RED = 100 * (1 - FRACS)
COLS = ["alpha", "risk", "size", "repl", "nd_auth", "nd_align", "nd_fix", "g"]


def curves(model, proto, specs):
    """specs: name -> kwargs of evaluate (plus 'users': function of the split). Returns name -> (mean, ci, per-run array)."""
    acc = {k: {} for k in specs}
    h0s = []
    for run, fs in by_run(files(PFX + model, proto)).items():
        for f in fs:
            d = np.load(f)
            d = {k: d[k] for k in d.files}
            for name, kw in specs.items():
                kw = dict(kw)
                u = kw.pop("users", None)
                r, h0 = evaluate(d, users=None if u is None else u(d), **kw)
                acc[name].setdefault(run, []).append(np.column_stack([r, (r[:, 1] - r[:, 0]) / h0 * 100, 100 * (1 - r[:, 1] / h0)]))
            h0s.append(h0)
    out = {}
    for name, a in acc.items():
        p = np.array([np.mean(v, 0) for v in a.values()])
        out[name] = (p.mean(0), T10 * p.std(0, ddof=1) / np.sqrt(len(p)), p, sum(len(v) for v in a.values()))
    return out, float(np.mean(h0s))


def stat(c, lv=12):
    m, ci, p, n = c
    ex, exci = m[:-1, 8], ci[:-1, 8]
    return dict(n_splits=n, levels_over=int((ex > 0).sum()), levels_sig_over=int((ex - exci > 0).sum()),
                max_excess_pct_alpha=round(float(np.max(ex / (100 * FRACS[:-1]))) * 100, 1),
                at=dict(requested=float(RED[lv]), actual_reduction=round(float(m[lv, 9]), 1), actual_ci=round(float(ci[lv, 9]), 1),
                        risk_pct=round(float(100 * m[lv, 1]), 4), alpha_pct=round(float(100 * m[lv, 0]), 4), size=round(float(m[lv, 2]), 2),
                        replaced=round(float(m[lv, 3]), 2), ndcg_authors=round(float(m[lv, 4]), 3), ndcg_aligned=round(float(m[lv, 5]), 3),
                        ndcg_fixed=round(float(m[lv, 6]), 3), ndcg_fixed_ci=round(float(ci[lv, 6]), 3)))


S = {}
incal = lambda d: d["test_in_calib"]
notcal = lambda d: ~d["test_in_calib"]
main_model = "lightgcl"

# ---- guarantee: authors' pipeline vs consistent ranking vs user-level split
spec = {}
for m in ("remove", "hybrid"):
    spec[f"{m}_authors"] = dict(method=m, rank="harm", weight=WEIGHT)
    spec[f"{m}_w1"] = dict(method=m, rank="harm")
    spec[f"{m}_watch"] = dict(method=m, rank="watch")
    spec[f"{m}_watch_env"] = dict(method=m, rank="watch", envelope=True)
    spec[f"{m}_naive"] = dict(method=m, rank="watch", correct=False)
    spec[f"{m}_authors_incal"] = dict(method=m, rank="harm", weight=WEIGHT, users=incal)
    spec[f"{m}_authors_notcal"] = dict(method=m, rank="harm", weight=WEIGHT, users=notcal)
    spec[f"{m}_watch_incal"] = dict(method=m, rank="watch", users=incal)
ci, h0 = curves(main_model, "inter", spec)
S["H0_pct"] = round(100 * h0, 4)
S["inter"] = {k: stat(v) for k, v in ci.items()}
spec_u = {f"{m}_{n}": dict(method=m, **kw) for m in ("remove", "hybrid")
          for n, kw in dict(watch=dict(rank="watch"), harm=dict(rank="harm"), naive=dict(rank="watch", correct=False),
                            watch_env=dict(rank="watch", envelope=True)).items()}
cu, h0u = curves(main_model, "user", spec_u)
S["user"] = {k: stat(v) for k, v in cu.items()}
out = {"red": RED[:-1]}
for name, src, key in [("hyb_auth", ci, "hybrid_authors"), ("hyb_watch", ci, "hybrid_watch"), ("rem_auth", ci, "remove_authors"),
                       ("rem_incal", ci, "remove_authors_incal"), ("rem_notcal", ci, "remove_authors_notcal"),
                       ("hyb_incal", ci, "hybrid_authors_incal"), ("rem_user_naive", cu, "remove_naive"), ("rem_user", cu, "remove_watch")]:
    out[name], out[name + "_lo"], out[name + "_hi"] = src[key][0][:-1, 8], src[key][0][:-1, 8] - src[key][1][:-1, 8], src[key][0][:-1, 8] + src[key][1][:-1, 8]
pd.DataFrame(out).round(3).to_csv(f"{FIG}/fig_c1_excess{TAG}.dat", sep=" ", index=False)

# ---- nDCG: authors' computation vs corrected
out = {"red": RED}
for m in ("remove", "hybrid"):
    a = ci[f"{m}_authors"][0]
    out[f"{m}_auth"], out[f"{m}_align"], out[f"{m}_fix"], out[f"{m}_size"] = a[:, 4], a[:, 5], a[:, 6], a[:, 2]
pd.DataFrame(out).round(4).to_csv(f"{FIG}/fig_c2_ndcg{TAG}.dat", sep=" ", index=False)

# ---- trade-off of every risk score (consistent ranking, CRC)
S["models"] = {}
models = [m for m in ["lightgcl", "gformer", "siren", "sigformer", "random", "userprior", "useritem", "userlgcl", "suplr", "supgbdt", "ncfharm"] if files(PFX + m, "inter")]
for model in models:
    def hard(d): return d["test_hard"]
    def easy(d): return ~d["test_hard"]
    sp = {}
    for m in ("remove", "hybrid"):
        sp[m] = dict(method=m, rank="watch")
        sp[m + "_authors"] = dict(method=m, rank="harm", weight=WEIGHT)
        sp[m + "_hard"] = dict(method=m, rank="watch", users=hard)
        sp[m + "_easy"] = dict(method=m, rank="watch", users=easy)
    c, h = curves(model, "inter", sp)
    S["models"][model] = {}
    out = {"red": RED}
    for m in ("remove", "hybrid"):
        a = c[m][0]
        touched = (K - a[:, 2]) + a[:, 3]
        avoided = np.maximum((h - a[:, 1]) * K, 1e-9)
        out[f"{m}_act"], out[f"{m}_fix"], out[f"{m}_size"], out[f"{m}_touched"] = a[:, 9], a[:, 6], a[:, 2], touched
        out[f"{m}_hard"], out[f"{m}_easy"], out[f"{m}_alpha"] = 100 * c[m + "_hard"][0][:, 1], 100 * c[m + "_easy"][0][:, 1], 100 * a[:, 0]
        S["models"][model][m] = {str(int(RED[lv])): dict(stat(c[m], lv)["at"], touched_per_list=round(float(touched[lv]), 2),
                                                          touched_per_avoided=round(float(touched[lv] / avoided[lv]), 0),
                                                          risk_hard_pct=round(float(100 * c[m + "_hard"][0][lv, 1]), 4),
                                                          risk_easy_pct=round(float(100 * c[m + "_easy"][0][lv, 1]), 4)) for lv in (6, 12, 18)}
        S["models"][model][m]["guarantee"] = {k: stat(c[m])[k] for k in ("n_splits", "levels_over", "levels_sig_over", "max_excess_pct_alpha")}
        S["models"][model][m]["guarantee_authors_pipeline"] = {k: stat(c[m + "_authors"])[k] for k in ("levels_over", "levels_sig_over", "max_excess_pct_alpha")}
        S["models"][model][m]["authors_at50"] = stat(c[m + "_authors"])["at"]
    pd.DataFrame(out).round(4).to_csv(f"{FIG}/fig_c3_{model}{TAG}.dat", sep=" ", index=False)

# ---- size of the calibration set
out = {"red": RED}
S["calib_size"] = {}
fs = files(PFX + main_model, "inter")
n_all = int(np.mean([np.load(f)["calib_users"].shape[0] for f in fs[:10]]))
for n in (500, 1000, 2000, None):
    if n is not None and n >= n_all:
        continue
    acc = {}
    for run, ff in by_run(fs).items():
        for f in ff:
            d = np.load(f); d = {k: d[k] for k in d.files}
            L = d["remove_calib_watch"]
            rows = None if n is None else np.random.default_rng(n).choice(L.shape[0], n, replace=False)
            r, h0 = evaluate(d, "remove", "watch", calib_rows=rows)
            acc.setdefault(run, []).append(np.column_stack([100 * (1 - r[:, 1] / h0), r[:, 6], r[:, 2]]))
    p = np.array([np.mean(v, 0) for v in acc.values()]).mean(0)
    nn = n or n_all
    out[f"n{nn if n else 'all'}"] = p[:, 0]
    S["calib_size"][str(nn)] = dict(correction_pct_of_H0=round(100 / (nn + 1) / (100 * h0) * 100, 1), no_solution_above_reduction=round(100 * (1 - 1 / ((nn + 1) * h0)), 1),
                                    actual_at_25_50_75=p[[6, 12, 18], 0].round(1).tolist(), ndcg_fixed_at_25_50_75=p[[6, 12, 18], 1].round(3).tolist(),
                                    size_at_25_50_75=p[[6, 12, 18], 2].round(2).tolist())
pd.DataFrame(out).round(2).to_csv(f"{FIG}/fig_c4_n{TAG}.dat", sep=" ", index=False)

json.dump(S, open(f"{ROOT}/results/critique/summary{TAG}.json", "w"), indent=1)
print(json.dumps(S, indent=1))
