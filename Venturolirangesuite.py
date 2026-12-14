"""
Zanardelli Range Suite — strumento del coach (gioco lungo, gioco corto, putting).
Le colonne del foglio e la connessione Google Sheets restano quelle originali.
"""

from __future__ import annotations

import colorsys
import datetime
import io
import struct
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
OFF_WHITE = "#FFFFFF"
TEXT = "#1A1A1A"
MUTED = "#3A3A3A"
ACCENT_BLUE = "#3E6F8E"
SUCCESS_GREEN = "#3D8B3D"
CARD_BG = "#FFFFFF"
CARD_BORDER = "#E2E2E2"
ORANGE = "#C47A2C"
SAND = "#C4A574"
QUOTE = "#2C2C2C"

PASSWORD_DEFAULT = "supernova.analytics"

CATEGORIES = {
    "RANGE": "Gioco lungo",
    "SHORT": "Gioco corto",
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
RANGE_DEPTH = ["In linea col bersaglio", "Corto del bersaglio", "Lungo del bersaglio"]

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
SHORT_DEPTH = ["In linea", "Corto", "Lungo"]

PUTT_IMPACT = ["Centro", "Punta", "Tacco", "Flappa"]
PUTT_TRAJ = ["Dritta", "Pull", "Push"]
PUTT_RESULT = ["In buca", "Corto", "Lungo"]

MENTAL_OPTIONS = [
    "Molto negativa",
    "Negativa",
    "Neutra",
    "Positiva",
    "Molto positiva",
]

CLUBS_WOODS = ["DR", "Mini DR", "2W", "3W", "4W", "5W", "7W", "9W", "11W"]
CLUBS_HYBRIDS = ["DI", "2H", "3H", "4H", "5H", "6H", "7H", "8H", "9H"]
CLUBS_IRONS = ["1i", "2i", "3i", "4i", "5i", "6i", "7i", "8i", "9i"]
CLUBS_WEDGES = [
    "PW", "GW", "AW", "SW", "LW", "UW",
    "46°", "48°", "50°", "52°", "54°", "56°", "58°", "60°", "62°", "64°", "66°",
    "Chipper",
]
CLUBS_LONG = CLUBS_WOODS + CLUBS_HYBRIDS + CLUBS_IRONS + CLUBS_WEDGES
CLUBS_SHORT = [
    "Putt", "Hy/Legno",
    "5i", "6i", "7i", "8i", "9i", "PW",
    "48°", "50°", "52°", "54°", "56°", "58°", "60°", "62°", "64°",
]

LIE_AFTER_RANGE = ["Fairway", "First cut", "Semi-rough", "Rough", "Bunker", "Fringe", "Green"]

PERIOD_LABELS = [
    "Sessione di oggi",
    "Ultimi 7 giorni",
    "Ultimo mese",
    "Ultimi 3 mesi",
    "Ultimi 6 mesi",
    "Ultimo anno",
    "Tutta la carriera",
]

MESI = [
    "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
    "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre",
]

CHART_PALETTE = [
    "#C45C26",
    "#1F4E79",
    "#2F6F4E",
    "#8C3A4B",
    "#3E6F8E",
    "#6B5424",
    "#3D5A4C",
    "#7A4E2D",
    "#24515A",
    "#5C4A6E",
    "#8A5A2A",
    "#2C4A6E",
]

HELP_WHY = """
**Perché è nata**

In allenamento si colpiscono tante palle e a fine seduta, in testa, resta una sensazione. Non un fatto.
Questa suite è lo strumento del coach: ogni colpo diventa un appunto fatto allo stesso modo, così tra una settimana o tra tre mesi si rilegge il vizio vero, non il ricordo del colpo più bello.

**Come funziona**
- Si entra con l'ID dell'atleta. I colpi restano sul foglio già collegato.
- Si sceglie il settore e si compila il colpo un passo alla volta. Le qualità del colpo sono pulsanti. Ogni distanza si scrive in metri, col numero vero.
- La seduta è la data di oggi. Non c'è un nome da inventare: il confronto su 7 giorni, 3 mesi o l'anno resta pulito.
- In Analisi si guarda un settore. Nel PDF si sceglie solo il periodo e escono tutti.
- I numeri servono a vedere cosa si ripete. Un colpo solo non racconta il gioco.
"""

HELP_SG = (
    "Lo strokes gained di questa suite è un conto didattico, lo stesso su tutti i colpi. "
    "Si parte dalla difficoltà attesa (distanza e lie) e si guarda cosa resta dopo il colpo, tolto il colpo stesso. "
    "Sopra zero il colpo ha lasciato una situazione migliore di quella attesa. Sotto zero, peggiore. "
    "Non è il numero del Tour: serve a confrontare le sedute di questo atleta, dentro questa suite."
)


def copyright_plain() -> str:
    year = datetime.date.today().year
    return (
        f"© {year} Zanardelli Range Suite, Inspired by Andrea Zanardelli, "
        "Designed by Edoardo Venturoli, www.zanardelligolf.com"
    )


def copyright_html() -> str:
    year = datetime.date.today().year
    return (
        "<div class='sn-footer'>"
        f"© {year} Zanardelli Range Suite, Inspired by Andrea Zanardelli, "
        "Designed by Edoardo Venturoli<br>"
        '<a href="https://www.zanardelligolf.com" target="_blank">www.zanardelligolf.com</a>'
        "</div>"
    )


def session_name_today() -> str:
    return datetime.date.today().isoformat()


def inject_styles() -> None:
    st.markdown(
        f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Source+Sans+3:ital,wght@0,400;0,600;0,700;1,400&family=IBM+Plex+Sans:wght@600;700&display=swap');
    #MainMenu, footer, header {{visibility: hidden; height: 0; display: none !important;}}
    [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
    [data-testid="stStatusWidget"], [data-testid="stHeaderActionElements"],
    [data-testid="stAppDeployButton"], [data-testid="stMainMenu"],
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"], [data-testid="manage-app-button"],
    .stDeployButton, .stAppDeployButton, div[class*="stDeployButton"] {{
        display: none !important; visibility: hidden !important;
        height: 0 !important; width: 0 !important; overflow: hidden !important;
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
        background: {WHITE};
        color: {TEXT};
    }}
    .block-container {{
        padding-top: 0.45rem;
        padding-bottom: 4.2rem;
        max-width: 920px;
    }}
    h1, h2, h3, h4 {{
        color: {BLACK};
        font-family: 'IBM Plex Sans', sans-serif;
        font-weight: 700;
        letter-spacing: -0.02em;
    }}
    p, span, label {{ color: {TEXT}; }}
    [data-testid="stTabs"] button[role="tab"] {{
        font-weight: 700 !important;
        color: {MUTED} !important;
    }}
    div[data-baseweb="select"] > div,
    .stTextInput input,
    .stNumberInput input {{
        border-radius: 10px !important;
        border: 1.5px solid #C8C8C8 !important;
        background: {WHITE} !important;
        min-height: 3.1rem !important;
        font-size: 1.12rem !important;
    }}
    .stTextInput input:focus,
    .stNumberInput input:focus {{
        border-color: {ORANGE} !important;
        box-shadow: 0 0 0 2px rgba(196, 122, 44, 0.18) !important;
    }}
    [data-testid="stMetric"] {{
        background: {WHITE};
        border: 1px solid {CARD_BORDER};
        border-radius: 12px;
        padding: 8px 10px;
    }}
    [data-testid="stMetricLabel"] {{ color: {MUTED} !important; font-weight: 600 !important; }}
    [data-testid="stMetricValue"] {{ color: {TEXT} !important; font-weight: 800 !important; }}
    div[data-testid="stHorizontalBlock"] > div .stButton > button {{
        min-height: 3.05rem !important;
        font-size: 0.84rem !important;
        border-radius: 10px !important;
        border: 1.5px solid #D0D0D0 !important;
        background: {WHITE} !important;
        color: {BLACK} !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.03em !important;
        white-space: normal !important;
        line-height: 1.15 !important;
        padding: 0.35rem 0.35rem !important;
    }}
    div[data-testid="stHorizontalBlock"] > div .stButton > button:hover {{
        border-color: {ORANGE} !important;
        color: #8A4E12 !important;
    }}
    .stButton > button {{
        text-transform: uppercase !important;
        font-weight: 700 !important;
        letter-spacing: 0.03em !important;
    }}
    .stButton > button[kind="primary"], .stDownloadButton > button {{
        min-height: 3.15rem !important;
        border-radius: 10px !important;
        border: 0 !important;
        color: #fff !important;
        background: {ORANGE} !important;
    }}
    .stRadio > div {{
        background: {WHITE};
        border: 1px solid {CARD_BORDER};
        border-radius: 12px;
        padding: 8px 10px;
    }}
    .stCaption, [data-testid="stCaptionContainer"] {{ color: {MUTED} !important; }}
    .sn-footer {{
        text-align: center;
        color: {BLACK};
        font-size: 0.82rem;
        margin-top: 1.6rem;
        padding: 0.85rem 0.4rem 0.2rem 0.4rem;
        border-top: 1px solid #D9D9D9;
        line-height: 1.55;
    }}
    .sn-footer a {{ color: {BLACK} !important; text-decoration: none; }}
    .zrs-quote {{
        text-align: center;
        color: {QUOTE};
        font-family: 'Source Sans 3', sans-serif;
        font-style: italic;
        font-size: 1.02rem;
        line-height: 1.35;
        margin: 0.15rem 0 0.45rem 0;
    }}
    .zrs-quote span {{
        display: block;
        font-style: normal;
        font-size: 0.84rem;
        color: {QUOTE};
        margin-top: 0.12rem;
    }}
    .zrs-center-title {{
        text-align: center;
        font-family: 'IBM Plex Sans', sans-serif;
        font-weight: 800;
        font-size: 1.28rem;
        margin: 0.35rem 0 0.7rem 0;
        color: {BLACK};
    }}
    .zrs-chart-box {{
        background: {WHITE};
        border: 1px solid {CARD_BORDER};
        border-radius: 12px;
        padding: 12px 14px 4px 14px;
        margin: 10px 0 16px 0;
    }}
    .zrs-chart-caption {{
        color: {MUTED};
        font-size: 0.86rem;
        margin: 0 0 8px 0;
        border-left: 3px solid {ORANGE};
        padding-left: 10px;
    }}
</style>
""",
        unsafe_allow_html=True,
    )


def ui_label(value: Any) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return ""
    text = str(value).strip()
    if text in ("", "nan", "None", "NaT"):
        return ""
    return text


def quote_banner() -> None:
    st.markdown(
        '<div class="zrs-quote">"Apprendi la tecnica invece che subirla"'
        "<span>Andrea Zanardelli</span></div>",
        unsafe_allow_html=True,
    )


def _logo_image(width: str | int | None = None) -> None:
    try:
        if width == "stretch":
            st.image("logo.png", use_container_width=True)
        elif isinstance(width, int):
            st.image("logo.png", width=width)
        else:
            st.image("logo.png", use_container_width=True)
    except Exception:
        st.markdown(
            f"<div class='zrs-center-title'>{APP_NAME}</div>",
            unsafe_allow_html=True,
        )


def screen_header(help_text: str) -> None:
    quote_banner()
    left, mid, right = st.columns([1, 6, 1])
    with mid:
        img_col, q_col = st.columns([8, 1])
        with img_col:
            _logo_image("stretch")
        with q_col:
            help_icon(help_text)


def brand_footer() -> None:
    st.markdown(copyright_html(), unsafe_allow_html=True)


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


def chart_block(caption: str) -> None:
    st.markdown(f"<p class='zrs-chart-caption'>{caption}</p>", unsafe_allow_html=True)


def go_step(step: int) -> None:
    st.session_state["wz_step"] = step
    st.rerun()


def tap_grid(
    options: list[Any],
    key_prefix: str,
    cols_n: int,
    shot: dict[str, Any],
    field: str,
    next_step: int,
) -> None:
    cols = st.columns(cols_n)
    for i, opt in enumerate(options):
        if cols[i % cols_n].button(ui_label(opt), key=f"wz_{key_prefix}_{i}", use_container_width=True):
            shot[field] = opt
            go_step(next_step)


def wizard_nav(back_step: int | None, cancel_key: str, step: int) -> None:
    c1, c2 = st.columns(2)
    if back_step is not None and c1.button("Indietro", key=f"wz_nav_{cancel_key}_{step}", use_container_width=True):
        go_step(back_step)
    if (c2 if back_step is not None else c1).button("Annulla inserimento", key=cancel_key, use_container_width=True):
        request_reset()
        st.rerun()


def meters_form(key: str, lo: float, hi: float, step: float, back_step: int) -> float | None:
    lo = float(lo)
    hi = max(float(hi), lo)
    step = float(step)
    # Un valore rimasto in sessione (si torna indietro e si cambia il limite)
    # fuori da min/max o dallo step fa cadere number_input.
    cur = st.session_state.get(key, None)
    if isinstance(cur, (int, float)) and not isinstance(cur, bool):
        cur_f = float(cur)
        off_step = step > 0 and abs(((cur_f - lo) / step) - round((cur_f - lo) / step)) > 1e-6
        if cur_f < lo or cur_f > hi or off_step:
            del st.session_state[key]
    val = st.number_input(
        "Metri",
        min_value=float(lo),
        max_value=float(hi),
        value=None,
        step=float(step),
        key=key,
        label_visibility="collapsed",
        placeholder="Scrivi i metri",
    )
    st.caption("Scrivi i metri e conferma. Niente arrotondamenti di comodo.")
    b1, b2 = st.columns(2)
    if b1.button("Indietro", key=f"{key}_bk", use_container_width=True):
        go_step(back_step)
    if b2.button("Conferma", key=f"{key}_ok", type="primary", use_container_width=True):
        if val is None:
            st.error("Manca il numero.")
            return None
        return float(val)
    return None


# =============================================================================
# Strokes gained (modello didattico di pratica — invariato)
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
    conn.update(data=_sheet_ready(merged))
    st.cache_data.clear()


def _sheet_cell(value: Any) -> Any:
    """Celle che gspread riesce a serializzare. Lo schema delle colonne non cambia."""
    if value is None or value is pd.NaT:
        return ""
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()[:10]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        if np.isnan(value):
            return ""
        return float(value)
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    if text in ("", "nan", "NaT", "None"):
        return ""
    return text


def _sheet_ready(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        out[col] = out[col].map(_sheet_cell)
    return out


# =============================================================================
# Splash & login
# =============================================================================
def run_splash_sequence() -> None:
    holder = st.empty()
    with holder.container():
        st.markdown("<br>", unsafe_allow_html=True)
        quote_banner()
        c1, c2, c3 = st.columns([1, 3, 1])
        with c2:
            _logo_image("stretch")
    time.sleep(1.5)
    holder.empty()


def login_screen() -> None:
    st.markdown("<br>", unsafe_allow_html=True)
    screen_header(HELP_WHY)
    u = st.text_input("ID atleta", key="login_user").strip()
    privacy = st.checkbox(
        "Ho letto e accetto l'informativa privacy e il trattamento dei dati.",
        key="privacy_ok",
    )
    if st.button("Entra", type="primary", use_container_width=True):
        if not privacy:
            st.error("Per entrare serve l'accettazione della privacy.")
            return
        if not u:
            st.error("Scrivi l'ID dell'atleta.")
            return
        st.session_state["logged_in"] = True
        st.session_state["user"] = u.upper()
        st.session_state["post_auth_logo_pending"] = True
        st.rerun()
    brand_footer()
    st.stop()


def run_post_auth_logo_step() -> None:
    holder = st.empty()
    with holder.container():
        st.markdown("<br>", unsafe_allow_html=True)
        quote_banner()
        c1, c2, c3 = st.columns([1, 3, 1])
        with c2:
            _logo_image("stretch")
    time.sleep(1.4)
    holder.empty()


def reset_wizard() -> None:
    for k in list(st.session_state.keys()):
        if str(k).startswith("wz_"):
            del st.session_state[k]
    st.session_state["wz_cat"] = None
    st.session_state["wz_step"] = 0


def request_reset() -> None:
    """Non cancellare le chiavi dei widget nello stesso run in cui esistono.

    Streamlit solleva StreamlitAPIException se si fa del session_state['wz_…']
    dopo aver già disegnato quel pulsante. Si segna il reset e si applica
    all'inizio del run successivo, prima di qualunque widget.
    """
    st.session_state["_pending_reset"] = True


def lat_sign(direction: str, lateral_abs: float) -> float:
    if direction.startswith("A destra"):
        return float(abs(lateral_abs))
    if direction.startswith("A sinistra"):
        return -float(abs(lateral_abs))
    return 0.0


def depth_sign(depth_m: float, label: str) -> float:
    low = label.lower()
    if low.startswith("corto"):
        return -abs(depth_m)
    if low.startswith("lungo"):
        return abs(depth_m)
    return 0.0


def filter_period(df: pd.DataFrame, session_name: str, period: str) -> pd.DataFrame:
    if df.empty:
        return df
    d = df.copy()
    when = pd.to_datetime(d["Date"], errors="coerce")
    today = datetime.date.today()
    today_ts = pd.Timestamp(today)
    if period in ("Sessione di oggi", "Current session", "Sessione corrente"):
        by_name = d[d["SessionName"].astype(str) == str(session_name)]
        if not by_name.empty:
            return by_name
        return d[when.dt.date == today]
    windows = {
        "Ultimi 7 giorni": 7,
        "Last 7 days": 7,
        "Ultimo mese": 30,
        "Last month": 30,
        "Ultimi 3 mesi": 91,
        "Last 3 months": 91,
        "Ultimi 6 mesi": 182,
        "Last 6 months": 182,
        "Ultimo anno": 365,
        "Last year": 365,
    }
    days = windows.get(period)
    if days is None:
        return d
    return d[when >= today_ts - pd.Timedelta(days=days)]


def n_sessions(df: pd.DataFrame) -> int:
    if df.empty or "Date" not in df.columns:
        return 1
    dates = pd.to_datetime(df["Date"], errors="coerce").dropna()
    if dates.empty:
        return 1
    return max(int(dates.dt.date.nunique()), 1)


def most_frequent(series: pd.Series) -> str:
    s = series.dropna().astype(str)
    s = s[~s.isin(["", "nan", "None", "NaT"])]
    if s.empty:
        return "—"
    return ui_label(s.mode().iloc[0])


def _per_session(n: int, sessions: int) -> float:
    return round(n / max(sessions, 1), 2)


def putt_fascia(dist: float) -> tuple[str, float]:
    d = float(dist)
    if d >= 25:
        return "25+ m", 25.0
    if d < 11:
        lo = int(np.floor(d))
        return f"{lo}–{lo + 1} m", float(lo)
    steps = int(np.floor((d - 11) / 2.0))
    lo = 11 + steps * 2
    if lo >= 25:
        return "25+ m", 25.0
    return f"{lo}–{lo + 2} m", float(lo)


def fascia_step(dist: float, step: float) -> tuple[str, float]:
    lo = float(np.floor(float(dist) / step) * step)
    return f"{int(lo)}–{int(lo + step)} m", lo


def miss_side(depth: Any, direction: Any) -> str:
    if pd.notna(depth):
        try:
            val = float(depth)
        except (TypeError, ValueError):
            val = 0.0
        if val < -0.01:
            return "corto"
        if val > 0.01:
            return "lungo"
    text = str(direction or "").strip().lower()
    if text.startswith("corto"):
        return "corto"
    if text.startswith("lungo"):
        return "lungo"
    return ""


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


def colors_for(labels: list[str]) -> list[str]:
    n = len(labels)
    if n <= len(CHART_PALETTE):
        return CHART_PALETTE[:n]
    out = []
    for i in range(n):
        hue = (i * 0.61803398875) % 1.0
        r, g, b = colorsys.hsv_to_rgb(hue, 0.58, 0.62)
        out.append(f"#{int(r * 255):02X}{int(g * 255):02X}{int(b * 255):02X}")
    return out


def ordered_clubs(present: list[str], kind: str) -> list[str]:
    catalog = CLUBS_LONG if kind == "RANGE" else CLUBS_SHORT
    seen = []
    for club in catalog:
        if club in present and club not in seen:
            seen.append(club)
    for club in present:
        if club not in seen:
            seen.append(club)
    return seen


def _chart_layout(fig: go.Figure, title: str, xlab: str, ylab: str, legend: str) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color=BLACK)),
        font=dict(family="Source Sans 3", size=13, color=TEXT),
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        margin=dict(t=56, b=48, l=56, r=24),
        legend=dict(
            title=dict(text=legend),
            bgcolor="rgba(255,255,255,0.96)",
            bordercolor=CARD_BORDER,
            borderwidth=1,
        ),
        xaxis=dict(title=xlab, gridcolor="#E6E6E6", zerolinecolor="#888888", linecolor="#B5B5B5"),
        yaxis=dict(title=ylab, gridcolor="#E6E6E6", zerolinecolor="#888888", linecolor="#B5B5B5"),
    )
    return fig


def _polar_radius(theta: float, angs: list[float], radii: list[float]) -> float:
    aa = np.mod(np.asarray(angs, dtype=float), 2 * np.pi)
    rr = np.asarray(radii, dtype=float)
    order = np.argsort(aa)
    aa = aa[order]
    rr = rr[order]
    uniq_a: list[float] = []
    uniq_r: list[float] = []
    for ang_i, r_i in zip(aa, rr):
        if uniq_a and abs(float(ang_i) - uniq_a[-1]) < 1e-3:
            uniq_r[-1] = min(uniq_r[-1], float(r_i))
        else:
            uniq_a.append(float(ang_i))
            uniq_r.append(float(r_i))
    if len(uniq_a) == 1:
        return uniq_r[0]
    target = float(np.mod(theta, 2 * np.pi))
    ext_a = np.concatenate([[uniq_a[-1] - 2 * np.pi], uniq_a, [uniq_a[0] + 2 * np.pi]])
    ext_r = np.concatenate([[uniq_r[-1]], uniq_r, [uniq_r[0]]])
    return float(np.interp(target, ext_a, ext_r))


def green_outline(green_xy: np.ndarray, other_xy: np.ndarray, samples: int = 220) -> np.ndarray | None:
    """Curva del green: passa dai 3 punti green più lontani e lascia fuori gli altri lie."""
    if green_xy is None or len(green_xy) == 0:
        return None
    g = np.atleast_2d(np.asarray(green_xy, dtype=float))
    g = g[np.isfinite(g).all(axis=1)]
    if len(g) == 0:
        return None
    radii = np.hypot(g[:, 0], g[:, 1])
    angs = np.arctan2(g[:, 1], g[:, 0])
    chosen = list(np.argsort(radii)[::-1][: min(3, len(g))])
    knots_a = [float(angs[i]) for i in chosen]
    knots_r = [float(radii[i]) for i in chosen]
    extra_a: list[float] = []
    extra_r: list[float] = []
    if other_xy is not None and len(other_xy):
        o = np.atleast_2d(np.asarray(other_xy, dtype=float))
        o = o[np.isfinite(o).all(axis=1)]
        for x, y in o:
            rr = float(np.hypot(x, y))
            aa = float(np.arctan2(y, x))
            limit = _polar_radius(aa, knots_a, knots_r)
            if rr < limit - 0.05:
                extra_a.append(aa)
                extra_r.append(max(rr - 0.2, 0.0))
    all_a = knots_a + extra_a
    all_r = knots_r + extra_r
    if max(all_r) < 0.15:
        return None
    thetas = np.linspace(-np.pi, np.pi, samples, endpoint=False)
    rs = [_polar_radius(t, all_a, all_r) for t in thetas]
    xs = np.array(rs) * np.cos(thetas)
    ys = np.array(rs) * np.sin(thetas)
    xs = np.append(xs, xs[0])
    ys = np.append(ys, ys[0])
    return np.column_stack([xs, ys])


def plot_pie(df: pd.DataFrame, column: str, title: str, legend_help: str) -> None:
    plot_pie_series(_value_counts_series(df, column), title, legend_help)


def plot_pie_series(vc: pd.Series, title: str, legend_help: str) -> None:
    if vc is None or vc.empty:
        st.info("Non ci sono colpi per questo grafico.")
        return
    st.markdown("<div class='zrs-chart-box'>", unsafe_allow_html=True)
    chart_block(legend_help)
    fig = px.pie(
        values=vc.values,
        names=[str(x) for x in vc.index],
        title=title,
        hole=0.34,
        color_discrete_sequence=colors_for([str(x) for x in vc.index]),
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(
        paper_bgcolor=WHITE,
        height=520,
        margin=dict(t=60, b=40, l=20, r=20),
        font=dict(family="Source Sans 3", size=13, color=TEXT),
        title=dict(font=dict(size=16, color=BLACK)),
        legend=dict(orientation="h", y=-0.08),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


def plot_dispersion_range(df: pd.DataFrame) -> None:
    d = df.copy()
    d["x"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
    d["y"] = pd.to_numeric(d["Hole_Dist_End_m"], errors="coerce")
    d["Bastone"] = d["Club"].astype(str)
    d = d.dropna(subset=["x", "y"])
    if d.empty:
        st.info("Per questo grafico servono l'errore laterale e la distanza rimasta alla buca.")
        return
    clubs = ordered_clubs(list(d["Bastone"].unique()), "RANGE")
    palette = colors_for(clubs)
    outside = int(((d["x"].abs() > 100) | (d["y"] < 0) | (d["y"] > 350)).sum())
    st.markdown("<div class='zrs-chart-box'>", unsafe_allow_html=True)
    note = (
        "Ogni punto è la posizione finale del colpo. "
        "In orizzontale l'errore laterale: lo zero è in mezzo alla linea, −100 m è tutto a sinistra, +100 m tutto a destra. "
        "In verticale i metri che restano alla buca: 0 è la buca, la freccia arriva a 350 m. "
        "Il colore è il bastone, qualunque sia il lie di arrivo."
    )
    if outside:
        note += f" {outside} colpi cadono fuori da questo riquadro e non sono disegnati."
    chart_block(note)
    fig = px.scatter(
        d,
        x="x",
        y="y",
        color="Bastone",
        hover_data=["Rating", "Date"],
        category_orders={"Bastone": clubs},
        color_discrete_sequence=palette,
        title="Dispersione del gioco lungo",
    )
    fig.add_vline(x=0, line_dash="dash", line_color="#444444", line_width=1.4)
    fig.update_xaxes(range=[-100, 100], dtick=20, title="Errore laterale (m)")
    fig.update_yaxes(range=[0, 350], dtick=50, title="Distanza rimasta alla buca (m)")
    fig.add_annotation(
        x=-100, y=350, ax=-100, ay=300,
        xref="x", yref="y", axref="x", ayref="y",
        showarrow=True, arrowhead=2, arrowsize=1.1, arrowwidth=1.4, arrowcolor=BLACK,
    )
    _chart_layout(fig, "Dispersione del gioco lungo", "Errore laterale (m)", "Distanza rimasta alla buca (m)", "Bastone")
    fig.update_layout(height=760)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


def plot_dispersion_short(df: pd.DataFrame) -> None:
    d = df.copy()
    d["x"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
    d["y"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
    d["partenza"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    d = d.dropna(subset=["x", "y"])
    if d.empty:
        st.info("Per la vista dall'alto servono errore laterale e errore di profondità.")
        return
    bands = d["partenza"].apply(lambda v: fascia_step(v, 5) if pd.notna(v) else ("n.d.", 999))
    d["Fascia"] = [b[0] for b in bands]
    d["ord"] = [b[1] for b in bands]
    labels = [x for x in d.sort_values("ord")["Fascia"].drop_duplicates().tolist() if x != "n.d."]
    if (d["Fascia"] == "n.d.").any():
        labels.append("n.d.")
    palette = colors_for(labels)
    lie = d["Lie_End"].astype(str).str.strip().str.lower()
    green = d.loc[lie.eq("green"), ["x", "y"]].to_numpy(dtype=float)
    other = d.loc[~lie.eq("green"), ["x", "y"]].to_numpy(dtype=float)
    curve = green_outline(green, other)
    st.markdown("<div class='zrs-chart-box'>", unsafe_allow_html=True)
    chart_block(
        "La buca è lo zero. A destra del grafico la palla è a destra della buca, in alto è lunga. "
        "Il colore è la fascia di partenza, a blocchi di 5 metri: non il bastone. "
        "Il verde è disegnato sui tre arrivi su green più lontani dalla buca e gira intorno ai colpi che non sono finiti su green."
    )
    fig = go.Figure()
    if curve is not None:
        fig.add_trace(go.Scatter(
            x=curve[:, 0], y=curve[:, 1], mode="lines", fill="toself",
            line=dict(color="#2F6B32", width=2),
            fillcolor="rgba(76, 140, 72, 0.28)",
            name="Green", hoverinfo="skip",
        ))
    fig.add_trace(go.Scatter(
        x=[0], y=[0], mode="markers",
        marker=dict(size=11, color="#111111"),
        name="Buca",
    ))
    for i, lab in enumerate(labels):
        sub = d[d["Fascia"] == lab]
        fig.add_trace(go.Scatter(
            x=sub["x"], y=sub["y"], mode="markers", name=str(lab),
            marker=dict(size=11, color=palette[i % len(palette)], line=dict(width=0.4, color="#222")),
        ))
    xs = list(d["x"]) + [0]
    ys = list(d["y"]) + [0]
    if curve is not None:
        xs += list(curve[:, 0])
        ys += list(curve[:, 1])
    pad = 2.0
    xmin, xmax = min(xs) - pad, max(xs) + pad
    ymin, ymax = min(ys) - pad, max(ys) + pad
    span = max(xmax - xmin, ymax - ymin, 8)
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    fig.update_xaxes(range=[cx - span / 2, cx + span / 2], title="Errore laterale (m)", dtick=5, zeroline=True)
    fig.update_yaxes(
        range=[cy - span / 2, cy + span / 2],
        title="Errore di profondità (m)",
        dtick=5, zeroline=True, scaleanchor="x", scaleratio=1,
    )
    _chart_layout(fig, "Dispersione del gioco corto", "Errore laterale (m)", "Errore di profondità (m)", "Fascia di partenza")
    fig.update_layout(height=720)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


def plot_sg_trend(df_f: pd.DataFrame, cat: str) -> None:
    series = monthly_sg(df_f, cat)
    if series.empty:
        st.info(f"Nessun colpo di {CATEGORIES[cat].lower()} in questo periodo, quindi niente andamento.")
        return
    labels = [month_label(p) for p in series.index]
    fig = go.Figure()
    fig.add_hline(y=0, line_dash="dash", line_color="#666666")
    fig.add_trace(go.Scatter(
        x=labels, y=series.values, mode="lines+markers",
        marker=dict(size=9, color=ORANGE),
        line=dict(color=ORANGE, width=2),
        name="SG medio",
    ))
    _chart_layout(fig, CATEGORIES[cat], "Mese", "Strokes gained", "")
    fig.update_layout(height=360, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)


# =============================================================================
# Quadri
# =============================================================================
def category_avg_frame(df_f: pd.DataFrame) -> pd.DataFrame:
    if df_f.empty:
        return pd.DataFrame()
    d = df_f.copy()
    d["Rating"] = pd.to_numeric(d["Rating"], errors="coerce")
    d["Strokes_Gained"] = pd.to_numeric(d["Strokes_Gained"], errors="coerce")
    rows = []
    for cat in ("RANGE", "SHORT", "PUTT"):
        sub = d[d["Category"] == cat]
        if sub.empty:
            continue
        n = len(sub)
        sess = n_sessions(sub)
        rows.append({
            "Categoria": CATEGORIES[cat],
            "Colpi totali": n,
            "Colpi/sessione": _per_session(n, sess),
            "Media voto": sub["Rating"].mean(),
            "Media SG": sub["Strokes_Gained"].mean(),
            "Impatto + frequente": most_frequent(sub["Impact"]),
            "Reazione mentale + frequente": most_frequent(sub["Mental_Reaction"]),
            "Curvatura + frequente": most_frequent(sub["Curvature"]) if cat == "RANGE" else "—",
        })
    return pd.DataFrame(rows)


def club_means_frame(df_sector: pd.DataFrame, kind: str) -> pd.DataFrame:
    d = df_sector.copy()
    if d.empty:
        return pd.DataFrame()
    for col in ("Rating", "Strokes_Gained", "Start_Dist_m", "Proximity_Depth_m", "Proximity_Lateral_m", "End_Dist_m"):
        d[col] = pd.to_numeric(d[col], errors="coerce")
    sess = n_sessions(d)
    present = list(d["Club"].astype(str).unique())
    rows = []
    for club in ordered_clubs(present, kind):
        sub = d[d["Club"].astype(str) == club]
        n = len(sub)
        row: dict[str, Any] = {
            "Bastone": club,
            "Colpi": n,
            "Colpi/sessione": _per_session(n, sess),
            "Media voto": sub["Rating"].mean(),
            "Media SG": sub["Strokes_Gained"].mean(),
        }
        if kind == "SHORT":
            row["Prossimità media alla buca (m)"] = sub["End_Dist_m"].mean()
        else:
            row["Media distanza (m)"] = sub["Start_Dist_m"].mean()
            row["Media profondità (m)"] = sub["Proximity_Depth_m"].mean()
            row["Media laterale (m)"] = sub["Proximity_Lateral_m"].mean()
        rows.append(row)
    return pd.DataFrame(rows)


def club_freq_frame(df_sector: pd.DataFrame, kind: str) -> pd.DataFrame:
    d = df_sector.copy()
    if d.empty:
        return pd.DataFrame()
    d["Start_Dist_m"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    sess = n_sessions(d)
    present = list(d["Club"].astype(str).unique())
    rows = []
    for club in ordered_clubs(present, kind):
        sub = d[d["Club"].astype(str) == club]
        n = len(sub)
        row = {
            "Bastone": club,
            "Colpi": n,
            "Colpi/sessione": _per_session(n, sess),
            "Reazione mentale + frequente": most_frequent(sub["Mental_Reaction"]),
            "Impatto + frequente": most_frequent(sub["Impact"]),
        }
        if kind == "RANGE":
            row["Curvatura + frequente"] = most_frequent(sub["Curvature"])
            row["Lie finale + frequente"] = most_frequent(sub["Lie_End"])
            row["Distanza min (m)"] = sub["Start_Dist_m"].min()
            row["Distanza max (m)"] = sub["Start_Dist_m"].max()
        else:
            row["Lie iniziale + frequente"] = most_frequent(sub["Lie_Start"])
            row["Lie finale + frequente"] = most_frequent(sub["Lie_End"])
        rows.append(row)
    return pd.DataFrame(rows)


def _with_fascia(df_sector: pd.DataFrame, step: float) -> tuple[pd.DataFrame, int]:
    d = df_sector.copy()
    sess = n_sessions(d)
    for col in ("Start_Dist_m", "Proximity_Depth_m", "Proximity_Lateral_m", "End_Dist_m", "Rating", "Strokes_Gained"):
        if col in d.columns:
            d[col] = pd.to_numeric(d[col], errors="coerce")
    d = d.dropna(subset=["Start_Dist_m"])
    if d.empty:
        return d, sess
    bands = d["Start_Dist_m"].apply(lambda v: fascia_step(v, step))
    d["Fascia"] = [b[0] for b in bands]
    d["_ord"] = [b[1] for b in bands]
    return d, sess


def distance_avg_frame(df_sector: pd.DataFrame, step: float, kind: str) -> pd.DataFrame:
    d, sess = _with_fascia(df_sector, step)
    if d.empty:
        return pd.DataFrame()
    rows = []
    for (fascia, ord_), sub in d.groupby(["Fascia", "_ord"], dropna=False):
        n = len(sub)
        if kind == "SHORT":
            rows.append({
                "Fascia": fascia,
                "_ord": ord_,
                "Colpi": n,
                "Colpi/sessione": _per_session(n, sess),
                "Media voto": sub["Rating"].mean(),
                "Media SG": sub["Strokes_Gained"].mean(),
                "Prossimità media alla buca (m)": sub["End_Dist_m"].mean(),
            })
        else:
            rows.append({
                "Fascia": fascia,
                "_ord": ord_,
                "Colpi": n,
                "Colpi/sessione": _per_session(n, sess),
                "Errore laterale (m)": sub["Proximity_Lateral_m"].mean(),
                "Errore frontale (m)": sub["Proximity_Depth_m"].mean(),
            })
    out = pd.DataFrame(rows).sort_values("_ord")
    return out.drop(columns=["_ord"])


def distance_freq_frame(df_sector: pd.DataFrame, step: float, kind: str) -> pd.DataFrame:
    d, sess = _with_fascia(df_sector, step)
    if d.empty:
        return pd.DataFrame()
    rows = []
    for (fascia, ord_), sub in d.groupby(["Fascia", "_ord"], dropna=False):
        n = len(sub)
        if kind == "SHORT":
            rows.append({
                "Fascia": fascia,
                "_ord": ord_,
                "Colpi": n,
                "Colpi/sessione": _per_session(n, sess),
                "Reazione mentale + frequente": most_frequent(sub["Mental_Reaction"]),
                "Impatto + frequente": most_frequent(sub["Impact"]),
                "Lie iniziale + frequente": most_frequent(sub["Lie_Start"]),
                "Lie finale + frequente": most_frequent(sub["Lie_End"]),
                "Bastone più usato": most_frequent(sub["Club"]),
            })
        else:
            rows.append({
                "Fascia": fascia,
                "_ord": ord_,
                "Colpi": n,
                "Colpi/sessione": _per_session(n, sess),
                "Impatto + frequente": most_frequent(sub["Impact"]),
                "Curvatura + frequente": most_frequent(sub["Curvature"]),
                "Reazione mentale + frequente": most_frequent(sub["Mental_Reaction"]),
                "Lie finale + frequente": most_frequent(sub["Lie_End"]),
            })
    out = pd.DataFrame(rows).sort_values("_ord")
    return out.drop(columns=["_ord"])


def putting_dist_means_frame(df_putt: pd.DataFrame) -> pd.DataFrame:
    d = df_putt.copy()
    if d.empty:
        return pd.DataFrame()
    sess = n_sessions(d)
    for col in ("Start_Dist_m", "Rating", "Strokes_Gained", "End_Dist_m"):
        d[col] = pd.to_numeric(d[col], errors="coerce")
    d = d.dropna(subset=["Start_Dist_m"])
    if d.empty:
        return pd.DataFrame()
    bands = d["Start_Dist_m"].apply(putt_fascia)
    d["Fascia"] = [b[0] for b in bands]
    d["_ord"] = [b[1] for b in bands]
    rows = []
    for (fascia, ord_), sub in d.groupby(["Fascia", "_ord"], dropna=False):
        n = len(sub)
        made = int((sub["End_Dist_m"].fillna(999) <= 0.05).sum())
        rows.append({
            "Fascia": fascia,
            "_ord": ord_,
            "Colpi": n,
            "Colpi/sessione": _per_session(n, sess),
            "Media voto": sub["Rating"].mean(),
            "Media SG": sub["Strokes_Gained"].mean(),
            "Media finale (m)": sub["End_Dist_m"].mean(),
            "% realizzati": (made / n * 100.0) if n else 0.0,
        })
    return pd.DataFrame(rows).sort_values("_ord").drop(columns=["_ord"])


def putting_dist_freq_frame(df_putt: pd.DataFrame) -> pd.DataFrame:
    d = df_putt.copy()
    if d.empty:
        return pd.DataFrame()
    sess = n_sessions(d)
    d["Start_Dist_m"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    d = d.dropna(subset=["Start_Dist_m"])
    if d.empty:
        return pd.DataFrame()
    bands = d["Start_Dist_m"].apply(putt_fascia)
    d["Fascia"] = [b[0] for b in bands]
    d["_ord"] = [b[1] for b in bands]
    rows = []
    for (fascia, ord_), sub in d.groupby(["Fascia", "_ord"], dropna=False):
        n = len(sub)
        rows.append({
            "Fascia": fascia,
            "_ord": ord_,
            "Colpi": n,
            "Colpi/sessione": _per_session(n, sess),
            "Impatto + frequente": most_frequent(sub["Impact"]),
            "Traiettoria + frequente": most_frequent(sub["Trajectory"]),
            "Reazione mentale + frequente": most_frequent(sub["Mental_Reaction"]),
        })
    return pd.DataFrame(rows).sort_values("_ord").drop(columns=["_ord"])


def putting_make_session_frame(df_putt: pd.DataFrame) -> pd.DataFrame:
    if df_putt.empty:
        return pd.DataFrame()
    d = df_putt.copy()
    d["sd"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
    d["ed"] = pd.to_numeric(d["End_Dist_m"], errors="coerce")
    d["depth"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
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
        missed = sub[sub["ed"].fillna(999) > 0.05]
        sides = [miss_side(r.depth, r.Direction_LR) for r in missed.itertuples(index=False)]
        known = [s for s in sides if s]
        if not known:
            pct_c: Any = np.nan
            pct_l: Any = np.nan
        else:
            pct_c = sides.count("corto") / len(known) * 100.0
            pct_l = sides.count("lungo") / len(known) * 100.0
        rows.append({
            "Intervallo partenza": f"{lab} m",
            "Putt medi / sessione": round(n / sess, 2),
            "Realizzati totali": made,
            "Realizzati medi / sessione": round(made / sess, 2),
            "% fatti": (made / n * 100.0) if n else 0.0,
            "% corti": pct_c,
            "% lunghi": pct_l,
        })
    return pd.DataFrame(rows)


def month_label(period: Any) -> str:
    return f"{MESI[int(period.month) - 1]} {str(int(period.year))[2:]}"


def monthly_sg(df: pd.DataFrame, cat: str) -> pd.Series:
    if df.empty:
        return pd.Series(dtype=float)
    d = df[df["Category"] == cat].copy()
    if d.empty:
        return pd.Series(dtype=float)
    d["Strokes_Gained"] = pd.to_numeric(d["Strokes_Gained"], errors="coerce")
    d["quando"] = pd.to_datetime(d["Date"], errors="coerce")
    d = d.dropna(subset=["quando", "Strokes_Gained"])
    if d.empty:
        return pd.Series(dtype=float)
    d["sess"] = d["quando"].dt.date
    by_sess = d.groupby("sess", dropna=False)["Strokes_Gained"].mean().reset_index()
    by_sess["mese"] = pd.to_datetime(by_sess["sess"]).dt.to_period("M")
    out = by_sess.groupby("mese")["Strokes_Gained"].mean().sort_index()
    if out.empty:
        return out
    full = pd.period_range(out.index.min(), out.index.max(), freq="M")
    return out.reindex(full)


def _fmt_num(v: Any, kind: str = "num1") -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)) or pd.isna(v):
        return "—"
    try:
        if kind == "sg":
            return f"{float(v):+.3f}"
        if kind == "signed":
            return f"{float(v):+.1f}"
        if kind == "pct":
            return f"{float(v):.1f}%"
        if kind == "int":
            return str(int(round(float(v))))
        if kind == "num2":
            return f"{float(v):.2f}"
        return f"{float(v):.1f}"
    except (TypeError, ValueError):
        return str(v)


def show_df(df: pd.DataFrame, fmt: dict[str, str] | None = None) -> None:
    if df is None or df.empty:
        st.info("Non c'è ancora nulla in questa tabella.")
        return
    styler = df.style
    if fmt:
        styler = styler.format(fmt, na_rep="—")
    st.dataframe(styler, use_container_width=True, hide_index=True)


# =============================================================================
# Wizard
# =============================================================================
def _save_and_reset(row: dict[str, Any], msg: str) -> None:
    save_shot(row)
    st.session_state["_flash"] = msg
    request_reset()
    st.rerun()


def _base_row(user: str, session_name: str, cat: str) -> dict[str, Any]:
    return {
        "User": user,
        "Date": datetime.date.today(),
        "SessionName": session_name,
        "Time": datetime.datetime.now().strftime("%H:%M"),
        "Category": cat,
        "Club": "",
        "Impact": "",
        "Curvature": "",
        "Trajectory": "",
        "Lie_Start": "",
        "Lie_End": "",
        "Direction_LR": "",
        "Proximity_Lateral_m": np.nan,
        "Proximity_Depth_m": np.nan,
        "Start_Dist_m": np.nan,
        "End_Dist_m": np.nan,
        "Hole_Dist_Start_m": np.nan,
        "Hole_Dist_End_m": np.nan,
        "Lie_Long": "",
        "Rating": np.nan,
        "Mental_Reaction": "",
        "Strokes_Gained": np.nan,
    }


def wizard_range(session_name: str, user: str) -> None:
    st.session_state.setdefault("wz_step", 0)
    step = int(st.session_state["wz_step"])
    shot: dict[str, Any] = st.session_state.setdefault("wz_payload", {})

    if step == 0:
        section_heading("Bastone", "Ordine di sacca: prima i legni, poi gli ibridi, i ferri e i wedge.")
        tap_grid(CLUBS_LONG, "cl", 3, shot, "Club", 1)
        wizard_nav(None, "cancel_r", step)
    elif step == 1:
        section_heading("Impatto", "Dove hai preso la faccia, a sensazione.")
        tap_grid(LONG_IMPACT, "im", 3, shot, "Impact", 2)
        wizard_nav(0, "cancel_r", step)
    elif step == 2:
        section_heading("Volo", "La forma della palla, non la direzione rispetto al bersaglio.")
        cols = st.columns(3)
        for i, opt in enumerate(LONG_CURVE):
            if cols[i % 3].button(opt, key=f"wz_cv{i}", use_container_width=True):
                shot["Curvature"] = opt
                shot["Trajectory"] = ""
                go_step(3)
        wizard_nav(1, "cancel_r", step)
    elif step == 3:
        section_heading("Linea", "Rispetto alla linea che avevi preso.")
        cols = st.columns(1)
        for i, opt in enumerate(LONG_DIR):
            if cols[0].button(opt, key=f"wz_dir{i}", use_container_width=True):
                shot["Direction_LR"] = opt
                if opt.startswith("Esattamente"):
                    shot["Proximity_Lateral_m"] = 0.0
                    go_step(5)
                go_step(4)
        wizard_nav(2, "cancel_r", step)
    elif step == 4:
        side = "destra" if str(shot.get("Direction_LR", "")).startswith("A destra") else "sinistra"
        section_heading("Errore laterale", f"Quanti metri a {side} della linea. Il numero è assoluto: il segno lo mette la suite.")
        got = meters_form("wz_rlat", 0.0, 100.0, 0.5, 3)
        if got is not None:
            shot["Proximity_Lateral_m"] = lat_sign(str(shot.get("Direction_LR", "")), got)
            go_step(5)
        if st.button("Annulla inserimento", key="cancel_r"):
            request_reset()
            st.rerun()
    elif step == 5:
        section_heading("Profondità", "Rispetto al bersaglio: in linea, corto o lungo.")
        for i, opt in enumerate(RANGE_DEPTH):
            if st.button(opt, key=f"wz_rds{i}", use_container_width=True):
                shot["_depth_sense"] = opt
                if opt.startswith("In linea"):
                    shot["Proximity_Depth_m"] = 0.0
                    go_step(7)
                go_step(6)
        back = 3 if str(shot.get("Direction_LR", "")).startswith("Esattamente") else 4
        wizard_nav(back, "cancel_r", step)
    elif step == 6:
        section_heading("Metri di profondità", "Quanti metri corto o lungo. Il segno lo mette la scelta di prima.")
        got = meters_form("wz_rdp", 0.0, 150.0, 0.5, 5)
        if got is not None:
            shot["Proximity_Depth_m"] = depth_sign(got, str(shot.get("_depth_sense", "")))
            go_step(7)
        if st.button("Annulla inserimento", key="cancel_r"):
            request_reset()
            st.rerun()
    elif step == 7:
        section_heading("Voto", "Da 1 a 5, sul colpo appena fatto. 1 scarso, 5 quello che volevi.")
        cols = st.columns(5)
        for v in range(1, 6):
            if cols[v - 1].button(str(v), key=f"wz_rrt{v}", use_container_width=True):
                shot["Rating"] = v
                go_step(8)
        back = 5 if str(shot.get("_depth_sense", "")).startswith("In linea") else 6
        wizard_nav(back, "cancel_r", step)
    elif step == 8:
        section_heading("Reazione", "Come sei rimasto nei secondi dopo il colpo.")
        tap_grid(MENTAL_OPTIONS, "rmn", 2, shot, "Mental_Reaction", 9)
        wizard_nav(7, "cancel_r", step)
    elif step == 9:
        section_heading("Partenza", "Tee o fairway. Cambia il conto dello strokes gained.")
        c1, c2 = st.columns(2)
        for i, opt in enumerate(["Tee", "Fairway"]):
            if (c1 if i == 0 else c2).button(opt, key=f"wz_rlie{i}", use_container_width=True):
                shot["Lie_Long"] = opt
                go_step(10)
        wizard_nav(8, "cancel_r", step)
    elif step == 10:
        section_heading("Distanza dalla buca prima del colpo", "Il numero vero, in metri. Dal tee o dal fairway fino alla buca.")
        got = meters_form("wz_rhss", 1.0, 500.0, 1.0, 9)
        if got is not None:
            if got <= 0:
                st.error("La partenza è almeno un metro.")
            else:
                shot["Hole_Dist_Start_m"] = got
                go_step(11)
        if st.button("Annulla inserimento", key="cancel_r"):
            request_reset()
            st.rerun()
    elif step == 11:
        section_heading("Distanza dalla buca dopo il colpo", "Metri rimasti alla buca. Zero se è entrata.")
        got = meters_form("wz_rhse", 0.0, 500.0, 1.0, 10)
        if got is not None:
            shot["Hole_Dist_End_m"] = got
            go_step(12)
        if st.button("Annulla inserimento", key="cancel_r"):
            request_reset()
            st.rerun()
    elif step == 12:
        section_heading("Lie di arrivo", "L'ultimo tocco salva il colpo.")
        cols = st.columns(3)
        for i, opt in enumerate(LIE_AFTER_RANGE):
            if cols[i % 3].button(opt, key=f"wz_rla{i}", use_container_width=True):
                hole_start = float(shot["Hole_Dist_Start_m"])
                hole_end = float(shot["Hole_Dist_End_m"])
                sg = compute_sg_long(hole_start, hole_end, shot.get("Lie_Long") == "Tee", opt)
                row = _base_row(user, session_name, "RANGE")
                row.update({
                    "Club": shot.get("Club", ""),
                    "Impact": shot.get("Impact", ""),
                    "Curvature": shot.get("Curvature", ""),
                    "Lie_Start": shot.get("Lie_Long", ""),
                    "Lie_End": opt,
                    "Direction_LR": shot.get("Direction_LR", ""),
                    "Proximity_Lateral_m": shot.get("Proximity_Lateral_m", np.nan),
                    "Proximity_Depth_m": shot.get("Proximity_Depth_m", np.nan),
                    "Start_Dist_m": hole_start,
                    "End_Dist_m": hole_end,
                    "Hole_Dist_Start_m": hole_start,
                    "Hole_Dist_End_m": hole_end,
                    "Lie_Long": shot.get("Lie_Long", ""),
                    "Rating": shot.get("Rating", np.nan),
                    "Mental_Reaction": shot.get("Mental_Reaction", ""),
                    "Strokes_Gained": sg,
                })
                _save_and_reset(row, "Colpo di gioco lungo salvato.")
        wizard_nav(11, "cancel_r", step)


def wizard_short(session_name: str, user: str) -> None:
    st.session_state.setdefault("wz_step", 0)
    step = int(st.session_state["wz_step"])
    shot: dict[str, Any] = st.session_state.setdefault("wz_payload", {})

    if step == 0:
        section_heading("Bastone", "Putt e ibrido insieme, poi i ferri, poi i wedge.")
        tap_grid(CLUBS_SHORT, "scl", 3, shot, "Club", 1)
        wizard_nav(None, "cancel_s", step)
    elif step == 1:
        section_heading("Distanza dalla buca", "Fino a 50 metri. Se è più lungo, registralo nel gioco lungo.")
        got = meters_form("wz_sds", 0.0, 50.0, 0.5, 0)
        if got is not None:
            if got <= 0:
                st.error("Scrivi la distanza di partenza, maggiore di zero.")
            elif got > 50:
                st.error("Oltre i 50 metri il colpo va nel gioco lungo.")
            else:
                shot["Start_Dist_m"] = got
                go_step(2)
        if st.button("Annulla inserimento", key="cancel_s"):
            request_reset()
            st.rerun()
    elif step == 2:
        section_heading("Lie di partenza", "Da dove è ferma la palla.")
        tap_grid(SHORT_LIE_START, "sls", 3, shot, "Lie_Start", 3)
        wizard_nav(1, "cancel_s", step)
    elif step == 3:
        start_m = float(shot.get("Start_Dist_m", 10))
        section_heading(
            "Distanza finale dalla buca",
            f"Non può superare la partenza ({start_m:g} m). Zero se è entrata.",
        )
        got = meters_form("wz_sde", 0.0, start_m, 0.1, 2)
        if got is not None:
            if got - start_m > 0.02:
                st.error("La palla non può finire più lontano di dov'è partita.")
            else:
                shot["End_Dist_m"] = got
                go_step(4)
        if st.button("Annulla inserimento", key="cancel_s"):
            request_reset()
            st.rerun()
    elif step == 4:
        section_heading("Lie di arrivo", "Dove si è fermata.")
        tap_grid(SHORT_LIE_END, "sle", 3, shot, "Lie_End", 5)
        wizard_nav(3, "cancel_s", step)
    elif step == 5:
        section_heading("Impatto", "Com'è il contatto.")
        cols = st.columns(3)
        for i, opt in enumerate(SHORT_IMPACT):
            if cols[i % 3].button(opt, key=f"wz_sim{i}", use_container_width=True):
                shot["Impact"] = opt
                shot["Curvature"] = ""
                go_step(6)
        wizard_nav(4, "cancel_s", step)
    elif step == 6:
        section_heading("Linea", "Rispetto alla buca.")
        for i, opt in enumerate(SHORT_DIR):
            if st.button(opt, key=f"wz_sdir{i}", use_container_width=True):
                shot["Direction_LR"] = opt
                if opt.startswith("Esattamente"):
                    shot["Proximity_Lateral_m"] = 0.0
                    go_step(8)
                go_step(7)
        wizard_nav(5, "cancel_s", step)
    elif step == 7:
        side = "destra" if str(shot.get("Direction_LR", "")).startswith("A destra") else "sinistra"
        section_heading("Errore laterale", f"Metri a {side} della buca.")
        got = meters_form("wz_slat", 0.0, 30.0, 0.1, 6)
        if got is not None:
            shot["Proximity_Lateral_m"] = lat_sign(str(shot.get("Direction_LR", "")), got)
            go_step(8)
        if st.button("Annulla inserimento", key="cancel_s"):
            request_reset()
            st.rerun()
    elif step == 8:
        section_heading("Profondità", "Corto, lungo o in linea con la buca.")
        for i, opt in enumerate(SHORT_DEPTH):
            if st.button(opt, key=f"wz_sdsn{i}", use_container_width=True):
                shot["_depth_sense"] = opt
                if opt == "In linea":
                    shot["Proximity_Depth_m"] = 0.0
                    go_step(10)
                go_step(9)
        back = 6 if str(shot.get("Direction_LR", "")).startswith("Esattamente") else 7
        wizard_nav(back, "cancel_s", step)
    elif step == 9:
        section_heading("Metri di profondità", "Quanti metri corto o lungo rispetto alla buca.")
        got = meters_form("wz_sdp", 0.0, 30.0, 0.1, 8)
        if got is not None:
            sense = {"In linea": "In linea", "Corto": "Corto", "Lungo": "Lungo"}.get(
                str(shot.get("_depth_sense", "In linea")), "In linea"
            )
            shot["Proximity_Depth_m"] = depth_sign(got, sense)
            go_step(10)
        if st.button("Annulla inserimento", key="cancel_s"):
            request_reset()
            st.rerun()
    elif step == 10:
        section_heading("Voto", "Da 1 a 5.")
        cols = st.columns(5)
        for v in range(1, 6):
            if cols[v - 1].button(str(v), key=f"wz_sv{v}", use_container_width=True):
                shot["Rating"] = v
                go_step(11)
        back = 8 if str(shot.get("_depth_sense", "")) == "In linea" else 9
        wizard_nav(back, "cancel_s", step)
    elif step == 11:
        section_heading("Reazione", "L'ultimo tocco salva il colpo.")
        cols = st.columns(2)
        for i, opt in enumerate(MENTAL_OPTIONS):
            if cols[i % 2].button(opt, key=f"wz_smn{i}", use_container_width=True):
                start_m = float(shot["Start_Dist_m"])
                end_m = float(shot["End_Dist_m"])
                sg = compute_sg_short(start_m, end_m, str(shot["Lie_Start"]), str(shot["Lie_End"]))
                row = _base_row(user, session_name, "SHORT")
                row.update({
                    "Club": shot.get("Club", ""),
                    "Impact": shot.get("Impact", ""),
                    "Lie_Start": shot.get("Lie_Start", ""),
                    "Lie_End": shot.get("Lie_End", ""),
                    "Direction_LR": shot.get("Direction_LR", ""),
                    "Proximity_Lateral_m": shot.get("Proximity_Lateral_m", np.nan),
                    "Proximity_Depth_m": shot.get("Proximity_Depth_m", np.nan),
                    "Start_Dist_m": start_m,
                    "End_Dist_m": end_m,
                    "Hole_Dist_Start_m": start_m,
                    "Hole_Dist_End_m": end_m,
                    "Rating": shot.get("Rating", np.nan),
                    "Mental_Reaction": opt,
                    "Strokes_Gained": sg,
                })
                _save_and_reset(row, "Colpo di gioco corto salvato.")
        wizard_nav(10, "cancel_s", step)


def wizard_putt(session_name: str, user: str) -> None:
    st.session_state.setdefault("wz_step", 0)
    step = int(st.session_state["wz_step"])
    shot: dict[str, Any] = st.session_state.setdefault("wz_payload", {})

    if step == 0:
        section_heading("Distanza del putt", "Scrivi i metri veri, anche sotto il metro e anche oltre i 25.")
        got = meters_form("wz_ps", 0.0, 40.0, 0.1, 0)
        if got is not None:
            if got <= 0:
                st.error("Scrivi la distanza di partenza, maggiore di zero.")
            else:
                shot["Start_Dist_m"] = got
                go_step(1)
        if st.button("Annulla inserimento", key="cancel_p_0"):
            request_reset()
            st.rerun()
    elif step == 1:
        section_heading("Risultato", "In buca, corto o lungo. Serve per le percentuali, non solo per il ricordo.")
        cols = st.columns(3)
        for i, opt in enumerate(PUTT_RESULT):
            if cols[i].button(opt, key=f"wz_pres{i}", use_container_width=True):
                shot["_putt_result"] = opt
                if opt == "In buca":
                    shot["End_Dist_m"] = 0.0
                    shot["Proximity_Depth_m"] = 0.0
                    shot["Direction_LR"] = ""
                    go_step(3)
                go_step(2)
        wizard_nav(0, "cancel_p", step)
    elif step == 2:
        start_m = float(shot.get("Start_Dist_m", 3))
        section_heading(
            "Distanza rimasta",
            f"Quanto è rimasta fuori. Non oltre la partenza ({start_m:g} m): un putt non allunga il viaggio.",
        )
        got = meters_form("wz_pe", 0.0, start_m, 0.1, 1)
        if got is not None:
            if got <= 0:
                st.error("Se è entrata, torna indietro e scegli In buca.")
            elif got - start_m > 0.02:
                st.error("La distanza finale non può superare quella di partenza.")
            else:
                shot["End_Dist_m"] = got
                sign = -1.0 if shot.get("_putt_result") == "Corto" else 1.0
                shot["Proximity_Depth_m"] = sign * got
                shot["Direction_LR"] = str(shot.get("_putt_result", ""))
                go_step(3)
        if st.button("Annulla inserimento", key="cancel_p_2"):
            request_reset()
            st.rerun()
    elif step == 3:
        section_heading("Impatto", "Dove hai preso la faccia del putter.")
        tap_grid(PUTT_IMPACT, "pi", 2, shot, "Impact", 4)
        back = 1 if shot.get("_putt_result") == "In buca" else 2
        wizard_nav(back, "cancel_p", step)
    elif step == 4:
        section_heading("Partenza della palla", "Dritta, pull o push. Un putt non ha draw.")
        cols = st.columns(3)
        for i, opt in enumerate(PUTT_TRAJ):
            if cols[i].button(opt, key=f"wz_pt{i}", use_container_width=True):
                shot["Trajectory"] = opt
                shot["Curvature"] = ""
                go_step(5)
        wizard_nav(3, "cancel_p", step)
    elif step == 5:
        section_heading("Voto", "Da 1 a 5.")
        cols = st.columns(5)
        for v in range(1, 6):
            if cols[v - 1].button(str(v), key=f"wz_pv{v}", use_container_width=True):
                shot["Rating"] = v
                go_step(6)
        wizard_nav(4, "cancel_p", step)
    elif step == 6:
        section_heading("Reazione", "L'ultimo tocco salva il putt.")
        cols = st.columns(2)
        for i, opt in enumerate(MENTAL_OPTIONS):
            if cols[i % 2].button(opt, key=f"wz_pmn{i}", use_container_width=True):
                start_m = float(shot["Start_Dist_m"])
                end_m = float(shot["End_Dist_m"])
                sg = compute_sg_putt(start_m, end_m)
                row = _base_row(user, session_name, "PUTT")
                row.update({
                    "Club": "Putter",
                    "Impact": shot.get("Impact", ""),
                    "Trajectory": shot.get("Trajectory", ""),
                    "Lie_Start": "Green",
                    "Lie_End": "Green",
                    "Direction_LR": shot.get("Direction_LR", ""),
                    "Proximity_Depth_m": shot.get("Proximity_Depth_m", np.nan),
                    "Start_Dist_m": start_m,
                    "End_Dist_m": end_m,
                    "Hole_Dist_Start_m": start_m,
                    "Hole_Dist_End_m": end_m,
                    "Rating": shot.get("Rating", np.nan),
                    "Mental_Reaction": opt,
                    "Strokes_Gained": sg,
                })
                _save_and_reset(row, "Putt salvato.")
        wizard_nav(5, "cancel_p", step)


# =============================================================================
# Review
# =============================================================================
def review_averages_block(df_f: pd.DataFrame) -> None:
    section_heading(
        "Medie della seduta",
        "Una riga per settore. I colpi per sessione dividono il totale per i giorni in cui quel settore è stato allenato. "
        + HELP_SG,
    )
    avg = category_avg_frame(df_f)
    show_df(avg[["Categoria", "Colpi totali", "Colpi/sessione", "Media voto", "Media SG"]] if not avg.empty else avg, {
        "Colpi/sessione": "{:.2f}",
        "Media voto": "{:.2f}",
        "Media SG": "{:+.3f}",
    })
    section_heading(
        "Cosa si ripete",
        "Il valore più frequente, non una media. Nel gioco corto e nel putting la curvatura non c'è: un putt è dritto, push o pull, e quella voce sta nella sua sezione.",
    )
    cols = ["Categoria", "Impatto + frequente", "Reazione mentale + frequente", "Curvatura + frequente"]
    show_df(avg[cols] if not avg.empty else avg)


def review_long_short_block(dsec: pd.DataFrame, sector: str) -> None:
    is_short = sector == "SHORT"
    title = "Gioco lungo" if sector == "RANGE" else "Gioco corto"
    st.markdown(f"<div class='zrs-center-title'>{title}</div>", unsafe_allow_html=True)
    step = 5 if is_short else 10

    if is_short:
        section_heading(
            "Medie per bastone",
            "La prossimità è la distanza finale dalla buca, quella scritta in inserimento, messa in media. "
            "I colpi per sessione usano i giorni in cui c'è stato gioco corto, anche se quel bastone non è uscito tutti i giorni.",
        )
    else:
        section_heading(
            "Medie per bastone",
            "Distanza: metri alla buca prima del colpo. "
            "Profondità: lunga se il numero è positivo, corta se è negativo. "
            "Laterale: destra se positivo, sinistra se negativo. "
            + HELP_SG,
        )
    means = club_means_frame(dsec, sector)
    mean_fmt = {
        "Colpi/sessione": "{:.2f}",
        "Media voto": "{:.2f}",
        "Media SG": "{:+.3f}",
        "Media distanza (m)": "{:.1f}",
        "Media profondità (m)": "{:+.1f}",
        "Media laterale (m)": "{:+.1f}",
        "Prossimità media alla buca (m)": "{:.1f}",
    }
    show_df(means, mean_fmt)

    if is_short:
        section_heading(
            "Frequenze per bastone",
            "Quello che capita più spesso: reazione, contatto, lie di partenza e lie di arrivo.",
        )
    else:
        section_heading(
            "Frequenze per bastone",
            "Il valore che si ripete di più. Distanza minima e massima sono i metri alla buca prima del colpo, il più corto e il più lungo giocati con quel bastone.",
        )
    show_df(club_freq_frame(dsec, sector), {"Colpi/sessione": "{:.2f}", "Distanza min (m)": "{:.0f}", "Distanza max (m)": "{:.0f}"})

    section_heading(
        f"Medie per distanza ({step} m)",
        "Fasce sulla distanza di partenza. "
        + (
            "Stesse voci del bastone: volume, voto, strokes gained e prossimità alla buca."
            if is_short
            else "Errore laterale e errore frontale sono medie con segno: destra e lungo positivi, sinistra e corto negativi."
        ),
    )
    show_df(distance_avg_frame(dsec, step, sector), {
        "Colpi/sessione": "{:.2f}",
        "Media voto": "{:.2f}",
        "Media SG": "{:+.3f}",
        "Prossimità media alla buca (m)": "{:.1f}",
        "Errore laterale (m)": "{:+.1f}",
        "Errore frontale (m)": "{:+.1f}",
    })
    section_heading(
        f"Frequenze per distanza ({step} m)",
        "Il vizio tipico della fascia."
        + (" In più, il bastone che esce più spesso." if is_short else " Contatto, volo, reazione e lie di arrivo."),
    )
    show_df(distance_freq_frame(dsec, step, sector), {"Colpi/sessione": "{:.2f}"})

    st.markdown("#### Grafici")
    plot_pie_series(
        dsec.groupby(dsec["Club"].astype(str)).size().reindex(ordered_clubs(list(dsec["Club"].astype(str).unique()), sector)).dropna(),
        "Quanti colpi per bastone",
        "La fetta è la quota di colpi di quel bastone sul totale del periodo.",
    )
    plot_pie(dsec, "Impact", "Dove prende la faccia", "Ripartizione del contatto dichiarato.")
    if not is_short:
        plot_pie(dsec, "Curvature", "Che volo esce", "Dritta, fade, draw, slice, hook, push o pull.")
    plot_pie(dsec, "Mental_Reaction", "Come resta dopo il colpo", "Il clima della seduta, non la qualità della palla.")
    plot_pie(dsec, "Lie_End", "Dove finisce la palla", "Il lie di arrivo che si ripete.")
    plot_pie(dsec, "Rating", "Come giudica il colpo", "Voto da 1 a 5.")
    dist = distance_avg_frame(dsec, step, sector)
    if not dist.empty:
        plot_pie_series(
            dist.set_index("Fascia")["Colpi"],
            "Quanti colpi per fascia",
            f"Volume per intervallo di {step} metri sulla distanza di partenza.",
        )
    if is_short:
        section_heading("Vista dall'alto", "Un solo grafico. Il colore è la fascia di partenza, a blocchi di 5 metri.")
        plot_dispersion_short(dsec)
    else:
        section_heading("Dispersione", "Un solo grafico. Il colore è il bastone.")
        plot_dispersion_range(dsec)


def review_putting_block(dsec: pd.DataFrame) -> None:
    st.markdown("<div class='zrs-center-title'>Putting</div>", unsafe_allow_html=True)
    section_heading(
        "Medie per distanza",
        "Fino a 10 metri la fascia è di 1 metro (l'ultima è 10–11). "
        "Dagli 11 ai 24 metri la fascia è di 2 metri. Da 25 metri in poi è tutto insieme. "
        "La percentuale realizzati conta i putt finiti in buca su tutti i putt della fascia. "
        "La media finale include gli zero: lo zero è il putt imbucato.",
    )
    show_df(putting_dist_means_frame(dsec), {
        "Colpi/sessione": "{:.2f}",
        "Media voto": "{:.2f}",
        "Media SG": "{:+.3f}",
        "Media finale (m)": "{:.2f}",
        "% realizzati": "{:.1f}%",
    })
    section_heading(
        "Frequenze per distanza",
        "Contatto, partenza della palla e reazione. Un putt non ha una curvatura.",
    )
    show_df(putting_dist_freq_frame(dsec), {"Colpi/sessione": "{:.2f}"})
    st.markdown("#### Grafici")
    plot_pie(dsec, "Impact", "Dove prende la faccia del putter", "Centro, punta, tacco o flappa.")
    plot_pie(dsec, "Trajectory", "Come parte la palla", "Dritta, pull o push.")
    plot_pie(dsec, "Mental_Reaction", "Come resta dopo il putt", "La reazione subito dopo.")
    plot_pie(dsec, "Rating", "Come giudica il putt", "Voto da 1 a 5.")
    pm = putting_dist_means_frame(dsec)
    if not pm.empty:
        plot_pie_series(pm.set_index("Fascia")["Colpi"], "Quanti putt per fascia", "Il volume, fascia per fascia.")
    section_heading(
        "Realizzazione",
        "Le fasce qui sono più larghe, per leggere la percentuale con abbastanza putt. "
        "Corti e lunghi si contano solo sui putt non imbucati, e solo se in inserimento è stato detto corto o lungo. "
        "Se manca quell'appunto, la casella resta vuota.",
    )
    show_df(putting_make_session_frame(dsec), {
        "Putt medi / sessione": "{:.2f}",
        "Realizzati medi / sessione": "{:.2f}",
        "% fatti": "{:.1f}%",
        "% corti": "{:.1f}%",
        "% lunghi": "{:.1f}%",
    })


def review_panel(user: str, session_name: str) -> None:
    df_all = load_data()
    df_u = df_all[df_all["User"] == user]
    screen_header(
        "**Analisi**\n\n"
        "Scegli il periodo e il settore. Le tabelle sono medie e abitudini, non il singolo colpo con l'ora.\n\n"
        "Una sessione è un giorno di pratica. I punti di domanda accanto ai titoli dicono come si legge quel blocco.\n\n"
        "In fondo c'è l'andamento mese per mese: ogni punto è la media delle sedute di quel mese."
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
    dsec = df_f[df_f["Category"] == sector] if not df_f.empty else df_f
    st.caption(
        f"Atleta **{user}** · {period} · {CATEGORIES[sector]} · **{0 if dsec.empty else len(dsec)}** colpi."
    )
    if df_f.empty:
        st.info("In questo periodo non c'è ancora nessun colpo.")
        brand_footer()
        return
    review_averages_block(df_f)
    section_heading(
        "Andamento nel tempo",
        "Ogni punto è lo strokes gained medio delle sedute di quel mese, in quel settore. "
        "Una seduta pesa uno, anche se le palle erano tante. "
        "Sopra zero il mese è andato meglio del modello, sotto zero peggio. Si legge da sinistra a destra.",
    )
    plot_sg_trend(df_f, sector)
    if dsec.empty:
        st.info("In questo settore, nel periodo scelto, non risulta nessun colpo.")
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
_PDF_TTF = False
_FONT_CACHE: tuple[str, str] | None = None


def _pdf_safe(text: str) -> str:
    """Se manca il font incorporato, toglie solo i segni che Helvetica non disegna. Le accentate restano."""
    if _PDF_TTF:
        return str(text)
    cleaned = (
        str(text)
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2212", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u00a0", " ")
    )
    return cleaned.encode("latin-1", "replace").decode("latin-1")


def _pdf_cell(text: Any, style) -> Any:
    from reportlab.platypus import Paragraph

    t = "" if text is None or (isinstance(text, float) and pd.isna(text)) else str(text)
    try:
        if t != "" and pd.isna(text):
            t = ""
    except (TypeError, ValueError):
        pass
    t = _pdf_safe(t)
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(t, style)


def _register_pdf_fonts() -> tuple[str, str]:
    """DejaVu se lo trova (cartella fonts, matplotlib o il sistema). Altrimenti Helvetica, senza bloccare il PDF."""
    global _PDF_TTF, _FONT_CACHE
    if _FONT_CACHE is not None:
        return _FONT_CACHE
    from pathlib import Path

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    try:
        names = set(pdfmetrics.getRegisteredFontNames())
    except Exception:
        names = set()
    if "DejaVu" in names and "DejaVu-Bold" in names:
        _PDF_TTF = True
        _FONT_CACHE = ("DejaVu", "DejaVu-Bold")
        return _FONT_CACHE

    bases: list[Path] = []
    try:
        here = Path(__file__).resolve().parent
        bases.extend([here / "fonts", here])
    except NameError:
        pass
    bases.extend([Path.cwd() / "fonts", Path.cwd()])
    try:
        from matplotlib import get_data_path

        bases.append(Path(get_data_path()) / "fonts" / "ttf")
    except Exception:
        pass
    bases.extend(
        [
            Path("/usr/share/fonts/truetype/dejavu"),
            Path("/usr/share/fonts/dejavu"),
            Path("/usr/share/fonts/TTF"),
        ]
    )
    for base in bases:
        regular = base / "DejaVuSans.ttf"
        bold = base / "DejaVuSans-Bold.ttf"
        if not (regular.is_file() and bold.is_file()):
            continue
        try:
            pdfmetrics.registerFont(TTFont("DejaVu", str(regular)))
            pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(bold)))
            _PDF_TTF = True
            _FONT_CACHE = ("DejaVu", "DejaVu-Bold")
            return _FONT_CACHE
        except Exception:
            continue
    _PDF_TTF = False
    _FONT_CACHE = ("Helvetica", "Helvetica-Bold")
    return _FONT_CACHE


def build_review_pdf(df_f: pd.DataFrame, user: str, period: str) -> bytes:
    import matplotlib

    try:
        matplotlib.use("Agg", force=True)
    except Exception:
        pass
    import matplotlib.pyplot as plt
    from reportlab.lib import colors as rl_colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.pdfbase.pdfmetrics import stringWidth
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

    font, font_b = _register_pdf_fonts()
    buf = io.BytesIO()
    page_w, page_h = A4
    generated = datetime.date.today().strftime("%d/%m/%Y")
    ink = rl_colors.HexColor("#222222")
    note_ink = rl_colors.HexColor("#2A2A2A")

    def draw_chrome(canvas, doc) -> None:
        canvas.saveState()
        try:
            canvas.drawImage(
                "logo.png",
                1.5 * cm,
                page_h - 2.7 * cm,
                width=3.7 * cm,
                height=2.15 * cm,
                preserveAspectRatio=True,
                mask="auto",
            )
        except Exception:
            canvas.setFillColor(rl_colors.HexColor(BLACK))
            canvas.setFont(font_b, 9)
            canvas.drawString(1.5 * cm, page_h - 1.6 * cm, "ZRS")
        right_cx = (1.5 * cm + 3.7 * cm + 0.35 * cm + (page_w - 1.5 * cm)) / 2.0
        canvas.setFillColor(rl_colors.HexColor(BLACK))
        canvas.setFont(font_b, 13)
        canvas.drawCentredString(right_cx, page_h - 1.35 * cm, "Zanardelli Range Suite")
        canvas.setFillColor(ink)
        canvas.setFont(font, 8)
        canvas.drawCentredString(
            right_cx,
            page_h - 1.85 * cm,
            f"Atleta {user}   ·   {period}   ·   {len(df_f)} colpi   ·   {generated}",
        )
        canvas.setStrokeColor(rl_colors.HexColor(ORANGE))
        canvas.setLineWidth(1.2)
        canvas.line(1.5 * cm, page_h - 2.95 * cm, page_w - 1.5 * cm, page_h - 2.95 * cm)
        canvas.line(1.5 * cm, 1.45 * cm, page_w - 1.5 * cm, 1.45 * cm)
        footer = copyright_plain()
        size = 8.0
        while size > 5.5 and stringWidth(footer, font, size) > page_w - 2.2 * cm:
            size -= 0.2
        canvas.setFillColor(rl_colors.black)
        canvas.setFont(font, size)
        canvas.drawCentredString(page_w / 2.0, 0.95 * cm, footer)
        canvas.setFont(font, 8)
        canvas.drawCentredString(page_w / 2.0, 0.52 * cm, f"{doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=3.25 * cm,
        bottomMargin=1.85 * cm,
        title=f"{APP_NAME} — {user}",
        author="Zanardelli Range Suite",
    )
    styles = getSampleStyleSheet()
    h_center = ParagraphStyle(
        "ZrsHC", parent=styles["Heading1"], fontName=font_b, fontSize=16,
        alignment=TA_CENTER, textColor=rl_colors.HexColor(BLACK),
        spaceBefore=2, spaceAfter=6, leading=19,
    )
    h3 = ParagraphStyle(
        "ZrsH3", parent=styles["Heading3"], fontName=font_b, fontSize=12,
        alignment=TA_CENTER, textColor=rl_colors.HexColor(BLACK),
        spaceBefore=8, spaceAfter=3, leading=15,
    )
    note = ParagraphStyle(
        "ZrsNote", parent=styles["Normal"], fontName=font, fontSize=8,
        alignment=TA_CENTER, textColor=note_ink, leading=10.5, spaceAfter=1,
    )
    cell_s = ParagraphStyle(
        "ZrsCell", parent=styles["Normal"], fontName=font, fontSize=7,
        alignment=TA_CENTER, textColor=rl_colors.HexColor(TEXT), leading=9,
    )
    head_s = ParagraphStyle(
        "ZrsHead", parent=styles["Normal"], fontName=font_b, fontSize=6.7,
        alignment=TA_CENTER, textColor=rl_colors.white, leading=8.4,
    )
    story: list[Any] = []

    def fig_image(fig: Any, width_cm: float, max_height_cm: float | None = None):
        img_buf = io.BytesIO()
        fig.savefig(img_buf, format="png", dpi=140, bbox_inches="tight", facecolor=WHITE)
        plt.close(fig)
        raw = img_buf.getvalue()
        try:
            w_px, h_px = struct.unpack(">II", raw[16:24])
        except Exception:
            w_px, h_px = 1, 1
        if w_px <= 0 or h_px <= 0:
            w_px, h_px = 1, 1
        height_cm = width_cm * (h_px / w_px)
        # Stesso grafico, solo rimpicciolito se non entra nel foglio. Altrimenti reportlab interrompe tutto il PDF.
        if max_height_cm is not None and height_cm > max_height_cm:
            scale = max_height_cm / height_cm
            width_cm *= scale
            height_cm = max_height_cm
        img_buf.seek(0)
        img = RLImage(img_buf, width=width_cm * cm, height=height_cm * cm)
        img.hAlign = "CENTER"
        return img, height_cm

    def add_bullets(items: list[str]) -> None:
        for it in items:
            story.append(Paragraph(_pdf_safe("·  " + it), note))
        story.append(Spacer(1, 0.12 * cm))

    def add_table(headers: list[str], rows: list[list[Any]]) -> None:
        if not rows:
            story.append(Paragraph("Nessun dato in questa tabella.", note))
            return
        data = [[_pdf_cell(h, head_s) for h in headers]]
        for r in rows:
            data.append([_pdf_cell(c, cell_s) for c in r])
        usable = 18.0 * cm
        n = len(headers)
        tbl = Table(data, colWidths=[usable / n] * n, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor(ORANGE)),
            ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
            ("FONTNAME", (0, 0), (-1, 0), font_b),
            ("FONTNAME", (0, 1), (-1, -1), font),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.3, rl_colors.HexColor("#D0D0D0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F7F7F7")]),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 0.18 * cm))

    def pie_figure(series: pd.Series, title: str):
        fig, ax = plt.subplots(figsize=(4.6, 4.8))
        fig.patch.set_facecolor(WHITE)
        ax.set_facecolor(WHITE)
        labels = [str(x) for x in series.index]
        cols = colors_for(labels)
        wedges, _, autotexts = ax.pie(
            series.values,
            labels=None,
            autopct="%1.0f%%",
            colors=cols,
            startangle=90,
            pctdistance=0.68,
            wedgeprops=dict(width=0.62),
        )
        for t in autotexts:
            t.set_fontsize(8)
            t.set_color("white")
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=11, color=BLACK, pad=8)
        ax.legend(
            wedges, labels, loc="lower center", bbox_to_anchor=(0.5, -0.18),
            ncol=2, fontsize=7, frameon=False,
        )
        fig.tight_layout()
        return fig

    def add_pie_pages(entries: list[tuple[pd.Series, str, str]]) -> None:
        ready = [(s, t, c) for s, t, c in entries if s is not None and not s.empty]
        if not ready:
            return
        story.append(PageBreak())
        i = 0
        while i < len(ready):
            chunk = ready[i:i + 4]
            cells = []
            heights = []
            for series, title, caption in chunk:
                img, h_cm = fig_image(pie_figure(series, title), 8.0, max_height_cm=10.0)
                block = [Paragraph(_pdf_safe(title), h3), Paragraph(_pdf_safe(caption), note), img]
                cells.append(block)
                heights.append(h_cm + 2.2)
            while len(cells) % 2 == 1:
                cells.append("")
            row_h = []
            for r in range(0, len(cells), 2):
                h1 = heights[r] if r < len(heights) else 0
                h2 = heights[r + 1] if r + 1 < len(heights) else 0
                row_h.append(max(h1, h2))
            rows = [cells[r:r + 2] for r in range(0, len(cells), 2)]
            split_rows = sum(row_h) > 22.8 and len(rows) == 2
            if split_rows:
                rows = [rows[0]]
                leftover = chunk[2:]
                ready = ready[:i] + chunk[:2] + leftover + ready[i + 4:]
            tbl = Table(rows, colWidths=[9.0 * cm, 9.0 * cm])
            tbl.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(tbl)
            i += 2 if split_rows else 4
            if i < len(ready):
                story.append(PageBreak())

    def add_range_scatter(dsec: pd.DataFrame) -> None:
        story.append(PageBreak())
        story.append(Paragraph("Dispersione del gioco lungo", h_center))
        add_bullets([
            "Ogni punto è dove è finita la palla.",
            "In orizzontale l'errore laterale, in metri. Lo zero è a metà: −100 m è a sinistra del bersaglio, +100 m a destra. La riga tratteggiata è la linea.",
            "In verticale i metri rimasti alla buca. Lo zero è la buca. La scala arriva a 300 m e la freccia a 350 m.",
            "Il colore è il bastone. Il lie di arrivo non cambia colore.",
        ])
        d = dsec.copy()
        d["x"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
        d["y"] = pd.to_numeric(d["Hole_Dist_End_m"], errors="coerce")
        d = d.dropna(subset=["x", "y"])
        if d.empty:
            story.append(Paragraph("Non ci sono colpi con laterale e distanza finale.", note))
            return
        clubs = ordered_clubs(list(d["Club"].astype(str).unique()), "RANGE")
        palette = colors_for(clubs)
        fig, ax = plt.subplots(figsize=(7.6, 8.4))
        fig.patch.set_facecolor(WHITE)
        ax.set_facecolor(WHITE)
        for i, club in enumerate(clubs):
            sub = d[d["Club"].astype(str) == club]
            ax.scatter(sub["x"], sub["y"], s=28, alpha=0.9, color=palette[i], label=str(club), linewidths=0)
        ax.axvline(0, color="#444444", ls="--", lw=1.1)
        ax.set_xlim(-100, 100)
        ax.set_ylim(0, 350)
        ax.set_xticks(np.arange(-100, 101, 20))
        ax.set_yticks(np.arange(0, 351, 50))
        ax.annotate("", xy=(-100, 350), xytext=(-100, 300), arrowprops=dict(arrowstyle="-|>", color="black", lw=1.0))
        ax.set_xlabel("Errore laterale (m)    − sinistra    + destra")
        ax.set_ylabel("Distanza rimasta alla buca (m)")
        ax.set_title("Posizione finale per bastone", fontsize=12, color=BLACK)
        ax.grid(color="#E6E6E6", lw=0.6)
        ax.legend(title="Bastone", fontsize=7, frameon=True, loc="best")
        img, _ = fig_image(fig, 16.6, max_height_cm=19.0)
        story.append(img)

    def add_short_scatter(dsec: pd.DataFrame) -> None:
        story.append(PageBreak())
        story.append(Paragraph("Dispersione del gioco corto", h_center))
        add_bullets([
            "La buca è il punto zero.",
            "A destra del grafico la palla è a destra della buca. In alto è lunga, in basso è corta.",
            "Il colore è la fascia di partenza, a blocchi di 5 metri. Non è il bastone.",
            "Il verde passa dai tre arrivi su green più lontani dalla buca e non ingloba i colpi finiti su un altro lie.",
        ])
        d = dsec.copy()
        d["x"] = pd.to_numeric(d["Proximity_Lateral_m"], errors="coerce")
        d["y"] = pd.to_numeric(d["Proximity_Depth_m"], errors="coerce")
        d["partenza"] = pd.to_numeric(d["Start_Dist_m"], errors="coerce")
        d = d.dropna(subset=["x", "y"])
        if d.empty:
            story.append(Paragraph("Mancano laterale e profondità.", note))
            return
        bands = d["partenza"].apply(lambda v: fascia_step(v, 5) if pd.notna(v) else ("n.d.", 999))
        d["Fascia"] = [b[0] for b in bands]
        d["ord"] = [b[1] for b in bands]
        labels = [x for x in d.sort_values("ord")["Fascia"].drop_duplicates().tolist()]
        palette = colors_for(labels)
        lie = d["Lie_End"].astype(str).str.strip().str.lower()
        green = d.loc[lie.eq("green"), ["x", "y"]].to_numpy(dtype=float)
        other = d.loc[~lie.eq("green"), ["x", "y"]].to_numpy(dtype=float)
        curve = green_outline(green, other)
        fig, ax = plt.subplots(figsize=(7.5, 7.8))
        fig.patch.set_facecolor(WHITE)
        ax.set_facecolor(WHITE)
        if curve is not None:
            ax.fill(curve[:, 0], curve[:, 1], facecolor="#D7E8D4", edgecolor="#2F6B32", lw=1.3, zorder=1, label="Green")
        ax.plot(0, 0, "o", color="#111111", ms=5, zorder=4, label="Buca")
        for i, lab in enumerate(labels):
            sub = d[d["Fascia"] == lab]
            ax.scatter(sub["x"], sub["y"], s=26, color=palette[i], zorder=3, label=str(lab))
        ax.set_aspect("equal")
        ax.axhline(0, color="#BBBBBB", lw=0.6)
        ax.axvline(0, color="#BBBBBB", lw=0.6)
        ax.set_xlabel("Errore laterale (m)    − sinistra    + destra")
        ax.set_ylabel("Errore di profondità (m)    − corto    + lungo")
        ax.grid(color="#E6E6E6", lw=0.6)
        ax.legend(fontsize=7, frameon=True, loc="best", title="Fascia di partenza")
        img, _ = fig_image(fig, 16.2, max_height_cm=18.5)
        story.append(img)

    def add_sg_page() -> None:
        story.append(PageBreak())
        story.append(Paragraph("Andamento dello strokes gained", h_center))
        add_bullets([
            "Un grafico per settore. Sull'asse orizzontale i mesi, da quando ci sono colpi.",
            "Ogni punto è la media delle sedute di quel mese: prima la media della seduta, poi la media del mese. Una seduta pesa uno.",
            "Sopra zero il mese ha reso meglio del modello della suite. Sotto zero, peggio. La riga tratteggiata è lo zero.",
        ])
        for cat, color in (("RANGE", "#C47A2C"), ("SHORT", "#2F6F4E"), ("PUTT", "#1F4E79")):
            series = monthly_sg(df_f, cat)
            story.append(Paragraph(CATEGORIES[cat], h3))
            if series.dropna().empty:
                story.append(Paragraph("Nessun colpo in questo settore nel periodo.", note))
                continue
            fig, ax = plt.subplots(figsize=(8.4, 2.45))
            fig.patch.set_facecolor(WHITE)
            ax.set_facecolor(WHITE)
            labels = [month_label(p) for p in series.index]
            ax.axhline(0, color="#666666", ls="--", lw=0.9)
            ax.plot(labels, series.values, color=color, marker="o", lw=1.6, ms=4.5)
            ax.set_ylabel("SG")
            ax.grid(color="#E6E6E6", lw=0.5)
            if len(labels) > 8:
                ax.tick_params(axis="x", labelrotation=55, labelsize=7)
            else:
                ax.tick_params(axis="x", labelsize=8)
            fig.tight_layout()
            img, _ = fig_image(fig, 16.8, max_height_cm=6.0)
            story.append(img)
            story.append(Spacer(1, 0.15 * cm))

    # --- prima pagina
    story.append(Paragraph("Medie della seduta", h_center))
    add_bullets([
        "Una riga per settore, sul periodo scelto.",
        "I colpi per sessione dividono il totale per i giorni in cui quel settore è stato allenato.",
        "Il voto è la media da 1 a 5.",
        "Lo strokes gained è il modello della suite: sopra zero meglio dell'atteso, sotto zero peggio. Si confronta solo con se stesso.",
    ])
    avg = category_avg_frame(df_f)
    story.append(Paragraph("Medie", h3))
    if avg.empty:
        story.append(Paragraph("Nessun colpo nel periodo.", note))
    else:
        add_table(
            ["Categoria", "Colpi totali", "Colpi/sessione", "Media voto", "Media SG"],
            [[
                r["Categoria"], int(r["Colpi totali"]), _fmt_num(r["Colpi/sessione"], "num2"),
                _fmt_num(r["Media voto"], "num2"), _fmt_num(r["Media SG"], "sg"),
            ] for _, r in avg.iterrows()],
        )
        story.append(Paragraph("Valori più frequenti", h3))
        add_bullets([
            "Non è una media: è la voce che si ripete di più.",
            "La curvatura c'è solo nel gioco lungo. Nel gioco corto e nel putting la casella è vuota di proposito.",
        ])
        add_table(
            ["Categoria", "Impatto + frequente", "Reazione mentale + frequente", "Curvatura + frequente"],
            [[r["Categoria"], r["Impatto + frequente"], r["Reazione mentale + frequente"], r["Curvatura + frequente"]] for _, r in avg.iterrows()],
        )

    def sector_block(cat: str, title: str, step: int) -> None:
        dsec = df_f[df_f["Category"] == cat]
        story.append(PageBreak())
        story.append(Paragraph(title, h_center))
        if cat == "RANGE":
            add_bullets([
                "Profondità positiva: lungo. Negativa: corto.",
                "Laterale positivo: destra. Negativo: sinistra.",
                "I colpi per sessione usano i giorni del periodo in cui c'è stato gioco lungo.",
            ])
        else:
            add_bullets([
                "La prossimità è la distanza finale dalla buca scritta in inserimento, poi messa in media.",
                "I colpi per sessione usano i giorni del periodo in cui c'è stato gioco corto.",
            ])
        if dsec.empty:
            story.append(Paragraph("Nessun colpo in questo settore.", note))
            return
        story.append(Paragraph("Medie per bastone", h3))
        means = club_means_frame(dsec, cat)
        if cat == "SHORT":
            add_table(
                ["Bastone", "Colpi", "Colpi/sessione", "Media voto", "Media SG", "Prossimità media alla buca (m)"],
                [[
                    r["Bastone"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                    _fmt_num(r["Media voto"], "num2"), _fmt_num(r["Media SG"], "sg"),
                    _fmt_num(r["Prossimità media alla buca (m)"]),
                ] for _, r in means.iterrows()],
            )
        else:
            add_table(
                ["Bastone", "Colpi", "Colpi/sessione", "Media voto", "Media SG", "Media distanza (m)", "Media profondità (m)", "Media laterale (m)"],
                [[
                    r["Bastone"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                    _fmt_num(r["Media voto"], "num2"), _fmt_num(r["Media SG"], "sg"),
                    _fmt_num(r["Media distanza (m)"]),
                    _fmt_num(r["Media profondità (m)"], "signed"),
                    _fmt_num(r["Media laterale (m)"], "signed"),
                ] for _, r in means.iterrows()],
            )
        story.append(Paragraph("Frequenze per bastone", h3))
        add_bullets(["La voce più ripetuta nel periodo. Non è una media numerica."])
        freq = club_freq_frame(dsec, cat)
        if cat == "SHORT":
            add_table(
                ["Bastone", "Colpi", "Colpi/sessione", "Reazione mentale + frequente", "Impatto + frequente", "Lie iniziale + frequente", "Lie finale + frequente"],
                [[
                    r["Bastone"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                    r["Reazione mentale + frequente"], r["Impatto + frequente"],
                    r["Lie iniziale + frequente"], r["Lie finale + frequente"],
                ] for _, r in freq.iterrows()],
            )
        else:
            add_bullets(["Distanza minima e massima: metri alla buca prima del colpo, con quel bastone."])
            add_table(
                ["Bastone", "Colpi", "Colpi/sessione", "Reazione + frequente", "Impatto + frequente", "Curvatura + frequente", "Lie finale + frequente", "Distanza min (m)", "Distanza max (m)"],
                [[
                    r["Bastone"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                    r["Reazione mentale + frequente"], r["Impatto + frequente"], r["Curvatura + frequente"],
                    r["Lie finale + frequente"], _fmt_num(r["Distanza min (m)"], "int"), _fmt_num(r["Distanza max (m)"], "int"),
                ] for _, r in freq.iterrows()],
            )
        story.append(Paragraph(f"Medie per distanza ({step} m)", h3))
        dist = distance_avg_frame(dsec, step, cat)
        if cat == "SHORT":
            add_bullets(["Stesse voci delle medie per bastone. La fascia è la distanza di partenza."])
            add_table(
                ["Fascia", "Colpi", "Colpi/sessione", "Media voto", "Media SG", "Prossimità media alla buca (m)"],
                [[
                    r["Fascia"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                    _fmt_num(r["Media voto"], "num2"), _fmt_num(r["Media SG"], "sg"),
                    _fmt_num(r["Prossimità media alla buca (m)"]),
                ] for _, r in dist.iterrows()] if not dist.empty else [],
            )
        else:
            add_bullets([
                "La fascia è la distanza dalla buca prima del colpo.",
                "Errore laterale e errore frontale sono medie con segno.",
            ])
            add_table(
                ["Fascia", "Colpi", "Colpi/sessione", "Errore laterale (m)", "Errore frontale (m)"],
                [[
                    r["Fascia"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                    _fmt_num(r["Errore laterale (m)"], "signed"),
                    _fmt_num(r["Errore frontale (m)"], "signed"),
                ] for _, r in dist.iterrows()] if not dist.empty else [],
            )
        story.append(Paragraph(f"Frequenze per distanza ({step} m)", h3))
        fr = distance_freq_frame(dsec, step, cat)
        if cat == "SHORT":
            add_bullets(["Come le frequenze per bastone, più il bastone che in quella fascia esce più spesso."])
            add_table(
                ["Fascia", "Colpi", "Colpi/sessione", "Reazione + frequente", "Impatto + frequente", "Lie iniziale + frequente", "Lie finale + frequente", "Bastone più usato"],
                [[
                    r["Fascia"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                    r["Reazione mentale + frequente"], r["Impatto + frequente"],
                    r["Lie iniziale + frequente"], r["Lie finale + frequente"], r["Bastone più usato"],
                ] for _, r in fr.iterrows()] if not fr.empty else [],
            )
        else:
            add_bullets(["Il vizio della fascia: contatto, volo, reazione, lie di arrivo."])
            add_table(
                ["Fascia", "Colpi", "Colpi/sessione", "Impatto + frequente", "Curvatura + frequente", "Reazione mentale + frequente", "Lie finale + frequente"],
                [[
                    r["Fascia"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                    r["Impatto + frequente"], r["Curvatura + frequente"],
                    r["Reazione mentale + frequente"], r["Lie finale + frequente"],
                ] for _, r in fr.iterrows()] if not fr.empty else [],
            )
        club_sizes = dsec.groupby(dsec["Club"].astype(str)).size()
        club_sizes = club_sizes.reindex(ordered_clubs(list(club_sizes.index), cat)).dropna()
        pies = [
            (club_sizes, "Quanti colpi per bastone", "Quota di ogni bastone sul totale del settore."),
            (_value_counts_series(dsec, "Impact"), "Dove prende la faccia", "Contatto dichiarato, in quota."),
        ]
        if cat == "RANGE":
            pies.append((_value_counts_series(dsec, "Curvature"), "Che volo esce", "Dritta, fade, draw e gli altri voli."))
        pies.extend([
            (_value_counts_series(dsec, "Mental_Reaction"), "Come resta dopo il colpo", "La reazione, non la qualità della palla."),
            (_value_counts_series(dsec, "Lie_End"), "Dove finisce la palla", "Lie di arrivo."),
            (_value_counts_series(dsec, "Rating"), "Come giudica il colpo", "Voto da 1 a 5."),
        ])
        if not dist.empty:
            pies.append((dist.set_index("Fascia")["Colpi"], "Quanti colpi per fascia", f"Volume ogni {step} metri di partenza."))
        add_pie_pages(pies)
        if cat == "SHORT":
            add_short_scatter(dsec)
        else:
            add_range_scatter(dsec)

    sector_block("RANGE", "Gioco lungo", 10)
    sector_block("SHORT", "Gioco corto", 5)

    story.append(PageBreak())
    story.append(Paragraph("Putting", h_center))
    add_bullets([
        "Fino a 10 metri la fascia è di 1 metro, e 10 metri sta in 10–11.",
        "Dagli 11 ai 24 metri la fascia è di 2 metri. Da 25 metri in poi i putt stanno insieme.",
        "Un putt non ha curvatura: la partenza della palla è dritta, push o pull.",
    ])
    dputt = df_f[df_f["Category"] == "PUTT"]
    if dputt.empty:
        story.append(Paragraph("Nessun putt nel periodo.", note))
    else:
        story.append(Paragraph("Medie per distanza", h3))
        add_bullets([
            "Niente media della distanza di partenza: la fascia la dice già.",
            "La percentuale è i putt entrati sul totale della fascia.",
            "La media finale include gli zero. Lo zero è il putt imbucato.",
        ])
        pm = putting_dist_means_frame(dputt)
        add_table(
            ["Fascia", "Colpi", "Colpi/sessione", "Media voto", "Media SG", "Media finale (m)", "% realizzati"],
            [[
                r["Fascia"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                _fmt_num(r["Media voto"], "num2"), _fmt_num(r["Media SG"], "sg"),
                _fmt_num(r["Media finale (m)"], "num2"), _fmt_num(r["% realizzati"], "pct"),
            ] for _, r in pm.iterrows()] if not pm.empty else [],
        )
        story.append(Paragraph("Frequenze per distanza", h3))
        add_bullets(["Contatto, partenza della palla e reazione, per fascia."])
        pf = putting_dist_freq_frame(dputt)
        add_table(
            ["Fascia", "Colpi", "Colpi/sessione", "Impatto + frequente", "Traiettoria + frequente", "Reazione mentale + frequente"],
            [[
                r["Fascia"], int(r["Colpi"]), _fmt_num(r["Colpi/sessione"], "num2"),
                r["Impatto + frequente"], r["Traiettoria + frequente"], r["Reazione mentale + frequente"],
            ] for _, r in pf.iterrows()] if not pf.empty else [],
        )
        add_pie_pages([
            (_value_counts_series(dputt, "Impact"), "Dove prende la faccia del putter", "Centro, punta, tacco, flappa."),
            (_value_counts_series(dputt, "Trajectory"), "Come parte la palla", "Dritta, pull o push."),
            (_value_counts_series(dputt, "Mental_Reaction"), "Come resta dopo il putt", "La reazione subito dopo."),
            (_value_counts_series(dputt, "Rating"), "Come giudica il putt", "Voto da 1 a 5."),
            (pm.set_index("Fascia")["Colpi"] if not pm.empty else pd.Series(dtype=int), "Quanti putt per fascia", "Il volume, fascia per fascia."),
        ])
        story.append(PageBreak())
        story.append(Paragraph("Realizzazione", h_center))
        add_bullets([
            "Qui le fasce sono più larghe, così la percentuale poggia su abbastanza putt.",
            "Fatto vuol dire distanza finale nulla.",
            "Corti e lunghi si contano solo sui putt non entrati. Se in inserimento non è stato detto corto o lungo, quel putt non entra nelle due percentuali.",
        ])
        mk = putting_make_session_frame(dputt)
        add_table(
            ["Intervallo", "Putt medi / sessione", "Realizzati totali", "Realizzati medi / sessione", "% fatti", "% corti", "% lunghi"],
            [[
                r["Intervallo partenza"], _fmt_num(r["Putt medi / sessione"], "num2"),
                int(r["Realizzati totali"]), _fmt_num(r["Realizzati medi / sessione"], "num2"),
                _fmt_num(r["% fatti"], "pct"), _fmt_num(r["% corti"], "pct"), _fmt_num(r["% lunghi"], "pct"),
            ] for _, r in mk.iterrows()] if not mk.empty else [],
        )

    add_sg_page()
    doc.build(story, onFirstPage=draw_chrome, onLaterPages=draw_chrome)
    buf.seek(0)
    return buf.read()


def _pdf_filename(user: str, period: str) -> str:
    def slug(s: str) -> str:
        s = str(s).strip().replace(" ", "-")
        return "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in s).strip("-") or "Atleta"

    return f"ZRS-{slug(user)}-{slug(period)}-{datetime.date.today():%Y%m%d}.pdf"


def pdf_panel(user: str, session_name: str) -> None:
    screen_header(
        "Il PDF usa solo il periodo e mette insieme i tre settori.\n\n"
        "Le righe grigie sotto i titoli spiegano la tabella o il grafico che viene dopo.\n\n"
        "Il file si chiama con l'atleta, il periodo e la data."
    )
    period = st.selectbox("Periodo", PERIOD_LABELS, key="pdf_period")
    df_all = load_data()
    df_u = df_all[df_all["User"] == user]
    df_f = filter_period(df_u, session_name, period)
    if st.session_state.get("pdf_key") != f"{user}|{period}":
        st.session_state.pop("pdf_bytes", None)

    n_r = int((df_f["Category"] == "RANGE").sum()) if not df_f.empty else 0
    n_s = int((df_f["Category"] == "SHORT").sum()) if not df_f.empty else 0
    n_p = int((df_f["Category"] == "PUTT").sum()) if not df_f.empty else 0
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Colpi", len(df_f))
    m2.metric("Gioco lungo", n_r)
    m3.metric("Gioco corto", n_s)
    m4.metric("Putting", n_p)

    if df_f.empty:
        st.info("In questo periodo non c'è ancora nessun colpo.")
        brand_footer()
        return

    if st.button("Prepara il PDF", type="primary", use_container_width=True, key="pdf_build_btn"):
        try:
            st.session_state["pdf_bytes"] = build_review_pdf(df_f, user, period)
            st.session_state["pdf_name"] = _pdf_filename(user, period)
            st.session_state["pdf_key"] = f"{user}|{period}"
            st.success("PDF pronto. Scaricalo qui sotto.")
        except ModuleNotFoundError as exc:
            st.error(
                "Il PDF non è uscito perché manca una libreria. "
                "Nei requisiti servono reportlab, matplotlib e pillow, poi va rifatto il deploy. "
                f"Dettaglio: {exc}"
            )
            brand_footer()
            return
        except Exception as exc:
            st.error(f"Il PDF non è uscito: {exc}")
            brand_footer()
            return

    pdf_bytes = st.session_state.get("pdf_bytes")
    pdf_name = st.session_state.get("pdf_name", "ZRS.pdf")
    if pdf_bytes and st.session_state.get("pdf_key") == f"{user}|{period}":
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
    if st.session_state.pop("_pending_reset", False):
        reset_wizard()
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
        run_post_auth_logo_step()
        st.session_state["post_auth_logo_pending"] = False
        st.rerun()

    session_name = session_name_today()
    flash = st.session_state.pop("_flash", None)
    if flash:
        st.success(flash)
    screen_header(HELP_WHY)
    page = st.radio(
        "Sezione",
        ["Inserimento", "Analisi", "PDF"],
        horizontal=True,
        key="main_page_home",
        label_visibility="collapsed",
    )
    c1, c2 = st.columns([3, 1])
    with c1:
        st.caption(f"Atleta {user}")
    with c2:
        if st.button("Esci", use_container_width=True):
            st.session_state["logged_in"] = False
            st.session_state["post_auth_logo_pending"] = False
            st.session_state.pop("user", None)
            st.rerun()

    if page == "Inserimento":
        st.session_state.setdefault("wz_cat", None)
        if st.session_state["wz_cat"] is None:
            c1, c2, c3 = st.columns(3)
            if c1.button("Gioco lungo", use_container_width=True):
                reset_wizard()
                st.session_state["wz_cat"] = "RANGE"
                st.rerun()
            if c2.button("Gioco corto", use_container_width=True):
                reset_wizard()
                st.session_state["wz_cat"] = "SHORT"
                st.rerun()
            if c3.button("Putting", use_container_width=True):
                reset_wizard()
                st.session_state["wz_cat"] = "PUTT"
                st.rerun()
        else:
            if st.button("Torna ai settori"):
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
