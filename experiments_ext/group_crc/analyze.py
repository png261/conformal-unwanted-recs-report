# Phân tích kết quả group_crc: so sánh ngưỡng chung (global) và ngưỡng theo nhóm (group).
# Chạy: ../../mitigating-harm-recsys/.venv/bin/python analyze.py
import glob, json, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = os.path.join(ROOT, "results", "group_crc")
AUTH = os.path.join(ROOT, "mitigating-harm-recsys", "results")
FIG = os.path.join(ROOT, "report", "latex", "figures", "data_5_1")
os.makedirs(FIG, exist_ok=True)

df = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(RES, "results_group_crc_*.csv")))])
cal = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(RES, "calib_group_crc_*.csv")))])
# desired_reduction = 1 - alpha/H0 = j/24 (25-point grid); round to remove float noise across runs
df.loc[df.alpha >= 0, "desired_reduction"] = np.round(df.loc[df.alpha >= 0, "desired_reduction"] * 24) / 24
runs = [int(r) for r in sorted(df.run_id.unique())]
EPS = 1e-12
out = {"runs": [int(r) for r in runs], "sanity": {}, "violations": {}, "at_reduction": {}, "calibration": {}}

# ---- 1. Sanity check: global approach must reproduce the authors' numbers ----
auth_files = {
    ("hybrid", "all"): "01_results_remove_replace/results_kuairand_hybrid_lightgcl_harm_10_0.0_0.3_100_False_all.csv",
    ("remove", "all"): "01_results_remove_replace/results_kuairand_remove_lightgcl_harm_10_0.0_0.3_100_False_all.csv",
    ("hybrid", "hard"): "03_results_hard_easy_users/results_kuairand_hybrid_lightgcl_harm_10_0.0_0.3_100_False_hard.csv",
    ("hybrid", "easy"): "03_results_hard_easy_users/results_kuairand_hybrid_lightgcl_harm_10_0.0_0.3_100_False_easy.csv",
    ("remove", "hard"): "03_results_hard_easy_users/results_kuairand_remove_lightgcl_harm_10_0.0_0.3_100_False_hard.csv",
    ("remove", "easy"): "03_results_hard_easy_users/results_kuairand_remove_lightgcl_harm_10_0.0_0.3_100_False_easy.csv",
}
for (m, g), f in auth_files.items():
    a = pd.read_csv(os.path.join(AUTH, f))
    a = a[(a.run_id.isin(runs)) & (a.alpha >= 0)]
    o = df[(df.conformal_method == m) & (df.approach == "global") & (df.group == g) & (df.alpha >= 0)]
    if len(o) == 0:
        continue
    mg = o.merge(a, on=["run_id", "alpha"], suffixes=("", "_a"))
    mg = mg[mg.run_id.isin(o.run_id.unique())]
    out["sanity"][f"{m}/{g}"] = {
        "rows_matched": int(len(mg)),
        "max_abs_diff_gamma": float(np.nanmax(np.abs(mg["gamma"] - mg["gamma_a"]))) if mg["gamma"].notna().any() else None,
        "max_abs_diff_risk": float(np.max(np.abs(mg["H(S,X)"] - mg["H(S,X)_a"]))),
        "max_abs_diff_ndcg": float(np.max(np.abs(mg["nDCG @ k"] - mg["nDCG @ k_a"]))),
        "max_abs_diff_replaced": float(np.max(np.abs(mg["random_items"] - mg["random_items_a"]))),
    }

# ---- 2. Violations of risk <= alpha, per group ----
f = df[df.alpha >= 0].copy()
f["viol"] = f["H(S,X)"] > f["alpha"] + EPS
for (m, appr, g), d in f.groupby(["conformal_method", "approach", "group"]):
    per_run = d.groupby("run_id").viol.sum()
    mean_curve = d.groupby("desired_reduction").agg(H=("H(S,X)", "mean"), a=("alpha", "mean"))
    out["violations"][f"{m}/{appr}/{g}"] = {
        "per_run": {int(k): int(v) for k, v in per_run.items()},
        "total": int(per_run.sum()), "of": int(len(d)),
        "on_mean_curve": int((mean_curve.H > mean_curve.a + EPS).sum()), "of_mean": int(len(mean_curve)),
        "total_excl_alpha0": int(d[d.alpha > 0].viol.sum()), "of_excl_alpha0": int((d.alpha > 0).sum()),
    }

