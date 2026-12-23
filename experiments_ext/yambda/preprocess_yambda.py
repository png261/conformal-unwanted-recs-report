"""Port of the authors' preprocessing/preprocess_yambda_data.ipynb (commit 81373d3), run on Yambda-50M.

Usage: preprocess_yambda.py <dir with listens.parquet and dislikes.parquet> <output csv.gzip>
Only the paths and the batch loading differ from the notebook (50M fits in memory).
"""
import sys
import pandas as pd

src, out = sys.argv[1], sys.argv[2]
dislikes = pd.read_parquet(f"{src}/dislikes.parquet", columns=["uid", "item_id", "timestamp", "is_organic"])
n0 = len(dislikes)
dislikes = dislikes[dislikes.is_organic == 1]
uids = dislikes.uid.unique()
print("organic dislikes:", len(dislikes), "of", n0, "| users with a dislike:", len(uids))

listens = pd.read_parquet(f"{src}/listens.parquet",
                          columns=["uid", "item_id", "timestamp", "played_ratio_pct", "track_length_seconds", "is_organic"])
print("listens:", len(listens))
listens = listens[listens.uid.isin(uids) & (listens.is_organic == 1)].drop(columns=["is_organic"])
print("organic listens of those users:", len(listens))

keys = ["uid", "item_id", "timestamp"]
overlap = listens[keys].merge(dislikes[keys], on=keys, how="inner").drop_duplicates()
separate = overlap.merge(listens[keys + ["track_length_seconds", "played_ratio_pct"]], on=keys, how="left")
listens = listens.merge(overlap, on=keys, how="left", indicator=True)
listens = listens[listens["_merge"] == "left_only"].drop(columns=["_merge"])
dislikes = dislikes.merge(overlap, on=keys, how="left", indicator=True)
dislikes = dislikes[dislikes["_merge"] == "left_only"].drop(columns=["_merge"])

cols = keys + ["track_length_seconds", "played_ratio_pct", "is_hate"]
fl = listens[keys + ["track_length_seconds", "played_ratio_pct"]].copy()
fl["is_hate"] = 0
item_len = listens.dropna(subset=["track_length_seconds"]).drop_duplicates("item_id").set_index("item_id")["track_length_seconds"]
fd = dislikes[keys].copy()
fd["track_length_seconds"] = fd["item_id"].map(item_len)
fd["played_ratio_pct"] = 0.0
fd["is_hate"] = 1
n1 = len(fd)
fd = fd.dropna()
print("dislikes kept (item has a listen): %.1f%%" % (100 * len(fd) / n1), "| dislikes with the same timestamp as a listen:", len(separate))
fs = separate[keys + ["track_length_seconds", "played_ratio_pct"]].copy()
fs["is_hate"] = 1

df = pd.concat([fl[cols], fd[cols], fs[cols]], ignore_index=True)
df = df.sort_values(["timestamp", "uid", "item_id"], kind="mergesort").reset_index(drop=True)
df = df.rename(columns={"uid": "user_id", "item_id": "video_id", "track_length_seconds": "duration_s",
                        "played_ratio_pct": "fraction_play_time"})
df["fraction_play_time"] = df["fraction_play_time"].astype(float) / 100

twice = df.groupby(["user_id", "video_id"]).size().reset_index(name="count")
keep = twice[twice["count"] >= 2]["video_id"].unique()
n2 = len(df)
df = df[df["video_id"].isin(keep)].copy()
print("interactions:", n2, "-> on items repeated by at least one user:", len(df))
df["user_id"], _ = pd.factorize(df["user_id"])
df["video_id"], _ = pd.factorize(df["video_id"])
df = df.sort_values(by=["user_id", "video_id", "timestamp"])
rep = df[df.duplicated(subset=["user_id", "video_id"], keep=False)].groupby(["user_id", "video_id"]).nth(1).reset_index()
once = df.drop_duplicates(subset=["user_id", "video_id"], keep="first")
m = pd.merge(once, rep[["user_id", "video_id", "is_hate", "fraction_play_time"]], on=["user_id", "video_id"], how="left")
m = m.rename(columns={"is_hate_x": "is_hate", "fraction_play_time_x": "fraction_play_time"})
print("final rows (first interaction per user-item):", len(m), "| users:", m.user_id.nunique(), "| items:", m.video_id.nunique(),
      "| dislike rate: %.4f%%" % (100 * m.is_hate.mean()), "| pairs with a second interaction:", int(m.is_hate_y.notna().sum()),
      "| disliked at the second: %.4f%%" % (100 * m.is_hate_y.mean()))
m.to_csv(out, index=None, compression="gzip")
