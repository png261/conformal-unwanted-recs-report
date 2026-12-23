#!/usr/bin/env python3
"""Data for the two explanatory charts (slides "Calibrating" and "Deploying the threshold").

These charts explain the method and have no dataset behind them:
  * risk curve: logistic function with R(0.72) = alpha = 0.15 and a +-0.05 band clipped to [0, 1]
  * scores: 20 example item scores, measured from the bars in the authors' slide (error about 0.003)
"""
import os
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
ALPHA, LAMBDA = 0.15, 0.72
SCORES = [.524, .499, .488, .418, .391, .330, .328, .326, .312, .303,
          .299, .290, .285, .245, .227, .216, .160, .155, .149, .145]

k = np.log(1 / ALPHA - 1) / (LAMBDA - 0.5)
x = np.linspace(0, 1, 101)
r = 1 / (1 + np.exp(k * (x - 0.5)))
np.savetxt(f"{OUT}/risk_curve.dat", np.c_[x, r], header="lambda risk", comments="", fmt="%.5f")
band = np.r_[np.c_[x, np.clip(r + .05, 0, 1)], np.c_[x, np.clip(r - .05, 0, 1)][::-1]]   # closed outline
np.savetxt(f"{OUT}/risk_band.dat", band, header="lambda risk", comments="", fmt="%.5f")
np.savetxt(f"{OUT}/scores.dat", np.c_[1:21, SCORES], header="item score", comments="", fmt=["%d", "%.3f"])
