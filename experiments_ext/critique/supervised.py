"""Supervised risk scores: classifiers trained on the report label of the training set only.

suplr   : logistic regression on log(p_u), log(q_i) -- the User x Item score is the special case with both weights 1.
supgbdt : gradient-boosted trees on the same two rates plus activity and watch-time features.

The rates used as training features are computed out-of-fold, so that a row's own label never enters its features;
held-out rows use the rates of the whole training set, as the closed-form scores do. The saved array is a safety score
(minus the predicted report probability) aligned with the rows of test_calibration_<run>.
"""
import os, sys, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from engine import DATASETS, COLS, M_USER, M_ITEM

DS = next((a.split("=")[1] for a in sys.argv if a.startswith("--dataset=")), "yambda" if "--yambda" in sys.argv else "kuairand")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../results/critique/sup_scores")
FOLDS = 5


def stats(ref, key, p0, m):
    g = ref.groupby(key).agg(r=("is_hate", "sum"), n=("is_hate", "count"), w=("fraction_play_time", "mean"))
    g["p"] = (g["r"] + m * p0) / (g["n"] + m)
    return g


def feats(rows, ref, p0, w0):
    """Features of rows, from the counts of ref (training rows that do not include rows when fitting)."""
    X = {}
    for key, m, tag in (("user_id", M_USER, "u"), ("video_id", M_ITEM, "i")):
        g = stats(ref, key, p0, m).reindex(rows[key].to_numpy())
        X["lp_" + tag] = np.log(g["p"].fillna(p0).to_numpy())
        X["ln_" + tag] = np.log1p(g["n"].fillna(0).to_numpy())
        X["w_" + tag] = g["w"].fillna(w0).to_numpy()
    return pd.DataFrame(X)


def within_auc(y, s, u):
    o = np.argsort(u, kind="stable"); y, s, u = y[o], s[o], u[o]
    b = np.flatnonzero(np.diff(u)) + 1
    return float(np.mean([roc_auc_score(a, c) for a, c in zip(np.split(y, b), np.split(s, b)) if 0 < a.sum() < len(a)]))


def run(run_id, dataset=DS):
    base, prefix = DATASETS[dataset][0], DATASETS[dataset][3]
    train = pd.read_table(f"{base}/training/train_{run_id}_False_0.3.txt", header=None, sep=" ", names=COLS)
    temp = pd.read_table(f"{base}/training/test_calibration_{run_id}_False_0.3.txt", header=None, sep=" ", names=COLS)
    p0, w0 = train["is_hate"].mean(), train["fraction_play_time"].mean()
    fold = np.random.default_rng(run_id).integers(0, FOLDS, len(train))
    Xtr = pd.concat([feats(train[fold == k], train[fold != k], p0, w0).set_index(np.flatnonzero(fold == k)) for k in range(FOLDS)]).sort_index()
    ytr = train["is_hate"].to_numpy()
    Xte, yte, ute = feats(temp, train, p0, w0), temp["is_hate"].to_numpy(), temp["user_id"].to_numpy()
    res = {"run": run_id}
    lr = LogisticRegression(C=1e6, max_iter=1000).fit(Xtr[["lp_u", "lp_i"]], ytr)
    gb = HistGradientBoostingClassifier(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200,
                                        l2_regularization=1.0, early_stopping=True, validation_fraction=0.1,
                                        n_iter_no_change=20, random_state=run_id).fit(Xtr, ytr)
    res["lr_coef"] = lr.coef_[0].round(3).tolist()
    res["gbdt_iters"] = int(gb.n_iter_)
    for name, p in (("suplr", lr.predict_proba(Xte[["lp_u", "lp_i"]])[:, 1]), ("supgbdt", gb.predict_proba(Xte)[:, 1]),
                    ("useritem_check", np.exp(Xte["lp_u"] + Xte["lp_i"]).to_numpy())):
        res[name] = [round(roc_auc_score(yte, p), 4), round(within_auc(yte, p, ute), 4)]
        if name.startswith("sup"):
            np.save(f"{OUT}/{prefix}{name}_run{run_id}.npy", -p)
    return res


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    runs = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(range(10))
    with ProcessPoolExecutor(5) as ex:
        R = list(ex.map(run, runs))
    for r in R:
        print(json.dumps(r), flush=True)
    for k in ("suplr", "supgbdt", "useritem_check"):
        a = np.array([r[k] for r in R])
        print(f"{k:15s} global AUC {a[:,0].mean():.3f} ± {a[:,0].std():.3f}   within-user AUC {a[:,1].mean():.3f} ± {a[:,1].std():.3f}")
    print("lr coef (log p_u, log q_i):", np.mean([r["lr_coef"] for r in R], 0).round(3).tolist())
