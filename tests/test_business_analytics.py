import json
import unittest
from itertools import product

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from src.evaluate import LOCK, build, metrics
from src.preprocessing import development

from src.business_analytics import OUT, SCORES, cohorts, prioritize, simulate


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.s = pd.read_csv(SCORES, index_col="customerID")
        self.dev, self.held = cohorts()

    @threadpool_limits.wrap(limits=1)
    def test_replay_locked_probabilities_and_queue(self):
        X, y = development()
        self.assertTrue(X.index.intersection(self.s.index).empty)
        self.assertTrue({"Churn", "customerID"}.isdisjoint(X.columns))
        policy = json.loads(LOCK.read_text())
        model = build(policy["spec"]).fit(X, y)
        p = model.predict_proba(self.held[X.columns])[:, 1].astype(float)
        s = self.s.loc[self.held.index]
        np.testing.assert_allclose(p, s.probability, atol=1e-14, rtol=0)
        actual = metrics(self.held.Churn.eq("Yes").astype(int), p, policy["threshold"])
        locked = pd.read_csv(OUT / "holdout_metrics.csv").set_index("policy").loc["locked"]
        np.testing.assert_allclose([actual[k] for k in locked.index], locked, atol=1e-12, rtol=0)
        expected = np.select([p < .10, p < .23, p < .60], ["Low", "Medium", "High"], "Critical")
        np.testing.assert_array_equal(s.risk, expected)
        losses = dict(zip(s.index, p * self.held.MonthlyCharges.to_numpy()))
        queue = sorted(s.index[p >= .23], key=lambda k: (-losses[k], k))
        self.assertEqual(s.priority.dropna().sort_values().index.tolist(), queue)

    def test_cohort_and_exposure(self):
        s = self.s
        self.assertTrue(s.index.is_unique)
        self.assertEqual(set(s.index), set(self.held.index))
        self.assertNotIn("Churn", s)
        charges = self.held.loc[s.index, "MonthlyCharges"]
        np.testing.assert_allclose(s.monthly_revenue_at_risk, charges)
        np.testing.assert_allclose(s.expected_monthly_loss, s.probability * charges)
        self.assertTrue(s.high_value.eq(charges >= self.dev.MonthlyCharges.quantile(.75)).all())
        self.assertTrue(s.eligible.eq(s.probability >= .23).all())
        self.assertEqual(s.eligible.sum(), 655)
        np.testing.assert_array_equal(s.priority.dropna(), np.arange(1, 656))
        self.assertTrue(s.loc[s.eligible, "expected_monthly_loss"].is_monotonic_decreasing)
        bands = pd.read_csv(OUT / "retention_bands.csv").set_index("risk")
        self.assertEqual(list(bands.index), ["Low", "Medium", "High", "Critical"])
        for risk, g in s.groupby("risk"):
            self.assertAlmostEqual(bands.loc[risk, "monthly_exposure"], g.monthly_revenue_at_risk.sum())
            self.assertAlmostEqual(bands.loc[risk, "mean_score"], g.probability.mean())
            self.assertEqual(bands.loc[risk, "eligible"], g.eligible.sum())
            self.assertEqual(bands.loc[risk, "high_value"], g.high_value.sum())
            self.assertEqual(bands.loc[risk, "accounts"], len(g))
            self.assertAlmostEqual(bands.loc[risk, "expected_monthly_loss"], g.expected_monthly_loss.sum())

    def test_boundaries_and_invalid_inputs(self):
        X = self.held.drop(columns="Churn").iloc[:5]
        p = pd.Series([0, .1, .23, .6, 1], index=X.index)
        s = prioritize(X, p, .23, 90).loc[X.index]
        self.assertEqual(list(s.risk), ["Low", "Medium", "High", "Critical", "Critical"])
        self.assertEqual(list(s.eligible), [False, False, True, True, True])
        for bad in [p.iloc[::-1], p * 2, p.mask(p == 0)]:
            with self.assertRaises(ValueError):
                prioritize(X, bad, .23, 90)

    def test_invalid_charges_ties_and_capacity(self):
        X = self.held.drop(columns="Churn").iloc[:3].copy()
        p = pd.Series(.5, index=X.index)
        X["MonthlyCharges"] = pd.Series(90, index=X.index, dtype="Float64")
        tied = prioritize(X, p, .23, 90)
        self.assertEqual(list(tied.index), sorted(X.index))
        self.assertTrue(tied.high_value.all())
        X.loc[X.index[0], "MonthlyCharges"] = pd.NA
        with self.assertRaises(ValueError):
            prioritize(X, p, .23, 90)
        for capacity in [True, -1, 1.5]:
            with self.assertRaises(ValueError):
                simulate(tied, capacity)
        with self.assertRaises(ValueError):
            simulate(tied.assign(priority=1))

    def test_recommendations(self):
        s = self.s
        X = self.held.loc[s.index]
        for phrase, condition in [
            ("support", X.TechSupport.eq("No") & X.InternetService.ne("No")),
            ("onboarding", X.tenure <= 3), ("lower-cost", s.high_value),
            ("longer terms", X.Contract.eq("Month-to-month"))]:
            self.assertTrue(s.recommendations.str.contains(phrase).eq(s.eligible & condition).all())
        self.assertTrue(s.recommendations.eq("Monitor only").eq(~s.eligible).all())
        fallback = (s.eligible & (X.tenure > 3) & ~s.high_value &
                    X.Contract.ne("Month-to-month") & X.TechSupport.ne("No"))
        self.assertTrue(s.recommendations.eq("Ask about service issues and preferences").eq(fallback).all())
        # No eligible replay account needed the fallback. Exercise it separately.
        sample = X[(X.tenure > 3) & ~s.high_value & X.Contract.ne("Month-to-month") &
                   X.TechSupport.ne("No")].iloc[:1].drop(columns="Churn")
        result = prioritize(sample, pd.Series(.23, index=sample.index), .23,
                            self.dev.MonthlyCharges.quantile(.75))
        self.assertEqual(result.recommendations.iloc[0], "Ask about service issues and preferences")

    def test_simulation(self):
        scenarios = pd.read_csv(OUT / "retention_scenarios.csv")
        self.assertEqual(len(scenarios), 12)
        self.assertEqual(set(zip(scenarios.cost_per_contact, scenarios.relative_reduction)),
                         set(product([2, 5, 10], [0, .05, .10, .20])))
        top = self.s[self.s.eligible].nlargest(100, "expected_monthly_loss")
        exposure = top.expected_monthly_loss.sum()
        for r in scenarios.itertuples():
            self.assertEqual(r.contacts, 100)
            self.assertAlmostEqual(r.expected_loss, exposure)
            self.assertAlmostEqual(r.protected_revenue,
                                   (top.probability * r.relative_reduction * top.monthly_revenue_at_risk).sum())
            self.assertAlmostEqual(r.spend, 100 * r.cost_per_contact)
            self.assertAlmostEqual(r.expected_saves, top.probability.sum() * r.relative_reduction)
            self.assertAlmostEqual(r.net_revenue, exposure * r.relative_reduction - r.spend)
            self.assertAlmostEqual(r.break_even_reduction * exposure, r.spend)
        self.assertTrue(simulate(self.s, 0).net_revenue.eq(0).all())
        self.assertTrue(simulate(self.s, 2000).contacts.eq(655).all())

