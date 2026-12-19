"""Validate the Phase 9 aggregate exports and locked pipeline explanations."""
import json
import unittest

import numpy as np
import pandas as pd
from scipy.special import expit
from threadpoolctl import threadpool_limits

from scipy.stats import binomtest
from src.explainability import (BLOCKS, LOCK, OUT, build, candidates, cohorts, development,
                                group_metrics, permutation, tree_explanations)


def read(key):
    return pd.read_csv(OUT / f"xai_{key}.csv")


class ExplanationChecks(unittest.TestCase):
    def test_tree_margin_and_grouping(self):
        X, y = development()
        with threadpool_limits(limits=1):
            pipe = build(json.loads(LOCK.read_text())["spec"]).fit(X, y)
            sample = X.iloc[:32]
            values, grouped, detail = tree_explanations(pipe, sample)
            np.testing.assert_allclose(expit(grouped.sum(axis=1)+values.base_values),
                                       pipe.predict_proba(sample)[:,1], atol=1e-6)
            self.assertEqual(grouped.shape, (32,25))
            self.assertEqual(len(detail), 59)
            np.testing.assert_allclose(detail.gain_share, read("tree_detail").gain_share)

    def test_alignment_and_minimum_class_size(self):
        X, y = development()
        with self.assertRaises(ValueError):
            permutation(None, X, y.iloc[::-1])
        with self.assertRaises(ValueError):
            group_metrics(X, y.iloc[::-1], y.to_numpy(), .23)
        with self.assertRaises(ValueError):
            group_metrics(X, y, y.iloc[::-1], .23)
        sample = X.iloc[:60].copy()
        sample["gender"] = "Female"
        target = pd.Series([0, 1]*30, index=sample.index)
        self.assertTrue(group_metrics(sample.iloc[:-1], target.iloc[:-1],
                                      target.iloc[:-1], .23).empty)
        self.assertEqual(group_metrics(sample, target, target, .23).iloc[0].field, "gender")

    @threadpool_limits.wrap(limits=1)
    def test_frozen_exports(self):
        train, labels = development()
        _, held = cohorts()
        X = held[train.columns]
        self.assertTrue(train.index.intersection(X.index).empty)
        self.assertTrue({"Churn", "customerID"}.isdisjoint(X.columns))
        policy = json.loads(LOCK.read_text())
        pipe = build(policy["spec"]).fit(train, labels)
        p = pipe.predict_proba(X)[:, 1].astype(float)
        values, grouped, detail = tree_explanations(pipe, X)
        pd.testing.assert_frame_equal(detail, read("tree_detail"), check_dtype=False)
        np.testing.assert_allclose(expit(grouped.sum(axis=1)+values.base_values), p, atol=1e-6)
        global_scores = read("global_shap").set_index("feature")
        np.testing.assert_allclose(grouped.abs().mean(), global_scores.loc[grouped.columns, "mean_abs_shap"])
        for tag, q in [("upper", .95), ("lower", .25)]:
            i = np.abs(p-np.quantile(p, q)).argmin()
            local = read("local").set_index("feature")
            case = local[local.example == tag].loc[grouped.columns]
            np.testing.assert_allclose(case.contribution, grouped.iloc[i])
            np.testing.assert_allclose(case.probability, p[i])
            np.testing.assert_allclose(case.base, values.base_values[i])

        spec = next(c for c in candidates() if c["model"] == "Logistic")
        logit = build(spec).fit(train, labels)
        beta = read("logistic").set_index("feature").beta
        columns = [s.split("__", 1)[1] for s in logit[:-1].get_feature_names_out()]
        np.testing.assert_allclose(beta.loc[columns], logit["model"].coef_[0])
        margin = logit[:-1].transform(X) @ beta.loc[columns].to_numpy() + logit["model"].intercept_[0]
        np.testing.assert_allclose(expit(margin), logit.predict_proba(X)[:, 1])

        flagged = p >= policy["threshold"]
        churn = held.Churn.eq("Yes").to_numpy()
        for row in read("groups").itertuples():
            mask = X[row.field].astype(str).eq(row.level).to_numpy(dtype=bool)
            self.assertEqual(mask.sum(), row.n)
            for positive, rate in [(True, "tpr"), (False, "fpr")]:
                subset = flagged[mask & (churn == positive)]
                self.assertAlmostEqual(subset.mean(), getattr(row, rate))
                ci = binomtest(int(subset.sum()), len(subset)).proportion_ci(method="wilson")
                np.testing.assert_allclose(ci, [getattr(row, rate+"_low"), getattr(row, rate+"_high")])

    def test_local_scores(self):
        examples = read("local")
        self.assertEqual(set(examples.example), {"upper", "lower"})
        for _, g in examples.groupby("example"):
            self.assertEqual(g.feature.nunique(), 25)
            self.assertEqual(g.base.nunique(), 1)
            self.assertEqual(g.probability.nunique(), 1)
            self.assertAlmostEqual(expit(g.base.iloc[0]+g.contribution.sum()),
                                   g.probability.iloc[0], places=6)

    def test_importance(self):
        features = sum(BLOCKS.values(), [])
        self.assertEqual(sorted(features), sorted(development()[0].columns))
        perm = read("permutation")
        self.assertEqual(perm.groupby("block").size().to_dict(), dict.fromkeys(BLOCKS, 10))
        self.assertFalse(perm.duplicated(["block", "repeat"]).any())
        self.assertTrue(perm.ap_drop.between(-1,1).all())
        self.assertAlmostEqual(read("tree_detail").gain_share.sum(), 1)
        self.assertTrue(read("global_shap").mean_abs_shap.is_monotonic_decreasing)
        coef = read("logistic")
        np.testing.assert_allclose(np.exp(coef.beta), coef.odds_multiplier)

    def test_group_totals(self):
        groups = read("groups")
        locked = pd.read_csv(OUT / "holdout_metrics.csv").set_index("policy").loc["locked"]
        self.assertEqual(len(groups), 8)
        for _, g in groups.groupby("field"):
            self.assertEqual(g.n.sum(), 1409)
            for k in ["tn", "fp", "fn", "tp"]:
                self.assertEqual(g[k].sum(), locked[k])
        for k, rate in [("fpr", groups.fp/(groups.fp+groups.tn)),
                        ("tpr", groups.tp/(groups.tp+groups.fn))]:
            np.testing.assert_allclose(groups[k], rate)
            self.assertTrue(groups[k].between(groups[k+"_low"], groups[k+"_high"]).all())

