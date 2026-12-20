import sys, runpy, matplotlib
matplotlib.use("Agg")
from matplotlib import RcParams
_orig = RcParams.__setitem__
def _set(self, k, v):
    if k == "text.usetex": v = False
    _orig(self, k, v)
RcParams.__setitem__ = _set
script = sys.argv[1]; sys.argv = sys.argv[1:]
runpy.run_path(script, run_name="__main__")
