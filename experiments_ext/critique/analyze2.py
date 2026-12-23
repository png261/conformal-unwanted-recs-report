"""More post-hoc sections: population, naive, subsample, ndcg, cost, monotone, who."""
import json, sys, re
import numpy as np
from lib import *
from analyze import by_run, T10


def agg(vals):
    """vals: {run: [value per seed]} -> mean over runs of the per-run mean, and CI half-width."""
    p = np.array([np.mean(v, 0) for v in vals.values()])
    return p.mean(0), (T10 * p.std(0, ddof=1) / np.sqrt(len(p)) if len(p) > 1 else p.mean(0) * 0)


def collect(model, proto, fn, max_seeds=None):
    out = {}
    for run, fs in by_run(files(model, proto)).items():
        out[run] = [fn(np.load(f)) for f in fs[:max_seeds]]
    return out


def show(name, m, h, fmt="%.4f"):
    m, h = np.atleast_1d(m), np.atleast_1d(h)
    print(f"  {name:58s}", "  ".join((fmt + "±" + fmt) % (a, b) for a, b in zip(m, h)))


sec = sys.argv[1]
model = sys.argv[2] if len(sys.argv) > 2 else "lightgcl"
MS = int(sys.argv[3]) if len(sys.argv) > 3 else None

if sec == "population":
    for proto in ("inter", "user"):
        print(proto)
        def f(d):
            ic = d["test_in_calib"]
            cal0 = {r: d[f"remove_calib_{r}"][:, 0].mean() / K * 100 for r in ("harm", "watch")}
            return [len(d["test_users"]), len(d["calib_users"]), ic.mean() * 100, np.median(d["test_n"]), np.median(d["calib_n"]),
                    d["base_risk"].mean() / K * 100, d["base_risk"][ic].mean() / K * 100 if ic.any() else 0,
                    d["base_risk"][~ic].mean() / K * 100 if (~ic).any() else 0, cal0["watch"], cal0["harm"],
                    d["test_hard"].mean() * 100, d["calib_hard"].mean() * 100]
        m, h = agg(collect(model, proto, f, MS))
        for n, a, b in zip(["test users", "calib users", "% test users also in calib", "median candidates per test list", "median candidates per calib list",
                            "unfiltered risk % test (all)", "unfiltered risk % test, users in calib", "unfiltered risk % test, users not in calib",
                            "unfiltered risk % calib lists, watch order", "unfiltered risk % calib lists, harm-score order (authors)",
                            "% hard users in test", "% hard users in calib"], m, h):
            show(n, a, b, "%.3f")

if sec == "naive":
    idx = [3, 6, 12, 18, 21]
    print("requested reduction:", (1 - FRACS[idx]).round(3))
    for proto in ("inter", "user"):
        for method in ("remove", "hybrid"):
            for rank in ("harm", "watch"):
                for corr in (True, False):
                    def f(d):
                        r, h0 = evaluate(d, method, rank, corr)
                        return np.concatenate([100 * (1 - r[idx, 1] / h0), r[idx, 6], [np.mean(r[:-1, 1] > r[:-1, 0])]])
                    m, h = agg(collect(model, proto, f, MS))
                    print(f"{proto}/{method}/rank={rank}/{'CRC' if corr else 'no 1/(n+1)'}")
                    show("actual reduction %", m[:5], h[:5], "%.1f"); show("nDCG fix", m[5:10], h[5:10], "%.3f"); show("share of points over alpha", m[10], h[10], "%.3f")

if sec == "subsample":
    for n in (500, 1000, 2000, None):
        def f(d):
            L = d["remove_calib_watch"]
            rows = None if n is None else np.random.default_rng(n).choice(L.shape[0], n, replace=False)
            r, h0 = evaluate(d, "remove", "watch", True, calib_rows=rows)
            nn = L.shape[0] if n is None else n
            pred = 1 - 1 / ((nn + 1) * h0)
            sat = 1 - FRACS[np.flatnonzero(r[:, 2] == 0).min()] if (r[:, 2] == 0).any() else 1
            return np.concatenate([[nn, 100 * pred, 100 * sat, 100 / (nn + 1) / h0], 100 * (1 - r[[6, 12, 18], 1] / h0), r[[6, 12, 18], 6]])
        m, h = agg(collect(model, "inter", f, MS))
        print("n =", n); show("n | no solution above this reduction % | first level with empty list % | 1/(n+1) as % of H0", m[:4], h[:4], "%.1f")
        show("actual reduction % at 25/50/75", m[4:7], h[4:7], "%.1f"); show("nDCG fix at 25/50/75", m[7:], h[7:], "%.3f")

