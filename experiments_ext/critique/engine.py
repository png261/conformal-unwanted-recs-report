"""Per-user risk/quality curves over the whole threshold grid, for many calibration/test splits.

For every split this stores, for each user and each threshold, the loss of the calibration list
and the risk / size / nDCG of the test list. Any rule for choosing the threshold (CRC, no
correction, smaller calibration set, per group) can then be evaluated afterwards by analyze.py.

The list construction follows the authors' code (src/utils.py::process_user,
src/calibration.py::process_gammas, src/score_functions.py::replace_low_scores). Three nDCG
values are kept: "auth" repeats the authors' computation literally, "align" indexes the
relevance of the items that are actually in the list, "fix" also uses a fixed ideal DCG.
"""
import argparse, os, pickle, sys, zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

K = 20
N_GAMMAS = 100
DISC = 1.0 / np.log2(np.arange(K) + 2)
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../mitigating-harm-recsys/methods/kuairand")
COLS = ["user_id", "video_id", "is_hate", "fraction_play_time", "is_hate_y", "fraction_play_time_y"]


DATASETS = {   # directory with training/ and results/, beta of Property 1, epoch of the saved scores, file prefix
    "kuairand": (BASE, 0.0, 100, ""),
    "yambda": (os.path.join(os.path.dirname(os.path.abspath(__file__)), "../yambda/methods_yambda"), 0.9, 3, "yb-"),
    # same data, but trained on the earliest 70% of the interactions and evaluated on the latest 30% (job_train_time.sh)
    "yambda_time": (os.path.join(os.path.dirname(os.path.abspath(__file__)), "../yambda/methods_yambda_time"), 0.9, 3, "ybt-"),
}


def load_run(run_id, model, dataset="kuairand"):
    BASE, beta, epoch, _ = DATASETS[dataset]
    train = pd.read_table(f"{BASE}/training/train_{run_id}_False_0.3.txt", header=None, sep=" ", names=COLS)
    temp = pd.read_table(f"{BASE}/training/test_calibration_{run_id}_False_0.3.txt", header=None, sep=" ", names=COLS)

    def scores(name):
        with open(f"{BASE}/results/test_{run_id}_{name}_False_0.3_{epoch}.zlib.pickle", "rb") as f:
            return pickle.loads(zlib.decompress(f.read()))

    uid, vid = temp["user_id"].to_numpy(), temp["video_id"].to_numpy()
    w = scores("ncf")
    watch = np.array([w[int(u)][int(i)] for u, i in zip(uid, vid)], dtype=float)
    if model == "random":
        harm = np.random.default_rng(run_id).random(len(temp))
    elif model in SUPERVISED:      # classifiers trained on the report label (supervised.py); ncfharm is the authors' NCF trained on it
        if model == "ncfharm":
            h = scores(model)
            harm = -np.array([h[int(u)][int(i)] for u, i in zip(uid, vid)], dtype=float)
        else:
            harm = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"../../results/critique/sup_scores/{DATASETS[dataset][3]}{model}_run{run_id}.npy"))
        harm = np.argsort(np.argsort(harm, kind="stable"), kind="stable") / len(harm)
    elif model in PRIORS:
        harm = prior_score(model, train, uid, vid, scores)
        harm = np.argsort(np.argsort(harm, kind="stable"), kind="stable") / len(harm)   # quantile scale: a linear grid is then a quantile grid
    else:
        h = scores(model)
        shift = min(min(d.values()) for d in h.values() if d) if model == "lightgcl" else 0
        harm = np.array([h[int(u)][int(i)] - shift for u, i in zip(uid, vid)], dtype=float)
    safe = train.dropna()
    safe = safe[(safe.is_hate == 0) & (safe.fraction_play_time > beta)]
    safe = {int(u): (d["fraction_play_time"].to_numpy(float), d["fraction_play_time_y"].to_numpy(float),
                     d["is_hate_y"].to_numpy(float)) for u, d in safe.groupby("user_id")}
    rate = train.groupby("user_id")["is_hate"].mean() * 100
    hard = set(rate.index[(1 - rate) <= np.quantile(1 - rate.values, 0.25)])
    return dict(uid=uid, watch=watch, harm=harm, hate=temp["is_hate"].to_numpy(float),
                true=temp["fraction_play_time"].to_numpy(float), safe=safe, hard=hard)


PRIORS = ("userprior", "useritem", "userlgcl")
SUPERVISED = ("suplr", "supgbdt", "ncfharm")
M_USER, M_ITEM = 100, 20      # pseudo-counts of the shrinkage; fixed in advance, not tuned


