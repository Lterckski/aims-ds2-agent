"""Streamlit interface for A.I.M.S (Air In My Street) by Team 2 + 1.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import base64
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

import connector
from agent import AIMSAgent
from tools import get_map_data

LOGO_PATH = Path(__file__).parent / "assets" / "aims-logo.svg"
LOGO_B64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii") if LOGO_PATH.exists() else ""
LOGO_DATA_URI = f"data:image/svg+xml;base64,{LOGO_B64}" if LOGO_B64 else ""

st.set_page_config(
    page_title="A.I.M.S | Air In My Street",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Crafted civic UI styling: clean hierarchy, hover/press micro interactions, smooth entrance motion
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

    :root {
        --aims-ease: cubic-bezier(0.22, 1, 0.36, 1);
        --aims-teal: #14b8a6;
        --aims-teal-deep: #0d5c63;
        --aims-border: rgba(148, 163, 184, 0.18);
        --aims-surface: rgba(255, 255, 255, 0.03);
    }

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    h1, h2, h3, h4, .hero-title {
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        letter-spacing: -0.02em;
    }

    /* Hide Streamlit default chrome clutter */
    .stDeployButton, [data-testid="stAppDeployButton"], #MainMenu {
        display: none !important;
    }

    .block-container {
        padding-top: 2.2rem !important;
    }

    /* Smooth entrance keyframes */
    @keyframes aimsFadeUp {
        from {
            opacity: 0;
            transform: translateY(10px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    /* Tab content & chat message page/turn transitions */
    [data-baseweb="tab-panel"] {
        animation: aimsFadeUp 320ms var(--aims-ease) both;
    }

    [data-testid="stChatMessage"] {
        animation: aimsFadeUp 280ms var(--aims-ease) both;
        border: 1px solid var(--aims-border);
        border-radius: 14px;
        padding: 0.9rem 1.15rem !important;
        margin-bottom: 0.75rem;
        background: var(--aims-surface);
        transition: border-color 180ms var(--aims-ease), box-shadow 180ms var(--aims-ease);
    }
    [data-testid="stChatMessage"]:hover {
        border-color: rgba(20, 184, 166, 0.35);
    }

    /* Hero header card */
    .hero-card {
        background: linear-gradient(135deg, #0b4f56 0%, #116d6e 52%, #0d3645 100%);
        padding: 1.4rem 1.75rem;
        border-radius: 18px;
        color: #ffffff;
        margin-bottom: 1.15rem;
        border: 1px solid rgba(255, 255, 255, 0.14);
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.18);
        animation: aimsFadeUp 320ms var(--aims-ease) both;
    }
    .hero-badge {
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        padding: 0.22rem 0.6rem;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.14);
        color: #ccfbf1;
        margin-bottom: 0.5rem;
    }
    .hero-title {
        font-size: 1.75rem;
        font-weight: 800;
        margin: 0 0 0.28rem 0;
        line-height: 1.15;
    }
    .hero-sub {
        font-size: 0.96rem;
        color: rgba(255, 255, 255, 0.88);
        margin: 0;
        max-width: 780px;
        line-height: 1.45;
    }

    /* Tactile hover & press animations on all buttons */
    .stButton > button, .stFormSubmitButton > button {
        border-radius: 16px !important;
        border: 1px solid var(--aims-border) !important;
        padding: 0.55rem 1rem !important;
        font-weight: 500 !important;
        text-align: left !important;
        transition: transform 180ms var(--aims-ease),
                    border-color 180ms var(--aims-ease),
                    background-color 180ms var(--aims-ease),
                    box-shadow 180ms var(--aims-ease) !important;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover {
        transform: translateY(-2px);
        border-color: rgba(20, 184, 166, 0.7) !important;
        background-color: rgba(20, 184, 166, 0.08) !important;
        box-shadow: 0 8px 22px rgba(13, 92, 99, 0.24) !important;
    }
    .stButton > button:active, .stFormSubmitButton > button:active {
        transform: translateY(0px) scale(0.975) !important;
        box-shadow: 0 2px 6px rgba(13, 92, 99, 0.16) !important;
    }

    /* Full pill look for compact single line buttons (New conversation, Refresh, Ask) */
    .stFormSubmitButton > button,
    [data-testid="stSidebar"] .stButton:first-of-type > button {
        border-radius: 999px !important;
        text-align: center !important;
        font-weight: 600 !important;
    }

    /* Pill segmented feel for horizontal radio toggles */
    [data-testid="stRadio"] > div[role="radiogroup"] {
        gap: 0.4rem;
    }
    [data-testid="stRadio"] label[data-baseweb="radio"] {
        background: var(--aims-surface);
        border: 1px solid var(--aims-border);
        border-radius: 999px;
        padding: 0.3rem 0.8rem;
        transition: border-color 160ms var(--aims-ease),
                    background-color 160ms var(--aims-ease),
                    transform 160ms var(--aims-ease);
    }
    [data-testid="stRadio"] label[data-baseweb="radio"]:hover {
        border-color: rgba(20, 184, 166, 0.55);
        background: rgba(20, 184, 166, 0.08);
        transform: translateY(-1px);
    }

    /* Smooth rounded inputs, selectboxes, expanders, and map canvas */
    [data-testid="stChatInput"] > div {
        border-radius: 20px !important;
        border: 1px solid var(--aims-border) !important;
        transition: border-color 180ms var(--aims-ease), box-shadow 180ms var(--aims-ease);
    }
    [data-testid="stChatInput"] > div:focus-within {
        border-color: rgba(20, 184, 166, 0.75) !important;
        box-shadow: 0 0 0 3px rgba(20, 184, 166, 0.18) !important;
    }
    [data-baseweb="select"] > div {
        border-radius: 12px !important;
        transition: border-color 160ms var(--aims-ease) !important;
    }
    [data-testid="stExpander"] {
        border-radius: 14px !important;
        border: 1px solid var(--aims-border) !important;
        overflow: hidden;
    }
    [data-testid="stDeckGlJsonChart"] {
        border-radius: 16px;
        overflow: hidden;
        border: 1px solid var(--aims-border);
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.16);
    }

    /* Bold segmented pill switcher for the two main views (Chat vs Live Map) */
    [data-baseweb="tab-list"] {
        display: inline-flex !important;
        gap: 0.45rem !important;
        padding: 0.35rem !important;
        background: rgba(255, 255, 255, 0.04) !important;
        border: 1px solid var(--aims-border) !important;
        border-radius: 999px !important;
        margin-bottom: 0.9rem !important;
    }
    [data-baseweb="tab-highlight"] {
        display: none !important;
    }
    [data-baseweb="tab-border"] {
        display: none !important;
    }
    [data-baseweb="tab"] {
        border-radius: 999px !important;
        padding: 0.55rem 1.3rem !important;
        font-size: 0.95rem !important;
        font-weight: 700 !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        color: #cbd5e1 !important;
        transition: background-color 180ms var(--aims-ease),
                    color 180ms var(--aims-ease),
                    border-color 180ms var(--aims-ease),
                    transform 160ms var(--aims-ease),
                    box-shadow 180ms var(--aims-ease) !important;
    }
    [data-baseweb="tab"]:hover {
        background-color: rgba(20, 184, 166, 0.14) !important;
        color: #ffffff !important;
        transform: translateY(-1px);
    }
    [data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, #0d5c63 0%, #14b8a6 100%) !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.22) !important;
        box-shadow: 0 4px 14px rgba(20, 184, 166, 0.35) !important;
    }

    /* Framed KPI metric cards with subtle lift */
    [data-testid="stMetric"] {
        background: var(--aims-surface);
        border: 1px solid var(--aims-border);
        border-radius: 14px;
        padding: 0.85rem 1.05rem;
        animation: aimsFadeUp 300ms var(--aims-ease) both;
        transition: transform 180ms var(--aims-ease), border-color 180ms var(--aims-ease);
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        border-color: rgba(20, 184, 166, 0.45);
    }

    /* Legend & tool pills */
    .legend-pill {
        display: inline-block;
        padding: 0.26rem 0.72rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 0.4rem;
        margin-bottom: 0.45rem;
        color: #ffffff;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.14);
        transition: transform 150ms var(--aims-ease);
    }
    .legend-pill:hover {
        transform: translateY(-1px);
    }

    .tool-badge {
        display: inline-block;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.16rem 0.55rem;
        border-radius: 999px;
        background: rgba(20, 184, 166, 0.14);
        color: #5eead4;
        border: 1px solid rgba(20, 184, 166, 0.28);
        margin-right: 0.35rem;
        margin-top: 0.25rem;
    }

    .welcome-box {
        border: 1px solid var(--aims-border);
        border-radius: 16px;
        padding: 1.25rem 1.4rem;
        background: var(--aims-surface);
        margin-bottom: 1rem;
        animation: aimsFadeUp 320ms var(--aims-ease) both;
    }

    .logo-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        background: rgba(255, 255, 255, 0.94);
        border-radius: 12px;
        padding: 4px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.16);
        flex-shrink: 0;
    }

    .chat-drawer-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.25rem 0 0.65rem 0;
        border-bottom: 1px solid var(--aims-border);
        margin-bottom: 0.75rem;
    }
    .chat-drawer-kicker {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: #94a3b8;
    }
    .drawer-hero {
        text-align: center;
        padding: 1.4rem 0.75rem 1rem 0.75rem;
        animation: aimsFadeUp 280ms var(--aims-ease) both;
    }

    /* Respect reduced motion preferences */
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            transition-duration: 0.01ms !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SAMPLE_QUESTIONS = [
    "How is the air in Murska Sobota right now? Is it safe to go outside?",
    "Can I trust the Murska Sobota air quality data? Check for missing or odd readings.",
    "Should I bike or drive in Murska Sobota, and what hour has the lightest traffic?",
    "Compare air quality and bike sharing between Murska Sobota and Cluj Napoca.",
    "Which districts and settlements in Murska Sobota are covered?",
    "Where can I find free ClujBike bicycles right now?",
]

STARTER_CARDS = [
    ("🌬️ Check Live Air Quality", SAMPLE_QUESTIONS[0]),
    ("🔍 Audit Data Quality", SAMPLE_QUESTIONS[1]),
    ("🚲 Plan a Clean Commute", SAMPLE_QUESTIONS[2]),
    ("🌍 Compare Slovenia and Romania", SAMPLE_QUESTIONS[3]),
]

LANGUAGES = [
    "Auto",
    "English",
    "Slovenian (Slovenščina)",
    "Romanian (Română)",
    "Greek (Ελληνικά)",
]


def _get_agent() -> AIMSAgent:
    if "agent" not in st.session_state:
        st.session_state.agent = AIMSAgent()
    return st.session_state.agent


@st.cache_data(ttl=300, show_spinner=False)
def _cached_map_data(city_key: str) -> dict:
    return get_map_data(city_key)


def _render_tool_badges(tools_used: list[str], model_used: str) -> None:
    if not tools_used and not model_used:
        return
    pills = "".join(f"<span class='tool-badge'>⚡ {t}</span>" for t in tools_used)
    model_pill = f"<span class='tool-badge' style='opacity:0.75;'>{model_used}</span>" if model_used else ""
    st.markdown(f"<div style='margin-top:0.35rem;'>{pills}{model_pill}</div>", unsafe_allow_html=True)


def _submit_question(prompt: str, language: str) -> None:
    """Send a question to A.I.M.S and store both user and assistant messages in shared state."""
    st.session_state.messages.append({"role": "user", "content": prompt, "original_content": prompt})
    with st.spinner("Checking live DS2 Connector data..."):
        try:
            agent = _get_agent()
            result = agent.ask(prompt, language=language)
            answer = result["text"]
            tools_used = result["tools_used"]
            model_used = result["model"]
        except Exception as exc:
            answer = f"Sorry, I could not reach the data right now: `{exc}`"
            tools_used = []
            model_used = ""
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "original_content": answer,
            "tools_used": tools_used,
            "model_used": model_used,
        }
    )


def _logo_img(size: int = 34, radius: int = 10) -> str:
    if not LOGO_DATA_URI:
        return ""
    return (
        f"<span class='logo-badge' style='border-radius:{radius}px; width:{size + 8}px; height:{size + 8}px;'>"
        f"<img src='{LOGO_DATA_URI}' width='{size}' height='{size}' alt='A.I.M.S logo' style='display:block;' />"
        f"</span>"
    )


def _render_side_chat(key_prefix: str, language: str) -> None:
    """Dedicated rightmost chat drawer styled cleanly beside the map."""
    hdr_left, hdr_right = st.columns([4, 1], vertical_alignment="center")
    with hdr_left:
        st.markdown(
            "<div class='chat-drawer-kicker'>ASK A.I.M.S · AIR IN MY STREET</div>",
            unsafe_allow_html=True,
        )
    with hdr_right:
        if st.button("✕", key=f"{key_prefix}_close_drawer", help="Close chat drawer", use_container_width=True):
            st.session_state.map_chat_open = False
            st.rerun()

    chat_box = st.container(height=470, border=True)
    with chat_box:
        if not st.session_state.messages:
            st.markdown(
                f"""
                <div class="drawer-hero">
                    <div style="margin-bottom:0.85rem;">{_logo_img(size=72, radius=999)}</div>
                    <p style="font-size:0.9rem; color:#cbd5e1; margin:0; line-height:1.5;">
                        Ask about air quality, shaded districts, traffic roads, or bike stations while viewing the map.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    _render_tool_badges(msg.get("tools_used", []), msg.get("model_used", ""))

    with st.form(f"{key_prefix}_chat_form", clear_on_submit=True):
        c_in, c_btn = st.columns([3.8, 1.3], gap="small")
        with c_in:
            q = st.text_input(
                "Ask A.I.M.S something",
                placeholder="Ask A.I.M.S something...",
                label_visibility="collapsed",
            )
        with c_btn:
            sent = st.form_submit_button("SEND", use_container_width=True)
        if sent and q.strip():
            _submit_question(q.strip(), language)
            st.rerun()
    st.caption("Live answers powered by DS2 Connector APIs and Gemini.")