# ---- 3. Metrics at chosen desired reductions ----
metrics = ["H(S,X)", "nDCG @ k", "|S|", "random_items", "Recall @ k"]
for red in [0.25, 0.5, 0.75]:
    d = f[np.isclose(f.desired_reduction, red)]
    for (m, appr, g), dd in d.groupby(["conformal_method", "approach", "group"]):
        out["at_reduction"].setdefault(str(red), {})[f"{m}/{appr}/{g}"] = {
            "alpha": float(dd.alpha.mean()),
            **{k + "_mean": float(dd[k].mean()) for k in metrics},
            **{k + "_std": float(dd[k].std(ddof=1)) if len(dd) > 1 else 0.0 for k in metrics},
            "n_runs": int(len(dd)),
        }
base = df[df.alpha < 0].drop_duplicates(["run_id", "conformal_method", "group"])
for (m, g), dd in base.groupby(["conformal_method", "group"]):
    out["at_reduction"].setdefault("unfiltered", {})[f"{m}/{g}"] = {k + "_mean": float(dd[k].mean()) for k in metrics}
for (m, g), dd in df[df.alpha >= 0].groupby(["conformal_method", "group"]):
    out.setdefault("n_test_users", {})[f"{m}/{g}"] = {int(r): int(v) for r, v in dd.groupby("run_id").n_test_users.first().items()}

# ---- 4. Calibration curves: smallest achievable bound per group ----
for (m, g), dd in cal.groupby(["conformal_method", "group"]):
    out["calibration"][f"{m}/{g}"] = {
        "n_calib_users": {int(r): int(v) for r, v in dd.groupby("run_id").n_calib_users.first().items()},
        "min_bound": {int(r): float(v) for r, v in dd.groupby("run_id").calib_bound.min().items()},
        "one_over_n_plus_1": {int(r): 1.0 / (int(v) + 1) for r, v in dd.groupby("run_id").n_calib_users.first().items()},
    }

# ---- 5. Data for pgfplots (mean over runs, per desired reduction) ----
for (m, appr, g), d in f.groupby(["conformal_method", "approach", "group"]):
    c = d.groupby("desired_reduction").agg(alpha=("alpha", "mean"), risk=("H(S,X)", "mean"), risksd=("H(S,X)", "std"),
                                             ndcg=("nDCG @ k", "mean"), repl=("random_items", "mean"), size=("|S|", "mean")).reset_index()
    c["red"] = 100 * c.desired_reduction
    for col in ["alpha", "risk", "risksd"]:
        c[col] = 100 * c[col]  # percent
    c[["red", "alpha", "risk", "risksd", "ndcg", "repl", "size"]].fillna(0).to_csv(
        os.path.join(FIG, f"{m}_{appr}_{g}.dat"), sep=" ", index=False, float_format="%.6f")

json.dump(out, open(os.path.join(RES, "summary.json"), "w"), indent=2, ensure_ascii=False)

# ---- 6. Markdown summary ----
L = ["# Cải tiến 1 — ngưỡng theo nhóm (group-conditional CRC)", "",
     f"Runs: {runs}. LightGCL, beta=0, k=20. Rủi ro tính bằng % (H(S,X)*100).", "",
     "## Kiểm tra: phương pháp gốc (global) so với số của tác giả", "", "| cấu hình | số dòng | max|Δγ| | max|Δrủi ro| | max|ΔnDCG| | max|Δthay thế| |", "|---|---|---|---|---|---|"]
for k, v in out["sanity"].items():
    L.append(f"| {k} | {v['rows_matched']} | {v['max_abs_diff_gamma']} | {v['max_abs_diff_risk']:.2e} | {v['max_abs_diff_ndcg']:.4f} | {v['max_abs_diff_replaced']:.4f} |")
L += ["", "## Số mức α bị vượt (rủi ro > α)", "", "| method/approach/group | theo từng run | tổng | trên đường trung bình |", "|---|---|---|---|"]
for k, v in out["violations"].items():
    L.append(f"| {k} | {v['per_run']} | {v['total']}/{v['of']} (bỏ α=0: {v['total_excl_alpha0']}/{v['of_excl_alpha0']}) | {v['on_mean_curve']}/{v['of_mean']} |")
for red in ["0.25", "0.5", "0.75"]:
    L += ["", f"## Tại mức giảm mong muốn {float(red)*100:.0f}%", "", "| method/approach/group | α (%) | rủi ro (%) | nDCG@20 | |S| | số video thay thế | Recall@20 |", "|---|---|---|---|---|---|---|"]
    for k, v in out["at_reduction"].get(red, {}).items():
        L.append(f"| {k} | {100*v['alpha']:.4f} | {100*v['H(S,X)_mean']:.4f} ± {100*v['H(S,X)_std']:.4f} | {v['nDCG @ k_mean']:.4f} ± {v['nDCG @ k_std']:.4f} | {v['|S|_mean']:.3f} | {v['random_items_mean']:.3f} | {v['Recall @ k_mean']:.4f} |")
