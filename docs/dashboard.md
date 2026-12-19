# Phase 13 · Retention dashboard

Use two PowerShell terminals at the project root. The existing virtual environment is ready. For a replacement Python 3.11 environment, install requirements-dashboard.txt and restore the verified local Phase 10 and Phase 11 artifacts.

**Terminal 1** serves predictions.

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

**Terminal 2** serves the dashboard.

```powershell
.venv\Scripts\python -m streamlit run dashboard/app.py --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

Open http://127.0.0.1:8501 and stop each process with Ctrl+C when finished. Both services are for local use. Eight historical views can run without the API. No public hosting or authentication is configured.

## Explore the data

- Executive Overview starts with all 1,409 evaluation accounts. Contract, internet and risk filters narrow the historical selection. Clear a selection to include all levels. ROC-AUC and recall always refer to the full evaluation set.
- Customer Analytics and Churn Analysis show segment sizes and observed churn. A high churn rate in a small segment may be unstable. Download the denominator with the rate.
- Statistical Insights displays the development tests. Model Performance and Explainable AI show fixed evaluation results. Compare subgroup error rates and avoid causal interpretations of SHAP.
- Revenue Risk Analysis assumes one full bill at risk. Retention Recommendations takes the highest priority eligible accounts within the selection. Change capacity, cost and relative churn reduction to study sensitivity. Protected billing minus outreach cost excludes margins and discounts. No causal effect was measured.
- The cleaned snapshot is joined to Phase 10 scores by customer key, then the key is removed. Aggregate downloads reflect the selected historical filters. Historical churn labels are used for reporting only.

## Score accounts

Individual Customer Prediction starts with a historical example. Select the services first, then review add-ons and billing. Score and explain calls /explain. Edits clear previous results. Batch Customer Prediction accepts a UTF-8 CSV up to 1 MB containing 1–100 accounts in the exact 19-column template schema. Use whole numbers for tenure and SeniorCitizen. A blank TotalCharges is allowed only with zero tenure. See docs/api.md for the service rules. A malformed row rejects the batch.

The batch calls /predict/batch. Row numbers in downloaded predictions refer to input order. No customer identifiers or outcomes are accepted. The dashboard does not write uploads to disk. Handle uploaded data and downloads as confidential. Predicted exposure assumes a one-month horizon that has not been validated. The tool sends no outreach.

