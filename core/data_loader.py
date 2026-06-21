"""Centralized, cached data access for the ParkSense AI dashboard."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@st.cache_data(show_spinner=False)
def load_analytics():
    with open(DATA_DIR / "analytics.json") as f:
        return json.load(f)


@st.cache_data(show_spinner=False)
def get_frames():
    """Returns every analytics table as a ready-to-use DataFrame."""
    d = load_analytics()
    return {
        "summary": d["summary"],
        "hotspots": pd.DataFrame(d["hotspots"]),
        "hourly": pd.DataFrame(d["hourly"]).sort_values("hour"),
        "weekday": pd.DataFrame(d["weekday"]),
        "monthly": pd.DataFrame(d["monthly"]),
        "station": pd.DataFrame(d["station"]),
        "vtype": pd.DataFrame(d["vtype"]),
        "violation_breakdown": pd.DataFrame(d["violation_breakdown"]),
        "heatmap": pd.DataFrame(d["heatmap"]),
        "routes": d["routes"],
        "repeat_offenders": pd.DataFrame(d["repeat_offenders"]),
        "forecast": pd.DataFrame(d["forecast"]),
        "feature_importance": d["feature_importance"],
        "whatif": pd.DataFrame(d["whatif"]),
        "base_critical_violations": d["base_critical_violations"],
    }
