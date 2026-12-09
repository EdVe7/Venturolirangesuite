"""
Zanardelli Range Suite — tracking allenamento (range, gioco corto, putting).
UI mobile-first, persistenza Google Sheets (stesse colonne e secrets dell'originale).
"""

from __future__ import annotations

import datetime
import io
import time
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    from streamlit_gsheets import GSheetsConnection
except ImportError:  # pragma: no cover
    from streamlit_gsheets_connection import GSheetsConnection  # type: ignore

# =============================================================================
# Config pagina
# =============================================================================
APP_NAME = "Zanardelli Range Suite"

st.set_page_config(
    page_title=APP_NAME,
    page_icon="⛳",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={"Get Help": None, "Report a bug": None, "About": None},
)

BLACK = "#141414"
BLACK_SOFT = "#3D3833"
GOLD = "#D4B56A"
GOLD_LIGHT = "#EAD9A8"
GOLD_DARK = "#8A6E2C"
WHITE = "#FFFFFF"
OFF_WHITE = "#FFFCF7"
TEXT = "#1A1A1A"
MUTED = "#6B5B4A"
ACCENT_BLUE = "#6B93C9"
ACCENT_BLUE_SOFT = "#EEF4FF"
SUCCESS_GREEN = "#4EAB8A"
CARD_BG = "#FFFFFF"
CARD_BORDER = "#E8D4BE"
ORANGE = "#E39A4A"
ORANGE_SOFT = "#F6E2CC"
ORANGE_LIGHT = "#FBF3E8"
SAGE = "#7A9A7A"
TEAL = "#5B9AA8"
DUSTY_ROSE = "#C47B7B"
SAND = "#C4A574"

PASSWORD_DEFAULT = "supernova.analytics"

CATEGORIES = {
    "RANGE": "Long game / Range",
    "SHORT": "Short game (<50 m)",
    "PUTT": "Putting",
}

# Schema colonne foglio (ordine stabile per concat/update) — NON MODIFICATO
DATA_COLUMNS = [
    "User",
    "Date",
    "SessionName",
    "Time",
    "Category",
    "Club",
    "Impact",
    "Curvature",
    "Trajectory",
    "Lie_Start",
    "Lie_End",
    "Direction_LR",
    "Proximity_Lateral_m",
    "Proximity_Depth_m",
    "Start_Dist_m",
    "End_Dist_m",
    "Hole_Dist_Start_m",
    "Hole_Dist_End_m",
    "Lie_Long",
    "Rating",
    "Mental_Reaction",
    "Strokes_Gained",
]

LONG_IMPACT = ["Centro", "Punta", "Tacco", "Shank", "Top", "Flappa"]
LONG_CURVE = ["Dritta", "Fade", "Draw", "Slice", "Hook", "Push", "Pull"]
LONG_DIR = ["Esattamente in linea", "A destra del bersaglio", "A sinistra del bersaglio"]

SHORT_IMPACT = ["Dritta", "Punta", "Tacco", "Shank", "Top", "Flappa"]
SHORT_LIE_START = [
    "Fairway",
    "First cut",
    "Rough",
    "Semi-rough",
    "Bunker",
    "Fringe",
    "Green",
    "Bare lie / Terra dura",
    "Pine straw",
]
SHORT_LIE_END = [
    "Fairway",
    "First cut",
    "Rough",
    "Semi-rough",
    "Bunker",
    "Fringe",
    "Green",
    "Fuori limite area target",
]
SHORT_DIR = ["Esattamente in linea", "A destra della buca", "A sinistra della buca"]

PUTT_IMPACT = ["Centro", "Punta", "Tacco", "Flappa"]
PUTT_TRAJ = ["Dritta", "Pull", "Push"]

MENTAL_OPTIONS = [
    "Molto negativa",
    "Negativa",
    "Neutra",
    "Positiva",
    "Molto positiva",
]

CLUBS_LONG = [
    "DR",
    "Mini DR",
    "2W",
    "3W",
    "4W",
    "5W",
    "7W",
    "9W",
    "11W",
    "DI",
    "2H",
    "3H",
    "4H",
    "5H",
    "6H",
    "7H",
    "8H",
    "9H",
    "1i",
    "2i",
    "3i",
    "4i",
    "5i",
    "6i",
    "7i",
    "8i",
    "9i",
    "PW",
    "GW",
    "AW",
    "SW",
    "LW",
    "UW",
    "46°",
    "48°",
    "50°",
    "52°",
    "54°",
    "56°",
    "58°",
    "60°",
    "62°",
    "64°",
    "66°",
    "Chipper",
]
CLUBS_SHORT = [
    "Putt",
    "64°",
    "62°",
    "60°",
    "58°",
    "56°",
    "54°",
    "52°",
    "50°",
    "48°",
    "PW",
    "9i",
    "8i",
    "7i",
    "6i",
    "5i",
    "Hy/Legno",
]

PERIOD_LABELS = [
    "Current session",
    "Last 7 days",
    "Last month",
    "Last 3 months",
    "Last 6 months",
    "Last year",
    "Lifelong",
]

DIST_LAT_SHORT = [0.0, 0.3, 0.5, 0.8, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0]
DIST_LAT_RANGE = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0, 40.0, 50.0, 60.0, 80.0, 100.0]
DIST_5M_5_500 = [float(x) for x in range(5, 555, 5)]
DIST_5M_0_250 = [float(x) for x in range(0, 255, 5)]
SHORT_START_DIST = [
    0.5, 0.8, 1.0, 1.2, 1.5, 1.8, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0,
    12.0, 15.0, 18.0, 20.0, 25.0, 30.0, 35.0, 40.0, 45.0, 50.0,
]
PUTT_START_DIST = [
    0.3, 0.5, 0.8, 1.0, 1.2, 1.5, 1.8, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0,
    9.0, 10.0, 12.0, 15.0, 18.0, 20.0, 25.0, 30.0, 35.0,
]
LIE_AFTER_RANGE = ["Fairway", "First cut", "Semi-rough", "Rough", "Bunker", "Fringe", "Green"]

UI_LABELS = {
    "Centro": "Centre",
    "Punta": "Toe",
    "Tacco": "Heel",
    "Shank": "Shank",
    "Top": "Thin / top",
    "Flappa": "Fat",
    "Dritta": "Straight",
    "Fade": "Fade",
    "Draw": "Draw",
    "Slice": "Slice",
    "Hook": "Hook",
    "Push": "Push",
    "Pull": "Pull",
    "Esattamente in linea": "On the aim line",
    "A destra del bersaglio": "Right of the aim line",
    "A sinistra del bersaglio": "Left of the aim line",
    "A destra della buca": "Right of the hole",
    "A sinistra della buca": "Left of the hole",
    "Fairway": "Fairway",
    "First cut": "First cut",
    "Rough": "Rough",
    "Semi-rough": "Semi-rough",
    "Bunker": "Bunker",
    "Fringe": "Fringe",
    "Green": "Green",
    "Bare lie / Terra dura": "Bare lie / hardpan",
    "Pine straw": "Pine straw",
    "Fuori limite area target": "Outside the target area",
    "Molto negativa": "Very negative",
    "Negativa": "Negative",
    "Neutra": "Neutral",
    "Positiva": "Positive",
    "Molto positiva": "Very positive",
    "Tee": "Tee",
}

CHART_PALETTE = [
    "#F25C19",
    "#F4C430",
    "#2EC4B6",
    "#3D8BFF",
    "#7DCF77",
    "#C44569",
    "#9B5DE5",
    "#00BBF9",
    "#F15BB5",
    "#FEE440",
]

HELP_WHY = """
**Perché esiste Zanardelli Range Suite**

L'allenamento al range, nel gioco corto e sul green produce tanti colpi e pochi ricordi utili.
Questa applicazione nasce per trasformare ogni sessione in dati confrontabili nel tempo:
qualità del contatto, direzione, distanze, voto e reazione mentale, con un modello didattico
di strokes gained.

Non sostituisce un launch monitor: registra ciò che vedi e senti, in modo rapido, solo con tap.

**Come funziona, in breve**
1. Entri con il tuo ID atleta (i colpi restano sul foglio collegato).
2. Scegli il settore (Range, gioco corto, putting) e inserisci il colpo a tap.
3. La sessione è la **data di oggi**, in automatico: così la review per periodo (settimana, 3 mesi…) è pulita.
4. In Review filtri periodo e settore; nel PDF scegli solo il periodo e ottieni tutti i settori.
5. Medie, frequenze, torte e dispersioni mostrano bias e costanza, non un singolo colpo isolato.
"""


def copyright_html() -> str:
    year = datetime.date.today().year
    return (
        "<div class='sn-footer'>"
        f"© {year} Zanardelli Range Suite, inspired by Andrea Zanardelli, "
        "Designed by Edoardo Venturoli<br>"
        '<a href="https://www.zanardelligolf.com" target="_blank">www.zanardelligolf.com</a>'
        "</div>"
    )


def copyright_plain() -> str:
    year = datetime.date.today().year
    return (
        f"© {year} Zanardelli Range Suite, inspired by Andrea Zanardelli, "
        "Designed by Edoardo Venturoli · www.zanardelligolf.com"
    )


def session_name_today() -> str:
    return datetime.date.today().isoformat()


