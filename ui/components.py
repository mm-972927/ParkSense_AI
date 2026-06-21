"""Reusable HTML snippet builders. Streamlit only handles layout/state;
all visual chrome is custom HTML+CSS for a clean, non-default look."""
import streamlit as st
from core.styles import COLORS, PRIORITY_COLOR


def page_header(eyebrow, title, desc):
    st.markdown(f"""
    <div class="page-eyebrow">{eyebrow}</div>
    <div class="page-title">{title}</div>
    <div class="page-desc">{desc}</div>
    """, unsafe_allow_html=True)


def section(text):
    st.markdown(f"""
    <div class="section-head">
        <div class="section-bar"></div>
        <div class="section-text">{text}</div>
    </div>
    """, unsafe_allow_html=True)


def kpi_grid(items):
    st.markdown('<div class="kpi-grid">', unsafe_allow_html=True)
    cols = st.columns(len(items))
    for col, it in zip(cols, items):
        glow = it.get("glow", COLORS["accent"])
        delta = it.get("delta", "")
        delta_html = f'<div class="kpi-delta" style="color:{it.get("delta_color", COLORS["muted"])}">{delta}</div>' if delta else ""
        with col:
            st.markdown(f"""
            <div class="kpi-card" style="--glow:{glow}">
                <div class="kpi-icon">{it['icon']}</div>
                <div class="kpi-value">{it['value']}</div>
                <div class="kpi-label">{it['label']}</div>
                {delta_html}
            </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


def chip(text, color):
    return f'<span class="chip" style="background:{color}22;color:{color}"><span class="chip-dot" style="background:{color}"></span>{text}</span>'


def panel_open():
    st.markdown('<div class="panel">', unsafe_allow_html=True)


def panel_close():
    st.markdown('</div>', unsafe_allow_html=True)


def hotspot_row(rank, location, station, volume, top_violation, score, priority):
    color = PRIORITY_COLOR.get(priority, COLORS["accent"])
    loc_short = location.split(",")[0] if "," in location else location
    st.markdown(f"""
    <div class="hs-row" style="--pcolor:{color}">
        <div class="hs-left">
            <div class="hs-loc">#{rank} &nbsp; {loc_short}</div>
            <div class="hs-meta">{station} · {volume:,} violations · most common: {top_violation.title()}</div>
        </div>
        <div class="hs-right">
            <div class="hs-score" style="color:{color}">{score}</div>
            {chip(priority, color)}
        </div>
    </div>
    """, unsafe_allow_html=True)


def factor_bar(label, pct, color):
    st.markdown(f"""
    <div class="factor-row">
        <div class="factor-label">{label}</div>
        <div class="factor-track"><div class="factor-fill" style="width:{pct}%;background:{color}"></div></div>
        <div class="factor-val">{pct:.0f}%</div>
    </div>
    """, unsafe_allow_html=True)


def stop_card(order, location, station, volume, score, priority, eta=""):
    color = PRIORITY_COLOR.get(priority, COLORS["accent"])
    loc_short = location.split(",")[0] if "," in location else location
    eta_html = f'<div class="muted" style="font-size:0.72rem">{eta}</div>' if eta else ""
    st.markdown(f"""
    <div class="stop-card">
        <div class="stop-num">{order}</div>
        <div style="flex:1">
            <div style="font-weight:700;font-size:0.9rem">{loc_short}</div>
            <div class="muted" style="font-size:0.76rem">{station} · {volume:,} violations</div>
            {eta_html}
        </div>
        <div style="text-align:right">
            {chip(priority, color)}
        </div>
    </div>
    """, unsafe_allow_html=True)