if sec == "ndcg":
    idx = [0, 3, 6, 12, 18, 23]
    print("requested reduction:", (1 - FRACS[idx]).round(3))
    for method in ("remove", "hybrid"):
        def f(d):
            r, h0 = evaluate(d, method)
            g = int(r[0, 7])
            same = np.abs(d[f"{method}_ndcg"][:, 1, g].astype(float) - d["base_ndcg"]) < 2e-3
            return np.concatenate([r[idx, 4], r[idx, 5], r[idx, 6], r[idx, 2], [d["base_ndcg"].mean(), same.mean(),
                                   d[f"{method}_ndcg"][same, 0, g].astype(float).mean(), d["base_ndcg"][same].mean()]])
        m, h = agg(collect(model, "inter", f, MS))
        print(model, method)
        show("nDCG as computed by the authors' code", m[:6], h[:6], "%.3f"); show("nDCG, relevance aligned with the list", m[6:12], h[6:12], "%.3f")
        show("nDCG aligned, fixed ideal DCG", m[12:18], h[12:18], "%.3f"); show("|S|", m[18:24], h[18:24], "%.2f")
        show("unfiltered nDCG | share users w/ unchanged list at level 0 | their authors-nDCG | their true nDCG", m[24:], h[24:], "%.3f")

if sec == "cost":
    idx = [6, 12, 18]
    print("requested reduction:", (1 - FRACS[idx]).round(3))
    for method in ("remove", "hybrid"):
        def f(d):
            r, h0 = evaluate(d, method, "watch")
            avoided = (h0 - r[idx, 1]) * K
            touched = (K - r[idx, 2]) + r[idx, 3]
            return np.concatenate([100 * (1 - r[idx, 1] / h0), touched, touched / np.maximum(avoided, 1e-9), r[idx, 6]])
        m, h = agg(collect(model, "inter", f, MS))
        print(model, method)
        show("actual reduction %", m[:3], h[:3], "%.1f"); show("items removed or replaced per list", m[3:6], h[3:6], "%.2f")
        show("items touched per reported item avoided", m[6:9], h[6:9], "%.0f"); show("nDCG fix", m[9:], h[9:], "%.3f")

if sec == "monotone":
    for method in ("remove", "hybrid"):
        def f(d):
            R = d[f"{method}_risk"].astype(int)
            up = (np.diff(R, axis=1) > 0).any(1)
            C = d[f"{method}_calib_watch"].astype(int); H = d[f"{method}_calib_harm"].astype(int)
            mean_up = (np.diff(R.mean(0)) > 1e-12).sum()
            return [up.mean() * 100, up[d["base_risk"] > 0].mean() * 100, (np.diff(C, axis=1) > 0).any(1).mean() * 100,
                    (np.diff(H, axis=1) > 0).any(1).mean() * 100, mean_up, (np.diff(C.mean(0)) > 1e-12).sum()]
        m, h = agg(collect(model, "inter", f, MS))
        print(model, method)
        for n, a, b in zip(["% test users with a non-monotone risk curve", "  ... among users with a reported item in the unfiltered list",
                            "% calib users non-monotone (watch order)", "% calib users non-monotone (harm order)",
                            "# grid steps where mean test risk increases", "# grid steps where mean calib risk increases (watch)"], m, h):
            show(n, a, b, "%.2f")

if sec == "who":
    for method in ("remove", "hybrid"):
        def f(d):
            r, h0 = evaluate(d, method, "watch")
            g = int(r[12, 7])
            b = d["base_risk"].astype(int); R = d[f"{method}_risk"][:, g].astype(int)
            changed = (d[f"{method}_size"][:, g] < K) | (d[f"{method}_repl"][:, g] > 0) | (np.abs(d[f"{method}_ndcg"][:, 1, g].astype(float) - d["base_ndcg"]) > 2e-3)
            hard = d["test_hard"]
            top = np.argsort(-b)[: max(1, len(b) // 10)]
            return [100 * (b > 0).mean(), 100 * changed.mean(), 100 * changed[b == 0].mean(), 100 * b[top].sum() / b.sum(),
                    100 * b[hard].sum() / b.sum(), 100 * (R > 0).mean(), 100 * ((R > 0) & (b == 0)).mean(),
                    100 * b[hard].mean() / K, 100 * R[hard].mean() / K, 100 * b[~hard].mean() / K, 100 * R[~hard].mean() / K, 100 * r[12, 0]]
        m, h = agg(collect(model, "inter", f, MS))
        print(model, method, "(requested reduction 50%)")
        for n, a, b in zip(["% users with a reported item in the unfiltered top-20", "% users whose list is changed by the filter", "% users with NO reported item whose list is changed",
                            "% of all reported items held by the top 10% users", "% of all reported items held by 'hard' users (25%)",
                            "% users with a reported item after filtering", "% users who had none before but have one after",
                            "risk % hard before", "risk % hard after", "risk % easy before", "risk % easy after", "alpha %"], m, h):
            show(n, a, b, "%.3f")
