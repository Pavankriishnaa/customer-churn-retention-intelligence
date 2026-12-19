"""Phase 8. Select on development predictions, then evaluate a locked policy."""
import json
import sys

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             precision_recall_curve, roc_auc_score, roc_curve)
from sklearn.model_selection import ParameterGrid, StratifiedKFold, cross_val_predict
from threadpoolctl import threadpool_limits

from src.eda import REPORTS, cohorts
from src.preprocessing import SEED, development, folds
from src.train import OUT, experiment, families, identify, summarize

LOCK = REPORTS / "evaluation_policy.json"
COST = 3


def candidates():
    table = summarize(pd.read_csv(OUT / "training_folds.csv"))
    return table.drop_duplicates("model")[["model", "features", "strategy", "setting"]].to_dict("records")


def build(spec):
    name = spec["model"]
    pipe, grid = experiment(name, *families()[name])
    params = next(p for p in ParameterGrid(grid) if identify(name, p) == spec)
    pipe.set_params(**params)
    if name == "LinearSVM":
        # Wrap the whole pipeline so calibration folds fit their own preprocessing.
        inner = StratifiedKFold(3, shuffle=True, random_state=SEED)
        return CalibratedClassifierCV(pipe, method="sigmoid", cv=inner, n_jobs=1)
    return pipe


def checked_scores(y, p):
    if isinstance(y, pd.Series) and isinstance(p, pd.Series) and not y.index.equals(p.index):
        raise ValueError("Misaligned probabilities")
    labels, scores = np.asarray(y), np.asarray(p, dtype=float)
    if labels.ndim != 1 or scores.shape != labels.shape or set(labels) != {0, 1}:
        raise ValueError("Expected aligned vectors with both binary classes")
    if not (np.isfinite(scores) & (scores >= 0) & (scores <= 1)).all():
        raise ValueError("Invalid probabilities")
    return labels, scores


def counts(y, p, threshold, cost=COST):
    y, p = checked_scores(y, p)
    if not np.isfinite(cost) or cost <= 0 or not 0 <= threshold <= np.nextafter(1., 2.):
        raise ValueError("Invalid cost or threshold")
    tn, fp, fn, tp = map(int, confusion_matrix(y, p >= threshold, labels=[0, 1]).ravel())
    return dict(threshold=float(threshold), tn=tn, fp=fp, fn=fn, tp=tp,
                accuracy=(tn+tp)/len(y), precision=tp/max(1, tp+fp),
                recall=tp/(tp+fn), f1=2*tp/(2*tp+fp+fn), contacts=tp+fp,
                loss=fp+cost*fn)


def metrics(y, p, threshold):
    return dict(**counts(y, p, threshold), roc_auc=roc_auc_score(y, p),
                ap=average_precision_score(y, p), brier=brier_score_loss(y, p))


def thresholds(y, p, cost):
    # Include the endpoints and the no-contact policy even for exact scores of one.
    rows = [counts(y, p, k/100, cost) for k in range(101)]
    if max(p) == 1:
        rows.append(counts(y, p, np.nextafter(1., 2.), cost))
    return pd.DataFrame(rows).sort_values(["loss", "contacts", "threshold"],
                                         ascending=[True, True, False], ignore_index=True)


def curves(y, p):
    y, p = checked_scores(y, p)
    fpr, tpr, _ = roc_curve(y, p)
    precision, recall, _ = precision_recall_curve(y, p)
    frame = pd.DataFrame({"score": p, "outcome": np.asarray(y)})
    bins = frame.groupby(pd.cut(frame.score, np.linspace(0, 1, 11), include_lowest=True),
                         observed=True)
    cal = bins.agg(predicted=("score", "mean"), observed=("outcome", "mean"),
                   accounts=("score", "size")).reset_index(drop=True)
    return {"roc": pd.DataFrame(dict(fpr=fpr, tpr=tpr)),
            "pr": pd.DataFrame(dict(recall=recall, precision=precision)), "calibration": cal}


