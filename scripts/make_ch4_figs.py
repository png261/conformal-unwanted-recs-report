#!/usr/bin/env python
"""Sinh dữ liệu .dat, bảng và summary cho Chương 4 (báo cáo thu hoạch).

Chạy từ thư mục gốc repo bài thu hoạch:
    mitigating-harm-recsys/.venv/bin/python -I scripts/make_ch4_figs.py

Đầu vào : mitigating-harm-recsys/results/{01,02,03}_*/ (10 run của tác giả)
          results/plan_a/*.csv (phương án A, run 0, do chúng tôi chạy lại)
Đầu ra  : report/latex/figures/fig_4_*.dat  (số liệu THÔ, trung bình 10 run, không chuẩn hóa min-max)
          results/ch4/summary.json, results/ch4/summary.md
"""
import glob, json, os
import numpy as np
import pandas as pd

ROOT = os.getcwd()
AUTH = os.path.join(ROOT, "mitigating-harm-recsys", "results")
FIG = os.path.join(ROOT, "report", "latex", "figures")
OUT = os.path.join(ROOT, "results", "ch4")
PLAN_A = os.path.join(ROOT, "results", "plan_a")
os.makedirs(OUT, exist_ok=True)

MODELS = ["lightgcl", "gformer", "sigformer", "siren"]
STRATS = {"remove": "remove", "replace": "hybrid"}
EPS = 1e-12


def load(path):
    d = pd.read_csv(path, float_precision="high")
    out = []
    for r, g in d.groupby("run_id"):
        g = g.copy()
        h0 = g.loc[g.alpha < 0, "H(S,X)"].iloc[0]
        nd0 = g.loc[g.alpha < 0, "nDCG @ k"].iloc[0]
        g = g[g.alpha >= 0].copy()
        g["h0"] = h0
        g["ndcg0"] = nd0
        g["desired"] = 100 * (1 - g.alpha / h0)
        g["desired"] = g["desired"].round(2)
        g["empirical"] = 100 * (1 - g["H(S,X)"] / h0)
        out.append(g)
    return pd.concat(out)


def mean_curve(d):
    g = d.groupby("desired").agg(alpha=("alpha", "mean"), H=("H(S,X)", "mean"),
                                 emp=("empirical", "mean"), ndcg=("nDCG @ k", "mean"),
                                 recall=("Recall @ k", "mean"), S=("|S|", "mean"),
                                 repl=("random_items", "mean"), h0=("h0", "mean"),
                                 lam=("gamma", "mean"))
    return g.sort_index()


def guarantee(d):
    viol_run = int((d["H(S,X)"] > d.alpha + EPS).sum())
    n_run = len(d)
    c = mean_curve(d)
    v = c.H > c.alpha + EPS
    pos = c[c.alpha > 0]
    rel = (pos.H - pos.alpha) / pos.alpha
    dpos = d[d.alpha > 0]
    rel_run = ((dpos["H(S,X)"] - dpos.alpha) / dpos.alpha)
    per_run = d.assign(v=d["H(S,X)"] > d.alpha + EPS).groupby("run_id").v.sum()
    return dict(viol_single=viol_run, n_single=n_run, viol_mean=int(v.sum()),
                viol_mean_pos=int((pos.H > pos.alpha + EPS).sum()), n_mean=len(c),
                max_rel_excess_mean_pct=float(100 * rel.max()),
                max_rel_excess_run_pct=float(100 * rel_run.max()),
                runs_with_violation=int((per_run > 0).sum()),
                emp_at_100=float(c.loc[c.index.max(), "emp"]))


def write_dat(path, df, cols):
    with open(path, "w") as f:
        f.write(" ".join(["desired"] + cols) + "\n")
        for idx, row in df.iterrows():
            f.write(" ".join([f"{idx:.2f}"] + [f"{row[c]:.6g}" for c in cols]) + "\n")


summary = {"main": {}, "beta": {}, "users": {}, "plan_a": {}}

