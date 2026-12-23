#!/usr/bin/env python3
"""Aggregate the raw KuaiRand-27K logs into the data behind slides 15-20, 46 and 47.

Port of the authors' notebook mitigating-harm-recsys/data_analysis/data_analysis.ipynb
(cells 3-16). Only small aggregates are written; the raw logs are never saved.

  # stream from Zenodo (9.9 GB download, nothing stored on disk)
  python slides/scripts/kuairand_stats.py --zenodo
  # or read log_standard_*.csv files that are already unpacked
  python slides/scripts/kuairand_stats.py --dir path/to/KuaiRand-27K/data

Data: Gao et al., KuaiRand, CIKM 2022, https://zenodo.org/records/10439422 (CC BY 4.0).
"""
import argparse, collections, glob, io, json, os, subprocess, sys, tarfile, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pc

URL = "https://zenodo.org/records/10439422/files/KuaiRand-27K.tar.gz"
SIZE = 9892191178
LOGS = 4                      # number of log_standard_* files in the archive
COLS = {"user_id": pa.int32(), "video_id": pa.int32(), "time_ms": pa.int64(),
        "is_hate": pa.int8(), "play_time_ms": pa.int32(), "duration_ms": pa.float64()}


class RangeStream(io.RawIOBase):
    """Sequential reader over parallel HTTP range requests, with a bounded buffer."""
    def __init__(self, url, size, chunk=16 << 20, workers=6):
        self.url, self.size, self.chunk = url, size, chunk
        self.pool, self.q, self.next = ThreadPoolExecutor(workers), collections.deque(), 0
        self.buf, self.pos, self.done, self.t0, self.last = b"", 0, 0, time.time(), 0
        for _ in range(workers + 2):
            self._push()

    def _push(self):
        if self.next < self.size:
            a, b = self.next, min(self.next + self.chunk, self.size) - 1
            self.next = b + 1
            self.q.append(self.pool.submit(self._get, a, b))

    def _get(self, a, b):
        for k in range(12):
            r = subprocess.run(["curl", "-sfL", "-m", "300", "-r", f"{a}-{b}", self.url], capture_output=True)
            if r.returncode == 0 and len(r.stdout) == b - a + 1:
                return r.stdout
            time.sleep(min(60, 3 * 2 ** k))
        raise IOError(f"range {a}-{b} failed")

    def readable(self):
        return True

    def readinto(self, out):
        if self.pos >= len(self.buf):
            if not self.q:
                return 0
            self.buf, self.pos = self.q.popleft().result(), 0
            self._push()
            self.done += len(self.buf)
            if time.time() - self.last > 60:
                self.last = time.time()
                print(f"{self.done/1e9:.2f}/{self.size/1e9:.2f} GB, {self.done/1e6/(self.last-self.t0+1):.1f} MB/s", flush=True)
        n = min(len(out), len(self.buf) - self.pos)
        out[:n] = self.buf[self.pos:self.pos + n]
        self.pos += n
        return n


def read_log(fh, parts, max_rows=None):
    rd = pc.open_csv(fh, read_options=pc.ReadOptions(block_size=32 << 20),
                     convert_options=pc.ConvertOptions(include_columns=list(COLS), column_types=COLS))
    n = 0
    for b in rd:
        parts.append({c: b.column(c).to_numpy(zero_copy_only=False) for c in COLS})
        n += len(b)
        if max_rows and n >= max_rows:
            break
    return n


def collect(args):
    parts, found = [], 0
    if args.dir:
        for f in sorted(glob.glob(os.path.join(args.dir, "**", "log_standard_*.csv"), recursive=True)):
            with open(f, "rb") as fh:
                print(os.path.basename(f), read_log(fh, parts, args.max_rows), flush=True)
            found += 1
    else:
        with tarfile.open(fileobj=io.BufferedReader(RangeStream(URL, SIZE), 1 << 20), mode="r|gz", bufsize=1 << 20) as t:
            for m in t:
                print("member", m.name, m.size, flush=True)
                if os.path.basename(m.name).startswith("log_standard_"):
                    print("  rows", read_log(t.extractfile(m), parts), flush=True)
                    found += 1
                    if found == LOGS:
                        break
    if found != LOGS and not args.max_rows:
        sys.exit(f"expected {LOGS} log_standard_* files, found {found}")
    return {c: np.concatenate([p[c] for p in parts]) for c in COLS}