if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

if "active_language" not in st.session_state:
    st.session_state.active_language = "Auto"

if "translation_cache" not in st.session_state:
    st.session_state.translation_cache = {}

if "map_chat_open" not in st.session_state:
    st.session_state.map_chat_open = True

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:0.65rem; margin-bottom:0.35rem;">
            {_logo_img(size=34, radius=10)}
            <div>
                <div style="font-family:'Plus Jakarta Sans',sans-serif; font-size:1.2rem; font-weight:800; line-height:1.1;">A.I.M.S</div>
                <div style="font-size:0.78rem; opacity:0.75;">Air In My Street · Team 2 + 1</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    language = st.selectbox(
        "Response language",
        LANGUAGES,
        index=0,
        help="Switch anytime to translate the conversation into English, Slovenian, Romanian, or Greek.",
    )

    if st.button("New conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.translation_cache = {}
        if "agent" in st.session_state:
            st.session_state.agent.reset()
        st.rerun()

    st.divider()
    st.markdown("#### Quick Prompts")
    for idx, q in enumerate(SAMPLE_QUESTIONS):
        if st.button(q, key=f"sample_{idx}", use_container_width=True):
            st.session_state.pending_prompt = q

    st.divider()
    status = connector.dataset_status()
    connected = sum(1 for ok in status.values() if ok)
    with st.expander(f"🟢 DS2 Connector ({connected} of {len(status)} live)", expanded=False):
        for ds_name, ok in status.items():
            icon = "🟢" if ok else "⚪"
            st.text(f"{icon} {ds_name}")

# Translate existing chat messages when the user switches the Response language selector
if language != st.session_state.active_language:
    st.session_state.active_language = language
    if st.session_state.messages and language != "Auto":
        cache_key = (language, len(st.session_state.messages))
        if cache_key in st.session_state.translation_cache:
            translated = st.session_state.translation_cache[cache_key]
        else:
            originals = [m.get("original_content", m["content"]) for m in st.session_state.messages]
            with st.spinner(f"Translating conversation to {language}..."):
                try:
                    translated = _get_agent().translate_texts(originals, language)
                    st.session_state.translation_cache[cache_key] = translated
                except Exception:
                    translated = originals
        for m, new_text in zip(st.session_state.messages, translated):
            m.setdefault("original_content", m["content"])
            m["content"] = new_text
    elif st.session_state.messages and language == "Auto":
        for m in st.session_state.messages:
            if "original_content" in m:
                m["content"] = m["original_content"]

# ---------- Hero Header ----------
st.markdown(
    f"""
    <div class="hero-card">
        <span class="hero-badge">DS2 Live Pilot Intelligence · Slovenia &amp; Romania</span>
        <div style="display:flex; align-items:center; gap:0.9rem; margin-bottom:0.35rem;">
            {_logo_img(size=44, radius=12)}
            <p class="hero-title" style="margin:0;">A.I.M.S · Air In My Street</p>
        </div>
        <p class="hero-sub">
            Plain everyday answers and an interactive live air hazard map powered directly by DS2 Connector
            pilot data for Murska Sobota and Cluj Napoca.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_chat, tab_map = st.tabs(["💬 Ask Air In My Street", "🗺️ Live Air Hazard Map"])

# ---------- Tab 1: Chat ----------
with tab_chat:
    if not st.session_state.messages:
        st.markdown(
            """
            <div class="welcome-box">
                <h4 style="margin:0 0 0.35rem 0;">What would you like to know about your neighborhood?</h4>
                <p style="margin:0; opacity:0.82; font-size:0.92rem;">
                    Pick a starter card below, type your own question, or open the
                    <strong>Live Air Hazard Map</strong> tab to explore shaded districts, traffic roads, and bike stations.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        r1c1, r1c2 = st.columns(2, gap="small")
        r2c1, r2c2 = st.columns(2, gap="small")
        grid_cols = [r1c1, r1c2, r2c1, r2c2]
        for idx, (col, (title, q_text)) in enumerate(zip(grid_cols, STARTER_CARDS)):
            with col:
                if st.button(f"{title}\n\n{q_text}", key=f"starter_card_{idx}", use_container_width=True):
                    st.session_state.pending_prompt = q_text
                    st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                _render_tool_badges(msg.get("tools_used", []), msg.get("model_used", ""))

    user_input = st.chat_input("Ask about air quality, traffic, bike stations, or compare cities...")
    prompt = user_input or st.session_state.pending_prompt
    if st.session_state.pending_prompt:
        st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt, "original_content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Checking live DS2 Connector data..."):
                try:
                    agent = _get_agent()
                    result = agent.ask(prompt, language=language)
                    answer = result["text"]
                    tools_used = result["tools_used"]
                    model_used = result["model"]
                except Exception as exc:
                    answer = f"Sorry, I could not reach the data right now: `{exc}`"
                    tools_used = []
                    model_used = ""

            st.markdown(answer)
            _render_tool_badges(tools_used, model_used)

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer,
                "original_content": answer,
                "tools_used": tools_used,
                "model_used": model_used,
            }
        )