def write_curves(group, results):
    for kind in ("roc", "pr", "calibration"):
        pd.concat([tables[kind].assign(model=name) for name, tables in results.items()],
                  ignore_index=True).to_csv(OUT / f"{group}_{kind}.csv", index=False)


def validate():
    X, y = development()
    specs = candidates()
    splits = list(folds(X, y))
    rows, plots = [], {}
    for spec in specs:
        name = spec["model"]
        print("Development folds", name, flush=True)
        p = cross_val_predict(build(spec), X, y, cv=splits, method="predict_proba",
                              n_jobs=1)[:, 1].astype(float)
        rows.append(dict(model=name, **metrics(y, p, .5)))
        plots[name] = curves(y, p)
        if spec == specs[0]:
            leader = p
    sweep = thresholds(y, leader, COST)
    policy = dict(spec=specs[0], threshold=float(sweep.threshold.iloc[0]), fn_cost=COST,
                  fp_cost=1, seed=SEED, rule="Phase 7 mean AP then ROC-AUC")
    if LOCK.exists() and json.loads(LOCK.read_text()) != policy:
        raise ValueError("Existing evaluation policy differs. Do not retune on holdout.")
    result = pd.DataFrame(rows)
    result.to_csv(OUT / "validation_models.csv", index=False)
    write_curves("validation", plots)
    sweep.sort_values("threshold").to_csv(OUT / "validation_thresholds.csv", index=False)
    pd.DataFrame([dict(fn_cost=c, **thresholds(y, leader, c).iloc[0].to_dict())
                  for c in [1, 3, 5]]).to_csv(OUT / "validation_costs.csv", index=False)
    if not LOCK.exists():
        with LOCK.open("x") as f:
            json.dump(policy, f, indent=2)
    print(result.round(5).to_string(index=False), policy)


def verify_policy(policy, sweep):
    required = np.arange(101) / 100
    if sweep.threshold.max() == np.nextafter(1., 2.):
        required = np.append(required, np.nextafter(1., 2.))
    if not np.array_equal(sweep.threshold.to_numpy(), required):
        raise ValueError("Incomplete threshold grid")
    if not ((sweep.loss == sweep.fp + COST*sweep.fn) &
            (sweep.contacts == sweep.fp + sweep.tp) &
            (sweep.tp + sweep.fn == 1495) & (sweep.tn + sweep.fp == 4139)).all():
        raise ValueError("Inconsistent validation counts or costs")
    optimal = sweep.sort_values(
        ["loss", "contacts", "threshold"], ascending=[True, True, False]).iloc[0]
    if (policy["spec"] != candidates()[0] or policy["threshold"] != optimal.threshold
            or policy["fn_cost"] != COST or policy["fp_cost"] != 1 or policy["seed"] != SEED):
        raise ValueError("Policy mismatch")


def evaluate_locked():
    policy = json.loads(LOCK.read_text())
    verify_policy(policy, pd.read_csv(OUT / "validation_thresholds.csv", converters={"threshold": float}))
    X, y = development()
    model = build(policy["spec"]).fit(X, y)
    _, held = cohorts()
    if len(held) != 1409 or not X.index.intersection(held.index).empty:
        raise ValueError("Invalid evaluation partition")
    p = model.predict_proba(held[X.columns])[:, 1].astype(float)
    outcome = held.Churn.eq("Yes").astype(int)
    result = pd.DataFrame([dict(policy=label, **metrics(outcome, p, t))
                           for label, t in [("locked", policy["threshold"]), ("reference", .5)]])
    result.to_csv(OUT / "holdout_metrics.csv", index=False)
    write_curves("holdout", {policy["spec"]["model"]: curves(outcome, p)})
    print(result.to_string(index=False))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        if sys.argv[1:] == ["validate"]:
            validate()
        elif sys.argv[1:] == ["holdout"]:
            evaluate_locked()
        else:
            raise SystemExit("Use validate or holdout")

