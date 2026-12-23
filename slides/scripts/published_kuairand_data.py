#!/usr/bin/env python3
"""Recover the KuaiRand statistics on slides 9, 10 and 17 from what the authors published.

Alternative to kuairand_stats.py, which recomputes the same files from the 9.9 GB raw logs.
Writes the same files in data/:
  table_behaviour.tex   from the saved output of the authors' notebook (exact, 2 decimals)
  hist_*.dat            bar heights read from the vector figure in the arXiv source
  beta_property.dat     bar and marker heights measured in the arXiv PNG
  strip_beta.dat        dot positions measured in the same PNG

  python published_kuairand_data.py --notebook mitigating-harm-recsys/data_analysis/data_analysis.ipynb \\
                                    --arxiv path/to/unpacked/arXiv-2507.16829-source
Needs pdftocairo (poppler), numpy, pandas, pillow and scipy.
"""
import argparse, json, os, re, subprocess
import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage as nd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def table(nb):
    text = "".join("".join(o.get("text", [])) for c in json.load(open(nb))["cells"] for o in c.get("outputs", []))
    rows = {}
    for l in text.splitlines():
        m = re.match(r"(Not Flagged|Flagged) \$.rightarrow\$ (Not Flagged|Flagged) \t (.*)", l)
        if m:
            i, u, *w = [s.strip() for s in m[3].split("\t")]
            w = [re.findall(r"[\d.]+", s) for s in w]
            rows[m[1], m[2]] = (float(i), float(u), [[float(v) for v in s] for s in w])
    sym = {"Not Flagged": r"\ok", "Flagged": r"\no"}
    n, f, lines = "Not Flagged", "Flagged", []
    for k in ((n, n), (n, f), (f, f), (f, n)):
        i, u, w = rows[k]
        us = "100.0" if u > 99.995 else f"{u:.2f}"
        lines.append(f"{sym[k[0]]}\\,$\\to$\\,{sym[k[1]]} & {i:.2f} & {us} & "
                     + " & ".join("\\wt" + "".join(f"{{{v:.2f}}}" for v in s) for s in w) + r" \\")
    open(f"{OUT}/table_behaviour.tex", "w").write("\n".join(lines) + "\n")
    open(f"{OUT}/table_behaviour_oknot.tex", "w").write(lines[1] + "\n")
    print("\n".join(lines))
    g = lambda s: float(re.search(re.escape(s) + r"\s+([\d.]+)", text)[1])
    total = int(g("Final interaction size:"))
    pairs = round(total * g("% of repeated videos") / 100)
    return dict(first_views=total - pairs, pairs_ok=pairs * (1 - g("% of videos that get flagged (then repeated):") / 100),
                p_none=g("% of videos with H_0=0 that get flagged:") / 100, zero=0.21178482493442458)


def boxes(svg, pat):
    out = []
    for m in re.finditer(r"<path ([^>]*?)/>", svg):
        if re.search(pat, m[1]):
            d = re.search(r' d="([^"]*)"', m[1])[1]
            t = re.search(r"matrix\(([^)]*)\)", m[1])
            a = [float(v) for v in t[1].split(",")] if t else [1, 0, 0, 1, 0, 0]
            p = np.array([float(v) for v in re.findall(r"-?[\d.]+", d)]).reshape(-1, 2)
            p = np.c_[a[0] * p[:, 0] + a[2] * p[:, 1] + a[4], a[1] * p[:, 0] + a[3] * p[:, 1] + a[5]]
            out.append((p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()))
    return np.array(out)


def histograms(pdf, ref):
    svg = subprocess.run(["pdftocairo", "-svg", pdf, "-"], capture_output=True, text=True, check=True).stdout
    grid = boxes(svg, r'stroke="rgb\(79\.\d+%, 79\.\d+%, 79\.\d+%\)"')        # light grey y grid lines
    for name, rgb, unit in (("no", "29", 1e7), ("yes", "86", 2e4)):
        b = boxes(svg, rf'fill="rgb\({rgb}\.')
        assert len(b) == 130, len(b)
        main, inset = b[:100], b[100:]
        g = grid[(grid[:, 0] < main[:, 0].min()) & (grid[:, 2] > main[:, 2].max())]
        ys = np.sort(np.unique(np.round(g[:, 1], 2)))[::-1]                         # 0, 1 unit, ...
        cnt = (main[:, 3] - main[:, 1]) / (ys[0] - ys[1]) * unit
        x = np.linspace(0, 3, 101)
        h = inset[:, 3] - inset[:, 1]
        sel = np.clip((np.minimum(x[1:], 2.5) - np.maximum(x[:-1], .7)) / .03, 0, 1)  # inset has no y axis:
        h = h / h.sum() * (cnt * sel).sum()                                           # match the main plot's total
        for tag, e, c in (("main", x, cnt), ("inset", np.linspace(.7, 2.5, 31), h)):
            pd.DataFrame({"x": e, "count": np.r_[c, c[-1]].round(1)}).to_csv(f"{OUT}/hist_{tag}_{name}.dat", sep=" ", index=False)
        print(name, "grid", ys, "peak", f"{cnt[0]:.4g}", "sum", f"{cnt.sum():.5g}")
        ref[name] = cnt.sum()