# ---- (a), (b): 4 mô hình x Remove/Replace ----
main = pd.DataFrame()
for m in MODELS:
    for s, code in STRATS.items():
        f = f"{AUTH}/01_results_remove_replace/results_kuairand_{code}_{m}_harm_10_0.0_0.3_100_False_all.csv"
        d = load(f)
        c = mean_curve(d)
        key = f"{m}_{s}"
        for col in ["emp", "ndcg", "S", "repl", "recall"]:
            main[f"{key}_{col}"] = c[col]
        main[f"{key}_H"] = 100 * c.H
        main[f"{key}_alpha"] = 100 * c.alpha
        g = guarantee(d)
        g.update(h0_pct=float(100 * d.h0.mean()), ndcg_nofilter=float(d.ndcg0.mean()),
                 ndcg_at_50=float(c.loc[50.0, "ndcg"]), S_at_50=float(c.loc[50.0, "S"]),
                 repl_at_50=float(c.loc[50.0, "repl"]), ndcg_at_100=float(c.loc[100.0, "ndcg"]),
                 S_at_100=float(c.loc[100.0, "S"]), repl_at_100=float(c.loc[100.0, "repl"]),
                 emp_at_50=float(c.loc[50.0, "emp"]), recall_at_50=float(c.loc[50.0, "recall"]))
        summary["main"][key] = g
write_dat(f"{FIG}/fig_4_1_main.dat", main, list(main.columns))

# ---- (c): beta ----
beta = pd.DataFrame()
for b in ["-1.0", "0.0", "0.1", "0.5", "1.0", "1.5"]:
    d = load(f"{AUTH}/02_ablation_beta/results_kuairand_hybrid_lightgcl_harm_10_{b}_0.3_100_False_all.csv")
    c = mean_curve(d)
    tag = "bnone" if b == "-1.0" else "b" + b.replace(".", "")
    for col in ["emp", "ndcg", "S", "repl"]:
        beta[f"{tag}_{col}"] = c[col]
    g = guarantee(d)
    g.update(S_at_100=float(c.loc[100.0, "S"]), S_at_50=float(c.loc[50.0, "S"]),
             emp_at_50=float(c.loc[50.0, "emp"]), ndcg_at_50=float(c.loc[50.0, "ndcg"]),
             repl_at_50=float(c.loc[50.0, "repl"]), ndcg_at_100=float(c.loc[100.0, "ndcg"]))
    summary["beta"][b] = g
write_dat(f"{FIG}/fig_4_3_beta.dat", beta, list(beta.columns))

# ---- (d): nhóm người dùng ----
users = pd.DataFrame()
for u in ["easy", "hard"]:
    for s, code in STRATS.items():
        d = load(f"{AUTH}/03_results_hard_easy_users/results_kuairand_{code}_lightgcl_harm_10_0.0_0.3_100_False_{u}.csv")
        c = mean_curve(d)
        key = f"{u}_{s}"
        users[f"{key}_H"] = 100 * c.H
        users[f"{key}_ndcg"] = c.ndcg
        users[f"{key}_emp"] = c.emp
        users["alpha"] = 100 * c.alpha
        g = guarantee(d)
        g.update(h0_group_pct=float(100 * d.h0.mean()), H_at_50_pct=float(100 * c.loc[50.0, "H"]),
                 alpha_at_50_pct=float(100 * c.loc[50.0, "alpha"]), ndcg_at_50=float(c.loc[50.0, "ndcg"]),
                 ndcg_nofilter=float(d.ndcg0.mean()), H_at_0_pct=float(100 * c.loc[0.0, "H"]),
                 alpha_at_0_pct=float(100 * c.loc[0.0, "alpha"]))
        summary["users"][key] = g
write_dat(f"{FIG}/fig_4_4_users.dat", users, list(users.columns))

# ---- Phương án A: so sánh run 0 với run 0 của tác giả ----
COLS = {"gamma": "lam", "alpha": "alpha", "H(S,X)": "H", "|S|": "S", "random_items": "repl",
        "nDCG @ k": "ndcg", "Recall @ k": "recall"}
