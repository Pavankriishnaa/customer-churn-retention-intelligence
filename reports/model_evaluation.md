# Model evaluation · What would the retention team need to handle?

**The locked XGBoost rule flagged 655 of 1,409 evaluation accounts (46.49%) and identified 321 of 374 departures (85.83%).** Of the 655 flagged accounts, 334 stayed. This is a large workload. Confirm capacity and real intervention economics before using it for outreach. No customers were contacted.

## Selection before evaluation

Phase 7 compared 31 configurations by five-fold mean average precision (AP), breaking ties with ROC-AUC. The selected candidate used XGBoost with 100 histogram trees, depth 4, learning rate 0.05, seed 42, the expanded representation, median imputation and natural prevalence. The leading margin was small. We retained that ranking rule rather than picking a winner from holdout results.

Each family’s leading configuration generated one out-of-fold probability per development account, using the same five stratified folds and training-only transformations. The linear SVM used sigmoid calibration in three inner folds wrapping the whole pipeline. All other models used their native probabilities. Development scores reflect model tuning on those folds. They are useful for comparison but potentially optimistic.

## Model comparison on 5,634 development accounts

At the common 0.50 cutoff, accuracy counts all correct decisions. Precision asks what share of flagged accounts churned. Recall asks what share of departures we found. F1 is their harmonic mean. AP weights precision by gains in recall. ROC-AUC measures pairwise ranking. The Brier score averages squared probability errors, with smaller values preferred.

Model | Accuracy | Precision | Recall | F1 | ROC-AUC | AP | Brier
---|---:|---:|---:|---:|---:|---:|---:
XGBoost | .8024 | .6610 | .5244 | .5849 | .8474 | .6563 | .1346
Random forest | .8009 | .6764 | .4783 | .5603 | .8441 | .6551 | .1359
Gradient boosting | .8017 | .6641 | .5117 | .5780 | .8461 | .6546 | .1351
Logistic regression | .8040 | .6644 | .5284 | .5887 | .8444 | .6519 | .1357
Linear SVM with calibration | .8007 | .6685 | .4936 | .5679 | .8416 | .6463 | .1369
Decision tree | .7890 | .6210 | .5251 | .5690 | .8277 | .6267 | .1418
Dummy | .7346 | — | 0 | 0 | .4999 | .2653 | .1949

The dummy flagged nobody. Its undefined precision is stored as zero by convention. These pooled scores compare accounts across folds, so they can differ from Phase 7 fold averages. Even the dummy has slightly different training priors across folds. See [all counts and unrounded metrics](metrics/validation_models.csv).

## What does the threshold change?

A missed churner represents a missed opportunity to intervene. An unnecessary contact consumes staff time and may irritate a loyal customer. Without campaign data we assigned three error units to a false negative and one to a false positive, zero to correct decisions and no capacity cap. This simplified objective omits costs of successful outreach and unknown treatment effects. It cannot measure financial savings.

We tried 101 cutoffs from 0 through 1 in increments of 0.01 on development predictions. Scores equal to the cutoff are flagged. Minimize FP + 3 × FN, breaking ties by fewer contacts then the higher cutoff. The locked 0.23 gave 1,960 units, versus 1,962 at 0.22 and 2,535 at 0.50. Small differences near the minimum warrant caution. For perfectly calibrated probabilities the theoretical cutoff under these costs is 1/(1+3) = 0.25. The empirical minimum can differ due to noise and imperfect calibration.

Miss cost relative to false alarm | Validation cutoff | Flagged | Precision | Recall
---|---:|---:|---:|---:
1 | 0.52 | 1,106 | 67.36% | 49.83%
3 | 0.23 | 2,543 | 49.82% | 84.75%
5 | 0.16 | 3,030 | 44.75% | 90.70%

![Validation cost and contact trade-off](figures/evaluation_threshold.png)

The dashed line marks the [saved policy](evaluation_policy.json). Very high cutoffs leave few contacts and unstable precision. No evaluation outcomes entered this choice.

## Single reserved evaluation

The locked candidate was refitted on all 5,634 development rows. The 1,409 reserved accounts were scored once, using the same scores for the reference and locked rules. There was no post-test tuning.

Policy | Accuracy | Precision | Recall | F1 | Contacts | Weighted errors
---|---:|---:|---:|---:|---:|---:
Reference 0.50 | 81.05% | 66.98% | 56.42% | .6125 | 315 | 593
Locked 0.23 | 72.53% | 49.01% | 85.83% | .6239 | 655 | 493

![Confusion matrices for the same test scores](figures/evaluation_confusion.png)

Lowering the cutoff flagged 340 more accounts, including 110 additional churners and 230 additional customers who stayed. This reduced weighted errors by 100 units (16.86%). It also reduced accuracy and precision. If a miss costs less than 230/110 ≈ 2.09 false alarms, this specific trade-off would favor the reference on this sample. Use new validation evidence for future policy changes.

## How reliable are the probabilities?

![Ranking and calibration curves](figures/evaluation_curves.png)

Holdout ROC-AUC was 0.8597, AP 0.6937 and Brier 0.1294. The dotted lines indicate chance ranking, holdout prevalence and ideal calibration respectively. A good ranking does not imply accurate probabilities. The 136 accounts in the (0.20, 0.30] bin averaged 25.02% predicted risk but only 17.65% actually churned. This gap matters near the cutoff. The upper occupied bin contains just 43 accounts. Ten equal-width bins were defined, with empty bins omitted. See [calibration counts](metrics/holdout_calibration.csv).

This is a stratified historical split. The snapshot does not establish a forecast horizon, availability at a future scoring date, fairness or the causal benefit of retention offers. The holdout is now used. Further tuning against its results would compromise its independence. Obtain fresh data for future confirmation.

## Reproduction

From the project root with the Phase 7 environment active, use python -m src.evaluation_plots and notebooks/07_model_evaluation.ipynb to review saved aggregate results without scoring again. No additional dependencies were needed. Run python -m unittest discover -s tests for verification.

For a clean independent reproduction, python -m src.evaluate validate writes the development exports and policy. Only after freezing that policy does python -m src.evaluate holdout refit and score. Repeated runs on the same snapshot do not create new independent evidence. No deployment model is persisted in this phase.
