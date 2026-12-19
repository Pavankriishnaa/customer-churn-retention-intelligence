"""Phase 3. Keep the final evaluation cohort out of exploratory comparisons."""
import hashlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/telco_clean.csv"
REPORTS = ROOT / "reports"
FIG = REPORTS / "figures"
FIELDS = ["Contract", "PaymentMethod", "InternetService", "TechSupport", "OnlineSecurity",
          "SeniorCitizen", "gender", "Partner", "Dependents", "PhoneService", "MultipleLines",
          "OnlineBackup", "DeviceProtection", "StreamingTV", "StreamingMovies", "PaperlessBilling"]
NUM = ["tenure", "MonthlyCharges", "TotalCharges"]


def cohorts():
    """Stable stratification independent of row order. Reuse these IDs in Phase 6."""
    expected = "489d91f67094e9da6d4333eec170fd7ae1f65b74e8942c6ab0c7527fbea4362e"
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != expected:
        raise ValueError("Review changed Phase 2 snapshot before splitting")
    return split_accounts(pd.read_csv(SOURCE))


def split_accounts(frame):
    """Apply the frozen split to a verified, cleaned snapshot."""
    data = frame.set_index("customerID")
    if not data.index.is_unique:
        raise ValueError("Repeated account key")
    keys = data.index.to_series().map(lambda key: hashlib.sha256(f"42:{key}".encode()).hexdigest())
    ranks = keys.groupby(data.Churn).rank()
    reserve = ranks <= data.groupby("Churn").Churn.transform("size").mul(.2).round()
    return data.loc[~reserve].copy(), data.loc[reserve].copy()


def tables(data):
    churn = data.Churn.eq("Yes")
    parts = []
    for field in FIELDS:
        part = churn.groupby(data[field]).agg(["size", "sum"]).reset_index()
        part.columns = ["level", "n", "left"]
        part["field"] = field
        parts.append(part)
    groups = pd.concat(parts, ignore_index=True)
    groups["pct"] = groups.left / groups.n * 100
    bands = pd.cut(data.tenure, [-1, 12, 24, 48, 72],
                   labels=["0–12", "13–24", "25–48", "49–72"])
    cells = churn.groupby([bands, data.Contract], observed=True).agg(["size", "sum"])
    cells["pct"] = cells["sum"] / cells["size"] * 100
    return groups, cells

