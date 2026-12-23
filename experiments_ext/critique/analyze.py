"""Post-hoc analysis of the stored curves. Usage: analyze.py <section> ..."""
import json, sys, re
import numpy as np
from lib import *

T10 = 2.262  # t quantile, 9 d.o.f.


def by_run(fs):
    out = {}
    for f in fs:
        out.setdefault(int(re.findall(r"run(\d+)", f)[0]), []).append(f)
    return out


def guarantee(model, protocol, method, rank="harm", correct=True, users=None, max_seeds=None, envelope=False):
    """Excess risk (risk - alpha)/H0 per alpha level: mean over seeds inside a run, then mean and CI over runs."""
    per_run, single, extra = [], [], []
    for run, fs in by_run(files(model, protocol)).items():
        ex = []
        for f in fs[:max_seeds]:
            d = np.load(f)
            u = None if users is None else users(d)
            r, h0 = evaluate(d, method, rank, correct, u, envelope=envelope)
            ex.append((r[:, 1] - r[:, 0]) / h0)
            extra.append(r)
        single.append(ex[0])
        per_run.append(np.mean(ex, 0))
    P, S = np.array(per_run)[:, :-1], np.array(single)[:, :-1]       # drop alpha = 0
    m, se = P.mean(0), P.std(0, ddof=1) / np.sqrt(len(P))
    E = np.array(extra)
    fr = FRACS[:-1]
    return dict(n_splits=len(E), levels_over=int((m > 0).sum()), levels_sig_over=int((m - T10 * se > 0).sum()),
                levels_sig_under=int((m + T10 * se < 0).sum()),
                max_excess_rel_alpha=float(np.max(m / fr)), mean_excess_pct_H0=float(100 * m.mean()),
                split_points_over=f"{int((np.array([e for e in E[:, :-1, 1] - E[:, :-1, 0]]) > 0).sum())}/{E.shape[0] * 24}",
                authors10_levels_over=int((S.mean(0) > 0).sum()),
                at50=dict(zip(["alpha", "risk", "size", "repl", "nd_auth", "nd_align", "nd_fix"], E[:, 12, :7].mean(0).round(5).tolist())),
                excess_curve_pct_H0=(100 * m).round(2).tolist(), ci_half=(100 * T10 * se).round(2).tolist())


if __name__ == "__main__":
    sec = sys.argv[1]
    if sec == "guarantee":
        model = sys.argv[2] if len(sys.argv) > 2 else "lightgcl"
        res = {}
        for proto in ("inter", "user"):
            for method in ("remove", "hybrid"):
                for rank in ("harm", "watch"):
                    res[f"{proto}/{method}/calib-rank={rank}"] = guarantee(model, proto, method, rank)
        for method in ("remove", "hybrid"):
            for rank in ("harm", "watch"):
                res[f"inter/{method}/calib-rank={rank}/test users in calib"] = guarantee(model, "inter", method, rank, users=lambda d: d["test_in_calib"])
                res[f"inter/{method}/calib-rank={rank}/test users NOT in calib"] = guarantee(model, "inter", method, rank, users=lambda d: ~d["test_in_calib"])
        for proto in ("inter", "user"):
            for method in ("remove", "hybrid"):
                res[f"{proto}/{method}/calib-rank=watch/envelope"] = guarantee(model, proto, method, "watch", envelope=True)
        for k, v in res.items():
            c = v.pop("excess_curve_pct_H0"); h = v.pop("ci_half")
            print(k); print("   ", json.dumps(v)); print("    excess %H0:", c[::3], "±", h[::3])
