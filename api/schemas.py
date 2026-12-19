"""Public request and response contracts."""
from typing import Literal

import numpy as np

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.feature_engineering import ADDONS

YesNo = Literal["Yes", "No"]
Addon = Literal["Yes", "No", "No internet service"]
MAX_CHARGE = float(np.finfo(np.float32).max)  # XGBoost feature storage


class Customer(BaseModel):
    """One account without an identifier or churn outcome."""
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    tenure: int = Field(ge=0, le=2**63-1)
    MonthlyCharges: float = Field(ge=0, le=MAX_CHARGE)
    TotalCharges: float | None = Field(ge=0, le=MAX_CHARGE, description="Null only for zero tenure")
    gender: Literal["Female", "Male"]
    SeniorCitizen: int = Field(ge=0, le=1)
    Partner: YesNo
    Dependents: YesNo
    PhoneService: YesNo
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: Addon
    OnlineBackup: Addon
    DeviceProtection: Addon
    TechSupport: Addon
    StreamingTV: Addon
    StreamingMovies: Addon
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: YesNo
    PaymentMethod: Literal["Electronic check", "Mailed check", "Bank transfer (automatic)",
                           "Credit card (automatic)"]

    @model_validator(mode="after")
    def consistency(self):
        if self.TotalCharges is None and self.tenure != 0:
            raise ValueError("Missing total requires zero tenure")
        if (self.PhoneService == "No") != (self.MultipleLines == "No phone service"):
            raise ValueError("Inconsistent phone services")
        for field in ADDONS:
            if (self.InternetService == "No") != (getattr(self, field) == "No internet service"):
                raise ValueError("Inconsistent internet services")
        return self


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    customers: list[Customer] = Field(min_length=1, max_length=100)


class Issue(BaseModel):
    location: list[str | int]
    code: str


class InvalidRequest(BaseModel):
    detail: list[Issue]


class Effect(BaseModel):
    feature: str
    log_odds: float


class Prediction(BaseModel):
    version: str
    churn_probability: float = Field(ge=0, le=1)
    predicted_churn: bool
    risk_category: Literal["Low", "Medium", "High", "Critical"]
    expected_monthly_revenue_at_risk: float
    recommendations: list[str]
    base_log_odds: float
    contributions: list[Effect]
    other_log_odds: float

