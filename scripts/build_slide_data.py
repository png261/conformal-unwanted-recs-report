"""Aggregate the authors' result CSVs into a small JSON used by the interactive slides.

Values are the raw (not min-max rescaled) means over runs. For each run:
  desired reduction   = 100 * (1 - alpha / baseline_risk)
  empirical reduction = 100 * (1 - risk / baseline_risk)
where baseline_risk is the risk of the unfiltered recommender (row with alpha == -1).
"""
import glob, json, os, sys
import pandas as pd

root = sys.argv[1]   # path to mitigating-harm-recsys/results
out = sys.argv[2]

def summarize(path):
    d = pd.read_csv(path)
    rows = []
    for run, g in d.groupby("run_id"):
        base = g.loc[g.alpha == -1, "H(S,X)"].values[0]
        g = g[g.alpha >= 0].sort_values("alpha", ascending=False).reset_index(drop=True)
        g["i"] = range(len(g))
        g["desired"] = 100 * (1 - g.alpha / base)
        g["empirical"] = 100 * (1 - g["H(S,X)"] / base)
        g["violation"] = g["H(S,X)"] > g.alpha + 1e-12
        g["base"] = base
        rows.append(g)
    a = pd.concat(rows)
    m = a.groupby("i").agg(desired=("desired", "mean"), empirical=("empirical", "mean"),
                           ndcg=("nDCG @ k", "mean"), recall=("Recall @ k", "mean"),
                           size=("|S|", "mean"), replaced=("random_items", "mean"),
                           alpha=("alpha", "mean"), risk=("H(S,X)", "mean"),
                           violRuns=("violation", "sum"))
    m["meanViolation"] = m.risk > m.alpha + 1e-12
    base = a.groupby("run_id").base.first()
    base_ndcg = d.loc[d.alpha == -1, "nDCG @ k"].mean()
    return {"runs": int(a.run_id.nunique()), "baseRisk": float(base.mean()), "baseNdcg": float(base_ndcg),
            "points": [{k: (round(float(v), 6) if not isinstance(v, (bool,)) else bool(v)) for k, v in r.items()}
                       for r in m.reset_index(drop=True).to_dict("records")]}

res = {}
for sub in ["01_results_remove_replace", "02_ablation_beta", "03_results_hard_easy_users"]:
    res[sub] = {}
    for f in sorted(glob.glob(os.path.join(root, sub, "*.csv"))):
        p = os.path.basename(f).replace(".csv", "").split("_")
        # results_kuairand_<method>_<model>_<score>_<runs>_<beta>_<baseharm>_<epoch>_<single>_<users>
        key = f"{p[2]}|{p[3]}|beta={p[6]}|{p[10]}"
        res[sub][key] = summarize(f)
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w") as fh:
    fh.write("window.RESULTS = " + json.dumps(res, separators=(",", ":")) + ";\n")
print({k: list(v.keys()) for k, v in res.items()})
