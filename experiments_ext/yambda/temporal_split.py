"""Drop-in replacement for sklearn's train_test_split in a copy of the authors' train_rec.py:
the earliest (1 - test_size) of the interactions, by timestamp, is the training set and the rest is held out.
The split is the same for every run id; runs differ only in the training seed."""
import os
import pandas as pd

_ts = None


def train_test_split(data, test_size=0.3, stratify=None, random_state=None):
    global _ts
    if _ts is None:
        _ts = pd.read_csv(os.environ["YB_CSV"], compression="gzip", usecols=["timestamp"])["timestamp"]
    ts = _ts.loc[data.index]
    cut = ts.quantile(1 - test_size)
    print(f"[temporal split] cut at timestamp {cut:.0f}; train {int((ts <= cut).sum())}, held out {int((ts > cut).sum())}")
    return data[ts <= cut], data[ts > cut]
