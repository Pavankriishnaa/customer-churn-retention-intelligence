import hashlib
import unittest
from src.eda import cohorts, tables, FIELDS


class ExplorationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.holdout = cohorts()
        cls.groups, cls.cells = tables(cls.data)

    def test_split(self):
        self.assertEqual((len(self.data), len(self.holdout)), (5634, 1409))
        self.assertTrue(self.data.index.intersection(self.holdout.index).empty)
        self.assertTrue(self.data.index.equals(cohorts()[0].index))
        self.assertEqual(self.data.Churn.eq("Yes").sum(), 1495)
        self.assertEqual(self.data.TotalCharges.count(), 5625)

    def test_reserved_membership(self):
        # Pin the independently verified evaluation cohort without publishing account keys.
        keys = "\n".join(sorted(self.holdout.index)).encode()
        self.assertEqual(hashlib.sha256(keys).hexdigest(),
                         "45d145d389a0d69ef9237d192e92a343116398addc6ac27bb309dd53c6428a74")

    def test_segment_denominators(self):
        self.assertEqual(set(self.groups.field), set(FIELDS))
        for r in self.groups.itertuples():
            labels = self.data.loc[self.data[r.field] == r.level, "Churn"].tolist()
            self.assertEqual((r.n, r.left), (len(labels), labels.count("Yes")))
            self.assertAlmostEqual(r.pct, 100 * labels.count("Yes") / len(labels))

    def test_bands(self):
        self.assertEqual(len(self.cells), 12)
        self.assertEqual(self.cells["size"].sum(), len(self.data))
        for (band, contract), row in self.cells.iterrows():
            lo, hi = map(int, band.split("–"))
            mask = self.data.tenure.between(lo, hi) & self.data.Contract.eq(contract)
            labels = self.data.loc[mask, "Churn"].tolist()
            self.assertEqual(row["size"], len(labels))
            self.assertEqual(row["sum"], labels.count("Yes"))
            self.assertAlmostEqual(row.pct, 100 * labels.count("Yes") / len(labels))

