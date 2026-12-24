"""Offline research checks. Emits aggregate counts only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
import pandas as pd
import numpy as np
for file in ['test_split.csv','External Verification00.csv']:
    frame=pd.read_csv(app.BASE.parent/file)
    expected=app.p.predict(frame)
    x=frame[app.p.RAW_FEATURES].astype(float)
    z=pd.DataFrame(app.p.pipeline.transform(x),columns=app.p.columns)[app.p.features]
    s=app.groups.predict_proba(z)[:,1]
    got=[app.infer(row) for row in x.to_dict('records')]
    np.testing.assert_allclose([r['prob'] for r in got],expected.probability,atol=1e-7,rtol=0)
    np.testing.assert_array_equal([r['positive'] for r in got],expected.prediction)
    np.testing.assert_allclose([r['strat'] for r in got],s,atol=1e-7,rtol=0)
    np.testing.assert_array_equal([r['high'] for r in got],s>=app.cut)
    print(file,len(got),'matched; high',sum(s>=app.cut))
