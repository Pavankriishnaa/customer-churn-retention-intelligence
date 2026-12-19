"""Exploratory inference on the fixed development cohort only."""
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint
from statsmodels.stats.weightstats import CompareMeans, DescrStatsW

from src.eda import cohorts, NUM, REPORTS


def describe(d):
    rows = []
    for col in NUM:
        x = d[col].dropna()
        rows.append(dict(field=col, n=len(x), missing=d[col].isna().sum(),
                         mean=x.mean(), median=x.median(), modes=", ".join(map(str, x.mode())),
                         mode_count=x.value_counts().max(), variance=x.var(), sd=x.std(),
                         skew=x.skew(), excess_kurtosis=x.kurt(),
                         **{f"p{p}": x.quantile(p/100) for p in [5, 25, 75, 95]}))
    return pd.DataFrame(rows).set_index("field")


def analyze(d):
    if not d.index.is_unique or d.Churn.isna().any() or set(d.Churn) != {"Yes", "No"}:
        raise ValueError("Expected unique accounts with complete binary labels")
    # All seven tests use the full cohort. Missing totals affect description only.
    if d[["Contract", "gender"]].isna().any().any() or not np.isfinite(
        d[["tenure", "MonthlyCharges"]].to_numpy(dtype=float, na_value=np.nan)
    ).all():
        raise ValueError("Incomplete or nonfinite test inputs")
    if d.Contract.nunique() != 3 or d.gender.nunique() != 2:
        raise ValueError("Expected three contract groups and two recorded gender groups")
    left = d.Churn.eq("Yes")
    rows = []

    def record(name, result, metric, effect, detail=""):
        rows.append(dict(test=name, statistic=result.statistic, p=result.pvalue,
                         metric=metric, effect=effect, diagnostic=detail))

    for field in ["Contract", "gender"]:
        counts = pd.crosstab(d[field], d.Churn)
        res = stats.chi2_contingency(counts, correction=False)
        minimum = res.expected_freq.min()
        if minimum < 5:
            raise ValueError("Sparse expected counts require a different approach")
        record(field, res, "Cramer's V", np.sqrt(res.statistic / len(d)),
               f"df={res.dof}, minimum expected={minimum:.2f}")

    x, y = d.loc[left, "MonthlyCharges"], d.loc[~left, "MonthlyCharges"]
    welch = stats.ttest_ind(x, y, equal_var=False)
    ci = CompareMeans(DescrStatsW(x), DescrStatsW(y)).tconfint_diff(usevar="unequal")
    record("Monthly charge", welch, "mean difference", x.mean()-y.mean(),
           f"df={welch.df:.2f}, sample SDs {x.std():.2f} and {y.std():.2f}")

    a, b = d.loc[left, "tenure"], d.loc[~left, "tenure"]
    mw = stats.mannwhitneyu(a, b, method="asymptotic", alternative="two-sided")
    record("Tenure", mw, "rank-biserial", 2*mw.statistic/(len(a)*len(b))-1,
           f"{d.tenure.nunique()} distinct months, tie correction")
    samples = [g.MonthlyCharges for _, g in d.groupby("Contract")]
    kw = stats.kruskal(*samples)
    record("Plans", kw, "rank eta squared (H)", (kw.statistic-len(samples)+1)/(len(d)-len(samples)),
           f"df={len(samples)-1}, smallest group={min(map(len, samples))}")

    for name, func, symbol in [("Pearson", stats.pearsonr, "r"), ("Spearman", stats.spearmanr, "rho")]:
        res = func(d.tenure, d.MonthlyCharges)
        record(name, res, symbol, res.statistic, f"n={len(d)}")
    tests = pd.DataFrame(rows).set_index("test")
    if not np.isfinite(tests[["statistic", "p", "effect"]].to_numpy()).all():
        raise ValueError("Undefined test result. Check for constant inputs.")
    tests["holm_p"] = multipletests(tests.p, method="holm")[1]
    tests["reject_05"] = tests.holm_p < .05
    intervals = pd.DataFrame([
        ["Churn share", left.mean(), *proportion_confint(left.sum(), len(d), method="wilson")],
        ["Charge difference", x.mean()-y.mean(), *ci]
    ], columns=["quantity", "estimate", "low", "high"]).set_index("quantity")
    return tests, intervals

