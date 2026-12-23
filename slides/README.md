# LaTeX slides

A LaTeX (Beamer) deck by Nguyễn Hữu Phương presenting the RecSys 2025 paper, adapted from Giovanni De Toni's talk
(Tournesol, 16 March 2026, https://www.youtube.com/watch?v=eB0WPDCLdDY). `author_version.pdf` is the earlier build with the author's own
title, bio and wording. Name, student ID, lecturer and date are set in `preamble.tex`.

Only the 10-minute version (`main_10min.*`, `script_10min*.md`) is published in the repository; the full deck (`main.tex`, `script.md`, `script_vi.md`, `author_version.pdf`) is kept locally.

Build: `sh build.sh`, or `tectonic main_10min.tex` if only the text changed.

| File | Content |
|---|---|
| `main.tex`, `preamble.tex` | setup, colours, fonts, positioning helpers |
| `beamerthemeHUST.sty`, `img/hust_*.png` | HUST theme, copied from the MTEval final report; title page after "Beamer Theme HUST" by Nguyễn Đức Hùng (Overleaf, LPPL 1.3c) |
| `figures.tex` | all charts (pgfplots), pipeline diagram, Algorithm 1 |
| `sections/*.tex` | the slides |
| `main_10min.tex`, `script_10min.md`, `script_10min_vi.md` | 10-minute version: 17 of the same slides plus an 11-slide appendix with all experimental results, for questions (the paper, then my own experiments and improvement), with its own scripts |
| `script.md`, `script_vi.md` | speaker script in English and Vietnamese, slide by slide, with questions and answers |
| `scripts/*.py` | generate `data/` |
| `img/` | photos, screenshots and logos cropped from the video |

## Where each chart comes from

| Slide | Data | Script |
|---|---|---|
| 10, 17 (behaviour table) | saved output of the authors' `data_analysis.ipynb` | `published_kuairand_data.py` |
| 9, 17 (watch time, Property 1) | bar and dot positions read from the authors' figures in the arXiv source of 2507.16829 | `published_kuairand_data.py` |
| 13 (risk curve) | formula, illustration only | `make_illustrative_data.py` |
| 14, 16 (item scores) | 20 example scores measured from the author's slide, illustration only | `make_illustrative_data.py` |
| 18-21 (KuaiRand experiments) | `mitigating-harm-recsys/results`, 10 runs | `make_result_data.py` |
| 26-29 (my experiments and improvement) | `data/mine_*.dat`, copied from `report/latex/figures` (`fig_c1_excess.dat`, `fig_4_4_users.dat`, `fig_c3_lightgcl.dat`, `fig_c3_supgbdt.dat`); numbers as in report chapters 4 and 5 | none |
| 23, 24 (Yambda experiments) | `data/yambda_results`, 10 runs, copied from https://github.com/geektoni/risk-controlling-recommender-systems (commit 81373d3, GPL-3.0) | `make_result_data.py` |

Slides 9, 10 and 17 are therefore recovered from published results, not recomputed. `sh build.sh --raw` recomputes
them from the raw KuaiRand-27K logs (https://zenodo.org/records/10439422, CC BY 4.0) with `kuairand_stats.py`.
That script has only been tested on a partial log so far, never on the full data.

Lines are means over runs; bands and error bars are +-1 standard deviation.

**Rescaling.** The authors min-max rescale the risk of each run before plotting "Empirical reduction"
(slides 18, 21, 23, 24), which forces every curve to end at 100%. The slides follow the authors. To plot
the unscaled reduction, set `\riskcol` to `emp_raw` in `figures.tex`. Slide 20 is unscaled, as in the original.

## Rights

Slide content, photos, screenshots and logos belong to their owners. Ask the author before publishing this deck.
Titillium Web is under the SIL Open Font License (`fonts/OFL.txt`).