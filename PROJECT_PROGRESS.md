# Phase 1 complete · 

Verified local Git root, Python 3.11.15 environment, pandas 3.1.2, Notebook 7.7.0 and 93 compatible packages. Created README.md, requirements.txt, .gitignore, docs/data_dictionary.md, notebooks/01_data_understanding.ipynb, src/__init__.py and directory placeholders. Later modules are deferred to their phases.

## Execution record

- Get-ChildItem -Force -Recurse, py -0p, python --version, git --version and git rev-parse --show-toplevel found an empty folder under a home repository and default Python 3.14.11.
- git init succeeded with elevated access. After cache permission errors, uv venv --cache-dir .uv-cache --python 3.11 .venv and uv pip install --cache-dir .uv-cache pandas notebook ipykernel isolated dependencies. Used uv pip freeze and uv pip check.
- Python zipfile read the single named CSV from archive.zip into data/raw with exclusive creation. SHA-256 88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a.
- Validated with nbformat and executed all cells. With the environment active, python -m jupyter nbconvert --execute --to notebook notebooks/01_data_understanding.ipynb --output-dir .venv produced a local copy. Windows reported a selector fallback and unencrypted kernel transport warning. Keep the kernel local.

## Results

7,043 rows, 21 matching fields, 7,043 unique IDs, zero repeated rows. Yes 1,869 (26.54%), No 5,174 (73.46%). pandas inferred 18 strings, two integers and one float. No detected nulls. All 11 whitespace-only TotalCharges entries had zero tenure in a separate check. Billing timing is one possible explanation. No cleaning performed.

## Interview practice

1. Why check IDs separately? Different rows may still describe one customer.
2. Why did isnull miss blanks? Spaces are valid strings. Strip whitespace and compare with an empty string.
3. Why is SeniorCitizen categorical? Its integers encode membership, not age.
4. Why exclude customerID? A unique key can encourage memorization and conveys no established risk factor.
5. Why can accuracy mislead? Always predicting No would score 73.46% while missing every churner.

## Exercises

1. Recalculate the Yes share from counts and compare with normalized value_counts.
2. Use a whitespace mask and inspect tenure for the matching rows.
3. Compare describe() with describe(include="all") and explain which statistics apply to strings.

## Independent Phase 1 review ·            

**Passed for the supplied snapshot.** This verifies local reproducibility with the installed environment. A fresh install on another machine and independent authentication of the Kaggle source were outside this check.

### File and execution audit

- Reviewed README.md, docs/data_dictionary.md, this log, requirements.txt, .gitignore, the notebook and scaffold. All 21 dictionary names match the CSV header in order. The package initializer and 10 directory placeholders contain no implementation. Git has a local project root. Files remain uncommitted. Git check-ignore confirmed the raw CSV, ZIP, environment, cache and .env are ignored.
- Compared every pinned version with importlib.metadata. All 93 matched and uv pip check passed. pandas, notebook and ipykernel were the direct install choices. The remaining packages support these tools. The freeze reflects this Windows environment.
- Checked archive.zip with zipfile. Its sole member matches the extracted CSV byte for byte and the recorded hash. An independent csv.reader pass confirmed 21 fields per row, label counts, unique keys and rows, and no other blank fields.
- With the virtual environment active, ran python -m jupyter nbconvert --execute --to notebook notebooks/01_data_understanding.ipynb --output phase1-review --output-dir .venv. Validated the source and both runs with nbformat. All four code cells ran in order without errors. Combined plain-text outputs matched the previous run exactly. Jupyter grouped adjacent print statements differently. Neither executed file contained any actual customer ID. The same Windows and transport warnings appeared.
- The source notebook has no saved outputs. Running and saving it in place can add customer-level previews to Git. Clear outputs before committing. Copies under .venv are disposable.

### What the evidence supports

One row per observed customer key. There are 16 categorical predictors and 3 numerical candidates, plus the key and target. These are logical roles. SeniorCitizen uses 0 and 1 as categories. TotalCharges loaded as text, so describe(include="all") gives string frequencies for it, not a mean. Every nonblank charge parsed numerically in the independent check.

All 11 blank charges contain exactly one space. They coincide exactly with the 11 zero-tenure rows. The notebook counts blanks and conversion failures. To reproduce the separate tenure check after loading df, run the following read-only expression.

```python
blank = df["TotalCharges"].astype("string").str.strip().eq("")
display(pd.crosstab(df["tenure"].eq(0), blank))
```

The temporary numeric conversion flags parsing failures without changing df. A zero balance would be an assumption. The source does not explain billing timing.

### Scope and leakage review

- No learned transformations, feature selection, model fitting or threshold decisions occurred. Full-file counts describe this snapshot. They are not a held-out performance estimate.
- No explicit observation dates or future label window are available in these columns. Before modeling, establish when features would be available, especially cumulative charges and tenure. Exclude the key and label from predictors. Reserve evaluation data before using label relationships to choose features or rules. Fit learned transformations inside training folds.
- The reference shape and hash are displayed, not enforced. The notebook checks column names and binary labels. ID uniqueness and row count were verified manually for this version. A different file needs a new review.
- Outreach capacity, intervention costs and a forecast horizon are unspecified. The README defines evaluation goals, not numerical business targets. A risk score alone cannot establish who will benefit from outreach.

## Phase 2 complete · Data cleaning and validation

Created src/data_validation.py, notebooks/02_data_cleaning.ipynb, tests/test_data_validation.py, data/processed/telco_clean.csv and [the before-and-after report](reports/data_quality.md). The CSV is ignored by Git. No additional installations were needed.

### Verification

From the project root with .venv active, ran

```powershell
python -m src.data_validation
python -m unittest discover -s tests -v
python -m jupyter nbconvert --execute --to notebook notebooks/02_data_cleaning.ipynb --output-dir .venv
git check-ignore data/processed/telco_clean.csv
```

All four test groups passed, including 13 invalid field cases and two structural failures. All three notebook code cells executed successfully and nbformat validated the local copy. The Windows selector and kernel transport warnings recurred. Keep execution local. The source checksum matched Phase 1. Exact CSV reload and repeat cleaning checks passed. The writer refuses to replace differing files.

### Findings and decisions

- All 7,043 accounts, 21 fields and 1,869 positive labels remain. No repeated IDs or complete rows. The 22 additional rows matching earlier profiles apart from ID represent distinct keys.
- pandas preserved source strings on import. Stripping exposed 11 blank TotalCharges at zero tenure. Numeric conversion preserved all 7,032 observed amounts exactly. All other fields matched. Empty processed fields load as NaN with standard pandas defaults. The billing explanation remains unknown.
- No unexpected categories, service conflicts, malformed IDs or invalid observed numbers under the documented snapshot rules. NumPy checks finiteness. No 1.5 IQR flags across the three numerical fields. Descriptive fences did not alter the data. No fitted transformations or target-based decisions.
- Standard-library unittest runs checks without adding dependencies. A new source version needs review of the pinned checksum and snapshot-specific domains.

### Interview practice

1. Why keep missing charges? No billing evidence establishes a zero balance.
2. Why keep matching profiles? Different account keys can share recorded attributes.
3. Why reject malformed numeric text? Silently coercing it would hide a different data problem.
4. What is idempotence? Repeating the cleaning operation produces the same table.
5. Why avoid median imputation here? It changes the observed distribution and a full-sample median would leak evaluation data into training.

### Exercises

1. Compare len(df) and df.TotalCharges.count() and explain their denominators.
2. Recreate the zero-tenure versus missing-charge cross-tab after CSV reload.
3. Calculate the monthly charge fences from Q1 and Q3 and compare with the report.

### Phase 2 independent review · Passed after correction

- Reviewed the cleaning module, tests, notebook, processed CSV and report against the Phase 2 requirements. The original four tests passed. An additional boundary check reproduced a defect. Converting 9223372036854775808 months through float64 to int64 produced a negative value. Updated src/data_validation.py to parse whole months directly and check the integer range. This snapshot contains only 0–72 months.
- Added conversion and label-independence tests in tests/test_data_validation.py. Repeated python -m unittest discover -s tests -v and python -m src.data_validation. All six tests passed. Re-executed all three notebook code cells in a fresh kernel with nbclient and validated with nbformat. Displayed Markdown matched reports/data_quality.md. The same nonfatal Windows and transport warnings appeared.
- Compared the raw CSV byte for byte with the ZIP member. Used Python csv and Decimal independently to compare all 7,043 rows in order. Every ID, label, other field and observed amount was preserved. Only the 11 single-space charges became empty fields. Processed SHA-256 remained 489d91f67094e9da6d4333eec170fd7ae1f65b74e8942c6ab0c7527fbea4362e.
- Verified 7,021 distinct rows excluding ID, leaving 22 repeats across distinct keys. Retention is justified. Recomputed inclusive quartiles and fences independently. Zero flags in each numeric field. These screens cannot establish that every amount is correct.
- Flipping every valid churn label left all cleaned predictors identical. No fitted statistics or label-driven row selection found. Missing charges remain unknown pending billing evidence. The observed ID format and allowed categories are snapshot checks and require review for new sources.
- All requested Phase 2 areas covered. No Phase 3 work performed.

