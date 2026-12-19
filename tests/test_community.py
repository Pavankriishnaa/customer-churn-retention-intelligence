"""The Community Cloud mode uses no API process, saved release or private uploads."""
import unittest
from unittest.mock import patch

import numpy as np
import requests
from streamlit.testing.v1 import AppTest

from cloud.demo import Demo
from dashboard.core import ROOT, snapshot
from src.data_validation import RAW
from src.feature_engineering import INPUTS


class CommunityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch("scripts.prepare_data.requests.get") as get:
            get.return_value.content = RAW.read_bytes()
            cls.demo = Demo()
            get.assert_called_once()
        cls.data = snapshot()

    def test_holdout_parity_and_isolation(self):
        data = self.demo.snapshot()
        self.assertNotIn("customerID", data)
        self.assertEqual(len(data), 1409)
        np.testing.assert_allclose(data.probability, self.data.probability, rtol=0, atol=1e-6)
        for key in ("risk", "eligible", "recommendations"):
            np.testing.assert_array_equal(data[key], self.data[key])
        np.testing.assert_allclose(data.priority, self.data.priority, equal_nan=True)
        data.loc[0, "tenure"] = -1
        self.assertGreaterEqual(self.demo.snapshot().tenure.iloc[0], 0)

    def test_validated_scoring(self):
        row = self.data[INPUTS].iloc[0].to_dict()
        out = self.demo.api("explain", row)
        self.assertEqual(len(out["contributions"]), 25)
        self.assertAlmostEqual(out["churn_probability"], self.data.probability.iloc[0], places=6)
        batch = self.demo.api("predict/batch", {"customers": [row, row]})
        self.assertEqual(batch[0]["churn_probability"], out["churn_probability"])
        self.assertEqual(len(batch[1]["contributions"]), 3)
        for rows in ([], [row]*101, [row, dict(row, Churn="Yes")]):
            with self.assertRaises(ValueError):
                self.demo.api("predict/batch", {"customers": rows})
        with self.assertRaises(ValueError) as raised:
            self.demo.api("explain", dict(row, customerID="private-key"))
        self.assertNotIn("private-key", str(raised.exception))

    def test_cold_start_failure_and_recovery(self):
        ui = AppTest.from_file(str(ROOT / "cloud/streamlit_app.py"), default_timeout=45)
        with patch("scripts.prepare_data.requests.get", side_effect=requests.Timeout):
            ui.run()
            self.assertTrue(ui.error)
            self.assertFalse(ui.exception)
        with patch("scripts.prepare_data.requests.get") as get:
            get.return_value.content = RAW.read_bytes()
            ui.button[0].click().run()
            self.assertFalse(ui.exception)
            self.assertEqual(ui.metric[0].value, "1,409")
            for page in ui.sidebar.radio[0].options:
                ui.sidebar.radio[0].set_value(page).run()
                self.assertFalse(ui.exception or ui.error, page)
                if page == "Individual Customer Prediction":
                    ui.button[0].click().run()
                    self.assertEqual(ui.metric[0].value, "58.63%")
            get.assert_called_once()
