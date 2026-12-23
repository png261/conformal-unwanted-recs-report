"""Boosted-tree risk score, remaining limits of the report (KuaiRand, 5 seeds per run, as limits.py):
  groups : frequent reporters defined on held-out data; bins : by size of the training history (stored splits)
  time   : model and rates from the training interactions before T only, evaluation on the held-out interactions after T
-> results/critique/sup_limits2.json
"""
import json, os, pickle, re, sys, multiprocessing as mp
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
import engine
from supervised import feats, FOLDS
from limits import levels, quant, seed_of, COLS, CSV, T10
from lib import RAW, files

OUT = os.path.join(RAW, "../sup_limits2")
SUP = os.path.join(RAW, "../sup_scores")


def fit(tr, seed):
    p0, w0 = tr["is_hate"].mean(), tr["fraction_play_time"].mean()
    fold = np.random.default_rng(seed).integers(0, FOLDS, len(tr))
    X = pd.concat([feats(tr[fold == k], tr[fold != k], p0, w0).set_index(np.flatnonzero(fold == k)) for k in range(FOLDS)]).sort_index()
    gb = HistGradientBoostingClassifier(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0,
                                        early_stopping=True, validation_fraction=0.1, n_iter_no_change=20, random_state=seed).fit(X, tr["is_hate"].to_numpy())
    return gb, p0, w0


def job(args):
    run, n_seeds = args
    f_out = f"{OUT}/run{run}.pkl"
    if os.path.exists(f_out):
        return run
    R = engine.load_run(run, "lightgcl")
    B = engine.BASE
    train = pd.read_table(f"{B}/training/train_{run}_False_0.3.txt", header=None, sep=" ", names=engine.COLS)
    temp = pd.read_table(f"{B}/training/test_calibration_{run}_False_0.3.txt", header=None, sep=" ", names=engine.COLS)
    uid = R["uid"]
    res = {}
    put = lambda k, a: res.setdefault(k, []).append(a)
    n_train = train.groupby("user_id").size()
    for f in files("supgbdt", "inter"):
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
        put("std", levels(d, "hybrid", d["test_hard"].astype(bool)))
        put("groups", levels(d, "hybrid", rep, has))
        for b, mask in enumerate((n <= e1, (n > e1) & (n <= e2), n > e2)):
            put(f"bins{b}", levels(d, "hybrid", mask))

    ts = pd.read_csv(CSV, compression="gzip", usecols=["user_id", "video_id", "timestamp"])
    ts["timestamp"] = pd.to_datetime(ts["timestamp"], utc=True, format="ISO8601").astype("int64")
    t_tr = train[["user_id", "video_id"]].merge(ts, on=["user_id", "video_id"], how="left")["timestamp"].to_numpy()
    t_he = temp[["user_id", "video_id"]].merge(ts, on=["user_id", "video_id"], how="left")["timestamp"].to_numpy()
    T = np.quantile(np.concatenate([t_tr, t_he]), 0.5)
    late = t_he > T
    pre = train[t_tr <= T].reset_index(drop=True)
    rate = pre.groupby("user_id")["is_hate"].mean()
    hard = set(rate.index[rate > np.quantile(rate.values, 0.75)])
    Rl = dict(uid=uid[late], watch=R["watch"][late], hate=R["hate"][late], true=R["true"][late], safe=R["safe"], hard=hard)
    gb, p0, w0 = fit(pre, run)
    variants = {"all": np.load(f"{SUP}/supgbdt_run{run}.npy")[late], "pre": -gb.predict_proba(feats(temp, pre, p0, w0))[:, 1][late]}
    info = []
    for name, h in variants.items():
        info.append(roc_auc_score(Rl["hate"], -h))
        R2 = dict(Rl, harm=quant(h))
        for s in range(n_seeds):
            d = engine.run_split(R2, "inter", seed_of(run, s), ["hybrid"])
            put(f"time/{name}", levels(d, "hybrid", d["test_hard"].astype(bool)))
    put("timeinfo", np.array(info))
    pickle.dump(res, open(f_out, "wb"))
    return run


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with mp.get_context("fork").Pool(4) as p:
        for r in p.imap_unordered(job, [(r, 5) for r in range(10)]):
            print("done", r, flush=True)
    per = {}
    for f in sorted(os.listdir(OUT)):
        for k, v in pickle.load(open(f"{OUT}/{f}", "rb")).items():
            per.setdefault(k, []).append(np.mean(v, 0))
    out = {}
    for k, v in per.items():
        P = np.array(v); m, h = P.mean(0), T10 * P.std(0, ddof=1) / np.sqrt(len(P))
        if m.ndim == 2:
            out[k] = {c: float(m[12, j]) for j, c in enumerate(COLS)}
            out[k].update(ci_ndcg=float(h[12, 4]), exceed=int((m[:24, 1] > m[:24, 0]).sum()), exceed_a=int((m[:24, 2] > m[:24, 0]).sum()))
        else:
            out[k] = m.tolist()
    json.dump(out, open(os.path.join(RAW, "../sup_limits2.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))
