"""Numbers quoted in the report that had no stored source: split sizes and unfiltered nDCG on both datasets."""
import numpy as np
from lib import *
def ms(x): return f"{np.mean(x):.3f} ± {np.std(x):.3f}"
for model in ("lightgcl", "yb-lightgcl"):
    for proto in ("inter", "user"):
        fs = files(model, proto)
        tu, cu, nd, h0, mx, med = [], [], [], [], [], []
        for f in fs:
            d = np.load(f)
            tu.append(len(d["test_users"])); cu.append(len(d["calib_users"])); nd.append(np.nanmean(d["base_ndcg"].astype(float)))
            h0.append(100 * d["base_risk"].mean() / K); mx.append(d["calib_n"].max()); med.append(np.median(d["calib_n"]))
        print(f"{model} {proto} ({len(fs)} splits)")
        print("  test users                      ", ms(tu))
        print("  calibration users               ", ms(cu))
        print("  unfiltered nDCG@20              ", ms(nd))
        print("  unfiltered risk %               ", ms(h0))
        print("  calib interactions/user: median ", ms(med), "| max over all splits", int(np.max(mx)), "| mean of per-split max", f"{np.mean(mx):.1f}")
