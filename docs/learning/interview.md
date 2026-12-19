# Interview guide · Customer churn and retention intelligence

## Two-minute explanation

I built a tool to help a telecom team decide which customers to review when it can only contact a limited number of people.

I started with about seven thousand customer records. Roughly one in four customers had left. Eleven accounts had missing total charges and zero recorded months of service. I kept them and filled the gaps using the median from each training fold.

I set aside about fourteen hundred accounts before exploring the patterns. Month-to-month customers had much higher churn. That gave me a question to investigate, but it didn't prove that changing a contract would make someone stay.

I compared seven model families using five-fold cross-validation. XGBoost came first by a small margin. I assumed that missing a churner cost three times as much as a false alarm. Using that assumption, I selected a cutoff of zero point two three.

On the held-out accounts, the model found 321 of 374 churners. It also flagged 334 customers who stayed. That trade-off mattered because the team couldn't call everyone.

I ranked the flagged accounts by predicted risk times monthly charges. The first hundred included 84 people who had churned. We still don't know how many would have stayed if contacted.

I used SHAP to explain scores. A separate error analysis showed that seniors who stayed were flagged more often. I built a local API and dashboard so an analyst could explore those trade-offs.

My next step would be to check the scores on newer data and run a controlled trial measuring retention, customer complaints and profit after costs.

## Business and data

### 1. What decision does the project support?
It helps an analyst prioritize limited review capacity and estimate how much monthly billing might be exposed.

### 2. What exactly is the target?
The supplied Churn label records whether the customer left. The snapshot does not verify a future prediction window.

### 3. Why exclude customerID?
It provides a join key but has no justified behavioral meaning. It also risks exposing identity or encouraging memorization.

### 4. Why keep rows with blank total charges?
All 11 had zero tenure. Dropping them would remove new customers systematically. The pipeline imputes missing amounts using training medians.

### 5. How did you handle customers with identical predictors?
I retained distinct account keys. Different people can subscribe to the same plan at the same price.

### 6. How did you verify the SQL analysis?
I reconciled eight exports against separate Pandas calculations, including counts and monetary totals. I checked that segment queries used development records.

### 7. Why distinguish no service from no add-on?
A customer without internet cannot decline an internet support add-on in the same sense as an eligible subscriber.

### 8. Which exploration finding mattered most?
Development churn reached 42.87% on monthly contracts and 2.95% on two-year contracts. Contract choice and tenure may both reflect customer commitment.

## Statistics and model development

### 9. Why use a chi-square test for contract?
Contract and churn are categorical. I compared observed counts with counts expected under independence and checked expected cell sizes.

### 10. What does Cramér’s V add?
It quantifies association strength. The contract result was 0.412. A small p-value alone says little about practical importance.

### 11. Why use Welch’s test?
It compares group means without requiring equal variances. Churners paid an estimated 12.50 more per month on average.

### 12. Why apply Holm correction?
Running seven tests increases the chance of a false positive. Holm adjusts the family of tests while accounting for the ordering of p-values.

### 13. How did you prevent leakage?
I reserved evaluation accounts before exploration and fitted spend boundaries, imputation, encoding, selection and any resampling inside training folds.

### 14. Why stratify the split?
It keeps churn prevalence similar across partitions. Hashing identifiers within each class reproduces the split even if rows are reordered.

### 15. What feature would you question before deployment?
TotalCharges may reflect billing activity after the intended scoring time. I would check when the operational system could first observe that value.

### 16. How did you handle class imbalance?
I compared weighted and oversampled logistic variants, prioritized average precision and selected a cost-sensitive cutoff. The selected tree pipeline used no resampling.

### 17. Why scale some models?
Regularized linear models are sensitive to feature units. Tree splits depend primarily on ordering, so the selected XGBoost pipeline leaves numeric units unchanged.

### 18. Was XGBoost clearly superior?
No. Its mean AP was 0.66023 against 0.65981 for random forest. The difference was much smaller than the variation across folds.

### 19. Why do two validation AP values appear?
Mean fold AP of 0.66023 averages five separate rankings. Pooled AP of 0.65627 ranks all out-of-fold predictions together.

### 20. What evidence suggests overfitting?
Mean training AP exceeded mean validation AP by 0.07318. That gap motivated comparison with simpler models and an independent evaluation.

## Evaluation and customer impact

### 21. Why avoid selecting by accuracy?
Predicting everyone stays would score well on a majority-stayer dataset while missing every churner.

### 22. How did you select 0.23?
I minimized false alarms plus three times missed churners using out-of-fold predictions. The cost ratio is a business assumption.

### 23. What changed compared with 0.50?
The lower cutoff found 110 more churners but added 230 false alarms on the holdout. The assumed weighted loss fell from 593 to 493.

### 24. Explain precision and recall using actual counts.
Precision was 321 divided by 655 flagged accounts, or 49.01%. Recall was 321 divided by 374 churners, or 85.83%.

### 25. What does ROC-AUC measure?
It measures how often a randomly selected churner ranks above a retained customer, counting ties as half. Holdout ROC-AUC was 0.85970.

### 26. Why check calibration?
The revenue calculation uses probabilities directly. The 0.20–0.30 band averaged 25.02% predicted versus 17.65% observed, so even useful rankings can produce biased estimates.

### 27. How does SHAP reconstruct a prediction?
I add the baseline and signed contributions in log odds, then apply the sigmoid. A contribution of 0.5 is not a 50-point probability change.

### 28. Why shuffle related features together?
It keeps internet service and add-on eligibility consistent. I shuffle raw blocks, then recompute the derived features.

### 29. Which fairness result warrants attention?
Among stayers the false-positive rate was 51.49% for seniors and 29.41% for non-seniors. I would investigate unnecessary contacts, accessibility and subgroup calibration.

### 30. How did you prioritize outreach?
For eligible customers I multiplied the score by monthly billing and ranked descending. This assumes equal contact cost and proportional effectiveness.

### 31. What does 84% precision at 100 mean?
The first hundred positions contained 84 historical churners. That covers 22.46% of the 374 churners. It says nothing about how many an offer would save.

### 32. How would you measure real business impact?
Randomize eligible accounts between an offer and usual care. Compare retention, contribution margin after all costs and complaints for everyone assigned.

## Engineering and reliability

### 33. What did MLflow record?
It stored model settings, dataset fingerprints, metrics, source and model artifacts. Historical validation imports are labeled separately from new fits.

### 34. How did you verify training and serving agree?
I compared returned scores, decisions and recommendations against the historical outputs across all 1,409 evaluation accounts.

### 35. What did browser testing reveal?
Plotly clipped labels and the statistics table displayed tiny p-values poorly. I adjusted margins and displayed probabilities in scientific notation.

### 36. What is an example of a monitoring bug you fixed?
When missing values disappeared, numerical bin labels changed from floating-point strings to integer strings. Normalizing the labels corrected a false drift alarm.

### 37. How does a smoke test detect a stale release?
It compares the running API version with the approved local pointer, checks historical scores and exercises the application endpoints.

### 38. What deployment work is still unverified?
Both containers ran locally under Ubuntu WSL2. All 1,409 holdout decisions matched. Workflow lint passed locally. [GitHub Actions run 50435301398](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/runs/50435301398) passed on Ubuntu, including the regression suite and Docker integration checks. The standalone dashboard is live on Streamlit Community Cloud. The separate container stack has only run locally and in CI. The image still has unresolved security findings.

