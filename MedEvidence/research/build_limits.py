"""Build aggregate marginal limits from the development partition only."""
import csv, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with (root/'docs/fields.csv').open(encoding='utf-8-sig') as f:
    keys=[r['id'] for r in csv.DictReader(f) if 'IFX' in r['modules'] and r['id'].endswith('0')]
with (root.parent/'train_split.csv').open(encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
assert len(rows)==106 and len(keys)==13
limits={}
for k in keys:
    values=[float(row[k]) for row in rows]
    limits[k]=[min(values),max(values)]
(root/'models/development_limits.json').write_text(json.dumps(limits,indent=2),encoding='utf8')
