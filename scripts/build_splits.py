import sys, pandas as pd
from sklearn.model_selection import train_test_split
# Mirrors methods/train_rec.py --build-only-dataset (kuairand, filter_hate=False, base_harm=0.3)
runs = int(sys.argv[1])
d = pd.read_csv("../KuaiRand-Harm/training/single_and_repeated_interactions_is_click.csv.gzip", compression="gzip")
d = d[["user_id","video_id","is_hate","fraction_play_time","is_hate_y","fraction_play_time_y"]]
for r in range(runs):
    tr, te = train_test_split(d, test_size=0.3, stratify=d["is_hate"], random_state=r)
    tr.to_csv(f"./kuairand/training/train_{r}_False_0.3.txt", index=None, sep=' ', header=None)
    te.to_csv(f"./kuairand/training/test_calibration_{r}_False_0.3.txt", index=None, sep=' ', header=None)
    print("run", r, len(tr), len(te), flush=True)