for f in sorted(glob.glob(f"{PLAN_A}/*.csv")):
    name = os.path.basename(f)
    parts = name.split("_")  # results kuairand method model harm 1 beta 0.3 100 False users.csv
    method, model, b, users_ = parts[2], parts[3], parts[6], parts[-1].replace(".csv", "")
    if users_ != "all":
        ref = f"{AUTH}/03_results_hard_easy_users/results_kuairand_{method}_{model}_harm_10_{b}_0.3_100_False_{users_}.csv"
    elif b != "0.0":
        ref = f"{AUTH}/02_ablation_beta/results_kuairand_{method}_{model}_harm_10_{b}_0.3_100_False_all.csv"
    else:
        ref = f"{AUTH}/01_results_remove_replace/results_kuairand_{method}_{model}_harm_10_{b}_0.3_100_False_all.csv"
    mine = pd.read_csv(f, float_precision="high").reset_index(drop=True)
    r0 = pd.read_csv(ref, float_precision="high")
    r0 = r0[r0.run_id == 0].reset_index(drop=True)
    assert len(mine) == len(r0), (name, len(mine), len(r0))
    diff = {v: float((mine[k] - r0[k]).abs().max()) for k, v in COLS.items()}
    diff["n_lam_diff"] = int(((mine.gamma - r0.gamma).abs() > EPS).sum())
    # thời gian chạy từ log (dòng "Run 0: 100%|...| 1/1 [mm:ss<...")
    t = None
    logf = f + ".log"
    if os.path.exists(logf):
        import re
        txt = open(logf, errors="ignore").read()
        mm = re.findall(r"Run 0: 100%\|[^\[]*\[(\d+):(\d+)<", txt)
        if mm:
            t = int(mm[-1][0]) * 60 + int(mm[-1][1])
    viol_mine = int((mine[mine.alpha >= 0]["H(S,X)"] > mine[mine.alpha >= 0].alpha + EPS).sum())
    viol_ref = int((r0[r0.alpha >= 0]["H(S,X)"] > r0[r0.alpha >= 0].alpha + EPS).sum())
    summary["plan_a"][f"{method}_{model}_{b}_{users_}"] = dict(file=name, ref=os.path.relpath(ref, ROOT),
                                                              seconds=t, viol_mine=viol_mine, viol_ref=viol_ref, **diff)

json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=2, ensure_ascii=False)

# ---- summary.md ----
L = ["# Số liệu Chương 4 (sinh bởi scripts/make_ch4_figs.py)", "",
     "## Kiểm chứng bảo đảm (10 run của tác giả, beta = 0)", "",
     "| Cấu hình | Vượt / 250 (từng run) | Số run có vượt | Vượt TB / 25 | Vượt TB, alpha>0 | Vượt max TB (%) | Vượt max 1 run (%) | Giảm thực tế tại 100% |",
     "|---|---|---|---|---|---|---|---|"]
for k, g in summary["main"].items():
    L.append(f"| {k} | {g['viol_single']}/{g['n_single']} | {g['runs_with_violation']} | {g['viol_mean']}/{g['n_mean']} | {g['viol_mean_pos']} | {g['max_rel_excess_mean_pct']:+.2f} | {g['max_rel_excess_run_pct']:+.2f} | {g['emp_at_100']:.1f} |")
L += ["", "## Beta (LightGCL Replace)", "", "| beta | Vượt TB / 25 | Vượt / 250 | Giảm thực tế tại 100% | |S| tại 100% | |S| tại 50% |", "|---|---|---|---|---|---|"]
for k, g in summary["beta"].items():
    L.append(f"| {k} | {g['viol_mean']} | {g['viol_single']} | {g['emp_at_100']:.1f} | {g['S_at_100']:.2f} | {g['S_at_50']:.2f} |")
L += ["", "## Nhóm người dùng (LightGCL)", "", "| Nhóm | H gốc nhóm (%) | H tại 50% (%) | alpha tại 50% (%) | Vượt TB / 25 | nDCG tại 50% |", "|---|---|---|---|---|---|"]
for k, g in summary["users"].items():
    L.append(f"| {k} | {g['h0_group_pct']:.3f} | {g['H_at_50_pct']:.4f} | {g['alpha_at_50_pct']:.4f} | {g['viol_mean']} | {g['ndcg_at_50']:.4f} |")
L += ["", "## Phương án A (run 0) so với run 0 của tác giả: chênh lệch tuyệt đối lớn nhất", "",
      "| Cấu hình | lambda | alpha | H | S | repl | nDCG | Recall | giây | vượt (ta/tác giả) |", "|---|---|---|---|---|---|---|---|---|---|"]