### Pending

## Phase 3 complete · Exploratory analysis

Created [the illustrated report](reports/eda.md), notebooks/03_exploratory_analysis.ipynb, src/eda.py, tests/test_eda.py, requirements-eda.txt (full Windows environment), eight PNGs and an offline Plotly selector under reports/figures plus five eda_*.csv tables under reports/metrics.

### Reproduce

With .venv active in the project root, use the Phase 3 dependency snapshot. The original requirements.txt remains available for the earlier phases.

```powershell
uv pip install -r requirements-eda.txt
uv pip check
python -m src.eda
python -m unittest discover -s tests
python -m jupyter nbconvert --execute --to notebook notebooks/03_exploratory_analysis.ipynb --output-dir .venv
```

Installed matplotlib, seaborn and plotly with uv after sandbox DNS failed. Used uv pip freeze for the snapshot. All 103 packages passed compatibility checks. Replaced deprecated pandas verify_integrity with an explicit uniqueness check. All nine tests passed, including three EDA checks covering split consistency, all 43 category levels and 12 joint cells. All three code cells executed. Validated the notebook and eight embedded figures, reviewed PNG previews and checked all 16 serialized Plotly frames. Browser interactions were not manually verified. Local kernel warnings persisted.

### Decisions and results

- Reserved 1,409 accounts before label-based comparisons. Within each label, rank SHA-256 hashes of 42 plus a colon and the ID and reserve the first rounded 20%. Reuse src.eda.cohorts() in Phase 6 without drawing another test set. Earlier phases covered full-file quality and prevalence. This holdout does not establish future performance.
- Of 5,634 development accounts, 1,495 churned (26.54%). Nine totals are missing. Use 5,625 observed values for total-charge analyses. The source checksum guards the snapshot-specific interpretations. Revisit the written observations if changing the split.
- Month-to-month churn was highest in every tenure band. In months 0–12 it reached 817/1,578 (51.77%). Test onboarding as a hypothesis. Segment selection and survivorship can affect comparisons.
- See the report for each question, chart rationale, observed result, interpretation and possible action. No formal significance tests, predictive features or training performed.

### Five interview questions

1. Why reserve accounts early? Label patterns can influence later feature decisions and bias evaluation.
2. Why show rates and counts? Rates normalize group size while counts reveal the evidence behind them.
3. Why can box plots show dots after Phase 2 flagged none? Each churn group has different quartiles and fences.
4. Why can monthly charges be higher but lifetime totals lower? Shorter tenure leaves fewer billing periods.
5. Does lower churn among support subscribers prove support prevents churn? No. Selection and plan differences could explain the association. Test an offer with randomized assignment.

### Practice

1. Recreate the contract rates from the segment CSV using left divided by n.
2. Compare monthly and two-year contracts within each tenure band. Explain the uncertainty of zero out of 57.
3. Use the Plotly selector to compare payment and paperless billing groups. List two plausible confounders.

### Pending

### Phase 3 independent review · Passed after display correction

- Reviewed src/eda.py, tests/test_eda.py, the notebook, report, figures and exports. Verified all 103 Phase 3 pins against installed versions and ran uv pip check. The nine report sections each include a question, chart rationale, observation, interpretation and possible action.
- Read the original ZIP with csv.DictReader. Independently sorted SHA-256 digests by label to reconstruct the split. Exact membership agreed for both groups. Added a holdout membership fingerprint test to catch accidental reassignment even at constant sample sizes. All 10 tests passed with python -m unittest discover -s tests.
- Independently checked all five CSVs using direct counts and Python statistics, including 43 category levels, 12 joint cells, numeric summaries overall and by churn, and all pairwise correlations. No numerical discrepancies. Confirmed 817 of 1,578 (51.77%) for month-to-month at 0–12 months. This is the observed fraction within a tenure band, not a prospective first-year churn probability.
- Fixed the unlabeled Plotly hover category and replaced numeric senior codes with descriptive display labels in src/eda.py. Re-executed the notebook with nbconvert, validated with nbformat and matched all eight embedded figures byte for byte against the reviewed PNGs. Exercised all 16 dropdown options in headless Chrome and verified a senior-status tooltip. This resolves the prior interaction verification gap. Local Jupyter warnings persisted.
- No holdout-based segment estimates, learned transformations or model selection found. Earlier full-file validation and overall prevalence are documented. Reuse the same holdout and treat this as a snapshot split. Report prose contains fixed observations for this version and must be rechecked if the source or split changes. No missing Phase 3 deliverables identified.

## Phase 4 complete · Statistical analysis

Created [the statistical report](reports/statistical_analysis.md), src/statistical_analysis.py, notebooks/04_statistical_analysis.ipynb, tests/test_statistics.py, requirements-stats.txt and four reports/metrics/stats_*.csv exports for descriptive statistics, distributions, intervals and hypothesis tests.

### Execution and verification

Installed SciPy 1.17.1 for tests and statsmodels 0.15.0 for confidence intervals and Holm adjustment after retrying a sandbox DNS failure. All 109 installed packages passed compatibility checks. Commands with .venv active included

```powershell
uv pip install --cache-dir .uv-cache scipy statsmodels
uv pip check --cache-dir .uv-cache
uv pip freeze --cache-dir .uv-cache | Set-Content requirements-stats.txt -Encoding ascii
python -m jupyter nbconvert --execute --to notebook notebooks/04_statistical_analysis.ipynb --output-dir .venv
python -m unittest discover -s tests
```

Use uv pip install -r requirements-stats.txt to restore this environment. The notebook calls run() to generate the outputs. The executed copy passed nbformat checks and its report matched the saved Markdown. All four empirical probability columns summed to one within their fields. The local Jupyter warnings persisted. A test accessed the Series skew method instead of the named field. Explicit bracket indexing resolved this. All 15 tests passed, including five new checks covering moments, test statistics, intervals, ranks and Holm adjustment.

### Decisions and findings

Used the same 5,634 development accounts, with 5,625 observed cumulative charges. No analysis of reserved records. Six of seven exploratory tests passed the Holm-adjusted 5% threshold. Contract V was 0.412 and recorded gender V was 0.006 (adjusted p 0.6473). Monthly charges averaged 12.50 units higher for churned accounts (nominal 95% interval 10.92 to 14.08). Tenure ranks were lower for churned accounts. The contract-group charge rank effect was tiny despite adjusted p 0.0168. These findings do not establish causality. The earlier EDA informed question selection. The Wilson interval is a binomial illustration because stratification fixed class counts.

### Interview questions

1. Why Welch? It allows unequal variances and compares means across two independent groups.
2. What is a p-value? Under the null and assumptions, the probability of a result at least as extreme as observed.
3. Why adjust for multiple tests? Testing more questions increases opportunities for false positives. Holm controls the family-wise error rate for the specified tests under valid p-values.
4. Why report effect size? A large sample can detect a difference too small to justify business action.
5. Does failure to reject imply equality? No. Demonstrating practical equivalence would require an explicit tolerance and appropriate analysis.

### Exercises

1. Recover the charge difference using the two group means and explain its sign.
2. Sort the seven raw p-values and reproduce the first two Holm-adjusted values.
3. Compare the mean and median of cumulative charges and explain the sign of skewness.

### Pending

### Independent Phase 4 review · Passed after validation improvements

- Reconstructed the development cohort directly from archive.zip using within-label hash ordering. Exact ID membership matched, with no overlap with the 1,409 reserved accounts. All seven comparisons use 5,634 accounts. The nine unavailable cumulative amounts affect only descriptive results. No model fitting, learned preprocessing or holdout-based analysis detected.
- Rechecked four CSV exports. All 6,852 empirical frequency rows, probabilities, modes, percentiles and moments agreed with independent calculations. Verified both intervals against SciPy and all test statistics, effects and Holm decisions. Added reference-tail checks using closed-form chi-square tails, the tie- and continuity-corrected normal approximation for U and incomplete beta formulas for t and correlation tests. All seven raw p-values agreed within relative tolerance 1e-9 with no absolute tolerance.
- Updated src/statistical_analysis.py to reject missing categories, nonfinite numeric test inputs, unexpected group counts and undefined results. Otherwise a contingency table could drop records while the effect denominator retained them. No affected records in this snapshot. Clarified correlation assumptions and two-sided tests in the regenerated report. Added two regression tests in tests/test_statistics.py.
- Re-executed notebooks/04_statistical_analysis.ipynb with nbconvert into .venv/phase4-review.ipynb. All three code cells ran, nbformat validated the notebook and its report matched reports/statistical_analysis.md. All seven sections include hypotheses, rationale, assumptions, results, interpretation and action. Verified 109 dependency pins and uv pip check. All 17 tests passed with python -m unittest discover -s tests -v. The earlier local Jupyter warnings remain. A temporary audit reader raised a pandas deprecation warning for float_precision.
- Six Holm-adjusted decisions remain significant at 5%. The rank effect across contracts is tiny despite adjusted p 0.0168. Gender p 0.6473 does not prove equality. The Wilson interval is illustrative given fixed class counts. Correlation reference probabilities are approximate here. Independence across households, population representativeness and causal effects remain unverified. Holm cannot resolve post-EDA selection. No missing Phase 4 requirements identified.

