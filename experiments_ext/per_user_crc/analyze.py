"""Summarise results/per_user_crc into summary.md. Main table: test users who also have calibration data."""
import glob, sys
import numpy as np, pandas as pd
ROOT = "../../results/per_user_crc"
NAMES = {"unfiltered": "Không lọc", "global": "Ngưỡng chung", "group": "Theo nhóm (cải tiến 1)",
         "pu_eq13": "Từng người, Eq. 13", "pu_plugin": "Từng người, bỏ dự phòng",
         "pu_calrule": "Từng người, luật tác giả + calibration", "pu_oracle": "Từng người, luật tác giả (dùng test)"}

def load(d):
    return pd.concat(pd.read_csv(f) for f in sorted(glob.glob(f"{d}/per_user_*_run*.csv")))

def table(d, method, users, red):
    x = d[(d.method == method) & (d.users == users)]
    out = ["| phương pháp | rủi ro (%) | nDCG@20 | Recall@20 | độ dài | thay thế | không lọc | chặt nhất |", "|---|---|---|---|---|---|---|---|"]
    for ap, name in NAMES.items():
        y = x[x.approach == ap]
        if ap != "unfiltered":
            y = y[np.isclose(y.reduction, red)]
        m, s = y.mean(numeric_only=True), y.std(numeric_only=True)
        out.append(f"| {name} | {100*m.risk:.3f} ± {100*s.risk:.3f} | {m.ndcg:.3f} ± {s.ndcg:.3f} | {m.recall:.3f} | {m['size']:.1f} | {m.replaced:.2f} | {100*m.share_unfiltered:.1f}% | {100*m.share_strictest:.1f}% |")
    return "\n".join(out)

def violations(d, method, users):
    x = d[(d.method == method) & (d.users == users) & (d.alpha > 0)]
    out = ["| phương pháp | điểm vượt α (10 run × 24 mức) | mức α bị vượt theo trung bình 10 run |", "|---|---|---|"]
    for ap, name in list(NAMES.items())[1:]:
        y = x[x.approach == ap]
        g = y.groupby(y.reduction.round(6))[["risk", "alpha"]].mean()
        out.append(f"| {name} | {(y.risk > y.alpha).sum()}/{len(y)} | {(g.risk > g.alpha).sum()}/{len(g)} |")
    return "\n".join(out)

def report(path, title):
    d = load(path)
    s = [f"# {title}", f"Runs: {sorted(int(r) for r in d.run_id.unique())}. LightGCL, beta=0, k=20. Trung bình ± độ lệch chuẩn giữa các run."]
    for m in ("hybrid", "remove"):
        s.append(f"\n## {'Replace' if m == 'hybrid' else 'Remove'}")
        for users in ("calibrated", "calibrated_hard", "calibrated_easy", "all"):
            n = d[(d.users == users) & (d.method == m)].n_users.mean()
            s.append(f"\n### Tập người dùng: {users} (n ≈ {n:.0f})")
            for r in ((0.25, 0.5, 0.75) if users == "calibrated" else (0.5,)):
                s.append(f"\nMức giảm mong muốn {100*r:.0f}%\n\n" + table(d, m, users, r))
            s.append("\n" + violations(d, m, users))
    open(f"{path}/summary.md", "w").write("\n".join(s) + "\n")

report(ROOT, "Ngưỡng chung, theo nhóm và theo từng người dùng")
report(f"{ROOT}/calib_rank_watch", "Như trên, nhưng tập hiệu chỉnh cũng xếp hạng theo thời gian xem")
