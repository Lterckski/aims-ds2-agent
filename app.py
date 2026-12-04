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

if "active_language" not in st.session_state:
    st.session_state.active_language = "Auto"

if "translation_cache" not in st.session_state:
    # (language, message_count) -> list[str] of translated message contents
    st.session_state.translation_cache = {}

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
        st.session_state.translation_cache = {}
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
    """
    <div class="hero-card">
        <p class="hero-title">🌍 A.I.M.S · Air In My Street</p>
        <p class="hero-sub">
            Plain everyday answers and an interactive live air hazard map powered by DS2 Connector pilot data
            for Murska Sobota (Slovenia) and Cluj Napoca (Romania).
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_chat, tab_map = st.tabs(["💬 Ask Air In My Street", "🗺️ Live Air Hazard Map"])

# ---------- Tab 1: Chat ----------
with tab_chat:
    if not st.session_state.messages:
        st.info(
            "Ask any question below or pick a starter prompt from the sidebar. "
            "You can also switch to the **Live Air Hazard Map** tab to explore shaded districts, "
            "air sensors, traffic counters, and bike stations."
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

        st.session_state.messages.append(
            {"role": "assistant", "content": answer, "original_content": answer, "meta": meta}
        )

# ---------- Tab 2: Interactive Hazard Map ----------
with tab_map:
    col_pick, col_style, col_refresh = st.columns([3, 2, 1])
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
        if st.button("Refresh live data", use_container_width=True):
            _cached_map_data.clear()
            st.rerun()

    basemap_url = (
        "https://tiles.openfreemap.org/styles/liberty"
        if map_theme == "Light Street Map"
        else "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"
    )

    city_key = "cluj" if "Cluj" in map_city else "murska sobota"
    with st.spinner(f"Loading live hazard map from DS2 Connector for {map_city}..."):
        mdata = _cached_map_data(city_key)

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

        col_map, col_guide = st.columns([2.6, 1.4], gap="medium")
        with col_map:
            layers = []
            # 1. District hazard shading (Project NOAH area overlay)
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
            # 2. Wide organic pollution heatmap (yellow -> orange -> red, letting street textures show through)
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
            # 3. Google Maps style colored traffic road lines from real MOMS street geometries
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
            # 4. Clean flat sensor markers for hover tooltips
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
                    tooltip={
                        "html": "<div style='max-width:220px; white-space:normal; line-height:1.35; font-size:12px;'>{label}</div>",
                        "style": {
                            "backgroundColor": "#1e293b",
                            "color": "#f8fafc",
                            "borderRadius": "8px",
                            "padding": "6px 10px",
                        },
                    },
                ),
                use_container_width=True,
            )
            st.caption(
                "Hover over any shaded district or sensor dot for live readings. "
                "Data source: DS2 Connector (MOMS Air quality measurements v2, MOMS Traffic count v2, MOMS Get Geo, MOMS City Districts)."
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
        col_map, col_info = st.columns([2.6, 1.4], gap="medium")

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
                    tooltip={
                        "html": "<div style='max-width:220px; white-space:normal; line-height:1.35; font-size:12px;'>{label}</div>",
                        "style": {
                            "backgroundColor": "#1e293b",
                            "color": "#f8fafc",
                            "borderRadius": "8px",
                            "padding": "6px 10px",
                        },
                    },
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

        # Resolve clicked station from pydeck selection, or let user pick from dropdown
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
            selected_name = st.selectbox(
                "Selected station",
                station_names,
                index=default_idx,
                label_visibility="collapsed",
            ) if station_names else None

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
