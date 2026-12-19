"""Run from the repository root with python -m streamlit run dashboard/app.py."""
import csv

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from dashboard.core import BANDS, api, parse_csv, results, segment, snapshot, table
from src.feature_engineering import ADDONS, INPUTS

PAGES = ["Executive Overview", "Customer Analytics", "Churn Analysis", "Statistical Insights",
         "Model Performance", "Individual Customer Prediction", "Batch Customer Prediction",
         "Explainable AI", "Revenue Risk Analysis", "Retention Recommendations"]
TEAL, BLUE, GOLD, RED = "#087F74", "#376BB1", "#D28A22", "#BF495B"
COLORS = dict(zip(BANDS, [TEAL, BLUE, GOLD, RED]))


# Keep machine-readable names in API requests, model inputs and CSV exports.
LABELS = {
    "gender": "Gender", "SeniorCitizen": "Senior citizen", "PhoneService": "Phone service",
    "MultipleLines": "Multiple phone lines", "InternetService": "Internet service",
    "PaperlessBilling": "Paperless billing", "PaymentMethod": "Payment method",
    "OnlineSecurity": "Online security", "OnlineBackup": "Online backup",
    "DeviceProtection": "Device protection", "TechSupport": "Technical support",
    "StreamingTV": "Streaming TV", "StreamingMovies": "Streaming movies",
    "MonthlyCharges": "Monthly charges", "TotalCharges": "Total charges",
    "tenure": "Tenure (months)", "ServiceCount": "Service count",
    "HistoricalMonthly": "Past monthly average", "TenureBand": "Tenure band",
    "SpendBand": "Spending band", "EarlyFlexible": "First year, monthly plan",
    "HasProtection": "Security or protection", "risk": "Risk level",
    "tpr": "True positive rate", "fpr": "False positive rate", "n": "Accounts",
    "fpr_low": "FPR lower bound", "fpr_high": "FPR upper bound",
    "holm_p": "Holm-adjusted p", "reject_05": "Reject at 5%", "p": "p-value",
    "high_or_critical": "High or critical", "expected_loss": "Expected loss",
}


def label_for(key):
    return LABELS.get(key, key.replace("_", " ").capitalize())


def show_table(frame):
    if "field" in frame:
        frame = frame.assign(field=frame.field.map(label_for))
    if "drivers" in frame:
        frame = frame.assign(drivers=frame.drivers.map(
            lambda value: ", ".join(label_for(k) for k in value.split(", "))))
    st.dataframe(frame, hide_index=True, column_config={k: label_for(k) for k in frame})


def kpis(pairs):
    for col, (label, value) in zip(st.columns(len(pairs)), pairs):
        col.metric(label, value)


def chart(fig, height=350):
    horizontal = any(getattr(trace, "orientation", None) == "h" for trace in fig.data)
    fig.update_xaxes(automargin=True, title_standoff=10)
    fig.update_yaxes(automargin=True, title_standoff=10)
    fig.update_layout(height=height, margin=dict(l=138 if horizontal else 72, r=24, b=65, t=18),
                      legend=dict(orientation="h", y=1.12), font_size=13)
    st.plotly_chart(fig, width="stretch", theme=None, config={"displaylogo": False})


def download(frame, name):
    st.download_button("Download " + name.replace("_", " "), frame.to_csv(index=False),
                       name + ".csv", "text/csv", on_click="ignore")


def bars(frame, x, y, label, horizontal=False):
    if x == "feature":
        frame = frame.assign(feature=frame.feature.map(label_for))
    args = dict(color="risk", color_discrete_map=COLORS) if x == "risk" else dict(color_discrete_sequence=[TEAL])
    fmt = {"churn_rate": ".1%", "expected_loss": ",.2f", "mean_abs_shap": ".3f"}
    fig = px.bar(frame, x=y if horizontal else x, y=x if horizontal else y,
                 orientation="h" if horizontal else "v", text_auto=fmt.get(y, True),
                 labels={x:"", y:label}, **args)
    fig.update_layout(showlegend=False)
    fig.update_traces(textangle=0)
    if y == "expected_loss" and x == "risk":
        fig.update_traces(textposition="outside", cliponaxis=False, texttemplate="%{y:,.0f}")
        fig.update_yaxes(range=[0, max(1, frame[y].max() * 1.18)])
    if y == "churn_rate":
        fig.update_yaxes(tickformat=".0%")
    chart(fig, 430 if horizontal else 350)


