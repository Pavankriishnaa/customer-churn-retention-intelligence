# Where is churn concentrated?

The full Phase 2 snapshot contains 1,869 churn labels among 7,043 accounts (26.54%). The charts below use 5,634 development accounts only. We reserved 1,409 accounts by ranking salted ID hashes within each label and rounding 20% per class. Reuse src.eda.cohorts() for future evaluation. This is a random-style split, not a time test.

Rates divide churn labels by accounts within each group. These are historical associations. The snapshot cannot identify the effect of an intervention. Charges are in dataset units. Nine unknown totals are omitted only from calculations requiring them. Supporting tables are in reports/metrics/eda_*.csv.

## How common is recorded churn?

![How common is recorded churn?](figures/01_counts.png)

**Chart choice** · Counts show the size of both classes.

**Observed** · 1,495 of 5,634 accounts churned (26.54%).

**Interpretation** · Most accounts remained, so a majority prediction can hide missed departures.

**Possible action** · Track how many churners outreach reaches alongside the volume contacted.

## How are tenure and charges distributed?

![How are tenure and charges distributed?](figures/02_distributions.png)

**Chart choice** · Histograms show concentration and tails. Dashed lines mark medians.

**Observed** · Medians are 29 months, 70.25 monthly and 1,414.20 cumulative. Mean cumulative charges reach 2,308.76.

**Interpretation** · A long upper tail pulls average cumulative billing above the typical account.

**Possible action** · Show median and mean together when summarizing account value.

## How do departures differ from retained accounts?

![How do departures differ from retained accounts?](figures/03_boxes.png)

**Chart choice** · Boxes compare medians and the middle half of each group. Dots use within-group fences, so they can appear even when the pooled Phase 2 screen flagged none.

**Observed** · Churned versus retained medians were 10 vs 38 months, 79.35 vs 64.50 monthly and 703.55 vs 1,718.65 cumulative.

**Interpretation** · Higher monthly bills can coexist with lower accumulated charges when tenure is shorter.

**Possible action** · Test early billing guidance and evaluate take-up within comparable plans.

## Which contracts and payments have higher churn?

![Which contracts and payments have higher churn?](figures/04_billing.png)

**Chart choice** · Bars compare within-group percentages. Labels give group sizes. The dashed line marks overall development churn.

**Observed** · Month-to-month 42.87%, one year 11.07%, two years 2.95%. Electronic check leads payment methods at 45.63%.

**Interpretation** · Billing preferences and commitment may reflect different customer mixes.

**Possible action** · Interview electronic-check users about payment friction before changing payment options.

## How does churn vary with internet and support?

![How does churn vary with internet and support?](figures/05_services.png)

**Chart choice** · Bars compare within-group percentages. Labels give group sizes. The dashed line marks overall development churn.

**Observed** · Fiber 41.55% vs DSL 19.40%. Without vs with support 41.68% vs 15.13%. Without vs with security 41.92% vs 14.48%.

**Interpretation** · Add-on eligibility matters. Accounts without internet form a separate group. Plan and tenure may explain gaps.

**Possible action** · Pilot optional support onboarding among eligible users and compare against a control group.

## Which demographic differences warrant a fairness review?

![Which demographic differences warrant a fairness review?](figures/06_people.png)

**Chart choice** · Bars compare within-group percentages. Labels give group sizes. The dashed line marks overall development churn.

**Observed** · Senior 41.28% vs non-senior 23.71%. Female 26.27% vs male 26.80%. Accounts with partners or dependents show lower rates than their respective counterparts.

**Interpretation** · Group differences do not explain an individual's decision. Household composition can overlap with tenure.

**Possible action** · Review accessibility and later audit model errors by group. Avoid demographic exclusion.

## Which billing measures move together?

![Which billing measures move together?](figures/07_correlation.png)

**Chart choice** · Pearson correlations summarize linear association using available pairs.

**Observed** · Total charges correlate 0.83 with tenure and 0.66 with monthly charges. Tenure and monthly charges correlate 0.26.

**Interpretation** · Cumulative bills reflect both duration and price. Pairs with totals use 5,625 accounts.

**Possible action** · Check redundancy during later model validation before deciding whether to keep each predictor.

## Does the contract gap persist across tenure bands?

![Does the contract gap persist across tenure bands?](figures/08_joint.png)

**Chart choice** · A two-way heatmap compares contracts at similar tenure. Each cell includes its denominator.

**Observed** · Month-to-month churn is highest in all four bands. It ranges from 817/1,578 (51.77%) at 0–12 months to 69/273 (25.27%) at 49–72 months.

**Interpretation** · The groups contain different people. Survival and selection can affect the pattern. Zero of 57 early two-year accounts does not establish zero risk.

**Possible action** · Pilot first-year onboarding for month-to-month accounts and measure incremental retention.

## How do the remaining categories compare?

[Open the offline interactive chart](figures/segments.html)

**Chart choice** · The Plotly selector compares rates on one scale across all 16 categorical fields. Hover for counts.

**Observed** · No paperless billing 16.77%. Yes paperless billing 33.25%.

**Interpretation** · Payment and delivery preferences may overlap.

**Possible action** · Ask customers about bill clarity before testing reminder changes.