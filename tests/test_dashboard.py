"""Exercise the dashboard against the real API in memory without opening a port."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from api.main import app
from dashboard.core import ROOT, parse_csv, segment, snapshot, table
from src.feature_engineering import INPUTS


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.data = snapshot()
        self.ui = AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=45).run()
        self.pages = self.ui.sidebar.radio[0].options

    def visit(self, index):
        self.ui.sidebar.radio[0].set_value(self.pages[index]).run()
        self.assertFalse(self.ui.exception)
        self.assertFalse(self.ui.error)

    def test_reports(self):
        self.assertEqual(len(self.pages), 10)
        for index in [0,1,2,3,4,7,8,9]:
            self.visit(index)
            self.assertTrue(self.ui.get("download_button"))
            if index == 7:
                for choice in ["Upper example", "Lower example"]:
                    self.ui.main.radio[0].set_value(choice).run()
                    self.assertFalse(self.ui.exception)
        self.assertEqual(self.ui.metric[-1].value, "187.24")
        self.ui.slider[-1].set_value(0).run()
        self.assertEqual(self.ui.metric[-1].value, "-500.00")

    def test_filters(self):
        self.ui.sidebar.multiselect[0].select("One year").run()
        subset = self.data[self.data.Contract == "One year"]
        self.assertEqual(self.ui.metric[0].value, f"{len(subset):,}")
        self.assertEqual(self.ui.metric[5].value, f"{subset.expected_monthly_loss.sum():,.2f}")
        locked = table("holdout_metrics").set_index("policy").loc["locked"]
        self.assertEqual(self.ui.metric[-1].value, f"{locked.recall:.1%}")
        self.ui.sidebar.multiselect[1].select("DSL").run()
        self.ui.sidebar.multiselect[2].select("Low").run()
        subset = subset[(subset.InternetService == "DSL") & (subset.probability < .10)]
        self.assertGreater(len(subset), 0)
        self.assertEqual([m.value for m in self.ui.metric], [
            f"{len(subset):,}", f"{subset.Churn.eq('Yes').mean():.1%}",
            f"{subset.Churn.eq('No').sum():,}", "0", f"{subset.MonthlyCharges.sum():,.2f}",
            f"{(subset.MonthlyCharges * subset.probability).sum():,.2f}",
            f"{locked.roc_auc:.3f}", f"{locked.recall:.1%}"])

    def test_export_totals(self):
        for field in ["Contract", "InternetService", "risk", "PaymentMethod", "TechSupport"]:
            report = segment(self.data, field)
            self.assertTrue({"customerID", "Churn"}.isdisjoint(report.columns))
            self.assertEqual(report.accounts.sum(), len(self.data))
            self.assertEqual(report.churned.sum(), self.data.Churn.eq("Yes").sum())
            self.assertEqual(report.high_or_critical.sum(), self.data.probability.ge(.23).sum())
            self.assertAlmostEqual(report.monthly_billing.sum(), self.data.MonthlyCharges.sum())
            self.assertAlmostEqual(report.expected_loss.sum(),
                                   (self.data.MonthlyCharges * self.data.probability).sum())

    def test_display_labels_keep_schema_values(self):
        self.visit(1)
        compare = self.ui.selectbox[0]
        self.assertIn("Payment method", compare.options)
        compare.set_value("PaymentMethod").run()
        self.assertFalse(self.ui.exception)
        self.assertIn("PaymentMethod", self.ui.dataframe[0].value.columns)
        with patch("dashboard.core.api", return_value={
                "model": "XGBoost", "threshold": .23, "version": "demo"}) as call:
            self.visit(5)
            fields = {widget.label: widget for widget in self.ui.selectbox}
            senior = fields["Senior citizen"]
            self.assertEqual(set(senior.options), {"Yes", "No"})
            self.assertIn("Paperless billing", fields)
            self.assertIn("Online security", [widget.label for widget in self.ui.checkbox])
            senior.set_value(1).run()
            def capture(path, body=None):
                if body is None:
                    return call.return_value
                raise ValueError("End of request capture")

            call.side_effect = capture
            self.ui.button[0].click().run()
            path, payload = call.call_args.args
            self.assertEqual(path, "explain")
            self.assertEqual(set(payload), set(INPUTS))
            self.assertEqual(payload["SeniorCitizen"], 1)

    def test_predictions(self):
        with TestClient(app) as client:
            def send(path, body=None):
                r = client.get("/"+path) if body is None else client.post("/"+path,json=body)
                r.raise_for_status()
                return r.json()
            with patch("dashboard.core.api", side_effect=send):
                self.visit(5)
                self.ui.button[0].click().run()
                self.assertFalse(self.ui.exception)
                self.assertEqual(self.ui.metric[0].value, f"{self.data.probability.iloc[0]:.2%}")
                self.visit(6)
                sample = self.data[INPUTS].head(3).to_csv(index=False).encode()
                self.ui.file_uploader[0].upload("example.csv", sample, "text/csv").run()
                self.ui.button[0].click().run()
                self.assertFalse(self.ui.exception)
                result = self.ui.dataframe[0].value
                self.assertEqual(result.risk.tolist(), self.data.risk.head(3).tolist())
                for i, row in result.iterrows():
                    self.assertAlmostEqual(row.probability, self.data.probability.iloc[i])
                    self.assertAlmostEqual(row.expected_loss, self.data.expected_monthly_loss.iloc[i])
                    self.assertEqual(row.recommendations, self.data.recommendations.iloc[i])
                self.assertNotIn("customerID", result.columns)

    def test_csv_validation(self):
        for frame in [self.data.head(1), self.data[INPUTS].head(0), self.data[INPUTS].head(101),
                      self.data[INPUTS].head(1).assign(tenure="invalid"),
                      self.data[INPUTS].head(1).assign(MonthlyCharges="Infinity")]:
            with self.assertRaises(ValueError):
                parse_csv(frame.to_csv(index=False), INPUTS)

