# Phase 5 · SQL business analysis

PostgreSQL 18.4 reproduced the full snapshot of 7,043 accounts, 1,869 departures and 11 unknown cumulative charges. The remaining queries use the Phase 3 development cohort only. The 1,409 evaluation accounts are excluded from segmentation.

## Where is billing concentrated?

The 5,634 development accounts carry 364,969.45 in recorded monthly charges. Of this, 254,394.50 belongs to 4,139 retained accounts and 110,574.95 to 1,495 churned accounts. The latter is historical billing associated with departures. The file contains no cancellation dates, margins or evidence that an intervention would have recovered those amounts. Currency is unspecified.

Contract | Accounts | Departures | Churn | Monthly charges | Monthly charges of churned accounts
---|---:|---:|---:|---:|---:
Month-to-month | 3,086 | 1,323 | 42.87% | 204,007.15 | 95,786.10
One year | 1,192 | 132 | 11.07% | 77,448.60 | 11,423.95
Two year | 1,356 | 40 | 2.95% | 83,513.70 | 3,364.90

Investigate onboarding and billing clarity among month-to-month customers first. Their high departure count and substantial historical billing make this a useful segment for a controlled pilot.

## What else merits investigation?

- Electronic check had 851 departures among 1,865 accounts (45.63%). Review payment friction and compare similar plans before redesigning payments.
- Observed churn was 47.52% at 0–12 months, 28.75% at 13–24, 20.55% at 25–48 and 9.62% at 49 or more. Different accounts populate each band. This cannot establish a survival curve.
- For this analysis, high value means monthly charges at or above the observed 90th percentile of 103.10. Including ties yields 566 accounts, 138 departures and 61,372.00 in monthly charges. Two-year contracts rank first by total monthly billing in this subset, while month-to-month contracts have the largest billing associated with departures. This definition measures price, not lifetime profit.
- Among 4,421 internet accounts, security adoption was 37.03% and support adoption was 37.37%. Investigate whether eligible customers understand these services.
- Among contract and internet combinations with at least 100 accounts, observed retention ranged from 45.51% for month-to-month fiber to 98.98% for two-year accounts without internet. Here retention means the share labeled No. The size cutoff is a reporting choice. Different plan mixes limit causal interpretation.

## Reproduce on Windows

PostgreSQL binaries default to C:\Program Files\PostgreSQL\18\bin. Set PG_BIN to another binary directory if needed. From the project root with .venv active run

```powershell
uv pip install -r requirements-sql.txt
python -m src.sql_analytics
python -m unittest discover -s tests -v
```

The runner creates a dedicated cluster under .localpg on first use. It starts the cluster on 127.0.0.1 port 55483, connects to database postgres, verifies or loads the snapshot in a transaction, exports aggregates and stops the server. Keep the local cluster and generated plaintext password private. Both are ignored by Git. The owner account is for local development only. The development view scopes queries but does not enforce user permissions. The runner refuses mismatched existing table contents. Use a separate cluster for another snapshot.

## Reading the SQL

The [schema](../sql/schema.sql) joins one partition assignment to each account by primary and foreign key. NUMERIC preserves cents, and NULL preserves unknown charges. SQLAlchemy manages transactions and psycopg connects to PostgreSQL. The [query file](../sql/analysis_queries.sql) contains eight named statements. Each produces a matching sql_*.csv in [metrics](metrics/).

- GROUP BY calculates rates per segment. Averaging a boolean cast to integer gives the share of true values. FILTER restricts a single aggregate without changing other denominators.
- CASE assigns tenure bands. A common table expression names that intermediate result. HAVING filters groups after aggregation.
- A percentile subquery sets the billing cutoff. DENSE_RANK orders aggregated billing without merging contracts tied in rank.
- A lateral join expands each eligible account into six service records. Count each service separately to avoid multiplying customer totals.

The runner compares database rows against the input and checks all eight outputs against Pandas before commit. Money is checked in cents and percentages to four decimal places. Automated export tests include a deliberate one-cent discrepancy.