def analyse(d, out):
    s = {"interactions_raw": int(len(d["user_id"])), "users_raw": int(len(np.unique(d["user_id"]))),
         "users_reporting_raw": int(len(np.unique(d["user_id"][d["is_hate"] == 1])))}
    keep = d["duration_ms"] > 0                                       # notebook cell 4
    d = {c: v[keep] for c, v in d.items()}
    hu = np.unique(d["user_id"][d["is_hate"] == 1])
    keep = np.isin(d["user_id"], hu)
    d = {c: v[keep] for c, v in d.items()}
    s["interactions"], s["users_reporting"] = int(len(d["user_id"])), int(len(hu))
    rate = pd.Series(d["is_hate"].astype(float)).groupby(d["user_id"]).mean()
    s["pct_users_reporting"] = 100 * s["users_reporting_raw"] / s["users_raw"]
    s["pct_reporters_below_1pct"] = float(100 * (rate <= 0.01).mean())

    o = np.lexsort((d["time_ms"], d["video_id"], d["user_id"]))       # cell 9
    u, v = d["user_id"][o], d["video_id"][o]
    hate, play = d["is_hate"][o], d["play_time_ms"][o] / 1000.0
    frac = d["play_time_ms"][o] / d["duration_ms"][o]
    del d
    first = np.r_[True, (u[1:] != u[:-1]) | (v[1:] != v[:-1])]
    i1 = np.flatnonzero(first)
    i1 = i1[np.r_[i1[1:], len(u)] - i1 > 1]                           # pairs seen at least twice
    i2 = i1 + 1
    s["pairs_repeated"], s["pct_repeated"] = int(len(i1)), 100 * len(i1) / len(u)

    # Table 2 (cell 12): mean, sd and 75th percentile of the watch time in seconds
    ok, no, rows, lab = r"\ok", r"\no", [], {(0, 0): "ok ok", (0, 1): "ok no", (1, 1): "no no", (1, 0): "no ok"}
    nu = len(np.unique(u[i1]))
    for (a, b), l in lab.items():
        m = (hate[i1] == a) & (hate[i2] == b)
        x, y = play[i1[m]], play[i2[m]]
        rows.append(dict(first=l.split()[0], second=l.split()[1], pct_interactions=100 * m.mean(),
                         pct_users=100 * len(np.unique(u[i1[m]])) / nu,
                         **{f"{k}_{f}": g for k, z in (("w1", x), ("w2", y))
                            for f, g in (("mean", z.mean()), ("sd", z.std(ddof=1)), ("q75", np.quantile(z, .75)))}))
    t = pd.DataFrame(rows)
    t.to_csv(f"{out}/table_behaviour.csv", index=False)
    with open(f"{out}/table_behaviour.tex", "w") as f:
        for r in t.itertuples():
            f.write(f"\\{r.first}\\,$\\to$\\,\\{r.second} & {r.pct_interactions:.2f} & {'100.0' if r.pct_users > 99.995 else format(r.pct_users, '.2f')} & "
                    + " & ".join(f"\\wt{{{getattr(r, k+'_mean'):.2f}}}{{{getattr(r, k+'_sd'):.2f}}}{{{getattr(r, k+'_q75'):.2f}}}" for k in ("w1", "w2"))
                    + r" \\" + "\n")

    # Watch-time histograms of first views (cell 16)
    f1, h1 = frac[first], hate[first]
    main = (f1 >= 0) & (f1 < 3)
    s["pct_first_views_zero_watch"] = float(100 * (f1[main] == 0).mean())
    for c, n in ((0, "no"), (1, "yes")):
        for tag, sel, bins in (("main", main, 100), ("inset", (f1 >= .7) & (f1 < 2.5), 30)):
            cnt, e = np.histogram(f1[sel & (h1 == c)], bins=bins)
            pd.DataFrame({"x": np.r_[e], "count": np.r_[cnt, cnt[-1]]}).to_csv(f"{out}/hist_{tag}_{n}.dat", sep=" ", index=False)

    # Property 1 (cell 14): risk on the second view, given a first view above beta
    w, h2 = frac[i1[hate[i1] == 0]], hate[i2[hate[i1] == 0]]
    pd.DataFrame([dict(i=k, beta=b, p_report=h2[m].mean(), available=int(m.sum()))
                  for k, b in enumerate(("None", 0, .01, .1, .5))
                  for m in [np.ones(len(w), bool) if b == "None" else w > b]]).to_csv(f"{out}/beta_property.dat", sep=" ", index=False)
    s["max_first_watch_when_reported_second"] = float(w[h2 == 1].max()) if (h2 == 1).any() else None

    # Strip plot of the same pairs. One point per (jitter, W) cell keeps the vector figure small.
    rng, pts = np.random.default_rng(0), []
    for c in (0, 1):
        y = w[h2 == c]
        x = rng.uniform(-.1, .1, len(y))
        key = np.unique(np.c_[np.round(x / .012), np.round(y / .25)], axis=0, return_index=True)[1]
        pts.append(pd.DataFrame({"x": c + x[key], "w": y[key]}))
    pd.concat(pts).round(4).to_csv(f"{out}/strip_beta.dat", sep=" ", index=False)
    json.dump(s, open(f"{out}/kuairand_stats.json", "w"), indent=1)
    print(json.dumps(s, indent=1)); print(t.round(2).to_string())
    print(open(f"{out}/beta_property.dat").read())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--dir"); g.add_argument("--zenodo", action="store_true")
    p.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
    p.add_argument("--max-rows", type=int, help="rows per file, for a quick test only")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    analyse(collect(a), a.out)
