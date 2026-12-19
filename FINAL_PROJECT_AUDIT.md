# Production readiness audit | Customer churn and retention

**19 December 2026 · Stages 1 and 2 of 3 · Docker and repository preparation**

Local functionality and repository preparation passed. Publication was approved after local review. See [the project record](PROJECT_PROGRESS.md) for the latest CI status. The [standalone dashboard](https://pavankriishnaa-churn-intelligence.streamlit.app/) is live on Streamlit Community Cloud. The Docker stack remains undeployed.

## Evidence from this run

| Check | Result |
|---|---|
| Build | Engine 29.1.3, Compose 2.40.3, Ubuntu WSL2. Compose rebuilt the shared telco-retention:local image with cached layers using a 116.54 kB Linux build context. Python 3.11 slim Bookworm. Offline pip check passed. This was a cached build, with no clean dependency resolution test. |
| Startup | Original project mounts, Compose wait succeeded. Both containers healthy with zero restarts at inspection. Ports 8000 and 8501 published only on IPv4 loopback. |
| Isolation | UID 10001, read-only root and bind mounts, all capabilities dropped, no new privileges. A fresh unmounted image had only source and requirements under /app. Model files and customer CSVs stay on the host. |
| API | All six endpoints passed, including single and batch scoring, SHAP explanation consistency, release identity and summary. A request containing the outcome was rejected with HTTP 422. |
| Dashboard | Streamlit health and HTTP root passed. AppTest in the dashboard container exercised ten sections, confirmed 1,409 rows and scored an individual via Compose DNS. No new browser layout or download test in this stage. |
| Regression suite | Windows project environment, 76 tests and 43 subtests passed in 55.47 s. Four warnings from SHAP and SQLAlchemy. This is a test count, with no line coverage measurement. |

## Measured holdout performance

XGBoost release 1.0.1-68832e0563964bcc8b0c7a13a5831dc1. Windows sent 15 batches of 19 predictors over loopback. Labels were used only for evaluation. The 0.23 cutoff stayed fixed. All 1,409 flags and risk bands matched the saved snapshot. Maximum absolute score difference was 3.73 × 10⁻⁹.

| ROC-AUC | Average precision | Brier | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| 0.85970 | 0.69371 | 0.12938 | 72.53% | 49.01% | 85.83% | 0.62391 |

Of 655 flagged accounts, 321 churned and 334 did not. Of 754 unflagged accounts, 53 churned and 701 did not. These are historical results on the original holdout. Replaying the same cohort measures serving consistency. Future performance requires new data.

## Scope of evidence across the project

The [earlier audit](reports/final_review.md) documents 7,043 unique records, 11 missing cumulative charges at zero tenure, seven statistical tests with Holm correction, disjoint customer IDs, fold-local preprocessing, 31 configurations across five folds and eight live PostgreSQL comparisons. Twelve holdout profiles matched development predictors under distinct IDs. The earlier sensitivity analysis found little change. This stage reran regression tests across those modules but did not repeat training, refresh the MLflow registry or start PostgreSQL. The Docker stack uses staged artifacts and CSVs.

SHAP contributions explain log odds. They do not establish treatment effects. Monthly risk is probability times monthly charges. Prioritization sorts by eligibility and then exposure. Recommendations require a controlled pilot. Review the previously measured 22.1 percentage point senior false-positive rate gap before operational targeting.

## Reproduction

Follow the [WSL2 build instructions](docs/deployment.md#windows-project-on-ubuntu-wsl2) and keep Ubuntu open during testing. From the project root in PowerShell run:

~~~powershell
.venv\Scripts\python -m pytest -q tests
.venv\Scripts\python -m scripts.docker_replay
~~~

In Ubuntu from the same directory run:

~~~bash
docker compose exec -T dashboard python - < scripts/docker_dashboard.py
docker compose ps
docker compose down
~~~

## Security findings and fixes

**Release decision — hold external deployment.** Trivy 0.77.0 scanned local Docker archives for vulnerabilities and secrets using the 18 December 2026 database. Final image SHA-256 is 2862b55638ff243d528a3dc11f704beb0822498141c5abd95fc910d049fe21a2. [Package-level evidence](reports/docker_scan.csv) identifies the original build as scan and the hardened build as final. Package matches can repeat one advisory. These counts do not establish exploitability.

| Build | Critical | High | Medium | Low | Unknown | Unique advisories |
|---|---:|---:|---:|---:|---:|---:|
| Original | 2 | 95 | 209 | 132 | 15 | 212 |
| Final | 2 | 75 | 178 | 120 | 15 | 188 |

- **Critical · open.** Debian libsqlite3-0 (CVE-2025-7458) and zlib1g (CVE-2023-45853) remain flagged. No fixed version appeared in the scan. Verify affected components and vendor disposition, then patch or test an alternative base before release. Document any confirmed non-applicability.
- **High · partially fixed.** Applied available Debian updates, removed unused setuptools and removed pip after build-time dependency checks. An intermediate pip upgrade raised additional findings and was discarded. Final scan reported zero Python package findings. The remaining 75 High package matches are Debian findings with no fixed version reported. Triage them and the 15 unclassified matches before external exposure.
- **High · open for external use.** Local services lack an authenticated public gateway, TLS termination and request limits. Keep loopback bindings. Trivy reported zero image secret matches. Mounted data, the repository and Git history are outside that scan. The Compose dashboard uses TELCO_API_HOST=api. No cloud credentials were required.
- **Medium · fixed.** Full HTTP replay and Streamlit application checks previously depended on local virtual-environment files. Added reproducible scripts and reran both on the final build. Compose teardown left no project containers.
- **Medium · open.** Mutable base tag, cached package layers and unpinned transitive packages limit reproducibility. Refresh and rescan clean builds, record digests and lock Linux dependencies before release. Dashboard health checks only measure server responsiveness. Use the end-to-end checks separately. WSL shutdown can interrupt local service.
- **Low · open.** Track the four dependency deprecation warnings. Severity of remaining package matches appears in the table. No load, failover or long-running reliability test was performed.

## Stage 2 · Repository audit

Configured local origin for [Pavankriishnaa/customer-churn-retention-intelligence](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence). Read-only Git queries returned no advertised refs. No local commits existed. At preflight, visibility and write access were unconfirmed. After approval, commit f70b282 was pushed to public main and [GitHub Actions run 50435301398](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/runs/50435301398) passed.

| Severity | Finding and disposition |
|---|---|
| High · fixed | Ignore rules allowed environment variants, Streamlit secrets and private keys. Added exclusions along with model, tracking and database artifacts. No exposed credential was confirmed. |
| Medium · fixed | Pinned the IBM data revision while retaining SHA-256 validation. Pinned checkout and setup-python to verified upstream commits. Added LF text normalization. |
| Medium · fixed | Replaced limited workflow checks with the full Docker replay and dashboard AppTest. Read-only contents permission, disabled credential persistence and no artifact publishing. Local actionlint passed. |
| Low · fixed | Corrected outdated Docker claims in README and interview guidance. Added clone instructions and environment guidance. |
| Low · open | Git whitespace checks flagged extra final blank lines and generated Plotly whitespace. Preserved source snapshots and vendor code. |
| Medium · open | No project LICENSE was supplied or assigned. Plotly HTML retains embedded notices. IBM data is fetched separately. Review upstream terms and rights before public distribution. |

An isolated Git index exported 165 files without touching the actual index. Customer CSVs, model bundles, local databases, virtual environments and private settings were excluded. All nine notebooks had empty outputs. Offline Trivy scanning reported no secret matches. No matching customer ID patterns or local user paths were detected. These checks cannot guarantee absence of secrets.

Two clean source exports restored 7,043 IBM records, ran business analytics, reconstructed MLflow releases, staged them and passed 76 tests plus 43 subtests each. The final pytest run took 15.93 seconds with four dependency warnings. Both used the existing Windows Python environment. The original model pointer remained unchanged. The subsequent hosted Ubuntu run verified fresh dependency installation.

## GitHub publication checklist

- [x] Inspect candidate files, notebooks, ignore rules, local history and credential patterns.
- [x] Check README, environment example, source export reproduction and workflow permissions.
- [ ] Review reuse rights before redistributing third-party material. Visibility is public. No project license was added.
- [x] Obtain explicit approval, push to main and verify hosted Actions.

## Cloud deployment status

- [x] Deploy the approved standalone Streamlit app and verify all ten sections, scoring, filters and the prediction download. See [hosted verification](docs/community_cloud.md).

### Separate container deployment · pending approval

- [ ] Resolve security findings and verify a clean image, private networking, authentication, TLS, secrets, resource limits and data access.
- [ ] Confirm target, budget, monitoring, rollback and incident ownership. Test load and recovery.
- [ ] Obtain explicit deployment approval. Verify health, scoring, dashboard and logs on the approved host.

## Resume bullets supported by current evidence

- Evaluated an XGBoost churn classifier on 1,409 held-out accounts, achieving 0.860 ROC-AUC, 85.8% recall and 49.0% precision at a fixed 0.23 threshold.
- Containerized FastAPI and Streamlit with Docker Compose and verified six API routes, ten dashboard sections and agreement on all 1,409 historical churn decisions.
- Reduced High image package findings from 95 to 75 through OS updates and removal of unused build tools, with unchanged holdout decisions.

### Local verification before publication

Ran the prepared Stage 2 export on Windows using the existing Python environment and its separately rebuilt release ending in 15a. FastAPI passed all six routes and rejected invalid input. The native HTTP replay matched all 1,409 stored probabilities exactly. Chrome automation exercised all ten dashboard pages, the default 58.63% prediction, ten-row batch scoring, a contract filter, SHAP example selection and 13 CSV downloads including a filtered repeat. Checked each export for customerID and Churn column exclusion. Both health endpoints passed again after the session.

**Low · fixed.** Streamlit paused at the email prompt on first launch. The README and deployment guide now use headless startup for manual browser access. These results cover the local Windows runtime. The separate CI run also passed.

## Stage 3 · Local security review before provisioning

**19 December 2026 · Security changes published. VM provisioning on hold.** See the [private demo plan](docs/private_demo.md) and [full package comparison](reports/stage3_scan.csv). Earlier Stage 1 counts describe the Bookworm baseline. [Hosted CI](https://github.com/Pavankriishnaa/customer-churn-retention-intelligence/actions/runs/50437166439) built and tested the Trixie Dockerfile at commit 79891fc. The scan below covers the locally built image. The workflow does not run Trivy or publish images.

Rebuilt on digest-pinned Python 3.11.18 slim Trixie with the existing Debian upgrade and dependency checks. Trivy 0.77.0 scanned both local image archives offline using the same database updated 18 December 2026 at 19:11 UTC. Neither scan reported secrets. No exceptions or severity filters were applied. Candidate image ID is sha256:c3a93e51b4bb611ce0a82de6d4a303f7025593f10156e8fc11367819c8fabb19. The pinned base still receives mutable apt packages during builds, so verify the exact release image again.

| Image | Critical | High | Medium | Low | Unknown | Unique advisories |
|---|---:|---:|---:|---:|---:|---:|
| Bookworm baseline | 2 | 75 | 178 | 120 | 15 | 188 |
| Trixie candidate | 0 | 49 | 76 | 69 | 15 | 103 |

**Critical · cleared in the candidate.** Debian lists Trixie fixes for [SQLite CVE-2025-7458](https://security-tracker.debian.org/tracker/CVE-2025-7458) and [zlib CVE-2023-45853](https://security-tracker.debian.org/tracker/CVE-2023-45853). Debian also explains that the older zlib package did not build the affected MiniZip component. The prior match alone did not prove exposure.

**High · open.** The 49 matches correspond to 13 advisories, down from 26. No candidate finding had a fixed version in the scan. The candidate had zero reported Python package findings. The following observations reduce exposure but do not prove the libraries are safe.

| Group | Matches | Runtime assessment |
|---|---:|---|
| util-linux | 40 | Four advisories repeated across ten packages. mount and nsenter are present. No shell execution in API or dashboard code was found. UID 10001, zero effective API capabilities, all capabilities dropped, no new privileges and read-only roots limit privileged operations. |
| SQLite | 4 | No sqlite3 command on PATH. MLflow training uses SQLite, but its tracking database is excluded from serving mounts. The reviewed handlers take no arbitrary SQL, database uploads or changesets. The library remains installed. |
| ncurses | 4 | No interactive terminal is required by the web services. Do not expose interactive sessions to end users. |
| systemd, Perl | 3 | No systemd-homed binary at its standard path and Perl could not load Archive::Tar. Keep the package matches visible for vendor review. |
| dpkg, ACL | 2 | Package tooling remains installed. The application does not install packages or accept archives for extraction. Keep host mounts read-only and restrict operator access. |

**Validation.** The local suite passed 76 tests and 43 subtests with four warnings. An isolated Compose project used ports 18000 and 18501 to avoid the existing native sessions. The smoke and replay scripts used temporary port substitutions only. Both health checks, all six routes, invalid input handling, all ten Streamlit AppTest sections and individual scoring passed. All 1,409 decisions and risk categories matched. Maximum probability difference was 3.73 × 10⁻⁹ and ROC-AUC was 0.85970. The test stack was removed.

**Release decision.** Keep external deployment of the Docker stack on hold. Review the residual High and unknown findings against updated vendor guidance and rescan before any approved private pilot. No mitigation here grants risk acceptance. Public serving additionally requires authentication, TLS, request limits and operational monitoring. Obtain the provider, region, budget, lifetime and explicit approval before creating resources.