## Phase 5 complete · SQL business analytics

Created sql/schema.sql, sql/analysis_queries.sql, src/local_postgres.py, src/sql_analytics.py, tests/test_sql_analytics.py, requirements-sql.txt, [SQL findings and reproduction guide](reports/sql_analytics.md) and eight reports/metrics/sql_*.csv exports. Updated .gitignore to exclude .localpg including local credentials. No system service configuration changed.

### Execution

Installed SQLAlchemy 2.1.10 and psycopg binary 3.3.10 using uv after a network retry. Used uv pip freeze and uv pip check (112 compatible packages). Ran python -m src.sql_analytics with a dedicated PostgreSQL 18.4 cluster. A standalone sandbox startup ended with its command, so the runner now handles startup and shutdown together. Failed inserts rolled back. Fixed StreamingTV acronym mapping and explicit NUMERIC binding. The initial local failure printed sample bound rows. Enabled SQLAlchemy parameter hiding. Keep local diagnostic output private.

Verified every record on database reload, including 11 null totals. Second successful run reused persisted tables. Snapshot totals matched 7,043 accounts and 1,869 departures. All seven development analyses exclude the holdout. Historical monthly charges associated with 1,495 departures were 110,574.95. All eight outputs reconciled with Pandas. python -m unittest discover -s tests passed 20 tests, including three new export and partition checks. Server stopped cleanly. See the report for thresholds, assumptions and SQL techniques.

### Interview questions

1. Why use NUMERIC for money? It preserves exact decimal amounts at a declared scale.
2. How do WHERE and HAVING differ? WHERE filters input rows. HAVING filters aggregated groups.
3. Why keep the cohort key separate? It represents experimental membership and does not belong among customer predictors.
4. Why DENSE_RANK? It gives ties the same rank without skipping subsequent ranks.
5. Why check SQL against Pandas? Independent denominators and cent calculations catch join, null and rounding mistakes.

### Practice

1. Recompute the month-to-month share of billing associated with departures.
2. Compare service adoption denominators with and without the internet eligibility filter.
3. Compare the percentile cutoff with a strict top-10% row limit and explain the effect of ties.

### Pending

### Phase 5 independent review · Passed after validation improvements

- Inspected PostgreSQL 18.4 catalog metadata, both tables, the foreign key, checks and development view before rerunning the loader. Verified NUMERIC(12,2) charge columns and nullable totals. Six rollback-only probes correctly rejected duplicate IDs, orphan assignments, invalid cohort labels, negative monthly charges, unknown totals at positive tenure and a null churn label. No probe changes persisted.
- Verified exact development view membership against the pinned split. The snapshot query uses only previously disclosed full-file totals. All seven business queries use the 5,634 development accounts. No reserved accounts in the view, customer keys in exports or fitted transformations. The view scopes queries and is not an access-control boundary.
- Re-executed all SQL through the project runner. Persisted records matched the prepared frames and all eight CSV checksums were unchanged. Independently reconstructed the split from archive.zip with hashlib and recalculated all 31 output rows using csv and Decimal. Counts, rates, ranks, billing totals and eligibility denominators matched. The inclusive 103.10 cutoff yields 566 accounts, 138 departures and 61,372.00 monthly charges. The 110,574.95 associated with all departures is historical billing, not recoverable loss.
- Fixed coverage gaps in src/sql_analytics.py and tests/test_sql_analytics.py. Require exactly one row per summary, exact tenure labels and complete unique retention keys. Previously repeated valid retention rows could hide omitted groups. Existing exports were correct. All 21 tests passed via python -m unittest discover -s tests. Live database probes were separate from the automated export suite.
- Verified 112 dependency pins and uv pip check. Confirmed loopback binding, Git exclusions for local credentials, logs and cluster files, and clean shutdown. Keep the local password and logs private. All Phase 5 requirements covered. No Phase 6 work performed.

## Phase 6 complete · Feature engineering and preprocessing

Created src/feature_engineering.py, src/preprocessing.py, notebooks/05_feature_engineering.ipynb (the fifth notebook since SQL used scripts), tests/test_preprocessing.py, requirements-preprocessing.txt, [the methods report](reports/preprocessing.md), reports/metrics/preprocessing_folds.csv and reports/metrics/feature_associations.csv.

### Execution and verification

Installed scikit-learn 1.9.1 and imbalanced-learn 0.14.2 with uv after a sandbox DNS retry. Verified 118 compatible packages with uv pip check and froze the environment. The first sampler rejected a nested sklearn pipeline. Flattening the intermediate steps resolved it. Ran python -m src.preprocessing, python -m unittest discover -s tests and nbconvert as shown in the report. All 27 tests passed including six new preprocessing tests. Three notebook code cells executed and nbformat validation passed. Five fold summaries and 30 association rows were saved. Existing Windows selector and local kernel transport warnings recurred.

### Decisions

Reused the original 5,634 development accounts and kept 1,409 reserved. Each validation fold had 299 positives. Training-only median totals ranged from 1,387.40 to 1,436.95. All fold outputs were finite with 46 baseline and 59 expanded columns. Candidate features remain experimental. Historical monthly spending tracked monthly charges closely (r approximately 0.996). See report for marginal association results. Compared training distributions under balanced weights and duplicate-only oversampling. No estimator, predictive score or winner yet. Check incremental performance with identical folds in Phase 7.

### Interview questions

1. Why fit within folds? Validation observations must not influence imputation, category vocabularies, scaling or selection.
2. Why one-hot encode SeniorCitizen? Its integer codes represent membership rather than age.
3. Why protect zero tenure? Dividing by zero is undefined and a fabricated zero charge would change the business meaning.
4. Why use duplicate-only oversampling here? It preserves valid mixed service combinations. Repetition can still encourage overfitting.
5. Does high mutual information prove a feature helps? No. It may duplicate existing signals. Compare paired validation scores later.

### Practice

1. Recalculate balanced weights from fold one and verify equal weighted class totals.
2. Compare training tertiles and imputation medians across all five folds.
3. Inspect output names with scaling enabled and disabled and explain which values change.

### Pending

### Phase 6 independent review · Passed after validation improvements

- Reviewed src/feature_engineering.py, src/preprocessing.py, the notebook, report, dependencies and tests. Added checks for missing required inputs, unknown totals with positive tenure, negative or nonfinite numbers, fractional months, duplicate keys and misaligned fold targets. Previously a missing price could be labeled High and a shuffled target could silently assign the wrong labels. Neither occurred in this snapshot. The transformer now records the actual incoming column order while returning canonical output order.
- Added three regression test groups in tests/test_preprocessing.py. Verified fold-specific medians, scaler means and scales, encoder categories, spending boundaries, input ordering and invalid values. Ran python -m unittest discover -s tests. All 30 tests passed. All 118 versions matched requirements-preprocessing.txt and uv pip check passed.
- Ran nbconvert on notebooks/05_feature_engineering.ipynb into .venv/phase6-review.ipynb. All three code cells executed and nbformat validation passed. Local kernel warnings recurred. Both diagnostic CSV hashes matched the pre-review files.
- Independently checked six derived features across all 5,634 out-of-fold observations and all 30 marginal information scores using frequency counts and natural logs. An initial float-based reference rounded 50.30 down to 50.29999999999999. Decimal tertiles confirmed the actual assignments. No numerical output changes.
- Checked all five folds with both feature sets and scaling on and off. Across 20 configurations, each sampled matrix and its labels matched the indexed training observations exactly. Validation stayed at natural prevalence and outputs were finite with 46 or 59 columns. Pinned holdout membership and disjointness tests passed. No evaluation rows used for fitting or resampling.
- Scope limits remain. Only constant features are filtered. Full one-hot columns can be redundant. The nine missing totals use training medians as a baseline. Future scoring-time availability is unverified. Validation association scores are exploratory and did not drive automatic selection. Class weights were calculated, not used to train a classifier. Actual incremental predictive value and calibration effects require the paired Phase 7 comparisons and subsequent evaluation.

## Phase 7 complete · Machine learning model development

Created src/train.py, notebooks/06_model_training.ipynb, tests/test_training.py, requirements-training.txt, [model development report](reports/model_development.md), reports/metrics/training_folds.csv and reports/metrics/training_search.csv.

### Execution

Installed XGBoost 3.2.0 with uv after sandbox DNS failure. Checked all 119 packages with uv pip check and froze the environment. Ran python -m src.train and python -m unittest discover -s tests. All 34 tests passed, including four new search checks. Executed the notebook with nbconvert and a 600-second cell timeout as documented in the report. All four cells ran, nbformat validation passed and all 31 settings matched the CSV at displayed precision. Local Windows selector and kernel transport warnings persisted. Independent refits of the leading configuration reproduced both ranking metrics on every fold.

