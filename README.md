# Customer churn prediction and retention intelligence

[![GitHub Actions](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/workflows/tests.yml)
[![Open Streamlit demo](https://img.shields.io/badge/Streamlit-Open_demo-B42332?logo=streamlit&logoColor=white)](https://pavankriishnaa-churn-intelligence.streamlit.app/)

**Which 100 customers should a telecom team contact first?** Ranking flagged accounts by churn probability times monthly charges placed **84 historical churners in the first 100**. Across the full holdout, 374 of 1,409 customers churned (26.54%). The ranking measures targeting accuracy. A campaign would need to establish actual retention and savings.

| Held-out XGBoost results | ROC-AUC | Average precision | Recall | Precision |
|---|---:|---:|---:|---:|
| 0.23 cutoff, 655 flagged | 0.860 | 0.694 | 85.83% | 49.01% |

**[Open the live dashboard](https://pavankriishnaa-churn-intelligence.streamlit.app/)** and choose **Individual Customer Prediction** then **Score and explain** for a sample SHAP explanation. On mobile, open the sidebar at the top left. Upload synthetic data only.

[Business findings](reports/business_insights.md) / [Technical report](reports/technical_report.md) / [Model card](docs/model_card.md) / [Run locally](#run-locally)

![Streamlit dashboard showing eight evaluation metrics and risk distribution](reports/figures/dashboard_overview_review.png)

## Business problem and objectives

Outreach capacity is limited. Missing a departure can lose billing, while contacting a satisfied customer costs time and can cause annoyance. The objectives are to identify patterns associated with churn, compare predictive models, choose a transparent decision rule and help a team design a measurable retention pilot.

## Data and methodology

The [IBM Telco sample](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/data/Telco-Customer-Churn.csv) contains 7,043 accounts, 21 columns and 1,869 recorded departures (26.54%). Eleven blank cumulative charges occur at zero tenure. They remain missing until training-fold imputation. The model uses 19 raw predictors and excludes the account key and outcome. See the [data dictionary](docs/data_dictionary.md).

A deterministic split within each outcome class reserved 1,409 accounts. Exploration, statistical comparisons, feature development and five-fold model selection used 5,634 development accounts. Each training fold learned its own preprocessing. PostgreSQL aggregates were reconciled with Pandas. The frozen model and threshold were evaluated on the reserved accounts before explanation and reporting.

## System architecture

The [public demo](docs/community_cloud.md) runs scoring and explanations in one Streamlit process. It rebuilds the model from the development split of the verified IBM sample. The diagram shows the separate local deployment with FastAPI and MLflow.

[Open the architecture diagram as a PNG](reports/figures/system_architecture.png)

```mermaid
flowchart TD
    A[Validated CSV] --> B[Development accounts]
    A --> H[Evaluation accounts]
    B --> C[PostgreSQL and Pandas]
    C --> J[Business analysis]
    B --> D[Locked training pipeline]
    D --> E[MLflow and Joblib release]
    D --> I[Historical scoring and reports]
    H --> I
    E --> F[FastAPI and TreeSHAP]
    I --> G[Streamlit dashboard]
    I --> F
    F --> G
```

The historical analysis and release training use the same locked configuration. MLflow records experiments in SQLite. Streamlit reads historical results locally and calls three API routes directly (`/model/info`, `/explain` and `/predict/batch`). The API also serves an aggregate summary from the historical reports. [The data science workflow](docs/workflow.md) shows when labels and holdout records enter the analysis.

## What distinguishes customers who left?

Development churn was **42.87%** for month-to-month accounts, **11.07%** for one-year contracts and **2.95%** for two-year contracts. The contract association had Cramér’s V of 0.412. Churners paid 12.50 more per month on average, with a nominal 95% confidence interval of 10.92 to 14.08 in dataset units. Neither result estimates the effect of changing a customer's plan.

![Development distributions for tenure and charges](reports/figures/02_distributions.png)

![Development churn by contract and tenure](reports/figures/08_joint.png)

[Explore all charts](reports/eda.md) · [Review statistical assumptions](reports/statistical_analysis.md) · [See SQL results](reports/metrics/sql_contracts.csv)

## Model comparison

Best configuration in each family, using the arithmetic mean of five development folds. Average precision (AP) summarizes how well a ranking concentrates churners near the top.

| Family | Mean AP | Mean ROC-AUC |
|---|---:|---:|
| XGBoost | 0.66023 | 0.84766 |
| Random forest | 0.65981 | 0.84475 |
| Gradient boosting | 0.65948 | 0.84684 |
| Logistic regression | 0.65608 | 0.84465 |
| Linear SVM | 0.65106 | 0.84183 |
| Decision tree | 0.62239 | 0.82808 |
| Prior baseline | 0.26535 | 0.50000 |

XGBoost led by just 0.00042 AP over random forest. The difference is small relative to fold variability. [All 31 configurations](reports/metrics/training_search.csv)

## Evaluation and decision trade-off

The validation rule assigned three cost units to a missed churner and one to a false alarm. The chosen cutoff was 0.23. Held-out ROC-AUC was **0.85970**, AP **0.69371** and Brier score **0.12938**.

| Cutoff | Flagged | Churners found | False alarms | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| 0.50 | 315 | 211 | 104 | 163 | 66.98% | 56.42% |
| 0.23 | 655 | 321 | 334 | 53 | 49.01% | 85.83% |

Lowering the cutoff found 110 additional churners and added 230 false alarms. The separate capacity rule orders eligible accounts by score multiplied by monthly charge. [Evaluation report](reports/model_evaluation.md)

## Explanations and recommendations

Contract, tenure and online security had the highest mean absolute grouped SHAP contributions. Jointly shuffling billing and tenure reduced AP by 0.18947 on average. The two methods answer different questions about score contributions and ranking sensitivity.

![Dashboard showing grouped SHAP feature contributions](reports/figures/dashboard_shap_review.png)

Test first-bill guidance for recent signups, optional plan comparisons for flexible contracts and technical help for eligible accounts. The top 100 had 6,872.40 in modeled exposure assuming one full monthly bill is lost. At five units per contact, a pilot would need a 7.28% relative reduction in churn under a uniform effect assumption to recover outreach costs. [Simulation assumptions](reports/retention_intelligence.md)

## Run locally

For a single-process portfolio demo, follow the [Streamlit Community Cloud guide](docs/community_cloud.md). The demo runs locally without FastAPI and uses the public IBM sample. The setup below runs the original two-service application.

Clone the repository and enter the project folder.

```powershell
git clone https://github.com/Pavankriishnaa/customer-churn-retention-intelligence.git
cd customer-churn-retention-intelligence
```

The repository excludes customer CSVs, private settings, trained models and the tracking store. The setup script retrieves the [pinned IBM sample](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/d5371f5d83a446ad5673cbcca3b814b926491f8a/data/Telco-Customer-Churn.csv) and checks its SHA-256. Review upstream terms before redistributing data or third-party assets. See [.env.example](.env.example) for optional settings. Set them in your shell. Python does not load this file automatically.

Use Python 3.11 and two terminals in the repository root. For a fresh Windows checkout, first run the following in PowerShell. Preparation retrieves the verified IBM file only if absent. Keep the aggregate reports and configuration from the repository.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dashboard.txt -r requirements-test.txt
.venv\Scripts\python -m scripts.prepare_data
.venv\Scripts\python -m src.business_analytics
.venv\Scripts\python -m src.mlops
.venv\Scripts\python -m scripts.stage
.venv\Scripts\python -m pytest -q tests
```

Skip setup and training when using the existing verified environment and release. Start the API in terminal one.

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Start the dashboard in terminal two.

```powershell
.venv\Scripts\python -m streamlit run dashboard/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

Open the [dashboard](http://127.0.0.1:8501) or [Swagger UI](http://127.0.0.1:8000/docs). Stop each service with Ctrl+C. See [Linux, Docker and CI instructions](docs/deployment.md).

## API reference

| Method | Route | Contract |
|---|---|---|
| GET | /health | Readiness and version |
| GET | /model/info | Model, cutoff, inputs and risk boundaries |
| POST | /predict | One account, score, decision, exposure, recommendations and three drivers |
| POST | /predict/batch | A customers array of 1–100 accounts, in input order |
| POST | /explain | One account with all 25 grouped effects |
| GET | /analytics/summary | Historical evaluation aggregates |

Send the 19 predictors without identifiers or outcomes. Invalid inputs return 422. [Request example](docs/api.md) · [Dashboard guide](docs/dashboard.md)

## Verification, limitations and next steps

- **Verification** / [GitHub Actions](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/workflows/tests.yml) runs regression and Docker checks. Local Compose reproduced all 1,409 held-out decisions. The standalone dashboard is hosted on Streamlit Community Cloud. See the [production audit](FINAL_PROJECT_AUDIT.md) for open container security findings.
- **Time and calibration** · A historical split cannot validate a future scoring date. In the 0.20–0.30 score band, predicted risk averaged 25.02% against 17.65% observed. Define a prospective horizon and audit calibration on fresh cohorts.
- **Customer impact** · The false-positive rate was 51.49% for seniors and 29.41% for non-seniors. Review contact burden and opt-outs before a randomized trial. Measure incremental retention and margin.
- **Operations** · Use only trusted release files on loopback. Require access controls and a separate deployment review before exposing the API. [Monitoring plan](reports/mlops.md)