def effects(frame, y):
    top = frame.loc[frame[y].abs().nlargest(12).index].sort_values(y)
    top = top.assign(feature=top.feature.map(label_for))
    fig = px.bar(top, y="feature", x=y, orientation="h", labels={"feature":"", y:"Log odds"})
    fig.update_traces(marker_color=[RED if v > 0 else TEAL for v in top[y]])
    chart(fig, 400)


def individual(data, api):
    st.caption("Try the prefilled example or edit the fields, then select Score and explain below.")
    def choose(k):
        choices = list(data[k].drop_duplicates())
        if k == "SeniorCitizen":
            return st.selectbox(label_for(k), choices, format_func=lambda v: "Yes" if v else "No")
        return st.selectbox(label_for(k), choices)
    with st.container(border=True):
        a, b, c = st.columns(3)
        with a:
            st.markdown("**Account**")
            values = {k: choose(k) for k in ["gender","SeniorCitizen","Partner","Dependents"]}
            values["tenure"] = st.number_input("Tenure in months", 0, value=int(data.tenure.iloc[0]))
        with b:
            st.markdown("**Billing**")
            for k in ["Contract","PaperlessBilling","PaymentMethod"]:
                values[k] = choose(k)
            values["MonthlyCharges"] = st.number_input("Monthly charges", 0., value=float(data.MonthlyCharges.iloc[0]))
            missing = values["tenure"] == 0 and st.checkbox("Total unavailable")
            values["TotalCharges"] = None if missing else st.number_input(
                "Total charges", 0., value=float(data.TotalCharges.fillna(0).iloc[0]))
        with c:
            st.markdown("**Services**")
            values["PhoneService"] = choose("PhoneService")
            values["MultipleLines"] = ("No phone service" if values["PhoneService"] == "No"
                                       else st.selectbox(label_for("MultipleLines"), ["No","Yes"],
                                            index=int(data.MultipleLines.iloc[0]=="Yes")))
            values["InternetService"] = choose("InternetService")
            for k in ADDONS:
                values[k] = ("No internet service" if values["InternetService"] == "No" else
                             "Yes" if st.checkbox(label_for(k), value=data[k].iloc[0]=="Yes") else "No")
    if st.button("Score and explain", type="primary"):
        r = api("explain", values)
        kpis([("Churn score", f"{r['churn_probability']:.2%}"), ("Risk", r["risk_category"]),
              ("Flagged", "Yes" if r["predicted_churn"] else "No"),
              ("Expected loss", f"{r['expected_monthly_revenue_at_risk']:,.2f}")])
        st.info(" · ".join(r["recommendations"]))
        st.caption("Largest signed SHAP effects. Red increases the score and green decreases it.")
        effects(pd.DataFrame(r["contributions"]), "log_odds")
        download(results([r]), "prediction")


def batch(api):
    st.write("Upload 1–100 accounts. Exclude identifiers and outcomes. Results follow the original row order.")
    st.download_button("Download blank template", ",".join(INPUTS)+"\n", "template.csv", "text/csv", on_click="ignore")
    file = st.file_uploader("CSV with 19 predictors", type="csv", max_upload_size=1)
    if file and st.button("Score batch", type="primary"):
        rows = parse_csv(file.getvalue().decode("utf-8-sig"), INPUTS)
        output = results(api("predict/batch", {"customers": rows}))
        show_table(output)
        download(output, "batch_predictions")


