# Final review · Customer churn and retention intelligence

**19 December 2026** · Scope covers the original 15 phases. All financial figures use dataset units. Historical risk supports review and experiment design. A campaign has yet to measure incremental saves.

## Roadmap and evidence

| Phase | Evidence checked | Finding |
|---|---|---|
| 1 · Setup | [Dictionary](../docs/data_dictionary.md), source archive and first notebook | Raw CSV matches the archive and expected digest. All ten requested exploration operations are present. |
| 2 · Cleaning | [Quality report](data_quality.md) and cleaning replay | 7,043 unique accounts, 11 missing cumulative amounts at zero tenure. Raw input preserved. |
| 3 · Exploration | [EDA](eda.md), charts and tables | Nine chart discussions include rationale, observations, interpretation and actions. Segment comparisons use development accounts. |
| 4 · Statistics | [Inference](statistical_analysis.md) | Seven tests include hypotheses, assumptions and effect sizes. Holm adjustment addresses multiplicity. Findings remain exploratory. |
| 5 · SQL | [Queries](../sql/analysis_queries.sql) and live PostgreSQL | Read-only replay matched both database tables and eight exports to Pandas. Project server stopped. |
| 6 · Preprocessing | [Fold audit](metrics/preprocessing_folds.csv) | No keys cross the split. Transformations and optional resampling fit inside training folds. Twelve shared profiles assessed in the [technical report](technical_report.md). |
| 7 · Training | [Grid](metrics/training_search.csv) | Seven families, 31 configurations and five folds. Mean AP differs by only 0.00042 between the two leaders. |
| 8 · Evaluation | [Locked results](metrics/holdout_metrics.csv) | 321 true positives, 334 false positives, 53 misses and 701 true negatives. ROC-AUC 0.85970, AP 0.69371. |
| 9 · Explanation | [SHAP and subgroup analysis](explainability.md) | Scores reconstruct in log odds. Senior false-positive rate exceeds the non-senior rate by 22.1 percentage points. |
| 10 · Retention | [Business brief](business_insights.md) | First 100 eligible positions contained 84 historical departures. No realized revenue or retention claim. |
| 11 · MLOps | [Monitoring](mlops.md) and local release manifests | Archived files and both release digests checked. Active release remains 1.0.1. Its archived cleaning source predates the explicit CRLF export setting. The cleaned bytes still match. |
| 12 · API | [Contract](../docs/api.md), endpoint tests and live HTTP | Six routes, invalid requests, explanation reconstruction and batch agreement checked. |
| 13 · Dashboard | [User guide](../docs/dashboard.md) and Chrome | Ten sections exercised. Checked downloads, one-year filter, individual scoring, ten-row batch and simulation. |
| 14 · Testing and deployment | [Runbook](../docs/deployment.md) | Pytest, Compose configuration, workflow lint and native smoke checks passed. Subsequent Docker and hosted CI checks passed. See the [audit](../FINAL_PROJECT_AUDIT.md). |
| 15 · Portfolio | [README](../README.md), [model card](../docs/model_card.md), [resume](../docs/learning/resume.md) and [interview](../docs/learning/interview.md) | Historical evidence supports the metrics. Three resume bullets and 38 interview answers. Both diagrams have PNG copies. |

## Reproduction results

The submitted archive and raw CSV matched byte for byte. All nine notebooks ran in a separate working copy, including the in-memory training search. The command-line replay repeated training, validation, evaluation, explanations, retention scoring, MLflow release creation and staging. The 31 regenerated non-SQL metric CSVs and the local account score file matched byte for byte. All eight SQL result sets were separately compared with the saved tables and Pandas. Fourteen regenerated plots matched the original PNG files. The offline Plotly HTML matched after normalizing its generated element identifier.

The notebook runner returned a nonzero shell status after printing completion. No notebook exceptions or failed module exit codes were recorded. Its log showed the local kernel transport and Windows event-loop warnings. Independent checks then compared every probability from the active, staged, rebuilt and rebuilt-staged pipelines. All 1,409 scores matched exactly. The full Pytest suite passed separately against each working copy with 76 tests and 43 subtests. Both copies used the same Windows interpreter and package environment.

## Project organization

The roadmap's example module names are consolidated by responsibility. Dataset retrieval is in scripts/prepare_data.py, cleaning in src/data_validation.py and partitioning in src/eda.py. Versioned JSON files hold configuration and policy. The API scores through the saved pipeline and reuses src/business_analytics.py so the dashboard does not maintain a second prediction implementation. The ninth notebook separates SHAP from the requested eighth business notebook. Use requirements-dashboard.txt with requirements-test.txt on Windows. The original requirements.txt captures the first phase only.

## Boundaries of the review

Local validation does not establish hosted CI, Docker runtime, cloud deployment or prospective effectiveness. The dataset has no reliable scoring timestamp. An unchanged holdout replay verifies reproducibility, not a second independent evaluation. Establish outcome timing, review calibration and subgroup burdens on fresh accounts, then use a randomized trial before claiming retention impact. The [standalone dashboard](../docs/community_cloud.md) is now public. The unauthenticated API remains local.
