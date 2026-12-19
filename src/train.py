"""CPU-only development search. No holdout scoring, threshold selection or deployment."""
import logging

import numpy as np
import pandas as pd
from imblearn.pipeline import Pipeline
from imblearn.over_sampling import RandomOverSampler
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, ParameterGrid
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits
from xgboost import XGBClassifier

from src.preprocessing import SEED, build_pipeline, development, folds
from src.eda import REPORTS

OUT = REPORTS / "metrics"
METRICS = ["average_precision", "roc_auc"]


def families():
    # Two levels per family keep comparisons tractable on a CPU laptop.
    return {
        "Dummy": (DummyClassifier(strategy="prior"), {}),
        "Logistic": (LogisticRegression(max_iter=2000, random_state=SEED), {"C": [0.1, 1.0]}),
        "Tree": (DecisionTreeClassifier(min_samples_leaf=30, random_state=SEED), {"max_depth": [3, 6]}),
        "Forest": (RandomForestClassifier(n_estimators=120, min_samples_leaf=5,
                                         n_jobs=1, random_state=SEED), {"max_depth": [7, None]}),
        "LinearSVM": (LinearSVC(dual=False, max_iter=5000, random_state=SEED), {"C": [0.01, 0.1]}),
        "GradientBoosting": (GradientBoostingClassifier(n_estimators=80, learning_rate=.06,
                             min_samples_leaf=15, random_state=SEED), {"max_depth": [2, 3]}),
        "XGBoost": (XGBClassifier(n_estimators=100, learning_rate=.05, tree_method="hist",
                     n_jobs=1, random_state=SEED, eval_metric="logloss"), {"max_depth": [2, 4]}),
    }


def experiment(name, estimator, tuning):
    scale = name in ("LinearSVM", "Logistic")
    pipe = Pipeline([*build_pipeline(scale=scale).steps, ("sample", "passthrough"),
                     ("model", estimator)])
    grid = []
    # Rebuild column lists together with the feature transformer.
    for extra in ([False] if name == "Dummy" else [False, True]):
        prep = build_pipeline(extra, scale)
        base = {"features": [prep["features"]], "columns": [prep["columns"]],
                **{f"model__{k}": v for k, v in tuning.items()}}
        grid.append(base)
        if name == "Logistic":
            # Controlled comparisons at fixed C. Never weight and resample together.
            fixed = {**base, "model__C": [1.0]}
            grid.extend([{**fixed, "model__class_weight": ["balanced"]},
                         {**fixed, "sample": [RandomOverSampler(random_state=SEED)]},
                         {**fixed, "columns__numeric__median": [
                             SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)]}])
    return pipe, grid


def identify(name, params):
    strategy = ("balanced" if "model__class_weight" in params else
                "oversample" if "sample" in params else
                "indicator" if "columns__numeric__median" in params else "standard")
    setting = next((f"{k[7:]}={v}" for k, v in params.items()
                    if k in ("model__C", "model__max_depth")), "prior")
    return dict(model=name, features="expanded" if params["features"].engineered else "original",
                strategy=strategy, setting=setting)


def search(X, y):
    splits = list(folds(X, y))
    records = []
    with threadpool_limits(limits=1):
        for name, (estimator, tuning) in families().items():
            logging.info("Starting %s", name)
            pipe, grid = experiment(name, estimator, tuning)
            searcher = GridSearchCV(pipe, grid, scoring=METRICS, cv=splits, refit=False,
                                    n_jobs=1, error_score="raise", return_train_score=True)
            results = searcher.fit(X, y).cv_results_
            for j, params in enumerate(results["params"]):
                for i in range(len(splits)):
                    row = identify(name, params)
                    row["fold"] = i+1
                    for metric in METRICS:
                        row[metric] = results[f"split{i}_test_{metric}"][j]
                        row["train_"+metric] = results[f"split{i}_train_{metric}"][j]
                    records.append(row)
            logging.info("Completed %s", name)
    return pd.DataFrame(records)


def summarize(scores):
    keys = ["model", "features", "strategy", "setting"]
    columns = METRICS + ["train_" + metric for metric in METRICS]
    values = scores[columns].to_numpy(dtype=float)
    if not (np.isfinite(values) & (values >= 0) & (values <= 1)).all():
        raise ValueError("Training and validation metrics must be finite and in [0, 1]")
    # Row counts alone cannot detect a missing configuration or a renamed fold.
    expected = set()
    for name, args in families().items():
        _, grid = experiment(name, *args)
        for params in ParameterGrid(grid):
            label = identify(name, params)
            expected.update(tuple(label[k] for k in keys) + (i,) for i in range(1, 6))
    actual = set(scores[keys + ["fold"]].itertuples(index=False, name=None))
    if actual != expected or len(scores) != len(expected):
        raise ValueError("Missing, duplicate or unexpected configuration/fold")
    table = scores.groupby(keys).agg(
        mean_ap=("average_precision", "mean"), sd_ap=("average_precision", "std"),
        mean_auc=("roc_auc", "mean"), train_ap=("train_average_precision", "mean"),
        folds=("fold", "size")).reset_index()
    table["ap_gap"] = table.train_ap - table.mean_ap
    return table.sort_values(["mean_ap", "mean_auc"], ascending=False, ignore_index=True)


def run():
    scores = search(*development())
    table = summarize(scores)
    OUT.mkdir(exist_ok=True, parents=True)
    scores.to_csv(OUT / "training_folds.csv", index=False)
    table.to_csv(OUT / "training_search.csv", index=False)
    return table


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    print(run().to_string(index=False))

