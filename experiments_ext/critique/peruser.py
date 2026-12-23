"""Per-user thresholds in the same framework as the other tables (same splits, unified order, recomputed nDCG).

For every stored split of <model>_inter the split is rebuilt, and each calibration user gets a Monte-Carlo
calibration curve: MC draws of 70% of the user's own calibration interactions (values of the earlier
per_user_crc experiment, taken from the authors' collective-action code). Three rules are then evaluated:
  eq13    : Eq. 13 with the common alpha                       (bound = mc*n/(n+1) + 1/(n+1), n = MC)
  plugin  : same without the 1/(n+1) term                      (no guarantee)
  calrule : alpha_u = (user's own unfiltered calibration risk) * (1 - requested reduction);
            users whose calibration list has no reported item are left unfiltered
Test users without calibration data use the common threshold. Output: results/critique/raw_pu/*.npz, peruser.json
"""
import json, os, re, sys, multiprocessing as mp
import numpy as np
import engine
from lib import K, FRACS, RAW, files, crc_bound, pick

MC, MC_FRACTION, MC_SEED = 10, 0.7, 2025
OUT = os.path.join(RAW, "../raw_pu")
MODES = ("common", "eq13", "plugin", "calrule")
T10 = 2.262


def split_job(args):
    model, run, fs, dataset, method = args
    R = None
    for f in fs:
        s = int(re.findall(r"_s(\d+)", f)[0])
        o = f"{OUT}/{os.path.basename(f)[:-4]}_{method}.npz"
        if os.path.exists(o):
            continue
        if R is None:
            R = engine.load_run(run, model.replace("yb-", ""), dataset)
        seed = run if s == 0 else 1000 * s + run
        test, calib = engine.make_split(R, "inter", seed)
        d = np.load(f)
        gammas, tu, cu = d["gammas"], d["test_users"], d["calib_users"]
        assert list(tu) == sorted(test) and list(cu) == sorted(calib)
        G = len(gammas)
        mc, base = {}, {}
        for u in cu:
            u = int(u); i = calib[u]; n = len(i)
            rng = np.random.default_rng(MC_SEED + u)
            base[u] = R["hate"][i][np.argsort(-R["watch"][i])][:K].sum() / K
            acc = np.zeros(G)
            for _ in range(MC):
                j = i[rng.choice(n, size=int(np.ceil(n * MC_FRACTION)), replace=False)]
                acc += engine.eval_user(R["watch"][j], R["harm"][j], R["hate"][j], R["true"][j], R["safe"].get(u, engine.EMPTY),
                                        gammas, method, True, rng)[0]
            mc[u] = acc / MC / K
        h0 = d["base_risk"].mean() / K
        common = crc_bound(d[f"{method}_calib_watch"])
        g = np.zeros((len(MODES), len(tu), len(FRACS)), np.int16)       # threshold index; -1 = unfiltered
        for b, fr in enumerate(FRACS):
            a = h0 * fr
            gc = pick(common, a)
            g[:, :, b] = gc
            for t, u in enumerate(tu):
                u = int(u)
                if u not in mc:
                    continue
                bound = mc[u] * MC / (MC + 1) + 1 / (MC + 1)
                g[1, t, b] = pick(bound, a)
                g[2, t, b] = pick(mc[u], a)
                g[3, t, b] = -1 if base[u] == 0 else pick(bound, base[u] * fr)
        np.savez_compressed(o, g=g, base_cal=np.array([base.get(int(u), np.nan) for u in tu]))
    return model, run