# Each entry gives the hypotheses, assumptions, interpretation and decision separately.
NOTES = {
    "Contract": ("Chi-square · contract and churn", "Contract and churn are independent",
                 "At least one contract has a different churn share",
                 "Two categorical variables and ample expected cell counts support a Pearson chi-square test.",
                 "Month-to-month accounts had 42.87% churn versus 11.07% and 2.95% on annual and two-year contracts. V measures association without direction.",
                 "Investigate onboarding and commitment preferences before piloting contract offers."),
    "gender": ("Chi-square · recorded gender and churn", "Recorded gender and churn are independent",
               "Churn shares differ across the recorded categories",
               "Both variables are categorical. Expected counts comfortably exceed five.",
               "Observed rates of 26.27% and 26.80% give little evidence of a difference. This does not establish equivalence or fairness.",
               "Audit future model errors by group instead of using gender as an outreach rule."),
    "Monthly charge": ("Welch t-test · monthly charges by churn", "Mean charges are equal",
                       "Mean charges differ",
                       "Large independent groups support approximate normality of the sample means. Welch allows unequal variances.",
                       "Mean monthly charges were 73.96 for churned and 61.46 for retained accounts. The difference is in billing units.",
                       "Compare similar service bundles before testing price changes."),
    "Tenure": ("Mann–Whitney U · tenure by churn", "Tenure distributions are equal",
               "Tenure distributions differ in rank tendency",
               "Months are ordered and tied. A two-sided large-sample rank test avoids assuming normality. Different shapes preclude a median-only interpretation.",
               "Churned accounts tend to have lower tenure ranks. Medians were 10 and 38 months. The signed effect compares churned against retained.",
               "Test early support and consider survival selection when interpreting tenure."),
    "Plans": ("Kruskal–Wallis H · monthly charges by contract", "All three charge distributions are equal",
              "At least one group differs in ranks",
              "Three independent groups and ordered charges allow a tie-corrected rank comparison. Shapes may differ, so this is not a median test.",
              "The rank effect is tiny. The omnibus test alone cannot identify which pair differs.",
              "Avoid broad repricing based solely on this comparison."),
    "Pearson": ("Pearson · tenure and monthly charges", "Population linear correlation equals zero",
                "Linear correlation differs from zero",
                "Paired numeric values measure a linear trend. The exact reference test assumes independent bivariate normal pairs. Bounded, discrete tenure makes its p-value approximate.",
                "Longer tenure accompanies somewhat higher monthly charges. The coefficient is the effect size.",
                "Check plan mix before drawing pricing conclusions."),
    "Spearman": ("Spearman · tenure and monthly charges", "Population rank correlation equals zero",
                 "Rank correlation differs from zero",
                 "Ranks capture monotonic relationships. Independent pairs, average ranks for ties and a large sample support approximate inference.",
                 "The positive rank association is modest and agrees in direction with Pearson. Both tests use the same accounts.",
                 "Investigate service mix across tenure bands without assuming time causes price increases.")
}