### Decisions and results

Compared seven families in 31 configurations across five shared stratified folds (155 fits per search). Reused the development sample of 5,634. No scoring or fitting on the 1,409 reserved accounts. Ranked by average precision with ROC-AUC secondary. Expanded depth-4 XGBoost led at 0.66023 AP and 0.84766 ROC-AUC. Forest 0.65981 and gradient boosting 0.65948 were close. The dummy yielded 0.26535 AP. Feature expansion had mixed effects. Balanced weights and oversampling did not improve expanded C=1 logistic AP. A missing-indicator variant gave a small gain. See report for grids, assumptions, limitations and algorithm explanations. No full-data refit, model persistence, threshold choice or final evaluation.

### Interview practice

1. Why average precision? It rewards ranking churners early and highlights positive-class retrieval under imbalance.
2. Why compare identical folds? It reduces variation from different account assignments when comparing configurations.
3. How did you spot overfitting? Unrestricted forest depth raised training AP substantially while reducing expanded validation AP relative to depth 7.
4. Why keep logistic regression? Its AP is close to the leader with a smaller training gap and simpler structure.
5. Why is the leading score provisional? Selecting the best of many settings on the same folds can produce optimistic estimates.

### Exercises

1. Compute the five paired depth-4 XGBoost AP differences from training_folds.csv.
2. Compare the train-to-validation AP gap for the two expanded forest settings.
3. Compare logistic weighting and oversampling at fixed C and feature set. Explain why ranking metrics alone cannot choose a contact threshold.

### Pending

### Phase 7 independent review · Passed after stronger result checks

- Inspected the seven families, preprocessing order, two tuning levels per predictive family, six extra logistic comparisons, and dummy prior. Reran notebooks/06_model_training.ipynb with nbconvert into .venv/phase7-review.ipynb. All four cells executed, nbformat validation passed and 31 configurations matched the saved table at displayed precision. Existing local kernel warnings recurred.
- Independently replayed all 155 fits outside GridSearchCV using the same model factories, freshly cloned pipelines and reconstructed seed-42 stratified folds. Computed AP from precision at tied score boundaries and ROC-AUC from trapezoids over cumulative counts. All 620 train and validation metrics matched within absolute tolerance 1e-12. No convergence warnings in replay. Recomputed means, sample SDs, AP gaps and ranking independently. Both original CSV hashes remained unchanged.
- Verified unique validation coverage of 5,634 development accounts, 299 churners per fold, no train-validation overlap and disjointness from the 1,409 reserved accounts. Checked training-only tertiles and oversampling indices during replay. No leakage identified. Earlier exploratory feature design and tuning on reused folds can make selected scores optimistic. Scoring-time availability remains unverified.
- Strengthened src/train.py to require the exact planned configuration and fold keys and finite scores in [0,1] for training and validation. Previously an omitted configuration, a wrong fold number or a corrupt training metric could pass aggregation. Added corruption cases in tests/test_training.py. All 35 tests passed with python -m unittest discover -s tests. All 119 package pins matched and uv pip check passed.
- Expanded XGBoost at depth 4 led mean AP by about 0.00042 over depth-7 forest and 0.00075 over depth-3 gradient boosting, beating each on three of five folds. Its training AP gap was 0.07318. Expanded unlimited-depth forest showed a larger 0.19124 gap and lower validation AP than depth 7. These are descriptive comparisons, not proof of superiority. Keep the bounded grid, linear-only SVM, logistic-only imbalance variants and duplicate missingness flags in mind. No missing Phase 7 requirements identified.

## Phase 8 complete · Model evaluation

Created src/evaluate.py, src/evaluation_plots.py, tests/test_evaluation.py, notebooks/07_model_evaluation.ipynb, [comparison report](reports/model_evaluation.md), reports/evaluation_policy.json, six validation and four holdout CSVs under reports/metrics and three evaluation PNGs under reports/figures. Reused the Phase 7 environment.

### Execution and findings

Ran python -m src.evaluate validate on the fixed development folds. Pooled out-of-fold probabilities for the seven Phase 7 family leaders. Calibrated the linear SVM inside its training folds using sigmoid calibration. Selected expanded XGBoost depth 4 by the Phase 7 mean AP rule. Locked threshold 0.23 at assumed loss FP + 3 × FN, with no capacity limit. Validation cutoffs for 1:1 and 5:1 were 0.52 and 0.16. The cost ratio is illustrative.

After writing the policy, ran python -m src.evaluate holdout once. All 1,409 evaluation accounts have now been scored. Never use these outcomes for further tuning. The locked rule yielded TN 701, FP 334, FN 53, TP 321, accuracy 72.53%, precision 49.01%, recall 85.83%, F1 0.6239, ROC-AUC 0.8597, AP 0.6937 and Brier 0.1294. Weighted loss was 493 versus 593 at 0.50. This does not establish realized savings. The 655 proposed contacts and local overprediction near the cutoff need operational review.

Ran python -m src.evaluation_plots and inspected three figures. Executed the aggregate-only notebook with nbconvert and validated four cells with nbformat. Local Jupyter warnings recurred. python -m unittest discover -s tests passed all 40 tests, including five new checks on split and selection, threshold costs, confusion metrics, curve areas, calibration counts and probability handling. No deployment artifact or outreach.

### Interview practice

1. Why freeze a threshold before testing? Using test outcomes to set it would bias the final assessment.
2. Why did accuracy fall? The rule added 230 false alarms while recovering 110 additional churners.
3. Why did weighted loss improve? Avoiding 110 misses saves 330 assumed units at a cost of 230 additional false alarms.
4. Why can pooled AP differ from mean fold AP? Pooled AP compares scores across folds as well as within them.
5. Does a high AUC guarantee calibrated scores? No. Ranking can be strong while actual rates differ from predicted probabilities.

### Exercises

1. Reconstruct precision and recall from the saved holdout confusion counts.
2. Recompute the lowest-cost validation threshold for a 2:1 ratio using validation_thresholds.csv only.
3. Identify which validation calibration bins have few observations before interpreting their gaps.

### Pending

### Phase 8 independent review · Passed after validation and chart corrections

- Rebuilt five-fold development predictions manually for all seven family leaders using the original pipeline factories and seed 42. Confirmed disjoint folds, one prediction per development account and no reserved IDs in fitting. Linear SVM calibration was internal to each training fold. Replayed the frozen XGBoost policy in memory solely for reproducibility. This repeat is not new independent evidence. No model or threshold was changed and no evaluation CSV was overwritten.
- Recalculated confusion counts, accuracy, precision, recall, F1, costs, tied-score AP, trapezoidal ROC-AUC and mean squared probability error. Checked 101 development thresholds, all three cost scenarios, seven development comparisons and both holdout decisions. All matched within 1e-12 absolute tolerance. Independently reconstructed 58 occupied calibration bins across the seven development models and nine occupied XGBoost holdout bins. At the 0.20–0.30 bin, mean prediction 25.02% exceeded observed churn 17.65% (24/136). This local discrepancy merits monitoring, not retuning on this holdout.
- Checked selection chronology and the locked policy. Validation costs 1,960 at 0.23 and 1,962 at 0.22 show a near tie. The assumed 3:1 error ratio yields a 16.86% reduction in weighted errors versus 0.50 on this holdout. Capacity and financial benefits remain unverified. Holdout outcomes were not used in selection.
- Strengthened src/evaluate.py to reject malformed scores, misaligned labeled inputs, incomplete threshold grids and inconsistent saved validation counts or losses. Corrected the precision–recall step direction for descending recall in src/evaluation_plots.py and omitted undefined precision at zero contacts. Regenerated and inspected all three figures. The area calculations were already correct.
- Added two regression test groups in tests/test_evaluation.py. Ran python -m unittest discover -s tests (42 passed) and uv pip check (119 packages compatible). Re-executed the aggregate notebook with nbconvert into .venv/phase8-review.ipynb. All four cells completed and nbformat validated the notebook. Its three embedded PNGs matched the regenerated figures exactly. Existing Windows and kernel transport warnings persisted. No missing Phase 8 requirements identified.

## Phase 9 complete · Explainable AI

Created src/explainability.py, tests/test_explainability.py, [notebook](notebooks/09_explainable_ai.ipynb), [report](reports/explainability.md), requirements-explainability.txt, six reports/metrics/xai_*.csv tables and three reports/figures/shap_*.png charts. Notebook 08 remains reserved for business insights as in the original roadmap.

### Reproduction and verification

With .venv active, run

```powershell
uv pip install -r requirements-explainability.txt
uv pip check
python -m src.explainability
python -m unittest discover -s tests
python -m jupyter nbconvert --execute --to notebook notebooks/09_explainable_ai.ipynb --output-dir .venv
```

