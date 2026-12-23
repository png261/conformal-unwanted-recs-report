"""Tính lại Fig. 1, Fig. 2 (phải), Table 1, Table 2 của bài báo từ log gốc KuaiRand-27K, và cùng phân tích trên Yambda-50M.

Đọc cache Parquet do notebooks/eda_kuairand_yambda.ipynb tạo trên ổ Passport.
Chạy: uv run --no-project --with duckdb --with pandas python scripts/make_raw_eda_figs.py
Kết quả: report/latex/figures/{fig_3_0_raw_*,fig_3_4_raw,fig_4_10_*}.dat và results/eda/summary.json
"""
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report/latex/figures"
RES = ROOT / "results/eda"
CACHE = "/Volumes/Passport/eda_cache"
BETAS = [None, 0, 0.01, 0.1, 0.5, 0.9]

con = duckdb.connect()
con.execute("PRAGMA threads=6; PRAGMA memory_limit='7GB'")
con.execute(f"PRAGMA temp_directory='{CACHE}/tmp'")


def q(sql):
    return con.execute(sql).df()


def load(norm):
    """Bảng 'first' (lần xem đầu của mỗi cặp người dùng, mục) và 'pair' (lần 1, lần 2); chỉ giữ người dùng có H=1."""
    con.execute("DROP TABLE IF EXISTS first; DROP TABLE IF EXISTS pair; DROP TABLE IF EXISTS users")
    con.execute(f"CREATE TEMP TABLE users AS SELECT uid, count(*) n, sum(H) h, sum(frac) f FROM '{norm}/bkt=*/*.parquet' GROUP BY 1 HAVING sum(H)>0")
    for i, d in enumerate(sorted(Path(norm).glob("bkt=*"))):
        p = f"{d}/*.parquet"
        con.execute(f"""CREATE OR REPLACE TEMP TABLE k AS SELECT uid,item,H,play_s,frac,dur_s,
              row_number() OVER (PARTITION BY uid,item ORDER BY ts) k FROM '{p}' WHERE uid IN (SELECT uid FROM users) QUALIFY k<=2""")
        new = "CREATE TEMP TABLE {} AS" if i == 0 else "INSERT INTO {}"
        con.execute(new.format("first") + " SELECT H,play_s::FLOAT play_s,frac::FLOAT frac,dur_s::FLOAT dur_s FROM k WHERE k=1")
        con.execute(new.format("pair") + """ SELECT a.uid,a.H H1,b.H H2,a.play_s p1,b.play_s p2,a.frac f1,b.frac f2
              FROM k a JOIN k b ON a.uid=b.uid AND a.item=b.item AND a.k=1 AND b.k=2""")


def summary(norm):
    u = q("SELECT * FROM users")
    rate = u.h / u.n * 100
    s = dict(users=len(u), interactions=int(u.n.sum()), flags=int(u.h.sum()))
    s["first_views"] = int(q("SELECT count(*) c FROM first").c[0])
    s["table1"] = {f"{a}-{b}": round(float(((rate >= a) & (rate < b)).mean() * 100), 1) for a, b in [(0, .1), (.1, .3), (.3, 1), (1, 101)]}
    top = u.sort_values("h", ascending=False)
    s["top10_share"] = round(float(top.h.head(round(len(u) * .1)).sum() / u.h.sum() * 100), 1)
    s["frac_by_H"] = q(f"SELECT H, count(*) n, avg(frac) mean, median(frac) med, avg((play_s=0)::INT)*100 zero FROM '{norm}/bkt=*/*.parquet' WHERE uid IN (SELECT uid FROM users) GROUP BY 1 ORDER BY 1").round(4).to_dict("records")
    s["flag_first_pct"] = float(q("SELECT avg(H)*100 c FROM first").c[0])
    n, nu = q("SELECT count(*) c, count(DISTINCT uid) u FROM pair").iloc[0]
    s["pairs"], s["pairs_pct"] = int(n), float(n / u.n.sum() * 100)
    s["table2"] = q(f"SELECT H1,H2,count(*) n,count(*)*100.0/{n} pct,count(DISTINCT uid)*100.0/{nu} users_pct,avg(p1) p1,avg(p2) p2,avg(f1) f1,avg(f2) f2 FROM pair GROUP BY 1,2 ORDER BY 1,2").round(4).to_dict("records")
    s["users_reshown_flagged_pct"] = float(q("SELECT count(DISTINCT uid) c FROM pair WHERE H1=1").c[0] / s["users"] * 100)
    beta = []
    for b in BETAS:
        r = q(f"SELECT count(*) n, sum(H2) x FROM pair WHERE H1=0 {'' if b is None else f'AND f1>{b}'}").iloc[0]
        beta.append(dict(beta=b, n=int(r.n), x=int(r.x), p=float(r.x / r.n)))
    s["beta"] = beta
    s["p2_given_f"] = float(q("SELECT avg(H2) c FROM pair WHERE H1=1").c[0])
    return s, np.sort(rate.values)


