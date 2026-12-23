"""Extra evaluations of the limits listed for the personalised risk scores (KuaiRand, interaction split, CRC with one common
threshold, unified order). Each block answers one limit of the report:
  groups : group of frequent reporters defined on held-out data (reports among the user's calibration interactions), not on the training rate
  bins   : results by size of the user's training history
  cold   : 20% of the users treated as new (their rate is replaced by the global rate)
  attack : a share of the users report the same 100 items; effect on the other users
  time   : rates built from the earlier half of the training interactions only, evaluation on the later half of the held-out ones
  msens  : shrinkage constants of the User x Item score
Usage: python limits.py [n_seeds] [runs...]   -> results/critique/limits/run*.pkl, results/critique/limits.json
"""
import json, os, pickle, re, sys, multiprocessing as mp
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import engine
from lib import K, FRACS, RAW, files, crc_bound, pick

OUT = os.path.join(RAW, "../limits")
CSV = os.path.join(engine.BASE, "../../KuaiRand-Harm/training/single_and_repeated_interactions_is_click.csv.gzip")
T10 = 2.262
COLD_FRAC, ATTACK_FRACS, N_TARGETS = 0.2, (0.0, 0.005, 0.01, 0.05), 100
MS = {"mi5": (100, 5), "mi80": (100, 80), "mu25": (25, 20), "mu400": (400, 20)}


def seed_of(run, s):
    return run if s == 0 else 1000 * s + run


def quant(h):
    return np.argsort(np.argsort(h, kind="stable"), kind="stable") / len(h)


def harm_prior(kind, train, uid, vid, lg, m_user=100, m_item=20, cold=None, item_add=None, p0=None):
    p0 = train["is_hate"].mean() if p0 is None else p0
    gu = train.groupby("user_id")["is_hate"].agg(["sum", "count"])
    pu = (gu["sum"] + m_user * p0) / (gu["count"] + m_user)
    p_u = pd.Series(uid).map(pu).fillna(p0).to_numpy() / p0
    if cold is not None:
        p_u[np.isin(uid, cold)] = 1.0
    if kind == "useritem":
        gi = train.groupby("video_id")["is_hate"].agg(["sum", "count"])
        if item_add:
            add = pd.Series(item_add)
            gi = gi.reindex(gi.index.union(add.index), fill_value=0)
            gi.loc[add.index, "sum"] += add.values
            gi.loc[add.index, "count"] += add.values
        q = (gi["sum"] + m_item * p0) / (gi["count"] + m_item)
        return -p_u * pd.Series(vid).map(q).fillna(p0).to_numpy() / p0
    o = np.lexsort((lg, uid))
    _, cnt = np.unique(uid[o], return_counts=True)
    pos = np.empty(len(uid))
    pos[o] = np.concatenate([(np.arange(c) + 0.5) / c for c in cnt])
    return -p_u + 1e-6 * pos


def levels(d, method, th, sub=None):
    """One split: metrics at the 25 levels. th: group mask over test users; sub: users kept in the means."""
    L = d[f"{method}_calib_watch"]
    h0 = d["base_risk"].mean() / K
    risk, size, nd, rp = d[f"{method}_risk"], d[f"{method}_size"], d[f"{method}_ndcg"], d[f"{method}_repl"]
    sub = np.ones(len(th), bool) if sub is None else sub
    a, b = sub & th, sub & ~th
    rows = []
    for fr in FRACS:
        g = pick(crc_bound(L), h0 * fr)
        r = risk[:, g] / K; q = nd[:, 2, g].astype(float); s = size[:, g].astype(float)
        rows.append([h0 * fr, r[sub].mean(), r[a].mean(), r[b].mean(), q[sub].mean(), q[a].mean(), q[b].mean(),
                     s[sub].mean(), s[a].mean(), s[b].mean(), rp[sub, g].mean(), h0, a.sum() / max(sub.sum(), 1), g,
                     d["base_risk"][a].mean() / K, d["base_ndcg"][a].mean(), d["base_risk"][sub].mean() / K, d["base_ndcg"][sub].mean()])
    return np.array(rows)


COLS = ["alpha", "risk", "risk_a", "risk_b", "ndcg", "ndcg_a", "ndcg_b", "size", "size_a", "size_b", "repl", "h0", "share_a", "g",
        "base_risk_a", "base_ndcg_a", "base_risk", "base_ndcg"]


