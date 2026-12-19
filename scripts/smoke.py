"""Acceptance checks for either local processes or loopback Compose ports."""
import math

import requests

from dashboard.core import ROOT, snapshot
from src.feature_engineering import INPUTS


def verify_release(ready, info, version):
    if (ready["status"] != "ready" or ready["version"] != version
            or info["version"] != version or info["threshold"] != .23
            or info["inputs"] != INPUTS):
        raise RuntimeError("Inconsistent release")


def check():
    version = (ROOT / "models/current.txt").read_text().strip()
    data = snapshot()
    sample = data.iloc[[0, 1, data.TotalCharges.isna().argmax()]]
    rows = sample[INPUTS].astype(object).where(sample[INPUTS].notna(), None).to_dict("records")
    with requests.Session() as session:
        session.trust_env = False

        def call(path, payload=None, status=200):
            r = session.request("GET" if payload is None else "POST",
                                "http://127.0.0.1:8000/" + path, json=payload,
                                allow_redirects=False, timeout=30)
            if r.status_code != status:
                raise RuntimeError(f"{path} returned {r.status_code}")
            return r.json()

        ready = call("health")
        info = call("model/info")
        verify_release(ready, info, version)
        if call("analytics/summary")["accounts"] != len(data):
            raise RuntimeError("Unexpected analytics cohort")
        single = call("predict", rows[0])
        full = call("explain", rows[0])
        batch = call("predict/batch", {"customers": rows})
        if (not batch or single != batch[0] or len(full["contributions"]) != 25
                or full["version"] != version or full["churn_probability"] != single["churn_probability"]):
            raise RuntimeError("Inconsistent explanations or scoring")
        for item, expected in zip(batch, sample.itertuples(), strict=True):
            if (item["version"] != version or item["predicted_churn"] != expected.eligible
                    or not math.isclose(item["churn_probability"], expected.probability, abs_tol=1e-6)
                    or item["risk_category"] != expected.risk):
                raise RuntimeError("Prediction mismatch")
        call("predict", {**rows[0], "Churn": "Yes"}, 422)
        for path in ["", "_stcore/health"]:
            r = session.get("http://127.0.0.1:8501/" + path, timeout=10, allow_redirects=False)
            if r.status_code != 200 or (path and r.text.strip() != "ok"):
                raise RuntimeError("Streamlit unavailable")
    print("Passed all six API routes, invalid input, batch replay and Streamlit readiness.")


if __name__ == "__main__":
    check()

