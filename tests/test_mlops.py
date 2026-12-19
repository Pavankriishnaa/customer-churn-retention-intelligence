"""Run python -m src.mlops once before the release integration checks."""
import json
from collections import Counter
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.mlops import STORE, URI, digest, load_release, mlflow
from src.eda import SOURCE, NUM, cohorts
from src.evaluate import LOCK, OUT, candidates
from src.monitoring import compare
from src.preprocessing import development


class ReleaseChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = STORE / (STORE / "current.txt").read_text().strip()
        cls.model, cls.meta = load_release(cls.folder)
        cls.profile = json.loads((cls.folder / "baseline.json").read_text())
        cls.config = json.loads((cls.folder / "mlops.json").read_text())
        cls.X = development()[0]

    def test_tracking(self):
        client = mlflow.MlflowClient(tracking_uri=URI, registry_uri=URI)
        run = client.get_run(self.meta["run_id"])
        self.assertEqual(run.info.status, "FINISHED")
        self.assertEqual(run.data.params["dataset_sha256"], digest(SOURCE))
        self.assertEqual(run.data.params["version"], self.folder.name)
        self.assertEqual(run.data.tags["origin"], "fresh_fit")
        for key, value in self.model["model"].get_params().items():
            self.assertEqual(run.data.params["estimator."+key], str(value))
        self.assertEqual(set(self.meta["sha256"]), {f.name for f in self.folder.iterdir()} - {"manifest.json"})
        for name, expected in self.meta["source_hashes"].items():
            copy = client.download_artifacts(run.info.run_id, "source/"+name)
            self.assertEqual(digest(Path(copy)), expected)
        self.assertEqual(self.meta["policy"], json.loads(LOCK.read_text()))
        locked = pd.read_csv(OUT / "holdout_metrics.csv").set_index("policy").loc["locked"]
        for k, v in locked.items():
            self.assertAlmostEqual(run.data.metrics["replay_"+k], v)
        saved = pd.read_csv(OUT / "validation_models.csv").set_index("model")
        for spec in candidates():
            record = client.get_run(self.meta["validation_runs"][spec["model"]])
            self.assertEqual(record.info.status, "FINISHED")
            self.assertEqual(record.data.tags["origin"], "historical_oof")
            for k, v in spec.items():
                self.assertEqual(record.data.params[k], v)
            for k, v in saved.loc[spec["model"]].items():
                self.assertAlmostEqual(record.data.metrics[k], v)
        for f in self.folder.iterdir():
            copy = client.download_artifacts(run.info.run_id, "release/"+f.name)
            self.assertEqual(digest(f), digest(Path(copy)))

    def test_predictions(self):
        _, held = cohorts()
        batch = held[self.meta["inputs"]]
        self.assertTrue(batch.index.intersection(self.X.index).empty)
        scores = pd.read_csv(SOURCE.parent / "retention_scores.csv", index_col="customerID")
        p = self.model.predict_proba(batch)[:, 1].astype(float)
        np.testing.assert_allclose(p, scores.loc[batch.index, "probability"], atol=1e-14, rtol=0)
        np.testing.assert_array_equal(p >= self.meta["policy"]["threshold"],
                                      scores.loc[batch.index, "eligible"])
        prep = joblib.load(self.folder / "preprocessing.joblib")
        np.testing.assert_array_equal(prep.transform(batch), self.model[:-1].transform(batch))

    def test_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "manifest.json").write_text(json.dumps({"sha256": {"pipeline.joblib": "bad"}}))
            (folder / "pipeline.joblib").write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Checksum"):
                load_release(folder)
            (folder / "manifest.json").write_text('{"sha256": {}}')
            with self.assertRaisesRegex(ValueError, "Missing pipeline"):
                load_release(folder)

    def test_independent_distributions(self):
        held = cohorts()[1][self.X.columns]
        for batch in [held, held.dropna()]:
            result = compare(self.profile, batch, self.config).set_index("feature")
            for name in self.X:
                train = self.X[name]
                current = batch[name]
                if name in NUM:
                    edges = np.unique(np.nanpercentile(train, np.arange(10, 100, 10)))
                    def bins(values):
                        return np.where(values.isna(), -1, np.searchsorted(edges, values))
                    train, current = bins(train), bins(current)
                a, b = Counter(train), Counter(current)
                overlap = sum(min(a[k]/len(train), b[k]/len(current)) for k in a)
                self.assertAlmostEqual(result.loc[name, "tv"], 1-overlap)
                self.assertAlmostEqual(result.loc[name, "missing_change"],
                                       batch[name].isna().mean()-self.X[name].isna().mean())
        with self.assertRaises(ValueError):
            compare({}, held, self.config)
        with self.assertRaises(ValueError):
            compare(self.profile, held, dict(self.config, min_batch=0))

    def test_drift(self):
        same = compare(self.profile, self.X, self.config)
        self.assertEqual(len(same), 19)
        self.assertTrue(same.tv.eq(0).all())
        small = compare(self.profile, self.X.iloc[:10], self.config)
        self.assertTrue(small.status.eq("insufficient").all())
        shifted = self.X.assign(Contract="unseen", MonthlyCharges=0., TotalCharges=np.nan)
        result = compare(self.profile, shifted, self.config).set_index("feature")
        self.assertAlmostEqual(result.loc["Contract", "tv"], 1)
        for field in ["MonthlyCharges", "TotalCharges", "Contract"]:
            self.assertEqual(result.loc[field, "status"], "review")
        with self.assertRaises(ValueError):
            compare(self.profile, self.X.assign(Churn=0), self.config)
        replay = compare(self.profile, cohorts()[1][self.meta["inputs"]], self.config)
        pd.testing.assert_frame_equal(replay, pd.read_csv(self.folder / "drift.csv"))

