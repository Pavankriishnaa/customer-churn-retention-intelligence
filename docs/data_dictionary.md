# IBM Telco data dictionary

All 21 names verified against the original CSV. Logical roles can differ from pandas storage types. Check service eligibility before interpreting an absent add-on.

Field | Role | Meaning
---|---|---
customerID | Identifier | Account key, exclude from modeling
gender | Categorical | Recorded gender
SeniorCitizen | Categorical | Senior status indicator, even if encoded numerically
Partner | Categorical | Has a partner
Dependents | Categorical | Has dependents
tenure | Numerical | Months with provider
PhoneService | Categorical | Phone subscription
MultipleLines | Categorical | Multiple phone lines
InternetService | Categorical | Internet connection type or absence
OnlineSecurity | Categorical | Online security subscription
OnlineBackup | Categorical | Backup subscription
DeviceProtection | Categorical | Device coverage
TechSupport | Categorical | Support subscription
StreamingTV | Categorical | TV streaming subscription
StreamingMovies | Categorical | Movie streaming subscription
Contract | Categorical | Agreement duration
PaperlessBilling | Categorical | Uses electronic bills
PaymentMethod | Categorical | Bill payment channel
MonthlyCharges | Numerical | Recurring monthly charge
TotalCharges | Numerical | Cumulative billed amount, inspect text and blanks
Churn | Binary target | Whether customer left during the recorded period

## Input rules

The API requires all fields except customerID and Churn, which it rejects. Churn maps Yes to 1 and No to 0 during fitting. SeniorCitizen uses 0 or 1. Gender has Female and Male in this snapshot. Partner, Dependents, PhoneService and PaperlessBilling use Yes or No. MultipleLines also permits No phone service only when PhoneService is No.

InternetService accepts DSL, Fiber optic or No. Each of the six add-ons from OnlineSecurity through StreamingMovies uses Yes or No for internet subscribers and No internet service otherwise. Contract accepts Month-to-month, One year or Two year. PaymentMethod accepts Electronic check, Mailed check, Bank transfer (automatic) or Credit card (automatic).

Tenure is whole nonnegative months. Charges are finite nonnegative amounts in unspecified currency units. Only TotalCharges may be null, and only at zero tenure. Do not replace missing totals with zero. See [request schema](../api/schemas.py).

## Engineered predictors

| Name | Calculation |
|---|---|
| ServiceCount | Phone subscription plus internet subscription plus count of six subscribed add-ons, from 0 to 8 |
| HistoricalMonthly | TotalCharges divided by positive tenure, otherwise missing |
| TenureBand | 0–12, 13–24, 25–48 or 49+ months |
| SpendBand | Low, Middle or High using training monthly-charge tertiles, with equality placed in the lower band |
| EarlyFlexible | 1 for tenure up to 12 months with month-to-month contract, otherwise 0 |
| HasProtection | 1 for online security, device protection or both, otherwise 0 |

## Local retention export

| Field | Definition |
|---|---|
| customerID | Local join key excluded from prediction downloads |
| probability | Estimated churn score from the positive class |
| risk | Low below 0.10, Medium from 0.10, High from 0.23, Critical from 0.60 |
| monthly_revenue_at_risk | One full monthly charge before probability weighting |
| expected_monthly_loss | Probability multiplied by the charge, assuming a one-month horizon |
| high_value | Monthly charge at least 89.9875, the development upper quartile |
| eligible | Probability at least 0.23 |
| priority | Eligible rank by descending expected loss, breaking ties by account key. Blank otherwise |
| recommendations | Suggested reviews separated by a vertical bar, or monitoring only |

These are reporting outputs. Exclude them from future model inputs. [Feature code](../src/feature_engineering.py) · [Retention rules](../src/business_analytics.py)

