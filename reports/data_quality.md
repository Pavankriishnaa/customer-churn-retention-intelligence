# Telco data quality review

Source SHA-256 `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a`

Measure | Raw | Processed
---|---:|---:
Rows | 7043 | 7043
Columns | 21 | 21
Distinct account IDs | 7043 | 7043
Repeated IDs after first | 0 | 0
Repeated rows after first | 0 | 0
Repeated rows excluding ID after first | 22 | 22
Explicit nulls | 0 | 11
Blank strings | 11 | 0
Known cumulative charges | 7032 | 7032
Positive churn labels | 1869 | 1869

Field | Raw dtype | Processed dtype | Raw nulls | Raw blanks | Processed nulls
---|---|---|---:|---:|---:
customerID | str | str | 0 | 0 | 0
gender | str | str | 0 | 0 | 0
SeniorCitizen | int64 | int64 | 0 | 0 | 0
Partner | str | str | 0 | 0 | 0
Dependents | str | str | 0 | 0 | 0
tenure | int64 | int64 | 0 | 0 | 0
PhoneService | str | str | 0 | 0 | 0
MultipleLines | str | str | 0 | 0 | 0
InternetService | str | str | 0 | 0 | 0
OnlineSecurity | str | str | 0 | 0 | 0
OnlineBackup | str | str | 0 | 0 | 0
DeviceProtection | str | str | 0 | 0 | 0
TechSupport | str | str | 0 | 0 | 0
StreamingTV | str | str | 0 | 0 | 0
StreamingMovies | str | str | 0 | 0 | 0
Contract | str | str | 0 | 0 | 0
PaperlessBilling | str | str | 0 | 0 | 0
PaymentMethod | str | str | 0 | 0 | 0
MonthlyCharges | float64 | float64 | 0 | 0 | 0
TotalCharges | str | float64 | 0 | 11 | 11
Churn | str | str | 0 | 0 | 0

## Numeric screening

Both versions have the same observed values. Raw charges were parsed temporarily for comparison. Quartiles exclude missing values. Fences extend 1.5 interquartile ranges below Q1 and above Q3. They flag unusual values for review and do not determine validity.

Field | N | Min | Q1 | Q3 | Max | Lower fence | Upper fence | Flags before | Flags after
---|---:|---:|---:|---:|---:|---:|---:|---:|---:
tenure | 7043 | 0 | 9.0000 | 55.0000 | 72 | -60.0000 | 124.0000 | 0 | 0
MonthlyCharges | 7043 | 18.25 | 35.5000 | 89.8500 | 118.75 | -46.0250 | 171.3750 | 0 | 0
TotalCharges | 7032 | 18.8 | 401.4500 | 3794.7375 | 8684.8 | -4688.4813 | 8884.6688 | 0 | 0

## Decisions

- All missing cumulative charges occur at zero tenure. Billing timing is unknown. Empty CSV fields represent unknown amounts. Use the known count when reporting average charges.
- Different IDs can share all other recorded attributes. Keep each account.
- Both versions pass the snapshot category, service eligibility and ID checks. No service differs from declining an available add-on. SeniorCitizen is a binary category.
- Observed numbers are finite and nonnegative, with whole months of tenure. No clipping, row removal, imputation or fitted preprocessing. No labels informed cleaning.
