
import sys, pandas as pd
src, out = sys.argv[1], sys.argv[2]
d = pd.read_csv(src, float_precision="high")
rows = {}
for r, g in d.groupby("run_id"):
    h0 = g.loc[g.alpha < 0, "H(S,X)"].iloc[0]
    g = g[g.alpha >= 0]
    des = (100*(1-g.alpha/h0)).round(2)
    emp = 100*(1-g["H(S,X)"]/h0)
    for a,b in zip(des, emp - des):
        rows.setdefault(a, {})[r] = b
runs = sorted(d.run_id.unique())
with open(out, "w") as f:
    f.write("desired " + " ".join(f"r{r}" for r in runs) + " mean\n")
    for a in sorted(rows):
        v = [rows[a][r] for r in runs]
        f.write(f"{a:.2f} " + " ".join(f"{x:.4f}" for x in v) + f" {sum(v)/len(v):.4f}\n")