Installed SHAP 0.51.0 after a network retry and verified 124 compatible packages. The beeswarm helper rejected the rng keyword. Seeded NumPy before plotting instead. All 46 tests passed. Five notebook code cells executed and nbformat validated the output. Inspected the three plots. Local Windows and kernel transport warnings persisted.

### Results

Refitted the frozen XGBoost candidate on development only. Phase 8 holdout metrics matched within 1e-12. TreeSHAP reconstructed all 1,409 margins and probabilities from 59 transformed columns. Contract led grouped mean absolute effects at 0.815 log odds. Shuffling billing and tenure together reduced AP by 0.18947 on average across ten repeats. The two anonymized examples scored 75.23% and 4.39%. Logistic coefficients describe a separate comparator. Senior FPR was 51.5% against 29.4% for non-seniors. See the report for uncertainty, subgroup sizes and noncausal interpretation. No retuning or additional independent evaluation.

### Interview practice

1. Why can gain and permutation rankings differ? Gain measures improvement at training splits. Permutation measures ranking loss after disturbing inputs.
2. How do SHAP values recover a probability? Sum signed contributions and the baseline in log odds, then apply the sigmoid.
3. Why shuffle service blocks together? Independent shuffling could assign internet add-ons to ineligible accounts.
4. Is an odds multiplier a probability multiplier? No. Odds are p divided by one minus p.
5. Does low demographic importance imply fairness? No. Correlated predictors and group composition can produce unequal errors.

### Exercises

1. Use xai_local.csv to reconstruct each probability from the grouped effects.
2. Recompute the month-to-month versus two-year logistic coefficient contrast.
3. Calculate senior and non-senior false-positive rates and compare their denominators and Wilson intervals.

### Pending

Phase 10 retention intelligence awaits explicit approval. Phases 10–15 remain pending.

## Phase 9 review completed ·            

Checked all Phase 9 roadmap items against src/explainability.py, reports/explainability.md, the notebook, six CSVs and three rendered SHAP figures. No missing Phase 9 deliverables or evidence of leakage found. Both pipelines fit only the 5,634 development rows. The 1,409 disjoint evaluation accounts are for diagnostics only. The Phase 8 metrics reproduced at the locked 0.23 cutoff. No retuning or new independent performance claim.

- Fixed a potential silent row mismatch in permutation and demographic analysis. Check unique aligned customer indexes and validate indexed scores before positional slicing. The original inputs were aligned. All six CSV SHA-256 hashes matched after regeneration.
- Extended tests/test_explainability.py to use the locked specification, reject reordered inputs, check the 30-per-class boundary, verify exports and reconstruct all evaluation scores from grouped SHAP and separately from logistic coefficients with their intercept. Checked both score-selected examples and all eight groups including independent SciPy Wilson intervals.
- Summed split gains from the tree dump and separately replayed 100 shuffles using cumulative precision at distinct score cutoffs. AP drops matched within 1e-12. Month-to-month accounted for 45.01% of gain, contract led grouped SHAP (0.815 log odds), and billing plus tenure led mean AP loss (0.18947). The logistic contract-only odds contrast was 3.80 with other encoded terms fixed.
- Confirmed senior versus non-senior false-positive rates of 69/134 and 265/901. The 22.1 percentage point gap warrants investigation. Group comparisons are descriptive, with overlapping populations and pointwise intervals. Model contributions cannot establish causation. The calibration and forecast-horizon limitations remain.
- Ran python -m src.explainability, python -m unittest discover -s tests (48 passed), jupyter nbconvert --execute --to notebook notebooks/09_explainable_ai.ipynb --output-dir .venv (passed with Windows selector and local kernel transport warnings), and uv pip check --cache-dir .uv-cache (124 compatible packages).

Phase 9 reviewed. Stopped before Phase 10 pending approval.

## Phase 10 completed ·            

After approval, implemented src/business_analytics.py and tests/test_business_analytics.py. Created notebooks/08_business_insights.ipynb using the roadmap filename, reports/retention_intelligence.md, reports/metrics/retention_bands.csv and reports/metrics/retention_scenarios.csv. Customer-level data/processed/retention_scores.csv is Git-ignored, verified with git check-ignore.

Ran python -m src.business_analytics, python -m unittest discover -s tests (52 passed after replacing a deprecated pandas comparison) and jupyter nbconvert --execute --to notebook notebooks/08_business_insights.ipynb --output-dir .venv (passed with Windows selector and unencrypted kernel transport warnings).

Replayed the frozen pipeline on 1,409 evaluation accounts after fitting on 5,634 development rows. No evaluation outcomes used for prioritization. Validation-informed bands at 0.10, 0.23 and 0.60 yielded 495 low, 259 medium, 460 high and 195 critical accounts. The approved contact boundary remains 0.23. Of 655 eligible accounts, 200 met the development upper-quartile billing threshold. Eligible monthly billing totaled 48,995.20 with 24,981.51 probability-weighted exposure.

Tested 12 scenarios for 100 prioritized contacts. At 5 per attempt, break-even relative reduction is 7.28%. A 10% effect yields 187.24 after outreach costs under a full one-month loss assumption. No observed intervention effect or validated horizon. Calibration, fairness and fresh randomized evidence remain operational limitations. No outreach performed.

No implementation blockers. Phase 10 awaits user review. Phases 11–15 pending explicit approval.

## Phase 10 review completed

Reviewed the roadmap, business report, notebook, implementation, tests and three CSVs. No missing Phase 10 deliverables or evidence of leakage found. Refit the locked model on 5,634 development accounts and reproduced all 1,409 probabilities and Phase 8 metrics. Evaluation labels were used for verification only after scoring. Verified development-only billing quartile, four bands, all eligibility decisions, exact priority order and tie handling.

Independent decimal sums confirmed 91,147.15 in total billing and 28,694.14 in weighted exposure. The 655 eligible accounts represented 24,981.51 (87.06%) of exposure. The first 100 represented 6,872.40. Verified all 12 cost/effect combinations including protected billing, spend, expected saves and break-even. The 7.28% break-even applies at 5 per attempt under a uniform relative effect and one full bill saved. Calibration, group disparities and the unverified horizon limit interpretation.

Checked overlapping recommendation counts (207 onboarding, 618 contract, 200 pricing, 498 support). All 754 ineligible accounts received monitoring only. Tested the unused fallback separately. Strengthened src/business_analytics.py checks for missing keys, nullable charges, thresholds, invalid capacities and ambiguous priorities. Expanded tests/test_business_analytics.py. No changes to the approved policy or results.

Ran python -m src.business_analytics and verified all three CSV SHA-256 hashes were unchanged. Confirmed git check-ignore for customer scores. Ran python -m unittest discover -s tests (54 passed) and jupyter nbconvert --execute --to notebook notebooks/08_business_insights.ipynb --output-dir .venv (passed with Windows selector and local kernel encryption warnings).

Review complete. No blockers. Phase 11 awaits explicit approval.

## Phase 11 completed ·            

After approval, added src/mlops.py, src/monitoring.py, config/mlops.json, requirements-mlops.txt, tests/test_mlops.py and reports/mlops.md. The initial sandbox DNS error was resolved by approved installation of mlflow-skinny, SQLAlchemy and Alembic with the previous environment constrained. uv pip freeze captured the environment and uv pip check verified 156 packages.

Ran python -m src.mlops. MLflow 3.18.2 uses models/tracking.db and local artifacts. Seven historical validation records imported and one fresh XGBoost fit completed. Release 1.0.0-ab2ecb2b86bb4092ac2288ce739a689a is selected by models/current.txt. Preserved the development-only fit, data digest, policy, source, dependencies, both Joblib pipelines and drift baseline. The 0.23 cutoff applies to positive probabilities. All 1,409 replay probabilities and transformed inputs matched after reload. AP 0.69371, ROC-AUC 0.85970, Brier 0.12938. No retuning.

Ran python -m unittest discover -s tests. All 58 passed including tracking, artifact hashes, Phase 10 score agreement, corruption rejection and drift tests. Nonfatal SQLAlchemy loader deprecation warning from MLflow. All 19 historical feature comparisons below review thresholds, maximum TV 0.04453 for MonthlyCharges. Future performance monitoring is designed, with prospective labels and horizon still required. No live deployment.

No blockers. Phase 11 awaits review. Phases 12–15 remain pending approval.

## Phase 11 review completed ·            

Reviewed the MLflow SQLite store, both releases, saved preprocessing and prediction pipelines, configuration, monitoring design, source artifacts and test coverage. No missing Phase 11 deliverables or evidence of training leakage found. Both the estimator and reference distributions use development data only. Historical evaluation is a reproducibility check, without retuning or a future stability claim.

Fixed a false TotalCharges drift alert caused by integer versus floating point bin labels when missingness changed. Independent percentile bins and distribution overlap checks matched all 19 features on the full holdout and complete rows. Complete-row TV corrected from 1.0 to 0.03678 (1,407 rows). Full replay maximum remains MonthlyCharges 0.04453. PaymentMethod TV is 0.03015 rounded to five decimals. Added reference and configuration checks, manifest checks for missing model digest and inconsistent policy, drift CSV checksum and atomic current pointer replacement.

