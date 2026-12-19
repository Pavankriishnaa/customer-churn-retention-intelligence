"""Build a read-only demo from the checksum-verified public sample."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from pydantic import ValidationError
from threadpoolctl import threadpool_limits

from api.schemas import Batch, Customer
from api.scoring import VALUE_FLOOR, score_customers
from dashboard.core import table
from scripts.prepare_data import restore
from src.business_analytics import prioritize
from src.data_validation import clean
from src.eda import split_accounts
from src.evaluate import LOCK, build, verify_policy
from src.feature_engineering import INPUTS


class Demo:
    def __init__(self):
        with TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.csv"
            restore(sample)
            frame = clean(pd.read_csv(sample, keep_default_na=False))
        dev, held = split_accounts(frame)
        policy = json.loads(LOCK.read_text())
        verify_policy(policy, table("validation_thresholds"))
        self.meta = {"version": "demo-ibm", "policy": policy}
        with threadpool_limits(limits=1):
            self.model = build(policy["spec"]).fit(dev[INPUTS], dev.Churn.eq("Yes").astype(int))
            probabilities = self.model.predict_proba(held[INPUTS])[:, 1]
        scores = prioritize(held[INPUTS], pd.Series(probabilities, index=held.index, dtype=float),
                            policy["threshold"], VALUE_FLOOR)
        self.data = held.join(scores, validate="one_to_one").reset_index(drop=True)
        # Match the CSV-backed dashboard's string grouping and numeric priorities.
        self.data["risk"] = self.data.risk.astype(str)
        self.data["priority"] = self.data.priority.astype(float)

    def snapshot(self):
        return self.data.copy()

    def api(self, path, body=None):
        policy = self.meta["policy"]
        if path == "model/info":
            return dict(version=self.meta["version"], threshold=policy["threshold"],
                        model=policy["spec"]["model"])
        try:
            if path == "explain":
                rows = [Customer.model_validate(body)]
            elif path == "predict/batch":
                rows = Batch.model_validate(body).customers
            else:
                raise ValueError("Unsupported demo operation.")
        except ValidationError as exc:
            indices = sorted({loc[1]+1 for err in exc.errors(include_input=False)
                              if len(loc := err["loc"]) > 1 and isinstance(loc[1], int)})
            hint = f" Check rows {indices[:10]}." if indices else ""
            raise ValueError("Check account values and service combinations." + hint) from None
        predictions = score_customers(self.model, self.meta, rows, full=path == "explain")
        output = [item.model_dump() for item in predictions]
        return output[0] if path == "explain" else output
