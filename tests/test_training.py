"""Run python -m src.train once before checking the saved development search."""
import unittest

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import ParameterGrid
from threadpoolctl import threadpool_limits

from src.train import OUT, development, experiment, families, folds, identify, summarize


class DevelopmentSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.X, cls.y = development()
        cls.scores = pd.read_csv(OUT / "training_folds.csv")
        cls.table = pd.read_csv(OUT / "training_search.csv")

    def test_design(self):
        self.assertEqual(self.X.shape, (5634, 19))
        self.assertEqual(len(self.scores), 155)
        self.assertEqual(len(self.table), 31)
        self.assertEqual(set(self.scores.model), set(families()))
        for name, args in families().items():
            pipe, grid = experiment(name, *args)
            for params in ParameterGrid(grid):
                key = identify(name, params)
                matching = self.scores[(self.scores[list(key)] == pd.Series(key)).all(axis=1)]
                self.assertEqual(sorted(matching.fold), [1,2,3,4,5])
                self.assertFalse("sample" in params and "model__class_weight" in params)
                clone(pipe).set_params(**params)

    def test_baseline(self):
        dummy = self.scores[self.scores.model == "Dummy"].sort_values("fold")
        np.testing.assert_allclose(dummy.roc_auc, .5)
        expected = [self.y.iloc[va].mean() for _, va in folds(self.X, self.y)]
        np.testing.assert_allclose(dummy.average_precision, expected)

    def test_aggregates(self):
        scores = self.scores
        for k in ["average_precision", "roc_auc", "train_average_precision", "train_roc_auc"]:
            self.assertTrue(scores[k].between(0,1).all())
        pd.testing.assert_frame_equal(summarize(scores), self.table, check_exact=False)
        with self.assertRaises(ValueError):
            summarize(scores.iloc[1:])

    def test_reject_corrupt_search(self):
        for field, value in [("fold", 6), ("fold", 2), ("setting", "unknown"),
                             ("train_average_precision", np.nan), ("train_roc_auc", np.inf),
                             ("average_precision", -0.01), ("roc_auc", 1.01)]:
            bad = self.scores.copy()
            bad.loc[0, field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                summarize(bad)
        with self.assertRaises(ValueError):
            summarize(self.scores[self.scores.model != "Dummy"])

    def test_replay_leading_configuration(self):
        # Refit independently of GridSearchCV, strictly on training partitions.
        best = self.table.iloc[0]
        pipe, grid = experiment(best.model, *families()[best.model])
        params = next(p for p in ParameterGrid(grid) if all(
            best[k] == v for k, v in identify(best.model, p).items()))
        key = identify(best.model, params)
        saved = self.scores[(self.scores[list(key)] == pd.Series(key)).all(axis=1)].set_index("fold")
        with threadpool_limits(limits=1):
            for i, (tr, va) in enumerate(folds(self.X, self.y), 1):
                fitted = clone(pipe.set_params(**params)).fit(self.X.iloc[tr], self.y.iloc[tr])
                valid = self.X.iloc[va]
                score = (fitted.decision_function(valid) if hasattr(fitted, "decision_function")
                         else fitted.predict_proba(valid)[:, 1])
                self.assertAlmostEqual(average_precision_score(self.y.iloc[va], score),
                                       saved.loc[i, "average_precision"])
                self.assertAlmostEqual(roc_auc_score(self.y.iloc[va], score),
                                       saved.loc[i, "roc_auc"])