Ran python -m src.mlops. Current release 1.0.1-68832e0563964bcc8b0c7a13a5831dc1 and preserved 1.0.0 give identical predictions on 1,409 rows. SQLite integrity check passed. Two executions yielded two fresh fits and 14 historical imports representing seven distinct comparisons. Checked archived source hashes for both versions, current MLflow parameters, validation and replay metrics, saved release copies, Phase 10 scores and decisions. Ran python -m unittest discover -s tests (59 passed) and uv pip check --cache-dir .uv-cache (156 compatible packages). MLflow SQLAlchemy deprecation warning persists. Updated reports/mlops.md. Live monitoring still requires prospective outcomes.

Review complete. Phase 12 awaits approval.

## Phase 12 completed

Added api/__init__.py, api/main.py, api/schemas.py, tests/test_api.py and docs/api.md. FastAPI, Pydantic and Uvicorn were already pinned. Implemented the six requested routes, OpenAPI documentation, sanitized error handling and route logging. The local service loads the verified Phase 11 release 1.0.1 once. No fitting, threshold tuning or input storage. Chose a 100-account maximum with atomic batch validation and input ordering. Native XGBoost TreeSHAP provides three grouped effects plus remainder or all 25 for /explain.

Ran python -m unittest discover -s tests -p test_api.py (5 passed), python -m unittest discover -s tests (64 passed) and uv pip check --cache-dir .uv-cache (156 compatible packages). All 1,409 historical accounts matched Phase 10 probabilities, decisions, categories, exposure and recommendations. Checked SHAP score reconstruction, null billing, invalid combinations, privacy and simulated failures. The RuntimeError log was an intentional error test. The MLflow dependency deprecation warning persists.

Started a temporary loopback Uvicorn server and exercised all six endpoints plus OpenAPI over HTTP. All returned 200 and the server was stopped. One historical example scored 0.58628, high risk, expected exposure 61.44. Summary is a static historical snapshot. Local service only, no authentication, production rollout or confirmed forecast horizon.

No blockers. Phase 12 awaits review. Phases 13–15 pending explicit approval.

## Phase 12 review completed

Reviewed all six routes, Pydantic schemas, saved pipeline integration, errors, privacy, tests and roadmap coverage. Reproduced HTTP 500 for a finite charge beyond float32 range and acceptance of tenure beyond the Phase 2 int64 limit. Fixed both in api/schemas.py. Hardened api/main.py startup checks for local release location, version format, model type and input order. Updated docs/api.md and tests/test_api.py.

Verified all six routes, Swagger, ReDoc and OpenAPI via local Uvicorn HTTP. Oversized charge now returns 422. Stopped the server. All 1,409 historical accounts matched Phase 10 probabilities, categories, decisions, recommendations and revenue estimates. Reconciled each summary band. Compared 35,225 grouped contributions with Phase 9 TreeExplainer across the full evaluation set. Maximum absolute difference was 7.46e-8 or less. Verified both published examples, malformed JSON, error redaction, no-store headers, log privacy and startup rejection cases.

Ran python -m unittest discover -s tests -p test_api.py (8 passed), python -m unittest discover -s tests (67 passed), and uv pip check --cache-dir .uv-cache (156 compatible packages). Intentional RuntimeError log from the failure test and nonfatal MLflow SQLAlchemy warning. No training, target leakage, threshold changes or missing Phase 12 deliverables found. Local-only service with trusted artifacts. No authentication, TLS, request byte cap or rate limiting. Historical analytics and assumed exposure horizon remain unchanged.

Phase 12 reviewed. Phase 13 awaits explicit approval.

## Phase 13 completed

Added dashboard/app.py, dashboard/core.py, dashboard/__init__.py, tests/test_dashboard.py, docs/dashboard.md and requirements-dashboard.txt. Implemented all ten roadmap sections, Plotly charts, filters, CSV reports, individual explanations and batch scoring through the local Phase 12 API. No model training or changes to the scoring policy. Historical views use saved reports. The 1,409 evaluation accounts are joined by key before dropping identifiers. Full-cohort benchmarks and development statistics remain fixed and labeled.

After sandbox DNS failure, installed Streamlit 1.68.0 and Plotly 7.2.0 with uv pip install --cache-dir .uv-cache --constraint requirements-mlops.txt streamlit plotly via approved access. Captured uv pip freeze and ran uv pip check (163 compatible packages). Corrected a Plotly confusion matrix keyword and scoped test navigation to the sidebar. Ran python -m unittest discover -s tests -p test_dashboard.py (4 passed) and python -m unittest discover -s tests (71 passed). Nonfatal Streamlit bare test context and MLflow SQLAlchemy warnings.

Temporary loopback Uvicorn and Streamlit servers returned 200 on health and dashboard root. Streamlit AppTest exercised the live API. Example score 58.63%, high, exposure 61.44. Ten batch risk labels matched Phase 10. Both temporary servers stopped. Unfiltered cohort KPIs include 1,035 retained, 655 eligible, billing 91,147.15 and illustrative exposure 28,694.14. Default simulation 187.24 after contact costs. No browser visual inspection or production deployment. Local-only. Forecast horizon and treatment effectiveness remain unverified.

No implementation blockers. Phase 13 awaits review. Phases 14–15 pending explicit approval.

## Phase 13 review completed

Inspected all ten sections in headless Chrome at 1440 × 960 against local Streamlit and FastAPI, plus the overview at 390 × 844. Installed Playwright only in the isolated .venv/browser-review folder. Ran both servers and browser together after a separate sandbox session could not connect. Stopped temporary services after testing. Screenshots saved in reports/figures/dashboard_overview_review.png and dashboard_shap_review.png.

Fixed clipped Plotly ticks and SHAP feature labels, formatted tiny p-values in scientific notation for display only, and rejected nonfinite numeric CSV values before API submission. Rechecked the corrected charts and statistics table in Chrome. Changed dashboard/app.py, dashboard/core.py and tests/test_dashboard.py.

Downloaded and parsed CSVs from every section, including the 19-field template, individual result and ten-row live batch. Verified no customerID or Churn columns in those files. Risk classifications matched Phase 10 in input order. Individual example 58.63%, high, exposure 61.44. Default simulated billing after costs 187.24. One-year filter returned 281 accounts in the browser and report. Tested combined contract, DSL and low-risk filters, full-cohort benchmark stability, segment totals and API results. No training leakage or missing Phase 13 roadmap items found. Historical outcomes support aggregate reporting only. No model changes. Small filtered groups remain descriptive and the horizon and intervention effects remain assumptions.

Ran python -m unittest discover -s tests (72 passed) and uv pip check --cache-dir .uv-cache (163 compatible packages). Nonfatal Streamlit test context and MLflow SQLAlchemy warnings persisted. Chrome browser review covers desktop and the narrow overview only. Local use only.

Review complete. Phase 14 awaits explicit approval.

## Phase 14 · Testing and deployment

After approval, added Dockerfile, .dockerignore, docker-compose.yml, requirements-runtime.txt, .github/workflows/tests.yml, scripts/{__init__,prepare_data,stage,smoke}.py, tests/test_deployment.py and docs/deployment.md. Updated .gitignore, src/data_validation.py and dashboard/core.py. Runtime mounts are Git-ignored. API host selection permits loopback or Compose service api. Both services share one non-root image, read-only mounts and loopback host ports.

Verified that the public IBM sample with CRLF line endings exactly matches the supplied SHA-256. Made the cleaned export line endings explicit across platforms. Ran python -m scripts.prepare_data (7,043 rows), python -m scripts.stage (verified 1.0.1), and scripts.smoke.check against temporary native API and Streamlit processes. All six routes, invalid input, prediction replay and readiness passed. Both services stopped. No changes to active release or decision policy.

Ran python -m unittest discover -s tests in the original project and an isolated clean Windows working copy. All 75 tests passed in each. The isolated rehearsal recreated Phase 10 scores, trained a new development-only model, staged the new bundle and exercised the complete suite using saved aggregate fixtures. uv pip check verified 163 packages. Added checks for data protection, portable snapshot bytes, training-only feature boundaries, release integrity, staged predictions, Compose restrictions and service routing.

Validation limits: Compose YAML passed the official Compose JSON schema. Parsed the Actions workflow locally. Linux x86-64 Python 3.11 wheel resolution passed in a uv dry run. Docker CLI and engine unavailable in Windows and no Docker, Podman or nerdctl in Ubuntu WSL. No container build, Compose runtime, hosted GitHub Actions or cloud execution verified. No Git remote configured. No paid services or external accounts used. The workflow includes the pending container checks. Deployment guide covers Windows, Compose, training, tests and an optional private cloud demonstration.

Phase 14 implementation and native tests complete. Container and hosted execution remain unverified. Phase 15 pending explicit approval.

## Phase 14 review