for k, g in summary["plan_a"].items():
    L.append(f"| {k} | {g['lam']:.2e} | {g['alpha']:.2e} | {g['H']:.2e} | {g['S']:.2e} | {g['repl']:.2e} | {g['ndcg']:.2e} | {g['recall']:.2e} | {g['seconds']} | {g['viol_mine']}/{g['viol_ref']} |")
open(f"{OUT}/summary.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))


# ================== Bảng LaTeX ==================
TAB = os.path.join(ROOT, "report", "latex", "tables")
NAME = {"lightgcl": "LightGCL", "gformer": "GFormer", "sigformer": "SIGFormer", "siren": "SiReN"}
BS = "\\"
EOL = " " + BS + BS


def vn(x, d=1):
    return f"{x:.{d}f}".replace(".", "{,}")


def sci(x):
    if x == 0:
        return "0"
    e = int(np.floor(np.log10(abs(x))))
    m = x / 10 ** e
    return "$" + vn(m, 1) + BS + "cdot 10^{" + str(e) + "}$"


# Bảng 4.2: kiểm chứng bảo đảm
rows = []
for m in MODELS:
    for s in ["remove", "replace"]:
        g = summary["main"][f"{m}_{s}"]
        mx = g["max_rel_excess_mean_pct"]
        mx_s = "--" if mx <= 0 else "+" + vn(mx, 1)
        rows.append(f"{NAME[m] if s == 'remove' else ''} & {'Remove' if s == 'remove' else 'Replace'} & "
                    f"{g['viol_single']}/250 & {g['runs_with_violation']}/10 & "
                    f"{g['viol_mean']}/25 ({g['viol_mean_pos']}) & {mx_s} & +{vn(g['max_rel_excess_run_pct'], 1)} & "
                    f"{vn(g['emp_at_100'], 1)}" + EOL)
    if m != MODELS[-1]:
        rows.append(BS + "midrule")
tab42 = r"""% Bảng 4.2 — Kiểm chứng lời hứa "rủi ro <= alpha" trên 10 run của tác giả (beta = 0, k = 20).
% Sinh tự động bởi scripts/make_ch4_figs.py từ mitigating-harm-recsys/results/01_results_remove_replace/.
\begin{table}[htbp]
\centering
\caption{Kiểm chứng lời hứa “rủi ro $\le \alpha$” trên 10 run của tác giả ($\beta = 0$, $k = 20$, 25 mức $\alpha$ kể cả $\alpha = 0$). \emph{Từng run}: số cặp (mức $\alpha$, run) có rủi ro thực tế $> \alpha$ và số run có ít nhất một lần vượt. \emph{TB 10 run}: số mức $\alpha$ bị vượt khi lấy trung bình 10 run (trong ngoặc: không tính $\alpha = 0$). \emph{Vượt max}: mức vượt tương đối lớn nhất $(H-\alpha)/\alpha$ với $\alpha > 0$, trên đường trung bình và trong một run bất kỳ (“--”: đường trung bình không vượt). Cột cuối: mức giảm thực tế trung bình khi yêu cầu giảm 100\% ($\alpha = 0$).}
\label{tab:4_2_bao_dam}
\footnotesize
\setlength{\tabcolsep}{4pt}
\begin{tabular}{llcccccc}
\toprule
 & & \multicolumn{2}{c}{Từng run} & TB 10 run & \multicolumn{2}{c}{Vượt max (\%)} & Giảm tại \\
\cmidrule(lr){3-4}\cmidrule(lr){6-7}
Mô hình & Chiến lược & Số lần vượt & Số run & Số mức vượt & TB & 1 run & $\alpha=0$ (\%) \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
"""
open(f"{TAB}/tab_4_2_bao_dam.tex", "w").write(tab42)

# Bảng 4.1: tái lập (phương án A)
ORDER = [("hybrid", m, "0.0", "all") for m in MODELS] + [("remove", m, "0.0", "all") for m in MODELS] + \
        [("hybrid", "lightgcl", b, "all") for b in ["0.5", "1.0", "-1.0"]] + \
        [(s, "lightgcl", "0.0", u) for u in ["easy", "hard"] for s in ["hybrid", "remove"]]
rows = []
for i, (s, m, b, u) in enumerate(ORDER):
    k = f"{s}_{m}_{b}_{u}"
    strat = "Replace" if s == "hybrid" else "Remove"
    bb = "không lọc" if b == "-1.0" else vn(float(b), 1)
    uu = {"all": "tất cả", "easy": "ít báo cáo", "hard": "hay báo cáo"}[u]
    head = f"{NAME[m]} & {strat} & {bb} & {uu}"
    if k not in summary["plan_a"]:
        rows.append(head + " & " + BS + "multicolumn{7}{c}{" + BS + "emph{chưa chạy xong}}" + EOL)
    else:
        g = summary["plan_a"][k]
        t = "--" if g["seconds"] is None else vn(g["seconds"] / 60, 1)
        lam = "0" if g["n_lam_diff"] == 0 else f"{g['n_lam_diff']}/25"
        rows.append(head + f" & {lam} & {sci(g['H'])} & {sci(g['S'])} & {sci(g['ndcg'])} & {sci(g['recall'])} & "
                    f"{g['viol_mine']}/{g['viol_ref']} & {t}" + EOL)
    if i in (3, 7, 10):
        rows.append(BS + "midrule")
tab41 = r"""% Bảng 4.1 — Phương án A: chạy lại run 0 cho 15 cấu hình, so với run 0 của tác giả.
% Sinh tự động bởi scripts/make_ch4_figs.py từ results/plan_a/ và mitigating-harm-recsys/results/.
\begin{table}[htbp]
\centering
\caption{Tái lập run 0 của 15 cấu hình (phương án A) so với run 0 trong file kết quả của tác giả. Cột $\hat\lambda$: số mức $\alpha$ (trên 25) có ngưỡng khác tác giả. Các cột $\Delta$: chênh lệch tuyệt đối lớn nhất trên 26 dòng của file kết quả (25 mức $\alpha$ và hệ thống gốc). Cột “Vượt”: số mức $\alpha$ có rủi ro $> \alpha$ ở run 0, của chúng tôi / của tác giả. Thời gian: một run trên Apple M1, 4 nhân CPU, chạy song song với các thực nghiệm khác.}
\label{tab:4_1_tai_lap}
\scriptsize
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{llllccccccc}
\toprule
Mô hình & Chiến lược & $\beta$ & Nhóm & $\hat\lambda$ & $\Delta H$ & $\Delta|S|$ & $\Delta$nDCG & $\Delta$Recall & Vượt & Phút \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
"""
open(f"{TAB}/tab_4_1_tai_lap.tex", "w").write(tab41)
print("tables written")


# Bảng 4.3: điểm giữa (mức giảm mong muốn 50%)
rows = []
for m in MODELS:
    a, b = summary["main"][f"{m}_remove"], summary["main"][f"{m}_replace"]
    rows.append(f"{NAME[m]} & {vn(a['ndcg_at_50'], 3)} & {vn(b['ndcg_at_50'], 3)} & {vn(a['S_at_50'], 1)} & {vn(b['S_at_50'], 1)} & "
                f"{vn(b['repl_at_50'], 1)} & {vn(a['emp_at_50'], 1)}\\% & {vn(b['emp_at_50'], 1)}\\%" + EOL)
nd0 = summary["main"]["lightgcl_replace"]["ndcg_nofilter"]
tab43 = r"""% Bảng 4.3 — Các đại lượng tại mức giảm mong muốn 50%, trung bình 10 run của tác giả (beta = 0, k = 20).
% Sinh tự động bởi scripts/make_ch4_figs.py.
\begin{table}[htbp]
\centering
\caption{Remove và Replace tại mức giảm mong muốn 50\% ($\alpha \approx 0{,}117\%$), trung bình 10 run của tác giả ($\beta=0$, $k=20$). Hệ thống chưa lọc có nDCG@20 $= """ + vn(nd0, 3) + r"""$ và $|S| = 20$.}
\label{tab:4_3_diem_giua}
\footnotesize
\begin{tabular}{lccccccc}
\toprule
 & \multicolumn{2}{c}{nDCG@20} & \multicolumn{2}{c}{$|S|$} & Video thay thế & \multicolumn{2}{c}{Mức giảm thực tế} \\
\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){7-8}
Mô hình & Remove & Replace & Remove & Replace & (Replace) & Remove & Replace \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}
"""
open(f"{TAB}/tab_4_3_diem_giua.tex", "w").write(tab43)
print("tab43 written")
