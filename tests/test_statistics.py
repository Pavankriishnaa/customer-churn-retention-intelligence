import math
import statistics
import unittest

import numpy as np
from scipy import stats

from src.statistical_analysis import analyze, cohorts, describe


class StatisticalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, _ = cohorts()
        cls.t, cls.ci = analyze(cls.data)

    def test_scope_and_moments(self):
        summary = describe(self.data)
        self.assertEqual(summary.n.tolist(), [5634, 5634, 5625])
        for field, row in summary.iterrows():
            x = self.data[field].dropna()
            self.assertAlmostEqual(row.variance, statistics.variance(x))
            self.assertAlmostEqual(row["skew"], stats.skew(x, bias=False))
            self.assertAlmostEqual(row.excess_kurtosis, stats.kurtosis(x, bias=False))

    def test_chi_square(self):
        for k in ["Contract", "gender"]:
            observed = self.data.groupby([k, "Churn"]).size().unstack().to_numpy()
            expected = np.outer(observed.sum(1), observed.sum(0)) / observed.sum()
            chi = ((observed-expected)**2/expected).sum()
            self.assertAlmostEqual(chi, self.t.loc[k, "statistic"])
            self.assertAlmostEqual(math.sqrt(chi/5634), self.t.loc[k, "effect"])

    def test_intervals(self):
        d = self.data
        x = d.loc[d.Churn == "Yes", "MonthlyCharges"]
        y = d.loc[d.Churn == "No", "MonthlyCharges"]
        ci = stats.ttest_ind(x, y, equal_var=False).confidence_interval()
        prop = stats.binomtest(len(x), len(d)).proportion_ci(method="wilson")
        np.testing.assert_allclose(self.ci[["low", "high"]], [prop, ci])
        se = math.sqrt(x.var()/len(x) + y.var()/len(y))
        self.assertAlmostEqual((x.mean()-y.mean())/se, self.t.loc["Monthly charge", "statistic"])

    def test_ranks_and_correlations(self):
        d = self.data
        a = d.tenure[d.Churn == "Yes"]
        b = d.tenure[d.Churn == "No"]
        u = sum(n*((b < k).sum()+0.5*(b == k).sum()) for k,n in a.value_counts().items())
        self.assertEqual(u, self.t.loc["Tenure", "statistic"])
        ranks = d.MonthlyCharges.rank()
        means = ranks.groupby(d.Contract).transform("mean")
        h = ((means-ranks.mean())**2).sum()/ranks.var()
        self.assertAlmostEqual(h, self.t.loc["Plans", "statistic"])
        for k, frame in [("Pearson", d), ("Spearman", d[["tenure","MonthlyCharges"]].rank())]:
            r = statistics.correlation(frame.tenure, frame.MonthlyCharges)
            self.assertAlmostEqual(r, self.t.loc[k, "effect"])

    def test_holm(self):
        t = self.t.sort_values("p")
        expected = np.maximum.accumulate(t.p.to_numpy()*np.arange(7,0,-1)).clip(max=1)
        np.testing.assert_allclose(t.holm_p, expected, atol=0)
        self.assertEqual(t.index[~t.reject_05].tolist(), ["gender"])

    def test_failed_inputs(self):
        for col, value in [("Contract", None), ("gender", None), ("MonthlyCharges", math.inf)]:
            sample = self.data.copy()
            sample.loc[sample.index[0], col] = value
            with self.subTest(col=col), self.assertRaisesRegex(ValueError, "test inputs"):
                analyze(sample)

    def test_reference_tails_and_effects(self):
        # Independently reconstruct reference tails, including ties and continuity correction.
        from scipy.special import betainc

        d, t = self.data, self.t
        n = len(d)
        x, y = [d.MonthlyCharges[d.Churn == k] for k in ("Yes", "No")]
        a, b = len(x), len(y)
        vx, vy = x.var()/a, y.var()/b
        df = (vx+vy)**2 / (vx**2/(a-1) + vy**2/(b-1))
        stat = t.statistic
        ties = sum(int(k)**3-int(k) for k in d.tenure.value_counts())
        sd = math.sqrt(a*b/12 * (n+1-ties/(n*(n-1))))
        z = (abs(stat.Tenure-a*b/2)-0.5)/sd
        expected = {
            "Contract": math.exp(-stat.Contract/2),
            "gender": math.erfc(math.sqrt(stat.gender/2)),
            "Plans": math.exp(-stat.Plans/2),
            "Tenure": math.erfc(z/math.sqrt(2)),
            "Monthly charge": betainc(df/2, .5, df/(df+stat["Monthly charge"]**2)),
        }
        for name in ["Pearson", "Spearman"]:
            expected[name] = betainc((n-2)/2, .5, 1-stat[name]**2)
        for name, p in expected.items():
            with self.subTest(name=name):
                self.assertTrue(math.isclose(p, t.loc[name, "p"], rel_tol=1e-9, abs_tol=0))
        self.assertAlmostEqual(t.effect.Tenure, 2*stat.Tenure/(a*b)-1)
        self.assertAlmostEqual(t.effect.Plans, (stat.Plans-2)/(n-3))
        self.assertAlmostEqual(t.effect["Monthly charge"], x.mean()-y.mean())