def job(args):
    run, n_seeds = args
    f_out = f"{OUT}/run{run}.pkl"
    if os.path.exists(f_out):
        return run
    R = engine.load_run(run, "lightgcl")
    B = engine.BASE
    train = pd.read_table(f"{B}/training/train_{run}_False_0.3.txt", header=None, sep=" ", names=engine.COLS)
    temp = pd.read_table(f"{B}/training/test_calibration_{run}_False_0.3.txt", header=None, sep=" ", names=engine.COLS)
    uid, vid, lg = R["uid"], temp["video_id"].to_numpy(), R["harm"]
    assert (temp["user_id"].to_numpy() == uid).all()
    res = {}

    def put(key, arr):
        res.setdefault(key, []).append(arr)

    n_train = train.groupby("user_id").size()
    rng0 = np.random.default_rng(777 + run)
    users = np.array(sorted(set(train["user_id"].tolist()) | set(uid.tolist())))
    cold = rng0.choice(users, size=int(COLD_FRAC * len(users)), replace=False)
    cnt_held = pd.Series(vid).value_counts()
    targets = rng0.choice(cnt_held.index[cnt_held >= 30].to_numpy(), size=N_TARGETS, replace=False)
    attackers = {fr: rng0.choice(users, size=int(round(fr * len(users))), replace=False) for fr in ATTACK_FRACS}

    # ---- blocks that reuse the stored splits: groups, bins, standard numbers
    for model in ("lightgcl", "userprior", "useritem"):
        for f in files(model, "inter"):
            r, s = map(int, re.findall(r"run(\d+)_s(\d+)", f)[0])
            if r != run or s >= n_seeds:
                continue
            d = np.load(f)
            tu = d["test_users"]
            test, calib = engine.make_split(R, "inter", seed_of(run, s))
            assert list(tu) == sorted(test)
            has = np.array([u in calib for u in tu])
            rep = np.array([u in calib and R["hate"][calib[u]].sum() > 0 for u in tu])
            n = np.array([n_train.get(u, 0) for u in tu])
            e1, e2 = np.quantile(n, [1 / 3, 2 / 3])
            for m in ("hybrid", "remove"):
                put(f"std/{model}/{m}", levels(d, m, d["test_hard"].astype(bool)))
                put(f"groups/{model}/{m}", levels(d, m, rep, has))
                put(f"cold_ref/{model}/{m}", levels(d, m, np.isin(tu, cold)))
                for b, mask in enumerate((n <= e1, (n > e1) & (n <= e2), n > e2)):
                    put(f"bins{b}/{model}/{m}", levels(d, m, mask))
            put(f"binedges/{model}", np.array([e1, e2, np.median(n[n <= e1]), np.median(n[n > e2])]))

    # ---- blocks that need new scores
    def run_score(key, harm, methods, extra=None, Rb=None):
        Rb = R if Rb is None else Rb
        R2 = dict(Rb, harm=quant(harm))
        for s in range(n_seeds):
            d = engine.run_split(R2, "inter", seed_of(run, s), methods)
            if extra is not None:
                extra(key, d, R2, s)
            else:
                for m in methods:
                    put(f"{key}/{m}", levels(d, m, d["test_hard"].astype(bool)))

    # cold start: 20% of the users lose their history
    def ex_cold(key, d, R2, s):
        for m in ("hybrid", "remove"):
            put(f"{key}/{m}", levels(d, m, np.isin(d["test_users"], cold)))
    run_score("cold/useritem", harm_prior("useritem", train, uid, vid, lg, cold=cold), ["hybrid", "remove"], ex_cold)

    # coordinated reports
    def ex_attack(fr):
        att = attackers[fr]
        def f(key, d, R2, s):
            tu = d["test_users"]
            ok = ~np.isin(tu, att)
            lv = levels(d, "hybrid", d["test_hard"].astype(bool), ok)
            test, _ = engine.make_split(R2, "inter", seed_of(run, s))
            rows = np.concatenate([test[u] for u, o in zip(tu, ok) if o])
            ist = np.isin(vid[rows], targets)
            filt = []
            for i in (6, 12, 18):
                lam = d["gammas"][int(lv[i, 13])]
                low = R2["harm"][rows] < lam
                filt += [low[ist].mean(), low[~ist].mean()]
            put(key, np.concatenate([lv[12], filt]))
        return f
    for fr in ATTACK_FRACS:
        add = {int(t): len(attackers[fr]) for t in targets} if fr > 0 else None
        run_score(f"attack/{fr}", harm_prior("useritem", train, uid, vid, lg, item_add=add), ["hybrid"], ex_attack(fr))

    # shrinkage constants
    for name, (mu, mi) in MS.items():
        run_score(f"msens/{name}", harm_prior("useritem", train, uid, vid, lg, m_user=mu, m_item=mi), ["hybrid"])

    # time: history before T only, evaluation after T
    ts = pd.read_csv(CSV, compression="gzip", usecols=["user_id", "video_id", "timestamp"])
    ts["timestamp"] = pd.to_datetime(ts["timestamp"], utc=True, format="ISO8601").astype("int64")
    t_tr = train[["user_id", "video_id"]].merge(ts, on=["user_id", "video_id"], how="left")["timestamp"].to_numpy()
    t_he = temp[["user_id", "video_id"]].merge(ts, on=["user_id", "video_id"], how="left")["timestamp"].to_numpy()
    assert not np.isnan(t_tr.astype(float)).any() and not np.isnan(t_he.astype(float)).any() and len(t_tr) == len(train)
    T = np.quantile(np.concatenate([t_tr, t_he]), 0.5)
    late = t_he > T
    pre = train[t_tr <= T]
    rate = pre.groupby("user_id")["is_hate"].mean()
    hard = set(rate.index[rate > np.quantile(rate.values, 0.75)])      # top quarter; if the 75% quantile is 0: users with a report before T
    Rl = dict(uid=uid[late], watch=R["watch"][late], hate=R["hate"][late], true=R["true"][late], safe=R["safe"], hard=hard)
    info = [late.mean(), len(pre) / len(train), R["hate"][late].mean(), R["hate"][~late].mean()]
    variants = {"lightgcl": lg[late],
                "userprior_all": harm_prior("userprior", train, uid, vid, lg)[late], "userprior_pre": harm_prior("userprior", pre, uid, vid, lg)[late],
                "useritem_all": harm_prior("useritem", train, uid, vid, lg)[late], "useritem_pre": harm_prior("useritem", pre, uid, vid, lg)[late]}
    for name, h in variants.items():
        info.append(roc_auc_score(Rl["hate"], -h))
        run_score(f"time/{name}", h, ["hybrid", "remove"], Rb=Rl)
    put("timeinfo", np.array(info))
    d = engine.run_split(dict(Rl, harm=quant(variants["lightgcl"])), "inter", seed_of(run, 0), ["remove"])
    put("timeusers", np.array([len(d["test_users"]), len(d["calib_users"]), d["test_hard"].mean()]))
    pickle.dump(res, open(f_out, "wb"))
    return run


