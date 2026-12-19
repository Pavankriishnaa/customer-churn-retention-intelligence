# Phase 7 · Developing a churn ranking model

**Carry XGBoost forward as the provisional ranking leader.** Retain logistic regression as a simpler comparator. The top three families differ by less than 0.001 in mean average precision (AP). These results cannot establish that one is reliably superior or that its probabilities are calibrated.

## Experimental design

The original 5,634 development accounts contributed to five shuffled stratified folds with seed 42. Each validation fold contains 299 churners. All 1,409 reserved accounts stayed out of training and selection. The partition is a historical snapshot and cannot measure future drift. Earlier exploration informed the feature definitions. Reusing folds for selection makes the winning estimate potentially optimistic.

GridSearchCV ran 31 configurations on the same five splits, with one CPU worker and no automatic final refit. Every fit starts from raw validated predictors. Tertiles, imputation, scaling, encoding, constant removal and any sampling occur inside the pipeline. Originals use 19 inputs. Expanded sets add the six Phase 6 fields. Only logistic regression and linear SVM use standardization. Oversampling duplicates training rows only.

The primary measure is AP, a recall-weighted summary of precision as the score cutoff changes. It focuses on ranking departures when most accounts stay. Secondary ROC-AUC reflects how often a churner ranks ahead of a retained account with half credit for ties. Higher is better for both. We use unweighted averages across folds. SD describes fold variability, not an independent-sample confidence interval. No decision threshold was set.

## Best configuration per family

Family | Features and setting | Mean AP | AP SD | ROC-AUC | Train AP minus validation AP
---|---|---:|---:|---:|---:
XGBoost | Expanded, depth 4 | 0.66023 | 0.02903 | 0.84766 | 0.07318
Random forest | Expanded, depth 7 | 0.65981 | 0.02521 | 0.84475 | 0.07407
Gradient boosting | Expanded, depth 3 | 0.65948 | 0.03037 | 0.84684 | 0.05073
Logistic regression | Expanded, C 1, missingness flags | 0.65608 | 0.03266 | 0.84465 | 0.00757
Linear SVM | Expanded, C 0.01 | 0.65106 | 0.03095 | 0.84183 | 0.00461
Decision tree | Original, depth 6 | 0.62239 | 0.02601 | 0.82808 | 0.05057
Dummy | Original, training prior | 0.26535 | 0.00011 | 0.50000 | 0.00000

See [all settings](metrics/training_search.csv) and [fold scores](metrics/training_folds.csv). The dummy score tracks validation prevalence. AP of 0.66023 cannot be interpreted as accuracy or the fraction of contacted customers who will churn.

## Model choices and assumptions

- **Dummy classifier** assigns the training class prior to everyone. It assumes no useful differentiation and provides a reproducible floor. Tied scores cannot prioritize outreach.
- **Logistic regression** models log odds as an additive linear function of encoded inputs. L2 regularization limits unstable coefficients but overlapping indicators complicate interpretation. C of 0.1 or 1 controls inverse regularization strength. Fast and suitable for a transparent comparison, it needs explicit features for many interactions.
- **Decision tree** recursively splits on one feature at a time to improve class purity. It assumes useful groups can be isolated by such splits. Depth 3 or 6 with at least 30 training rows per leaf limits instability. Easy to inspect, but individual trees can change substantially with the sample.
- **Random forest** averages 120 trees using bootstrap samples and random feature subsets. It benefits when tree errors differ. It handles interactions with little feature design but is less transparent. Minimum leaf size was 5. Removing the depth cap raised expanded training AP to 0.84618 while validation AP fell to 0.65494. Depth 7 reduced this overfitting signal.
- **Linear support vector machine** learns a regularized separating margin, assuming a linear boundary is useful after transformation. C of 0.01 or 0.1 controls the error penalty. It is efficient on indicator variables and supplies ranking margins. A probability application would need a separate calibration step.
- **Gradient boosting** adds shallow trees sequentially to reduce the remaining loss. It assumes successive small corrections capture repeatable structure. The search used 80 stages, learning rate 0.06, depths 2 or 3 and at least 15 rows per leaf. Good for interactions but sensitive to excessive complexity.
- **XGBoost** adds regularized trees using gradients and curvature of the objective. Histogram-based splits make tabular training efficient. It assumes patterns in training residuals generalize. Its flexibility requires careful tuning and explanation. The CPU grid used 100 rounds, learning rate 0.05 and depth 2 or 4. The built-in log loss setting does not determine the cross-validation ranking.

All comparisons assume accounts are sufficiently independent and observed predictors are available at scoring time. The file lacks event timestamps to verify this. This is a bounded search, not exhaustive optimization.

## What the controlled experiments showed

- At depth 4, expanded XGBoost improved mean AP from 0.65936 to 0.66023, a small difference. Depth-7 forest gained about 0.00787. The depth-6 single tree lost about 0.01045. The bundle has model-dependent value. This comparison cannot isolate individual feature contributions.
- At C 1 on expanded logistic inputs, natural prevalence gave 0.65570 AP, balanced weights 0.65467 and duplicate-only oversampling 0.64831. Neither intervention improved that configuration. Original-input weighting gave a small gain. These conclusions do not generalize to every classifier or operating threshold.
- Keeping median imputation and adding missingness flags gave 0.65608 on expanded logistic inputs. Only nine development accounts have missing totals. The historical monthly ratio shares the same missingness pattern, so its flag duplicates the total-charge flag. Avoid attributing the small change to a stable missingness mechanism.
- The gap between leading XGBoost and logistic regression is about 0.00415 AP. Compare calibration, operating costs and interpretability before a deployment choice. Keep the holdout isolated until validation-based decisions are locked.

## Reproduction

From the project root with the virtual environment active, run

```powershell
uv pip install -r requirements-training.txt
python -m src.train
python -m unittest discover -s tests -v
python -m jupyter nbconvert --execute --ExecutePreprocessor.timeout=600 --to notebook notebooks/06_model_training.ipynb --output-dir .venv
```

The notebook repeats the search in memory. The command-line runner writes the CSVs. The tests replay the leading setting without GridSearchCV. No fitted deployment artifact, threshold or final test result is produced here.
