"""Track historical comparisons and a fresh, versioned deployment fit locally."""
import hashlib
import json
import logging
import os
import platform
from pathlib import Path

os.environ["MLFLOW_ENABLE_TELEMETRY"] = "false"
import joblib
import mlflow
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from src.eda import ROOT, SOURCE, cohorts
from src.evaluate import LOCK, OUT, build, candidates, metrics, verify_policy
from src.monitoring import baseline, compare
from src.preprocessing import development

CONFIG = ROOT / "config/mlops.json"
STORE = ROOT / "models"
URI = "sqlite:///" + (STORE / "tracking.db").as_posix()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_release(folder):
    """Load only a trusted local release. The digest detects accidental corruption."""
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text())
    if "pipeline.joblib" not in manifest.get("sha256", {}):
        raise ValueError("Missing pipeline checksum")
    for name, expected in manifest["sha256"].items():
        if digest(folder / name) != expected:
            raise ValueError(f"Checksum mismatch for {name}")
    if manifest["policy"] != json.loads((folder / LOCK.name).read_text()):
        raise ValueError("Inconsistent release policy")
    return joblib.load(folder / "pipeline.joblib"), manifest


def run():
    config = json.loads(CONFIG.read_text())
    policy = json.loads(LOCK.read_text())
    verify_policy(policy, pd.read_csv(OUT / "validation_thresholds.csv"))
    X, y = development()
    _, held = cohorts()
    batch = held[X.columns]
    if not X.index.intersection(batch.index).empty:
        raise ValueError("Cohort overlap")
    mlflow.set_tracking_uri(URI)
    mlflow.set_registry_uri(URI)
    if mlflow.get_experiment_by_name(config["experiment"]) is None:
        mlflow.create_experiment(config["experiment"], artifact_location=(STORE / "artifacts").as_uri())
    mlflow.set_experiment(config["experiment"])
    common = dict(dataset_sha256=digest(SOURCE), seed=policy["seed"], training_rows=len(X))
    validation = pd.read_csv(OUT / "validation_models.csv").set_index("model")
    imported = {}
    for spec in candidates():
        name = spec["model"]
        with mlflow.start_run(run_name="validation-"+name, tags={"origin": "historical_oof"}) as record:
            imported[name] = record.info.run_id
            mlflow.log_params({**common, **spec, "folds": 5})
            mlflow.log_metrics(validation.loc[name].to_dict())
    logging.info("Imported %d validation records", len(imported))
    with mlflow.start_run(run_name="deployment-"+config["release"], tags={"origin": "fresh_fit"}) as record:
        version = config["release"] + "-" + record.info.run_id
        folder = STORE / version
        folder.mkdir()
        model = build(policy["spec"]).fit(X, y)
        mlflow.log_params({**common, **policy["spec"], "version": version,
                           "threshold": policy["threshold"], "python": platform.python_version()})
        mlflow.log_params({"estimator."+k: str(v) for k, v in model["model"].get_params().items()})
        joblib.dump(model, folder / "pipeline.joblib", compress=3)
        joblib.dump(model[:-1], folder / "preprocessing.joblib", compress=3)
        profile = baseline(X)
        (folder / "baseline.json").write_text(json.dumps(profile, indent=2))
        drift = compare(profile, batch, config)
        drift.to_csv(folder / "drift.csv", index=False)
        files = [CONFIG, LOCK, ROOT / "requirements-mlops.txt", OUT / "training_folds.csv",
                 OUT / "validation_models.csv", OUT / "validation_thresholds.csv"]
        for path in files:
            (folder / path.name).write_bytes(path.read_bytes())
        manifest = dict(version=version, run_id=record.info.run_id, policy=policy,
                        validation_runs=imported, inputs=list(X.columns), **common,
                        python=platform.python_version(),
                        source_hashes={f.name: digest(f) for f in (ROOT / "src").glob("*.py")},
                        sha256={f.name: digest(f) for f in folder.iterdir()})
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=2))
        restored, _ = load_release(folder)
        p = restored.predict_proba(batch)[:, 1].astype(float)
        np.testing.assert_array_equal(p, model.predict_proba(batch)[:, 1])
        prep = joblib.load(folder / "preprocessing.joblib")
        np.testing.assert_array_equal(prep.transform(batch), model[:-1].transform(batch))
        result = metrics(held.Churn.eq("Yes").astype(int), p, policy["threshold"])
        expected = pd.read_csv(OUT / "holdout_metrics.csv").set_index("policy").loc["locked"]
        np.testing.assert_allclose([result[k] for k in expected.index], expected, atol=1e-12, rtol=0)
        mlflow.log_metrics({"replay_"+k: v for k, v in result.items()})
        mlflow.log_metric("max_tv", drift.tv.max())
        mlflow.log_artifacts(str(folder), artifact_path="release")
        for source in (ROOT / "src").glob("*.py"):
            mlflow.log_artifact(str(source), artifact_path="source")
        logging.info("Verified release %s, max TV %.5f", version, drift.tv.max())
    pointer = STORE / (version + ".tmp")
    pointer.write_text(version)
    pointer.replace(STORE / "current.txt")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with threadpool_limits(limits=1):
        run()

