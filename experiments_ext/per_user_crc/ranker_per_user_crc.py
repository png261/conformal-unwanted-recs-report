"""Compare global, group and per-user risk-control thresholds under one protocol.

Same splits, scores, alpha grid and risk function for every approach. The scoring,
replacement, calibration-loss and evaluation code is imported unchanged from
../group_crc/src; it is only called on one user's rows at a time, which gives the
same numbers without scanning the whole dataset for every (user, gamma) pair.
"""
import argparse, os, pickle, sys, zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.calibration import process_gammas
from src.score_functions import HarmScoreMethod
from src.utils import process_user_only_model_with_ids, process_user_with_ids

K = 20
N_GAMMAS = 100
MC_FRACTION, MC_SEED = 0.7, 2025  # values used by collective-action-recsys
APPROACHES = ["global", "group", "pu_eq13", "pu_plugin", "pu_calrule", "pu_oracle"]
METRICS = ["size", "risk", "ndcg", "replaced", "recall", "exhausted"]


def load_run(run_id, model, epoch, beta):
    base = "./methods/kuairand"
    cols = ["user_id", "video_id", "is_hate", "fraction_play_time", "is_hate_y", "fraction_play_time_y"]
    train = pd.read_table(f"{base}/training/train_{run_id}_False_0.3.txt", header=None, sep=" ", names=cols)
    temp = pd.read_table(f"{base}/training/test_calibration_{run_id}_False_0.3.txt", header=None, sep=" ", names=cols)

    def scores(name):
        with open(f"{base}/results/test_{run_id}_{name}_False_0.3_{epoch}.zlib.pickle", "rb") as f:
            return pickle.loads(zlib.decompress(f.read()))

    harm, watch = scores(model), scores("ncf")
    test, calib = train_test_split(temp, test_size=0.3, stratify=temp["is_hate"], random_state=run_id)
    shift = min(min(d.values()) for d in harm.values() if d) if model == "lightgcl" else 0

    def keep(df):
        return df[df.groupby("user_id")["user_id"].transform("count") >= K]

    def split(df):
        out = {}
        for u, d in df.groupby("user_id", sort=True):
            items = d["video_id"].to_numpy()
            out[int(u)] = dict(
                items=items,
                watch=np.array([watch[int(u)][int(i)] for i in items]),
                harm=np.array([harm[int(u)][int(i)] - shift for i in items]),
                true=d["fraction_play_time"].to_numpy(),
                hate=d["is_hate"].to_numpy(),
            )
        return out

    safe = train.dropna()
    safe = safe[(safe.is_hate == 0) & (safe.fraction_play_time > beta)]
    safe = {int(u): dict(score=d["fraction_play_time"].to_numpy(),
                         true=d["fraction_play_time_y"].to_numpy(),
                         hate=d["is_hate_y"].to_numpy())
            for u, d in safe.groupby("user_id")}

    # Same rule as extract_only_top_users: training data only, ties go to "hard".
    rate = train.groupby("user_id")["is_hate"].mean() * 100
    hard = set(rate.index[(1 - rate) <= np.quantile(1 - rate.values, 0.25)])
    easy = set(rate.index[rate <= np.quantile(rate.values, 0.75)]) - hard
    return split(keep(test)), split(keep(calib)), safe, hard, easy


def make_scorer(u, safe, harm, calibrating):
    n = len(safe["score"])
    ids = np.full(len(harm), u)
    empty = (np.array([], dtype=int), np.array([]))
    te, ca = (empty, (ids, harm)) if calibrating else ((ids, harm), empty)
    return HarmScoreMethod(np.full(n, u), safe["score"], safe["true"], *te, *ca)


def calib_losses(u, c, safe, gammas, method, rank):
    """Raw loss of one user's list at every gamma, from the unchanged process_gammas.

    rank="harm" follows the authors' code, which orders the calibration list by risk score
    although the test list is ordered by predicted watch time; rank="watch" uses watch time in both.
    """
    res = process_gammas(gammas, np.full(len(c["items"]), u), c["items"], c[rank], c["hate"],
                         make_scorer(u, safe, c["harm"], True), "harm", K, method)
    # process_gammas returns L/2 + 1/2 for a single user; undo it and snap to multiples of 1/K.
    return np.round((2 * np.array([s for _, s in res], dtype=float) - 1) * K) / K


def calib_job(args):
    users, gammas, method, mc, rank = args
    out = {}
    for u, c, safe in users:
        np.random.seed(u)
        full = calib_losses(u, c, safe, gammas, method, rank)
        rng = np.random.default_rng(MC_SEED + u)
        n = len(c["items"])
        draws = []
        for _ in range(mc):
            idx = rng.choice(n, size=int(np.ceil(n * MC_FRACTION)), replace=False)
            draws.append(calib_losses(u, {k: v[idx] for k, v in c.items()}, safe, gammas, method, rank))
        base = c["hate"][np.argsort(-c["watch"])][:K].sum() / K
        out[u] = (full, np.mean(draws, axis=0), base)
    return out


def eval_job(args):
    users, method = args
    out = {}
    for u, t, safe, gammas in users:
        ids = np.full(len(t["items"]), u)
        common = (np.array([u]), ids, t["items"], t["watch"], t["true"], t["hate"], K)
        out[(u, None)] = process_user_only_model_with_ids(*common)[0][1]
        scorer = make_scorer(u, safe, t["harm"], False)
        for g in gammas:
            np.random.seed(u)  # same replacement draw for every approach
            out[(u, g)] = process_user_with_ids(*common, scorer, "harm", g, method=method,
                                                second_time_feedback=safe["hate"],
                                                safe_user_ids=np.full(len(safe["score"]), u))[0][1]
    return out


