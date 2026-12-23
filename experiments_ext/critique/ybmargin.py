"""Role of the 1/(n+1) term on Yambda-50M: no-correction rule and sub-sampled calibration sets (Remove, unified order)."""
import numpy as np
from lib import *
from analyze import by_run, T10

def agg(vals):
    p = np.array([np.mean(v, 0) for v in vals.values()])
    return p.mean(0), T10 * p.std(0, ddof=1) / np.sqrt(len(p))

def show(name, m, h, fmt="%.1f"):
    print(f"  {name:52s}", "  ".join((fmt + "±" + fmt) % (a, b) for a, b in zip(np.atleast_1d(m), np.atleast_1d(h))))

for proto in ("inter", "user"):
    for n, corr in ((None, False), (None, True), (200, True), (100, True), (50, True)):
        vals = {}
        for run, fs in by_run(files("yb-lightgcl", proto)).items():
            for f in fs:
                d = np.load(f); d = {k: d[k] for k in d.files}
                L = d["remove_calib_watch"]
                if n is not None and n >= L.shape[0]:
                    continue
                rows = None if n is None else np.random.default_rng(n).choice(L.shape[0], n, replace=False)
                r, h0 = evaluate(d, "remove", "watch", corr, calib_rows=rows)
                nn = L.shape[0] if n is None else n
                ex = (r[:-1, 1] - r[:-1, 0]) / h0 * 100
                vals.setdefault(run, []).append(np.concatenate([[nn, 100 / (nn + 1) / h0, 100 * (1 - 1 / ((nn + 1) * h0))],
                                                                 100 * (1 - r[[6, 12, 18], 1] / h0), r[[6, 12, 18], 6], r[[6, 12, 18], 2], ex]))
        if len(vals) < 10:
            continue
        m, h = agg(vals)
        print(f"yb-lightgcl {proto} remove | calibration users: {'all' if n is None else n} | {'CRC' if corr else 'no 1/(n+1) term'}")
        show("n | 1/(n+1) as % of H0 | no solution above red. %", m[:3], h[:3])
        show("actual reduction % at 25/50/75", m[3:6], h[3:6]); show("nDCG fix at 25/50/75", m[6:9], h[6:9], "%.3f"); show("|S| at 25/50/75", m[9:12], h[9:12], "%.2f")
        e, eh = m[12:], h[12:]
        print(f"  levels over alpha: {int((e > 0).sum())}/24, significant: {int((e - eh > 0).sum())}/24, mean excess {e.mean():+.2f}% of H0")
