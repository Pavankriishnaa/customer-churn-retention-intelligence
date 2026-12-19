# Streamlit Community Cloud demo

This optional entry point serves all ten sections in one Streamlit process. The original [FastAPI and Compose deployment](deployment.md) stays available. The demo uses neither a running API nor a saved MLflow release.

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

## After publication and separate deployment approval

1. Confirm the approved commit passed GitHub Actions. Review public access and free-tier limits. Do not upload private datasets, tracking stores or model binaries.
2. In Community Cloud select Pavankriishnaa/customer-churn-retention-intelligence, branch main, entry point cloud/streamlit_app.py. Select Python 3.11 in Advanced settings. No app secrets are required.
3. Check the build log for cloud/requirements.txt and libgomp1. The entry-point directory takes precedence over the root dependency snapshot. See [Streamlit dependency discovery](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies). The Linux x86-64 wheel uses xgboost-cpu. Community Cloud manages its own runtime independently of this repository's Dockerfile.
4. Verify 1,409 accounts, 655 flags, a 58.63% default score, batch validation, filters, explanations and downloads. Test wake-up after inactivity and review memory consumption before sharing a URL. If setup fails, keep the demo private or stop it and inspect the logs without exposing inputs.