def main(api=api, snapshot=snapshot, *, demo=False):
    st.set_page_config(page_title="Retention | Telco", page_icon="📊", layout="wide")
    st.markdown("""<style>
    .block-container{padding-top:2.4rem;padding-bottom:3rem;max-width:1480px}
    [data-testid="stMetric"]{border:1px solid #889baa50;border-radius:12px;padding:12px 16px;
    border-top:3px solid #17998d}
    [data-testid="stMetricValue"]{font-size:1.65rem}
    </style>""", unsafe_allow_html=True)
    st.sidebar.markdown("### ◈  Telco  /  Retention")
    page = st.sidebar.radio("Workspace", PAGES)
    st.caption("CUSTOMER INTELLIGENCE   /   " + str(PAGES.index(page)+1).zfill(2))
    st.title(page)
    if demo:
        st.sidebar.info("Portfolio demo · Public IBM sample. Use synthetic inputs only.")
    if page in [PAGES[5], PAGES[6]]:
        mode = "In-app scoring" if demo else "Local FastAPI"
        st.caption(f"{mode}  ·  One-month exposure is illustrative. Offers need testing.")
        try:
            info = api("model/info")
            st.sidebar.caption(f"Connected · {info['model']} · cutoff {info['threshold']} · {info['version'].split('-')[0]}")
            if page == PAGES[5]:
                individual(snapshot()[INPUTS], api)
            else:
                batch(api)
        except (requests.RequestException, UnicodeError, csv.Error):
            st.error("Use a valid UTF-8 CSV." if demo else "Check the local API on port 8000 and use a valid UTF-8 CSV.")
        except ValueError as error:
            st.error(str(error))
        return

    if page in [PAGES[i] for i in (0, 1, 2, 8, 9)]:
        data = snapshot()
        st.sidebar.divider()
        st.sidebar.markdown("**Historical cohort**")
        source = data
        for key, label in [("Contract","Contract"),("InternetService","Internet"),("risk","Risk")]:
            options = BANDS if key=="risk" else sorted(source[key].unique())
            selected = st.sidebar.multiselect(label, options, placeholder="All", key="filter_"+key)
            if selected:
                data = data[data[key].isin(selected)]
        st.caption(f"Historical evaluation · {len(data):,} selected accounts · Monthly billing in dataset currency units")
        if data.empty:
            st.info("No matching accounts. Clear a sidebar filter.")
            return
        risk = segment(data, "risk")
        flagged = data[data.eligible]
        if page == PAGES[0]:
            locked = table("holdout_metrics").set_index("policy").loc["locked"]
            kpis([("Customers", f"{len(data):,}"), ("Churn rate", f"{data.Churn.eq('Yes').mean():.1%}"),
                  ("Retained", f"{data.Churn.eq('No').sum():,}"), ("High + critical", f"{len(flagged):,}")])
            kpis([("Monthly billing", f"{data.MonthlyCharges.sum():,.2f}"),
                  ("Expected loss", f"{data.expected_monthly_loss.sum():,.2f}"),
                  ("ROC-AUC · full cohort", f"{locked.roc_auc:.3f}"), ("Recall · full cohort", f"{locked.recall:.1%}")])
            left, right = st.columns(2)
            with left:
                st.subheader("Accounts by risk")
                bars(risk, "risk", "accounts", "Accounts")
            with right:
                st.subheader("Expected loss by risk")
                bars(risk, "risk", "expected_loss", "Monthly exposure")
            st.caption("Monthly charges proxy recurring billing. Expected loss assumes one full bill at risk. The forecast horizon is unverified.")
            download(risk, "risk_overview")
        elif page in (PAGES[1], PAGES[2]):
            field = st.selectbox("Compare by", ["Contract","PaymentMethod","InternetService","TechSupport","Tenure band"], format_func=label_for)
            data = data.copy()
            data["Tenure band"] = pd.cut(data.tenure, [-1,12,24,48,float("inf")],
                                         labels=["0–12","13–24","25–48","49+"])
            report = segment(data, field)
            measure = "accounts" if page == PAGES[1] else "churn_rate"
            bars(report, field, measure, "Accounts" if measure=="accounts" else "Observed churn share")
            show_table(report)
            st.caption("Rates use the accounts in each segment. Small segments can have unstable rates.")
            download(report, "segment_report")
        elif page == PAGES[8]:
            st.write("Expected loss is score × monthly charge. It is an illustrative one-month estimate.")
            report = segment(data, st.selectbox("Group exposure by", ["risk","Contract","PaymentMethod"], format_func=label_for))
            bars(report, report.columns[0], "expected_loss", "Expected loss")
            show_table(report)
            download(report, "revenue_risk")
        else:
            st.write("Suggested actions can overlap. Test them against usual care before rollout.")
            if len(flagged):
                counts = flagged.recommendations.str.split(" | ", regex=False).explode().value_counts()
                actions = counts.rename_axis("action").reset_index(name="accounts")
                show_table(actions)
                download(actions, "suggested_actions")
            else:
                st.info("No eligible accounts in this selection.")
            capacity = st.slider("Maximum contacts", 1, 200, 100)
            cost = st.number_input("Cost per attempted contact", 0., value=5.)
            rate = st.slider("Assumed relative churn reduction (%)", 0, 100, 10)
            top = flagged.nsmallest(capacity, "priority")
            spend = cost * len(top)
            saved = top.expected_monthly_loss.sum()*rate/100
            kpis([("Contacts", len(top)), ("Spend", f"{spend:,.2f}"), ("Protected billing", f"{saved:,.2f}"),
                  ("After outreach cost", f"{saved-spend:,.2f}")])
            st.caption("Simulation only. Uniform relative effect, one bill saved, no margins or discounts.")
            download(pd.DataFrame([dict(contacts=len(top), cost=cost, effect_pct=rate, spend=spend,
                                        protected=saved, after_cost=saved-spend)]), "pilot_scenario")
    elif page == PAGES[3]:
        st.caption("Phase 4 · Development cohort · Fixed estimates")
        intervals = table("stats_intervals")
        st.subheader("95% confidence intervals")
        st.caption("Churn share is an illustrative binomial benchmark because the split fixed the class counts.")
        show_table(intervals)
        tests = table("stats_tests")
        st.subheader("Association tests")
        st.caption("Holm adjustment controls multiple testing. Compare effects within the same metric. Associations cannot establish causality.")
        display = tests[["test","statistic","metric","effect","p","holm_p","reject_05","diagnostic"]].copy()
        for column in ["p", "holm_p"]:
            display[column] = display[column].map("{:.3g}".format)
        show_table(display)
        download(tests, "statistical_tests")
    elif page == PAGES[4]:
        st.caption("Phase 8 · Full evaluation cohort · Fixed policy")
        m = table("holdout_metrics").set_index("policy").loc["locked"]
        kpis([(title, f"{m[k]:.3f}") for k, title in [
            ("roc_auc", "ROC-AUC"), ("ap", "Average precision"),
            ("precision", "Precision"), ("recall", "Recall")]])
        a,b = st.columns(2)
        with a:
            st.subheader("ROC curve")
            fig = px.line(table("holdout_roc"), x="fpr", y="tpr", labels={"fpr":"False positive rate","tpr":"Recall"})
            fig.add_shape(type="line",x0=0,y0=0,x1=1,y1=1,line_dash="dot")
            chart(fig)
        with b:
            st.subheader(f"Confusion matrix · cutoff {m.threshold:.2f}")
            chart(px.imshow([[m.tn,m.fp],[m.fn,m.tp]], x=["Stay","Leave"], y=["Stay","Leave"],
                            labels=dict(x="Predicted",y="Observed"), text_auto=True, color_continuous_scale="Teal", aspect="auto"))
        st.caption("Check false positives by group before outreach. Scores near the cutoff showed a calibration gap.")
        show_table(table("xai_groups")[["field","level","n","tpr","fpr","fpr_low","fpr_high"]])
        download(table("holdout_metrics"), "policy_metrics")
    else:
        st.caption("Phase 9 · Full evaluation cohort · Effects describe the fitted model only.")
        choice = st.radio("SHAP view", ["Global","Upper example","Lower example"], horizontal=True)
        if choice == "Global":
            frame = table("xai_global_shap")
            st.write("Mean absolute contribution in log odds. Magnitude does not show direction.")
            bars(frame.head(10).iloc[::-1], "feature", "mean_abs_shap", "Mean absolute SHAP", True)
        else:
            frame = table("xai_local")
            frame = frame[frame.example == choice.split()[0].lower()]
            st.write(f"Score {frame.probability.iloc[0]:.2%} · Red raises the score, green lowers it.")
            effects(frame, "contribution")
        download(frame, "shap_effects")


if __name__ == "__main__":
    main()

