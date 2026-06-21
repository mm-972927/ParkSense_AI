import plotly.graph_objects as go
import streamlit as st

from core.styles import COLORS, PLOTLY_THEME
from ui.components import page_header, section, panel_open, panel_close, kpi_grid


FEATURE_LABELS = {
    "cluster_id": "Zone Identity", "weekday_num": "Day of Week", "hour": "Hour of Day",
    "is_peak": "Peak-Hour Flag", "is_weekend": "Weekend Flag", "severity_avg": "Avg. Severity",
    "repeat_rate": "Repeat-Offender Rate", "risk_score": "Historical Risk Score",
}


def render(frames):
    s = frames["summary"]
    hs = frames["hotspots"]
    fc = frames["forecast"]
    fi = frames["feature_importance"]

    page_header(
        "Predictive Intelligence",
        "🔮 Forecasting Future Hotspots",
        "A RandomForest regressor trained on historical hour/weekday violation patterns per zone "
        "forecasts expected violation volume for the next 2 hours — shifting enforcement from "
        "mapping the past to anticipating the future.",
    )

    kpi_grid([
        {"icon": "🎯", "value": f"±{s['model_mae']}", "label": "Mean Absolute Error (violations/hr)", "glow": COLORS["accent"]},
        {"icon": "🌲", "value": "RandomForest", "label": "Model Architecture", "glow": COLORS["blue"]},
        {"icon": "📊", "value": f"{len(hs):,}", "label": "Zones Forecasted", "glow": COLORS["green"]},
        {"icon": "⏱️", "value": "2-hour", "label": "Forecast Horizon", "glow": COLORS["accent2"]},
    ])

    c1, c2 = st.columns([1.3, 1])
    with c1:
        section("Predicted Violation Hotspots — Next 2 Hours")
        panel_open()
        step = st.radio("Forecast step", [1, 2], format_func=lambda x: f"+{x} hour(s)", horizontal=True)
        top_pred = (
            fc[fc.step == step]
            .merge(hs[["cluster_id", "location", "police_station", "priority"]], on="cluster_id")
            .sort_values("predicted_violations", ascending=False)
            .head(12)
        )
        fig = go.Figure(go.Bar(
            x=top_pred.predicted_violations,
            y=top_pred.location.str.split(",").str[0],
            orientation="h", marker_color=COLORS["accent"],
            text=top_pred.predicted_violations.round(1), textposition="outside",
        ))
        fig.update_layout(**PLOTLY_THEME, height=440, yaxis=dict(autorange="reversed"),
                           xaxis=dict(gridcolor=COLORS["border"], title="Predicted violations"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        panel_close()

    with c2:
        section("What Drives the Prediction?")
        panel_open()
        items = sorted(fi.items(), key=lambda x: -x[1])
        fig = go.Figure(go.Bar(
            x=[v for _, v in items], y=[FEATURE_LABELS.get(k, k) for k, _ in items],
            orientation="h", marker_color=COLORS["blue"],
        ))
        fig.update_layout(**PLOTLY_THEME, height=300, yaxis=dict(autorange="reversed"),
                           xaxis=dict(gridcolor=COLORS["border"], title="Feature importance"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.markdown(
            '<div class="muted" style="font-size:0.8rem;margin-top:8px">'
            'Time-of-day and a zone\'s historical risk score dominate the forecast — confirming that '
            'enforcement timing matters as much as enforcement location.</div>',
            unsafe_allow_html=True,
        )
        panel_close()

        section("Contextual Signals (Roadmap)")
        panel_open()
        st.markdown("""
        <div class="muted" style="font-size:0.85rem;line-height:1.7">
        The model currently uses temporal + zone-history features only. Accuracy improves further by ingesting:
        <ul style="margin-top:6px">
        <li>🌧️ <b>Weather data</b> — rain shifts parking behaviour and spikes congestion</li>
        <li>🚇 <b>Metro/BMTC schedules</b> — commuter surges near stations</li>
        <li>🏟️ <b>Event calendars</b> — Chinnaswamy Stadium matches, festivals in Shivajinagar</li>
        </ul>
        </div>
        """, unsafe_allow_html=True)
        panel_close()
