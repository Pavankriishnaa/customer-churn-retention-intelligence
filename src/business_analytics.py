"""One-month retention scenarios for the frozen Phase 8 policy."""
import json

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from src.eda import ROOT, cohorts
from src.evaluate import LOCK, OUT, build, verify_policy
from src.preprocessing import development

SCORES = ROOT / "data/processed/retention_scores.csv"
BANDS = ["Low", "Medium", "High", "Critical"]


def suggestions(account, value_floor):
    ideas = []
    if account.tenure <= 3:
        ideas.append("Check onboarding and first bill")
    if account.Contract == "Month-to-month":
        ideas.append("Compare optional longer terms and cancellation conditions")
    if account.MonthlyCharges >= value_floor:
        ideas.append("Review plan fit and lower-cost alternatives")
    if account.InternetService != "No" and account.TechSupport == "No":
        ideas.append("Offer technical support options")
    return " | ".join(ideas) or "Ask about service issues and preferences"


def prioritize(X, p, cutoff, value_floor):
    """Keep IDs as local keys only. Use full precision until reporting."""
    if X.index.hasnans or not X.index.is_unique or not X.index.equals(p.index):
        raise ValueError("Expected aligned, unique customer keys")
    if not .10 < cutoff < .60 or not np.isfinite(value_floor) or value_floor < 0:
        raise ValueError("Invalid risk cutoff or high-value threshold")
    if not p.between(0, 1).all() or p.isna().any():
        raise ValueError("Invalid churn probabilities")
    charges = X.MonthlyCharges
    if charges.isna().any() or not np.isfinite(charges).all() or (charges < 0).any():
        raise ValueError("Invalid monthly charges")
    result = pd.DataFrame({"probability": p, "monthly_revenue_at_risk": charges})
    result["risk"] = pd.cut(p, [0, .10, cutoff, .60, np.inf], labels=BANDS, right=False)
    result["expected_monthly_loss"] = p * charges
    result["high_value"] = charges >= value_floor
    result["eligible"] = p >= cutoff
    result["recommendations"] = [
        suggestions(row, value_floor) if eligible else "Monitor only"
        for row, eligible in zip(X.itertuples(), result.eligible)
    ]
    # Stable account key breaks exact ties independently of source row order.
    result = result.sort_index().sort_values(
        ["eligible", "expected_monthly_loss"], ascending=False, kind="stable")
    result["priority"] = result.eligible.cumsum().where(result.eligible).astype("Int64")
    return result


def simulate(scores, capacity=100):
    """Uniform relative reduction among would-be churners, cost per attempted contact."""
    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 0:
        raise ValueError("Invalid contact capacity")
    eligible = scores.loc[scores.eligible]
    ranks = eligible.priority.sort_values()
    if (not scores.index.is_unique or ranks.isna().any()
            or not np.array_equal(ranks, np.arange(1, len(eligible)+1))):
        raise ValueError("Expected unique accounts and consecutive eligible priorities")
    selected = eligible.nsmallest(capacity, "priority")
    exposure = selected.expected_monthly_loss.sum()
    rows = []
    for cost in (2, 5, 10):
        spend = cost * len(selected)
        for effect in (0, .05, .10, .20):
            saved = exposure * effect
            rows.append(dict(contacts=len(selected), cost_per_contact=cost,
                             relative_reduction=effect, expected_loss=exposure,
                             expected_saves=selected.probability.sum() * effect,
                             protected_revenue=saved, spend=spend,
                             net_revenue=saved-spend,
                             break_even_reduction=spend/exposure if exposure else np.nan))
    return pd.DataFrame(rows)


def run():
    policy = json.loads(LOCK.read_text())
    sweep = pd.read_csv(OUT / "validation_thresholds.csv")
    verify_policy(policy, sweep)
    train, labels = development()
    _, held = cohorts()
    X = held[train.columns]
    if not train.index.intersection(X.index).empty:
        raise ValueError("Overlapping cohorts")
    model = build(policy["spec"]).fit(train, labels)
    p = pd.Series(model.predict_proba(X)[:, 1], index=X.index, dtype=float)
    floor = train.MonthlyCharges.quantile(.75)
    scores = prioritize(X, p, policy["threshold"], floor)
    summary = scores.groupby("risk", observed=False).agg(
        accounts=("probability", "size"), mean_score=("probability", "mean"),
        high_value=("high_value", "sum"), eligible=("eligible", "sum"),
        monthly_exposure=("monthly_revenue_at_risk", "sum"),
        expected_monthly_loss=("expected_monthly_loss", "sum"))
    scenarios = simulate(scores)
    scores.to_csv(SCORES)
    summary.to_csv(OUT / "retention_bands.csv")
    scenarios.to_csv(OUT / "retention_scenarios.csv", index=False)
    print("Development 75th percentile", floor)
    print(summary.to_string())
    print(scenarios.query("cost_per_contact == 5").to_string(index=False))
    print(scores.groupby("eligible").sum(numeric_only=True).to_string())


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()

