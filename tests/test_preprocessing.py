import unittest

import numpy as np
import pandas as pd
from sklearn.base import clone

from src.feature_engineering import ADDONS, TelcoFeatures
from src.preprocessing import (balanced_weights, build_pipeline, development,
                               folds, sampling_pipeline)


class PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.X, cls.y = development()

    def test_folds(self):
        seen = []
        for tr, va in folds(self.X, self.y):
            self.assertFalse(set(tr) & set(va))
            self.assertEqual(self.y.iloc[va].sum(), 299)
            seen.extend(va)
            weights = balanced_weights(self.y.iloc[tr])
            counts = self.y.iloc[tr].value_counts()
            self.assertAlmostEqual(weights[0]*counts[0], weights[1]*counts[1])
        self.assertEqual(sorted(seen), list(range(5634)))

    def test_reject_extra_fields(self):
        for col in ["customerID", "Churn", "cohort"]:
            with self.assertRaises(ValueError):
                build_pipeline().fit(self.X.assign(**{col: self.y}))

    def test_invalid_inputs(self):
        features = TelcoFeatures(True).fit(self.X)
        for field, value in [("MonthlyCharges", np.nan), ("PhoneService", None),
                             ("TotalCharges", np.nan), ("MonthlyCharges", np.inf),
                             ("tenure", -1), ("tenure", 1.5)]:
            bad = self.X.loc[self.X.tenure.gt(0)].head(1).assign(**{field: value})
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                features.transform(bad)
        with self.assertRaises(ValueError):
            folds(self.X, self.y.iloc[::-1])
        with self.assertRaises(ValueError):
            folds(self.X.iloc[[0, 0]], self.y.iloc[[0, 0]])

    def test_spending_boundaries_and_column_order(self):
        for tr, va in folds(self.X, self.y):
            train = self.X.iloc[tr]
            transformer = TelcoFeatures(True).fit(train)
            low, high = transformer.cuts_
            probe = self.X.iloc[va[:4]].copy()
            probe["MonthlyCharges"] = [low, np.nextafter(low, np.inf), high, high+1]
            out = transformer.transform(probe)
            self.assertEqual(out.SpendBand.tolist(), ["Low", "Middle", "Middle", "High"])
            pd.testing.assert_frame_equal(out, transformer.transform(probe.iloc[:, ::-1]))
            self.assertEqual(list(out), list(transformer.get_feature_names_out()))

    def test_all_fold_training_statistics(self):
        for tr, va in folds(self.X, self.y):
            train = self.X.iloc[tr]
            pipe = build_pipeline(True).fit(train)
            transformed = pipe["features"].transform(train)
            cols = pipe["columns"]
            numbers = transformed[cols.transformers_[0][2]]
            numeric = cols.named_transformers_["numeric"]
            medians = numbers.median()
            np.testing.assert_allclose(numeric["median"].statistics_, medians)
            imputed = numbers.fillna(medians)
            np.testing.assert_allclose(numeric["scale"].mean_, imputed.mean())
            np.testing.assert_allclose(numeric["scale"].scale_, imputed.std(ddof=0))
            vocab = cols.named_transformers_["category"].categories_
            for name, levels in zip(cols.transformers_[1][2], vocab):
                self.assertEqual(set(levels), set(transformed[name]))
            self.assertEqual(pipe.transform(self.X.iloc[va]).shape, (len(va), 59))

    def test_rules(self):
        tr, va = next(folds(self.X, self.y))
        features = TelcoFeatures(True).fit(self.X.iloc[tr])
        x = self.X.copy()
        saved = x.copy()
        out = features.transform(x)
        pd.testing.assert_frame_equal(x, saved)
        self.assertTrue(out.HistoricalMonthly.isna().equals(x.tenure.eq(0)))
        pos = x.tenure.gt(0)
        np.testing.assert_allclose(out.HistoricalMonthly[pos]*x.tenure[pos], x.TotalCharges[pos])
        expected = [sum(row[k] == "Yes" for k in ADDONS + ["PhoneService"])
                    + int(row["InternetService"] != "No") for row in x.to_dict("records")]
        np.testing.assert_array_equal(out.ServiceCount, expected)
        self.assertEqual(out.EarlyFlexible.sum(), 1578)
        self.assertTrue(out.HasProtection.eq(x.OnlineSecurity.eq("Yes") | x.DeviceProtection.eq("Yes")).all())
        for month, label in [(0,"0-12"),(12,"0-12"),(13,"13-24"),(24,"13-24"),
                             (25,"25-48"),(48,"25-48"),(49,"49+"),(72,"49+")]:
            values = out.loc[x.tenure.eq(month), "TenureBand"]
            self.assertTrue(len(values) and values.eq(label).all())

    def test_fold_isolation_and_encoding(self):
        tr, va = next(folds(self.X, self.y))
        train, valid = self.X.iloc[tr], self.X.iloc[va].copy()
        pipe = clone(build_pipeline(True))
        a = pipe.fit_transform(train)
        valid["Contract"] = "Unseen"
        valid["MonthlyCharges"] = 1e6
        b = pipe.transform(valid)
        np.testing.assert_allclose(pipe.named_steps["features"].cuts_, train.MonthlyCharges.quantile([1/3,2/3]))
        numeric = pipe.named_steps["columns"].named_transformers_["numeric"]
        self.assertAlmostEqual(numeric["median"].statistics_[2], train.TotalCharges.median())
        self.assertAlmostEqual(numeric["scale"].mean_[1], train.MonthlyCharges.mean())
        np.testing.assert_allclose(a[:, :5].mean(axis=0), 0, atol=1e-10)
        self.assertTrue(np.isfinite(b).all())
        self.assertEqual(b.shape, (len(va), 59))
        names = pipe.get_feature_names_out()
        self.assertFalse(any("customerID" in s or "Churn" in s or "Unseen" in s for s in names))
        self.assertTrue((b[:, np.char.startswith(names.astype(str), "category__Contract_")] == 0).all())

    def test_unscaled_and_constant_filter(self):
        tr, va = next(folds(self.X, self.y))
        train = self.X.iloc[tr].copy()
        train["MonthlyCharges"] = 55.0
        pipe = build_pipeline(scale=False)
        output = pipe.fit_transform(train)
        self.assertNotIn("numeric__MonthlyCharges", pipe.get_feature_names_out())
        np.testing.assert_allclose(output[:, 0], train.tenure)
        self.assertEqual(len(pipe.transform(self.X.iloc[va])), len(va))

    def test_oversampling_only_repeats_training_rows(self):
        tr, va = next(folds(self.X, self.y))
        xt, yt = self.X.iloc[tr], self.y.iloc[tr]
        sampler = sampling_pipeline(True)
        a, labels = sampler.fit_resample(xt, yt)
        idx = sampler.named_steps["sample"].sample_indices_
        self.assertTrue(set(xt.index[idx]).isdisjoint(self.X.index[va]))
        np.testing.assert_array_equal(np.asarray(labels), yt.to_numpy()[idx])
        np.testing.assert_allclose(a, a[:len(tr)][idx])
        self.assertEqual(labels.sum()*2, len(labels))

