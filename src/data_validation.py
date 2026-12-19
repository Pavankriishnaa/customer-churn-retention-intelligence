"""Validate the IBM snapshot without learning rules from target relationships."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv"
OUTPUT = ROOT / "data/processed/telco_clean.csv"
REPORT = ROOT / "reports/data_quality.md"
NUMBERS = ["tenure", "MonthlyCharges", "TotalCharges"]
ADDONS = "OnlineSecurity OnlineBackup DeviceProtection TechSupport StreamingTV StreamingMovies".split()
BINARY = {"Yes", "No"}
DOMAINS = {
    **dict.fromkeys("Partner Dependents PhoneService PaperlessBilling Churn".split(), BINARY),
    "gender": {"Male", "Female"},
    "SeniorCitizen": {0, 1},
    "MultipleLines": BINARY | {"No phone service"},
    "InternetService": {"No", "DSL", "Fiber optic"},
    **dict.fromkeys(ADDONS, BINARY | {"No internet service"}),
    "Contract": {"Month-to-month", "One year", "Two year"},
    "PaymentMethod": {"Electronic check", "Mailed check", "Bank transfer (automatic)",
                      "Credit card (automatic)"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clean(raw):
    """Return a validated copy. Reject unexpected data instead of guessing."""
    expected = set(DOMAINS) | set(NUMBERS) | {"customerID"}
    require(not raw.empty and raw.columns.is_unique and set(raw) == expected, "Invalid schema")
    df = raw.copy()
    require(not df.duplicated().any(), "Duplicate row")
    ids = df.customerID.astype("string")
    require(ids.str.fullmatch(r"[0-9]{4}-[A-Z]{5}", na=False).all(), "Invalid customerID")
    require(ids.is_unique, "Repeated customerID")
    for name, allowed in DOMAINS.items():
        require(df[name].isin(allowed).all(), f"Unexpected category in {name}")

    phone_absent = df.PhoneService.eq("No")
    require(phone_absent.equals(df.MultipleLines.eq("No phone service")), "Phone mismatch")
    for name in ADDONS:
        require((df.InternetService.eq("No") == df[name].eq("No internet service")).all(),
                f"Internet mismatch in {name}")

    for name in NUMBERS:
        text = df[name].astype("string").str.strip()
        missing = text.isna() | text.eq("")
        if name == "tenure":
            # Parse whole months directly so a float cannot round or overflow the integer.
            require(text.str.fullmatch(r"[0-9]+(?:\.0+)?", na=False).all(), "Invalid tenure")
            months = text.str.split(".", regex=False).str[0].map(int)
            require(months.le(np.iinfo(np.int64).max).all(), "Tenure exceeds int64")
            df[name] = months.astype("int64")
            continue
        values = pd.to_numeric(text.mask(missing), errors="raise").astype("float64")
        if name == "TotalCharges":
            require(not (missing & df.tenure.ne(0)).any(), "Missing charges with positive tenure")
        else:
            require(not missing.any(), f"Missing {name}")
        observed = values.dropna()
        require(np.isfinite(observed).all() and observed.ge(0).all(), f"Invalid {name}")
        df[name] = values
    return df


def quality_report(raw, df, digest):
    lines = [
        "# Telco data quality review", "", f"Source SHA-256 `{digest}`", "",
        "Measure | Raw | Processed", "---|---:|---:",
    ]
    checks = {
        "Rows": len,
        "Columns": lambda d: len(d.columns),
        "Distinct account IDs": lambda d: d.customerID.nunique(),
        "Repeated IDs after first": lambda d: d.customerID.duplicated().sum(),
        "Repeated rows after first": lambda d: d.duplicated().sum(),
        "Repeated rows excluding ID after first": lambda d: d.drop(columns="customerID").duplicated().sum(),
        "Explicit nulls": lambda d: d.isna().sum().sum(),
        "Blank strings": lambda d: d.apply(lambda s: s.astype("string").str.strip().eq("").sum()).sum(),
        "Known cumulative charges": lambda d: pd.to_numeric(d.TotalCharges, errors="coerce").count(),
        "Positive churn labels": lambda d: d.Churn.eq("Yes").sum(),
    }
    for name, check in checks.items():
        lines.append(f"{name} | {check(raw)} | {check(df)}")
    lines += ["", "Field | Raw dtype | Processed dtype | Raw nulls | Raw blanks | Processed nulls",
              "---|---|---|---:|---:|---:"]
    for name in raw:
        s = raw[name]
        blanks = s.astype("string").str.strip().eq("").sum()
        lines.append(f"{name} | {s.dtype} | {df[name].dtype} | {s.isna().sum()} | "
                     f"{blanks} | {df[name].isna().sum()}")
    lines += [
        "", "## Numeric screening", "",
        "Both versions have the same observed values. Raw charges were parsed temporarily for comparison. "
        "Quartiles exclude missing values. Fences extend 1.5 interquartile ranges below Q1 and above Q3. "
        "They flag unusual values for review and do not determine validity.", "",
        "Field | N | Min | Q1 | Q3 | Max | Lower fence | Upper fence | Flags before | Flags after",
        "---|---:|---:|---:|---:|---:|---:|---:|---:|---:",
    ]
    for name in NUMBERS:
        s = df[name].dropna()
        q1, q3 = s.quantile([.25, .75])
        gap = 1.5 * (q3 - q1)
        low, high = q1 - gap, q3 + gap
        before = pd.to_numeric(raw[name], errors="coerce").dropna()
        lines.append(f"{name} | {len(s)} | {s.min()} | {q1:.4f} | {q3:.4f} | {s.max()} | "
                     f"{low:.4f} | {high:.4f} | {(~before.between(low, high)).sum()} | "
                     f"{(~s.between(low, high)).sum()}")
    lines += [
        "", "## Decisions", "",
        "- All missing cumulative charges occur at zero tenure. Billing timing is unknown. "
        "Empty CSV fields represent unknown amounts. Use the known count when reporting average charges.",
        "- Different IDs can share all other recorded attributes. Keep each account.",
        "- Both versions pass the snapshot category, service eligibility and ID checks. "
        "No service differs from declining an available add-on. SeniorCitizen is a binary category.",
        "- Observed numbers are finite and nonnegative, with whole months of tenure. "
        "No clipping, row removal, imputation or fitted preprocessing. No labels informed cleaning.",
    ]
    return "\n".join(lines) + "\n"


def main():
    import hashlib

    digest = hashlib.sha256(RAW.read_bytes()).hexdigest()
    raw = pd.read_csv(RAW, keep_default_na=False)
    df = clean(raw)
    pd.testing.assert_frame_equal(clean(df), df)
    for path in (OUTPUT, REPORT):
        path.parent.mkdir(parents=True, exist_ok=True)
    report = quality_report(raw, df, digest)
    # Never replace an existing file with different contents.
    # Retain the original Windows snapshot digest on Linux runners too.
    for path, content in [(OUTPUT, df.to_csv(index=False, lineterminator="\r\n")), (REPORT, report)]:
        if path.exists():
            require(path.read_text(encoding="utf-8").splitlines() == content.splitlines(),
                    f"Existing file differs: {path}")
        else:
            with path.open("x", encoding="utf-8", newline="") as stream:
                stream.write(content)
    pd.testing.assert_frame_equal(pd.read_csv(OUTPUT), df, check_exact=True)
    print(f"Verified {len(df)} rows. See {REPORT}")


if __name__ == "__main__":
    main()

