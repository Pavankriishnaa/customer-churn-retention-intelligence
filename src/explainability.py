"""Phase 9 diagnostics on the frozen Phase 8 policy."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from scipy.special import expit
from sklearn.metrics import average_precision_score
from statsmodels.stats.proportion import proportion_confint
from threadpoolctl import threadpool_limits

from src.eda import cohorts, FIG
from src.evaluate import LOCK, OUT, build, candidates, checked_scores, metrics, verify_policy
from src.feature_engineering import ADDONS
from src.preprocessing import development, SEED

BLOCKS = {
    "Billing and tenure": ["tenure", "TotalCharges", "MonthlyCharges"],
    "Internet and add-ons": ["InternetService", *ADDONS],
    "Phone and lines": ["PhoneService", "MultipleLines"],
    **{k: [k] for k in ["Contract", "PaymentMethod", "PaperlessBilling",
                       "gender", "SeniorCitizen", "Partner", "Dependents"]},
}


def check_alignment(X, y):
    if not X.index.is_unique or not X.index.equals(y.index):
        raise ValueError("Expected unique, aligned customer indexes")


def permutation(model, X, y, repeats=10):
    check_alignment(X, y)
    rng = np.random.default_rng(SEED)
    baseline = average_precision_score(y, model.predict_proba(X)[:, 1])
    rows = []
    for name, fields in BLOCKS.items():
        for i in range(repeats):
            shuffled = X.copy()
            order = rng.permutation(len(X))
            for field in fields:
                shuffled[field] = X[field].to_numpy()[order]
            score = average_precision_score(y, model.predict_proba(shuffled)[:, 1])
            rows.append(dict(block=name, repeat=i+1, ap_drop=baseline-score))
    return pd.DataFrame(rows)


def group_metrics(X, y, p, cutoff):
    check_alignment(X, y)
    _, p = checked_scores(y, p)
    rows = []
    for field in ["gender", "SeniorCitizen", "Partner", "Dependents"]:
        for level, idx in X.groupby(field).indices.items():
            target = y.iloc[idx]
            if target.value_counts().reindex([0, 1], fill_value=0).min() < 30:
                continue
            m = metrics(target, p[idx], cutoff)
            row = dict(field=field, level=str(level), n=len(idx), prevalence=target.mean(),
                       contact_rate=m["contacts"]/len(idx), **m)
            for label, num, den in [("tpr", m["tp"], m["tp"]+m["fn"]),
                                    ("fpr", m["fp"], m["fp"]+m["tn"])]:
                row[label] = num/den
                row[label+"_low"], row[label+"_high"] = proportion_confint(num, den, method="wilson")
            rows.append(row)
    return pd.DataFrame(rows)


def names(pipe):
    return [n.split("__", 1)[1] for n in pipe[:-1].get_feature_names_out()]


def tree_explanations(pipe, X):
    matrix = pipe[:-1].transform(X)
    tree = pipe["model"]
    features = names(pipe)
    explainer = shap.TreeExplainer(tree, feature_perturbation="tree_path_dependent",
                                   model_output="raw", feature_names=features)
    values = explainer(matrix)
    margin = values.base_values + values.values.sum(axis=1)
    np.testing.assert_allclose(margin, tree.predict(matrix, output_margin=True), atol=1e-5)
    np.testing.assert_allclose(expit(margin), pipe.predict_proba(X)[:, 1], atol=1e-6)
    # Sum signed contributions within each one-hot family before taking magnitudes.
    grouped = pd.DataFrame(values.values, columns=features).T.groupby(
        lambda n: n.split("_", 1)[0]).sum().T
    gain = tree.get_booster().get_score(importance_type="total_gain")
    detail = pd.DataFrame({"feature": features, "mean_abs_shap": np.abs(values.values).mean(axis=0),
                           "total_gain": [gain.get(f"f{i}", 0) for i in range(len(features))]})
    detail["gain_share"] = detail.total_gain / detail.total_gain.sum()
    return values, grouped, detail


def save_plot(name):
    plt.gcf().savefig(FIG / f"{name}.png", dpi=150, bbox_inches="tight")
    plt.close("all")


def run():
    policy = json.loads(LOCK.read_text())
    verify_policy(policy, pd.read_csv(OUT / "validation_thresholds.csv"))
    train, labels = development()
    _, held = cohorts()
    X = held[train.columns]
    y = held.Churn.eq("Yes").astype(int)
    model = build(policy["spec"]).fit(train, labels)
    p = pd.Series(model.predict_proba(X)[:, 1], index=X.index, dtype=float)
    observed = metrics(y, p, policy["threshold"])
    expected = pd.read_csv(OUT / "holdout_metrics.csv").set_index("policy").loc["locked"]
    np.testing.assert_allclose([observed[k] for k in expected.index], expected, atol=1e-12, rtol=0)
    logistic = build(next(c for c in candidates() if c["model"] == "Logistic")).fit(train, labels)
    beta = logistic["model"].coef_[0]
    coef = pd.DataFrame(dict(feature=names(logistic), beta=beta, odds_multiplier=np.exp(beta)))
    values, grouped, detail = tree_explanations(model, X)
    print("Verified Phase 8 metrics and SHAP reconstruction", values.shape, flush=True)
    importance = grouped.abs().mean().sort_values(ascending=False).rename("mean_abs_shap").rename_axis("feature").reset_index()
    audit = group_metrics(X, y, p, policy["threshold"])
    perm = permutation(model, X, y)
    local = []
    for tag, quantile in [("upper", .95), ("lower", .25)]:
        # Select by score only, without IDs or outcome information.
        i = int(np.argmin(abs(p-np.quantile(p, quantile))))
        local.append(pd.DataFrame(dict(example=tag, feature=grouped.columns,
                                       contribution=grouped.iloc[i].to_numpy(),
                                       base=float(values.base_values[i]), probability=p.iloc[i])))
        shap.plots.waterfall(values[i], max_display=10, show=False)
        save_plot("shap_"+tag)
    np.random.seed(SEED)
    shap.plots.beeswarm(values, max_display=14, show=False)
    save_plot("shap_summary")
    for key, table in dict(global_shap=importance, tree_detail=detail, logistic=coef,
                           permutation=perm, groups=audit, local=pd.concat(local)).items():
        table.to_csv(OUT / f"xai_{key}.csv", index=False)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()

