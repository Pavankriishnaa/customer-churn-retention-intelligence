"""Compare raw inputs against a development-only baseline."""
import numpy as np
import pandas as pd

from src.eda import NUM
from src.feature_engineering import INPUTS


def frequencies(series, edges):
    if edges is not None:
        # A missing value otherwise changes every integer bin label to a float.
        series = pd.cut(series, [-np.inf, *edges, np.inf], labels=False).astype("Int64")
    return series.astype("string").fillna("<missing>").value_counts(normalize=True).to_dict()


def baseline(train):
    profile = {}
    for name in INPUTS:
        col = train[name]
        edges = (np.unique(col.quantile(np.arange(1, 10)/10)).tolist()
                 if name in NUM else None)
        profile[name] = dict(edges=edges, missing=float(col.isna().mean()),
                             shares=frequencies(col, edges))
    return profile


def compare(profile, batch, config):
    """Total variation is half the absolute difference summed across bins."""
    if batch.empty or set(batch.columns) != set(INPUTS) or not batch.columns.is_unique:
        raise ValueError("Expected a nonempty batch of 19 raw predictors")
    if set(profile) != set(INPUTS):
        raise ValueError("Incomplete drift reference")
    if not (0 < config["drift_tv"] <= 1 and 0 < config["missing_delta"] <= 1
            and type(config["min_batch"]) is int and config["min_batch"] > 0):
        raise ValueError("Invalid drift limits")
    rows = []
    for name, reference in profile.items():
        current = frequencies(batch[name], reference["edges"])
        old = reference["shares"]
        if name in NUM:
            # Support 1.0.0 references created with float bin labels.
            old = {k.removesuffix(".0"): v for k, v in old.items()}
        tv = sum(abs(old.get(k, 0)-current.get(k, 0)) for k in old.keys() | current.keys()) / 2
        delta = float(batch[name].isna().mean()) - reference["missing"]
        status = "review" if tv >= config["drift_tv"] or abs(delta) >= config["missing_delta"] else "ok"
        if len(batch) < config["min_batch"]:
            status = "insufficient"
        rows.append(dict(feature=name, n=len(batch), tv=tv, missing_change=delta, status=status))
    return pd.DataFrame(rows)

