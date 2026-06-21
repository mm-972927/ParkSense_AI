import plotly.graph_objects as go
import streamlit as st

from core.styles import COLORS, PLOTLY_THEME
from ui.components import page_header, section, panel_open, panel_close, kpi_grid


def render(frames):
    whatif = frames["whatif"]
    base = frames["base_critical_violations"]

    page_header(
        "Decision Support",
        "🧪 What-If Scenario Simulator",
        "Estimates the impact of increased patrol deployment at Critical-priority zones on violations, "
        "commuter delay, and emissions — using a documented diminishing-returns elasticity model "
        "(each +10% patrol presence cuts violations at that zone by ~6%, with saturation).",
    )

    pct = st.select_slider(
        "Simulated increase in patrol presence at Critical zones",
        options=whatif.patrol_increase_pct.tolist(), value=20,
        format_func=lambda x: f"+{x}%",
    )
    row = whatif[whatif.patrol_increase_pct == pct].iloc[0]

    kpi_grid([
        {"icon": "🚨", "value": f"{int(row.violations_prevented):,}", "label": "Violations Prevented", "glow": COLORS["green"]},
        {"icon": "⏱️", "value": f"{row.commuter_delay_hours_recovered:,.0f} hrs", "label": "Commuter Delay Recovered", "glow": COLORS["blue"]},
        {"icon": "🌿", "value": f"{row.est_co2_reduction_pct}%", "label": "Est. CO₂ Reduction (Critical zones)", "glow": COLORS["accent2"]},
        {"icon": "📉", "value": f"{int(row.estimated_violations):,}", "label": f"Remaining Violations (of {base:,})", "glow": COLORS["accent"]},
    ])

    c1, c2 = st.columns(2)
    with c1:
        section("Violations Prevented vs. Patrol Increase")
        panel_open()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=whatif.patrol_increase_pct, y=whatif.violations_prevented,
                                  fill="tozeroy", line=dict(color=COLORS["accent"], width=3)))
        fig.add_vline(x=pct, line_dash="dash", line_color=COLORS["text"])
        fig.update_layout(**PLOTLY_THEME, height=320,
                           xaxis=dict(title="Patrol increase (%)", gridcolor=COLORS["border"]),
                           yaxis=dict(title="Violations prevented", gridcolor=COLORS["border"]))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        panel_close()

    with c2:
        section("Commuter Delay Recovered (hours)")
        panel_open()
        fig = go.Figure()
        fig.add_trace(go.Bar(x=whatif.patrol_increase_pct.astype(str) + "%",
                              y=whatif.commuter_delay_hours_recovered, marker_color=COLORS["blue"]))
        fig.update_layout(**PLOTLY_THEME, height=320,
                           xaxis=dict(title="Patrol increase"),
                           yaxis=dict(title="Hours recovered", gridcolor=COLORS["border"]))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        panel_close()

    section("Policy Intervention Recommender")
    panel_open()
    st.markdown(f"""
    <div style="font-size:0.88rem;line-height:1.7">
    At <b style="color:{COLORS['accent']}">+{pct}%</b> patrol presence, an estimated
    <b style="color:{COLORS['green']}">{int(row.violations_prevented):,}</b> violations are prevented across
    Critical zones — but zones that stay <b>Critical day after day</b> indicate a structural bottleneck that
    patrolling alone can't fix. For those, the system recommends:
    <ul style="margin-top:8px">
    <li>🅿️ Convert free on-street parking to a <b>high-tariff smart parking zone</b></li>
    <li>🚧 Install <b>physical barriers / bollards</b> at chronic wrong-parking junctions</li>
    <li>🚦 Re-evaluate <b>signal timing & lane geometry</b> if a 2-lane carriageway is absorbing highway-level demand</li>
    </ul>
    </div>
    """, unsafe_allow_html=True)
    panel_close()
