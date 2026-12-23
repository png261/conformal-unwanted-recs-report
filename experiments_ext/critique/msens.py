"""Sensitivity of the user-rate score to the shrinkage constant m. Usage: python msens.py M  -> raw_m/userprior-mM_inter_run*_s*.npz"""
import sys, os, multiprocessing as mp
import numpy as np
import engine
M = int(sys.argv[1]); engine.M_USER = M
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../results/critique/raw_m"); os.makedirs(OUT, exist_ok=True)
def job(run_id):
    R = engine.load_run(run_id, "userprior")
    for s in range(5):
        f = f"{OUT}/userprior-m{M}_inter_run{run_id}_s{s}.npz"
        if os.path.exists(f): continue
        seed = run_id if s == 0 else 1000 * s + run_id
        np.savez_compressed(f, **engine.run_split(R, "inter", seed, ["remove", "hybrid"]))
    return run_id
if __name__ == "__main__":
    with mp.get_context("fork").Pool(5) as p:
        for r in p.imap_unordered(job, range(10)): print("done", M, r, flush=True)