def run():
    d, _ = cohorts()
    desc = describe(d)
    tests, intervals = analyze(d)
    freq = pd.concat([d[k].dropna().value_counts().sort_index().rename("count")
                      .rename_axis("value").reset_index().assign(field=k) for k in NUM + ["Churn"]],
                     ignore_index=True)
    freq["probability"] = freq["count"] / freq.groupby("field")["count"].transform("sum")
    for name, table in {"descriptive": desc, "tests": tests, "intervals": intervals,
                        "distributions": freq}.items():
        table.to_csv(REPORTS / "metrics" / f"stats_{name}.csv", index=name != "distributions")
    lines = ["# Statistical analysis of customer churn", "",
             "Use contract and tenure to formulate retention experiments. The strongest observable gaps "
             "do not establish which offers would work. All estimates use the fixed development cohort "
             "of 5,634 accounts (1,495 churned, 4,139 retained). Nine unknown totals are omitted only "
             "from cumulative-charge summaries. The evaluation cohort remains reserved.", "",
             "## Distribution and spread", "",
             "Field | Mean | Median | Modes | Variance | SD | P5 | Q1 | Q3 | P95 | Skew | Excess kurtosis",
             "---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:"]
    for k, r in desc.iterrows():
        lines.append(f"{k} | {r['mean']:.2f} | {r['median']:.2f} | {r.modes} | "
                     + " | ".join(f"{r[v]:.3f}" for v in ["variance","sd","p5","p25","p75","p95","skew","excess_kurtosis"]))
    lines += ["", "Churn is binary, modeled descriptively as a Bernoulli outcome. The empirical distribution "
              "assigns each observed value its relative frequency. Tenure is a discrete count of months. "
              "Charges are measured amounts with repeated price points. No normal distribution is imposed.",
              "", "The mean averages values, the median is P50 and modes are the most frequent recorded values. "
              "Each tied total-charge mode occurs only seven times. Q1 and Q3 enclose the middle half. "
              "Sample variance uses n minus one and squared units. Standard deviation restores the original units. "
              "Positive skew in cumulative charges indicates a longer right tail. Excess kurtosis compares "
              "standardized fourth moments against the normal reference of zero.", "",
              "## Uncertainty and scope", "",
              "Treat accounts as independent observations from a hypothetical comparable population. "
              "Unique keys cannot rule out household clustering. Representativeness and time ordering are unknown. "
              "Since the split fixes class counts, the churn interval is an illustrative binomial benchmark, "
              "not uncertainty about this known snapshot. These nominal 95% intervals describe procedures "
              "that would cover their targets about 95% of the time under repeated sampling assumptions.", ""]
    a, b = intervals.iloc[0], intervals.iloc[1]
    lines += [f"- Wilson churn share {a.estimate:.2%} ({a.low:.2%} to {a.high:.2%}).",
              f"- Welch mean monthly charge difference, churned minus retained, {b.estimate:.2f} ({b.low:.2f} to {b.high:.2f}).",
              "", "## Seven exploratory comparisons", "",
              "A p-value measures how often a statistic at least this extreme would arise under the null "
              "and test assumptions. Holm adjustment controls family-wise error across these seven tests "
              "at 5% under valid p-values. It cannot undo question selection after EDA. Intervals are pointwise. "
              "Welch, U and both correlations use two-sided alternatives. Chi-square and H use upper tails. "
              "For Pearson and Spearman, the reported reference p-values approximate a null of independent "
              "variables. Zero correlation alone need not imply independence. No adjustment for household "
              "clustering or complex survey design is possible from these fields. "
              "Treat these findings as exploratory, especially for the stratified sample.", ""]
    for k, row in tests.iterrows():
        title, null, alt, why, meaning, action = NOTES[k]
        decision = "Reject" if row.reject_05 else "Do not reject"
        lines.extend([f"### {title}", "", f"- **H0** · {null}.", f"- **H1** · {alt}.",
                      f"- **Choice and assumptions** · {why} {row.diagnostic}.",
                      f"- **Result** · Statistic {row.statistic:.9g}, raw p {row.p:.5g}, Holm p {row.holm_p:.5g}, "
                      f"{row.metric} {row.effect:.6g}. {decision} H0 at 5%.",
                      f"- **Meaning** · {meaning}", f"- **Business implication** · {action}", ""])
    (REPORTS / "statistical_analysis.md").write_text("\n".join(lines), encoding="utf-8")
    return desc, tests, intervals


if __name__ == "__main__":
    print(run()[1].to_string())


