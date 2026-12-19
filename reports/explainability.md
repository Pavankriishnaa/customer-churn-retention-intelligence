# Phase 9 · Why the model flags an account

**Contract type and tenure drive many predictions.** The locked rule also flags a substantially higher fraction of senior customers who stayed. Investigate the burden of unnecessary contact before operational use.

## What was explained

The Phase 8 depth-4 XGBoost model and the Phase 7 logistic comparator were reconstructed using only 5,634 development accounts. The frozen decision cutoff remains 0.23. XGBoost matched the saved holdout metrics within 1e-12. The 1,409 previously evaluated accounts support descriptive diagnostics only. No further selection, threshold change or recalibration took place.

## Three different questions about importance

1. **Which splits reduced the training objective most?** The month-to-month indicator accounted for 45.01% of [total tree gain](metrics/xai_tree_detail.csv), tenure 11.92% and the no-security indicator 5.92%. Gain depends on available split points, feature correlations and how the tree divided credit. It is not a share of churn explained.
2. **Which inputs does ranking rely on?** Ten seeded permutations of each raw block produced the following drops from AP 0.69371. Related fields move together before the pipeline recomputes derived variables. This avoids mismatching zero tenure with unknown totals or internet eligibility with add-ons. Cross-block combinations can still be unrealistic. Block sizes differ and substitutes can mask individual importance.
3. **Which fields move scores most across accounts?** TreeSHAP uses training path statistics to allocate each raw score relative to the model baseline. Sum signed one-hot contributions for each field within each account, then average absolute values. The top [grouped effects](metrics/xai_global_shap.csv) are contract 0.815, tenure 0.400, online security 0.243, monthly charges 0.175 and payment method 0.169 in log-odds units. Derived fields retain their own credit. Correlated predictors can share credit.

Input block | Mean AP drop | SD across shuffles
---|---:|---:
Billing and tenure | 0.18947 | 0.01294
Contract | 0.12351 | 0.01997
Internet and add-ons | 0.10923 | 0.01541
Paperless billing | 0.00863 | 0.00575
Phone and lines | 0.00468 | 0.00526

The [100 permutation measurements](metrics/xai_permutation.csv) quantify model sensitivity. The SD measures shuffle variability only. Small importance for a demographic input does not establish equal outcomes.

![SHAP distribution by encoded feature](figures/shap_summary.png)

Each dot represents one account. Rightward positions increase the model score. Red means a higher feature value, including 1 for a present indicator. A red dot can lower a score. Month-to-month contracts and shorter tenure often raise the score. Investigate early billing and contract clarity through a controlled pilot. Do not interpret the plot as a causal estimate.

## How an individual score was formed

Examples were chosen by proximity to the 95th and 25th score percentiles, without using outcomes. No account keys are included. Waterfalls display encoded columns while the tables combine categories. Read from the base upward. The probability is sigmoid(base log odds + signed contributions). Positive effects increase the score. They are not percentage points. The sigmoid of the baseline is not necessarily the sample churn rate.

![Upper score waterfall](figures/shap_upper.png)

**Upper example · 75.23%.** One month of tenure, a month-to-month contract and cumulative charges of 24.40 stand out. Grouped contributions were +0.733 for contract, +0.682 for tenure and +0.382 for cumulative charges. Monthly charges contributed −0.221 and internet service −0.213. The full calculation is sigmoid(−1.0308 + 2.1415). The result exceeds the 0.23 cutoff. A useful question for the customer is whether the first bill and plan terms were clear. Short tenure itself cannot be changed.

![Lower score waterfall](figures/shap_lower.png)

**Lower example · 4.39%.** Contract contributed −0.841, payment method −0.206 and monthly charges −0.198. The full calculation is sigmoid(−1.0308 − 2.0494). The score falls below the cutoff. It does not guarantee retention. The [signed contributions](metrics/xai_local.csv) include all 25 fields for both accounts.

## Logistic regression comparator

The comparator uses expanded inputs, C=1 and missingness indicators. The [coefficient table](metrics/xai_logistic.csv) reports beta and exp(beta). A one-standard-deviation increase in standardized tenure contributes −1.274 log odds, an odds multiplier of 0.280 with other transformed inputs fixed. Monthly charges contribute +0.075 per training SD, or 1.078 times the odds.

Full one-hot encoding has no single omitted reference category. For the contract term alone, switching from two-year to month-to-month yields exp(0.593 − (−0.742)) ≈ 3.80 times the odds with other terms fixed. This is not a probability ratio. A real contract change can also change EarlyFlexible. Standardized features, duplicated missingness flags and overlapping billing fields complicate coefficient interpretation. These coefficients describe a separate model and cannot explain individual XGBoost decisions.

## Who bears the errors?

Use the same 0.23 rule for everyone. Each reported category had at least 30 churners and 30 retained accounts, an analysis minimum rather than a guarantee of precision. Recall is the fraction of churners identified. The false-positive rate (FPR) is the fraction of retained accounts flagged. Wilson 95% intervals are pointwise and assume independent accounts.

Group | Accounts | Recall | False positives / retained | FPR | 95% interval for FPR
---|---:|---:|---:|---:|---:
Female | 682 | 85.1% | 142/480 | 29.6% | 25.7–33.8%
Male | 727 | 86.6% | 192/555 | 34.6% | 30.8–38.6%
Non-senior | 1,173 | 83.5% | 265/901 | 29.4% | 26.5–32.5%
Senior | 236 | 92.2% | 69/134 | 51.5% | 43.1–59.8%
No partner | 746 | 89.4% | 216/492 | 43.9% | 39.6–48.3%
Partner | 663 | 78.3% | 118/543 | 21.7% | 18.5–25.4%
No dependents | 1,008 | 87.7% | 270/699 | 38.6% | 35.1–42.3%
Dependents | 401 | 76.9% | 64/336 | 19.0% | 15.2–23.6%

Senior customers who stayed were flagged 22.1 percentage points more often than non-seniors who stayed. Their higher recall comes with more potential unnecessary contacts. Review accessibility, opt-out preferences, contact limits and similar-plan comparisons on fresh evidence. Do not use sensitive traits to penalize customers or infer individual needs. The [full audit](metrics/xai_groups.csv) includes precision, Brier score, ROC-AUC, contact rates and recall intervals. Groups overlap across attributes. These comparisons neither establish discrimination nor certify fairness. Small intersections were outside this audit.

## Limits

The snapshot has no validated future scoring horizon. The Phase 8 calibration gap near 0.23 remains. SHAP explains the fitted model, not whether a person will leave or how an offer would change the outcome. Preserve the original policy and use fresh data for future confirmation.