Reviewed the test suite, Dockerfile and build context, services, workflow, release staging, smoke checks and deployment guide against Phase 14. Updated docker-compose.yml so missing mount sources fail instead of creating empty directories. Verified the resolved configuration with standalone Compose 5.8.1 config --quiet and the Compose JSON schema. All five host paths exist, are read-only inside containers and disable automatic creation. Checked GitHub Actions with actionlint 1.7.12 (exit 0). Both standalone validators were downloaded under .venv and checked against published SHA-256 digests. Linux Python 3.11 dependency dry run resolved 94 CI packages.

Updated scripts/smoke.py and tests/test_deployment.py to reject a stale running release even if the endpoints agree with each other. Also verified input order, decision flags and explanation consistency. Clarified Windows uv versus pip, Linux bootstrap and release recreation in docs/deployment.md. Reran scripts.prepare_data (7,043 rows), scripts.stage (unchanged 1.0.1), native smoke checks including all six routes and Streamlit readiness, python -m unittest discover -s tests (76 passed, 36.737 seconds) and uv pip check (163 compatible packages). Nonfatal Streamlit test context and MLflow SQLAlchemy warnings remain. Temporary services stopped.

No missing Phase 14 implementation items identified. Compose ps confirmed the Docker engine pipe is absent. Dockerfile build and container startup remain unverified. No Git remote or hosted CI run. No cloud deployment or paid resources. This review establishes local behavior and configuration validity only. Phase 15 awaits explicit approval.

## Phase 15 · Documentation and resume preparation completed

Replaced the planning README with the portfolio overview, architecture diagram, EDA figures, two verified dashboard screenshots, model comparison, evaluation trade-offs, local setup and API reference. Expanded docs/data_dictionary.md with all 21 source fields, six derived features and retention outputs. Added docs/workflow.md, docs/model_card.md, reports/technical_report.md and reports/business_insights.md. Career materials in docs/learning/resume.md and docs/learning/interview.md include a project description, three measured achievement bullets, a 261-word explanation and 38 interview questions with answers.

Checked the frozen historical ranking against observed labels after scoring. Priorities 1–100 contained 84 of the 374 historical churners (84% precision at 100 and 22.46% coverage). No treatment or financial outcome was measured. The scenario and resume distinguish historical evidence from assumptions. No changes to training, ranking, API or release.

Ran python -m unittest discover -s tests (76 passed). A separate Python documentation check used Pandas to compare all seven model rows, both cutoff rows, four risk tiers and the top-100 calculation against saved records. Corrected the rounded SVM AP to 0.65106 and reran successfully. Checked 48 relative links, PNG integrity, source field coverage, diagram node references, resume bullet count and interview material length. Mermaid diagrams were checked structurally only. External links and hosted rendering were not exercised.

All 15 phases implemented. Phase 15 awaits user review and approval. Prior limits remain open for Docker runtime, hosted CI, cloud execution, prospective model validation and measured retention impact. No external publication, outreach or deployment performed.

## Phase 15 review ·            

Reviewed the README, architecture, workflow, dictionary, technical and business reports, model card, three resume bullets and 38 interview answers against the roadmap and project evidence. Corrected the resume wording because Streamlit directly calls three of the six API routes. Clarified the distinction between historical scoring and the saved serving release, separated reserved predictors from labels in the workflow and specified that the top 100 come from the 655 flagged accounts. Revised the interview script to describe five-fold validation, zero recorded tenure and a separate subgroup error audit. The revised script has 259 words.

Rendered both Mermaid diagrams locally in Chrome, visually inspected them and saved reports/figures/system_architecture.png and reports/figures/data_science_workflow.png. Confirmed 50 local references, PNG integrity, the external IBM dataset link, 21 raw fields and six engineered fields. Checked all seven model rankings from 155 fold records, both cutoff comparisons, statistical estimates, group error rates, calibration, SHAP and permutation summaries, four risk tiers, scenarios and release identity. Independently recomputed the first 100 priorities from eligible scores times charges. They contained 84 historical churners, covering 22.46% of 374. No customer saves or realized profit inferred.

Reran python -m unittest discover -s tests (76 passed in 19.484 seconds). Existing nonfatal Streamlit and SQLAlchemy warnings persisted. No training, model, application or deployment changes. No missing Phase 15 deliverables found. Hosted GitHub rendering, Docker execution, hosted CI, cloud deployment and prospective intervention outcomes remain unverified. Review complete. Awaiting explicit user approval.

## Final end-to-end review ·            

Phase 15 approved. See [the full roadmap audit](reports/final_review.md) for the 15-phase evidence table, project structure and remaining verification boundaries.

- Closed the missing Pytest requirement. Installed Pytest 9.2.0 under the existing constraints, added requirements-test.txt and pytest.ini, updated the Actions job, README and deployment instructions, and ignored the test cache. Added .env.example without credentials. The original unittest cases remain usable. No production model or threshold was changed.
- Inspected the 160 project files visible to Git, parsed Python and JSON, verified notebook schemas, image integrity, local references, the original archive and snapshot digests. Verified both release manifests and archived MLflow source copies. The current cleaning module differs from the release archive only by the documented explicit CRLF export and comment.
- Executed all nine notebooks in an isolated working copy. Replayed all 155 training folds, validation, frozen holdout evaluation, plots, SHAP, business analytics, MLflow and staging. Reconciled 31 regenerated metric CSVs byte for byte plus 8 live PostgreSQL results in a read-only transaction. Customer scores and 14 regenerated PNGs matched exactly. The Plotly HTML differed only by its generated element identifier. The wrapper returned a nonzero status after completion with Jupyter warnings only. Every notebook completed and every training and release subprocess returned zero. Independent checks of the original and rebuilt pipelines and both staged copies matched all 1,409 evaluation probabilities exactly.
- Ran python -m pytest -q tests on both working copies using the same Python environment. Both passed 76 tests plus 43 subtests. Four dependency warnings concerned SHAP color settings and SQLAlchemy. uv pip check verified 166 packages. Live native smoke tests covered all six API routes and Streamlit readiness. Chrome exercised all ten sections, downloads, filtering, individual prediction and ten-row batch scoring. Temporary services stopped.
- Verified zero shared customer keys. Twelve evaluation accounts had matching raw profiles in development. A fixed-score sensitivity check excluding these accounts gave ROC-AUC 0.86038, AP 0.69273 and recall 85.52%. The official holdout results remain unchanged. See [technical report](reports/technical_report.md).
- Compose configuration and actionlint passed. Linux CI dry run resolved 98 packages. No Docker engine was available. No Git commits or remote were present. No hosted CI run, container launch, cloud deployment, external publishing, paid service or live intervention took place. Production performance, temporal validity and treatment effects remain unverified.

All 15 phases reviewed. Local implementation checks complete. No additional phase started.

## Phase 14 follow-up · Deployment preflight ·            

The final audit was approved. Only the outstanding deployment work has been reopened.

- Restaged model 1.0.1 from the verified local bundle. Only the current release and its pointer are in runtime/models. All four tests in tests/test_deployment.py passed. The standalone Compose configuration check and actionlint both passed.
- Ubuntu 24.04 is available under WSL2. No Docker CLI or Compose plugin was found there, and the Windows Docker Engine pipe was absent. Container build, startup and smoke checks remain pending.
- No Git remote or first commit exists. Checked 160 candidate files against common GitHub token, AWS access key and private key patterns with no matches. This limited scan does not guarantee absence of secrets. Hosted Actions requires a repository and authenticated push.
- No remote host selected or provisioned. Keep the API and dashboard bound to loopback. See the [deployment steps](docs/deployment.md) for container verification and private SSH access.

## Phase 14 · Step 1 complete ·            

