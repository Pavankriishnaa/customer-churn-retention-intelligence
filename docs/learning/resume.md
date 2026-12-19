# Resume materials · Customer churn and retention intelligence

## Project description

Built a telecom retention decision-support application using Python, PostgreSQL, scikit-learn, XGBoost and SHAP. Combined risk scoring with a capacity-limited review queue, tracked model releases in MLflow and served predictions locally through FastAPI and Streamlit.

## Three resume bullets

- Compared 31 model configurations using five-fold stratified cross-validation on 5,634 development accounts and achieved 0.860 ROC-AUC and 0.694 average precision on 1,409 held-out accounts with XGBoost.
- Ranked accounts by predicted churn risk and monthly charges, placing 84 of 374 historical churners in the first 100 review positions and quantifying the trade-off between coverage and contact capacity.
- Built a six-endpoint FastAPI service and a ten-section Streamlit dashboard, verified predictions for all 1,409 evaluation accounts and deployed the standalone dashboard on Streamlit Community Cloud.

## Choosing an emphasis

For data science roles, lead with model selection and explain the 49.01% precision at 85.83% recall. For analyst roles, lead with the review queue and eight PostgreSQL reports reconciled with Pandas. For ML engineering or Python roles, lead with API testing, release checks and reproducibility.

Keep estimates labeled as scenarios. Hosted CI passed on Ubuntu. The standalone demo is live on Streamlit Community Cloud. No campaign has measured churn reduction or realized revenue savings.
