# Model card · Telco XGBoost 1.0.1

**Intended use** — Local decision support for analysts reviewing historical churn risk. A human should review any proposed intervention. Do not use the score to penalize customers, deny service or make automatic pricing decisions.

| Property | Verified release |
|---|---|
| Training run | 68832e0563964bcc8b0c7a13a5831dc1 |
| Algorithm | Binary XGBoost, 100 trees, depth 4, learning rate 0.05, seed 42 |
| Data | IBM Telco snapshot, 5,634 development and 1,409 reserved accounts |
| Input | [19 raw predictors](data_dictionary.md), six derived fields, 59 transformed columns |
| Output | Positive class score, flagged at or above 0.23 |
| Selection | Five-fold mean AP, ROC-AUC as tie-breaker |
| Release | Joblib pipeline, MLflow SQLite tracking and local SHA-256 manifest |
| Operational status | Native Windows replay verified. No production deployment or prospective evaluation |

## Measured behavior

On 374 positive and 1,035 negative held-out accounts the model found 321 churners, missed 53 and incorrectly flagged 334 stayers. ROC-AUC was 0.85970, AP 0.69371, recall 85.83%, precision 49.01%, F1 62.39% and Brier score 0.12938. [Policy comparison](../reports/metrics/holdout_metrics.csv)

The cutoff minimized false positives plus three times false negatives on development out-of-fold predictions. Of the 655 flagged evaluation accounts, the first 100 by expected loss included 84 churners. That gives 84% precision in the limited queue and 22.46% coverage of all 374 evaluation churners. Neither threshold nor capacity establishes how customers respond to intervention.

## Risks and mitigations

- **Temporal validity** · The label describes a historical snapshot. Check feature timestamps and prospective label maturity before forecasting.
- **Calibration** · Among 136 accounts scoring 0.20–0.30, observed churn was 17.65% against a 25.02% mean prediction. Validate on recent data before using exposure forecasts.
- **Fairness** · Gender, senior status, partner and dependent status enter the fitted pipeline. Among retained customers, 69 of 134 seniors and 265 of 901 non-seniors were flagged. Corresponding 95% Wilson intervals were 43.1–59.8% and 26.5–32.5%. Group estimates are descriptive. Review overlaps, proxies and burdens on fresh data. [All group metrics](../reports/metrics/xai_groups.csv)
- **Privacy** · The API rejects identifiers and outcomes. Keep source data, local score files, model artifacts and uploads controlled. Load trusted Joblib bundles only.
- **Interpretation** · SHAP explains model scores in log odds. A feature's contribution does not measure the effect of changing it.

## Monitoring and recovery

Use the development baseline for 19 raw inputs. At least 200 accounts are required for the configured comparison. Review total variation at or above 0.10 or absolute missing-rate changes of at least 0.05. These limits are provisional. Monitor AP, recall, Brier score, calibration and subgroup errors after outcomes mature. Investigate before retraining. Restore the last verified release and repeat smoke checks if a candidate fails. [Runbook](deployment.md) · [Monitoring design](../reports/mlops.md)