L += ["", "## Không lọc (hệ thống gốc)", "", "| method/group | rủi ro (%) | nDCG@20 |", "|---|---|---|"]
for k, v in out["at_reduction"].get("unfiltered", {}).items():
    L.append(f"| {k} | {100*v['H(S,X)_mean']:.4f} | {v['nDCG @ k_mean']:.4f} |")
L += ["", "## Hiệu chỉnh", "", "| method/group | số người dùng calibration | cận nhỏ nhất đạt được (%) | 1/(n+1) (%) |", "|---|---|---|---|"]
for k, v in out["calibration"].items():
    L.append(f"| {k} | {v['n_calib_users']} | { {r: round(100*x, 4) for r, x in v['min_bound'].items()} } | { {r: round(100*x, 4) for r, x in v['one_over_n_plus_1'].items()} } |")
open(os.path.join(RES, "summary.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))


# ---- 7. LaTeX table (generated, do not edit by hand) ----
TAB = os.path.join(ROOT, "report", "latex", "tables", "bang_5_1_nguong_theo_nhom.tex")
def vn(x, d):
    return f"{x:.{d}f}".replace(".", "{,}")
RED = "0.5"
grp_name = {"hard": "Hay báo cáo", "easy": "Ít báo cáo", "all": "Toàn bộ"}
meth_name = {"hybrid": "Replace", "remove": "Remove"}
alpha50 = np.mean([v["alpha"] for k, v in out["at_reduction"][RED].items()])
T = [r"% Bảng 5.1 — sinh tự động bởi experiments_ext/group_crc/analyze.py (không sửa tay).",
     r"\begin{table}[htbp]", r"\centering", r"\small",
     r"\caption{Ngưỡng chung (bài báo) so với ngưỡng theo nhóm (cải tiến) ở mức giảm mong muốn 50\% ($\alpha \approx " + vn(100*alpha50, 3) + r"\%$). LightGCL, $k=20$, $\beta=0$, trung bình run " + ", ".join(str(r) for r in runs) + r". $|S|$: số video trong danh sách; Thay thế: số video thay thế trung bình trong top-20 (chỉ Replace). Cột cuối: số mức $\alpha$ (trong 25 mức $\times$ " + str(len(runs)) + r" run) mà rủi ro thực tế của nhóm vượt $\alpha$, kể cả mức $\alpha = 0$.}",
     r"\label{tab:5_1_nguong_theo_nhom}",
     r"\begin{tabular}{llcccccc}", r"\toprule",
     r"Chiến lược & Nhóm & Ngưỡng & Rủi ro (\%) & nDCG@20 & $|S|$ & Thay thế & Vượt $\alpha$ \\", r"\midrule"]
for mi, m in enumerate(["hybrid", "remove"]):
    if not any(k.startswith(m + "/") for k in out["at_reduction"][RED]):
        continue
    for gi, g in enumerate(["hard", "easy", "all"]):
        u = out["at_reduction"]["unfiltered"].get(f"{m}/{g}")
        rows = []
        if u:
            rows.append(("Không lọc", u["H(S,X)_mean"], u["nDCG @ k_mean"], u["|S|_mean"], None, None))
        for appr, nm in [("global", "Chung"), ("group", "Theo nhóm")]:
            v = out["at_reduction"][RED].get(f"{m}/{appr}/{g}")
            w = out["violations"].get(f"{m}/{appr}/{g}")
            if v:
                rows.append((nm, v["H(S,X)_mean"], v["nDCG @ k_mean"], v["|S|_mean"], v["random_items_mean"], f"{w['total']}/{w['of']}"))
        for ri, (nm, h, nd, rc, rp, vi) in enumerate(rows):
            c1 = (r"\multirow{9}{*}{" + meth_name[m] + "}") if (gi == 0 and ri == 0) else ""
            c2 = (r"\multirow{" + str(len(rows)) + "}{*}{" + grp_name[g] + "}") if ri == 0 else ""
            T.append(f"{c1} & {c2} & {nm} & {vn(100*h, 3)} & {vn(nd, 3)} & {vn(rc, 1)} & {'--' if (rp is None or m == 'remove') else vn(rp, 2)} & {'--' if vi is None else vi} " + r"\\")
        if g != "all":
            T.append(r"\cmidrule(l){2-8}")
    T.append(r"\midrule" if mi == 0 else r"\bottomrule")
if T[-1] == r"\midrule":
    T[-1] = r"\bottomrule"
T += [r"\end{tabular}", r"\end{table}"]
open(TAB, "w").write("\n".join(T) + "\n")
