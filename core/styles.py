"""Design tokens + global CSS injected once at app start.
Everything here is hand-built HTML/CSS — not default Streamlit widget chrome —
to give the dashboard a clean, custom, production-grade look."""

COLORS = {
    "bg": "#0b0d14",
    "panel": "#11141f",
    "panel2": "#161a28",
    "border": "#232838",
    "text": "#eef0f7",
    "muted": "#8890a8",
    "accent": "#ff7a45",
    "accent2": "#ffb547",
    "blue": "#4f8cff",
    "green": "#33c481",
    "red": "#ff5470",
    "yellow": "#ffc93c",
}

PRIORITY_COLOR = {
    "Critical": "#ff5470",
    "High": "#ff7a45",
    "Medium": "#ffc93c",
    "Low": "#33c481",
}

GLOBAL_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500&display=swap');

html, body, [class*="css"] {{ font-family: 'Inter', sans-serif; }}

[data-testid="stAppViewContainer"] {{
    background: radial-gradient(1200px 600px at 10% -10%, #161a2c 0%, {COLORS['bg']} 55%);
    color: {COLORS['text']};
}}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{
    background: {COLORS['panel']};
    border-right: 1px solid {COLORS['border']};
}}
[data-testid="stSidebar"] * {{ color: {COLORS['text']}; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ padding-top: 1.6rem; max-width: 1400px; }}

/* ---- Nav ---- */
.brand {{
    display:flex; align-items:center; gap:10px; padding: 4px 2px 18px;
    border-bottom: 1px solid {COLORS['border']}; margin-bottom: 14px;
}}
.brand-badge {{
    width:38px; height:38px; border-radius:10px;
    background: linear-gradient(135deg, {COLORS['accent']}, {COLORS['accent2']});
    display:flex; align-items:center; justify-content:center; font-size:20px;
}}
.brand-title {{ font-weight:800; font-size:1.05rem; line-height:1.1; }}
.brand-sub {{ font-size:0.72rem; color:{COLORS['muted']}; }}

/* ---- Page header ---- */
.page-eyebrow {{
    text-transform:uppercase; letter-spacing:0.12em; font-size:0.72rem;
    color:{COLORS['accent']}; font-weight:700; margin-bottom:4px;
}}
.page-title {{ font-size:1.9rem; font-weight:800; margin:0 0 4px; }}
.page-desc {{ color:{COLORS['muted']}; font-size:0.92rem; margin-bottom:1.2rem; }}

/* ---- KPI cards ---- */
.kpi-grid {{ display:grid; grid-template-columns:repeat(5,1fr); gap:14px; margin-bottom:1.4rem; }}
.kpi-card {{
    background: linear-gradient(160deg, {COLORS['panel2']}, {COLORS['panel']});
    border:1px solid {COLORS['border']}; border-radius:14px; padding:18px 16px;
    position:relative; overflow:hidden;
}}
.kpi-card::before {{
    content:""; position:absolute; top:-30px; right:-30px; width:90px; height:90px;
    border-radius:50%; background: var(--glow, {COLORS['accent']}); opacity:0.12;
}}
.kpi-icon {{ font-size:1.3rem; margin-bottom:6px; }}
.kpi-value {{ font-size:1.65rem; font-weight:800; letter-spacing:-0.02em; }}
.kpi-label {{ font-size:0.76rem; color:{COLORS['muted']}; margin-top:2px; }}
.kpi-delta {{ font-size:0.74rem; margin-top:6px; font-weight:600; }}

/* ---- Section header ---- */
.section-head {{
    display:flex; align-items:center; gap:10px; margin: 1.6rem 0 0.8rem;
}}
.section-bar {{ width:4px; height:20px; border-radius:3px; background:{COLORS['accent']}; }}
.section-text {{ font-size:1.15rem; font-weight:700; }}

/* ---- Generic panel ---- */
.panel {{
    background:{COLORS['panel2']}; border:1px solid {COLORS['border']};
    border-radius:14px; padding:18px 20px; margin-bottom:14px;
}}

/* ---- Badges / chips ---- */
.chip {{
    display:inline-flex; align-items:center; gap:6px; padding:3px 10px;
    border-radius:20px; font-size:0.72rem; font-weight:700;
}}
.chip-dot {{ width:7px; height:7px; border-radius:50%; }}

/* ---- Hotspot row card ---- */
.hs-row {{
    display:flex; align-items:center; justify-content:space-between;
    background:{COLORS['panel']}; border:1px solid {COLORS['border']};
    border-left:4px solid var(--pcolor, {COLORS['accent']});
    border-radius:10px; padding:12px 16px; margin-bottom:9px;
}}
.hs-left {{ display:flex; flex-direction:column; gap:2px; }}
.hs-loc {{ font-weight:700; font-size:0.92rem; }}
.hs-meta {{ font-size:0.75rem; color:{COLORS['muted']}; }}
.hs-right {{ text-align:right; }}
.hs-score {{ font-size:1.2rem; font-weight:800; }}

/* ---- Explain bar ---- */
.factor-row {{ display:flex; align-items:center; gap:10px; margin:6px 0; }}
.factor-label {{ width:120px; font-size:0.76rem; color:{COLORS['muted']}; }}
.factor-track {{ flex:1; height:8px; background:{COLORS['border']}; border-radius:6px; overflow:hidden; }}
.factor-fill {{ height:100%; border-radius:6px; }}
.factor-val {{ width:42px; text-align:right; font-size:0.76rem; font-weight:700; }}

/* ---- Route stop ---- */
.stop-card {{
    display:flex; gap:12px; align-items:flex-start; padding:10px 0;
    border-bottom:1px dashed {COLORS['border']};
}}
.stop-num {{
    width:26px; height:26px; min-width:26px; border-radius:50%; background:{COLORS['accent']};
    color:#0b0d14; font-weight:800; font-size:0.78rem; display:flex; align-items:center; justify-content:center;
}}

/* ---- Misc ---- */
.muted {{ color:{COLORS['muted']}; }}
.mono {{ font-family:'JetBrains Mono', monospace; }}
hr.thin {{ border:none; border-top:1px solid {COLORS['border']}; margin:14px 0; }}

@media (max-width: 900px) {{
    .kpi-grid {{ grid-template-columns:repeat(2,1fr); }}
}}
</style>
"""

PLOTLY_THEME = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color=COLORS["text"], family="Inter"),
    margin=dict(l=10, r=10, t=40, b=10),
)