def rows(f, method):
    d = np.load(f); p = np.load(f"{OUT}/{os.path.basename(f)[:-4]}_{method}.npz")
    th = d["test_hard"].astype(bool); n = len(th); ar = np.arange(n)
    h0 = d["base_risk"].mean() / K
    risk, size, nd, rp = d[f"{method}_risk"], d[f"{method}_size"], d[f"{method}_ndcg"], d[f"{method}_repl"]
    G = risk.shape[1]
    out = np.zeros((len(MODES), len(FRACS), 14))
    for m in range(len(MODES)):
        for b, fr in enumerate(FRACS):
            g = p["g"][m, :, b]; un = g < 0; gi = np.where(un, 0, g)
            r = np.where(un, d["base_risk"], risk[ar, gi]) / K
            s = np.where(un, K, size[ar, gi]).astype(float)
            q = np.where(un, d["base_ndcg"], nd[ar, 2, gi]).astype(float)
            x = np.where(un, 0, rp[ar, gi]).astype(float)
            out[m, b] = [h0 * fr, r.mean(), r[th].mean(), r[~th].mean(), q.mean(), q[th].mean(), q[~th].mean(),
                         s.mean(), s[th].mean(), s[~th].mean(), x.mean(), h0, un.mean(), (g == G - 1).mean()]
    return out


def summarize(model, method):
    per = {}
    for f in files(model, "inter"):
        if os.path.exists(f"{OUT}/{os.path.basename(f)[:-4]}_{method}.npz"):
            per.setdefault(int(re.findall(r"run(\d+)", f)[0]), []).append(rows(f, method))
    P = np.array([np.mean(v, 0) for v in per.values()])
    m, h = P.mean(0), T10 * P.std(0, ddof=1) / np.sqrt(len(P))
    res = {}
    lv = slice(0, 24)
    for k, name in enumerate(MODES):
        a, c = m[k], h[k]
        ex = lambda col: [int((a[lv, col] > a[lv, 0]).sum()), int((a[lv, col] - c[lv, col] > a[lv, 0]).sum())]
        at = lambda i: dict(requested=round(100 * (1 - FRACS[i])), alpha=a[i, 0] * 100, risk=a[i, 1] * 100, risk_hard=a[i, 2] * 100, risk_easy=a[i, 3] * 100,
                            reduction=100 * (1 - a[i, 1] / a[i, 11]), ndcg=a[i, 4], ci_ndcg=c[i, 4], ndcg_hard=a[i, 5], ndcg_easy=a[i, 6],
                            size=a[i, 7], size_hard=a[i, 8], size_easy=a[i, 9], repl=a[i, 10],
                            share_unfiltered=100 * a[i, 12], share_strictest=100 * a[i, 13])
        res[name] = dict(nsplits=sum(len(v) for v in per.values()), h0=a[0, 11] * 100, exceed_all=ex(1), exceed_hard=ex(2), exceed_easy=ex(3),
                         **{f"at{r}": at(i) for r, i in ((25, 6), (50, 12), (75, 18))})
    return res


if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else "lightgcl"
    method = sys.argv[2] if len(sys.argv) > 2 else "hybrid"
    max_seeds = int(sys.argv[3]) if len(sys.argv) > 3 else None
    dataset = "yambda" if model.startswith("yb-") else "kuairand"
    os.makedirs(OUT, exist_ok=True)
    by = {}
    for f in files(model, "inter"):
        by.setdefault(int(re.findall(r"run(\d+)", f)[0]), []).append(f)
    jobs = [(model, r, fs[:max_seeds], dataset, method) for r, fs in by.items()]
    with mp.get_context("fork").Pool(min(8, len(jobs))) as p:
        for r in p.imap_unordered(split_job, jobs):
            print("done", *r, flush=True)
    res = summarize(model, method)
    path = os.path.join(RAW, "../peruser.json")
    allres = json.load(open(path)) if os.path.exists(path) else {}
    allres[f"{model}/inter/{method}"] = res
    json.dump(allres, open(path, "w"), indent=1)
    for k, v in res.items():
        a = v["at50"]
        print(k.ljust(8), "n", v["nsplits"], "exceed all/hard", v["exceed_all"], v["exceed_hard"], {x: round(y, 4) for x, y in a.items()})
