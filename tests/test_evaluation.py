"""Check the frozen decision without fitting to or rescoring evaluation accounts."""
import json
import unittest

import numpy as np
import pandas as pd
from sklearn.metrics import auc

from src.evaluate import LOCK, OUT, candidates, metrics, thresholds, verify_policy
from src.eda import cohorts


def read(name):
    return pd.read_csv(OUT / f"{name}.csv")


class EvaluationChecks(unittest.TestCase):
    def test_split_and_model(self):
        dev, test = cohorts()
        self.assertEqual((len(dev), len(test)), (5634, 1409))
        self.assertTrue(dev.index.intersection(test.index).empty)
        self.assertEqual(json.loads(LOCK.read_text())["spec"], candidates()[0])
        self.assertEqual(len(read("validation_models").model.unique()), 7)

    def test_threshold_from_validation(self):
        sweep = read("validation_thresholds")
        np.testing.assert_allclose(sweep.threshold, np.arange(101)/100)
        self.assertTrue(sweep.contacts.is_monotonic_decreasing)
        policy = json.loads(LOCK.read_text())
        self.assertEqual((policy["threshold"], policy["fn_cost"], policy["fp_cost"]), (.23, 3, 1))
        for r in read("validation_costs").itertuples():
            choice = min((x.fp + r.fn_cost*x.fn, x.contacts, -x.threshold)
                         for x in sweep.itertuples())
            self.assertEqual(choice, (r.loss, r.contacts, -r.threshold))
            if r.fn_cost == 3:
                self.assertEqual(policy["threshold"], r.threshold)

    def test_confusion_and_costs(self):
        for file, pos, neg in [("validation_models",1495,4139), ("validation_thresholds",1495,4139),
                               ("holdout_metrics",374,1035)]:
            for r in read(file).itertuples():
                self.assertEqual((r.tp+r.fn, r.tn+r.fp), (pos, neg))
                self.assertEqual(r.loss, r.fp + 3*r.fn)
                self.assertEqual(r.contacts, r.tp+r.fp)
                self.assertAlmostEqual(r.precision, r.tp/r.contacts if r.contacts else 0)
                self.assertAlmostEqual(r.recall, r.tp/pos)
                self.assertAlmostEqual(r.f1, 2*r.tp/(r.contacts+pos))
                self.assertAlmostEqual(r.accuracy, (r.tp+r.tn)/(pos+neg))
        held = read("holdout_metrics").set_index("policy")
        self.assertEqual(held.loc["locked","threshold"], .23)
        self.assertEqual(held.loc["reference","threshold"], .50)
        self.assertTrue(held[["brier","roc_auc","ap"]].nunique().eq(1).all())

    def test_curves(self):
        for group, file, n, pos in [("validation","validation_models",5634,1495),
                                     ("holdout","holdout_metrics",1409,374)]:
            roc, pr, cal = [read(group+"_"+suffix) for suffix in ("roc","pr","calibration")]
            for row in read(file).itertuples():
                name = row.model if group == "validation" else "XGBoost"
                a, b, c = [frame[frame.model == name] for frame in (roc, pr, cal)]
                self.assertAlmostEqual(auc(a.fpr,a.tpr), row.roc_auc)
                self.assertAlmostEqual(-np.dot(np.diff(b.recall), b.precision.to_numpy()[:-1]), row.ap)
                self.assertEqual(c.accounts.sum(), n)
                self.assertAlmostEqual(c.accounts.dot(c.observed), pos)
                self.assertTrue(0 <= row.brier <= 1)

    def test_metric_formulas(self):
        # The cutoff is inclusive even when all predictions are tied.
        y = np.array([0,1])
        p = np.array([.23, .23])
        result = metrics(y,p,.23)
        self.assertEqual(result["contacts"], 2)
        self.assertAlmostEqual(result["brier"], (.23**2+.77**2)/2)
        with self.assertRaises(ValueError):
            metrics(y,np.array([np.nan,.5]),.23)

    def test_locked_validation_data(self):
        policy = json.loads(LOCK.read_text())
        sweep = read("validation_thresholds")
        verify_policy(policy, sweep)
        for bad in [sweep.iloc[:-1], sweep.assign(loss=0), sweep.assign(contacts=0)]:
            with self.assertRaises(ValueError):
                verify_policy(policy, bad)
        with self.assertRaises(ValueError):
            verify_policy(dict(policy, threshold=.5), sweep)

    def test_invalid_inputs_and_tie_breaks(self):
        for y, p in [([0,0], [.2,.4]), ([0,1], [.5]), ([0,1], [-.1,.5]),
                     (pd.Series([0,1]), pd.Series([.2,.3], index=[1,0]))]:
            with self.assertRaises(ValueError):
                metrics(y,p,.5)
        sweep = thresholds([0,1], [.1,.8], 1)
        self.assertEqual(sweep.threshold.iloc[0], .8)
        tied = thresholds([0,1], [1.,1.], 1)
        self.assertEqual(tied.contacts.iloc[0], 0)

