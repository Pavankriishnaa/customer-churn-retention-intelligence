"""Load the validated snapshot and reconcile PostgreSQL aggregates with pandas."""
import re
from decimal import Decimal

import pandas as pd
from sqlalchemy import Numeric, create_engine, text

from src.eda import ROOT, REPORTS, cohorts
from src.local_postgres import manage, url

SQL = ROOT / "sql"
OUT = REPORTS / "metrics"


def prepare():
    dev, held = cohorts()
    full = pd.concat([dev, held]).rename_axis("customer_id")
    full.columns = [re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower() for name in full]
    full = full.rename(columns={"churn": "churned", "streaming_t_v": "streaming_tv"})
    for name in ["partner", "dependents", "phone_service", "paperless_billing", "churned"]:
        full[name] = full[name].map({"Yes": True, "No": False})
    for name in ["monthly_charges", "total_charges"]:
        full[name] = full[name].map(lambda x: Decimal(str(x)) if pd.notna(x) else None)
    keys = pd.DataFrame({"cohort": ["development"]*len(dev) + ["reserved"]*len(held)}, index=full.index)
    return full, keys, dev


def load(conn, full, keys):
    conn.exec_driver_sql((SQL / "schema.sql").read_text(encoding="utf8"))
    for name, frame in [("customer", full), ("partition_key", keys)]:
        if not conn.exec_driver_sql(f"SELECT EXISTS(SELECT FROM churn.{name})").scalar():
            money = {k: Numeric(12, 2) for k in ("monthly_charges", "total_charges") if k in frame}
            frame.to_sql(name, conn, schema="churn", if_exists="append", chunksize=500, dtype=money)
        actual = pd.read_sql_query(text(f"SELECT * FROM churn.{name}"), conn,
                                   index_col="customer_id", coerce_float=False)
        pd.testing.assert_frame_equal(actual.sort_index(), frame.sort_index(),
                                      check_dtype=False, check_exact=True)


def queries():
    source = (SQL / "analysis_queries.sql").read_text(encoding="utf8")
    for section in source.split("-- name: ")[1:]:
        name, query = section.split("\n", 1)
        yield name.strip(), query


def verify(results, d, full):
    # Compare independently against the original development frame in integer cents.
    left = d.Churn.eq("Yes")
    cents = (100*d.MonthlyCharges).round().astype(int)
    totals = (100*d.TotalCharges).round()
    o = results["overview"].iloc[0]
    def check(condition):
        if not condition:
            raise ValueError("SQL and pandas disagree")
    def amount(value, expected):
        check(round(value*100) == expected)
    def rate(value, numerator, denominator):
        check(abs(value - 100*numerator/denominator) <= .000051)
    check(len(results["snapshot"]) == len(results["overview"]) == 1)
    snapshot = results["snapshot"].iloc[0]
    check(snapshot.accounts == len(full) and snapshot.departures == full.churned.sum())
    check(snapshot.missing_totals == full.total_charges.isna().sum())
    rate(snapshot.churn_pct, full.churned.sum(), len(full))
    check(o.accounts == len(d) and o.departures == left.sum() and o.retained == (~left).sum())
    rate(o.churn_pct, left.sum(), len(d))
    amount(o.monthly_billed, cents.sum())
    amount(o.departed_monthly, cents[left].sum())
    amount(o.retained_monthly, cents[~left].sum())
    bands = pd.cut(d.tenure, [-1,12,24,48,float("inf")], labels=False)
    check(set(results["tenure"].band) == {"01 | 0-12", "02 | 13-24", "03 | 25-48", "04 | 49+"})
    premium = cents >= cents.sort_values().iloc[(9*len(d)+9)//10-1]
    ranks = cents[premium].groupby(d.Contract).sum().rank(method="dense", ascending=False)
    for name, field in [("contracts", "contract"), ("payments", "payment_method"),
                        ("tenure", "band"), ("high_value", "contract")]:
        table = results[name]
        check(table[field].is_unique)
        check(table.accounts.sum() == (premium.sum() if name == "high_value" else len(d)))
        for row in table.itertuples():
            if name == "tenure":
                mask = bands.eq(int(row.band[:2])-1)
                rate(row.retention_pct, (~left & mask).sum(), mask.sum())
            elif name == "payments":
                mask = d.PaymentMethod.eq(row.payment_method)
            else:
                mask = d.Contract.eq(row.contract)
                if name == "high_value":
                    mask &= premium
                    amount(row.group_min, cents[mask].min())
                    check(row.billing_rank == ranks[row.contract])
                else:
                    amount(row.departed_cumulative, totals[mask & left].sum())
                amount(row.monthly_billed, cents[mask].sum())
                amount(row.departed_monthly, cents[mask & left].sum())
            check(row.accounts == mask.sum() and row.departures == (mask & left).sum())
            if name != "high_value":
                rate(row.churn_pct, row.departures, row.accounts)
    services = dict(Security="OnlineSecurity", Backup="OnlineBackup", Protection="DeviceProtection",
                    Support="TechSupport", TV="StreamingTV", Movies="StreamingMovies")
    check(sorted(results["services"].service) == sorted(services))
    for row in results["services"].itertuples():
        s = d[services[row.service]]
        check(row.eligible == s.ne("No internet service").sum() and row.subscribed == s.eq("Yes").sum())
        rate(row.adoption_pct, row.subscribed, row.eligible)
    counts = d.groupby(["Contract", "InternetService"]).size()
    pairs = results["retention"].set_index(["contract", "internet_service"]).index
    check(pairs.is_unique and set(pairs) == set(counts[counts >= 100].index))
    for row in results["retention"].itertuples():
        mask = d.Contract.eq(row.contract) & d.InternetService.eq(row.internet_service)
        check(row.accounts == mask.sum() >= 100 and row.retained == (mask & ~left).sum())
        rate(row.retention_pct, row.retained, row.accounts)


def run():
    full, keys, dev = prepare()
    with create_engine(url(), hide_parameters=True).begin() as conn:
        load(conn, full, keys)
        results = {name: pd.read_sql_query(text(q), conn) for name, q in queries()}
        verify(results, dev, full)
    for name, table in results.items():
        table.to_csv(OUT / f"sql_{name}.csv", index=False)
        print(name, table.to_string(index=False), sep="\n")


if __name__ == "__main__":
    manage("start")
    try:
        run()
    finally:
        manage("stop")

