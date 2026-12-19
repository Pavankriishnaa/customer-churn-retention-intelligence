"""Regression checks use the supplied snapshot and isolated invalid edits."""
import hashlib
import unittest

import pandas as pd

from src.data_validation import RAW, clean


class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = pd.read_csv(RAW, keep_default_na=False)

    def test_source(self):
        self.assertEqual(hashlib.sha256(RAW.read_bytes()).hexdigest(),
                         "88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a")

    def test_preservation(self):
        original = self.raw.copy()
        df = clean(self.raw)
        pd.testing.assert_frame_equal(original, self.raw)
        self.assertEqual(df.shape, (7043, 21))
        self.assertEqual(df.customerID.nunique(), 7043)
        self.assertEqual(df.TotalCharges.count(), 7032)
        self.assertTrue(df.TotalCharges.isna().equals(df.tenure.eq(0)))
        for name in original:
            if name != "TotalCharges":
                pd.testing.assert_series_equal(original[name], df[name], check_exact=True)
        known = original.TotalCharges.str.strip().ne("")
        pd.testing.assert_series_equal(original.loc[known, "TotalCharges"].astype(float),
                                       df.loc[known, "TotalCharges"], check_exact=True)
        pd.testing.assert_frame_equal(clean(df), df, check_exact=True)

    def test_invalid_values(self):
        for name, value in [
            ("customerID", ""), ("customerID", self.raw.customerID.iloc[1]),
            ("Contract", "one year"), ("Churn", None), ("SeniorCitizen", 2),
            ("MonthlyCharges", -1), ("MonthlyCharges", float("inf")),
            ("tenure", "1.5"), ("tenure", ""), ("TotalCharges", "bad"),
            ("TotalCharges", " "), ("OnlineBackup", "No internet service"),
            ("MultipleLines", "Yes"),
        ]:
            with self.subTest(field=name, value=value):
                sample = self.raw.head(2).astype(object)
                sample.loc[0, name] = value
                with self.assertRaises(ValueError):
                    clean(sample)

    def test_tenure_conversion(self):
        sample = self.raw.head(1).astype(object)
        for value in ["9223372036854775808", "1.00000000000000001", "-1"]:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "enure"):
                sample.loc[0, "tenure"] = value
                clean(sample)
        sample.loc[0, "tenure"] = "12.0"
        self.assertEqual(clean(sample).tenure.iloc[0], 12)

    def test_label_independence(self):
        flipped = self.raw.copy()
        flipped["Churn"] = flipped.Churn.map({"Yes": "No", "No": "Yes"})
        pd.testing.assert_frame_equal(clean(self.raw).drop(columns="Churn"),
                                      clean(flipped).drop(columns="Churn"), check_exact=True)

    def test_schema_and_duplicates(self):
        for sample in [self.raw.drop(columns="gender"), self.raw.iloc[[0, 0]]]:
            with self.assertRaises(ValueError):
                clean(sample)