def run():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns
    import plotly.express as px

    data, _ = cohorts()
    groups, cells = tables(data)
    sns.set_theme(style="whitegrid", context="notebook")
    teal, rust = "#087E83", "#C44828"
    FIG.mkdir(exist_ok=True)
    metrics = REPORTS / "metrics"
    metrics.mkdir(exist_ok=True)
    summary = data.groupby("Churn")[NUM].describe()
    corr = data[NUM].corr()
    for name, frame in {"segments": groups, "contract_tenure": cells,
                        "numeric_by_churn": summary, "correlations": corr,
                        "numeric": data[NUM].describe()}.items():
        frame.to_csv(metrics / f"eda_{name}.csv", index=name != "segments")

    yes = data.Churn.eq("Yes")
    notes = ["# Where is churn concentrated?", "",
             "The full Phase 2 snapshot contains 1,869 churn labels among 7,043 accounts (26.54%). "
             "The charts below use 5,634 development accounts only. We reserved 1,409 accounts "
             "by ranking salted ID hashes within each label and rounding 20% per class. "
             "Reuse src.eda.cohorts() for future evaluation. This is a random-style split, not a time test.",
             "", "Rates divide churn labels by accounts within each group. These are historical "
             "associations. The snapshot cannot identify the effect of an intervention. "
             "Charges are in dataset units. Nine unknown totals are omitted only from calculations "
             "requiring them. Supporting tables are in reports/metrics/eda_*.csv.", ""]

    def save(fig, slug, question, why, result, meaning, action):
        fig.suptitle(question, fontsize=16, weight="bold", color="#153752")
        fig.tight_layout(pad=1.5)
        fig.savefig(FIG / f"{slug}.png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        notes.extend([f"## {question}", "", f"![{question}](figures/{slug}.png)", "",
                      f"**Chart choice** · {why}", "", f"**Observed** · {result}", "",
                      f"**Interpretation** · {meaning}", "", f"**Possible action** · {action}", ""])

    fig, ax = plt.subplots(figsize=(8, 3.3))
    sns.countplot(data=data, y="Churn", order=["No", "Yes"], hue="Churn",
                  palette={"No": teal, "Yes": rust}, legend=False, ax=ax)
    ax.set(xlabel="Accounts", ylabel="", xlim=(0, 5300), yticks=[0, 1],
           yticklabels=["Retained", "Churned"])
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.0f", padding=5)
    save(fig, "01_counts", "How common is recorded churn?", "Counts show the size of both classes.",
         f"{yes.sum():,} of {len(data):,} accounts churned ({yes.mean():.2%}).",
         "Most accounts remained, so a majority prediction can hide missed departures.",
         "Track how many churners outreach reaches alongside the volume contacted.")

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    labels = ["Tenure (months)", "Monthly charge", "Total charges"]
    for ax, col, label in zip(axes, NUM, labels):
        sns.histplot(data[col].dropna(), bins=18, color=teal, ax=ax)
        ax.axvline(data[col].median(), color=rust, linestyle="--")
        ax.set(xlabel=label, ylabel="Accounts")
    save(fig, "02_distributions", "How are tenure and charges distributed?",
         "Histograms show concentration and tails. Dashed lines mark medians.",
         "Medians are 29 months, 70.25 monthly and 1,414.20 cumulative. Mean cumulative charges reach 2,308.76.",
         "A long upper tail pulls average cumulative billing above the typical account.",
         "Show median and mean together when summarizing account value.")

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, col, label in zip(axes, NUM, labels):
        sns.boxplot(data=data, x="Churn", y=col, order=["No", "Yes"], hue="Churn",
                    palette={"No": teal, "Yes": rust}, legend=False, ax=ax)
        ax.set(xlabel="Churn", ylabel=label)
    save(fig, "03_boxes", "How do departures differ from retained accounts?",
         "Boxes compare medians and the middle half of each group. Dots use within-group fences, so they can appear even when the pooled Phase 2 screen flagged none.",
         "Churned versus retained medians were 10 vs 38 months, 79.35 vs 64.50 monthly and 703.55 vs 1,718.65 cumulative.",
         "Higher monthly bills can coexist with lower accumulated charges when tenure is shorter.",
         "Test early billing guidance and evaluate take-up within comparable plans.")

    def rates(fields, slug, question, result, meaning, action):
        fig, axes = plt.subplots(len(fields), 1, figsize=(10, 1.9 * len(fields) + 1))
        for ax, field in zip(axes, fields):
            sub = groups[groups.field == field].sort_values("pct")
            names = sub.level.astype(str).replace({"0": "Non-senior", "1": "Senior"})
            bars = ax.barh(names, sub.pct, color=teal, height=.62)
            ax.bar_label(bars, labels=[f"{r.pct:.1f}%  (n={r.n:,})" for r in sub.itertuples()],
                         padding=5, bbox=dict(facecolor="white", edgecolor="none", pad=1))
            ax.axvline(yes.mean()*100, ls="--", color=rust)
            ax.set(title=field, xlim=(0, 65), xlabel="")
        axes[-1].set_xlabel("Churn (%)")
        save(fig, slug, question, "Bars compare within-group percentages. Labels give group sizes. "
             "The dashed line marks overall development churn.", result, meaning, action)

    rates(FIELDS[:2], "04_billing", "Which contracts and payments have higher churn?",
          "Month-to-month 42.87%, one year 11.07%, two years 2.95%. Electronic check leads payment methods at 45.63%.",
          "Billing preferences and commitment may reflect different customer mixes.",
          "Interview electronic-check users about payment friction before changing payment options.")
    rates(FIELDS[2:5], "05_services", "How does churn vary with internet and support?",
          "Fiber 41.55% vs DSL 19.40%. Without vs with support 41.68% vs 15.13%. Without vs with security 41.92% vs 14.48%.",
          "Add-on eligibility matters. Accounts without internet form a separate group. Plan and tenure may explain gaps.",
          "Pilot optional support onboarding among eligible users and compare against a control group.")
    rates(FIELDS[5:9], "06_people", "Which demographic differences warrant a fairness review?",
          "Senior 41.28% vs non-senior 23.71%. Female 26.27% vs male 26.80%. "
          "Accounts with partners or dependents show lower rates than their respective counterparts.",
          "Group differences do not explain an individual's decision. Household composition can overlap with tenure.",
          "Review accessibility and later audit model errors by group. Avoid demographic exclusion.")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    corr.columns = corr.index = labels
    sns.heatmap(corr, annot=True, fmt=".2f", vmin=-1, vmax=1, cmap="vlag", ax=ax)
    ax.tick_params(axis="y", rotation=0)
    save(fig, "07_correlation", "Which billing measures move together?",
         "Pearson correlations summarize linear association using available pairs.",
         "Total charges correlate 0.83 with tenure and 0.66 with monthly charges. Tenure and monthly charges correlate 0.26.",
         "Cumulative bills reflect both duration and price. Pairs with totals use 5,625 accounts.",
         "Check redundancy during later model validation before deciding whether to keep each predictor.")

    grid = cells.pct.unstack()
    counts = cells["size"].unstack()
    annotations = grid.map(lambda x: f"{x:.1f}%") + "\nn=" + counts.astype(str)
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.heatmap(grid, annot=annotations, fmt="", cmap="YlGnBu", vmin=0, vmax=55,
                cbar_kws={"label": "Churn (%)"}, ax=ax)
    ax.set(xlabel="Contract", ylabel="Tenure (months)")
    ax.tick_params(axis="y", rotation=0)
    save(fig, "08_joint", "Does the contract gap persist across tenure bands?",
         "A two-way heatmap compares contracts at similar tenure. Each cell includes its denominator.",
         "Month-to-month churn is highest in all four bands. It ranges from 817/1,578 (51.77%) at 0–12 months "
         "to 69/273 (25.27%) at 49–72 months.",
         "The groups contain different people. Survival and selection can affect the pattern. Zero of 57 early two-year accounts does not establish zero risk.",
         "Pilot first-year onboarding for month-to-month accounts and measure incremental retention.")

    display_groups = groups.assign(category=groups.level.astype(str).replace(
        {"0": "Non-senior", "1": "Senior"}))
    interactive = px.bar(display_groups, x="pct", y="category", animation_frame="field",
                         orientation="h", range_x=[0, 55], hover_data=["left", "n"],
                         labels={"pct": "Churn (%)", "category": "Category", "field": "Group", "left": "Churned", "n": "Accounts"},
                         title="Explore churn by group · choose a field below", color_discrete_sequence=[teal])
    interactive.layout.sliders = []
    interactive.layout.updatemenus = [dict(x=0, xanchor="left", y=1.2, buttons=[
        dict(label=f, method="animate", args=[[f], {"mode": "immediate", "transition": {"duration": 0},
                                                   "frame": {"duration": 0, "redraw": True}}])
        for f in FIELDS])]
    interactive.update_layout(height=540, margin=dict(t=140), yaxis_type="category",
                              yaxis_title=None, xaxis_hoverformat=".2f")
    interactive.write_html(FIG / "segments.html", auto_play=False, include_plotlyjs=True)
    notes.extend(["## How do the remaining categories compare?", "",
                  "[Open the offline interactive chart](figures/segments.html)", "",
                  "**Chart choice** · The Plotly selector compares rates on one scale across all 16 categorical fields. Hover for counts.", "",
                  "**Observed** · " + " ".join(f"{r.level} paperless billing {r.pct:.2f}%." for r in groups[groups.field == "PaperlessBilling"].itertuples()), "",
                  "**Interpretation** · Payment and delivery preferences may overlap.", "",
                  "**Possible action** · Ask customers about bill clarity before testing reminder changes."])
    (REPORTS / "eda.md").write_text("\n".join(notes), encoding="utf-8")


if __name__ == "__main__":
    run()


