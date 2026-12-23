"""Check global/group numbers against the saved results of ../group_crc."""
import sys
import numpy as np, pandas as pd
new_dir, runs = sys.argv[1], [int(r) for r in sys.argv[2:]]
old_dir = "../../results/group_crc"
M = {"ndcg": "nDCG @ k", "risk": "H(S,X)", "size": "|S|", "replaced": "random_items", "recall": "Recall @ k"}
for m in ("hybrid", "remove"):
    for r in runs:
        n = pd.read_csv(f"{new_dir}/per_user_{m}_lightgcl_run{r}.csv")
        o = pd.read_csv(f"{old_dir}/results_group_crc_kuairand_{m}_lightgcl_harm_runs{r}_0.0.csv")
        o = o[o.alpha >= 0]
        c = pd.read_csv(f"{new_dir}/calib_{m}_lightgcl_run{r}.csv")
        oc = pd.read_csv(f"{old_dir}/calib_group_crc_kuairand_{m}_lightgcl_runs{r}_0.0.csv")
        for g in ("all", "hard", "easy"):
            d = np.abs(c[g].values - oc[oc.group == g].calib_bound.values).max()
            print(m, r, "calibration curve", g, f"max|diff|={d:.2e}")
        for ap in ("global", "group"):
            for g, s in (("all", "all"), ("hard", "all_hard"), ("easy", "all_easy")):
                x = n[(n.approach == ap) & (n.users == s)].sort_values("alpha", ascending=False)
                y = o[(o.approach == ap) & (o.group == g)].sort_values("alpha", ascending=False)
                assert len(x) == len(y) == 25
                if (x.n_users.values != y.n_test_users.values).any():
                    # group_crc reports users tied at the cut-off in both groups; here they are only in "hard"
                    print(m, r, ap, g, f"skipped: n={x.n_users.iloc[0]} vs {y.n_test_users.iloc[0]} (ties)")
                    continue
                print(m, r, ap, g, " ".join(f"{k}={np.abs(x[k].values - y[v].values).max():.2e}" for k, v in M.items()))