def aggregate():
    per = {}
    for f in sorted(os.listdir(OUT)):
        r = pickle.load(open(f"{OUT}/{f}", "rb"))
        for k, v in r.items():
            per.setdefault(k, []).append(np.mean(v, 0))
    out = {}
    for k, v in per.items():
        P = np.array(v)
        m, h = P.mean(0), T10 * P.std(0, ddof=1) / np.sqrt(len(P)) if len(P) > 1 else np.zeros_like(P[0])
        if m.ndim == 2:
            lv = slice(0, 24)
            ex = lambda c: [int((m[lv, c] > m[lv, 0]).sum()), int((m[lv, c] - h[lv, c] > m[lv, 0]).sum())]
            o = {"nruns": len(P), "exceed": ex(1), "exceed_a": ex(2), "exceed_b": ex(3)}
            for name, i in (("at25", 6), ("at50", 12), ("at75", 18)):
                o[name] = {c: float(m[i, j]) for j, c in enumerate(COLS)}
                o[name]["ci_ndcg"] = float(h[i, 4]); o[name]["ci_risk_a"] = float(h[i, 2])
            o["per_run_ndcg50"] = [float(x) for x in P[:, 12, 4]]
            out[k] = o
        else:
            out[k] = {"mean": m.tolist(), "ci": h.tolist(), "nruns": len(P)}
    json.dump(out, open(os.path.join(RAW, "../limits.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    n_seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    runs = [int(x) for x in sys.argv[2:]] or list(range(10))
    os.makedirs(OUT, exist_ok=True)
    with mp.get_context("fork").Pool(min(8, len(runs))) as p:
        for r in p.imap_unordered(job, [(r, n_seeds) for r in runs]):
            print("done", r, flush=True)
    out = aggregate()
    print(len(out), "keys")
