"""Run through stdin in the dashboard container with the API running."""
from streamlit.testing.v1 import AppTest

from dashboard.core import api, snapshot


def check_dashboard():
    if api("health")["status"] != "ready" or len(snapshot()) != 1409:
        raise RuntimeError("API or dashboard snapshot unavailable")
    app = AppTest.from_file("dashboard/app.py", default_timeout=60).run()
    pages = app.sidebar.radio[0].options
    if len(pages) != 10 or "Individual Customer Prediction" not in pages:
        raise RuntimeError("Unexpected dashboard navigation")
    for page in pages:
        app.sidebar.radio[0].set_value(page).run()
        if app.exception or app.error:
            raise RuntimeError(f"Failed to load {page}")
        if page == "Individual Customer Prediction":
            next(b for b in app.button if b.label == "Score and explain").click().run()
            if app.exception or app.error or not any(m.label == "Churn score" for m in app.metric):
                raise RuntimeError("Failed to score through the dashboard")
        print(page, "OK")


if __name__ == "__main__":
    check_dashboard()
