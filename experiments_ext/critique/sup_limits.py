"""Boosted-tree risk score under two limits of the report (KuaiRand, Replace, interaction split, same users/items as limits.py):
  cold   : 20% of the users treated as new (their user features take the default values of an unseen user)
  attack : a share of the users report the same 100 items; the item features include these reports (model trained on clean data)
Usage: python sup_limits.py [n_seeds]  -> results/critique/sup_limits.json
"""
import json, os, pickle, sys, multiprocessing as mp
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
import engine
from engine import M_USER, M_ITEM
from supervised import feats, stats, FOLDS
from limits import levels, quant, seed_of, COLS, COLD_FRAC, ATTACK_FRACS, N_TARGETS, T10
from lib import RAW

OUT = os.path.join(RAW, "../sup_limits")


def job(args):
    run, n_seeds = args
    f_out = f"{OUT}/run{run}.pkl"
    if os.path.exists(f_out):
        return run
    R = engine.load_run(run, "lightgcl")
    B = engine.BASE
    train = pd.read_table(f"{B}/training/train_{run}_False_0.3.txt", header=None, sep=" ", names=engine.COLS)
    temp = pd.read_table(f"{B}/training/test_calibration_{run}_False_0.3.txt", header=None, sep=" ", names=engine.COLS)
    uid, vid = R["uid"], temp["video_id"].to_numpy()
    res = {}
    put = lambda k, a: res.setdefault(k, []).append(a)
    rng0 = np.random.default_rng(777 + run)                      # same draws as limits.py
    users = np.array(sorted(set(train["user_id"].tolist()) | set(uid.tolist())))
    cold = rng0.choice(users, size=int(COLD_FRAC * len(users)), replace=False)
    cnt_held = pd.Series(vid).value_counts()
    targets = rng0.choice(cnt_held.index[cnt_held >= 30].to_numpy(), size=N_TARGETS, replace=False)
    attackers = {fr: rng0.choice(users, size=int(round(fr * len(users))), replace=False) for fr in ATTACK_FRACS}

    p0, w0 = train["is_hate"].mean(), train["fraction_play_time"].mean()
    fold = np.random.default_rng(run).integers(0, FOLDS, len(train))
    Xtr = pd.concat([feats(train[fold == k], train[fold != k], p0, w0).set_index(np.flatnonzero(fold == k)) for k in range(FOLDS)]).sort_index()
    gb = HistGradientBoostingClassifier(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0,
                                        early_stopping=True, validation_fraction=0.1, n_iter_no_change=20, random_state=run).fit(Xtr, train["is_hate"].to_numpy())
    Xte = feats(temp, train, p0, w0)
    score = lambda X: -gb.predict_proba(X)[:, 1]

    def run_score(harm, fn):
        R2 = dict(R, harm=quant(harm))
        for s in range(n_seeds):
            fn(engine.run_split(R2, "inter", seed_of(run, s), ["hybrid"]), R2, s)

    is_cold = np.isin(uid, cold)
    Xc = Xte.copy()
    Xc.loc[is_cold, "lp_u"], Xc.loc[is_cold, "ln_u"], Xc.loc[is_cold, "w_u"] = np.log(p0), 0.0, w0
    run_score(score(Xte), lambda d, R2, s: put("cold_ref", levels(d, "hybrid", np.isin(d["test_users"], cold))))
    run_score(score(Xc), lambda d, R2, s: put("cold", levels(d, "hybrid", np.isin(d["test_users"], cold))))

    gi = stats(train, "video_id", p0, M_ITEM)
    for fr in ATTACK_FRACS:
        att, A = attackers[fr], len(attackers[fr])
        g = gi.reindex(gi.index.union(pd.Index(targets))).fillna({"r": 0, "n": 0})
        g.loc[targets, "r"] += A; g.loc[targets, "n"] += A
        g["p"] = (g["r"] + M_ITEM * p0) / (g["n"] + M_ITEM)
        gg = g.reindex(vid)
        Xa = Xte.copy()
        Xa["lp_i"], Xa["ln_i"] = np.log(gg["p"].fillna(p0).to_numpy()), np.log1p(gg["n"].fillna(0).to_numpy())
        def f(d, R2, s, att=att, fr=fr):
            tu = d["test_users"]
            ok = ~np.isin(tu, att)
            lv = levels(d, "hybrid", d["test_hard"].astype(bool), ok)
            test, _ = engine.make_split(R2, "inter", seed_of(run, s))
            rows = np.concatenate([test[u] for u, o in zip(tu, ok) if o])
            ist = np.isin(vid[rows], targets)
            filt = []
            for i in (6, 12, 18):
                low = R2["harm"][rows] < d["gammas"][int(lv[i, 13])]
                filt += [low[ist].mean(), low[~ist].mean()]
            put(f"attack/{fr}", np.concatenate([lv[12], filt]))
        run_score(score(Xa), f)
    pickle.dump(res, open(f_out, "wb"))
    return run


if __name__ == "__main__":
    n_seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    os.makedirs(OUT, exist_ok=True)
    with mp.get_context("fork").Pool(5) as p:
        for r in p.imap_unordered(job, [(r, n_seeds) for r in range(10)]):
            print("done", r, flush=True)
    per = {}
    for f in sorted(os.listdir(OUT)):
        for k, v in pickle.load(open(f"{OUT}/{f}", "rb")).items():
            per.setdefault(k, []).append(np.mean(v, 0))
    out = {}
    for k, v in per.items():
        P = np.array(v); m, h = P.mean(0), T10 * P.std(0, ddof=1) / np.sqrt(len(P))
        if m.ndim == 2:
            out[k] = {c: float(m[12, j]) for j, c in enumerate(COLS)}; out[k]["ci_ndcg"] = float(h[12, 4])
            out[k]["exceed"] = int((m[:24, 1] > m[:24, 0]).sum())
        else:
            out[k] = dict(ndcg=float(m[4]), risk=float(m[1]), alpha=float(m[0]), filt_target_50=float(m[len(COLS) + 2]), filt_other_50=float(m[len(COLS) + 3]),
                          filt_target_25=float(m[len(COLS)]), filt_target_75=float(m[len(COLS) + 4]))
    json.dump(out, open(os.path.join(RAW, "../sup_limits.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))