def inject_styles() -> None:
    st.markdown(
        f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&family=IBM+Plex+Sans:wght@600;700&display=swap');
    #MainMenu {{visibility: hidden; height: 0; display: none !important;}}
    footer {{visibility: hidden; height: 0; display: none !important;}}
    header {{visibility: hidden; height: 0; display: none !important;}}
    [data-testid="stHeader"] {{background: transparent; display: none !important; height: 0 !important;}}
    [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
    [data-testid="stHeaderActionElements"], [data-testid="stAppDeployButton"],
    .stDeployButton, .stAppDeployButton, div[class*="stDeployButton"] {{
        display: none !important; visibility: hidden !important; height: 0 !important;
    }}
    div[class*="viewerBadge"], a[href*="streamlit.io"], a[href*="streamlit.app"],
    a[href*="github.com"], a[href*="python.org"],
    [data-testid="stDecoration"] svg, .stApp [class*="stAppToolbar"] {{
        display: none !important; visibility: hidden !important; height: 0 !important;
    }}
    html, body, [class*="css"] {{
        font-family: 'Source Sans 3', 'Segoe UI', sans-serif;
        color: {TEXT};
    }}
    .stApp {{
        background:
            radial-gradient(ellipse 90% 40% at 100% 0%, {ORANGE_SOFT} 0%, transparent 55%),
            radial-gradient(ellipse 70% 35% at 0% 0%, {GOLD_LIGHT}33 0%, transparent 50%),
            linear-gradient(180deg, {OFF_WHITE} 0%, {WHITE} 45%, #FAF6EF 100%);
        color: {TEXT};
    }}
    .block-container {{
        padding-top: 0.6rem;
        padding-bottom: 4.5rem;
        max-width: 920px;
    }}
    h1, h2, h3 {{
        color: {BLACK};
        font-family: 'IBM Plex Sans', sans-serif;
        font-weight: 700;
        letter-spacing: -0.02em;
    }}
    h3 {{
        margin-top: 0.25rem;
    }}
    p, span, label {{
        color: {TEXT};
    }}
    [data-testid="stTabs"] button[role="tab"] {{
        font-size: 0.98rem !important;
        font-weight: 700 !important;
        border-radius: 12px !important;
        color: {MUTED} !important;
        border: 1px solid transparent !important;
        background: transparent !important;
    }}
    [data-testid="stTabs"] button[aria-selected="true"] {{
        color: {TEXT} !important;
        border-color: #efc79e !important;
        background: {WHITE} !important;
        box-shadow: 0 6px 20px rgba(240, 138, 36, 0.18) !important;
    }}
    div[data-testid="stSelectbox"], div[data-testid="stTextInput"], div[data-testid="stNumberInput"] {{
        background: transparent;
    }}
    div[data-baseweb="select"] > div,
    .stTextInput input,
    .stNumberInput input {{
        border-radius: 10px !important;
        border: 1.5px solid #D4C4B0 !important;
        background: #fff !important;
        min-height: 3.1rem !important;
        font-size: 1.05rem !important;
        box-shadow: inset 0 1px 2px rgba(20,20,20,0.05) !important;
    }}
    .stTextInput input:focus,
    .stNumberInput input:focus {{
        border-color: {ORANGE} !important;
        box-shadow: 0 0 0 2px rgba(240, 138, 36, 0.18) !important;
    }}
    [data-testid="stMetric"] {{
        background: {CARD_BG};
        border: 1px solid {CARD_BORDER};
        border-radius: 14px;
        padding: 8px 10px;
        box-shadow: 0 8px 20px rgba(240, 138, 36, 0.08);
    }}
    [data-testid="stMetricLabel"] {{
        color: {MUTED} !important;
        font-weight: 600 !important;
    }}
    [data-testid="stMetricValue"] {{
        color: {TEXT} !important;
        font-family: 'Manrope', sans-serif !important;
        font-weight: 800 !important;
    }}
    div[data-testid="stHorizontalBlock"] > div .stButton > button {{
        min-height: 4rem !important;
        font-size: 1.08rem !important;
        border-radius: 12px !important;
        border: 1.5px solid #D8D0C4 !important;
        background: linear-gradient(180deg, {WHITE} 0%, #FAF8F4 100%) !important;
        color: {BLACK} !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 0 #E8E0D4, 0 6px 16px rgba(20,20,20,0.07) !important;
        transition: transform 0.12s ease, box-shadow 0.12s ease !important;
    }}
    div[data-testid="stHorizontalBlock"] > div .stButton > button:hover {{
        border-color: {ORANGE} !important;
        color: #D96E0A !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 4px 0 #E8E0D4, 0 10px 22px rgba(240,138,36,0.22) !important;
    }}
    .stButton > button[kind="primary"], .stDownloadButton > button {{
        min-height: 3.5rem !important;
        border-radius: 12px !important;
        border: 0 !important;
        color: #fff !important;
        font-weight: 700 !important;
        background: linear-gradient(180deg, {ORANGE} 0%, #D96E0A 100%) !important;
        box-shadow: 0 3px 0 {GOLD_DARK}, 0 10px 24px rgba(240,138,36,0.32) !important;
    }}
    .stButton > button[kind="primary"]:hover, .stDownloadButton > button:hover {{
        filter: brightness(1.04);
        transform: translateY(-1px);
    }}
    .stRadio > div {{
        background: {CARD_BG};
        border: 1px solid {CARD_BORDER};
        border-radius: 14px;
        padding: 8px 10px;
        box-shadow: 0 4px 14px rgba(28,40,64,0.05);
    }}
    .stCaption {{
        color: {MUTED} !important;
    }}
    .sn-footer {{
        text-align: center;
        color: #9A9A9A;
        font-size: 0.84rem;
        margin-top: 2rem;
        padding: 0.9rem;
        border-top: 1px solid #E0E0E0;
        line-height: 1.6;
    }}
    .sn-footer a {{
        color: #9A9A9A !important;
    }}
    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #fff7ef, #fffefc);
        border-right: 1px solid #e8ecf3;
    }}
    .sn-panel {{
        background: {CARD_BG};
        border: 1.5px solid {CARD_BORDER};
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 14px;
        box-shadow: 0 6px 20px rgba(20,20,20,0.06);
    }}
    .zrs-dist-grid .stButton > button {{
        min-height: 2.75rem !important;
        font-size: 0.88rem !important;
        padding: 2px 4px !important;
    }}
    .zrs-chart-box {{
        background: {CARD_BG};
        border: 1.5px solid {CARD_BORDER};
        border-radius: 12px;
        padding: 12px 14px 4px 14px;
        margin: 10px 0 16px 0;
        box-shadow: 0 4px 16px rgba(20,20,20,0.05);
    }}
    .zrs-chart-caption {{
        color: {MUTED};
        font-size: 0.84rem;
        margin: 0 0 8px 0;
        border-left: 3px solid {ORANGE};
        padding-left: 10px;
    }}
    .sn-panel-title {{
        font-family: 'IBM Plex Sans', sans-serif;
        font-size: 0.98rem;
        color: {TEXT};
        font-weight: 800;
        margin-bottom: 2px;
    }}
    .sn-panel-sub {{
        color: {MUTED};
        font-size: 0.86rem;
        margin: 0;
    }}
    .zrs-center-title {{
        text-align: center;
        font-family: 'IBM Plex Sans', sans-serif;
        font-weight: 800;
        font-size: 1.35rem;
        margin: 0.4rem 0 0.8rem 0;
        color: {BLACK};
    }}
</style>
""",
        unsafe_allow_html=True,
    )


def ui_label(value: Any) -> str:
    if value is None:
        return ""
    return UI_LABELS.get(str(value), str(value))


def brand_logo(large: bool = True) -> None:
    width_hint = 280 if large else 160
    c1, c2, c3 = st.columns([1, 3, 1] if large else [2, 2, 2])
    with c2:
        try:
            st.image("logo.png", width=width_hint)
        except Exception:
            st.markdown(
                f"<div class='zrs-center-title' style='color:{GOLD};'>{APP_NAME}</div>",
                unsafe_allow_html=True,
            )


def centered_logo_with_help(help_text: str) -> None:
    left, mid, right = st.columns([1, 6, 1])
    with mid:
        img_col, q_col = st.columns([8, 1])
        with img_col:
            try:
                st.image("logo.png", use_container_width=True)
            except Exception:
                st.markdown(
                    f"<div class='zrs-center-title' style='color:{GOLD};'>{APP_NAME}</div>",
                    unsafe_allow_html=True,
                )
        with q_col:
            help_icon(help_text)


def brand_footer() -> None:
    st.markdown(copyright_html(), unsafe_allow_html=True)


def render_panel(title: str, subtitle: str) -> None:
    st.markdown(
        (
            "<div class='sn-panel'>"
            f"<div class='sn-panel-title'>{title}</div>"
            f"<p class='sn-panel-sub'>{subtitle}</p>"
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def help_icon(text: str) -> None:
    with st.popover("?"):
        st.markdown(text)


def section_heading(title: str, help_text: str | None = None) -> None:
    c1, c2 = st.columns([11, 1])
    with c1:
        st.markdown(f"#### {title}")
    with c2:
        if help_text:
            help_icon(help_text)


def eng_chart_layout(fig: go.Figure, title: str, xlab: str = "", ylab: str = "") -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=BLACK)),
        font=dict(family="Source Sans 3", size=12, color=TEXT),
        paper_bgcolor=OFF_WHITE,
        plot_bgcolor=WHITE,
        margin=dict(t=52, b=44, l=52, r=28),
        legend=dict(
            title=dict(text="Legenda"),
            bgcolor="rgba(255,255,255,0.95)",
            bordercolor=CARD_BORDER,
            borderwidth=1,
        ),
        xaxis=dict(title=xlab, gridcolor="#E8E0D4", zerolinecolor=GOLD, linecolor="#D4C4B0"),
        yaxis=dict(title=ylab, gridcolor="#E8E0D4", zerolinecolor=GOLD, linecolor="#D4C4B0"),
    )
    return fig


def chart_block(caption: str) -> None:
    st.markdown(f"<p class='zrs-chart-caption'>{caption}</p>", unsafe_allow_html=True)


def _sorted_opts(options: list[Any], fmt: str | None) -> list[Any]:
    if fmt == "m" or all(isinstance(o, (int, float)) for o in options):
        return sorted(options, key=lambda x: float(x))
    return list(options)


def tap_grid(
    options: list[Any],
    key_prefix: str,
    cols_n: int,
    shot: dict[str, Any],
    field: str,
    next_step: int,
    fmt: str | None = None,
) -> None:
    options = _sorted_opts(options, fmt)
    st.markdown('<div class="zrs-dist-grid">', unsafe_allow_html=True)
    cols = st.columns(cols_n)
    for i, opt in enumerate(options):
        if fmt == "m":
            label = f"{float(opt):g} m"
        else:
            label = ui_label(opt)
        if cols[i % cols_n].button(label, key=f"{key_prefix}_{i}", use_container_width=True):
            shot[field] = float(opt) if isinstance(opt, (int, float)) and fmt == "m" else opt
            st.session_state["wz_step"] = next_step
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


def end_distances_for_start(start_m: float, kind: str) -> list[float]:
    """Distanze finali plausibili: fine grana sotto i 3 m, tetto ≈ partenza (niente 'più lunghi' irrealistici)."""
    start_m = float(start_m)
    fine = [0.0, 0.15, 0.3, 0.45, 0.6, 0.8, 1.0, 1.2, 1.5, 1.8, 2.0, 2.5, 3.0]
    cap = start_m
    if kind == "putt":
        cap = min(start_m, start_m)  # non oltre la partenza
    else:
        cap = start_m  # un chip che finisce più lontano della partenza è improbabile
    vals = [v for v in fine if v <= cap + 1e-9]
    if cap > 3:
        if kind == "putt":
            step = 0.5 if cap <= 10 else 1.0
            extra = list(np.arange(3.5, cap + 0.01, step))
        else:
            step = 1.0 if cap <= 20 else 2.0
            extra = list(np.arange(4.0, cap + 0.01, step))
        vals.extend(float(x) for x in extra if x <= cap + 1e-9)
    if 0.0 not in vals:
        vals.insert(0, 0.0)
    if cap not in vals and cap > 0:
        vals.append(round(cap, 2))
    out = sorted({round(float(v), 2) for v in vals})
    return out


# =============================================================================
# Strokes gained (modello semplificato da practice — coerente tra settori)
# =============================================================================
def _interp(x: float, xs: list[float], ys: list[float]) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1]


def expected_putts(distance_m: float) -> float:
    if distance_m <= 0:
        return 0.0
    xs = [0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30]
    ys = [1.02, 1.06, 1.10, 1.15, 1.23, 1.30, 1.38, 1.45, 1.58, 1.72, 1.85, 2.05, 2.25, 2.42, 2.55]
    return float(_interp(distance_m, xs, ys))


def expected_short_hole(dist_m: float, lie: str) -> float:
    if dist_m <= 0:
        return 0.0
    lie_adj = {
        "Fairway": 0.0,
        "First cut": 0.10,
        "Semi-rough": 0.14,
        "Rough": 0.20,
        "Bunker": 0.55,
        "Fringe": 0.05,
        "Green": 0.0,
        "Bare lie / Terra dura": 0.12,
        "Pine straw": 0.18,
        "Fuori limite area target": 0.30,
    }
    base = 2.08 + (dist_m / 45.0) * 0.95
    return float(base + lie_adj.get(lie, 0.0))


def expected_long_hole(dist_m: float, from_tee: bool) -> float:
    if dist_m <= 0:
        return 0.0
    if from_tee:
        xs = [120, 160, 200, 240, 280, 320, 380, 440]
        ys = [3.05, 3.25, 3.45, 3.62, 3.78, 3.92, 4.08, 4.22]
        return float(_interp(dist_m, xs, ys))
    xs = [30, 60, 90, 120, 150, 180, 210]
    ys = [2.35, 2.72, 3.02, 3.28, 3.48, 3.65, 3.78]
    return float(_interp(dist_m, xs, ys))


def compute_sg_putt(start_m: float, end_m: float) -> float:
    return float(expected_putts(start_m) - expected_putts(end_m) - 1.0)


def compute_sg_short(start_m: float, end_m: float, lie_s: str, lie_e: str) -> float:
    def exp_at(d: float, lie: str) -> float:
        if lie == "Green":
            return expected_putts(d)
        return expected_short_hole(d, lie)

    return float(exp_at(start_m, lie_s) - exp_at(end_m, lie_e) - 1.0)


def compute_sg_long(start_before_m: float, start_after_m: float, from_tee: bool, lie_after: str) -> float:
    exp_before = expected_long_hole(start_before_m, from_tee)
    use_fairway = lie_after.lower() == "fairway"
    exp_after = (
        expected_long_hole(start_after_m, from_tee=False)
        if use_fairway
        else expected_short_hole(start_after_m, lie_after)
    )
    return float(exp_before - exp_after - 1.0)


# =============================================================================
# Dati — connessione Google Sheets INVARIATA
# =============================================================================
@st.cache_data(ttl=10)
def load_data() -> pd.DataFrame:
    try:
        conn = st.connection("gsheets", type=GSheetsConnection)
        df = conn.read(ttl=0)
        if df is None or df.empty:
            return pd.DataFrame(columns=DATA_COLUMNS)
        for c in DATA_COLUMNS:
            if c not in df.columns:
                df[c] = np.nan
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
        for num in [
            "Proximity_Lateral_m",
            "Proximity_Depth_m",
            "Start_Dist_m",
            "End_Dist_m",
            "Hole_Dist_Start_m",
            "Hole_Dist_End_m",
            "Rating",
            "Strokes_Gained",
        ]:
            df[num] = pd.to_numeric(df[num], errors="coerce")
        return df[DATA_COLUMNS]
    except Exception:
        return pd.DataFrame(columns=DATA_COLUMNS)


def align_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in DATA_COLUMNS:
        if c not in out.columns:
            out[c] = np.nan
    return out[DATA_COLUMNS]


def save_shot(row: dict[str, Any]) -> None:
    conn = st.connection("gsheets", type=GSheetsConnection)
    existing = load_data()
    new = pd.DataFrame([row])
    merged = align_dataframe(pd.concat([existing, new], ignore_index=True))
    conn.update(data=merged)
    st.cache_data.clear()


# =============================================================================
# Splash & login
# =============================================================================
def run_splash_sequence() -> None:
    holder = st.empty()
    with holder.container():
        st.markdown("<br><br>", unsafe_allow_html=True)
        cc1, cc2, cc3 = st.columns([1, 3, 1])
        with cc2:
            try:
                st.image("logo.png", use_container_width=True)
            except Exception:
                st.markdown(
                    f"<h1 style='text-align:center;color:{GOLD};'>{APP_NAME}</h1>",
                    unsafe_allow_html=True,
                )
    time.sleep(1.5)
    holder.empty()


def login_screen() -> None:
    st.markdown("<br>", unsafe_allow_html=True)
    centered_logo_with_help(HELP_WHY)
    u = st.text_input("Username / ID atleta", key="login_user").strip()
    privacy = st.checkbox(
        "Ho letto e accetto l'informativa privacy e il trattamento dei dati.",
        key="privacy_ok",
    )
    if st.button("Entra nella suite", type="primary", use_container_width=True):
        if not privacy:
            st.error("È necessario accettare la privacy policy.")
            return
        if not u:
            st.error("Inserisci uno username.")
            return
        st.session_state["logged_in"] = True
        st.session_state["user"] = u.upper()
        st.session_state["post_auth_logo_pending"] = True
        st.rerun()
    brand_footer()
    st.stop()


def run_post_auth_logo() -> None:
    holder = st.empty()
    with holder.container():
        st.markdown("<br><br>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns([1, 3, 1])
        with c2:
            try:
                st.image("logo.png", use_container_width=True)
            except Exception:
                st.markdown(
                    f"<h1 style='text-align:center;color:{GOLD};'>{APP_NAME}</h1>",
                    unsafe_allow_html=True,
                )
    time.sleep(2.0)
    holder.empty()


def reset_wizard() -> None:
    for k in list(st.session_state.keys()):
        if k.startswith("wz_"):
            del st.session_state[k]
    st.session_state["wz_cat"] = None
    st.session_state["wz_step"] = 0


def lat_sign(direction: str, lateral_abs: float) -> float:
    if direction.startswith("A destra"):
        return float(abs(lateral_abs))
    if direction.startswith("A sinistra"):
        return -float(abs(lateral_abs))
    return 0.0


def depth_sign(depth_m: float, label: str) -> float:
    if label == "Corto del bersaglio":
        return -abs(depth_m)
    if label == "Lungo del bersaglio":
        return abs(depth_m)
    return 0.0


def filter_period(df: pd.DataFrame, session_name: str, period: str) -> pd.DataFrame:
    if df.empty:
        return df
    d = df.copy()
    today = datetime.date.today()
    if period in ("Current session", "Sessione corrente"):
        by_name = d[d["SessionName"].astype(str) == str(session_name)]
        by_date = d[d["Date"] == today]
        if not by_name.empty:
            return by_name
        return by_date
    if period in ("Last 7 days", "Ultimi 7 giorni"):
        return d[d["Date"] >= today - datetime.timedelta(days=7)]
    if period in ("Last month", "Ultimo mese"):
        return d[d["Date"] >= today - datetime.timedelta(days=30)]
    if period in ("Last 3 months", "Ultimi 3 mesi"):
        return d[d["Date"] >= today - datetime.timedelta(days=91)]
    if period in ("Last 6 months", "Ultimi 6 mesi"):
        return d[d["Date"] >= today - datetime.timedelta(days=182)]
    if period in ("Last year", "Ultimo anno"):
        return d[d["Date"] >= today - datetime.timedelta(days=365)]
    return d


def n_sessions(df: pd.DataFrame) -> int:
    if df.empty:
        return 1
    dates = pd.to_datetime(df["Date"], errors="coerce").dropna()
    n = int(dates.dt.date.nunique()) if hasattr(dates.dt, "date") else int(dates.nunique())
    return max(n, 1)


def most_frequent(series: pd.Series) -> str:
    s = series.dropna().astype(str)
    s = s[~s.isin(["", "nan", "None", "NaT"])]
    if s.empty:
        return "—"
    return ui_label(s.mode().iloc[0])


def _value_counts_series(df: pd.DataFrame, column: str) -> pd.Series:
    if df.empty or column not in df.columns:
        return pd.Series(dtype=int)
    if column == "Rating":
        s = pd.to_numeric(df[column], errors="coerce").dropna().astype(int).astype(str)
    else:
        s = df[column].astype(str)
    s = s.replace("nan", "(empty)").replace("", "(empty)")
    s = s[s != "(empty)"]
    vc = s.value_counts()
    vc.index = [ui_label(i) for i in vc.index]
    return vc


def plot_pie(df: pd.DataFrame, column: str, title: str, legend_help: str) -> None:
    vc = _value_counts_series(df, column)
    if vc.empty:
        st.info("Nessun dato per questo grafico.")
        return
    st.markdown("<div class='zrs-chart-box'>", unsafe_allow_html=True)
    chart_block(legend_help)
    fig = px.pie(
        values=vc.values,
        names=vc.index,
        title=title,
        hole=0.36,
        color_discrete_sequence=CHART_PALETTE,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(
        uniformtext_minsize=10,
        uniformtext_mode="hide",
        height=520,
        margin=dict(t=70, b=40, l=40, r=40),
        legend=dict(orientation="h", y=-0.08),
    )
    eng_chart_layout(fig, title)
    fig.update_layout(height=520)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


def plot_pie_series(vc: pd.Series, title: str, legend_help: str) -> None:
    if vc is None or vc.empty:
        st.info("Nessun dato per questo grafico.")
        return
    st.markdown("<div class='zrs-chart-box'>", unsafe_allow_html=True)
    chart_block(legend_help)
    fig = px.pie(
        values=vc.values,
        names=[str(x) for x in vc.index],
        title=title,
        hole=0.36,
        color_discrete_sequence=CHART_PALETTE,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    eng_chart_layout(fig, title)
    fig.update_layout(height=520, margin=dict(t=70, b=80, l=40, r=40), legend=dict(orientation="h", y=-0.08))
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


def _axis_limits(vals: pd.Series, step: float) -> tuple[float, float]:
    if vals.empty:
        return -step, step
    lo = np.floor(vals.min() / step) * step
    hi = np.ceil(vals.max() / step) * step
    if lo == hi:
        lo -= step
        hi += step
    return float(lo), float(hi)


def plot_dispersion_range_club(df: pd.DataFrame, club: str) -> None:
    d = df.copy()
    d["x_lateral_m"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
    d["y_depth_m"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
    d = d.dropna(subset=["x_lateral_m", "y_depth_m"])
    d = d[d["Club"].astype(str) == str(club)]
    if d.empty:
        return
    st.markdown("<div class='zrs-chart-box'>", unsafe_allow_html=True)
    chart_block(
        f"Dispersione dall'alto — {club}. X = errore laterale (m, intervalli 5 m; + destra, − sinistra). "
        "Y = errore di profondità (m, intervalli 20 m; + lungo, − corto). Incrocio assi = bersaglio."
    )
    fig = px.scatter(
        d,
        x="x_lateral_m",
        y="y_depth_m",
        color="Impact",
        hover_data=["Rating", "Date"],
        title=f"Dispersione — {club}",
        labels={
            "x_lateral_m": "Errore laterale (m)",
            "y_depth_m": "Errore profondità (m)",
        },
        color_discrete_sequence=CHART_PALETTE,
    )
    fig.add_vline(x=0, line_dash="dash", line_color=GOLD, line_width=2)
    fig.add_hline(y=0, line_dash="dash", line_color=GOLD, line_width=2)
    xmin, xmax = _axis_limits(d["x_lateral_m"], 5)
    ymin, ymax = _axis_limits(d["y_depth_m"], 20)
    fig.update_xaxes(dtick=5, range=[xmin, xmax], zeroline=True)
    fig.update_yaxes(dtick=20, range=[ymin, ymax], zeroline=True, scaleanchor=None)
    eng_chart_layout(fig, f"Dispersione — {club}", "Errore laterale (m)", "Errore profondità (m)")
    fig.update_layout(height=720, legend=dict(title=dict(text="Impatto")))
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


def plot_dispersion_short(df: pd.DataFrame) -> None:
    d = df.copy()
    d["x_lateral_m"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
    d["y_depth_m"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
    d = d.dropna(subset=["x_lateral_m", "y_depth_m"])
    if d.empty:
        st.info("Aggiungi errore laterale e profondità per vedere la dispersione dall'alto.")
        return
    d["Lie_End_l"] = d["Lie_End"].map(ui_label).fillna(d["Lie_End"].astype(str))
    st.markdown("<div class='zrs-chart-box'>", unsafe_allow_html=True)
    chart_block(
        "Vista dall'alto sul target. Il disco verde è il green di riferimento; il punto nero è la buca. "
        "Colore = lie finale. X/Y a intervalli di 5 m. + laterale = destra, + profondità = lungo."
    )
    fig = go.Figure()
    fig.add_shape(
        type="circle",
        x0=-12, y0=-12, x1=12, y1=12,
        fillcolor="rgba(76, 175, 80, 0.22)",
        line=dict(color="#3D8B3D", width=2),
        layer="below",
    )
    fig.add_shape(
        type="circle",
        x0=-15, y0=-15, x1=15, y1=15,
        fillcolor="rgba(0,0,0,0)",
        line=dict(color=SAND, width=1, dash="dash"),
        layer="below",
    )
    fig.add_trace(
        go.Scatter(
            x=[0], y=[0], mode="markers",
            marker=dict(size=10, color="#111"),
            name="Buca / target",
        )
    )
    for i, lie in enumerate(sorted(d["Lie_End_l"].unique())):
        sub = d[d["Lie_End_l"] == lie]
        fig.add_trace(
            go.Scatter(
                x=sub["x_lateral_m"],
                y=sub["y_depth_m"],
                mode="markers",
                name=str(lie),
                marker=dict(size=11, color=CHART_PALETTE[i % len(CHART_PALETTE)], line=dict(width=0.4, color="#333")),
            )
        )
    xmin, xmax = _axis_limits(d["x_lateral_m"], 5)
    ymin, ymax = _axis_limits(d["y_depth_m"], 5)
    fig.update_xaxes(dtick=5, range=[min(xmin, -15), max(xmax, 15)], zeroline=True, title="Errore laterale (m)")
    fig.update_yaxes(dtick=5, range=[min(ymin, -15), max(ymax, 15)], zeroline=True, title="Errore profondità (m)", scaleanchor="x", scaleratio=1)
    eng_chart_layout(fig, "Dispersione dall'alto — short game", "Errore laterale (m)", "Errore profondità (m)")
    fig.update_layout(height=720)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


# =============================================================================
# Frame analitici (review + PDF)
# =============================================================================
def category_avg_frame(df_f: pd.DataFrame) -> pd.DataFrame:
    if df_f.empty:
        return pd.DataFrame()
    d = df_f.copy()
    d["Rating"] = pd.to_numeric(d["Rating"], errors="coerce")
    d["Strokes_Gained"] = pd.to_numeric(d["Strokes_Gained"], errors="coerce")
    sess = n_sessions(d)
    rows = []
    for cat, sub in d.groupby("Category", dropna=False):
        n = len(sub)
        rows.append(
            {
                "Categoria": CATEGORIES.get(str(cat), str(cat)),
                "Colpi totali": n,
                "Colpi per sessione": round(n / sess, 2),
                "Media voto": pd.to_numeric(sub["Rating"], errors="coerce").mean(),
                "Media SG": pd.to_numeric(sub["Strokes_Gained"], errors="coerce").mean(),
                "Impatto più frequente": most_frequent(sub["Impact"]),
                "Reazione mentale + frequente": most_frequent(sub["Mental_Reaction"]),
            }
        )
    return pd.DataFrame(rows)


def club_means_frame(df_sector: pd.DataFrame) -> pd.DataFrame:
    d = df_sector.copy()
    if d.empty:
        return pd.DataFrame()
    d["Rating"] = pd.to_numeric(d["Rating"], errors="coerce")
    d["Strokes_Gained"] = pd.to_numeric(d["Strokes_Gained"], errors="coerce")
    d["Start_Dist_m"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    d["Proximity_Depth_m"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
    d["Proximity_Lateral_m"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
    g = (
        d.groupby("Club", dropna=False)
        .agg(
            Colpi=("Club", "count"),
            Media_voto=("Rating", "mean"),
            Media_distanza_m=("Start_Dist_m", "mean"),
            Media_SG=("Strokes_Gained", "mean"),
            Media_profondita_m=("Proximity_Depth_m", "mean"),
            Media_laterale_m=("Proximity_Lateral_m", "mean"),
        )
        .reset_index()
        .sort_values("Club")
    )
    return g


def club_freq_frame(df_sector: pd.DataFrame) -> pd.DataFrame:
    d = df_sector.copy()
    if d.empty:
        return pd.DataFrame()
    rows = []
    for club, sub in d.groupby("Club", dropna=False):
        rows.append(
            {
                "Club": club,
                "Colpi": len(sub),
                "Reazione mentale + frequente": most_frequent(sub["Mental_Reaction"]),
                "Impatto + frequente": most_frequent(sub["Impact"]),
                "Curvatura + frequente": most_frequent(sub["Curvature"]),
                "Lie finale + frequente": most_frequent(sub["Lie_End"]),
            }
        )
    return pd.DataFrame(rows).sort_values("Club") if rows else pd.DataFrame()


def distance_avg_frame(df_sector: pd.DataFrame, step_m: float) -> pd.DataFrame:
    d = df_sector.copy()
    d["Start_Dist_m"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    d["Proximity_Depth_m"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
    d["Proximity_Lateral_m"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
    d = d.dropna(subset=["Start_Dist_m"])
    if d.empty:
        return pd.DataFrame()
    lo = np.floor(d["Start_Dist_m"] / step_m) * step_m
    d["Fascia"] = [f"{int(a)}–{int(a + step_m)} m" for a in lo]
    d["_ord"] = lo
    rows = []
    for fascia, sub in d.groupby("Fascia", dropna=False):
        rows.append(
            {
                "Fascia": fascia,
                "_ord": sub["_ord"].iloc[0],
                "Colpi": len(sub),
                "Media impatto": most_frequent(sub["Impact"]),
                "Media curvatura": most_frequent(sub["Curvature"]) if "Curvature" in sub.columns else "—",
                "Media laterale m": sub["Proximity_Lateral_m"].mean(),
                "Media frontale m": sub["Proximity_Depth_m"].mean(),
            }
        )
    out = pd.DataFrame(rows).sort_values("_ord")
    return out.drop(columns=["_ord"])


def putting_dist_means_frame(df_putt: pd.DataFrame) -> pd.DataFrame:
    d = df_putt.copy()
    d["Start_Dist_m"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    d["Rating"] = pd.to_numeric(d["Rating"], errors="coerce")
    d["Strokes_Gained"] = pd.to_numeric(d["Strokes_Gained"], errors="coerce")
    d["End_Dist_m"] = pd.to_numeric(d["End_Dist_m"], errors="coerce")
    d = d.dropna(subset=["Start_Dist_m"])
    if d.empty:
        return pd.DataFrame()
    lo = np.floor(d["Start_Dist_m"])
    d["Fascia"] = [f"{int(a)}–{int(a + 1)} m" for a in lo]
    d["_ord"] = lo
    g = (
        d.groupby(["Fascia", "_ord"], dropna=False)
        .agg(
            Colpi=("Start_Dist_m", "count"),
            Media_voto=("Rating", "mean"),
            Media_distanza_m=("Start_Dist_m", "mean"),
            Media_SG=("Strokes_Gained", "mean"),
            Media_finale_m=("End_Dist_m", "mean"),
        )
        .reset_index()
        .sort_values("_ord")
    )
    return g.drop(columns=["_ord"])


def putting_dist_freq_frame(df_putt: pd.DataFrame) -> pd.DataFrame:
    d = df_putt.copy()
    d["Start_Dist_m"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    d = d.dropna(subset=["Start_Dist_m"])
    if d.empty:
        return pd.DataFrame()
    lo = np.floor(d["Start_Dist_m"])
    d["Fascia"] = [f"{int(a)}–{int(a + 1)} m" for a in lo]
    d["_ord"] = lo
    rows = []
    for (fascia, ord_), sub in d.groupby(["Fascia", "_ord"], dropna=False):
        rows.append(
            {
                "Fascia": fascia,
                "_ord": ord_,
                "Colpi": len(sub),
                "Impatto + frequente": most_frequent(sub["Impact"]),
                "Traiettoria + frequente": most_frequent(sub["Trajectory"]),
                "Reazione mentale + frequente": most_frequent(sub["Mental_Reaction"]),
            }
        )
    return pd.DataFrame(rows).sort_values("_ord").drop(columns=["_ord"])


def putting_make_session_frame(df_putt: pd.DataFrame) -> pd.DataFrame:
    if df_putt.empty:
        return pd.DataFrame()
    d = df_putt.copy()
    d["sd"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    d["ed"] = pd.to_numeric(d["End_Dist_m"], errors="coerce")
    d = d.dropna(subset=["sd"])
    sess = n_sessions(d)
    edges = [0, 1, 3, 5, 7, 9, 11, 15, 20, 25, 10_000]
    labels = ["<1", "1–3", "3–5", "5–7", "7–9", "9–11", "11–15", "15–20", "20–25", ">25"]
    d["Fascia"] = pd.cut(d["sd"], bins=edges, labels=labels, right=False, include_lowest=True)
    rows = []
    for lab in labels:
        sub = d[d["Fascia"] == lab]
        n = len(sub)
        made = int((sub["ed"].fillna(999) <= 0.05).sum())
        pct = (made / n * 100.0) if n else 0.0
        rows.append(
            {
                "Intervallo partenza": f"{lab} m",
                "Putt medi / sessione": round(n / sess, 2),
                "Realizzati totali": made,
                "Realizzati medi / sessione": round(made / sess, 2),
                "% fatti": pct,
            }
        )
    return pd.DataFrame(rows)


def _fmt_num(v: Any, kind: str = "num2") -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)) or pd.isna(v):
        return "—"
    try:
        if kind == "sg":
            return f"{float(v):+.3f}"
        if kind == "pct":
            return f"{float(v):.1f}%"
        if kind == "int":
            return str(int(v))
        return f"{float(v):.2f}"
    except (TypeError, ValueError):
        return str(v)


def show_df(df: pd.DataFrame, fmt: dict[str, str] | None = None) -> None:
    if df is None or df.empty:
        st.info("Nessun dato per questa tabella.")
        return
    styler = df.style
    if fmt:
        styler = styler.format(fmt, na_rep="—")
    st.dataframe(styler, use_container_width=True, hide_index=True)


# =============================================================================
# Wizard inserimento
# =============================================================================
def _save_and_reset(row: dict[str, Any], msg: str) -> None:
    save_shot(row)
    st.success(msg)
    reset_wizard()
    st.rerun()


def wizard_range(session_name: str, user: str) -> None:
    st.session_state.setdefault("wz_step", 0)
    step = st.session_state["wz_step"]
    shot: dict[str, Any] = st.session_state.setdefault("wz_payload", {})

    if step == 0:
        section_heading("Bastone", "Tap sul bastone usato.")
        tap_grid(CLUBS_LONG, "cl", 6, shot, "Club", 1)
    elif step == 1:
        section_heading("Impatto", "Zona di contatto dichiarata sul colpo.")
        tap_grid(LONG_IMPACT, "im", 3, shot, "Impact", 2)
    elif step == 2:
        section_heading("Curvatura", "Forma di volo della palla.")
        cols = st.columns(3)
        for i, opt in enumerate(LONG_CURVE):
            if cols[i % 3].button(opt, key=f"cv{i}", use_container_width=True):
                shot["Curvature"] = opt
                shot["Trajectory"] = ""
                st.session_state["wz_step"] = 3
                st.rerun()
    elif step == 3:
        section_heading("Direzione vs bersaglio", "Posizione rispetto alla linea di punteria.")
        tap_grid(LONG_DIR, "dir", 1, shot, "Direction_LR", 4)
    elif step == 4:
        section_heading("Errore laterale (m)", "Metri assoluti a destra/sinistra, in ordine crescente. Il segno segue la direzione scelta.")
        st.markdown('<div class="zrs-dist-grid">', unsafe_allow_html=True)
        cols = st.columns(6)
        for i, val in enumerate(DIST_LAT_RANGE):
            if cols[i % 6].button(f"{val:g} m", key=f"rlat{i}", use_container_width=True):
                shot["Proximity_Lateral_m"] = lat_sign(str(shot.get("Direction_LR", "")), val)
                st.session_state["wz_step"] = 5
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
    elif step == 5:
        section_heading("Profondità — senso", "In linea, corto o lungo rispetto al bersaglio.")
        for i, opt in enumerate(["In linea col bersaglio", "Corto del bersaglio", "Lungo del bersaglio"]):
            if st.button(opt, key=f"rds{i}", use_container_width=True):
                shot["_depth_sense"] = opt
                st.session_state["wz_step"] = 6
                st.rerun()
    elif step == 6:
        section_heading("Profondità — metri", "Tap sui metri di errore in profondità (ordine crescente).")
        st.markdown('<div class="zrs-dist-grid">', unsafe_allow_html=True)
        cols = st.columns(6)
        for i, val in enumerate(DIST_LAT_RANGE):
            if cols[i % 6].button(f"{val:g} m", key=f"rdp{i}", use_container_width=True):
                shot["Proximity_Depth_m"] = depth_sign(val, str(shot.get("_depth_sense", "In linea col bersaglio")))
                st.session_state["wz_step"] = 7
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
    elif step == 7:
        section_heading("Voto colpo (1–5)", "Autovalutazione qualità esecuzione.")
        cols = st.columns(5)
        for v in range(1, 6):
            if cols[v - 1].button(str(v), key=f"rrt{v}", use_container_width=True):
                shot["Rating"] = v
                st.session_state["wz_step"] = 8
                st.rerun()
    elif step == 8:
        section_heading("Reazione mentale", "Come ti sei sentito subito dopo il colpo.")
        tap_grid(MENTAL_OPTIONS, "rmn", 2, shot, "Mental_Reaction", 9)
    elif step == 9:
        section_heading("Lie di partenza", "Tee o fairway per il modello SG.")
        c1, c2 = st.columns(2)
        for i, opt in enumerate(["Tee", "Fairway"]):
            if (c1 if i == 0 else c2).button(opt, key=f"rlie{i}", use_container_width=True):
                shot["Lie_Long"] = opt
                st.session_state["wz_step"] = 10
                st.rerun()
    elif step == 10:
        section_heading("Distanza dalla buca PRIMA del colpo", "Griglia crescente ogni 5 m.")
        tap_grid(DIST_5M_5_500, "rhss", 6, shot, "Hole_Dist_Start_m", 11, fmt="m")
    elif step == 11:
        section_heading("Distanza dalla buca DOPO il colpo", "Griglia crescente ogni 5 m.")
        tap_grid(DIST_5M_0_250, "rhse", 6, shot, "Hole_Dist_End_m", 12, fmt="m")
    elif step == 12:
        section_heading("Lie dopo il colpo", "Tap per salvare — ultimo passo.")
        cols = st.columns(3)
        for i, opt in enumerate(LIE_AFTER_RANGE):
            if cols[i % 3].button(opt, key=f"rla{i}", use_container_width=True):
                hole_start = float(shot["Hole_Dist_Start_m"])
                hole_end = float(shot["Hole_Dist_End_m"])
                from_tee = shot.get("Lie_Long") == "Tee"
                sg = compute_sg_long(hole_start, hole_end, from_tee, opt)
                lat = shot.get("Proximity_Lateral_m")
                if lat is None and shot.get("_lat_abs") is not None:
                    lat = lat_sign(str(shot.get("Direction_LR", "")), float(shot["_lat_abs"]))
                _save_and_reset(
                    {
                        "User": user,
                        "Date": datetime.date.today(),
                        "SessionName": session_name,
                        "Time": datetime.datetime.now().strftime("%H:%M"),
                        "Category": "RANGE",
                        "Club": shot.get("Club", ""),
                        "Impact": shot.get("Impact", ""),
                        "Curvature": shot.get("Curvature", ""),
                        "Trajectory": "",
                        "Lie_Start": shot.get("Lie_Long", ""),
                        "Lie_End": opt,
                        "Direction_LR": shot.get("Direction_LR", ""),
                        "Proximity_Lateral_m": lat if lat is not None else np.nan,
                        "Proximity_Depth_m": shot.get("Proximity_Depth_m", np.nan),
                        "Start_Dist_m": hole_start,
                        "End_Dist_m": hole_end,
                        "Hole_Dist_Start_m": hole_start,
                        "Hole_Dist_End_m": hole_end,
                        "Lie_Long": shot.get("Lie_Long", ""),
                        "Rating": shot.get("Rating", np.nan),
                        "Mental_Reaction": shot.get("Mental_Reaction", ""),
                        "Strokes_Gained": sg,
                    },
                    "Colpo RANGE salvato.",
                )
    if st.button("Annulla inserimento", key="cancel_r"):
        reset_wizard()
        st.rerun()


def wizard_short(session_name: str, user: str) -> None:
    st.session_state.setdefault("wz_step", 0)
    step = st.session_state["wz_step"]
    shot: dict[str, Any] = st.session_state.setdefault("wz_payload", {})

    if step == 0:
        section_heading("Bastone", "Putt, wedge in gradi, ferri e Hy/Legno.")
        tap_grid(CLUBS_SHORT, "scl", 4, shot, "Club", 1)
    elif step == 1:
        section_heading("Distanza iniziale dalla buca", "Più valori sotto i 3 m; ordine crescente.")
        tap_grid(SHORT_START_DIST, "sds", 6, shot, "Start_Dist_m", 2, fmt="m")
    elif step == 2:
        section_heading("Lie iniziale", "Da dove parte la palla.")
        tap_grid(SHORT_LIE_START, "sls", 3, shot, "Lie_Start", 3)
    elif step == 3:
        start_m = float(shot.get("Start_Dist_m", 10))
        ends = end_distances_for_start(start_m, "short")
        section_heading(
            "Distanza finale dalla buca",
            f"Opzioni fino a {start_m:g} m (non oltre la partenza). 0 m = in buca.",
        )
        tap_grid(ends, "sde", 6, shot, "End_Dist_m", 4, fmt="m")
    elif step == 4:
        section_heading("Lie finale", "Dove finisce la palla.")
        tap_grid(SHORT_LIE_END, "sle", 3, shot, "Lie_End", 5)
    elif step == 5:
        section_heading("Impatto", "Qualità di contatto.")
        cols = st.columns(3)
        for i, opt in enumerate(SHORT_IMPACT):
            if cols[i % 3].button(opt, key=f"sim{i}", use_container_width=True):
                shot["Impact"] = opt
                shot["Curvature"] = ""
                st.session_state["wz_step"] = 6
                st.rerun()
    elif step == 6:
        section_heading("Direzione vs buca", "Linea rispetto alla bandiera.")
        tap_grid(SHORT_DIR, "sdir", 1, shot, "Direction_LR", 7)
    elif step == 7:
        section_heading("Errore laterale (m)", "Metri assoluti dx/sx dalla buca, crescenti.")
        st.markdown('<div class="zrs-dist-grid">', unsafe_allow_html=True)
        cols = st.columns(6)
        for i, val in enumerate(DIST_LAT_SHORT):
            if cols[i % 6].button(f"{val:g} m", key=f"slat{i}", use_container_width=True):
                shot["Proximity_Lateral_m"] = lat_sign(str(shot.get("Direction_LR", "")), val)
                st.session_state["wz_step"] = 8
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
    elif step == 8:
        section_heading("Profondità — senso", "Corto, lungo o in linea.")
        for i, opt in enumerate(["In linea", "Corto", "Lungo"]):
            if st.button(opt, key=f"sdsn{i}", use_container_width=True):
                shot["_depth_sense"] = opt
                st.session_state["wz_step"] = 9
                st.rerun()
    elif step == 9:
        section_heading("Profondità — metri", "Tap metri corto/lungo, ordine crescente.")
        conv = {"In linea": "In linea col bersaglio", "Corto": "Corto del bersaglio", "Lungo": "Lungo del bersaglio"}
        st.markdown('<div class="zrs-dist-grid">', unsafe_allow_html=True)
        cols = st.columns(6)
        for i, val in enumerate(DIST_LAT_SHORT):
            if cols[i % 6].button(f"{val:g} m", key=f"sdp{i}", use_container_width=True):
                sense = conv.get(str(shot.get("_depth_sense", "In linea")), "In linea col bersaglio")
                shot["Proximity_Depth_m"] = depth_sign(val, sense)
                st.session_state["wz_step"] = 10
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
    elif step == 10:
        section_heading("Voto (1–5)", "Qualità percepita del colpo.")
        cols = st.columns(5)
        for v in range(1, 6):
            if cols[v - 1].button(str(v), key=f"sv{v}", use_container_width=True):
                shot["Rating"] = v
                st.session_state["wz_step"] = 11
                st.rerun()
    elif step == 11:
        section_heading("Reazione mentale", "Tap per salvare il colpo.")
        cols = st.columns(2)
        for i, opt in enumerate(MENTAL_OPTIONS):
            if cols[i % 2].button(opt, key=f"smn{i}", use_container_width=True):
                start_m = float(shot["Start_Dist_m"])
                end_m = float(shot["End_Dist_m"])
                sg = compute_sg_short(start_m, end_m, str(shot["Lie_Start"]), str(shot["Lie_End"]))
                _save_and_reset(
                    {
                        "User": user,
                        "Date": datetime.date.today(),
                        "SessionName": session_name,
                        "Time": datetime.datetime.now().strftime("%H:%M"),
                        "Category": "SHORT",
                        "Club": shot.get("Club", ""),
                        "Impact": shot.get("Impact", ""),
                        "Curvature": "",
                        "Trajectory": "",
                        "Lie_Start": shot.get("Lie_Start", ""),
                        "Lie_End": shot.get("Lie_End", ""),
                        "Direction_LR": shot.get("Direction_LR", ""),
                        "Proximity_Lateral_m": shot.get("Proximity_Lateral_m", np.nan),
                        "Proximity_Depth_m": shot.get("Proximity_Depth_m", np.nan),
                        "Start_Dist_m": start_m,
                        "End_Dist_m": end_m,
                        "Hole_Dist_Start_m": start_m,
                        "Hole_Dist_End_m": end_m,
                        "Lie_Long": "",
                        "Rating": shot.get("Rating", np.nan),
                        "Mental_Reaction": opt,
                        "Strokes_Gained": sg,
                    },
                    "Gioco corto salvato.",
                )
    if st.button("Annulla inserimento", key="cancel_s"):
        reset_wizard()
        st.rerun()


def wizard_putt(session_name: str, user: str) -> None:
    st.session_state.setdefault("wz_step", 0)
    step = st.session_state["wz_step"]
    shot: dict[str, Any] = st.session_state.setdefault("wz_payload", {})

    if step == 0:
        section_heading("Distanza iniziale putt", "Più valori sotto i 3 m, ordine crescente.")
        tap_grid(PUTT_START_DIST, "ps", 5, shot, "Start_Dist_m", 1, fmt="m")
    elif step == 1:
        start_m = float(shot.get("Start_Dist_m", 3))
        ends = end_distances_for_start(start_m, "putt")
        section_heading("Distanza finale", f"0 m = in buca. Massimo {start_m:g} m (non oltre la partenza).")
        tap_grid(ends, "pe", 6, shot, "End_Dist_m", 2, fmt="m")
    elif step == 2:
        section_heading("Impatto sulla faccia", "Zona di contatto sul putter.")
        tap_grid(PUTT_IMPACT, "pi", 2, shot, "Impact", 3)
    elif step == 3:
        section_heading("Traiettoria", "Un putt è dritto, push o pull — niente draw/fade.")
        cols = st.columns(3)
        for i, opt in enumerate(PUTT_TRAJ):
            if cols[i].button(opt, key=f"pt{i}", use_container_width=True):
                shot["Trajectory"] = opt
                shot["Curvature"] = ""
                st.session_state["wz_step"] = 4
                st.rerun()
    elif step == 4:
        section_heading("Voto (1–5)", "Qualità del putt.")
        cols = st.columns(5)
        for v in range(1, 6):
            if cols[v - 1].button(str(v), key=f"pv{v}", use_container_width=True):
                shot["Rating"] = v
                st.session_state["wz_step"] = 5
                st.rerun()
    elif step == 5:
        section_heading("Reazione mentale", "Tap per salvare il putt.")
        cols = st.columns(2)
        for i, opt in enumerate(MENTAL_OPTIONS):
            if cols[i % 2].button(opt, key=f"pmn{i}", use_container_width=True):
                start_m = float(shot["Start_Dist_m"])
                end_m = float(shot["End_Dist_m"])
                sg = compute_sg_putt(start_m, end_m)
                _save_and_reset(
                    {
                        "User": user,
                        "Date": datetime.date.today(),
                        "SessionName": session_name,
                        "Time": datetime.datetime.now().strftime("%H:%M"),
                        "Category": "PUTT",
                        "Club": "Putter",
                        "Impact": shot.get("Impact", ""),
                        "Curvature": "",
                        "Trajectory": shot.get("Trajectory", ""),
                        "Lie_Start": "Green",
                        "Lie_End": "Green",
                        "Direction_LR": "",
                        "Proximity_Lateral_m": np.nan,
                        "Proximity_Depth_m": np.nan,
                        "Start_Dist_m": start_m,
                        "End_Dist_m": end_m,
                        "Hole_Dist_Start_m": start_m,
                        "Hole_Dist_End_m": end_m,
                        "Lie_Long": "",
                        "Rating": shot.get("Rating", np.nan),
                        "Mental_Reaction": opt,
                        "Strokes_Gained": sg,
                    },
                    "Putt salvato.",
                )
    if st.button("Annulla inserimento", key="cancel_p"):
        reset_wizard()
        st.rerun()


# =============================================================================
# Review
# =============================================================================
def review_averages_block(df_f: pd.DataFrame) -> None:
    section_heading(
        "Average Session Data",
        "Per ogni settore: volume, ritmo per sessione (una sessione = un giorno), "
        "voto medio, SG medio, impatto e reazione mentale più frequenti.",
    )
    avg = category_avg_frame(df_f)
    show_df(
        avg,
        {
            "Colpi per sessione": "{:.2f}",
            "Media voto": "{:.2f}",
            "Media SG": "{:+.3f}",
        },
    )


def review_long_short_block(dsec: pd.DataFrame, sector: str) -> None:
    is_short = sector == "SHORT"
    title = "Long game-Range" if sector == "RANGE" else "Short game (<50 m)"
    st.markdown(f"<div class='zrs-center-title'>{title}</div>", unsafe_allow_html=True)

    section_heading(
        "Medie per bastone",
        "Colpi, voto, distanza media di partenza, SG, profondità media vs target "
        "(+ lungo / − corto) e laterale medio (+ destra / − sinistra).",
    )
    means = club_means_frame(dsec)
    show_df(
        means,
        {
            "Media_voto": "{:.2f}",
            "Media_distanza_m": "{:.1f}",
            "Media_SG": "{:+.3f}",
            "Media_profondita_m": "{:+.2f}",
            "Media_laterale_m": "{:+.2f}",
        },
    )

    section_heading(
        "Frequenze per bastone",
        "Valori più ripetuti: reazione mentale, impatto, curvatura, lie finale.",
    )
    freq = club_freq_frame(dsec)
    if is_short:
        freq = freq.drop(columns=["Curvatura + frequente"], errors="ignore")
    show_df(freq)

    step = 5 if is_short else 10
    section_heading(
        f"Medie per distanza ({step} m)",
        "Impatto e curvatura tipici (moda) più errore laterale e frontale medi nella fascia.",
    )
    dist = distance_avg_frame(dsec, step)
    if is_short:
        dist = dist.drop(columns=["Media curvatura"], errors="ignore")
    show_df(
        dist,
        {"Media laterale m": "{:+.2f}", "Media frontale m": "{:+.2f}"},
    )

    st.markdown("#### Grafici a torta")
    plot_pie_series(dsec.groupby("Club").size().sort_index(), "Colpi per bastone", "Quota di colpi per ciascun bastone.")
    plot_pie(dsec, "Impact", "Impatto", "Ripartizione degli impatti dichiarati.")
    if not is_short:
        plot_pie(dsec, "Curvature", "Curvatura", "Forma di volo più frequente.")
    plot_pie(dsec, "Mental_Reaction", "Reazione mentale", "Mix delle reazioni dopo il colpo.")
    plot_pie(dsec, "Lie_End", "Lie finale", "Dove finisce la palla più spesso.")
    plot_pie(dsec, "Rating", "Voto", "Distribuzione del voto 1–5.")
    if not dist.empty:
        plot_pie_series(dist.set_index("Fascia")["Colpi"], "Colpi per fascia distanza", "Volume per intervallo di partenza.")

    if is_short:
        section_heading("Dispersione dall'alto", "Green schematico + lie finale. Intervalli 5 m su entrambi gli assi.")
        plot_dispersion_short(dsec)
    else:
        section_heading(
            "Dispersione per bastone",
            "Un grafico grande per bastone. X ogni 5 m, Y ogni 20 m. Colore = impatto.",
        )
        clubs = sorted(dsec["Club"].dropna().astype(str).unique())
        for cl in clubs:
            plot_dispersion_range_club(dsec, cl)


def review_putting_block(dsec: pd.DataFrame) -> None:
    st.markdown("<div class='zrs-center-title'>Putting</div>", unsafe_allow_html=True)
    section_heading(
        "Medie per distanza (1 m)",
        "Solo per fascia di partenza, non per bastone. Media voto, distanza, SG e residuo finale.",
    )
    show_df(
        putting_dist_means_frame(dsec),
        {
            "Media_voto": "{:.2f}",
            "Media_distanza_m": "{:.2f}",
            "Media_SG": "{:+.3f}",
            "Media_finale_m": "{:.2f}",
        },
    )
    section_heading(
        "Frequenze per distanza",
        "Impatto, traiettoria (dritta/push/pull) e reazione mentale più frequenti per fascia.",
    )
    show_df(putting_dist_freq_frame(dsec))
    st.markdown("#### Grafici a torta")
    plot_pie(dsec, "Impact", "Impatto sulla faccia", "Zona di contatto sul putter.")
    plot_pie(dsec, "Trajectory", "Traiettoria", "Dritta, push o pull — un putt non ha draw.")
    plot_pie(dsec, "Mental_Reaction", "Reazione mentale", "Reazione dopo il putt.")
    plot_pie(dsec, "Rating", "Voto", "Distribuzione voto 1–5.")
    pm = putting_dist_means_frame(dsec)
    if not pm.empty:
        plot_pie_series(pm.set_index("Fascia")["Colpi"], "Colpi per fascia (1 m)", "Volume putting per metro di partenza.")
    section_heading(
        "Realizzazione per intervallo",
        "Putt medi a sessione, realizzati totali e medi, percentuale fatti (distanza finale ≈ 0 m).",
    )
    mk = putting_make_session_frame(dsec)
    show_df(mk, {"Putt medi / sessione": "{:.2f}", "Realizzati medi / sessione": "{:.2f}", "% fatti": "{:.1f}%"})


def review_panel(user: str, session_name: str) -> None:
    df_all = load_data()
    df_u = df_all[df_all["User"] == user]
    top, q = st.columns([11, 1])
    with top:
        st.markdown("<div class='zrs-center-title'>Review</div>", unsafe_allow_html=True)
    with q:
        help_icon(
            "**Review:** scegli il periodo e il settore. "
            "Le tabelle sono medie e frequenze (non il dettaglio orario). "
            "Una sessione = un giorno di pratica. I ? accanto ai titoli spiegano ogni blocco."
        )
    period = st.selectbox("Periodo", PERIOD_LABELS, key="rev_period")
    df_f = filter_period(df_u, session_name, period)
    sector = st.radio(
        "Settore",
        ["RANGE", "SHORT", "PUTT"],
        format_func=lambda x: CATEGORIES[x],
        horizontal=True,
        key="rev_sector",
    )
    dsec = df_f[df_f["Category"] == sector]
    st.caption(
        f"Utente **{user}** · periodo **{period}** · settore **{CATEGORIES[sector]}** · "
        f"**{len(dsec)}** colpi registrati."
    )
    if df_f.empty:
        st.info("Nessun colpo in questo filtro.")
        brand_footer()
        return

    review_averages_block(df_f)
    if dsec.empty:
        st.info("Nessun colpo in questo settore per il periodo scelto.")
        brand_footer()
        return
    if sector in ("RANGE", "SHORT"):
        review_long_short_block(dsec, sector)
    else:
        review_putting_block(dsec)
    brand_footer()


# =============================================================================
# PDF
# =============================================================================
def _pdf_cell(text: Any, style) -> Any:
    from reportlab.platypus import Paragraph

    t = "" if text is None or (isinstance(text, float) and pd.isna(text)) else str(text)
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(t, style)


def build_review_pdf(df_f: pd.DataFrame, user: str, period: str) -> bytes:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle
    from reportlab.lib import colors as rl_colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        KeepTogether,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
    from reportlab.platypus import Image as RLImage

    palette = list(CHART_PALETTE)
    buf = io.BytesIO()
    page_w, page_h = A4
    generated = datetime.date.today().strftime("%d/%m/%Y")

    def draw_chrome(canvas, doc) -> None:
        canvas.saveState()
        try:
            canvas.drawImage(
                "logo.png",
                1.7 * cm,
                page_h - 2.85 * cm,
                width=4.05 * cm,
                height=2.35 * cm,
                preserveAspectRatio=True,
                mask="auto",
            )
        except Exception:
            canvas.setFillColor(rl_colors.HexColor(GOLD_DARK))
            canvas.setFont("Helvetica-Bold", 9)
            canvas.drawString(1.7 * cm, page_h - 1.7 * cm, "ZRS")
        canvas.setFillColor(rl_colors.HexColor(BLACK))
        canvas.setFont("Helvetica-Bold", 15)
        canvas.drawCentredString(page_w / 2.0, page_h - 1.45 * cm, "Zanardelli Range Suite")
        canvas.setFillColor(rl_colors.HexColor(MUTED))
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(
            page_w / 2.0,
            page_h - 2.05 * cm,
            f"Atleta {user}  ·  Periodo {period}  ·  Colpi registrati: {len(df_f)}  ·  {generated}",
        )
        canvas.setStrokeColor(rl_colors.HexColor(ORANGE))
        canvas.setLineWidth(1.3)
        canvas.line(1.7 * cm, page_h - 3.05 * cm, page_w - 1.7 * cm, page_h - 3.05 * cm)
        canvas.line(1.7 * cm, 1.55 * cm, page_w - 1.7 * cm, 1.55 * cm)
        canvas.setFillColor(rl_colors.HexColor("#8A8A8A"))
        canvas.setFont("Helvetica", 7)
        canvas.drawCentredString(page_w / 2.0, 1.12 * cm, copyright_plain())
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(page_w / 2.0, 0.72 * cm, f"{doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.7 * cm,
        rightMargin=1.7 * cm,
        topMargin=3.35 * cm,
        bottomMargin=2.05 * cm,
        title=f"{APP_NAME} — {user}",
        author="Zanardelli Range Suite",
    )
    styles = getSampleStyleSheet()
    h_center = ParagraphStyle(
        "ZrsHC",
        parent=styles["Heading1"],
        fontSize=14,
        alignment=TA_CENTER,
        textColor=rl_colors.HexColor(BLACK),
        spaceBefore=4,
        spaceAfter=8,
        leading=17,
    )
    h3 = ParagraphStyle(
        "ZrsH3",
        parent=styles["Heading3"],
        fontSize=10,
        alignment=TA_CENTER,
        textColor=rl_colors.HexColor(GOLD_DARK),
        spaceBefore=8,
        spaceAfter=4,
        leading=13,
    )
    note = ParagraphStyle(
        "ZrsNote",
        parent=styles["Normal"],
        fontSize=7.5,
        alignment=TA_CENTER,
        textColor=rl_colors.HexColor("#8A8A8A"),
        leading=10,
        spaceAfter=6,
    )
    cell_s = ParagraphStyle(
        "ZrsCell",
        parent=styles["Normal"],
        fontSize=6.8,
        alignment=TA_CENTER,
        textColor=rl_colors.HexColor(TEXT),
        leading=8.6,
    )
    head_s = ParagraphStyle(
        "ZrsHead",
        parent=styles["Normal"],
        fontSize=6.6,
        alignment=TA_CENTER,
        textColor=rl_colors.white,
        leading=8.4,
        fontName="Helvetica-Bold",
    )
    story: list[Any] = []

    def fig_image(fig: Any, w: float, h: float) -> Any:
        img_buf = io.BytesIO()
        fig.savefig(img_buf, format="png", dpi=140, bbox_inches="tight", facecolor=OFF_WHITE)
        plt.close(fig)
        img_buf.seek(0)
        img = RLImage(img_buf, width=w * cm, height=h * cm)
        img.hAlign = "CENTER"
        return img

    def add_note(text: str) -> None:
        story.append(Paragraph(text, note))

    def add_table(headers: list[str], rows: list[list[Any]]) -> None:
        if not rows:
            story.append(Paragraph("Nessun dato per questa tabella.", note))
            return
        data = [[_pdf_cell(h, head_s) for h in headers]]
        for r in rows:
            data.append([_pdf_cell(c, cell_s) for c in r])
        usable = 17.6 * cm
        n = len(headers)
        col_w = [usable / n] * n
        tbl = Table(data, colWidths=col_w, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor(ORANGE)),
                    ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("GRID", (0, 0), (-1, -1), 0.35, rl_colors.HexColor(CARD_BORDER)),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor(OFF_WHITE)]),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 0.16 * cm))

    def add_pie(series: pd.Series, title: str, caption: str) -> None:
        block = [Paragraph(title, h3), Paragraph(caption, note)]
        if series is None or series.empty:
            block.append(Paragraph("Nessun dato per questo grafico.", note))
            story.append(KeepTogether(block))
            return
        fig, ax = plt.subplots(figsize=(5.6, 5.6))
        fig.patch.set_facecolor(OFF_WHITE)
        ax.set_facecolor(WHITE)
        colors = (palette * ((len(series) // len(palette)) + 1))[: len(series)]
        ax.pie(
            series.values,
            labels=list(series.index),
            autopct="%1.0f%%",
            colors=colors,
            startangle=90,
            textprops={"fontsize": 8},
            pctdistance=0.72,
        )
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=10, color=BLACK, pad=6)
        block.append(fig_image(fig, 9.4, 9.4))
        story.append(KeepTogether(block))

    def add_range_scatter(dsec: pd.DataFrame, club: str) -> None:
        d = dsec.copy()
        d["x"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
        d["y"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
        d = d.dropna(subset=["x", "y"])
        d = d[d["Club"].astype(str) == str(club)]
        if d.empty:
            return
        fig, ax = plt.subplots(figsize=(8.2, 10.4))
        fig.patch.set_facecolor(OFF_WHITE)
        ax.set_facecolor(WHITE)
        impacts = list(d["Impact"].astype(str).unique())
        for i, imp in enumerate(impacts):
            sub = d[d["Impact"].astype(str) == imp]
            ax.scatter(
                sub["x"], sub["y"], s=42, alpha=0.9,
                color=palette[i % len(palette)], label=ui_label(imp),
                edgecolors=BLACK_SOFT, linewidths=0.35,
            )
        ax.axhline(0, color=GOLD, ls="--", lw=1.2)
        ax.axvline(0, color=GOLD, ls="--", lw=1.2)
        xmin, xmax = _axis_limits(d["x"], 5)
        ymin, ymax = _axis_limits(d["y"], 20)
        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)
        ax.set_xticks(np.arange(xmin, xmax + 0.01, 5))
        ax.set_yticks(np.arange(ymin, ymax + 0.01, 20))
        ax.set_xlabel("Errore laterale (m)  —  − sinistra / + destra")
        ax.set_ylabel("Errore profondità (m)  —  − corto / + lungo")
        ax.set_title(f"Dispersione — {club}", fontsize=12)
        ax.grid(color="#E8E0D4", lw=0.6)
        ax.legend(title="Impatto", fontsize=8, frameon=True, loc="best")
        story.append(Paragraph(f"Dispersione {club}", h3))
        add_note("Incrocio assi = bersaglio. Griglia: 5 m in laterale, 20 m in profondità.")
        story.append(fig_image(fig, 16.8, 18.6))

    def add_short_scatter(dsec: pd.DataFrame) -> None:
        d = dsec.copy()
        d["x"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
        d["y"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
        d = d.dropna(subset=["x", "y"])
        story.append(Paragraph("Dispersione dall'alto — short game", h3))
        add_note("Disco verde = green di riferimento; punto nero = buca. Colore = lie finale. Griglia 5 m × 5 m.")
        if d.empty:
            story.append(Paragraph("Dati di dispersione assenti.", note))
            return
        fig, ax = plt.subplots(figsize=(8.2, 8.2))
        fig.patch.set_facecolor(OFF_WHITE)
        ax.set_facecolor("#F4F7F0")
        ax.add_patch(Circle((0, 0), 15, facecolor="#C9B27A", edgecolor="none", alpha=0.35, zorder=0))
        ax.add_patch(Circle((0, 0), 12, facecolor="#6FBF6A", edgecolor="#3D8B3D", lw=1.4, alpha=0.45, zorder=1))
        ax.plot(0, 0, "o", color="#111", ms=6, zorder=4, label="Buca")
        lies = list(d["Lie_End"].astype(str).unique())
        for i, lie in enumerate(lies):
            sub = d[d["Lie_End"].astype(str) == lie]
            ax.scatter(
                sub["x"], sub["y"], s=40, alpha=0.9, zorder=3,
                color=palette[i % len(palette)], label=ui_label(lie),
                edgecolors=BLACK_SOFT, linewidths=0.35,
            )
        xmin, xmax = _axis_limits(d["x"], 5)
        ymin, ymax = _axis_limits(d["y"], 5)
        ax.set_xlim(min(xmin, -16), max(xmax, 16))
        ax.set_ylim(min(ymin, -16), max(ymax, 16))
        ax.set_xticks(np.arange(np.floor(ax.get_xlim()[0] / 5) * 5, ax.get_xlim()[1] + 0.01, 5))
        ax.set_yticks(np.arange(np.floor(ax.get_ylim()[0] / 5) * 5, ax.get_ylim()[1] + 0.01, 5))
        ax.set_aspect("equal")
        ax.set_xlabel("Errore laterale (m)  —  − sinistra / + destra")
        ax.set_ylabel("Errore profondità (m)  —  − corto / + lungo")
        ax.grid(color="#E8E0D4", lw=0.6)
        ax.legend(fontsize=7, frameon=True, loc="best", title="Lie finale")
        story.append(fig_image(fig, 16.4, 16.4))

    def pies_from_sector(dsec: pd.DataFrame, dist: pd.DataFrame, *, putting: bool, short: bool) -> None:
        if putting:
            add_pie(_value_counts_series(dsec, "Impact"), "Impatto", "Zona di contatto sul putter.")
            add_pie(_value_counts_series(dsec, "Trajectory"), "Traiettoria", "Dritta, push o pull.")
            add_pie(_value_counts_series(dsec, "Mental_Reaction"), "Reazione mentale", "Reazione dopo il putt.")
            add_pie(_value_counts_series(dsec, "Rating"), "Voto", "Distribuzione del voto 1–5.")
            pm = putting_dist_means_frame(dsec)
            if not pm.empty:
                add_pie(pm.set_index("Fascia")["Colpi"], "Colpi per fascia (1 m)", "Volume per metro di partenza.")
            return
        add_pie(dsec.groupby("Club").size().sort_index(), "Colpi per bastone", "Quota di colpi per bastone.")
        add_pie(_value_counts_series(dsec, "Impact"), "Impatto", "Ripartizione impatti.")
        if not short:
            add_pie(_value_counts_series(dsec, "Curvature"), "Curvatura", "Forma di volo.")
        add_pie(_value_counts_series(dsec, "Mental_Reaction"), "Reazione mentale", "Reazione dopo il colpo.")
        add_pie(_value_counts_series(dsec, "Lie_End"), "Lie finale", "Dove finisce la palla.")
        add_pie(_value_counts_series(dsec, "Rating"), "Voto", "Distribuzione voto 1–5.")
        if dist is not None and not dist.empty:
            add_pie(dist.set_index("Fascia")["Colpi"], "Colpi per fascia distanza", "Volume per intervallo di partenza.")

    # --- 1) Medie
    story.append(Paragraph("Average Session Data", h_center))
    add_note(
        "Categoria = settore di gioco. Colpi per sessione = totale diviso i giorni con almeno un colpo. "
        "Media SG = modello practice (didattico). Impatto e reazione = valori più frequenti."
    )
    avg = category_avg_frame(df_f)
    if avg.empty:
        story.append(Paragraph("Nessun dato.", note))
    else:
        add_table(
            [
                "Categoria",
                "Colpi totali",
                "Colpi per sessione",
                "Media voto",
                "Media SG",
                "Impatto più frequente",
                "Reazione mentale + frequente",
            ],
            [
                [
                    r["Categoria"],
                    int(r["Colpi totali"]),
                    _fmt_num(r["Colpi per sessione"]),
                    _fmt_num(r["Media voto"]),
                    _fmt_num(r["Media SG"], "sg"),
                    r["Impatto più frequente"],
                    r["Reazione mentale + frequente"],
                ]
                for _, r in avg.iterrows()
            ],
        )

    def sector_long_short(cat: str, title: str, step: int) -> None:
        dsec = df_f[df_f["Category"] == cat]
        story.append(PageBreak())
        story.append(Paragraph(title, h_center))
        add_note(f"Settore {CATEGORIES[cat]}. + laterale/profondità = destra/lungo; − = sinistra/corto.")
        if dsec.empty:
            story.append(Paragraph("Nessun colpo in questo settore.", note))
            return
        story.append(Paragraph("Medie per bastone", h3))
        add_note("Distanza = partenza media. Profondità e laterale sono medie con segno.")
        means = club_means_frame(dsec)
        if means.empty:
            story.append(Paragraph("Nessuna media bastone.", note))
        else:
            add_table(
                [
                    "Bastone",
                    "N. colpi",
                    "Media voto",
                    "Media distanza",
                    "Media SG",
                    "Media profondità",
                    "Media laterale",
                ],
                [
                    [
                        r["Club"],
                        int(r["Colpi"]),
                        _fmt_num(r["Media_voto"]),
                        _fmt_num(r["Media_distanza_m"]),
                        _fmt_num(r["Media_SG"], "sg"),
                        _fmt_num(r["Media_profondita_m"], "sg") if pd.notna(r["Media_profondita_m"]) else "—",
                        _fmt_num(r["Media_laterale_m"], "sg") if pd.notna(r["Media_laterale_m"]) else "—",
                    ]
                    for _, r in means.iterrows()
                ],
            )
        story.append(Paragraph("Frequenze per bastone", h3))
        add_note("Valore più ripetuto nel periodo, non una media numerica.")
        freq = club_freq_frame(dsec)
        if cat == "SHORT":
            freq = freq.drop(columns=["Curvatura + frequente"], errors="ignore")
            headers_f = ["Bastone", "Colpi", "Reazione mentale + frequente", "Impatto + frequente", "Lie finale + frequente"]
            rows_f = [
                [r["Club"], int(r["Colpi"]), r["Reazione mentale + frequente"], r["Impatto + frequente"], r["Lie finale + frequente"]]
                for _, r in freq.iterrows()
            ] if not freq.empty else []
        else:
            headers_f = [
                "Bastone", "Colpi", "Reazione mentale + frequente", "Impatto + frequente",
                "Curvatura + frequente", "Lie finale + frequente",
            ]
            rows_f = [
                [
                    r["Club"], int(r["Colpi"]), r["Reazione mentale + frequente"],
                    r["Impatto + frequente"], r["Curvatura + frequente"], r["Lie finale + frequente"],
                ]
                for _, r in freq.iterrows()
            ] if not freq.empty else []
        add_table(headers_f, rows_f)

        story.append(Paragraph(f"Medie per distanza ({step} m)", h3))
        add_note("Impatto/curvatura = moda della fascia. Laterale e frontale = medie con segno.")
        dist = distance_avg_frame(dsec, step)
        if cat == "SHORT" and not dist.empty:
            add_table(
                ["Fascia", "Colpi", "Media impatto", "Media laterale", "Media frontale"],
                [
                    [
                        r["Fascia"], int(r["Colpi"]), r["Media impatto"],
                        _fmt_num(r["Media laterale m"], "sg"), _fmt_num(r["Media frontale m"], "sg"),
                    ]
                    for _, r in dist.iterrows()
                ],
            )
        elif not dist.empty:
            add_table(
                ["Fascia", "Colpi", "Media impatto", "Media curvatura", "Media laterale", "Media frontale"],
                [
                    [
                        r["Fascia"], int(r["Colpi"]), r["Media impatto"], r["Media curvatura"],
                        _fmt_num(r["Media laterale m"], "sg"), _fmt_num(r["Media frontale m"], "sg"),
                    ]
                    for _, r in dist.iterrows()
                ],
            )
        else:
            story.append(Paragraph("Nessuna fascia distanza.", note))

        pies_from_sector(dsec, dist, putting=False, short=(cat == "SHORT"))
        if cat == "SHORT":
            add_short_scatter(dsec)
        else:
            for cl in sorted(dsec["Club"].dropna().astype(str).unique()):
                add_range_scatter(dsec, cl)

    sector_long_short("RANGE", "Long game-Range", 10)
    sector_long_short("SHORT", "Short game (<50 m)", 5)

    # putting
    story.append(PageBreak())
    story.append(Paragraph("Putting", h_center))
    dputt = df_f[df_f["Category"] == "PUTT"]
    add_note("Niente curvatura: un putt è dritto, push o pull. Le tabelle sono per distanza, non per bastone.")
    if dputt.empty:
        story.append(Paragraph("Nessun putt nel periodo.", note))
    else:
        story.append(Paragraph("Medie per distanza (1 m)", h3))
        add_note("Fasce di 1 metro sulla distanza di partenza.")
        pm = putting_dist_means_frame(dputt)
        if pm.empty:
            story.append(Paragraph("Nessuna media putting.", note))
        else:
            add_table(
                ["Fascia", "Colpi", "Media voto", "Media distanza", "Media SG", "Media finale"],
                [
                    [
                        r["Fascia"], int(r["Colpi"]), _fmt_num(r["Media_voto"]),
                        _fmt_num(r["Media_distanza_m"]), _fmt_num(r["Media_SG"], "sg"),
                        _fmt_num(r["Media_finale_m"]),
                    ]
                    for _, r in pm.iterrows()
                ],
            )
        story.append(Paragraph("Frequenze per distanza", h3))
        add_note("Impatto, traiettoria e reazione mentale più frequenti nella fascia.")
        pf = putting_dist_freq_frame(dputt)
        if pf.empty:
            story.append(Paragraph("Nessuna frequenza putting.", note))
        else:
            add_table(
                ["Fascia", "Colpi", "Impatto + frequente", "Traiettoria + frequente", "Reazione mentale + frequente"],
                [
                    [r["Fascia"], int(r["Colpi"]), r["Impatto + frequente"], r["Traiettoria + frequente"], r["Reazione mentale + frequente"]]
                    for _, r in pf.iterrows()
                ],
            )
        pies_from_sector(dputt, pd.DataFrame(), putting=True, short=False)
        story.append(Paragraph("Realizzazione per intervallo di partenza", h3))
        add_note("Realizzato = distanza finale ≈ 0 m. Medie per sessione = diviso i giorni con dati.")
        mk = putting_make_session_frame(dputt)
        add_table(
            ["Intervallo partenza", "Putt medi / sessione", "Realizzati totali", "Realizzati medi / sessione", "% fatti"],
            [
                [
                    r["Intervallo partenza"],
                    _fmt_num(r["Putt medi / sessione"]),
                    int(r["Realizzati totali"]),
                    _fmt_num(r["Realizzati medi / sessione"]),
                    _fmt_num(r["% fatti"], "pct"),
                ]
                for _, r in mk.iterrows()
            ] if not mk.empty else [],
        )

    doc.build(story, onFirstPage=draw_chrome, onLaterPages=draw_chrome)
    buf.seek(0)
    return buf.read()


def _pdf_filename(user: str, period: str) -> str:
    def slug(s: str) -> str:
        s = str(s).strip().replace(" ", "-")
        return "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in s).strip("-") or "Utente"

    return f"ZRS-{slug(user)}-{slug(period)}-{datetime.date.today():%Y%m%d}.pdf"


def pdf_panel(user: str, session_name: str) -> None:
    st.markdown("<div class='zrs-center-title'>PDF</div>", unsafe_allow_html=True)
    q = st.columns([11, 1])
    with q[1]:
        help_icon(
            "Il PDF usa solo il periodo (tutti i settori). "
            "Nome file: ZRS-Cognome-Periodo-Data.pdf. "
            "Intestazione e copyright su ogni pagina."
        )
    period = st.selectbox("Periodo", PERIOD_LABELS, key="pdf_period")
    df_all = load_data()
    df_u = df_all[df_all["User"] == user]
    df_f = filter_period(df_u, session_name, period)

    n_r = int((df_f["Category"] == "RANGE").sum()) if not df_f.empty else 0
    n_s = int((df_f["Category"] == "SHORT").sum()) if not df_f.empty else 0
    n_p = int((df_f["Category"] == "PUTT").sum()) if not df_f.empty else 0
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Colpi registrati", len(df_f))
    m2.metric("Range", n_r)
    m3.metric("Gioco corto", n_s)
    m4.metric("Putting", n_p)

    if df_f.empty:
        st.info("Nessun colpo in questo filtro. Registra dati o cambia periodo.")
        brand_footer()
        return

    if st.button("Genera PDF Review", type="primary", use_container_width=True, key="pdf_build_btn"):
        try:
            st.session_state["pdf_bytes"] = build_review_pdf(df_f, user, period)
            st.session_state["pdf_name"] = _pdf_filename(user, period)
            st.success("PDF pronto. Scaricalo con il tasto sotto.")
        except ImportError:
            st.error(
                "Per il PDF servono i pacchetti reportlab e matplotlib. "
                "Aggiorna requirements.txt e rideploya l'app (il collegamento Google Sheets resta invariato)."
            )
            brand_footer()
            return
        except Exception as exc:
            st.error(f"Impossibile generare il PDF: {exc}")
            brand_footer()
            return

    pdf_bytes = st.session_state.get("pdf_bytes")
    pdf_name = st.session_state.get("pdf_name", "ZRS.pdf")
    if pdf_bytes:
        st.download_button(
            label="Scarica PDF",
            data=pdf_bytes,
            file_name=pdf_name,
            mime="application/pdf",
            type="primary",
            use_container_width=True,
            key="pdf_download_btn",
        )
    brand_footer()


# =============================================================================
# Main
# =============================================================================
def main() -> None:
    inject_styles()

    if "splash_done" not in st.session_state:
        run_splash_sequence()
        st.session_state["splash_done"] = True
        st.rerun()

    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
    if "post_auth_logo_pending" not in st.session_state:
        st.session_state["post_auth_logo_pending"] = False

    if not st.session_state["logged_in"]:
        login_screen()
        return

    user = str(st.session_state["user"])
    if st.session_state.get("post_auth_logo_pending", False):
        run_post_auth_logo()
        st.session_state["post_auth_logo_pending"] = False
        st.rerun()

    session_name = session_name_today()

    centered_logo_with_help(HELP_WHY)
    st.markdown(
        f"<p style='text-align:center;color:{MUTED};margin-top:-8px;'><b>{user}</b> · {session_name}</p>",
        unsafe_allow_html=True,
    )
    page = st.radio(
        "Sezione",
        ["Inserimento dati", "Review", "PDF"],
        horizontal=True,
        key="main_page_home",
        label_visibility="collapsed",
    )
    c_logout_1, c_logout_2 = st.columns([3, 1])
    with c_logout_2:
        if st.button("Logout / cambia utente", use_container_width=True):
            st.session_state["logged_in"] = False
            st.session_state["post_auth_logo_pending"] = False
            st.session_state.pop("user", None)
            st.rerun()

    if page == "Inserimento dati":
        st.session_state.setdefault("wz_cat", None)
        if st.session_state["wz_cat"] is None:
            c1, c2, c3 = st.columns(3)
            if c1.button("Range\n(gioco lungo)", use_container_width=True):
                reset_wizard()
                st.session_state["wz_cat"] = "RANGE"
                st.rerun()
            if c2.button("Gioco corto\n(<50 m)", use_container_width=True):
                reset_wizard()
                st.session_state["wz_cat"] = "SHORT"
                st.rerun()
            if c3.button("Putting", use_container_width=True):
                reset_wizard()
                st.session_state["wz_cat"] = "PUTT"
                st.rerun()
            brand_footer()
        else:
            if st.button("Torna alla scelta settore"):
                reset_wizard()
                st.session_state["wz_cat"] = None
                st.rerun()
            cat = st.session_state["wz_cat"]
            if cat == "RANGE":
                wizard_range(session_name, user)
            elif cat == "SHORT":
                wizard_short(session_name, user)
            else:
                wizard_putt(session_name, user)
            brand_footer()

    elif page == "PDF":
        pdf_panel(user, session_name)

    else:
        review_panel(user, session_name)


if __name__ == "__main__":
    main()
