# Phase 11 · Local MLflow release and monitoring guide

## Reproduce

Use the project root, Python 3.11 and the original verified data and Phase 7–8 reports. The Phase 10 scores support a separate regression check. The lightweight MLflow client writes to models/tracking.db with artifacts in models/artifacts. No remote tracking service or UI is required. Keep local model files, SQLite and customer data outside Git.

```powershell
uv pip install --cache-dir .uv-cache -r requirements-mlops.txt
.venv\Scripts\python -m src.mlops
.venv\Scripts\python -m unittest discover -s tests
```

Each invocation imports seven existing out-of-fold comparisons and performs one new development-only fit. Historical timestamps in MLflow represent import time. Validation metrics at 0.50 are separate from the locked threshold of 0.23. The 155 historical fold results are attached as a CSV. No new search or tuning occurs. The snapshot SHA-256, source files, environment pins, seed, configuration and policy are stored with the fit. The release uses a version prefix plus a unique MLflow run ID. Joblib stores the fitted Python objects as ordinary MLflow artifacts. This workflow uses local version folders and a current pointer, without a registry server.

## Inspect and score

Run the following in the project environment. Only load trusted local bundles. SHA-256 checks catch accidental changes but cannot authenticate a malicious replacement.

```python
import json
from src.mlops import STORE, URI, load_release, mlflow
from src.eda import cohorts
from src.monitoring import compare

folder = STORE / (STORE / "current.txt").read_text().strip()
model, meta = load_release(folder)
client = mlflow.MlflowClient(tracking_uri=URI, registry_uri=URI)
print(client.get_run(meta["run_id"]).data.metrics)
batch = cohorts()[1][meta["inputs"]]  # historical example only
p = model.predict_proba(batch)[:, 1].astype(float)
flag = p >= meta["policy"]["threshold"]
profile = json.loads((folder / "baseline.json").read_text())
config = json.loads((folder / "mlops.json").read_text())
print(compare(profile, batch, config))
```

Pass 19 validated raw features to the complete pipeline. It already includes engineered features, imputation, encoding and selection. The separate preprocessing export is for inspection. Calling the classifier's default predict method bypasses the approved cutoff. To recover an earlier release, load its explicit folder with matching source and dependency versions, verify its checksums and replay tests, then change the pointer only after approval.

## Monitoring design

Release 1.0.1 normalizes numeric bin labels regardless of missing values. Use the updated monitor with either baseline. On the 1,407 complete evaluation rows, TotalCharges TV is 0.03678. The previous implementation incorrectly reported 1.0 on that subset. On all 1,409 rows the value remains 0.03602. The release also checksums drift.csv and updates the current pointer by atomic replacement. Each execution logs another copy of the same historical comparisons. Use the validation run IDs in the chosen manifest to avoid double counting.

1. **Before scoring** validate schema, categories, eligibility, missing values and billing units. Quarantine invalid records. Record a restricted pseudonymous event key, scoring date, version, score, decision and intervention status. Keep identifiers out of MLflow.
2. **Weekly inputs** compare raw distributions with the frozen development profile. Numeric bins use development deciles. Categorical shares include new categories. Missing values have a separate bin. Total variation equals half the sum of absolute share changes, from zero for identical distributions to one for no overlap. Review TV of 0.10 or more or an absolute missing-rate change of at least five percentage points. Accumulate batches below 200. These are starting assumptions, sensitive to seasonality and sampling. Check score and contact-rate changes alongside input drift.
3. **Monthly outcomes** first establish an observable prospective churn horizon and label delay with the business. Join only mature cohorts to outcomes, report label coverage and separate contacted customers from usual-care controls. Never count pending labels as retained. Track prevalence, AP, ROC-AUC, Brier score, calibration near 0.23, precision, recall, false positives, missed churners and weighted loss. Compare demographic false-positive rates and recall with Wilson intervals where both classes have at least 30 accounts.
4. **Investigation** use the first comparable mature cohorts to establish prospective baselines. As provisional triggers, investigate two consecutive mature months with recall or AP down 0.05 absolute or Brier up 0.02. Review group disparities immediately. The model owner checks label completeness, feature changes, sampling uncertainty, prevalence and treatment effects with operations. Pause outreach if customer harm is suspected. Require fresh validation and approval for threshold changes, retraining or rollback.

The historical replay had AP 0.69371, ROC-AUC 0.85970, Brier 0.12938 and recall 0.85829. MonthlyCharges had the largest TV at 0.04453. No feature exceeded the proposed limits. This random split cannot demonstrate future stability. An input shift alone cannot establish performance deterioration. The monitoring schedule and alerts are a design for future data. No live scheduler or service is running.

