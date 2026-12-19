import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from scipy.special import expit

from api.main import app, VALUE_FLOOR
from src.business_analytics import OUT, SCORES
from src.eda import cohorts
from src.feature_engineering import INPUTS


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()
        cls.addClassCleanup(cls.client.__exit__, None, None, None)
        train, held = cohorts()
        cls.floor = train.MonthlyCharges.quantile(.75)
        cls.records = held[INPUTS].astype(object).where(held[INPUTS].notna(), None).to_dict("records")
        cls.expected = pd.read_csv(SCORES, index_col="customerID").loc[held.index]

    def test_info(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ready")
        info = self.client.get("/model/info").json()
        self.assertEqual(info["threshold"], .23)
        self.assertEqual(info["inputs"], INPUTS)
        self.assertEqual(self.floor, VALUE_FLOOR)
        self.assertEqual(len(self.client.get("/openapi.json").json()["paths"]), 6)
        self.assertEqual(self.client.get("/docs").status_code, 200)

    def test_startup_guards(self):
        with tempfile.TemporaryDirectory() as tmp, patch("api.main.STORE", Path(tmp)):
            pointer = Path(tmp) / "current.txt"
            pointer.write_text("../outside")
            with patch("api.main.load_release") as loader, self.assertRaises(RuntimeError):
                with TestClient(app):
                    pass
            loader.assert_not_called()
            meta = app.state.meta
            pointer.write_text(meta["version"])
            bad = dict(meta, policy=dict(meta["policy"], threshold=.5))
            with patch("api.main.load_release", return_value=(app.state.model, bad)), self.assertRaises(RuntimeError):
                with TestClient(app):
                    pass

    def test_batch_replay(self):
        for start in range(0, len(self.records), 100):
            batch = self.records[start:start+100]
            r = self.client.post("/predict/batch", json={"customers": batch})
            self.assertEqual(r.status_code, 200, r.text[:200])
            self.assertEqual(len(r.json()), len(batch))
            for i, item in enumerate(r.json(), start):
                expected = self.expected.iloc[i]
                self.assertAlmostEqual(item["churn_probability"], expected.probability)
                self.assertEqual(item["risk_category"], expected.risk)
                self.assertEqual(item["predicted_churn"], expected.eligible)
                self.assertAlmostEqual(item["expected_monthly_revenue_at_risk"], expected.expected_monthly_loss)
                self.assertEqual(item["recommendations"], expected.recommendations.split(" | "))
                self.assertNotIn("customerID", item)
                self.assert_score(item, 3)

    def assert_score(self, item, count):
        self.assertEqual(len(item["contributions"]), count)
        total = sum(v["log_odds"] for v in item["contributions"])
        p = expit(item["base_log_odds"] + total + item["other_log_odds"])
        self.assertLess(abs(p-item["churn_probability"]), 1e-6)

    def test_explanations(self):
        for row in [self.records[0], next(r for r in self.records if r["TotalCharges"] is None)]:
            short = self.client.post("/predict", json=row).json()
            full = self.client.post("/explain", json=row).json()
            self.assert_score(short, 3)
            self.assert_score(full, 25)
            self.assertEqual(short["contributions"], full["contributions"][:3])
            self.assertEqual(full["other_log_odds"], 0)

    def test_phase9_attributions(self):
        local = pd.read_csv(OUT / "xai_local.csv")
        scores = self.expected.probability.to_numpy()
        for tag, q in [("upper", .95), ("lower", .25)]:
            i = int(np.argmin(abs(scores-np.quantile(scores, q))))
            expected = local[local.example == tag].set_index("feature")
            full = self.client.post("/explain", json=self.records[i]).json()
            self.assert_score(full, 25)
            self.assertAlmostEqual(full["base_log_odds"], expected.base.iloc[0])
            actual = {r["feature"]: r["log_odds"] for r in full["contributions"]}
            self.assertEqual(set(actual), set(expected.index))
            for name, value in actual.items():
                self.assertAlmostEqual(value, expected.loc[name, "contribution"], places=6)

    def test_numeric_and_json_errors(self):
        row = self.records[0]
        for changes in [dict(tenure=2**63), dict(tenure="1"), dict(MonthlyCharges=1e50),
                        dict(TotalCharges=1e50), dict(MonthlyCharges=True), dict(TotalCharges=-1)]:
            self.assertEqual(self.client.post("/predict", json={**row, **changes}).status_code, 422)
        with self.assertLogs("uvicorn.error", level="INFO") as captured:
            for route in ["/predict", "/explain", "/predict/batch"]:
                r = self.client.post(route, content='{"private":', headers={"Content-Type": "application/json"})
                self.assertEqual(r.status_code, 422)
                self.assertEqual(r.headers["cache-control"], "no-store")
                self.assertNotIn("private", r.text)
            self.client.post("/predict", json={**row, "customerID": "private"})
        self.assertNotIn("private", str(captured.output))

    def test_errors_and_privacy(self):
        row = self.records[0]
        for change in [dict(customerID="private"), dict(Churn="Yes"), dict(tenure=-1),
                       dict(SeniorCitizen=True), dict(Contract="private"), dict(MonthlyCharges=-1),
                       dict(tenure=1, TotalCharges=None), dict(PhoneService="No", MultipleLines="Yes"),
                       dict(InternetService="No", TechSupport="Yes")]:
            r = self.client.post("/predict", json={**row, **change})
            self.assertEqual(r.status_code, 422)
            self.assertNotIn("private", r.text)
        for rows in [[], [row]*101, [row, {}]]:
            self.assertEqual(self.client.post("/predict/batch", json={"customers": rows}).status_code, 422)
        with patch("api.main.score", side_effect=RuntimeError("private")):
            r = self.client.post("/predict", json=row)
            self.assertEqual(r.status_code, 500)
            self.assertNotIn("private", r.text)

    def test_summary(self):
        r = self.client.get("/analytics/summary")
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(r.json()["accounts"], 1409)
        self.assertEqual(r.json()["eligible"], 655)
        self.assertAlmostEqual(r.json()["expected_monthly_loss"], self.expected.expected_monthly_loss.sum())
        self.assertNotIn("customerID", r.text)
        self.assertAlmostEqual(r.json()["monthly_billing"], self.expected.monthly_revenue_at_risk.sum())
        for band in r.json()["bands"]:
            g = self.expected[self.expected.risk == band["risk"]]
            self.assertEqual(band["accounts"], len(g))
            self.assertEqual(band["eligible"], g.eligible.sum())
            self.assertEqual(band["high_value"], g.high_value.sum())
            self.assertAlmostEqual(band["mean_score"], g.probability.mean())
            self.assertAlmostEqual(band["monthly_exposure"], g.monthly_revenue_at_risk.sum())
            self.assertAlmostEqual(band["expected_monthly_loss"], g.expected_monthly_loss.sum())