# ---------- Tab 2: Interactive Hazard Map ----------
with tab_map:
    col_pick, col_style, col_refresh, col_chat_btn = st.columns([2.6, 1.8, 0.9, 1.1])
    with col_pick:
        map_city = st.radio(
            "Choose pilot city",
            ["Murska Sobota (Slovenia)", "Cluj Napoca (Romania)"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with col_style:
        map_theme = st.radio(
            "Map style",
            ["Light Street Map", "Dark Map"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with col_refresh:
        if st.button("🔄 Refresh", use_container_width=True):
            _cached_map_data.clear()
            st.rerun()
    with col_chat_btn:
        chat_btn_label = "💬 Hide Chat" if st.session_state.map_chat_open else "💬 Ask A.I.M.S"
        if st.button(chat_btn_label, key="toggle_map_chat", use_container_width=True):
            st.session_state.map_chat_open = not st.session_state.map_chat_open
            st.rerun()

    basemap_url = (
        "https://tiles.openfreemap.org/styles/liberty"
        if map_theme == "Light Street Map"
        else "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"
    )

    city_key = "cluj" if "Cluj" in map_city else "murska sobota"
    with st.spinner(f"Loading live hazard map from DS2 Connector for {map_city}..."):
        mdata = _cached_map_data(city_key)

    tooltip_cfg = {
        "html": "<div style='max-width:220px; white-space:normal; line-height:1.35; font-size:12px;'>{label}</div>",
        "style": {
            "backgroundColor": "#1e293b",
            "color": "#f8fafc",
            "borderRadius": "8px",
            "padding": "6px 10px",
        },
    }

    if city_key == "murska sobota":
        c1, c2, c3 = st.columns(3)
        pm10_val = mdata.get("pm10_avg")
        c1.metric("Average PM10", f"{pm10_val} µg/m³" if pm10_val is not None else "N/A")
        c2.metric("Active Air Sensors", mdata.get("sensor_count", 0))
        c3.metric("Traffic Counters", mdata.get("counter_count", 0))

        layer_mode = st.radio(
            "Visible layers",
            ["Air + Traffic Roads", "Traffic Roads Only", "Air Hazard Only"],
            horizontal=True,
            label_visibility="collapsed",
        )
        show_air = layer_mode != "Traffic Roads Only"
        show_traffic = layer_mode != "Air Hazard Only"

        if show_air and show_traffic:
            st.markdown(
                """
                <span class="legend-pill" style="background:#dc2626;">Red area / road: High PM10 or Heavy traffic</span>
                <span class="legend-pill" style="background:#f59e0b;">Orange area / road: Medium PM10 or Moderate traffic</span>
                <span class="legend-pill" style="background:#16a34a;">Green area / road: Safe PM10 or Light traffic</span>
                """,
                unsafe_allow_html=True,
            )
        elif show_traffic:
            st.markdown(
                """
                <span class="legend-pill" style="background:#dc2626;">Red road: Heavy traffic (55+ vehicles/hr)</span>
                <span class="legend-pill" style="background:#f59e0b;">Orange road: Moderate traffic (25 to 54 vehicles/hr)</span>
                <span class="legend-pill" style="background:#16a34a;">Green road: Light traffic (under 25 vehicles/hr)</span>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <span class="legend-pill" style="background:#dc2626;">Red: High PM10 (above EU 50 µg/m³)</span>
                <span class="legend-pill" style="background:#f59e0b;">Orange: Medium PM10 (above WHO 45 µg/m³)</span>
                <span class="legend-pill" style="background:#10b981;">Green: Low PM10 (within WHO limit)</span>
                """,
                unsafe_allow_html=True,
            )

        if st.session_state.map_chat_open:
            col_map, col_guide, col_drawer = st.columns([2.2, 1.05, 1.35], gap="medium")
        else:
            col_map, col_guide = st.columns([2.6, 1.4], gap="medium")
            col_drawer = None
        with col_map:
            layers = []
            if show_air and mdata.get("polygons"):
                poly_df = pd.DataFrame(mdata["polygons"])
                layers.append(
                    pdk.Layer(
                        "PolygonLayer",
                        data=poly_df,
                        get_polygon="polygon",
                        get_fill_color="fill_color",
                        get_line_color="line_color",
                        line_width_min_pixels=1.5,
                        pickable=True,
                    )
                )
            if show_air and mdata.get("points"):
                aq_df = pd.DataFrame(mdata["points"])
                layers.append(
                    pdk.Layer(
                        "HeatmapLayer",
                        data=aq_df,
                        get_position="[lon, lat]",
                        get_weight="weight",
                        radiusPixels=120,
                        intensity=1.55,
                        threshold=0.04,
                        opacity=0.62,
                        color_range=[
                            [254, 240, 138, 110],
                            [251, 191, 36, 165],
                            [249, 115, 22, 200],
                            [239, 68, 68, 225],
                            [185, 28, 28, 240],
                        ],
                    )
                )
            if show_traffic and mdata.get("traffic_paths"):
                path_df = pd.DataFrame(mdata["traffic_paths"])
                layers.append(
                    pdk.Layer(
                        "PathLayer",
                        data=path_df,
                        get_path="path",
                        get_color="color",
                        width_scale=1,
                        width_min_pixels=6,
                        width_max_pixels=12,
                        cap_rounded=True,
                        joint_rounded=True,
                        pickable=True,
                        auto_highlight=True,
                    )
                )
            if show_air and mdata.get("points"):
                aq_df = pd.DataFrame(mdata["points"])
                layers.append(
                    pdk.Layer(
                        "ScatterplotLayer",
                        data=aq_df,
                        get_position="[lon, lat]",
                        get_radius=90,
                        radius_min_pixels=6,
                        radius_max_pixels=11,
                        get_fill_color="color",
                        get_line_color=[255, 255, 255, 240],
                        stroked=True,
                        line_width_min_pixels=2,
                        pickable=True,
                        auto_highlight=True,
                    )
                )
            if show_traffic and mdata.get("traffic_points"):
                tr_df = pd.DataFrame(mdata["traffic_points"])
                layers.append(
                    pdk.Layer(
                        "ScatterplotLayer",
                        data=tr_df,
                        get_position="[lon, lat]",
                        get_radius=75,
                        radius_min_pixels=5,
                        radius_max_pixels=9,
                        get_fill_color="color",
                        get_line_color=[255, 255, 255, 255],
                        stroked=True,
                        line_width_min_pixels=2,
                        pickable=True,
                        auto_highlight=True,
                    )
                )

            view = pdk.ViewState(
                latitude=mdata["center"]["lat"],
                longitude=mdata["center"]["lon"],
                zoom=13.4,
                pitch=42,
                bearing=-18,
            )
            st.pydeck_chart(
                pdk.Deck(
                    map_style=basemap_url,
                    initial_view_state=view,
                    layers=layers,
                    tooltip=tooltip_cfg,
                ),
                use_container_width=True,
            )
            st.caption(
                "Hover over any shaded district, colored traffic road, or sensor dot for live readings. "
                "Data source: DS2 Connector (MOMS Air quality measurements v2, MOMS Traffic count v2, MOMS Get Geo, MOMS City Districts, MOMS Streets)."
            )

        with col_guide:
            st.markdown("#### Know Your Air")
            if pm10_val is not None and pm10_val > 50:
                st.error(f"**High Air Pollution ({pm10_val} µg/m³)**\n\nAbove the EU daily limit of 50 µg/m³.")
                st.markdown(
                    """
                    **What To Do Right Now**
                    * Limit heavy outdoor exercise inside red shaded areas.
                    * Sensitive groups (children, older adults, asthma) should stay indoors or wear a mask outside.
                    * Keep windows closed during busy traffic hours.
                    * Choose greener areas or quieter hours for cycling.
                    """
                )
            elif pm10_val is not None and pm10_val > 45:
                st.warning(f"**Moderate Air Quality ({pm10_val} µg/m³)**\n\nAbove the WHO guideline of 45 µg/m³.")
                st.markdown(
                    """
                    **What To Do Right Now**
                    * Light walking and commuting are fine for most people.
                    * Sensitive groups should avoid long stays in amber or red zones.
                    * Plan cycling during quieter traffic hours.
                    """
                )
            else:
                st.success(f"**Good Air Quality ({pm10_val} µg/m³)**\n\nWithin the safe WHO guideline of 45 µg/m³.")
                st.markdown(
                    """
                    **What To Do Right Now**
                    * Great conditions for walking, cycling, and outdoor activities.
                    * Enjoy Murska Sobota bike sharing stations across green zones.
                    """
                )
        if col_drawer is not None:
            with col_drawer:
                _render_side_chat("moms_map", language)
    else:
        c1, c2, c3 = st.columns(3)
        pm10_val = mdata.get("pm10_latest")
        c1.metric("Latest PM10", f"{pm10_val} µg/m³" if pm10_val is not None else "N/A")
        c2.metric("Live ClujBike Stations", mdata.get("active_stations", 0))
        c3.metric("Free Bikes Right Now", mdata.get("total_free_bikes", 0))

        st.markdown(
            """
            <span class="legend-pill" style="background:#10b981;">Green dot: 5+ free bikes</span>
            <span class="legend-pill" style="background:#f59e0b;">Amber dot: 1 to 4 free bikes</span>
            <span class="legend-pill" style="background:#ef4444;">Red dot: No free bikes</span>
            """,
            unsafe_allow_html=True,
        )

        stations = mdata.get("points", [])
        if st.session_state.map_chat_open:
            col_map, col_info, col_drawer_ro = st.columns([2.2, 1.05, 1.35], gap="medium")
        else:
            col_map, col_info = st.columns([2.6, 1.4], gap="medium")
            col_drawer_ro = None

        with col_map:
            layers = []
            if stations:
                bike_df = pd.DataFrame(stations)
                layers.append(
                    pdk.Layer(
                        "ScatterplotLayer",
                        id="cluj_bikes_layer",
                        data=bike_df,
                        get_position="[lon, lat]",
                        get_radius=105,
                        radius_min_pixels=7,
                        radius_max_pixels=14,
                        get_fill_color="color",
                        get_line_color=[255, 255, 255, 245],
                        stroked=True,
                        line_width_min_pixels=2,
                        pickable=True,
                        auto_highlight=True,
                    )
                )
                layers.append(
                    pdk.Layer(
                        "TextLayer",
                        id="cluj_bike_labels",
                        data=bike_df,
                        get_position="[lon, lat]",
                        get_text="short_label",
                        get_size=12,
                        get_color=[15, 23, 42, 240] if map_theme == "Light Street Map" else [248, 250, 252, 240],
                        get_background_color=[255, 255, 255, 215] if map_theme == "Light Street Map" else [15, 23, 42, 210],
                        background=True,
                        background_padding=[4, 2, 4, 2],
                        get_pixel_offset=[0, -18],
                        get_alignment_baseline="'bottom'",
                        pickable=True,
                    )
                )

            view = pdk.ViewState(
                latitude=mdata["center"]["lat"],
                longitude=mdata["center"]["lon"],
                zoom=13.4,
                pitch=42,
                bearing=15,
            )
            chart_state = st.pydeck_chart(
                pdk.Deck(
                    map_style=basemap_url,
                    initial_view_state=view,
                    layers=layers,
                    tooltip=tooltip_cfg,
                ),
                use_container_width=True,
                on_select="rerun",
                selection_mode="single-object",
                key="cluj_bike_map",
            )
            st.caption(
                "Click any station dot or label on the map to open its live details on the right. "
                "Data source: DS2 Connector (ClujBike Stations, Cluj Airquality History)."
            )

        clicked_name = None
        if chart_state and getattr(chart_state, "selection", None):
            objects = chart_state.selection.get("objects", {})
            for layer_objs in objects.values():
                if layer_objs:
                    clicked_name = layer_objs[0].get("name")
                    break

        with col_info:
            st.markdown("#### Bike Station Details")
            station_names = [s["name"] for s in stations]
            default_idx = station_names.index(clicked_name) if clicked_name in station_names else 0
            selected_name = (
                st.selectbox(
                    "Selected station",
                    station_names,
                    index=default_idx,
                    label_visibility="collapsed",
                )
                if station_names
                else None
            )

            sel = next((s for s in stations if s["name"] == selected_name), None)
            if sel:
                total = max(sel.get("total_slots", 0), 1)
                free_b = sel.get("free_bikes", 0)
                free_d = sel.get("free_docks", 0)
                serv_d = sel.get("service_docks", 0)

                if not sel.get("active", True):
                    st.error(f"**{sel['name']}**\n\nStation currently inactive")
                elif free_b >= 5:
                    st.success(f"**{sel['name']}**\n\nPlenty of bikes available ({free_b} ready)")
                elif free_b >= 1:
                    st.warning(f"**{sel['name']}**\n\nLow availability ({free_b} left)")
                else:
                    st.error(f"**{sel['name']}**\n\nNo free bikes right now")

                m1, m2 = st.columns(2)
                m1.metric("Free Bikes", free_b)
                m2.metric("Free Docks", free_d)
                st.progress(min(free_b / total, 1.0), text=f"{free_b} of {total} docks have bikes")
                st.markdown(
                    f"""
                    * **Station ID:** `{sel.get('id', 'N/A')}`
                    * **Total Capacity:** {sel.get('total_slots', 0)} docks
                    * **Out of Service Docks:** {serv_d}
                    * **Status:** {'Active' if sel.get('active', True) else 'Inactive'}
                    """
                )
            else:
                st.info("Click any station on the map to inspect its live availability.")
        if col_drawer_ro is not None:
            with col_drawer_ro:
                _render_side_chat("cluj_map", language)