def runs(v):
    e = np.flatnonzero(np.diff(np.r_[0, v.astype(int), 0]))
    return list(zip(e[::2], e[1::2] - 1))


def property1(png, ref):
    a = np.asarray(Image.open(png).convert("RGB")).astype(int)
    near = lambda c, t=60: np.abs(a - np.array(c)).sum(2) < t
    dark = a.sum(2) < 300
    spines = [r for r in runs(dark[200:850].mean(0) > .95)]                         # vertical axis lines
    xs = [np.mean(r) for r in spines]
    tick = lambda x0, x1: [np.mean(r) for r in runs(dark[100:930, int(x0):int(x1)].mean(1) > .8)]
    ly = [t + 100 for t in tick(xs[0] - 38, xs[0] - 10)]; ry = [t + 100 for t in tick(xs[2] - 38, xs[2] - 10)]
    ky = [t + 100 for t in tick(xs[-1] + 10, xs[-1] + 38)]
    print("spines", xs, "ticks", ly, ry, ky)
    # bars and line on the right-hand plot
    top = np.array([.0 + v for v in ry])                                            # 1.0, 0.5, 0.0
    val = lambda y: (top[-1] - y) / (top[-1] - top[0]) * 1e-3
    green, orange, rows = near((23, 143, 108), 70), near((213, 94, 0), 60), []
    cols = [r for r in runs(green[int(top[-1]) - 25]) if r[1] - r[0] > 100]
    # the last bar is crossed by a marker, so use the five equal steps
    step = (cols[1][0] - cols[0][0]); c0 = np.mean(cols[0])
    lab, n = nd.label(nd.binary_opening(orange, np.ones((25, 25))))
    dots = sorted(nd.center_of_mass(lab > 0, lab, range(1, n + 1)), key=lambda p: p[1])
    for i, beta in enumerate(("None", 0, .01, .1, .5)):
        x = int(c0 + i * step - 85)
        y = np.flatnonzero(green[:, x]).min()
        av = (ky[-1] - dots[i][0]) / (ky[-1] - ky[0]) * 1e6
        rows.append(dict(i=i, beta=beta, p_report=round(float(val(y)), 7), available=int(av)))
    pd.DataFrame(rows).to_csv(f"{OUT}/beta_property.dat", sep=" ", index=False)
    print(pd.DataFrame(rows).to_string())
    print("check: P(report | None) notebook", ref["p_none"], "| available notebook", round(ref["pairs_ok"]))
    # strip plot: possible dot centres = blue area eroded by one dot
    blue = near((1, 115, 178), 60)
    R = 18
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    cen = nd.binary_erosion(blue, xx ** 2 + yy ** 2 <= (R - 1) ** 2)
    lab, n = nd.label(cen); pts = []
    for s in nd.find_objects(lab):
        sub = np.argwhere(lab[s] > 0) + [s[0].start, s[1].start]
        pts += [sub.mean(0)] if len(sub) < 120 else [p for p in sub if p[0] % 9 == 0 and p[1] % 9 == 0]
    p = np.array(pts)
    w = (ly[-1] - p[:, 0]) / (ly[-1] - ly[0]) * 40
    mid = (xs[0] + xs[1]) / 2; unit = (xs[1] - xs[0]) / 2                           # categories at 0 and 1
    pd.DataFrame({"x": (p[:, 1] - xs[0]) / unit - .5, "w": np.maximum(w, 0)}).round(3).to_csv(f"{OUT}/strip_beta.dat", sep=" ", index=False)
    print("strip points", len(p), "max W", w.max(), "max W reported", w[p[:, 1] > mid].max(), "(notebook 7.4065)")


if __name__ == "__main__":
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q.add_argument("--notebook", required=True); q.add_argument("--arxiv", required=True)
    a = q.parse_args()
    ref = table(a.notebook)
    histograms(f"{a.arxiv}/figures/data_analysis/012_repeated_videos_watch_time.pdf", ref)
    print("check: first views", ref["first_views"], "| histogram total (W < 300%)", round(ref["no"] + ref["yes"]))
    property1(f"{a.arxiv}/figures/data_analysis/015_beta_repeated_videos.png", ref)
