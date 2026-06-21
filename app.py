import streamlit as st

from core.data_loader import get_frames
from core.styles import GLOBAL_CSS
from ui.pages import overview, hotspots, predictive, routing, scenario, repeat_offenders, smart_city

st.set_page_config(
    page_title="ParkSense AI — Bengaluru",
    page_icon="🅿️",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

PAGES = {
    "Overview": ("📊", overview),
    "Hotspot Map & Risk Scoring": ("🗺️", hotspots),
    "Predictive Intelligence": ("🔮", predictive),
    "Patrol Routing": ("🚔", routing),
    "What-If Simulator": ("🧪", scenario),
    "Repeat Offenders": ("🔁", repeat_offenders),
    "Smart City Roadmap": ("🏙️", smart_city),
}

with st.sidebar:
    st.markdown("""
    <div class="brand">
        <div class="brand-badge">🅿️</div>
        <div>
            <div class="brand-title">ParkSense AI</div>
            <div class="brand-sub">Bengaluru Parking Intelligence</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    choice = st.radio(
        "Navigate", list(PAGES.keys()),
        format_func=lambda k: f"{PAGES[k][0]}  {k}",
        label_visibility="collapsed",
    )

    frames = get_frames()
    s = frames["summary"]
    st.markdown('<hr class="thin">', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="muted" style="font-size:0.78rem;line-height:1.8">
    📅 {s['date_range'][0]} → {s['date_range'][1]}<br>
    📍 Bengaluru, Karnataka<br>
    📁 {s['total_violations']:,} violations<br>
    🧠 {s['total_hotspots']:,} AI-detected hotspots
    </div>
    """, unsafe_allow_html=True)

PAGES[choice][1].render(frames)
