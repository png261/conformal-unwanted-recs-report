"""Số liệu cho hình 4.9 (Yambda) và hình 6.x (ngưỡng theo nhóm, từng người dùng, 10 run).

Chạy: mitigating-harm-recsys/.venv/bin/python scripts/make_ext_figs.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report/latex/figures"
SRC = ROOT / "slides/data"
MODELS = ["lightgcl", "gformer", "siren", "sigformer"]


def yambda():
    main, band = {}, {}
    for method in ["remove", "replace"]:
        for m in MODELS:
            d = pd.read_table(SRC / f"yambda_{method}_{m}.dat", sep=r"\s+")
            b = pd.read_table(SRC / f"yambda_{method}_{m}_band.dat", sep=r"\s+")
            main["x"], band["x"] = d.x, b.x
            for col, name in [("emp_raw", "emp"), ("ndcg", "ndcg"), ("size", "size")]:
                main[f"{m}_{method}_{name}"] = d[col]
                band[f"{m}_{method}_{name}"] = b[col]
    pd.DataFrame(main).round(5).to_csv(OUT / "fig_4_9_yambda.dat", sep=" ", index=False)
    pd.DataFrame(band).round(5).to_csv(OUT / "fig_4_9_yambda_band.dat", sep=" ", index=False)


def thresholds():
    rows = []
    for method in ["hybrid", "remove"]:
        d = pd.concat(pd.read_csv(ROOT / f"results/per_user_crc/per_user_{method}_lightgcl_run{r}.csv") for r in range(10))
        rows.append(d)
        g = d[d.alpha > 0].assign(red=lambda x: (x.reduction * 100).round(4))
        for users in ["all_hard", "all_easy", "all", "calibrated"]:
            out = {}
            for a in ["global", "group", "pu_eq13"]:
                m = g[(g.users == users) & (g.approach == a)].groupby("red")[["alpha", "risk", "ndcg"]].mean()
                if m.empty:
                    continue
                out["alpha"] = m.alpha * 100
                out[f"{a}_risk"] = m.risk * 100
                out[f"{a}_ndcg"] = m.ndcg
            if out:
                pd.DataFrame(out).round(6).reset_index().to_csv(OUT / f"fig_6_1_{method}_{users}.dat", sep=" ", index=False)
    return pd.concat(rows)


def report(d):
    for (method, users), g in d.groupby(["method", "users"]):
        print(method, users, "n=%.0f" % g.n_users.mean())
        for a, x in g.groupby("approach"):
            if a == "unfiltered":
                print(f"  {a:12s} risk={x.risk.mean()*100:.3f} ndcg={x.ndcg.mean():.3f}")
                continue
            p = x[(x.reduction - 0.5).abs() < 1e-6]
            v = x[x.alpha > 0]
            m = v.groupby(v.reduction.round(6))[["risk", "alpha"]].mean()
            print(f"  {a:12s} risk={p.risk.mean()*100:.3f}±{p.risk.std()*100:.3f} ndcg={p.ndcg.mean():.3f}±{p.ndcg.std():.3f} size={p['size'].mean():.1f} repl={p.replaced.mean():.2f} unf={p.share_unfiltered.mean():.3f} strict={p.share_strictest.mean():.3f} viol={(v.risk>v.alpha).sum()}/{len(v)} mean={(m.risk>m.alpha).sum()}/{len(m)}")


if __name__ == "__main__":
    yambda()
    report(thresholds())
