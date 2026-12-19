# Running and deploying the dashboard

The [live dashboard](https://pavankriishnaa-churn-intelligence.streamlit.app/) runs as a single Streamlit Community Cloud app. See the [hosted configuration and verification steps](community_cloud.md). The instructions below cover the separate FastAPI and Streamlit setup for local development and Docker.

## Reproduce on Windows

Start in the repository root with Python 3.11. Use the existing environment if available. On a clean checkout retain reports/metrics, reports/data_quality.md, reports/evaluation_policy.json, config, sql and models/.gitkeep. The verified report CSVs are regression fixtures. PostgreSQL exports are compared against Pandas without provisioning a live database.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dashboard.txt -r requirements-test.txt
.venv\Scripts\python -m pip check
```

Run the block above only when creating a new environment. The existing project environment was built with uv and has no pip module. Use `uv pip check --cache-dir .uv-cache` there. The complete requirements file is a Windows environment snapshot.

### Linux host setup

From a clean project root with Python 3.11 and venv available, use the same constrained dependencies as CI.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -c requirements-dashboard.txt -r requirements-runtime.txt -r requirements-test.txt matplotlib shap statsmodels httpx2 pyyaml
python -m pip check
mkdir -p models
```

Use `python` in place of `.venv\Scripts\python` in the remaining commands on Linux.

### Prepare the data and train

Skip regeneration when the verified local release and data are already available. In a fresh working copy run these commands in order.

```powershell
.venv\Scripts\python -m scripts.prepare_data
.venv\Scripts\python -m src.business_analytics
.venv\Scripts\python -m src.mlops
.venv\Scripts\python -m scripts.stage
.venv\Scripts\python -m pytest -q tests
```

Preparation checks the local raw file, or retrieves the [public IBM sample](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/data/Telco-Customer-Churn.csv) when absent. Only line endings are normalized before checking the original SHA-256. A mismatch stops the run. The cleaned file also uses the previously verified CRLF bytes on Linux.

Business analytics regenerates the ignored score file and the two retention summaries. MLflow fits the locked model from development accounts, replays the saved metrics, creates a version and updates models/current.txt. These steps do not repeat model selection. For a new search use python -m src.train in a separate research copy, then repeat validation before any release. Never tune on the historical holdout.

Staging verifies file digests and copies the active bundle under runtime/models without the MLflow database or customer records. Keep that directory private. For a minimal deployment use a fresh staging directory so only one version is present. Use trusted, compatible Joblib files only. To roll back, select a previously verified version in models/current.txt, rerun staging, recreate the API and repeat smoke checks.

Pytest discovers the same test cases as `python -m unittest discover -s tests`. In an existing uv environment, install the additional test runner using `uv pip install -c requirements-dashboard.txt -r requirements-test.txt`. Optional environment settings are documented in [the example file](../.env.example). No credentials are needed for local scoring.

### Run the local application

Start the two processes in separate PowerShell terminals.

```powershell
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

```powershell
.venv\Scripts\python -m streamlit run dashboard/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

Run `.venv\Scripts\python -m scripts.smoke` in a third terminal. This sends historical predictor values only to loopback and checks status, scores, invalid input and both health endpoints. Open [dashboard](http://127.0.0.1:8501) or [API docs](http://127.0.0.1:8000/docs). Stop each process with Ctrl+C before using Compose.

## Docker Compose

Use Docker Engine with Linux containers and the Compose plugin. Run the preparation, training and staging steps on the host first. The images deliberately exclude customer data and trained models. Mount the two processed CSVs and aggregate reports only where required. On Linux ensure UID 10001 has read and directory traversal access to the mounted files. Do not make private files world writable.

```powershell
docker compose config --quiet
docker compose build api
docker compose up -d --no-build --wait --wait-timeout 180
docker compose ps
.venv\Scripts\python -m scripts.smoke
docker compose exec -T dashboard python -c "from dashboard.core import api, snapshot; print(api('health'),len(snapshot()))"
docker compose down
```

Both services share one image. The dashboard uses Compose DNS at api on port 8000. Published ports bind to loopback. The non-root processes use read-only filesystems and temporary writable space. Missing bind sources fail startup. Run scripts.stage even with an existing trained model if runtime/models is absent. After changing the staged release, run `docker compose up -d --no-build --force-recreate --wait --wait-timeout 180` and repeat the smoke check. It compares the running version to models/current.txt. If startup fails, inspect docker compose logs locally, confirm mount permissions and ensure the local application is stopped. Health checks alone cannot verify a rendered Streamlit session. Open the dashboard and score one record before running docker compose down.

### Windows project on Ubuntu WSL2

If scanning the Windows directory is slow, open Ubuntu in the project root and use this smaller build context. The build copies only the inputs required by the Dockerfile. Run Compose from the original directory so the read-only mounts resolve correctly.

```bash
(
  set -e
  context=$(mktemp -d)
  cp --parents Dockerfile .dockerignore requirements-{dashboard,runtime}.txt {src,api,dashboard}/*.py "$context"
  docker build -t telco-retention:local "$context"
  docker compose up -d --no-build --wait --wait-timeout 180
  docker compose ps
)
```

Keep Ubuntu open. Run `.venv\Scripts\python -m scripts.smoke` in PowerShell from the project root. Use `docker compose down` in Ubuntu to stop the services. For a subsequent start with unchanged code, use just the Compose startup command above.

## Continuous integration

[GitHub Actions](https://docs.github.com/en/actions/tutorials/build-and-test-code/python) runs the workflow on pushes, pull requests or manual dispatch after the repository is connected. It reconstructs the ignored files on an Ubuntu runner, runs the full suite and checks the Compose stack. It publishes no images, datasets or releases. The job requires network access to package indexes, IBM's sample and the base container registry. Check runner quotas before enabling. A local YAML or schema check cannot establish that the hosted job passed.

## Optional private cloud demonstration

Use an approved x86-64 Ubuntu VM, for example Amazon EC2. Obtain explicit approval for the account, region and costs first. Instances, storage and network resources may incur charges. No public application endpoint is needed.

1. Provision the approved VM with SSH key access limited to your own address. Keep ports 8000 and 8501 closed to inbound internet traffic. Follow the [EC2 SSH guide](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-linux-inst-ssh.html) and [Docker Engine Ubuntu installation guide](https://docs.docker.com/engine/install/ubuntu/).
2. Transfer only the approved project source, config, dependency files, Compose files, SQL and aggregate reports over SSH. Exclude local credentials, .localpg, .venv, customer files and the tracking store. Use a fresh working directory and create models/ if missing.
3. Create a Python 3.11 environment. Install the Linux dependencies from the workflow. Run the same preparation, training, tests and staging there with the public IBM sample. Use python in the activated environment instead of the Windows executable. Run the Compose commands above.
4. From the workstation run `ssh -N -L 8501:127.0.0.1:8501 -L 8000:127.0.0.1:8000 ubuntu@YOUR_APPROVED_HOST` with the approved key. Visit the loopback links. Verify a prediction and report download.
5. Run docker compose down, close the tunnel and release approved billable resources according to the account owner's retention instructions.

This is a private demonstration design. Public service would need authentication, TLS, request limits, operational monitoring and a separate review of customer data handling. The optional private VM deployment has not been performed.

