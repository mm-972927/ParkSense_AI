import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.styles import COLORS, PLOTLY_THEME, PRIORITY_COLOR
from ui.components import page_header, section, kpi_grid, panel_open, panel_close, hotspot_row

# def render(frames):
    # st.markdown("<h1 style='color:red'>TEST</h1>", unsafe_allow_html=True)
    # ... rest of your code
def render(frames):
    st.markdown("---------", unsafe_allow_html=True)
    s = frames["summary"]
    hs = frames["hotspots"]

    page_header(
        "Bengaluru Traffic Police · Live Intelligence",
        "🅿️ ParkSense AI — Overview",
        "AI-driven parking violation hotspot detection & congestion impact quantification, "
        f"built on {s['total_violations']:,} verified violation records ({s['date_range'][0]} → {s['date_range'][1]}).",
    )

    kpi_grid([
        {"icon": "🚨", "value": f"{s['total_violations']:,}", "label": "Total Violations", "glow": COLORS["accent"]},
        {"icon": "📍", "value": f"{s['total_hotspots']:,}", "label": "Hotspots Detected (DBSCAN)", "glow": COLORS["blue"]},
        {"icon": "🔥", "value": f"{s['critical_zones']:,}", "label": "Critical Priority Zones", "glow": COLORS["red"],
         "delta": f"+{s['high_zones']} High", "delta_color": COLORS["yellow"]},
        {"icon": "🔁", "value": f"{s['repeat_offenders']:,}", "label": "Repeat-Offender Vehicles", "glow": COLORS["green"]},
        {"icon": "🎯", "value": f"±{s['model_mae']}", "label": "Forecast Model MAE / hr", "glow": COLORS["accent2"]},
    ])

    c1, c2 = st.columns([1.3, 1])
    with c1:
        section("Hourly Violation Pattern")
        panel_open()
        hourly = frames["hourly"]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=hourly.hour, y=hourly["count"], marker_color=COLORS["accent"],
                              marker_line_width=0))
        fig.update_layout(**PLOTLY_THEME, height=300, xaxis_title="Hour of Day", yaxis_title="Violations",
                           xaxis=dict(dtick=2, gridcolor=COLORS["border"]), yaxis=dict(gridcolor=COLORS["border"]))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        panel_close()

    with c2:
        section("Priority Distribution")
        panel_open()
        counts = hs["priority"].value_counts().reindex(["Critical", "High", "Medium", "Low"]).fillna(0)
        fig = go.Figure(go.Pie(
            labels=counts.index, values=counts.values, hole=0.62,
            marker=dict(colors=[PRIORITY_COLOR[p] for p in counts.index]),
            textinfo="label+value",
        ))
        fig.update_layout(**PLOTLY_THEME, height=300, showlegend=False)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        panel_close()

    c3, c4 = st.columns(2)
    with c3:
        section("Top Violation Types")
        panel_open()
        vb = frames["violation_breakdown"].head(8)
        fig = go.Figure(go.Bar(
            x=vb["count"], y=vb["violation"].str.title(), orientation="h",
            marker_color=COLORS["blue"],
        ))
        fig.update_layout(**PLOTLY_THEME, height=320, yaxis=dict(autorange="reversed"),
                           xaxis=dict(gridcolor=COLORS["border"]))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        panel_close()

    with c4:
        section("Violations by Vehicle Type")
        panel_open()
        vt = frames["vtype"].head(8)
        fig = go.Figure(go.Bar(
            x=vt["vehicle_type"], y=vt["count"], marker_color=COLORS["accent2"],
        ))
        fig.update_layout(**PLOTLY_THEME, height=320, xaxis=dict(gridcolor=COLORS["border"]),
                           yaxis=dict(gridcolor=COLORS["border"]))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        panel_close()

    section("Top 5 Critical Hotspots — At a Glance")
    for i, row in hs.head(5).iterrows():
        hotspot_row(i + 1, row.location, row.police_station, int(row.volume),
                    row.top_violation, row.risk_score, row.priority)
