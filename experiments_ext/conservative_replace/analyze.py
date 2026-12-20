
import pandas as pd, numpy as np, json, sys, glob, os
M, R = sys.argv[1], sys.argv[2]
OUT = R + "/results/conservative_replace"
RUNS = [0, 1, 2]
VARS = ["original", "monotone_only", "point_nomono", "ucb_nomono", "point", "ucb"]
summary = {"runs": RUNS, "models": {}}
dat_rows = {}
def stats(df):
    # df: rows alpha>=0, columns run_id, ai, alpha, H, nDCG, S, rep
    per_run = {}
    for r, g in df.groupby("run_id"):
        ex = g[g["H(S,X)"] > g.alpha]
        exn0 = ex[ex.alpha > 0]
        per_run[int(r)] = dict(n_exceed=int(len(ex)), n_exceed_alpha_pos=int(len(exn0)),
            max_rel_exceed=float(((exn0["H(S,X)"]-exn0.alpha)/exn0.alpha).max()) if len(exn0) else 0.0)
    m = df.groupby("ai").agg(alpha=("alpha","mean"), H=("H(S,X)","mean"), ndcg=("nDCG @ k","mean"),
                             S=("|S|","mean"), rep=("random_items","mean"), recall=("Recall @ k","mean"))
    exm = m[m.H > m.alpha]; exm0 = exm[exm.alpha > 0]
    return dict(per_run=per_run,
        n_exceed_runs=[per_run[r]["n_exceed"] for r in sorted(per_run)],
        n_exceed_mean_curve=int(len(exm)), n_exceed_mean_curve_alpha_pos=int(len(exm0)),
        max_rel_exceed_mean_curve=float(((exm0.H-exm0.alpha)/exm0.alpha).max()) if len(exm0) else 0.0,
        max_abs_exceed_mean_curve=float((m.H-m.alpha).max()),
        max_rel_exceed_any_run=float(max(per_run[r]["max_rel_exceed"] for r in per_run)),
        ndcg_mean=float(m.ndcg.mean()), S_mean=float(m.S.mean()), rep_mean=float(m.rep.mean()),
        recall_mean=float(m.recall.mean())), m
for model in ["lightgcl", "gformer"]:
    a = pd.read_csv(f"{M}/results/01_results_remove_replace/results_kuairand_hybrid_{model}_harm_10_0.0_0.3_100_False_all.csv")
    a = a[a.run_id.isin(RUNS)]
    base = a[a.alpha < 0].groupby("run_id")["nDCG @ k"].mean()
    a = a[a.alpha >= 0].copy(); a["ai"] = a.groupby("run_id").cumcount()
    res = {}; curves = {}
    st, m = stats(a); res["author_replace"] = st; curves["author_replace"] = m
    f = glob.glob(f"{OUT}/results_conservative_kuairand_hybrid_{model}_harm_runs0_1_2_*.csv")
    if f:
        b = pd.read_csv(f[0]); b = b[b.alpha >= 0].copy()
        b["ai"] = b.groupby(["run_id","variant"]).cumcount()
        for v in VARS:
            st, m = stats(b[b.variant == v]); res[v] = st; curves[v] = m
        # sanity: 'original' vs author
        o = b[b.variant=="original"].sort_values(["run_id","ai"]).reset_index(drop=True)
        aa = a.sort_values(["run_id","ai"]).reset_index(drop=True)
        res["sanity_original_vs_author"] = dict(
            max_abs_diff_H=float((o["H(S,X)"]-aa["H(S,X)"]).abs().max()),
            max_abs_diff_gamma=float((o["gamma"]-aa["gamma"]).abs().max()),
            max_abs_diff_ndcg=float((o["nDCG @ k"]-aa["nDCG @ k"]).abs().max()),
            n_gamma_equal=int((o["gamma"]-aa["gamma"]).abs().lt(1e-12).sum()), n=int(len(o)))
        cj = glob.glob(f"{OUT}/calibration_conservative_{model}_runs0_1_2_*.json")
        if cj:
            cal = json.load(open(cj[0]))
            res["p_hat"] = {r: {k_: cal[r][k_] for k_ in ["n_repeated","x_reported_second","p_point","p_ucb_clopper_pearson","p_ucb_wilson"]} for r in cal}
    res["ndcg_unfiltered_mean"] = float(base.mean())
    summary["models"][model] = res
    # dat file: reduction(%) vs H-alpha for each curve
    ref = curves["author_replace"]
    lines = ["reduction alpha " + " ".join(f"{k_}_diff" for k_ in curves)]
    for i in ref.index:
        al = ref.alpha[i]; bh = ref.alpha.max()
        red = 100*(1 - al/ref.alpha.iloc[0]) if ref.alpha.iloc[0] > 0 else 0
        lines.append(f"{red:.2f} {al:.6e} " + " ".join(f"{(curves[k_].H[i]-curves[k_].alpha[i]):.6e}" for k_ in curves))
    dat_rows[model] = "\n".join(lines) + "\n"
json.dump(summary, open(f"{OUT}/summary.json","w"), indent=1)
for model, txt in dat_rows.items():
    open(f"{R}/report/latex/figures/fig_5_2_{model}.dat","w").write(txt)
print(json.dumps(summary, indent=1)[:6000])