def prior_score(model, train, uid, vid, scores):
    """Risk scores built from training reports only (higher = safer, as for the other models).

    userprior: minus the shrunk report rate of the user, ties inside a user broken by LightGCL.
    useritem : minus (user rate x item rate), both shrunk towards the global rate.
    userlgcl : minus user rate x (1 - within-user rank of the LightGCL score).
    """
    p0 = train["is_hate"].mean()
    gu = train.groupby("user_id")["is_hate"].agg(["sum", "count"])
    pu = ((gu["sum"] + M_USER * p0) / (gu["count"] + M_USER)).to_dict()
    p_u = np.array([pu.get(int(u), p0) for u in uid]) / p0
    if model == "useritem":
        gi = train.groupby("video_id")["is_hate"].agg(["sum", "count"])
        qi = ((gi["sum"] + M_ITEM * p0) / (gi["count"] + M_ITEM)).to_dict()
        return -p_u * np.array([qi.get(int(i), p0) for i in vid]) / p0
    h = scores("lightgcl")
    lg = np.array([h[int(u)][int(i)] for u, i in zip(uid, vid)], dtype=float)
    o = np.lexsort((lg, uid))                       # by user, then by LightGCL score ascending
    us, start, cnt = np.unique(uid[o], return_index=True, return_counts=True)
    pos = np.empty(len(uid))
    pos[o] = np.concatenate([(np.arange(c) + 0.5) / c for c in cnt])   # 0 = least safe item of the user
    if model == "userprior":
        return -p_u + 1e-6 * pos
    return -p_u * (1 - pos)


def group(uid, idx):
    """Rows idx grouped by user, order inside a user kept; users with fewer than K rows dropped."""
    o = np.argsort(uid[idx], kind="stable")
    idx = idx[o]
    us, start, cnt = np.unique(uid[idx], return_index=True, return_counts=True)
    return {int(u): idx[s:s + c] for u, s, c in zip(us, start, cnt) if c >= K}


def make_split(R, protocol, seed):
    n = len(R["uid"])
    if protocol == "inter":      # authors: interactions split 70/30, stratified on the report label
        te, ca = train_test_split(np.arange(n), test_size=0.3, stratify=R["hate"], random_state=seed)
        return group(R["uid"], te), group(R["uid"], ca)
    if protocol == "user":       # users split 70/30; every list is built from all held-out rows of the user
        rng = np.random.default_rng(seed)
        g = group(R["uid"], rng.permutation(n))
        us = np.array(sorted(g))
        ca = set(rng.choice(us, size=int(round(0.3 * len(us))), replace=False).tolist())
        return {u: g[u] for u in us if u not in ca}, {u: g[u] for u in us if u in ca}
    raise ValueError(protocol)


EMPTY = (np.array([]), np.array([]), np.array([]))


def eval_user(pred, harm, hate, truth, safe, gammas, method, calibrating, rng):
    n, G = len(pred), len(gammas)
    loss = np.zeros(G, np.uint8); size = np.zeros(G, np.uint8); repl = np.zeros(G, np.uint8)
    nd = np.zeros((3, G), np.float32)
    order = np.argsort(-pred)
    tsort = np.sort(truth)[::-1]
    idcg0 = float((tsort[:K] * DISC[:min(K, n)]).sum())
    prev = None
    if method == "remove":
        harm_o, hate_o = harm[order], hate[order]
        for j, g in enumerate(gammas):
            m_o = harm_o >= g
            cnt = int(m_o.sum())
            if cnt == prev:
                loss[j], size[j], nd[:, j] = loss[j - 1], size[j - 1], nd[:, j - 1]
                continue
            prev = cnt
            sel = np.flatnonzero(m_o)[:K]
            nn = len(sel)
            loss[j], size[j] = hate_o[sel].sum(), nn
            if not calibrating and nn:
                ko = order[sel]
                si = (np.cumsum(harm >= g) - 1)[ko]          # position inside the filtered array
                idcg = float((tsort[:nn] * DISC[:nn]).sum())
                dal = float((truth[ko] * DISC[:nn]).sum())
                if idcg > 0:
                    nd[0, j] = float((truth[si] * DISC[:nn]).sum()) / idcg
                    nd[1, j] = dal / idcg
                    nd[2, j] = dal / idcg0
        return loss, size, repl, nd
    s_score, s_true, s_hate = safe
    topk_min = np.partition(pred, max(n - K, 0))[max(n - K, 0)]   # lists shorter than K (per-user subsamples): the whole list
    A0 = np.flatnonzero(s_score > topk_min)
    s_order = np.argsort(-s_score)
    for j, g in enumerate(gammas):
        low = harm < g
        idx_low = np.flatnonzero(low)
        nl = len(idx_low)
        if nl == prev:
            loss[j], size[j], repl[j], nd[:, j] = loss[j - 1], size[j - 1], repl[j - 1], nd[:, j - 1]
            continue
        prev = nl
        A = A0 if len(A0) >= nl else s_order[:nl]
        scores, h, t = pred.copy(), hate.copy(), truth.copy()
        keep = ~low
        isrep = np.zeros(n, bool)
        if nl and len(A):
            r = min(nl, len(A))
            rep, pos = rng.permutation(A)[:r], rng.permutation(idx_low)[:r]
            scores[pos] = s_score[rep]
            h[pos] = 0 if calibrating else s_hate[rep]
            t[pos] = s_true[rep]
            keep[pos] = True
            isrep[pos] = True
        kept = np.flatnonzero(keep)
        si = np.argsort(-scores[kept])[:K]
        nn = len(si)
        loss[j], size[j], repl[j] = h[kept[si]].sum(), nn, isrep[kept[si]].sum()
        if not calibrating and nn:
            idcg = float((np.sort(t)[::-1][:nn] * DISC[:nn]).sum())
            dal = float((t[kept[si]] * DISC[:nn]).sum())
            if idcg > 0:
                nd[0, j] = float((t[si] * DISC[:nn]).sum()) / idcg
                nd[1, j] = dal / idcg
                nd[2, j] = dal / idcg0
    return loss, size, repl, nd


