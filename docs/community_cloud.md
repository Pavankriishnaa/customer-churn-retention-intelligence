# Streamlit Community Cloud demo

[Open the live customer churn dashboard](https://pavankriishnaa-churn-intelligence.streamlit.app/)

The hosted app uses the public IBM sample. Use synthetic inputs only. If the sidebar is collapsed, select the arrows at the top left to navigate.

This entry point serves all ten sections in one Streamlit process. The original [FastAPI and Compose deployment](deployment.md) stays available. The demo uses neither a running API nor a saved MLflow release.

## Run locally

Start at the repository root. With the existing Windows environment, run the final command only. For a new environment, install the demo requirements separately.

~~~powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r cloud/requirements.txt
.venv\Scripts\python -m streamlit run cloud/streamlit_app.py --server.headless=true --server.address=127.0.0.1 --server.port=18511 --browser.gatherUsageStats=false
~~~

Open [the local demo](http://127.0.0.1:18511). Stop a foreground session with Ctrl+C. Use the full development environment for pytest.

## How scoring works

On a cold start the demo fetches the pinned public IBM sample into a temporary directory, checks SHA-256 and cleans it. It applies the original stratified split, verifies the fixed policy and fits the XGBoost pipeline on the 5,634 development accounts. It reconstructs historical analytics for 1,409 evaluation accounts. Hosted results depend on runtime compatibility. The cold start requires access to raw.githubusercontent.com. A failed download or validation shows a retry option.

Streamlit caches the fitted model and public reference cohort in memory. The app validates submissions with the API schemas and uses the same native TreeSHAP and recommendation code. It does not cache or write submissions to a database. Use synthetic inputs only. Browser uploads are sent to the host for processing. The limit is 100 rows and 1 MB per CSV. Predictions use the demo-ibm label to distinguish a reconstructed model from a tracked release.

## Live configuration and repeatable checks

The initial build used Python 3.11.18. The logs confirmed that uv selected `cloud/requirements.txt` despite the second requirements file at the repository root. No secret values were needed. The following steps describe how to reproduce and verify the deployment.

1. Confirm the approved commit passed GitHub Actions. Review public access and free-tier limits. Do not upload private datasets, tracking stores or model binaries.
2. In Community Cloud select Pavankriishnaa/customer-churn-retention-intelligence, branch main, entry point cloud/streamlit_app.py. Select Python 3.11 in Advanced settings. No app secrets are required.
3. Check the build log for cloud/requirements.txt and libgomp1. The entry-point directory takes precedence over the root dependency snapshot. See [Streamlit dependency discovery](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies). The Linux x86-64 wheel uses xgboost-cpu. Community Cloud manages its own runtime independently of this repository's Dockerfile.
4. Open Executive Overview and check for 1,409 accounts and 655 high or critical risks. Filter Contract to One year and confirm 281 accounts. Clear the filter.
5. Open Individual Customer Prediction and select Score and explain. The default example should show 58.63%, High, and a signed SHAP chart. Test the prediction download and score a synthetic CSV through Batch Customer Prediction.

All ten sections loaded during the initial signed-in check. The two-row synthetic batch returned Critical and Low. An anonymous browser session also verified the overview, default score (58.63%) and SHAP explanation. Wake-up after inactivity and concurrent load remain unverified. If startup fails, check the selected Python version, package installation and IBM sample download in Manage app before retrying.