def pick(gammas, bound, alpha):
    ok = gammas[bound <= alpha]
    return ok.min() if len(ok) else gammas[-1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-ids", type=int, nargs="+", required=True)
    p.add_argument("--method", choices=["hybrid", "remove"], required=True)
    p.add_argument("--score-model", default="lightgcl")
    p.add_argument("--epoch", type=int, default=100)
    p.add_argument("--beta", type=float, default=0.0)
    p.add_argument("--mc-samples", type=int, default=10)
    p.add_argument("--calib-rank", choices=["harm", "watch"], default="harm")
    p.add_argument("--cores", type=int, default=6)
    p.add_argument("--out", default="../../results/per_user_crc")
    a = p.parse_args()
    none = dict(score=np.array([]), true=np.array([]), hate=np.array([]))

    for run_id in a.run_ids:
        test, calib, safe, hard, easy = load_run(run_id, a.score_model, a.epoch, a.beta)
        users, cusers = sorted(test), sorted(calib)
        harm_all = np.concatenate([calib[u]["harm"] for u in cusers])
        gammas = np.linspace(harm_all.min(), harm_all.max(), num=N_GAMMAS)

        with ProcessPoolExecutor(a.cores) as ex:
            jobs = [([(u, calib[u], safe.get(u, none)) for u in ch], gammas, a.method, a.mc_samples, a.calib_rank)
                    for ch in np.array_split(cusers, a.cores * 8)]
            cal = {}
            for r in ex.map(calib_job, [([(int(u), c, s) for u, c, s in j[0]],) + j[1:] for j in jobs]):
                cal.update(r)

            def crc(us):
                m = np.mean([cal[u][0] for u in us], axis=0)
                return m * len(us) / (len(us) + 1) + 1 / (len(us) + 1)

            grp = lambda u: "hard" if u in hard else "easy" if u in easy else "all"
            curve = {"all": crc(cusers)}
            for g in ("hard", "easy"):
                curve[g] = crc([u for u in cusers if grp(u) == g])

            test_base = {u: test[u]["hate"][np.argsort(-test[u]["watch"])][:K].sum() / K for u in users}
            h0 = np.mean(list(test_base.values()))
            fracs = np.linspace(0.0, 1.0, 25)[::-1]
            n = a.mc_samples
            rows, asg = [], {}
            for j, fr in enumerate(fracs):
                alpha = h0 * fr
                g_all = pick(gammas, curve["all"], alpha)
                g_grp = {g: pick(gammas, c, alpha) for g, c in curve.items()}
                for u in users:
                    asg["global", j, u] = g_all
                    asg["group", j, u] = g_grp[grp(u)]
                    if u not in cal:  # no usable calibration data: fall back to the global threshold
                        for ap in APPROACHES[2:]:
                            asg[ap, j, u] = g_all
                        continue
                    mc, base_cal = cal[u][1], cal[u][2]
                    bound = mc * n / (n + 1) + 1 / (n + 1)
                    asg["pu_eq13", j, u] = pick(gammas, bound, alpha)
                    asg["pu_plugin", j, u] = pick(gammas, mc, alpha)
                    asg["pu_calrule", j, u] = -np.inf if base_cal == 0 else pick(gammas, bound, base_cal * fr)
                    asg["pu_oracle", j, u] = -np.inf if test_base[u] == 0 else pick(gammas, bound, test_base[u] * fr)

            need = {u: sorted({asg[ap, j, u] for ap in APPROACHES for j in range(len(fracs))}) for u in users}
            jobs = [([(int(u), test[u], safe.get(u, none), need[u]) for u in ch], a.method)
                    for ch in np.array_split(users, a.cores * 8)]
            res = {}
            for r in ex.map(eval_job, jobs):
                res.update(r)

        sets = {"all": users, "calibrated": [u for u in users if u in cal]}
        for g in ("hard", "easy"):
            sets[f"all_{g}"] = [u for u in sets["all"] if grp(u) == g]
            sets[f"calibrated_{g}"] = [u for u in sets["calibrated"] if grp(u) == g]
        for name, us in sets.items():
            b = np.mean([res[u, None] for u in us], axis=0)
            rows.append([run_id, a.method, "unfiltered", name, len(us), np.nan, np.nan, b[0], b[1], b[2], 0, b[3], 0, 1, 0])
            for ap in APPROACHES:
                for j, fr in enumerate(fracs):
                    gs = np.array([asg[ap, j, u] for u in us])
                    m = np.mean([res[u, g] for u, g in zip(us, gs)], axis=0)
                    rows.append([run_id, a.method, ap, name, len(us), h0 * fr, 1 - fr, *m,
                                 np.mean(gs <= gammas[0]), np.mean(gs == gammas[-1])])
        cols = ["run_id", "method", "approach", "users", "n_users", "alpha", "reduction", *METRICS,
                "share_unfiltered", "share_strictest"]
        os.makedirs(a.out, exist_ok=True)
        pd.DataFrame(rows, columns=cols).to_csv(f"{a.out}/per_user_{a.method}_{a.score_model}_run{run_id}.csv", index=False)
        pd.DataFrame({"gamma": gammas, **curve}).to_csv(f"{a.out}/calib_{a.method}_{a.score_model}_run{run_id}.csv", index=False)
        print(f"run {run_id} {a.method}: test={len(users)} calib={len(cusers)} both={len(sets['calibrated'])} "
              f"n_hard={sum(grp(u) == 'hard' for u in cusers)} H0={h0:.6f}", flush=True)


if __name__ == "__main__":
    main()
