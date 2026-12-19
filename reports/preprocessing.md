# Phase 6 · Feature engineering and preprocessing

## Decision

Keep both a 19-input baseline and an experimental version with six derived fields. Run the same folds for each. No classifier has been fitted. An engineered field can expose a useful nonlinear pattern to a simple estimator even though it comes from existing inputs. Predictive improvement requires a paired model comparison in Phase 7.

## Data boundary

The original hash-stratified split remains fixed. Development contains 4,139 retained and 1,495 churned accounts (26.54% churn, 2.77 retained per departure). The 1,409 reserved accounts do not enter preprocessing. The target is Yes = 1. IDs remain indexing metadata only. Inputs must already meet Phase 2 validation rules. Availability of tenure and billing information at a future scoring date remains unverified.

Within development, five stratified shuffled folds use seed 42. Each validation fold contains 299 churners and 827 or 828 retained accounts. Each training fold contains 1,196 churners and 3,311 or 3,312 retained accounts. Training-only price cuts and medians are in [fold diagnostics](metrics/preprocessing_folds.csv).

## Feature definitions

Field | Definition | Reason to investigate
---|---|---
TenureBand | 0–12, 13–24, 25–48, 49+ months | Different early and later account patterns
SpendBand | At or below training tertile 1, through tertile 2, or above | Nonlinear pricing effects
ServiceCount | Phone plus internet plus six subscribed add-ons, range 0–8 | Bundle breadth without counting multiple lines as a separate service
HistoricalMonthly | Total charges divided by positive months | Approximate past billing, not a transaction history
EarlyFlexible | Month-to-month and at most 12 months | Explicit contract and tenure interaction
HasProtection | Online security or device protection | Combined adoption indicator, with original eligibility fields retained

## Transformation order

1. Reject unexpected columns including IDs and target. Fit price boundaries on training rows. Compute ratios before imputation. Zero tenure yields an unknown historical average.
2. ColumnTransformer separates quantities from categories. SimpleImputer learns per-column training medians. Nine development totals are unknown. This pragmatic baseline keeps observations but may overstate spending for new accounts. Compare alternatives later.
3. StandardScaler learns numeric means and scales after imputation. Disable scaling with scale=False for tree comparisons. OneHotEncoder learns training categories including SeniorCitizen. An unseen level gives zeros for that field and should prompt a data review.
4. VarianceThreshold removes training constants only. All five real folds retained 46 baseline or 59 expanded columns. Full one-hot sets contain dependencies. No claim of independent predictors or optimal selection is made.
5. Compare natural prevalence, estimator-specific balanced weights and random oversampling separately. Weight each class by training size divided by twice its count. The weights are about 0.681 and 1.884. Oversampling repeats minority rows after preprocessing to match the training majority. It preserves service combinations but may overfit and distort probabilities. SMOTE was unnecessary. Keep validation proportions unchanged and later check calibration.

## What the diagnostics show

The [association table](metrics/feature_associations.csv) records marginal mutual information with churn on each validation fold, in natural log units. Zero population information means independence. Finite estimates depend on category count and sample size. These exploratory scores do not drive feature selection.

Field | Mean across five folds
---|---:
Contract (original reference) | 0.09942
TenureBand | 0.06304
ServiceCount | 0.06105
EarlyFlexible | 0.06009
SpendBand | 0.01537
HasProtection | 0.00611

HistoricalMonthly correlated 0.9962–0.9965 with MonthlyCharges on observed training pairs. It appears largely redundant. The other candidates show varying marginal associations. None establishes incremental predictive value. Keep the feature sets fixed for comparison and avoid interpreting validation diagnostics as independent evidence of future performance.

## Reproduction

Run from the project root with .venv active.

```powershell
uv pip install -r requirements-preprocessing.txt
python -m src.preprocessing
python -m unittest discover -s tests -v
python -m jupyter nbconvert --execute --to notebook notebooks/05_feature_engineering.ipynb --output-dir .venv
```

The module writes aggregate diagnostics only. For later training, create fresh build_pipeline or sampling_pipeline instances inside the cross-validation workflow. The sampling factory ends in a sampler for this phase's fit_resample check. Append an estimator before model training. Use class_weight="balanced" on compatible estimators for fold-local weighting. Never reuse a matrix fitted on all development accounts to cross-validate.