- Installed Ubuntu packages for Docker Engine 29.1.3, Buildx 0.30.1 and Compose 2.40.3 in WSL2. Docker service enabled. Compose configuration passed. Canceled the original build after 226 seconds scanning the Windows context. Built the shared telco-retention:local image from the same Dockerfile with only its required files in Ubuntu. The image dependency check passed. See [WSL2 instructions](docs/deployment.md#windows-project-on-ubuntu-wsl2).
- Both services initially became healthy, then exited with status 255 after the WSL session closed. Windows connections failed. Repeated Compose startup with Ubuntu kept open and confirmed both services healthy through testing. Keep an Ubuntu terminal open during local use.
- Windows scripts.smoke passed all six API routes, invalid input rejection, single and batch consistency, explanations, release checks and Streamlit readiness. A separate 15-batch HTTP replay of 1,409 historical accounts matched all flags and risk categories, with 655 flagged and maximum absolute probability difference 3.73e-9. No training or threshold changes.
- Streamlit AppTest inside the dashboard container exercised all ten sections and scored the default form through the API service over Compose DNS (58.63%, High). This was an automated application check, without a new visual browser review.
- Docker inspection confirmed both ran as UID 10001 with read-only root filesystems and read-only bind mounts. Ports 8000 and 8501 bound to loopback only. Compose down removed both containers and the project network. The image remains available locally.
- Step 2 awaits explicit approval. No GitHub or cloud changes.

## Production readiness audit · Stage 1 ·            

Docker verification completed. See [audit and release blockers](FINAL_PROJECT_AUDIT.md). Full local regression passed 76 tests and 43 subtests. Rebuilt the hardened image and verified six routes, all 1,409 historical decisions and ten dashboard sections. Stopped the stack. Trivy reported two Critical and 75 High package findings remaining. External release on hold. Awaiting approval for Stage 2. Nothing published or deployed externally.

## Stage 2 · GitHub preparation ·            

Local origin configured for the supplied repository. Read-only Git queries returned no refs. No local commit, push, hosted CI or deployment. See [Stage 2 findings](FINAL_PROJECT_AUDIT.md#stage-2--repository-audit). Hardened ignore rules, normalized text checkout, pinned the data source and workflow actions, expanded CI integration checks, corrected README and interview guidance. Offline candidate secret scan and actionlint passed. Two isolated source exports rebuilt the data and MLflow release using the existing environment and passed 76 tests plus 43 subtests each. Active release unchanged. Confirm visibility and rights before public release. Waiting for approval before publication. Stage 3 has not started.

### Pre-publication Windows runtime check

Verified the clean Stage 2 export with native FastAPI and Streamlit. All six API routes passed, 1,409 probabilities matched exactly, and Chrome exercised ten sections and 13 downloads. Updated both launch guides to bypass the first-run Streamlit prompt. Both services were left on loopback for review. No commit, push or cloud activity.


## GitHub publication and hosted CI ·            

After explicit approval, published 165 reviewed files to the existing public [repository](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence) on main. Verified the remote SHA matched initial commit f70b2823747a3842b3be67c8f7f3d2a92adf7c17.

[GitHub Actions run 50435301398](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/runs/50435301398) passed on Ubuntu 24.04 with Python 3.11. The runner checked out the project, installed dependencies, rebuilt the ignored data and MLflow release, staged the model, passed pytest, started Compose, replayed the API holdout and exercised the dashboard through the internal network. Teardown succeeded. No workflow failures required fixes.

Hosted CI verifies application behavior. The Stage 1 image findings remain open. No cloud resources were provisioned and no application was deployed externally. Awaiting separate cloud approval.

## Stage 3 · Security assessment and planning · 19 December 2026

Local Docker candidate moved from Bookworm to digest-pinned Python 3.11 slim Trixie. Same-database Trivy comparison reduced Critical package matches from 2 to 0 and High matches from 75 to 49 (13 distinct High advisories). No fixed versions were reported for remaining findings. See the [audit](FINAL_PROJECT_AUDIT.md), [comparison](reports/stage3_scan.csv) and [private demo plan](docs/private_demo.md).

Passed 76 tests plus 43 subtests, six routes, ten dashboard sections and all 1,409 holdout decisions locally. Isolated containers stopped.

### Stage 3 · Security changes published and verified

After approval, pushed [79891fc](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/commit/79891fc07aafd86c2fb614d2bfff6ae8bf3a7274) to main, preserving the existing progress edits in 3e4be7d. [Churn checks run 50437166439](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/runs/50437166439) passed on Ubuntu. Dependency installation, input and release reconstruction, pytest, Docker Compose build and startup, full API replay, dashboard checks and teardown all passed. No CI fixes were needed.

The vulnerability counts above come from the local Trivy scan. CI built and tested the Dockerfile without publishing an image or repeating that scan. The remaining 49 High package matches require review before deployment. No cloud resources were provisioned. Awaiting separate approval.

## Streamlit Community Cloud preparation · 19 December 2026

Added [standalone demo instructions](docs/community_cloud.md), cloud/streamlit_app.py and a dedicated dependency list. The demo verifies the pinned IBM download, fits the locked pipeline on the 5,634 development accounts once per cold start and reconstructs the evaluation snapshot without local customer files, saved models, FastAPI or MLflow. Shared splitting and scoring preserve the original dashboard, API and Docker entry points. Uploaded inputs are excluded from the shared model cache.

- Local pytest passed 79 tests and 43 subtests with four dependency warnings. New checks cover parity, isolated snapshots, invalid requests, download failure and recovery.
- A clean Linux container with Python 3.11, one CPU and a 768 MiB limit used the demo dependencies and a read-only application directory. Observed peak container memory was approximately 221 MiB during the single-browser check. This is not a hosted capacity guarantee. All 1,409 flags and five-decimal probabilities matched the saved reference, including 655 flagged accounts.
- Chrome checks on Linux and Windows exercised all ten pages, the 58.63% example, ten-row batch, SHAP, filters and 13 CSV downloads per run. The rebuilt original Compose stack passed all six routes, ten AppTest sections and all 1,409 historical decisions. Temporary test containers stopped. Windows preview started on loopback port 18511.

### Standalone dashboard published to GitHub

After local review and approval, pushed [9a84623](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/commit/9a8462396ceb061b9d1cb0efd318c6d512e1980a) to main. [GitHub Actions run 50468825552](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/runs/50468825552) passed dependency installation, data and model reconstruction, the full pytest suite including the standalone tests, Compose startup, API replay, dashboard integration and teardown. No CI fixes were needed.

The runner used the project's CI environment. The subsequent Community Cloud deployment and its verification are recorded below.

## Stage 3 · Streamlit Community Cloud deployment · 19 December 2026

Deployed the [public portfolio dashboard](https://pavankriishnaa-churn-intelligence.streamlit.app/) from main at cloud/streamlit_app.py. The local checkout was at 7c88f5d. Streamlit's build logs confirmed Python 3.11.18 and uv installation from cloud/requirements.txt. Both root and app requirements files were detected. Streamlit selected the intended app-specific dependencies. No app secrets were supplied and no code fix was needed.

- Visited all ten hosted sections. Executive Overview displayed 1,409 accounts, 655 high or critical, 0.860 ROC-AUC and 85.8% recall. The One year filter matched the local count of 281. Reloading restored 1,409.
- Default individual scoring returned 58.63%, High, flagged, with 61.44 expected loss, recommendations and a signed SHAP chart. The prediction CSV download event fired.
- Uploaded two synthetic records without identifiers or outcomes. The results showed 0.739 Critical and 0.0356 Low with the batch export control. Removed the test upload and returned to the overview.
- Verification used the signed-in deployment session. No separate anonymous browser, long-running uptime or concurrent load test was performed. This deployment uses the standalone demo, not the Docker or FastAPI stack. Use synthetic inputs only. The earlier container advisories remain a separate concern for any future container deployment.

## Recruiter-facing review and local improvements

- Prepared [.github/repository.json](.github/repository.json) with the proposed GitHub About description, demo homepage and topics. After approval, copy these values into the repository About settings. GitHub does not apply this file automatically.
- Reworked the README around the top 100 review positions and the separate 655-account threshold decision. Added linked CI and demo badges. Both SVGs and the workflow page returned HTTP 200. The badge reflects published main only.
- Moved [resume notes](docs/learning/resume.md) and [interview practice](docs/learning/interview.md) under docs/learning. Refreshed deployment claims and distinguished the standalone public demo from local FastAPI. The earlier anonymous review verified the published dashboard and default prediction without login.
- Updated display labels across prediction, analysis and explanation views. Added regression coverage for readable choices and the original request schema. Model, cutoff, API and CSV contracts are unchanged.
- Local pytest passed 80 tests and 43 subtests with four SHAP and SQLAlchemy dependency warnings. Local Chrome exercised all ten standalone sections and 13 downloads including a filtered export. The default prediction was 58.63%, all ten batch risk bands matched the historical sample and pilot after-cost output rounded to 187.24.
- Local changes await approval. No push, settings change or redeployment. Hosted CI has not evaluated this revision.

## Recruiter-facing release on main

- Published ea3dc53 and confirmed GitHub About matches the approved description, dashboard URL and 12 topics.
- [GitHub Actions run 50474206542](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/runs/50474206542) passed release recreation, regression tests, Compose startup, both services and internal routing.
- Anonymous Chrome sessions accessed all ten hosted sections, scored the default example at 58.63% and downloaded prediction.csv. Initial checks still showed the previous field names. Verify the rollout separately from service availability by checking for the Senior citizen and Paperless billing labels.

## Streamlit rollout verified after approved reboot

[GitHub Actions run 50474612379](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/runs/50474612379) passed on dad8345, including the regression suite, Docker Compose and service routing. Restarted the Community Cloud app for main at cloud/streamlit_app.py to resolve stale display labels.

- A fresh signed-out Chrome session opened the [public dashboard](https://pavankriishnaa-churn-intelligence.streamlit.app/) and visited all ten sections without a Streamlit exception. The overview displayed 1,409 accounts.
- Confirmed Senior citizen, Paperless billing, Payment method, Online security and Phone service. The default prediction remained 58.63% and prediction.csv downloaded.
- Downloaded the 19-column template and scored two synthetic accounts. The downloaded batch returned High and Low in input order. The SHAP export contained 25 rows.

The stale labels are resolved. No application or model changes were needed.
