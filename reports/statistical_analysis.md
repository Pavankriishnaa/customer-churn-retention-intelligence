# Statistical analysis of customer churn

Use contract and tenure to formulate retention experiments. The strongest observable gaps do not establish which offers would work. All estimates use the fixed development cohort of 5,634 accounts (1,495 churned, 4,139 retained). Nine unknown totals are omitted only from cumulative-charge summaries. The evaluation cohort remains reserved.

## Distribution and spread

Field | Mean | Median | Modes | Variance | SD | P5 | Q1 | Q3 | P95 | Skew | Excess kurtosis
---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:
tenure | 32.56 | 29.00 | 1 | 606.472 | 24.627 | 1.000 | 9.000 | 56.000 | 72.000 | 0.229 | -1.396
MonthlyCharges | 64.78 | 70.25 | 20.05 | 910.355 | 30.172 | 19.700 | 35.312 | 89.987 | 107.550 | -0.210 | -1.263
TotalCharges | 2308.76 | 1414.20 | 20.05, 20.2, 45.3 | 5238537.408 | 2288.785 | 49.760 | 401.500 | 3848.800 | 6998.120 | 0.948 | -0.270

Churn is binary, modeled descriptively as a Bernoulli outcome. The empirical distribution assigns each observed value its relative frequency. Tenure is a discrete count of months. Charges are measured amounts with repeated price points. No normal distribution is imposed.

The mean averages values, the median is P50 and modes are the most frequent recorded values. Each tied total-charge mode occurs only seven times. Q1 and Q3 enclose the middle half. Sample variance uses n minus one and squared units. Standard deviation restores the original units. Positive skew in cumulative charges indicates a longer right tail. Excess kurtosis compares standardized fourth moments against the normal reference of zero.

## Uncertainty and scope

Treat accounts as independent observations from a hypothetical comparable population. Unique keys cannot rule out household clustering. Representativeness and time ordering are unknown. Since the split fixes class counts, the churn interval is an illustrative binomial benchmark, not uncertainty about this known snapshot. These nominal 95% intervals describe procedures that would cover their targets about 95% of the time under repeated sampling assumptions.

- Wilson churn share 26.54% (25.40% to 27.70%).
- Welch mean monthly charge difference, churned minus retained, 12.50 (10.92 to 14.08).

## Seven exploratory comparisons

A p-value measures how often a statistic at least this extreme would arise under the null and test assumptions. Holm adjustment controls family-wise error across these seven tests at 5% under valid p-values. It cannot undo question selection after EDA. Intervals are pointwise. Welch, U and both correlations use two-sided alternatives. Chi-square and H use upper tails. For Pearson and Spearman, the reported reference p-values approximate a null of independent variables. Zero correlation alone need not imply independence. No adjustment for household clustering or complex survey design is possible from these fields. Treat these findings as exploratory, especially for the stratified sample.

### Chi-square · contract and churn

- **H0** · Contract and churn are independent.
- **H1** · At least one contract has a different churn share.
- **Choice and assumptions** · Two categorical variables and ample expected cell counts support a Pearson chi-square test. df=2, minimum expected=316.30.
- **Result** · Statistic 955.561839, raw p 3.1797e-208, Holm p 2.2258e-207, Cramer's V 0.411833. Reject H0 at 5%.
- **Meaning** · Month-to-month accounts had 42.87% churn versus 11.07% and 2.95% on annual and two-year contracts. V measures association without direction.
- **Business implication** · Investigate onboarding and commitment preferences before piloting contract offers.

### Chi-square · recorded gender and churn

- **H0** · Recorded gender and churn are independent.
- **H1** · Churn shares differ across the recorded categories.
- **Choice and assumptions** · Both variables are categorical. Expected counts comfortably exceed five. df=1, minimum expected=744.58.
- **Result** · Statistic 0.20932108, raw p 0.6473, Holm p 0.6473, Cramer's V 0.00609534. Do not reject H0 at 5%.
- **Meaning** · Observed rates of 26.27% and 26.80% give little evidence of a difference. This does not establish equivalence or fairness.
- **Business implication** · Audit future model errors by group instead of using gender as an outreach rule.

### Welch t-test · monthly charges by churn

- **H0** · Mean charges are equal.
- **H1** · Mean charges differ.
- **Choice and assumptions** · Large independent groups support approximate normality of the sample means. Welch allows unequal variances. df=3291.13, sample SDs 24.88 and 31.21.
- **Result** · Statistic 15.5107072, raw p 2.0151e-52, Holm p 6.0452e-52, mean difference 12.5004. Reject H0 at 5%.
- **Meaning** · Mean monthly charges were 73.96 for churned and 61.46 for retained accounts. The difference is in billing units.
- **Business implication** · Compare similar service bundles before testing price changes.

### Mann–Whitney U · tenure by churn

- **H0** · Tenure distributions are equal.
- **H1** · Tenure distributions differ in rank tendency.
- **Choice and assumptions** · Months are ordered and tied. A two-sided large-sample rank test avoids assuming normality. Different shapes preclude a median-only interpretation. 73 distinct months, tie correction.
- **Result** · Statistic 1614810, raw p 6.4414e-166, Holm p 3.8648e-165, rank-biserial -0.478067. Reject H0 at 5%.
- **Meaning** · Churned accounts tend to have lower tenure ranks. Medians were 10 and 38 months. The signed effect compares churned against retained.
- **Business implication** · Test early support and consider survival selection when interpreting tenure.

### Kruskal–Wallis H · monthly charges by contract

- **H0** · All three charge distributions are equal.
- **H1** · At least one group differs in ranks.
- **Choice and assumptions** · Three independent groups and ordered charges allow a tie-corrected rank comparison. Shapes may differ, so this is not a median test. df=2, smallest group=1192.
- **Result** · Statistic 9.55730596, raw p 0.0084073, Holm p 0.016815, rank eta squared (H) 0.00134209. Reject H0 at 5%.
- **Meaning** · The rank effect is tiny. The omnibus test alone cannot identify which pair differs.
- **Business implication** · Avoid broad repricing based solely on this comparison.

### Pearson · tenure and monthly charges

- **H0** · Population linear correlation equals zero.
- **H1** · Linear correlation differs from zero.
- **Choice and assumptions** · Paired numeric values measure a linear trend. The exact reference test assumes independent bivariate normal pairs. Bounded, discrete tenure makes its p-value approximate. n=5634.
- **Result** · Statistic 0.262717906, raw p 1.3841e-89, Holm p 5.5365e-89, r 0.262718. Reject H0 at 5%.
- **Meaning** · Longer tenure accompanies somewhat higher monthly charges. The coefficient is the effect size.
- **Business implication** · Check plan mix before drawing pricing conclusions.

### Spearman · tenure and monthly charges

- **H0** · Population rank correlation equals zero.
- **H1** · Rank correlation differs from zero.
- **Choice and assumptions** · Ranks capture monotonic relationships. Independent pairs, average ranks for ties and a large sample support approximate inference. n=5634.
- **Result** · Statistic 0.28924597, raw p 5.1485e-109, Holm p 2.5743e-108, rho 0.289246. Reject H0 at 5%.
- **Meaning** · The positive rank association is modest and agrees in direction with Pearson. Both tests use the same accounts.
- **Business implication** · Investigate service mix across tenure bands without assuming time causes price increases.
