import sys, pandas as pd
mine = pd.read_csv(sys.argv[1]); ref = pd.read_csv(sys.argv[2])
print("cols:", list(mine.columns))
print("ref runs:", sorted(ref.iloc[:,0].unique()))
r0 = ref[ref.iloc[:,0]==0].reset_index(drop=True)
print("rows mine/ref-run0:", len(mine), len(r0))
num = mine.select_dtypes("number").columns
diff = (mine[num].reset_index(drop=True) - r0[num]).abs().max()
print("max abs diff per column:"); print(diff.to_string())
pd.set_option("display.width",250); print(mine.head(30).to_string())
