"""Replay the frozen holdout against local Docker services. No model selection."""
import numpy as np
import pandas as pd
import requests
from sklearn.metrics import (
    accuracy_score, average_precision_score, brier_score_loss, confusion_matrix,
    f1_score, precision_score, recall_score, roc_auc_score,
)

from dashboard.core import snapshot, table
from scripts.smoke import check
from src.feature_engineering import INPUTS


def replay():
    check()
    data = snapshot()
    inputs = data[INPUTS].astype(object).where(data[INPUTS].notna(), None)
    rows = []
    with requests.Session() as client:
        client.trust_env = False
        for start in range(0, len(inputs), 100):
            batch = inputs.iloc[start:start + 100].to_dict("records")
            response = client.post("http://127.0.0.1:8000/predict/batch",
                                   json={"customers": batch}, timeout=60,
                                   allow_redirects=False)
            response.raise_for_status()
            rows.extend(response.json())
    scores = pd.DataFrame(rows)
    if len(rows) != 1409 or len(data) != len(rows):
        raise ValueError("Unexpected holdout size")
    p = scores.churn_probability
    y = data.Churn.eq("Yes")
    flags = p.ge(.23)
    np.testing.assert_allclose(p, data.probability, rtol=0, atol=1e-6)
    np.testing.assert_array_equal(scores.risk_category, data.risk)
    np.testing.assert_array_equal(scores.predicted_churn, data.eligible)
    np.testing.assert_array_equal(flags, scores.predicted_churn)
    tn, fp, fn, tp = confusion_matrix(y, flags).ravel()
    metrics = dict(tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp),
                   accuracy=accuracy_score(y, flags), precision=precision_score(y, flags),
                   recall=recall_score(y, flags), f1=f1_score(y, flags),
                   roc_auc=roc_auc_score(y, p), ap=average_precision_score(y, p),
                   brier=brier_score_loss(y, p))
    locked = table("holdout_metrics").set_index("policy").loc["locked"]
    print(metrics, "max absolute score difference", (p - data.probability).abs().max())
    for name, value in metrics.items():
        np.testing.assert_allclose(value, locked[name], rtol=0, atol=1e-6, err_msg=name)


if __name__ == "__main__":
    replay()
