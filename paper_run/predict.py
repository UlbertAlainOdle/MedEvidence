"""Research inference. Import from the paper_run directory."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from reproduce_best_model0 import RAW_FEATURES

BASE = Path(__file__).resolve().parent
THRESHOLD = 0.57
pipeline = joblib.load(BASE / "inference_pipeline.joblib")
model = joblib.load(BASE / "reproduced_best_model.joblib")
model.set_params(device="cpu")
features = json.loads((BASE / "selected_features.json").read_text())["selected_features"]
if model.get_booster().feature_names != features or list(model.classes_) != [0, 1]:
    raise ValueError("Model and feature specification mismatch")
columns = np.asarray(pipeline["engineer"].get_feature_names_out())[pipeline["var_thresh"].get_support()]

def predict(frame):
    """Return P(Result=1) and the Table 2 classification for each row."""
    x = frame.loc[:, RAW_FEATURES].astype(float)
    transformed = pd.DataFrame(pipeline.transform(x), columns=columns, index=x.index)
    p = model.predict_proba(transformed[features])[:, 1]
    return pd.DataFrame({"probability": p, "prediction": (p >= THRESHOLD).astype(int)}, index=x.index)

if __name__ == "__main__":
    from reproduce_best_model0 import load_data
    from sklearn.metrics import roc_auc_score, average_precision_score, confusion_matrix
    for name, expected in [("test_split.csv", (0.7875,0.8904,[[4,6],[3,13]])),
                           ("External Verification00.csv", (0.8003,0.9182,[[9,4],[9,38]]))]:
        x, y = load_data(BASE.parent / name)
        out = predict(x)
        metrics = (round(roc_auc_score(y,out.probability),4), round(average_precision_score(y,out.probability),4),
                   confusion_matrix(y,out.prediction).tolist())
        print(name, metrics)
        assert metrics == expected
        assert predict(x.iloc[:1]).equals(out.iloc[:1])
