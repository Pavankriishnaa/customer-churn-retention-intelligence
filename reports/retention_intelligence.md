# Phase 10 · Which accounts should receive a retention review?

**Review the first 100 eligible accounts as a pilot design.** Their probability-weighted exposure is 6,872.40 currency units. At 5 units per attempt, the intervention must prevent 7.28% of otherwise expected churn to cover outreach costs under a uniform effect assumption. No intervention was performed.

## Replaying the approved model

The locked XGBoost pipeline fits only the 5,634 development accounts. Its scores on the 1,409 historical evaluation accounts support a simulation. The original stratified split uses outcomes for cohort membership only. No evaluation outcomes enter scoring, ranking or offer rules. These historical accounts are not a current contact list.

The [development validation sweep](metrics/validation_thresholds.csv) informed these operational choices. Thresholds include their lower bound.

Band | Score | Accounts | Full monthly billing | Expected monthly loss | High value
---|---|---:|---:|---:|---:
Low | below 0.10 | 495 | 25,288.95 | 1,042.62 | 69
Medium | 0.10 to below 0.23 | 259 | 16,863.00 | 2,670.01 | 66
High | 0.23 to below 0.60 | 460 | 33,420.00 | 13,715.40 | 137
Critical | 0.60 and above | 195 | 15,575.20 | 11,266.11 | 63

- The 0.10 monitoring boundary captures 95.25% of validation churners at or above it. Low and medium receive no proposed outreach.
- The approved 0.23 threshold minimizes validation loss when a miss costs three false alarms. Validation recall was 84.75% and precision 49.82%. These relative error costs are separate from the simulated campaign budget.
- At 0.60 validation precision reached 72.82%, clearing an illustrative 70% target for a critical label. The outer cutoffs are business choices, without a claim of optimality.

## From risk to a review queue

Assume the score applies to the next billing month and churn forfeits one full bill. The data cannot verify that horizon. Full monthly exposure is the account's monthly charge. Expected loss equals probability times charge. A 40% risk on a bill of 100 gives 40 in expected exposure. Currency is unspecified. No annualization or lifetime value is inferred.

The 655 high and critical accounts represent 48,995.20 in monthly billing and 24,981.51 in expected loss. Among these, 200 qualify as high value using the development 75th percentile of 89.9875. This measures billing, without evidence of margin. Rank by unrounded expected loss across both eligible bands, breaking ties by account key. Equal costs and proportional effectiveness make this order useful. A high score alone does not show who can be persuaded.

Review onboarding for tenure up to three months, optional longer terms for monthly contracts, cheaper plans for high bills and technical help for internet users without support. Otherwise ask about service issues. These are hypotheses. Sensitive traits do not select offers directly, though the score can reflect them. The local CSV contains identifiers and stays outside Git.

## Sensitivity to intervention effectiveness

[All 12 scenarios](metrics/retention_scenarios.csv) combine costs of 2, 5 or 10 per attempt with relative reductions of 0%, 5%, 10% or 20%. The assumed capacity is 100. For a cost of 5 the total spend is 500.

Relative reduction | Expected customers retained | Protected billing | Billing after outreach cost
---|---:|---:|---:
0% | 0.00 | 0.00 | −500.00
5% | 3.78 | 343.62 | −156.38
10% | 7.55 | 687.24 | +187.24
20% | 15.10 | 1,374.48 | +874.48

Multiply each selected probability by the assumed relative reduction to estimate incremental saves. Multiply by its monthly charge to estimate protected billing. Subtract every contact cost. This excludes discounts, service costs, partial bills and longer-term effects, so it cannot establish profit.

Before use, validate the horizon and calibration on fresh active accounts, especially around 0.23. Check consent and contact limits. Audit selection and error rates given the Phase 9 senior false-positive disparity. Randomize eligible accounts between usual care and a proposed offer, then measure incremental retention, net margin, complaints and differences across groups.

