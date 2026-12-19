"""Read local snapshots and call only the approved loopback scoring service."""
import csv
import math
import os
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "reports/metrics"
BANDS = ["Low", "Medium", "High", "Critical"]
NUMERIC = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]


def table(name):
    return pd.read_csv(METRICS / (name + ".csv"))


def snapshot():
    from src.eda import cohorts
    _, held = cohorts()
    scores = pd.read_csv(ROOT / "data/processed/retention_scores.csv", index_col="customerID")
    if not scores.index.is_unique or set(scores.index) != set(held.index):
        raise ValueError("Scored cohort mismatch")
    return held.join(scores, validate="one_to_one").reset_index(drop=True)


def segment(data, field):
    result = data.groupby(field, observed=True).agg(
        accounts=("Churn", "size"), churned=("Churn", lambda y: y.eq("Yes").sum()),
        high_or_critical=("eligible", "sum"), monthly_billing=("MonthlyCharges", "sum"),
        expected_loss=("expected_monthly_loss", "sum"))
    result["churn_rate"] = result.churned / result.accounts
    if field == "risk":
        result = result.reindex([k for k in BANDS if k in result.index])
    return result.reset_index()


def api(path, body=None):
    host = os.environ.get("TELCO_API_HOST", "127.0.0.1")
    if host not in ("127.0.0.1", "api"):
        raise ValueError("Invalid local API host")
    with requests.Session() as session:
        session.trust_env = False
        response = session.request("GET" if body is None else "POST",
                                   f"http://{host}:8000/" + path, json=body,
                                   timeout=(2, 30), allow_redirects=False)
        if response.status_code == 422:
            errors = response.json()["detail"]
            rows = sorted({loc[1]+1 for e in errors if len(loc := e["location"]) > 1
                           and loc[0] == "customers" and isinstance(loc[1], int)})
            raise ValueError("Check account values and service combinations." +
                             (f" First affected data rows {rows}." if rows else ""))
        if response.status_code != 200:
            raise ValueError("Scoring service returned an error.")
        return response.json()


def parse_csv(text, fields):
    reader = csv.DictReader(text.splitlines(), strict=True)
    if sorted(reader.fieldnames or []) != sorted(fields):
        raise ValueError("Use exactly the template columns. Exclude identifiers and outcomes.")
    rows = []
    for i, record in enumerate(reader, 1):
        if i > 100 or None in record or None in record.values():
            raise ValueError("Use 1–100 complete rows with the template column count.")
        try:
            for k in NUMERIC:
                raw = record[k].strip()
                if k == "TotalCharges" and not raw:
                    record[k] = None
                else:
                    record[k] = int(raw) if k in ("tenure", "SeniorCitizen") else float(raw)
                    if not math.isfinite(record[k]):
                        raise ValueError
        except (ValueError, OverflowError):
            raise ValueError(f"Check numeric fields in data row {i}.") from None
        rows.append(record)
    if not rows:
        raise ValueError("Add at least one account.")
    return rows


def results(items):
    return pd.DataFrame([dict(row=i, probability=r["churn_probability"],
                              flagged=r["predicted_churn"], risk=r["risk_category"],
                              expected_loss=r["expected_monthly_revenue_at_risk"],
                              recommendations=" | ".join(r["recommendations"]),
                              drivers=", ".join(v["feature"] for v in r["contributions"]),
                              version=r["version"]) for i, r in enumerate(items, 1)])

