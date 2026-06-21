import plotly.graph_objects as go
import streamlit as st

from core.styles import COLORS, PLOTLY_THEME
from ui.components import page_header, section, panel_open, panel_close, kpi_grid


def render(frames):
    s = frames["summary"]
    rep = frames["repeat_offenders"]

    page_header(
        "Vehicle Intelligence",
        "🔁 Repeat Offender Tracking",
        f"{s['repeat_offenders']:,} vehicles have 2+ recorded violations — a small population responsible "
        "for a disproportionate share of chronic illegal parking. Prioritizing these for warnings or "
        "fines has outsized enforcement leverage.",
    )

    kpi_grid([
        {"icon": "🔁", "value": f"{s['repeat_offenders']:,}", "label": "Repeat-Offender Vehicles", "glow": COLORS["accent"]},
        {"icon": "🚗", "value": f"{s['unique_vehicles']:,}", "label": "Total Unique Vehicles", "glow": COLORS["blue"]},
        {"icon": "📈", "value": f"{rep.violation_count.max():,}", "label": "Most Violations by One Vehicle", "glow": COLORS["red"]},
        {"icon": "📊", "value": f"{(s['repeat_offenders']/s['unique_vehicles']*100):.1f}%", "label": "Share of All Vehicles", "glow": COLORS["accent2"]},
    ])

    c1, c2 = st.columns([1.4, 1])
    with c1:
        section("Top 25 Repeat Offenders")
        panel_open()
        fig = go.Figure(go.Bar(
            x=rep.violation_count, y=rep.vehicle_number, orientation="h",
            marker_color=COLORS["red"],
        ))
        fig.update_layout(**PLOTLY_THEME, height=560, yaxis=dict(autorange="reversed", tickfont=dict(size=10)),
                           xaxis=dict(title="Violation count", gridcolor=COLORS["border"]))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        panel_close()

    with c2:
        section("Offender Detail")
        panel_open()
        chosen = st.selectbox("Select vehicle", rep.vehicle_number.tolist())
        row = rep[rep.vehicle_number == chosen].iloc[0]
        st.markdown(f"""
        <div style="font-size:1.4rem;font-weight:800" class="mono">{row.vehicle_number}</div>
        <div class="muted" style="margin:6px 0">{row.vehicle_type.title()}</div>
        <hr class="thin">
        <div class="muted" style="font-size:0.82rem">Total recorded violations</div>
        <div style="font-size:1.8rem;font-weight:800;color:{COLORS['red']}">{row.violation_count}</div>
        <div class="muted" style="font-size:0.82rem;margin-top:10px">Most frequent location</div>
        <div style="font-size:0.85rem;font-weight:600">{row.top_location}</div>
        """, unsafe_allow_html=True)
        panel_close()