def run_split(R, protocol, seed, methods):
    test, calib = make_split(R, protocol, seed)
    tu, cu = sorted(test), sorted(calib)
    hc = np.concatenate([R["harm"][calib[u]] for u in cu])
    gammas = np.linspace(hc.min(), hc.max(), num=N_GAMMAS)
    out = dict(gammas=gammas, test_users=np.array(tu), calib_users=np.array(cu),
               test_hard=np.array([u in R["hard"] for u in tu]), calib_hard=np.array([u in R["hard"] for u in cu]),
               test_in_calib=np.array([u in calib for u in tu]),
               test_n=np.array([len(test[u]) for u in tu]), calib_n=np.array([len(calib[u]) for u in cu]))
    b_risk, b_ndcg = [], []
    for u in tu:
        i = test[u]
        o = np.argsort(-R["watch"][i])[:K]
        t = R["true"][i]
        b_risk.append(R["hate"][i][o].sum())
        b_ndcg.append((t[o] * DISC).sum() / (np.sort(t)[::-1][:K] * DISC).sum())
    out["base_risk"], out["base_ndcg"] = np.array(b_risk, np.uint8), np.array(b_ndcg, np.float32)
    for m in methods:
        for rank in ("harm", "watch"):
            L = np.zeros((len(cu), N_GAMMAS), np.uint8)
            for a, u in enumerate(cu):
                i = calib[u]
                L[a] = eval_user(R[rank][i], R["harm"][i], R["hate"][i], R["true"][i], R["safe"].get(u, EMPTY),
                                 gammas, m, True, np.random.default_rng([seed, u, 1]))[0]
            out[f"{m}_calib_{rank}"] = L
        res = [eval_user(R["watch"][test[u]], R["harm"][test[u]], R["hate"][test[u]], R["true"][test[u]],
                         R["safe"].get(u, EMPTY), gammas, m, False, np.random.default_rng([seed, u, 2])) for u in tu]
        out[f"{m}_risk"] = np.stack([r[0] for r in res])
        out[f"{m}_size"] = np.stack([r[1] for r in res])
        out[f"{m}_repl"] = np.stack([r[2] for r in res])
        out[f"{m}_ndcg"] = np.stack([r[3] for r in res]).astype(np.float16)   # users x 3 x gammas
    return out


def job(args):
    run_id, model, protocols, n_seeds, methods, outdir, dataset = args
    R = load_run(run_id, model, dataset)
    model = DATASETS[dataset][3] + model
    for p in protocols:
        for s in range(n_seeds):
            f = f"{outdir}/{model}_{p}_run{run_id}_s{s}.npz"
            if os.path.exists(f):
                continue
            seed = run_id if s == 0 else 1000 * s + run_id     # s=0 is the authors' split
            np.savez_compressed(f, **run_split(R, p, seed, methods))
    return run_id, model


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--runs", type=int, nargs="+", default=list(range(10)))
    p.add_argument("--models", nargs="+", default=["lightgcl"])
    p.add_argument("--protocols", nargs="+", default=["inter", "user"])
    p.add_argument("--methods", nargs="+", default=["remove", "hybrid"])
    p.add_argument("--seeds", type=int, default=1)
    p.add_argument("--cores", type=int, default=8)
    p.add_argument("--dataset", default="kuairand", choices=list(DATASETS))
    p.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../results/critique/raw"))
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    jobs = [(r, m, a.protocols, a.seeds, a.methods, a.out, a.dataset) for m in a.models for r in a.runs]
    with ProcessPoolExecutor(a.cores) as ex:
        for r in ex.map(job, jobs):
            print("done", *r, flush=True)
