"""Run after python -m src.sql_analytics has exported the eight reports."""
import unittest

import pandas as pd

from src.sql_analytics import OUT, prepare, queries, verify


class SQLChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full, cls.keys, cls.dev = prepare()
        cls.results = {name: pd.read_csv(OUT / f"sql_{name}.csv") for name, _ in queries()}

    def test_partition(self):
        self.assertTrue(self.keys.index.is_unique)
        self.assertEqual(self.keys.cohort.value_counts().to_dict(),
                         {"development": 5634, "reserved": 1409})
        self.assertEqual(self.full.total_charges.isna().sum(), 11)
        self.assertEqual(set(self.keys.index[self.keys.cohort == "development"]), set(self.dev.index))

    def test_exports(self):
        self.assertEqual(len(self.results), 8)
        for name, sql in queries():
            self.assertNotIn("customer_id", self.results[name].columns)
            if name != "snapshot":
                self.assertIn("churn.development", sql)
        verify(self.results, self.dev, self.full)

    def test_detect_cent_error(self):
        altered = {k: v.copy() for k, v in self.results.items()}
        altered["overview"].loc[0, "departed_monthly"] += .01
        with self.assertRaises(ValueError):
            verify(altered, self.dev, self.full)

    def test_reject_incomplete_or_mislabeled_groups(self):
        for name in ["overview", "snapshot", "retention", "tenure"]:
            with self.subTest(name=name):
                altered = {k: v.copy() for k, v in self.results.items()}
                table = altered[name]
                if name == "retention":
                    table.iloc[1] = table.iloc[0]
                elif name == "tenure":
                    table.loc[0, "band"] = "01 | 0-99"
                else:
                    altered[name] = pd.concat([table, table])
                with self.assertRaises(ValueError):
                    verify(altered, self.dev, self.full)

