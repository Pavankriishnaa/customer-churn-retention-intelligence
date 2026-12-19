"""Local FastAPI service. No training or customer persistence at request time."""
import logging
import re
from contextlib import asynccontextmanager

import numpy as np
import pandas as pd
import xgboost as xgb
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from scipy.special import expit

from api.schemas import Batch, Customer, InvalidRequest, Prediction
from src.business_analytics import prioritize
from src.feature_engineering import INPUTS
from src.mlops import STORE, OUT, load_release

LOG = logging.getLogger("uvicorn.error")
# Frozen Phase 10 development quartile. No training data required by the API.
VALUE_FLOOR = 89.9875


@asynccontextmanager
async def lifespan(app):
    version = (STORE / "current.txt").read_text().strip()
    folder = (STORE / version).resolve()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-[a-f0-9]{32}", version) or folder.parent != STORE.resolve():
        raise RuntimeError("Invalid local release pointer")
    model, meta = load_release(folder)
    if (meta["version"] != version or meta["inputs"] != INPUTS
            or meta["policy"]["threshold"] != .23
            or meta["policy"]["spec"]["model"] != "XGBoost"
            or not isinstance(model["model"], xgb.XGBClassifier)
            or list(model.feature_names_in_) != INPUTS
            or list(model.classes_) != [0, 1]):
        raise RuntimeError("Release incompatible with the approved scoring contract")
    app.state.model = model
    app.state.meta = meta
    LOG.info("Loaded churn release %s", version)
    yield


app = FastAPI(title="Telco churn scoring", version="1.0.0", lifespan=lifespan,
              description="One-month exposure is illustrative. SHAP effects are signed log odds, "
                          "not causal effects. No identifiers or churn outcomes are accepted.")


@app.middleware("http")
async def safe_logging(request: Request, call_next):
    try:
        response = await call_next(request)
    except Exception as error:
        LOG.error("Request failed (%s)", type(error).__name__)
        response = JSONResponse({"detail": "Service error"}, status_code=500)
    route = request.scope.get("route")
    LOG.info("%s %s %s", request.method, getattr(route, "path", "unknown"), response.status_code)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    # Never echo submitted values, arbitrary extra keys or raw validation contexts.
    issues = []
    for error in exc.errors()[:10]:
        path = [v for v in error["loc"] if isinstance(v, int) or v in INPUTS + ["customers"]]
        issues.append({"location": path, "code": error["type"]})
    return JSONResponse({"detail": issues}, status_code=422)


def score(customers, full=False):
    model, meta = app.state.model, app.state.meta
    X = pd.DataFrame([c.model_dump() for c in customers], columns=INPUTS)
    X["TotalCharges"] = X.TotalCharges.astype(float)
    matrix = model[:-1].transform(X)
    tree = model["model"]
    p = pd.Series(tree.predict_proba(matrix)[:, 1], dtype=float)
    rows = prioritize(X, p, meta["policy"]["threshold"], VALUE_FLOOR).sort_index()
    # Native exact TreeSHAP includes the baseline as the last column.
    raw = tree.get_booster().predict(xgb.DMatrix(matrix, nthread=1), pred_contribs=True)
    names = [s.split("__", 1)[1].split("_", 1)[0] for s in model[:-1].get_feature_names_out()]
    grouped = pd.DataFrame(raw[:, :-1].astype(float), columns=names).T.groupby(level=0).sum().T
    if not np.allclose(expit(raw[:, -1]+grouped.sum(axis=1)), p, atol=1e-6, rtol=0):
        raise RuntimeError("Explanation mismatch")
    results = []
    for i, row in enumerate(rows.itertuples()):
        effects = grouped.iloc[i].sort_values(key=abs, ascending=False)
        shown = effects if full else effects.head(3)
        results.append(Prediction(
            version=meta["version"], churn_probability=row.probability,
            predicted_churn=row.eligible, risk_category=row.risk,
            expected_monthly_revenue_at_risk=row.expected_monthly_loss,
            recommendations=row.recommendations.split(" | "),
            base_log_odds=raw[i, -1], other_log_odds=effects.iloc[len(shown):].sum(),
            contributions=[dict(feature=k, log_odds=v) for k, v in shown.items()]))
    return results


@app.get("/health")
def health():
    """Readiness after release verification."""
    return {"status": "ready", "version": app.state.meta["version"]}


@app.get("/model/info")
def info():
    """Active model and decision policy."""
    meta = app.state.meta
    return dict(version=meta["version"], model=meta["policy"]["spec"]["model"],
                threshold=meta["policy"]["threshold"], inputs=meta["inputs"],
                risk_boundaries=[.10, .23, .60], high_value_floor=VALUE_FLOOR)


VALIDATION = {422: {"model": InvalidRequest}}


@app.post("/predict", responses=VALIDATION)
def predict(customer: Customer) -> Prediction:
    """Score one account and return the three largest grouped effects."""
    return score([customer])[0]


@app.post("/predict/batch", responses=VALIDATION)
def batch(payload: Batch) -> list[Prediction]:
    """Score 1–100 accounts in input order. Invalid rows reject the entire batch."""
    return score(payload.customers)


@app.post("/explain", responses=VALIDATION)
def explain(customer: Customer) -> Prediction:
    """Return all grouped SHAP effects. Apply sigmoid to baseline plus signed effects."""
    return score([customer], full=True)[0]


@app.get("/analytics/summary")
def summary():
    """Phase 10 historical evaluation cohort, independent of API traffic."""
    bands = pd.read_csv(OUT / "retention_bands.csv", usecols=[
        "risk", "accounts", "mean_score", "high_value", "eligible",
        "monthly_exposure", "expected_monthly_loss"])
    return dict(source="Phase 10 historical evaluation", accounts=int(bands.accounts.sum()),
                eligible=int(bands.eligible.sum()), monthly_billing=float(bands.monthly_exposure.sum()),
                expected_monthly_loss=float(bands.expected_monthly_loss.sum()),
                bands=bands.to_dict("records"))

