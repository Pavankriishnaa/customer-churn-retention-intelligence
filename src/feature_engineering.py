"""Feature definitions for the validated Telco schema."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.utils.validation import check_is_fitted

from src.eda import FIELDS, NUM

INPUTS = NUM + FIELDS
ADDONS = ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport",
          "StreamingTV", "StreamingMovies"]
EXTRA_NUM = ["ServiceCount", "HistoricalMonthly"]
EXTRA_CAT = ["TenureBand", "SpendBand", "EarlyFlexible", "HasProtection"]


class TelcoFeatures(TransformerMixin, BaseEstimator):
    """Reject target/identifier columns and learn price boundaries only during fit."""

    def __init__(self, engineered=False):
        self.engineered = engineered

    def fit(self, X, y=None):
        self._check(X)
        self.feature_names_in_ = X.columns.to_numpy(copy=True)
        self.n_features_in_ = len(INPUTS)
        if self.engineered:
            self.cuts_ = X.MonthlyCharges.quantile([1/3, 2/3]).to_numpy()
        return self

    @staticmethod
    def _check(X):
        if not isinstance(X, pd.DataFrame) or not X.columns.is_unique or set(X) != set(INPUTS):
            raise ValueError("Expected exactly the 19 validated predictors")
        # Missing prices would otherwise fall through to High. Missing services
        # could silently change adoption counts before the encoder sees them.
        if X.drop(columns="TotalCharges").isna().any().any():
            raise ValueError("Only TotalCharges may be missing")
        if (X.TotalCharges.isna() & X.tenure.ne(0)).any():
            raise ValueError("Missing TotalCharges requires zero tenure")
        observed = X[NUM].fillna(0).to_numpy(dtype=float)
        if not np.isfinite(observed).all() or (observed < 0).any() or (X.tenure % 1 != 0).any():
            raise ValueError("Expected finite nonnegative charges and whole months")

    def transform(self, X):
        check_is_fitted(self, "feature_names_in_")
        self._check(X)
        out = X[INPUTS].copy()
        if self.engineered:
            # Count phone, internet and six add-ons. Multiple lines is a phone option.
            out["ServiceCount"] = (X[ADDONS].eq("Yes").sum(axis=1)
                                   + X.PhoneService.eq("Yes") + X.InternetService.ne("No"))
            out["HistoricalMonthly"] = X.TotalCharges / X.tenure.where(X.tenure > 0)
            out["TenureBand"] = pd.cut(X.tenure, [-1, 12, 24, 48, np.inf],
                                        labels=["0-12", "13-24", "25-48", "49+"]).astype(str)
            low, high = self.cuts_
            out["SpendBand"] = np.select([X.MonthlyCharges <= low, X.MonthlyCharges <= high],
                                         ["Low", "Middle"], default="High")
            out["EarlyFlexible"] = (X.tenure.le(12) & X.Contract.eq("Month-to-month")).astype(int)
            out["HasProtection"] = X[["OnlineSecurity", "DeviceProtection"]].eq("Yes").any(axis=1).astype(int)
        return out

    def get_feature_names_out(self, input_features=None):
        return np.asarray(INPUTS + (EXTRA_NUM + EXTRA_CAT if self.engineered else []), dtype=object)

