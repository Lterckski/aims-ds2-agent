"""Streamlit interface for A.I.M.S (Air In My Street) by Team 2 + 1.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import pandas as pd
import pydeck as pdk
import streamlit as st

import connector
from agent import AIMSAgent
from tools import get_map_data

st.set_page_config(
    page_title="A.I.M.S | Air In My Street",
    page_icon="🌍",
    layout="wide",
)

# Subtle DS2 teal styling for a clean, modern demo look
st.markdown(
    """
    <style>
    .stDeployButton, [data-testid="stAppDeployButton"] {
        display: none;
    }
    .hero-card {
        background: linear-gradient(135deg, #0d5c63 0%, #147a74 55%, #0f3d4c 100%);
        padding: 1.35rem 1.6rem;
        border-radius: 16px;
        color: #ffffff;
        margin-bottom: 1rem;
        border: 1px solid rgba(255, 255, 255, 0.12);
    }
    .hero-title {
        font-size: 1.75rem;
        font-weight: 800;
        margin: 0 0 0.25rem 0;
        letter-spacing: 0.01em;
    }
    .hero-sub {
        font-size: 0.98rem;
        opacity: 0.92;
        margin: 0;
    }
    .legend-pill {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 600;
        margin-right: 0.45rem;
        margin-bottom: 0.4rem;
        color: #ffffff;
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


@st.cache_data(ttl=120, show_spinner=False)
def _cached_map_data(city_key: str) -> dict:
    return get_map_data(city_key)


if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("### 🌍 A.I.M.S")
    st.caption("**Air In My Street** · Team 2 + 1")

    language = st.selectbox(
        "Response language",
        LANGUAGES,
        index=0,
        help="Auto matches your question language, or choose English, Slovenian, Romanian, or Greek.",
    )

    if st.button("New conversation", use_container_width=True):
        st.session_state.messages = []
        if "agent" in st.session_state:
            st.session_state.agent.reset()
        st.rerun()

    st.divider()
    st.markdown("#### Try asking")
    for idx, q in enumerate(SAMPLE_QUESTIONS):
        if st.button(q, key=f"sample_{idx}", use_container_width=True):
            st.session_state.pending_prompt = q

    st.divider()
    st.markdown("#### Live DS2 Connector Status")
    status = connector.dataset_status()
    connected = sum(1 for ok in status.values() if ok)
    st.caption(f"{connected} of {len(status)} datasets connected")
    for ds_name, ok in status.items():
        icon = "🟢" if ok else "⚪"
        st.text(f"{icon} {ds_name}")

# ---------- Hero Header ----------
st.markdown(
    """
    <div class="hero-card">
        <p class="hero-title">🌍 A.I.M.S · Air In My Street</p>
        <p class="hero-sub">
            Plain everyday answers and interactive 3D city maps powered live by DS2 Connector pilot data
            for Murska Sobota (Slovenia) and Cluj Napoca (Romania).
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_chat, tab_map = st.tabs(["💬 Ask Air In My Street", "🗺️ Live 3D City Map"])

# ---------- Tab 1: Chat ----------
with tab_chat:
    if not st.session_state.messages:
        st.info(
            "Ask any question below or pick a starter prompt from the sidebar. "
            "You can also switch to the **Live 3D City Map** tab to explore air sensors, "
            "traffic counters, and bike stations in 3D."
        )

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("meta"):
                st.caption(msg["meta"])

    user_input = st.chat_input("Ask about air quality, traffic, bike stations, or compare cities...")
    prompt = user_input or st.session_state.pending_prompt
    if st.session_state.pending_prompt:
        st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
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
                    meta = (
                        f"DS2 Connector tools: `{'`, `'.join(tools_used)}` · Model: `{model_used}`"
                        if tools_used
                        else f"Model: `{model_used}`"
                    )
                except Exception as exc:
                    answer = f"Sorry, I could not reach the data right now: `{exc}`"
                    meta = ""

            st.markdown(answer)
            if meta:
                st.caption(meta)

        st.session_state.messages.append({"role": "assistant", "content": answer, "meta": meta})

# ---------- Tab 2: Interactive 3D Map ----------
with tab_map:
    col_pick, col_refresh = st.columns([4, 1])
    with col_pick:
        map_city = st.radio(
            "Choose pilot city",
            ["Murska Sobota (Slovenia)", "Cluj Napoca (Romania)"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with col_refresh:
        if st.button("Refresh live data", use_container_width=True):
            _cached_map_data.clear()
            st.rerun()

    city_key = "cluj" if "Cluj" in map_city else "murska sobota"
    with st.spinner(f"Loading 3D map layers from DS2 Connector for {map_city}..."):
        mdata = _cached_map_data(city_key)

    if city_key == "murska sobota":
        c1, c2, c3 = st.columns(3)
        pm10_val = mdata.get("pm10_avg")
        c1.metric("Average PM10", f"{pm10_val} µg/m³" if pm10_val is not None else "N/A")
        c2.metric("Active Air Sensors", mdata.get("sensor_count", 0))
        c3.metric("Traffic Counters", mdata.get("counter_count", 0))

        st.markdown(
            """
            <span class="legend-pill" style="background:#10b981;">Green: Air within WHO limit</span>
            <span class="legend-pill" style="background:#f59e0b;">Amber: Above WHO (45 µg/m³)</span>
            <span class="legend-pill" style="background:#ef4444;">Red: Above EU limit (50 µg/m³)</span>
            <span class="legend-pill" style="background:#3b82f6;">Blue: Traffic counter volume</span>
            """,
            unsafe_allow_html=True,
        )

        layers = []
        if mdata.get("polygons"):
            poly_df = pd.DataFrame(mdata["polygons"])
            layers.append(
                pdk.Layer(
                    "PolygonLayer",
                    data=poly_df,
                    get_polygon="polygon",
                    get_fill_color=[20, 184, 166, 38],
                    get_line_color=[45, 212, 191, 180],
                    line_width_min_pixels=2,
                    pickable=True,
                )
            )
        if mdata.get("points"):
            aq_df = pd.DataFrame(mdata["points"])
            layers.append(
                pdk.Layer(
                    "ColumnLayer",
                    data=aq_df,
                    get_position="[lon, lat]",
                    get_elevation="elevation",
                    elevation_scale=1,
                    radius=110,
                    get_fill_color="color",
                    pickable=True,
                    auto_highlight=True,
                )
            )
        if mdata.get("traffic_points"):
            tr_df = pd.DataFrame(mdata["traffic_points"])
            layers.append(
                pdk.Layer(
                    "ColumnLayer",
                    data=tr_df,
                    get_position="[lon, lat]",
                    get_elevation="elevation",
                    elevation_scale=1,
                    radius=95,
                    get_fill_color="color",
                    pickable=True,
                    auto_highlight=True,
                )
            )

        view = pdk.ViewState(
            latitude=mdata["center"]["lat"],
            longitude=mdata["center"]["lon"],
            zoom=mdata["center"]["zoom"],
            pitch=50,
            bearing=-15,
        )
        st.pydeck_chart(
            pdk.Deck(
                map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                initial_view_state=view,
                layers=layers,
                tooltip={"text": "{label}"},
            ),
            use_container_width=True,
        )
        st.caption(
            "Drag to rotate, scroll to zoom, and hover over any 3D column for live readings. "
            "All coordinates and values come directly from DS2 Connector datasets "
            "(MOMS Air quality measurements v2, MOMS Traffic count v2, MOMS Get Geo, MOMS City Districts)."
        )
    else:
        c1, c2, c3 = st.columns(3)
        pm10_val = mdata.get("pm10_latest")
        c1.metric("Latest PM10", f"{pm10_val} µg/m³" if pm10_val is not None else "N/A")
        c2.metric("Live ClujBike Stations", mdata.get("active_stations", 0))
        c3.metric("Free Bikes Right Now", mdata.get("total_free_bikes", 0))

        st.markdown(
            """
            <span class="legend-pill" style="background:#10b981;">Green: 5+ free bikes</span>
            <span class="legend-pill" style="background:#f59e0b;">Amber: 1 to 4 free bikes</span>
            <span class="legend-pill" style="background:#ef4444;">Red: No free bikes</span>
            """,
            unsafe_allow_html=True,
        )

        layers = []
        if mdata.get("points"):
            bike_df = pd.DataFrame(mdata["points"])
            layers.append(
                pdk.Layer(
                    "ColumnLayer",
                    data=bike_df,
                    get_position="[lon, lat]",
                    get_elevation="elevation",
                    elevation_scale=1,
                    radius=85,
                    get_fill_color="color",
                    pickable=True,
                    auto_highlight=True,
                )
            )

        view = pdk.ViewState(
            latitude=mdata["center"]["lat"],
            longitude=mdata["center"]["lon"],
            zoom=mdata["center"]["zoom"],
            pitch=50,
            bearing=12,
        )
        st.pydeck_chart(
            pdk.Deck(
                map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                initial_view_state=view,
                layers=layers,
                tooltip={"text": "{label}"},
            ),
            use_container_width=True,
        )
        st.caption(
            "Drag to rotate, scroll to zoom, and hover over any 3D column for live free bikes and free docks. "
            "All data comes directly from DS2 Connector datasets (ClujBike Stations, Cluj Airquality History)."
        )
