"""Shared native TreeSHAP and retention scoring for validated accounts."""
import numpy as np
import pandas as pd
import xgboost as xgb
from scipy.special import expit

from api.schemas import Prediction
from src.business_analytics import prioritize
from src.feature_engineering import INPUTS

# Frozen Phase 10 development quartile.
VALUE_FLOOR = 89.9875


def score_customers(model, meta, customers, full=False):
    X = pd.DataFrame([c.model_dump() for c in customers], columns=INPUTS)
    X["TotalCharges"] = X.TotalCharges.astype(float)
    matrix = model[:-1].transform(X)
    tree = model["model"]
    p = pd.Series(tree.predict_proba(matrix)[:, 1], dtype=float)
    rows = prioritize(X, p, meta["policy"]["threshold"], VALUE_FLOOR).sort_index()
    # Native exact TreeSHAP includes the baseline as the last column.
    raw = tree.get_booster().predict(xgb.DMatrix(matrix, nthread=1), pred_contribs=True)
    names = [s.split("__", 1)[1].split("_", 1)[0] for s in model[:-1].get_feature_names_out()]
    grouped = pd.DataFrame(raw[:, :-1].astype(float), columns=names).T.groupby(level=0).sum().T
    if not np.allclose(expit(raw[:, -1]+grouped.sum(axis=1)), p, atol=1e-6, rtol=0):
        raise RuntimeError("Explanation mismatch")
    results = []
    for i, row in enumerate(rows.itertuples()):
        effects = grouped.iloc[i].sort_values(key=abs, ascending=False)
        shown = effects if full else effects.head(3)
        results.append(Prediction(
            version=meta["version"], churn_probability=row.probability,
            predicted_churn=row.eligible, risk_category=row.risk,
            expected_monthly_revenue_at_risk=row.expected_monthly_loss,
            recommendations=row.recommendations.split(" | "),
            base_log_odds=raw[i, -1], other_log_odds=effects.iloc[len(shown):].sum(),
            contributions=[dict(feature=k, log_odds=v) for k, v in shown.items()]))
    return results
