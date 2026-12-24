"""Read-only aggregate checks. Run from any working directory."""
from pathlib import Path
from collections import Counter
import pandas as pd

root = Path(__file__).resolve().parents[2]
base = pd.read_csv(root / 'processed_with_features_LEFT_JOIN_all_rows.csv')
ext = pd.read_csv(root / 'External Verification00.csv')
parts = [pd.read_csv(root / f'{s}_split.csv', index_col=0) for s in ('train','test')]
joined = pd.concat(parts,verify_integrity=True)[base.columns]
def rows(df):
    return Counter(df.round(8).itertuples(index=False,name=None))
print('Matched rows, order independent, 8 decimals:',sum((rows(base)&rows(joined)).values()))
assert rows(base) == rows(joined)
print('External Age >59:',int((ext.Age>59).sum()))
for label,df in [('internal',base),('external',ext)]:
    print(label,len(df),'Perianal=1:',int((df.Perianal==1).sum()))
    print(df[base.columns].mean().round(4).to_dict())
