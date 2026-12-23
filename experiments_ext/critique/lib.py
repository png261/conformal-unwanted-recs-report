"""Shared helpers for the analysis of results/critique/raw/*.npz."""
import glob, os, re
import numpy as np

K = 20
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../results/critique/raw")
FRACS = np.linspace(0.0, 1.0, 25)[::-1]          # alpha = H0 * frac ; requested reduction = 1 - frac


def files(model, protocol):
    fs = glob.glob(f"{RAW}/{model}_{protocol}_run*_s*.npz")
    return sorted(fs, key=lambda f: tuple(map(int, re.findall(r"run(\d+)_s(\d+)", f)[0])))


def crc_bound(L, correct=True, weight=1.0):
    """L: users x gammas loss counts. Returns the calibration curve (with the 1/(n+1) term if correct)."""
    m = weight * L.mean(0) / K        # weight: the authors' --weight-calibration on Yambda
    n = L.shape[0]
    return m * n / (n + 1) + 1 / (n + 1) if correct else m


def pick(bound, alpha):
    ok = np.flatnonzero(bound <= alpha)
    return ok.min() if len(ok) else len(bound) - 1


def evaluate(d, method, rank="harm", correct=True, users=None, calib_rows=None, fracs=FRACS, envelope=False, weight=1.0):
    """Mean test metrics at each alpha level for one split. users: boolean mask over test users."""
    L = d[f"{method}_calib_{rank}"]
    if calib_rows is not None:
        L = L[calib_rows]
    if envelope:      # smallest non-increasing curve above each user's loss: restores the monotonicity CRC needs
        L = np.maximum.accumulate(L[:, ::-1], axis=1)[:, ::-1]
    bound = crc_bound(L, correct, weight)
    u = slice(None) if users is None else users
    h0 = d["base_risk"].mean() / K                      # alpha grid from all test users, as in the authors' code
    risk, size, repl, nd = d[f"{method}_risk"][u], d[f"{method}_size"][u], d[f"{method}_repl"][u], d[f"{method}_ndcg"][u]
    rows = []
    for fr in fracs:
        g = pick(bound, h0 * fr)
        rows.append((h0 * fr, risk[:, g].mean() / K, size[:, g].mean(), repl[:, g].mean(),
                     nd[:, 0, g].astype(float).mean(), nd[:, 1, g].astype(float).mean(), nd[:, 2, g].astype(float).mean(), g))
    return np.array(rows), h0
