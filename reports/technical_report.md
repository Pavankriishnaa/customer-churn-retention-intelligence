# Technical report · Telecom churn scoring

## Decision and evidence

The project estimates the likelihood of a recorded churn label and uses that score for a review queue. The primary ranking measure is average precision (AP). A separate cutoff balances misses and false alarms. The capacity constraint is applied last. The [workflow diagram](../docs/workflow.md) shows where each decision is made.

## Population and controls

The original CSV contains 7,043 unique accounts, 1,869 positive labels and 11 unknown cumulative charges. The cleaning pipeline validates domains, service consistency and nonnegative charges. All 11 blanks occurred at zero tenure, so they remain unknown. Customers sharing identical predictors can still be distinct accounts. A SHA-256 check protects snapshot identity. [Quality report](data_quality.md)

The split ranks hashes of the seed and account key separately within each label. Development contains 1,495 departures among 5,634 accounts. Evaluation contains 374 among 1,409. This preserves prevalence but provides no evidence about future time periods. The public snapshot cannot establish whether every billing field was available before cancellation. A production data contract must define a scoring timestamp and feature availability.

### Sensitivity to shared predictor profiles

No account key appears in both partitions. Twelve evaluation accounts share all 19 predictor values with at least one development account. Each had one recorded month of service. A shared profile does not establish a duplicated account. The original evaluation retains these accounts.

For a diagnostic check, match on the raw predictors alone, exclude those 12 evaluation rows and recompute metrics with the same saved scores and 0.23 threshold. No retraining or selection is involved.

| Evaluation set | Accounts | Churners | ROC-AUC | AP | Recall |
|---|---:|---:|---:|---:|---:|
| Official holdout | 1,409 | 374 | 0.85970 | 0.69371 | 85.83% |
| Profiles absent from development | 1,397 | 366 | 0.86038 | 0.69273 | 85.52% |

The small change suggests exact profile overlap alone does not explain the observed ranking performance. Household relationships and feature timing remain unknown.

## Exploration and inference

The team can reproduce the development tables using [PostgreSQL queries](../sql/) and [Pandas checks](../src/sql_analytics.py). Eight exports were reconciled. Snapshot totals are separate from exploratory segment comparisons. The month-to-month segment contained 1,323 departures among 3,086 accounts. A chi-square statistic of 955.56 with two degrees of freedom and Cramér’s V of 0.412 indicates a substantial association in this sample. The smallest expected count was 316.30.

Welch’s test estimated a 12.50-unit difference in monthly billing between churners and stayers. Its nominal 95% interval was 10.92–14.08. A rank comparison gave a tenure effect of −0.478. Seven tests used Holm correction. Independence, representativeness and time ordering remain uncertain. [Statistical analysis](statistical_analysis.md)

## Training and selection

The [preprocessing pipeline](../src/preprocessing.py) derives six features, imputes numeric medians, one-hot encodes categories and removes constant columns. It learns spend cutoffs separately inside each training fold. Linear models use scaling. Only designated logistic variants use oversampling or weighting. The winning pipeline uses neither. It produces 59 columns from 19 validated inputs.

A seeded five-fold search produced 155 fold records across 31 configurations. XGBoost with depth 4, 100 trees, learning rate 0.05 and seed 42 achieved mean validation AP 0.66023 versus 0.26535 for the prior baseline. Training AP 0.73341 indicates a generalization gap of 0.07318. Random forest reached 0.65981. Fold variability exceeds the gap between these leaders. Model selection relied on AP, then ROC-AUC. Reusing development folds for tuning and cutoff selection can make validation performance optimistic.

The pooled out-of-fold XGBoost AP was 0.65627. Averaging per-fold AP and computing AP on all pooled predictions give different results because rankings across folds enter only the pooled calculation. [Search results](metrics/training_search.csv) · [Pooled validation](metrics/validation_models.csv)

## Decision threshold and held-out performance

For each cutoff, validation loss equals false positives plus three times false negatives. At 0.23 this was 1,276 + 3 × 228 = 1,960. The ratio is illustrative. It is separate from campaign expenditure. The [frozen policy](evaluation_policy.json) predates holdout scoring.

| Observed outcome | Flagged | Unflagged |
|---|---:|---:|
| Churn | 321 | 53 |
| Stayed | 334 | 701 |

At 0.23, accuracy was 72.53%, precision 49.01%, recall 85.83% and F1 62.39%. At 0.50, recall fell to 56.42% while precision rose to 66.98%. The respective weighted losses were 493 and 593. Held-out ROC-AUC was 0.85970, AP 0.69371 and Brier score 0.12938. A single split does not quantify future performance. [Evaluation curves](figures/evaluation_curves.png)

## Explanation and risk

TreeSHAP groups signed one-hot contributions before computing mean absolute effects. Contract led at 0.815 log odds. For the higher-score example, the baseline of −1.0308 plus approximately 2.1415 yielded 75.23% after sigmoid transformation. Recomputing engineered variables after grouped shuffling showed the largest AP decrease for billing and tenure. Correlated inputs complicate attribution. [Explanation report](explainability.md)

The 0.20–0.30 score bin contained 136 accounts with a mean score of 25.02% and observed churn of 17.65%. Using scores as exact monetary probabilities could overstate exposure in this band. Senior false-positive rates exceeded non-senior rates by 22.1 percentage points. Check contact burden and subgroup calibration on new data. [Model card](../docs/model_card.md)

## Reproducibility and operation

MLflow records parameters, source and dataset fingerprints, validation imports, metrics and Joblib artifacts. Release 1.0.1 fixed a drift-bin labeling error without changing predictions. The API reloads the complete fitted pipeline and applies the approved cutoff. Streamlit reads historical reports or calls the local API for new accounts. All 1,409 evaluation predictions matched the prior scoring output. All 35,225 grouped explanation values matched the Phase 9 implementation within 0.000001 log odds.

Local Docker Compose reproduced all 1,409 evaluation decisions. GitHub Actions passed regression and container checks. The [hosted demo](../docs/community_cloud.md) runs Streamlit independently of the local API. [Deployment guide](../docs/deployment.md) · [Monitoring design](mlops.md)
