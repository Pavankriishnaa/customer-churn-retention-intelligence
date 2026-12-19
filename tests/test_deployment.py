"""Deployment checks work without a Docker daemon or an external account."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import yaml

from dashboard.core import api
from scripts.prepare_data import restore
from scripts.stage import stage
from scripts.smoke import verify_release
from src.data_validation import RAW, clean
from src.eda import ROOT, SOURCE, cohorts
from src.feature_engineering import INPUTS
from src.mlops import STORE, load_release
from src.preprocessing import development


class DeploymentTests(unittest.TestCase):
    def test_source_recovery_and_protection(self):
        with tempfile.TemporaryDirectory() as d, patch("scripts.prepare_data.requests.get") as get:
            path = Path(d) / "sample.csv"
            get.return_value.content = RAW.read_bytes().replace(b"\r\n", b"\n")
            restore(path)
            self.assertEqual(path.read_bytes(), RAW.read_bytes())
            path.write_bytes(b"unexpected")
            with self.assertRaises(ValueError):
                restore(path)
            self.assertEqual(path.read_bytes(), b"unexpected")
            get.assert_called_once()
        df = clean(pd.read_csv(RAW, keep_default_na=False))
        self.assertEqual(df.to_csv(index=False, lineterminator="\r\n").encode(), SOURCE.read_bytes())

    def test_staged_predictions_and_transform(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)
            stage(STORE, dest)
            stage(STORE, dest)
            version = (dest / "current.txt").read_text()
            self.assertEqual({f.name for f in dest.iterdir()}, {version, "current.txt"})
            model, meta = load_release(dest / version)
            train, _ = development()
            held = cohorts()[1][INPUTS]
            self.assertTrue(train.index.intersection(held.index).empty)
            np.testing.assert_allclose(model["features"].cuts_, train.MonthlyCharges.quantile([1/3, 2/3]))
            self.assertEqual(meta["inputs"], INPUTS)
            self.assertEqual(model[:-1].transform(held).shape, (1409, 59))
            p = model.predict_proba(held)[:, 1]
            self.assertTrue(np.isfinite(p).all())
            self.assertEqual(int((p >= meta["policy"]["threshold"]).sum()), 655)
            (dest / version / "pipeline.joblib").write_bytes(b"broken")
            with self.assertRaises(ValueError):
                stage(STORE, dest)

    def test_smoke_rejects_stale_service(self):
        ready = {"status": "ready", "version": "old"}
        info = {"version": "old", "inputs": INPUTS, "threshold": .23}
        with self.assertRaisesRegex(RuntimeError, "Inconsistent release"):
            verify_release(ready, info, "current")

    def test_compose_settings(self):
        services = yaml.safe_load((ROOT / "docker-compose.yml").read_text())["services"]
        for service in services.values():
            self.assertTrue(service["read_only"])
            for volume in service["volumes"]:
                self.assertTrue(volume["read_only"])
                self.assertFalse(volume["bind"]["create_host_path"])
                self.assertNotIn("raw", volume["source"])
            self.assertTrue(all(p.startswith("127.0.0.1:") for p in service["ports"]))
            self.assertIn("healthcheck", service)
        self.assertEqual(services["dashboard"]["environment"]["TELCO_API_HOST"], "api")
        with patch.dict("os.environ", TELCO_API_HOST="outside.invalid"):
            with self.assertRaises(ValueError):
                api("health")
        with patch.dict("os.environ", TELCO_API_HOST="api"), patch("dashboard.core.requests.Session") as session:
            request = session.return_value.__enter__.return_value.request
            request.return_value.status_code = 200
            api("health")
            self.assertEqual(request.call_args.args[1], "http://api:8000/health")
            self.assertFalse(request.call_args.kwargs["allow_redirects"])

