#!/usr/bin/env python
"""Sinh dữ liệu .dat để vẽ lại (pgfplots) các hình Fig. 1-6 của bài báo, thay cho việc nhúng hình gốc.

Chạy từ thư mục gốc repo:
    mitigating-harm-recsys/.venv/bin/python scripts/make_goc_figs.py

Fig. 3-6: tính từ CSV 10 run của tác giả (mitigating-harm-recsys/results), theo đúng cách xử lý
          trong analytics/plot_figure_{3_and_4,5,6}.py: trung bình và độ lệch chuẩn (ddof=1) qua 10 run.
Fig. 1-2: log gốc KuaiRand-27K không có trong repo, nên số liệu lấy từ hình tác giả công bố:
          - W_%, Tính chất 1: slides/data/{hist_*,beta_property}.dat (slides/scripts/published_kuairand_data.py;
            tính lại từ log gốc bằng slides/scripts/kuairand_stats.py --dir <KuaiRand-27K>)
          - thời gian xem: chiều cao cột đọc từ hình vector 011_dwell_time_6-12.pdf (cần pdftocairo).
"""
import os, re, subprocess
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
AUTH = os.path.join(ROOT, "mitigating-harm-recsys", "results")
SLIDE = os.path.join(ROOT, "slides", "data")
FIG = os.path.join(ROOT, "report", "latex", "figures")
GRID = np.linspace(0, 100, 25)


def load(path, rescale):
    """Như rescale_group của tác giả; mỗi run được xử lý riêng."""
    out = []
    for _, g in pd.read_csv(path, float_precision="high").groupby("run_id"):
        h0 = g.loc[g.alpha == -1, "H(S,X)"].values[0]
        g = g[g.alpha != h0].copy()
        g.loc[g.alpha == -1, "alpha"] = h0
        g["x"] = [GRID[np.argmin(np.abs(GRID - v))] for v in 100 * (1 - g.alpha / h0)]
        h = g["H(S,X)"].copy()
        if rescale:
            lo, hi = h.min(), h.max()
            h[g.x == 0] = hi
            h = (h - lo) / (hi - lo) * h0
        g["emp"] = 100 * (1 - h / h0)
        g["frac"] = 100 * g["random_items"] / g["|S|"]
        out.append(g)
    return pd.concat(out).rename(columns={"nDCG @ k": "ndcg", "Recall @ k": "recall", "|S|": "size", "random_items": "seen"})


def write(name, series, cols):
    """<name>.dat: trung bình; <name>_band.dat: biên dưới rồi biên trên đảo ngược, tức một đa giác khép kín."""
    m, lo, hi = {}, {}, {}
    for key, d in series.items():
        a = d.groupby("x")[cols].agg(["mean", "std"])
        for c in cols:
            m[f"{key}_{c}"] = a[c]["mean"]
            lo[f"{key}_{c}"], hi[f"{key}_{c}"] = a[c]["mean"] - a[c]["std"], a[c]["mean"] + a[c]["std"]
    m, lo, hi = map(pd.DataFrame, (m, lo, hi))
    assert not m.isna().any().any() and len(m) == 25, name
    m.round(5).to_csv(f"{FIG}/{name}.dat", sep=" ")
    pd.concat([lo, hi[::-1]]).round(5).to_csv(f"{FIG}/{name}_band.dat", sep=" ")
    return m


NAME = "results_kuairand_{}_{}_harm_10_{}_0.3_100_False_{}.csv"
STRAT = {"remove": "remove", "replace": "hybrid"}
MODELS = ["lightgcl", "gformer", "siren", "sigformer"]

# Fig. 3 và Fig. 4
main = {f"{m}_{s}": load(f"{AUTH}/01_results_remove_replace/" + NAME.format(c, m, "0.0", "all"), True)
        for m in MODELS for s, c in STRAT.items()}
write("fig_4_5_goc", main, ["ndcg", "recall", "emp", "size"])
bars = pd.DataFrame({"x": [12.5, 25, 50, 75, 100]})
for m in MODELS:
    a = main[f"{m}_replace"].groupby("x").frac.agg(["mean", "std"]).loc[bars.x]
    bars[m], bars[m + "_sd"] = a["mean"].values, a["std"].values
bars.round(4).to_csv(f"{FIG}/fig_4_6_goc.dat", sep=" ", index_label="i")

# Fig. 5 (không chuẩn hóa min-max) và Fig. 6
beta = {t: load(f"{AUTH}/02_ablation_beta/" + NAME.format("hybrid", "lightgcl", b, "all"), False)
        for t, b in (("bnone", "-1.0"), ("b0", "0.0"), ("b50", "0.5"), ("b100", "1.0"))}
