import streamlit as st

from core.styles import COLORS
from ui.components import page_header, section, panel_open, panel_close

INTEGRATIONS = [
    ("📷", "CCTV + ANPR Cameras", "Automatic number-plate recognition feeds violation events directly into the "
     "pipeline in real time, removing manual reporting lag and enabling instant repeat-offender flagging."),
    ("📡", "IoT Parking Sensors", "Ground/curb sensors detect occupancy in real time, distinguishing momentary "
     "stops from genuine illegal parking and reducing false positives."),
    ("🚓", "GPS-Enabled Patrol Vehicles", "Live patrol location feeds into the routing engine for true dynamic "
     "re-routing — diverting the nearest unit when a new Critical alert fires."),
    ("🚦", "Live Traffic Feeds", "Real-time speed data (e.g. TomTom Traffic Index, Uber Movement) lets the "
     "congestion model measure actual speed drops instead of inferring impact from violation density alone."),
    ("🌧️", "Weather APIs", "Rain and extreme weather change parking behaviour and spike congestion — a "
     "high-value contextual feature for the predictive model."),
    ("🎫", "Event & Transit Calendars", "Metro arrival schedules and event calendars (stadiums, festivals) "
     "flag predictable demand surges before they happen."),
]


def render(frames):
    page_header(
        "Roadmap",
        "🏙️ Future-Ready Smart City Integration",
        "ParkSense AI is designed as a data-source-agnostic intelligence layer — the architecture below "
        "is built to plug in live feeds as Bengaluru's smart-city sensor network matures.",
    )

    cols = st.columns(3)
    for i, (icon, title, desc) in enumerate(INTEGRATIONS):
        with cols[i % 3]:
            panel_open()
            st.markdown(f"""
            <div style="font-size:1.8rem">{icon}</div>
            <div style="font-weight:700;margin:8px 0 4px">{title}</div>
            <div class="muted" style="font-size:0.82rem;line-height:1.5">{desc}</div>
            """, unsafe_allow_html=True)
            panel_close()

    section("Architecture Direction")
    panel_open()
    st.markdown(f"""
    <div style="font-size:0.88rem;line-height:1.8">
    <b style="color:{COLORS['accent']}">Today:</b> batch pipeline → DBSCAN clustering → explainable risk
    scoring → RandomForest forecasting → static dashboard.<br>
    <b style="color:{COLORS['blue']}">Near-term:</b> swap the batch CSV ingest for a streaming pipeline
    (Kafka/Kinesis + a scheduled job) so hotspot scores and forecasts refresh automatically as new
    violation events land — no manual re-run required.<br>
    <b style="color:{COLORS['green']}">Long-term:</b> ANPR + IoT sensors feed the pipeline directly,
    GPS-tracked patrol units close the loop with dynamic re-routing, and the policy recommender
    becomes a continuous feedback signal to urban planning.
    </div>
    """, unsafe_allow_html=True)
    panel_close()