def hist(where, edges, col="frac", base=None):
    """% số lần xem đầu của mỗi nhóm H trong từng khoảng."""
    n = len(edges) - 1
    d = q(f"SELECT H, least(floor(({col}-{edges[0]})/{(edges[-1] - edges[0]) / n}+1e-6),{n - 1})::INT b, count(*) c FROM first WHERE {where} GROUP BY 1,2")
    out = {}
    for h in (0, 1):
        s = d[d.H == h].set_index("b").c.reindex(range(len(edges) - 1), fill_value=0)
        total = s.sum() if base is None else q(f"SELECT count(*) c FROM first WHERE H={h} AND {base}").c[0]
        out[h] = (s / total * 100).values
    return out


def save(name, df):
    df.to_csv(OUT / name, sep=" ", index=False)


def w_hist(name, lo, hi, n):
    edges = np.linspace(lo, hi, n + 1).round(6)
    h = hist(f"frac>={lo} AND frac<{hi}", edges, base="frac<3")
    save(name, pd.DataFrame(dict(w=edges * 100, no=np.r_[h[0], h[0][-1]], yes=np.r_[h[1], h[1][-1]])).round(5))


def ecdf(name, r):
    grid = np.logspace(-3, 2, 121)
    save(name, pd.DataFrame(dict(h=grid, share=np.searchsorted(r, grid, side="right") / len(r) * 100)).round(5))


def main():
    RES.mkdir(parents=True, exist_ok=True)
    norm = f"{CACHE}/kr_norm"
    load(norm)
    kr, r = summary(norm)
    kr["zero_first_pct"] = float(q("SELECT avg((frac=0)::INT)*100 c FROM first WHERE frac<3").c[0])
    ecdf("fig_4_10_ecdf_kr.dat", r)
    w_hist("fig_3_0_raw_main.dat", 0, 3, 100)
    w_hist("fig_3_0_raw_zoom.dat", 0.7, 2.5, 30)
    w_hist("fig_4_10_w_kr.dat", 0, 1.5, 30)
    base = "H=1 AND round(dur_s) BETWEEN 6 AND 15 AND play_s>0"
    for i, w in enumerate(["frac>0", "frac>0 AND frac<=1", "frac>1"], 1):
        x = q(f"SELECT play_s FROM first WHERE {base} AND {w}").play_s.values
        c, e = np.histogram(np.log10(x), bins=100)
        save(f"fig_3_0_raw_dwell{i}.dat", pd.DataFrame(dict(s=10 ** e, pct=np.r_[c / c.sum() * 100, 0])).round(5))
    save("fig_3_4_raw.dat", pd.DataFrame([dict(i=i, p=b["p"] * 1e3, n=b["n"] / 1e6) for i, b in enumerate(kr["beta"][:5])]).round(5))

    norm = f"{CACHE}/yb_norm"
    load(norm)
    yb, r = summary(norm)
    ecdf("fig_4_10_ecdf_yb.dat", r)
    w_hist("fig_4_10_w_yb.dat", 0, 1.5, 30)
    save("fig_4_10_beta.dat", pd.DataFrame([dict(i=i, kr=a["p"] * 100, yb=b["p"] * 100) for i, (a, b) in enumerate(zip(kr["beta"], yb["beta"]))]).round(6))
    (RES / "summary.json").write_text(json.dumps(dict(kuairand=kr, yambda=yb), indent=1))
    print(json.dumps(dict(kuairand=kr, yambda=yb)))


if __name__ == "__main__":
    main()
