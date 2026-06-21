import plotly.graph_objects as go
import streamlit as st

from core.styles import COLORS, PLOTLY_THEME, PRIORITY_COLOR
from ui.components import page_header, section, panel_open, panel_close, hotspot_row, factor_bar, chip


def render(frames):
    hs = frames["hotspots"]
    heat = frames["heatmap"]

    page_header(
        "Spatial Intelligence",
        "🗺️ Hotspot Detection & Explainable Risk Scoring",
        "Hotspots are found with density-based clustering (DBSCAN), so zone shapes follow real-world "
        "bottlenecks — not artificial grid squares. Each risk score is fully explainable.",
    )

    f1, f2, f3 = st.columns(3)
    with f1:
        priority_filter = st.multiselect("Priority", ["Critical", "High", "Medium", "Low"],
                                          default=["Critical", "High"])
    with f2:
        stations = sorted(hs.police_station.dropna().unique().tolist())
        station_filter = st.multiselect("Police Station", stations, default=[])
    with f3:
        min_vol = st.slider("Min. violation volume", 0, int(hs.volume.max()), 0, step=10)

    filtered = hs.copy()
    if priority_filter:
        filtered = filtered[filtered.priority.isin(priority_filter)]
    if station_filter:
        filtered = filtered[filtered.police_station.isin(station_filter)]
    filtered = filtered[filtered.volume >= min_vol]

    c1, c2 = st.columns([1.6, 1])
    with c1:
        section(f"Hotspot Map — {len(filtered)} zones shown")
        panel_open()
        fig = go.Figure()
        fig.add_trace(go.Scattermapbox(
            lat=heat.latitude, lon=heat.longitude, mode="markers",
            marker=dict(size=3, color=COLORS["border"], opacity=0.35),
            name="Raw violations", hoverinfo="skip",
        ))
        fig.add_trace(go.Scattermapbox(
            lat=filtered.lat, lon=filtered.lon, mode="markers",
            marker=dict(
                size=(filtered.volume.clip(upper=2000) / filtered.volume.clip(upper=2000).max() * 28 + 6),
                color=filtered.priority.map(PRIORITY_COLOR), opacity=0.85,
            ),
            text=filtered.apply(lambda r: f"{r.location.split(',')[0]}<br>Score: {r.risk_score} ({r.priority})<br>{r.volume:,} violations", axis=1),
            hoverinfo="text", name="Hotspots",
        ))
        fig.update_layout(
            **PLOTLY_THEME, height=560, showlegend=False,
            mapbox=dict(style="carto-positron", center=dict(lat=12.97, lon=77.59), zoom=10.3),
        )
        st.plotly_chart(fig, use_container_width=True, config={
            "displayModeBar": True,
            "modeBarButtonsToAdd": ["zoomInMapbox", "zoomOutMapbox", "resetViewMapbox"],
            "modeBarButtonsToRemove": ["select2d", "lasso2d"],
            "displaylogo": False,
        })
        panel_close()

    with c2:
        section("Ranked Zones")
        panel_open()
        st.markdown('<div style="max-height:560px;overflow-y:auto;padding-right:6px">', unsafe_allow_html=True)
        for i, row in filtered.head(30).reset_index(drop=True).iterrows():
            hotspot_row(i + 1, row.location, row.police_station, int(row.volume),
                        row.top_violation, row.risk_score, row.priority)
        st.markdown('</div>', unsafe_allow_html=True)
        panel_close()

    section("Explainable AI — Why is a zone Critical?")
    panel_open()
    options = filtered.sort_values("risk_score", ascending=False).location.tolist()
    if options:
        chosen = st.selectbox("Select a hotspot to break down its risk score", options)
        row = filtered[filtered.location == chosen].iloc[0]
        cc1, cc2 = st.columns([1, 1.4])
        with cc1:
            st.markdown(f"""
            <div style="font-size:0.95rem;font-weight:700">{row.location}</div>
            <div class="muted" style="margin:6px 0">{row.police_station} · {row.junction_name}</div>
            <div style="font-size:2.2rem;font-weight:800;color:{PRIORITY_COLOR[row.priority]};margin:10px 0">{row.risk_score}/100</div>
            {chip(row.priority + ' Priority', PRIORITY_COLOR[row.priority])}
            <hr class="thin">
            <div class="muted" style="font-size:0.8rem">Total violations: <b style="color:{COLORS['text']}">{row.volume:,}</b></div>
            <div class="muted" style="font-size:0.8rem">Repeat vehicles: <b style="color:{COLORS['text']}">{row.repeat_vehicles:,}</b></div>
            <div class="muted" style="font-size:0.8rem">Peak-hour share: <b style="color:{COLORS['text']}">{row.peak_rate*100:.0f}%</b></div>
            <div class="muted" style="font-size:0.8rem">Most common violation: <b style="color:{COLORS['text']}">{row.top_violation.title()}</b></div>
            """, unsafe_allow_html=True)
        with cc2:
            st.markdown('<div style="padding-top:8px">', unsafe_allow_html=True)
            factor_bar("Violation Volume", row.factor_volume_pct, COLORS["accent"])
            factor_bar("Avg. Severity", row.factor_severity_pct, COLORS["blue"])
            factor_bar("Repeat Offenders", row.factor_repeat_pct, COLORS["green"])
            factor_bar("Peak-Hour Concentration", row.factor_peak_pct, COLORS["yellow"])
            st.markdown(
                f'<div class="muted" style="font-size:0.78rem;margin-top:10px">'
                f'Formula: <span class="mono">Risk = 40% Volume + 25% Severity + 20% Repeat-rate + 15% Peak-hour rate</span>'
                f'</div>', unsafe_allow_html=True
            )
            st.markdown('</div>', unsafe_allow_html=True)
    panel_close()
