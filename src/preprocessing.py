"""Unfitted preprocessing factories and development-only fold diagnostics."""
import numpy as np
import pandas as pd
from imblearn.over_sampling import RandomOverSampler
from imblearn.pipeline import Pipeline as SamplingPipeline
from sklearn.compose import ColumnTransformer
from sklearn.feature_selection import VarianceThreshold
from sklearn.impute import SimpleImputer
from sklearn.metrics import mutual_info_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_class_weight

from src.eda import cohorts, REPORTS, NUM, FIELDS
from src.feature_engineering import TelcoFeatures, INPUTS, EXTRA_NUM, EXTRA_CAT

SEED = 42


def development():
    dev, _ = cohorts()
    return dev[INPUTS], dev.Churn.eq("Yes").astype(int)


def build_pipeline(engineered=False, scale=True):
    numbers = NUM + (EXTRA_NUM if engineered else [])
    categories = FIELDS + (EXTRA_CAT if engineered else [])
    numeric = Pipeline([
        ("median", SimpleImputer(strategy="median", keep_empty_features=True)),
        ("scale", StandardScaler() if scale else "passthrough"),
    ])
    columns = ColumnTransformer([
        ("numeric", numeric, numbers),
        ("category", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categories),
    ], remainder="drop")
    return Pipeline([
        ("features", TelcoFeatures(engineered)),
        ("columns", columns),
        ("select", VarianceThreshold(0.0)),
    ])


def sampling_pipeline(engineered=False, scale=True):
    # Optional training-only experiment. Append the estimator in Phase 7.
    return SamplingPipeline([
        *build_pipeline(engineered, scale).steps,
        ("sample", RandomOverSampler(random_state=SEED)),
    ])


def balanced_weights(y):
    values = compute_class_weight("balanced", classes=np.array([0, 1]), y=y)
    return dict(zip([0, 1], values.tolist()))


def folds(X, y):
    if not X.index.is_unique or not X.index.equals(y.index):
        raise ValueError("Expected unique accounts and aligned target rows")
    return StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED).split(X, y)


def audit():
    X, y = development()
    rows, signals = [], []
    for fold, (train, valid) in enumerate(folds(X, y), 1):
        xt, xv, yt = X.iloc[train], X.iloc[valid], y.iloc[train]
        weights = balanced_weights(yt)
        for engineered in [False, True]:
            pipe = build_pipeline(engineered)
            a = pipe.fit_transform(xt, yt)
            b = pipe.transform(xv)
            if not (np.isfinite(a).all() and np.isfinite(b).all() and a.shape[1] == b.shape[1]):
                raise ValueError("Inconsistent fold output")
            if engineered:
                features = pipe.named_steps["features"]
                train_features = features.transform(xt)
                validation = features.transform(xv)
                # These descriptive scores are never fed into the pipeline.
                for field in EXTRA_CAT + ["ServiceCount", "Contract"]:
                    signals.append(dict(fold=fold, field=field,
                                        information_nats=mutual_info_score(y.iloc[valid], validation[field])))
                correlation = train_features.HistoricalMonthly.corr(xt.MonthlyCharges)
                low, high = features.cuts_
                _, sampled = sampling_pipeline(True).fit_resample(xt, yt)
            else:
                baseline = a.shape[1]
        rows.append(dict(fold=fold, train=len(xt), validation=len(xv), train_yes=yt.sum(),
                         valid_yes=y.iloc[valid].sum(), weight_no=weights[0], weight_yes=weights[1],
                         sampled_no=int((sampled == 0).sum()), sampled_yes=int(sampled.sum()),
                         original_width=baseline, engineered_width=a.shape[1],
                         price_low=low, price_high=high, historical_corr=correlation,
                         median_total=xt.TotalCharges.median()))
    return pd.DataFrame(rows), pd.DataFrame(signals)


def run():
    results, signals = audit()
    folder = REPORTS / "metrics"
    folder.mkdir(exist_ok=True)
    results.to_csv(folder / "preprocessing_folds.csv", index=False)
    signals.to_csv(folder / "feature_associations.csv", index=False)
    return results, signals.groupby("field").information_nats.agg(["mean", "min", "max"])


if __name__ == "__main__":
    for table in run():
        print(table.to_string())

