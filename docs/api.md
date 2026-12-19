# Phase 12 · Local scoring API

From the repository root, use the Python 3.11 environment pinned in requirements-mlops.txt and the verified Phase 11 release. The historical summary reads reports/metrics/retention_bands.csv. Start one local worker in PowerShell.

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open http://127.0.0.1:8000/docs for Swagger UI or /openapi.json for the schema. Stop with Ctrl+C. This development service has no authentication or TLS. Keep it on loopback. Use only trusted Joblib artifacts. The model loads once at startup. Restart after changing releases and verify compatibility with Phase 10 rules.

Method | Route | Contract
---|---|---
GET | /health | Ready status and version
GET | /model/info | Model, raw fields, cutoff, risk boundaries and billing floor
POST | /predict | One customer, top three grouped SHAP effects and remainder
POST | /predict/batch | JSON object with a customers array of 1–100 records, returned in input order
POST | /explain | One customer, all 25 grouped effects
GET | /analytics/summary | Fixed Phase 10 historical aggregate for 1,409 accounts

## Try a request

Tenure must fit a nonnegative signed 64-bit integer. Charges must be finite, nonnegative and representable within the float32 range used by XGBoost. These technical limits do not guarantee realistic billing values. Keep the release pointer and model directory restricted to trusted local maintainers. The 100-row validation rule does not limit HTTP body size.

In another PowerShell window at the project root, select a historical record with all charges present. This example uses the local dataset without sending the customer key or outcome.

```powershell
$base = 'http://127.0.0.1:8000'
$fields = (Invoke-RestMethod "$base/model/info").inputs
$row = Import-Csv data/processed/telco_clean.csv | Where-Object { $_.TotalCharges.Trim() } | Select-Object -First 1 -Property $fields
$row.tenure = [int]$row.tenure
$row.SeniorCitizen = [int]$row.SeniorCitizen
$row.MonthlyCharges = [double]$row.MonthlyCharges
$row.TotalCharges = [double]$row.TotalCharges
Invoke-RestMethod "$base/predict" -Method Post -ContentType 'application/json' -Body ($row | ConvertTo-Json)
```

Use the 19 required fields and exact categories in the schema. TotalCharges accepts JSON null only at zero tenure. Phone and internet eligibility must agree with service fields. Invalid input returns 422 with locations and error codes. The entire batch fails if any account is invalid. Unexpected failures return a generic 500. Application logs use route templates and status codes. Do not put personal details in URLs.

A true predicted_churn means the score reached 0.23. Low, medium, high and critical start at 0, 0.10, 0.23 and 0.60. Multiply probability by monthly charges for illustrative one-month exposure. The forecast horizon remains unverified. The high-value floor is 89.9875 from development data. Recommendations require evaluation before use. Review the Phase 9 group disparities before any outreach.

Add base_log_odds, every returned contribution's log_odds and other_log_odds. Applying the sigmoid recovers churn_probability. Positive effects raise the model score. They cannot establish causation. No submitted accounts are saved by the service.

