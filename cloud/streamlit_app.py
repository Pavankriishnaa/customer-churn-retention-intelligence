"""Community Cloud entry point. Run from the repository root."""
import sys
from pathlib import Path

import requests
import streamlit as st

root = str(Path(__file__).resolve().parents[1])
if root not in sys.path:
    sys.path.insert(0, root)

from cloud.demo import Demo
from dashboard.app import main


@st.cache_resource(show_spinner="Verifying the IBM sample and preparing the demo…")
def load_demo():
    # Only public reference data and the fitted pipeline are shared across sessions.
    return Demo()


try:
    demo = load_demo()
except (requests.RequestException, OSError, ValueError):
    st.error("The verified demo could not start. Check sample availability and the saved policy.")
    if st.button("Retry"):
        st.rerun()
    st.stop()

main(api=demo.api, snapshot=demo.snapshot, demo=True)
