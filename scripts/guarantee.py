import glob, pandas as pd
for f in sorted(glob.glob("results/01_results_remove_replace/*.csv")):
    d = pd.read_csv(f); d = d[d.alpha >= 0].copy()
    d["row"] = d.groupby("run_id").cumcount()
    d["viol"] = d["H(S,X)"] > d["alpha"] + 1e-12
    g = d.groupby("row").agg(alpha=("alpha","mean"), H=("H(S,X)","mean"))
    name = f.split("/")[-1].split("_harm")[0].replace("results_kuairand_","")
    print(f"{name:22s} single-run violations: {d.viol.sum():3d}/{len(d)}  mean-over-10-runs violations: {(g.H > g.alpha + 1e-12).sum()}/{len(g)}  max mean(H-alpha): {(g.H-g.alpha).max():+.6f}")