write("fig_4_7_goc", beta, ["emp", "ndcg", "seen", "size"])
users = {f"{u}_{s}": load(f"{AUTH}/03_results_hard_easy_users/" + NAME.format(c, "lightgcl", "0.0", u), True)
         for u in ("easy", "hard") for s, c in STRAT.items()}
write("fig_4_8_goc", users, ["emp", "ndcg"])

# Fig. 1a: tỉ lệ (%) trên tổng số video của từng nhóm (lần xem đầu, W_% < 300%)
dens = {}
for g in ("no", "yes"):
    d = pd.read_csv(f"{SLIDE}/hist_main_{g}.dat", sep=" ")
    z = pd.read_csv(f"{SLIDE}/hist_inset_{g}.dat", sep=" ")
    total = d["count"][:-1].sum()
    for tag, t in (("main", d), ("zoom", z)):
        dens.setdefault(tag, pd.DataFrame({"w": 100 * t.x}))[g] = 100 * t["count"] / total
for tag, t in dens.items():
    t.round(5).to_csv(f"{FIG}/fig_3_0_{tag}.dat", sep=" ", index=False)

# Fig. 1b: cột histogram trong hình vector; trục x là log với giới hạn đặt trong notebook của tác giả
svg = subprocess.run(["pdftocairo", "-svg", f"{FIG}/goc/data_analysis/011_dwell_time_6-12.pdf", "-"],
                     capture_output=True, text=True, check=True).stdout


def boxes(pat):
    out = []
    for m in re.finditer(r"<path ([^>]*?)/>", svg):
        if re.search(pat, m[1]):
            p = np.array(re.findall(r"-?[\d.]+", re.search(r' d="([^"]*)"', m[1])[1]), float).reshape(-1, 2)
            t = re.search(r"matrix\(([^)]*)\)", m[1])
            a = [float(v) for v in t[1].split(",")] if t else [1, 0, 0, 1, 0, 0]
            p = np.c_[a[0] * p[:, 0] + a[2] * p[:, 1] + a[4], a[1] * p[:, 0] + a[3] * p[:, 1] + a[5]]
            out.append([*p.min(0), *p.max(0)])
    return np.array(out)


axes = boxes(r'fill="rgb\(100%, 100%, 100%\)"')[1:4]
b = boxes(r'fill="rgb\(29\.')
print("Fig. 1b: số cột", len(b))
for k, (ax, (x0, x1)) in enumerate(zip(axes, ((.5, 200), (.5, 20), (5, 200))), 1):
    s = b[(b[:, 0] + b[:, 2] > 2 * ax[0]) & (b[:, 0] + b[:, 2] < 2 * ax[2])]
    lg = lambda v: np.log10(x0) + (v - ax[0]) / (ax[2] - ax[0]) * np.log10(x1 / x0)
    # cột rỗng hoặc ngoài khung không có trong hình: đặt các cột đọc được lên lưới bin đều
    w = np.median(s[:, 2] - s[:, 0])
    j = np.rint((s[:, 0] - s[0, 0]) / w).astype(int)
    assert (np.diff(j) >= 1).all() and np.abs(s[:, 0] - s[0, 0] - j * w).max() < .25 * w, "lưới bin không đều"
    h = np.zeros(j[-1] + 1)
    h[j] = s[:, 3] - s[:, 1]
    e = 10 ** lg(s[0, 0] + w * np.arange(len(h) + 1))
    print(" panel", k, "khoảng", e[[0, -1]].round(3), "đỉnh tại", e[h.argmax()].round(2))
    pd.DataFrame({"s": e, "pct": 100 * np.r_[h, h[-1]] / h.sum()}).round(5).to_csv(f"{FIG}/fig_3_0_dwell{k}.dat", sep=" ", index=False)

# Fig. 2 (phải)
t = pd.read_csv(f"{SLIDE}/beta_property.dat", sep=" ", keep_default_na=False)
pd.DataFrame({"i": t.i, "p": 1000 * t.p_report, "n": t.available / 1e6}).round(5).to_csv(f"{FIG}/fig_3_4_goc.dat", sep=" ", index=False)
print(t.to_string())

# Đối chiếu với dữ liệu slide (tính độc lập)
for m in MODELS:
    for s in STRAT:
        r = pd.read_csv(f"{SLIDE}/kuairand_{s}_{m}.dat", sep=" ")
        a = main[f"{m}_{s}"].groupby("x")[["emp", "ndcg", "size"]].mean()
        print("lệch so với slide", m, s, np.abs(a.values - r[["emp", "ndcg", "size"]].values).max().round(6))
