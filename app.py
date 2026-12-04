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

    /* Bold segmented pill switcher for the two main views (Chat vs Live Map).
       Two sets of selectors: [data-testid="stTab"] is Streamlit 1.5x and newer (react aria tabs),
       [data-baseweb="tab"] is older Streamlit. Colors work on both light and dark themes. */
    [data-testid="stTabs"] [role="tablist"],
    [data-baseweb="tab-list"] {
        display: inline-flex !important;
        width: fit-content !important;
        max-width: 100% !important;
        align-self: flex-start !important;
        gap: 0.4rem !important;
        padding: 0.4rem !important;
        background: rgba(13, 92, 99, 0.10) !important;
        border: 1px solid rgba(20, 184, 166, 0.45) !important;
        border-radius: 999px !important;
        box-shadow: 0 6px 18px rgba(13, 92, 99, 0.18) !important;
        margin-bottom: 1rem !important;
    }
    [data-testid="stTabs"] [role="tablist"]::after,
    [data-testid="stTabs"] .react-aria-SelectionIndicator,
    [data-baseweb="tab-highlight"],
    [data-baseweb="tab-border"] {
        display: none !important;
    }
    [data-testid="stTab"],
    [data-baseweb="tab"] {
        border-radius: 999px !important;
        padding: 0.6rem 1.4rem !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        color: inherit !important;
        opacity: 0.85;
        cursor: pointer;
        transition: background-color 180ms var(--aims-ease),
                    color 180ms var(--aims-ease),
                    opacity 180ms var(--aims-ease),
                    transform 160ms var(--aims-ease),
                    box-shadow 180ms var(--aims-ease) !important;
    }
    [data-testid="stTab"] p,
    [data-baseweb="tab"] p {
        font-size: 1rem !important;
        font-weight: 800 !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        color: inherit !important;
        margin: 0 !important;
    }
    [data-testid="stTab"]:hover,
    [data-baseweb="tab"]:hover {
        background-color: rgba(20, 184, 166, 0.16) !important;
        opacity: 1;
        transform: translateY(-1px);
    }
    [data-testid="stTab"][aria-selected="true"],
    [data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, #0d5c63 0%, #14b8a6 100%) !important;
        color: #ffffff !important;
        opacity: 1;
        border-color: rgba(255, 255, 255, 0.22) !important;
        box-shadow: 0 4px 14px rgba(20, 184, 166, 0.40) !important;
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

# ---------- Full page UI translations ----------
# Every fixed piece of text on the page lives here, once per language, so that switching
# the "Response language" dropdown translates the whole page instantly (no AI call needed).
# Keys are the same in every language. "Auto" and "English" both use "en".
# Rule for this file: no hyphens or em dashes in UI copy.
# Dataset names in the map captions stay in English because they are the DS2 Portal names.

UI_STRINGS: dict[str, dict] = {
    "en": {
        "map_unavailable": "The DS2 Connector has no map data for this city right now, so the map is hidden instead of showing made up numbers.",
        "hero_badge": "DS2 Live Pilot Intelligence · Slovenia &amp; Romania",
        "hero_sub": "Plain everyday answers and an interactive live air hazard map powered directly by DS2 Connector pilot data for Murska Sobota and Cluj Napoca.",
        "sidebar_tagline": "Air In My Street · Team 2 + 1",
        "lang_label": "Response language",
        "lang_help": "Switch anytime to translate the whole page and the conversation into English, Slovenian, Romanian, or Greek.",
        "new_conversation": "New conversation",
        "quick_prompts": "Quick Prompts",
        "connector_status": "DS2 Connector ({n} of {total} live)",
        "translating": "Translating conversation to {lang}...",
        "tab_chat": "💬 Ask Air In My Street",
        "tab_map": "🗺️ Live Air Hazard Map",
        "map_tab_name": "Live Air Hazard Map",
        "welcome_title": "What would you like to know about your neighborhood?",
        "welcome_body": "Pick a starter card below, type your own question, or open the <strong>{map}</strong> tab to explore shaded districts, traffic roads, and bike stations.",
        "chat_placeholder": "Ask about air quality, traffic, bike stations, or compare cities...",
        "checking": "Checking live DS2 Connector data...",
        "error_reach": "Sorry, I could not reach the data right now:",
        "starter_titles": ["🌬️ Check Live Air Quality", "🔍 Audit Data Quality", "🚲 Plan a Clean Commute", "🌍 Compare Slovenia and Romania"],
        "samples": [
            "How is the air in Murska Sobota right now? Is it safe to go outside?",
            "Can I trust the Murska Sobota air quality data? Check for missing or odd readings.",
            "Should I bike or drive in Murska Sobota, and what hour has the lightest traffic?",
            "Compare air quality and bike sharing between Murska Sobota and Cluj Napoca.",
            "Which districts and settlements in Murska Sobota are covered?",
            "Where can I find free ClujBike bicycles right now?",
        ],
        "city_moms": "Murska Sobota (Slovenia)",
        "city_cluj": "Cluj Napoca (Romania)",
        "style_light": "Light Street Map",
        "style_dark": "Dark Map",
        "refresh": "🔄 Refresh",
        "hide_chat": "💬 Hide Chat",
        "ask_aims": "💬 Ask A.I.M.S",
        "loading_map": "Loading live hazard map from DS2 Connector for {city}...",
        "na": "N/A",
        "metric_avg_pm10": "Average PM10",
        "metric_sensors": "Active Air Sensors",
        "metric_counters": "Traffic Counters",
        "metric_latest_pm10": "Latest PM10",
        "metric_stations": "Live ClujBike Stations",
        "metric_free_bikes_now": "Free Bikes Right Now",
        "layer_both": "Air + Traffic Roads",
        "layer_traffic": "Traffic Roads Only",
        "layer_air": "Air Hazard Only",
        "legend_both": ["Red area / road: High PM10 or Heavy traffic", "Orange area / road: Medium PM10 or Moderate traffic", "Green area / road: Safe PM10 or Light traffic"],
        "legend_traffic": ["Red road: Heavy traffic (55+ vehicles/hr)", "Orange road: Moderate traffic (25 to 54 vehicles/hr)", "Green road: Light traffic (under 25 vehicles/hr)"],
        "legend_air": ["Red: High PM10 (above EU 50 µg/m³)", "Orange: Medium PM10 (above WHO 45 µg/m³)", "Green: Low PM10 (within WHO limit)"],
        "legend_bikes": ["Green dot: 5+ free bikes", "Amber dot: 1 to 4 free bikes", "Red dot: No free bikes"],
        "caption_moms": "Hover over any shaded district, colored traffic road, or sensor dot for live readings. Data source: DS2 Connector ({sources}).",
        "caption_cluj": "Click any station dot or label on the map to open its live details on the right. Data source: DS2 Connector ({sources}).",
        "know_your_air": "Know Your Air",
        "what_to_do": "What To Do Right Now",
        "high_title": "High Air Pollution",
        "high_detail": "Above the EU daily limit of 50 µg/m³.",
        "high_tips": [
            "Limit heavy outdoor exercise inside red shaded areas.",
            "Sensitive groups (children, older adults, asthma) should stay indoors or wear a mask outside.",
            "Keep windows closed during busy traffic hours.",
            "Choose greener areas or quieter hours for cycling.",
        ],
        "moderate_title": "Moderate Air Quality",
        "moderate_detail": "Above the WHO guideline of 45 µg/m³.",
        "moderate_tips": [
            "Light walking and commuting are fine for most people.",
            "Sensitive groups should avoid long stays in amber or red zones.",
            "Plan cycling during quieter traffic hours.",
        ],
        "good_title": "Good Air Quality",
        "good_detail": "Within the safe WHO guideline of 45 µg/m³.",
        "good_tips": [
            "Great conditions for walking, cycling, and outdoor activities.",
            "Enjoy Murska Sobota bike sharing stations across green zones.",
        ],
        "no_pm10_title": "No recent PM10 reading",
        "no_pm10_detail": "The DS2 Connector is not returning a PM10 value right now.",
        "bike_details": "Bike Station Details",
        "selected_station": "Selected station",
        "station_inactive": "Station currently inactive",
        "bikes_plenty": "Plenty of bikes available ({n} ready)",
        "bikes_low": "Low availability ({n} left)",
        "bikes_none": "No free bikes right now",
        "free_bikes": "Free Bikes",
        "free_docks": "Free Docks",
        "docks_progress": "{b} of {t} docks have bikes",
        "station_id": "Station ID",
        "total_capacity": "Total Capacity",
        "docks_unit": "docks",
        "out_of_service": "Out of Service Docks",
        "status": "Status",
        "active": "Active",
        "inactive": "Inactive",
        "click_station": "Click any station on the map to inspect its live availability.",
        "drawer_kicker": "ASK A.I.M.S · AIR IN MY STREET",
        "close_drawer": "Close chat drawer",
        "drawer_hero": "Ask about air quality, shaded districts, traffic roads, or bike stations while viewing the map.",
        "drawer_input_label": "Ask A.I.M.S something",
        "drawer_placeholder": "Ask A.I.M.S something...",
        "send": "SEND",
        "drawer_caption": "Live answers powered by DS2 Connector APIs and Gemini.",
    },
    "sl": {
        "map_unavailable": "DS2 Connector trenutno nima podatkov za zemljevid tega mesta, zato je zemljevid skrit namesto izmišljenih številk.",
        "hero_badge": "DS2 pilotni podatki v živo · Slovenija in Romunija",
        "hero_sub": "Preprosti vsakdanji odgovori in interaktivni zemljevid onesnaženosti zraka v živo, neposredno iz pilotnih podatkov DS2 Connector za Mursko Soboto in Cluj Napoco.",
        "sidebar_tagline": "Air In My Street · Ekipa 2 + 1",
        "lang_label": "Jezik odgovorov",
        "lang_help": "Kadar koli preklopite, da se celotna stran in pogovor prevedeta v angleščino, slovenščino, romunščino ali grščino.",
        "new_conversation": "Nov pogovor",
        "quick_prompts": "Hitra vprašanja",
        "connector_status": "DS2 Connector ({n} od {total} v živo)",
        "translating": "Prevajam pogovor v jezik {lang}...",
        "tab_chat": "💬 Vprašaj Air In My Street",
        "tab_map": "🗺️ Zemljevid onesnaženosti v živo",
        "map_tab_name": "Zemljevid onesnaženosti v živo",
        "welcome_title": "Kaj bi radi izvedeli o svoji soseski?",
        "welcome_body": "Izberite začetno kartico spodaj, vpišite svoje vprašanje ali odprite zavihek <strong>{map}</strong> za pregled obarvanih četrti, prometnih cest in postaj za izposojo koles.",
        "chat_placeholder": "Vprašajte o kakovosti zraka, prometu, postajah za kolesa ali primerjajte mesti...",
        "checking": "Preverjam podatke DS2 Connector v živo...",
        "error_reach": "Žal trenutno ne morem dostopati do podatkov:",
        "starter_titles": ["🌬️ Preveri kakovost zraka v živo", "🔍 Preveri zanesljivost podatkov", "🚲 Načrtuj čisto pot", "🌍 Primerjaj Slovenijo in Romunijo"],
        "samples": [
            "Kakšen je zrak v Murski Soboti trenutno? Je varno iti ven?",
            "Ali lahko zaupam podatkom o kakovosti zraka v Murski Soboti? Preveri manjkajoče ali nenavadne meritve.",
            "Naj se v Murski Soboti vozim s kolesom ali z avtom, in ob kateri uri je promet najmanjši?",
            "Primerjaj kakovost zraka in izposojo koles med Mursko Soboto in Cluj Napoco.",
            "Katere četrti in naselja v Murski Soboti so zajeti?",
            "Kje lahko trenutno najdem prosta kolesa ClujBike?",
        ],
        "city_moms": "Murska Sobota (Slovenija)",
        "city_cluj": "Cluj Napoca (Romunija)",
        "style_light": "Svetel ulični zemljevid",
        "style_dark": "Temen zemljevid",
        "refresh": "🔄 Osveži",
        "hide_chat": "💬 Skrij klepet",
        "ask_aims": "💬 Vprašaj A.I.M.S",
        "loading_map": "Nalagam zemljevid onesnaženosti iz DS2 Connector za {city}...",
        "na": "Ni podatka",
        "metric_avg_pm10": "Povprečni PM10",
        "metric_sensors": "Aktivni senzorji zraka",
        "metric_counters": "Števci prometa",
        "metric_latest_pm10": "Zadnji PM10",
        "metric_stations": "Postaje ClujBike v živo",
        "metric_free_bikes_now": "Prosta kolesa zdaj",
        "layer_both": "Zrak + prometne ceste",
        "layer_traffic": "Samo prometne ceste",
        "layer_air": "Samo onesnaženost zraka",
        "legend_both": ["Rdeče območje / cesta: visok PM10 ali gost promet", "Oranžno območje / cesta: srednji PM10 ali zmeren promet", "Zeleno območje / cesta: varen PM10 ali redek promet"],
        "legend_traffic": ["Rdeča cesta: gost promet (55+ vozil/h)", "Oranžna cesta: zmeren promet (25 do 54 vozil/h)", "Zelena cesta: redek promet (manj kot 25 vozil/h)"],
        "legend_air": ["Rdeče: visok PM10 (nad mejo EU 50 µg/m³)", "Oranžno: srednji PM10 (nad smernico SZO 45 µg/m³)", "Zeleno: nizek PM10 (znotraj meje SZO)"],
        "legend_bikes": ["Zelena pika: 5+ prostih koles", "Oranžna pika: 1 do 4 prosta kolesa", "Rdeča pika: ni prostih koles"],
        "caption_moms": "Z miško pojdite nad obarvano četrt, barvno cesto ali piko senzorja za meritve v živo. Vir podatkov: DS2 Connector ({sources}).",
        "caption_cluj": "Kliknite piko ali oznako postaje na zemljevidu, da se na desni odprejo podrobnosti v živo. Vir podatkov: DS2 Connector ({sources}).",
        "know_your_air": "Poznaj svoj zrak",
        "what_to_do": "Kaj storiti zdaj",
        "high_title": "Visoko onesnaženje zraka",
        "high_detail": "Nad dnevno mejo EU 50 µg/m³.",
        "high_tips": [
            "Omejite naporno vadbo na prostem v rdeče obarvanih območjih.",
            "Občutljive skupine (otroci, starejši, astmatiki) naj ostanejo v zaprtih prostorih ali zunaj nosijo masko.",
            "V času gostega prometa imejte okna zaprta.",
            "Za kolesarjenje izberite bolj zelena območja ali mirnejše ure.",
        ],
        "moderate_title": "Zmerna kakovost zraka",
        "moderate_detail": "Nad smernico SZO 45 µg/m³.",
        "moderate_tips": [
            "Lahka hoja in vožnja na delo sta za večino ljudi v redu.",
            "Občutljive skupine naj se izogibajo daljšemu zadrževanju v oranžnih ali rdečih območjih.",
            "Kolesarjenje načrtujte v urah z manj prometa.",
        ],
        "good_title": "Dobra kakovost zraka",
        "good_detail": "Znotraj varne smernice SZO 45 µg/m³.",
        "good_tips": [
            "Odlični pogoji za hojo, kolesarjenje in dejavnosti na prostem.",
            "Uživajte v postajah za izposojo koles v Murski Soboti po zelenih območjih.",
        ],
        "no_pm10_title": "Ni nedavne meritve PM10",
        "no_pm10_detail": "DS2 Connector trenutno ne vrača vrednosti PM10.",
        "bike_details": "Podrobnosti postaje za kolesa",
        "selected_station": "Izbrana postaja",
        "station_inactive": "Postaja trenutno ni aktivna",
        "bikes_plenty": "Veliko prostih koles ({n} na voljo)",
        "bikes_low": "Malo prostih koles (še {n})",
        "bikes_none": "Trenutno ni prostih koles",
        "free_bikes": "Kolesa",
        "free_docks": "Stojala",
        "docks_progress": "{b} od {t} stojal ima kolo",
        "station_id": "ID postaje",
        "total_capacity": "Skupna zmogljivost",
        "docks_unit": "stojal",
        "out_of_service": "Stojala izven uporabe",
        "status": "Stanje",
        "active": "Aktivna",
        "inactive": "Neaktivna",
        "click_station": "Kliknite katero koli postajo na zemljevidu za pregled razpoložljivosti v živo.",
        "drawer_kicker": "VPRAŠAJ A.I.M.S · AIR IN MY STREET",
        "close_drawer": "Zapri klepet",
        "drawer_hero": "Med ogledom zemljevida vprašajte o kakovosti zraka, obarvanih četrtih, prometnih cestah ali postajah za kolesa.",
        "drawer_input_label": "Vprašajte A.I.M.S",
        "drawer_placeholder": "Vprašajte A.I.M.S karkoli...",
        "send": "POŠLJI",
        "drawer_caption": "Odgovori v živo s pomočjo DS2 Connector API in Gemini.",
    },
    "ro": {
        "map_unavailable": "DS2 Connector nu are acum date de hartă pentru acest oraș, așa că harta este ascunsă în loc să afișeze cifre inventate.",
        "hero_badge": "Date pilot DS2 în timp real · Slovenia și România",
        "hero_sub": "Răspunsuri simple pentru fiecare zi și o hartă interactivă a poluării aerului în timp real, alimentate direct de datele pilot DS2 Connector pentru Murska Sobota și Cluj Napoca.",
        "sidebar_tagline": "Air In My Street · Echipa 2 + 1",
        "lang_label": "Limba răspunsurilor",
        "lang_help": "Schimbați oricând pentru a traduce întreaga pagină și conversația în engleză, slovenă, română sau greacă.",
        "new_conversation": "Conversație nouă",
        "quick_prompts": "Întrebări rapide",
        "connector_status": "DS2 Connector ({n} din {total} active)",
        "translating": "Traduc conversația în {lang}...",
        "tab_chat": "💬 Întreabă Air In My Street",
        "tab_map": "🗺️ Harta poluării în timp real",
        "map_tab_name": "Harta poluării în timp real",
        "welcome_title": "Ce ați dori să aflați despre cartierul dumneavoastră?",
        "welcome_body": "Alegeți un card de mai jos, scrieți propria întrebare sau deschideți fila <strong>{map}</strong> pentru a explora cartierele colorate, drumurile cu trafic și stațiile de biciclete.",
        "chat_placeholder": "Întrebați despre calitatea aerului, trafic, stații de biciclete sau comparați orașele...",
        "checking": "Verific datele DS2 Connector în timp real...",
        "error_reach": "Ne pare rău, nu pot accesa datele acum:",
        "starter_titles": ["🌬️ Verifică aerul în timp real", "🔍 Verifică calitatea datelor", "🚲 Planifică un traseu curat", "🌍 Compară Slovenia și România"],
        "samples": [
            "Cum este aerul în Murska Sobota acum? Este sigur să ies afară?",
            "Pot avea încredere în datele despre calitatea aerului din Murska Sobota? Verifică citirile lipsă sau ciudate.",
            "Ar trebui să merg cu bicicleta sau cu mașina în Murska Sobota și la ce oră este traficul cel mai redus?",
            "Compară calitatea aerului și bicicletele partajate între Murska Sobota și Cluj Napoca.",
            "Ce cartiere și localități din Murska Sobota sunt acoperite?",
            "Unde găsesc biciclete ClujBike libere chiar acum?",
        ],
        "city_moms": "Murska Sobota (Slovenia)",
        "city_cluj": "Cluj Napoca (România)",
        "style_light": "Hartă stradală deschisă",
        "style_dark": "Hartă întunecată",
        "refresh": "🔄 Reîmprospătează",
        "hide_chat": "💬 Ascunde",
        "ask_aims": "💬 Întreabă A.I.M.S",
        "loading_map": "Încarc harta poluării din DS2 Connector pentru {city}...",
        "na": "Indisponibil",
        "metric_avg_pm10": "PM10 mediu",
        "metric_sensors": "Senzori de aer activi",
        "metric_counters": "Contoare de trafic",
        "metric_latest_pm10": "Ultimul PM10",
        "metric_stations": "Stații ClujBike active",
        "metric_free_bikes_now": "Biciclete libere acum",
        "layer_both": "Aer + drumuri cu trafic",
        "layer_traffic": "Doar drumuri cu trafic",
        "layer_air": "Doar poluarea aerului",
        "legend_both": ["Zonă / drum roșu: PM10 ridicat sau trafic intens", "Zonă / drum portocaliu: PM10 mediu sau trafic moderat", "Zonă / drum verde: PM10 sigur sau trafic redus"],
        "legend_traffic": ["Drum roșu: trafic intens (55+ vehicule/oră)", "Drum portocaliu: trafic moderat (25 până la 54 vehicule/oră)", "Drum verde: trafic redus (sub 25 vehicule/oră)"],
        "legend_air": ["Roșu: PM10 ridicat (peste limita UE de 50 µg/m³)", "Portocaliu: PM10 mediu (peste ghidul OMS de 45 µg/m³)", "Verde: PM10 scăzut (în limita OMS)"],
        "legend_bikes": ["Punct verde: 5+ biciclete libere", "Punct portocaliu: 1 până la 4 biciclete libere", "Punct roșu: nicio bicicletă liberă"],
        "caption_moms": "Treceți cursorul peste orice cartier colorat, drum cu trafic sau senzor pentru citiri în timp real. Sursa datelor: DS2 Connector ({sources}).",
        "caption_cluj": "Faceți clic pe orice punct sau etichetă de stație pentru a deschide detaliile în dreapta. Sursa datelor: DS2 Connector ({sources}).",
        "know_your_air": "Cunoaște aerul tău",
        "what_to_do": "Ce să faceți acum",
        "high_title": "Poluare ridicată a aerului",
        "high_detail": "Peste limita zilnică UE de 50 µg/m³.",
        "high_tips": [
            "Limitați efortul fizic intens în aer liber în zonele roșii.",
            "Grupurile sensibile (copii, vârstnici, persoane cu astm) ar trebui să stea în casă sau să poarte mască afară.",
            "Țineți ferestrele închise în orele de trafic intens.",
            "Alegeți zone mai verzi sau ore mai liniștite pentru mersul cu bicicleta.",
        ],
        "moderate_title": "Calitate moderată a aerului",
        "moderate_detail": "Peste ghidul OMS de 45 µg/m³.",
        "moderate_tips": [
            "Plimbările ușoare și naveta sunt în regulă pentru majoritatea oamenilor.",
            "Grupurile sensibile ar trebui să evite șederile lungi în zonele portocalii sau roșii.",
            "Planificați mersul cu bicicleta în orele cu trafic redus.",
        ],
        "good_title": "Calitate bună a aerului",
        "good_detail": "În limita sigură a ghidului OMS de 45 µg/m³.",
        "good_tips": [
            "Condiții excelente pentru mers pe jos, ciclism și activități în aer liber.",
            "Bucurați vă de stațiile de biciclete din Murska Sobota în zonele verzi.",
        ],
        "no_pm10_title": "Nicio citire PM10 recentă",
        "no_pm10_detail": "DS2 Connector nu returnează acum o valoare PM10.",
        "bike_details": "Detalii stație de biciclete",
        "selected_station": "Stație selectată",
        "station_inactive": "Stație momentan inactivă",
        "bikes_plenty": "Multe biciclete disponibile ({n} gata)",
        "bikes_low": "Disponibilitate redusă (au mai rămas {n})",
        "bikes_none": "Nicio bicicletă liberă acum",
        "free_bikes": "Biciclete",
        "free_docks": "Locuri",
        "docks_progress": "{b} din {t} locuri au biciclete",
        "station_id": "ID stație",
        "total_capacity": "Capacitate totală",
        "docks_unit": "locuri",
        "out_of_service": "Locuri defecte",
        "status": "Stare",
        "active": "Activă",
        "inactive": "Inactivă",
        "click_station": "Faceți clic pe orice stație de pe hartă pentru a vedea disponibilitatea în timp real.",
        "drawer_kicker": "ÎNTREABĂ A.I.M.S · AIR IN MY STREET",
        "close_drawer": "Închide chatul",
        "drawer_hero": "Întrebați despre calitatea aerului, cartierele colorate, drumurile cu trafic sau stațiile de biciclete în timp ce priviți harta.",
        "drawer_input_label": "Întreabă A.I.M.S",
        "drawer_placeholder": "Întreabă A.I.M.S orice...",
        "send": "TRIMITE",
        "drawer_caption": "Răspunsuri în timp real cu ajutorul API DS2 Connector și Gemini.",
    },
    "el": {
        "map_unavailable": "Το DS2 Connector δεν έχει αυτή τη στιγμή δεδομένα χάρτη για αυτή την πόλη, οπότε ο χάρτης αποκρύπτεται αντί να δείξει επινοημένους αριθμούς.",
        "hero_badge": "Πιλοτικά δεδομένα DS2 σε πραγματικό χρόνο · Σλοβενία και Ρουμανία",
        "hero_sub": "Απλές καθημερινές απαντήσεις και διαδραστικός χάρτης ρύπανσης αέρα σε πραγματικό χρόνο, απευθείας από τα πιλοτικά δεδομένα του DS2 Connector για τη Murska Sobota και το Cluj Napoca.",
        "sidebar_tagline": "Air In My Street · Ομάδα 2 + 1",
        "lang_label": "Γλώσσα απαντήσεων",
        "lang_help": "Αλλάξτε όποτε θέλετε για να μεταφραστεί όλη η σελίδα και η συνομιλία στα αγγλικά, σλοβενικά, ρουμανικά ή ελληνικά.",
        "new_conversation": "Νέα συνομιλία",
        "quick_prompts": "Γρήγορες ερωτήσεις",
        "connector_status": "DS2 Connector ({n} από {total} ενεργά)",
        "translating": "Μετάφραση συνομιλίας σε {lang}...",
        "tab_chat": "💬 Ρωτήστε το Air In My Street",
        "tab_map": "🗺️ Χάρτης ρύπανσης σε πραγματικό χρόνο",
        "map_tab_name": "Χάρτης ρύπανσης σε πραγματικό χρόνο",
        "welcome_title": "Τι θα θέλατε να μάθετε για τη γειτονιά σας;",
        "welcome_body": "Διαλέξτε μια κάρτα παρακάτω, γράψτε τη δική σας ερώτηση ή ανοίξτε την καρτέλα <strong>{map}</strong> για να εξερευνήσετε χρωματισμένες συνοικίες, δρόμους με κίνηση και σταθμούς ποδηλάτων.",
        "chat_placeholder": "Ρωτήστε για την ποιότητα του αέρα, την κίνηση, τους σταθμούς ποδηλάτων ή συγκρίνετε πόλεις...",
        "checking": "Έλεγχος ζωντανών δεδομένων DS2 Connector...",
        "error_reach": "Λυπούμαστε, δεν είναι δυνατή η πρόσβαση στα δεδομένα αυτή τη στιγμή:",
        "starter_titles": ["🌬️ Έλεγχος αέρα τώρα", "🔍 Έλεγχος ποιότητας δεδομένων", "🚲 Καθαρή διαδρομή", "🌍 Σύγκριση Σλοβενίας και Ρουμανίας"],
        "samples": [
            "Πώς είναι ο αέρας στη Murska Sobota αυτή τη στιγμή; Είναι ασφαλές να βγω έξω;",
            "Μπορώ να εμπιστευτώ τα δεδομένα ποιότητας αέρα της Murska Sobota; Έλεγξε για ελλιπείς ή παράξενες μετρήσεις.",
            "Να πάω με ποδήλατο ή με αυτοκίνητο στη Murska Sobota, και ποια ώρα έχει τη λιγότερη κίνηση;",
            "Σύγκρινε την ποιότητα του αέρα και τα κοινόχρηστα ποδήλατα μεταξύ Murska Sobota και Cluj Napoca.",
            "Ποιες συνοικίες και οικισμοί της Murska Sobota καλύπτονται;",
            "Πού μπορώ να βρω ελεύθερα ποδήλατα ClujBike αυτή τη στιγμή;",
        ],
        "city_moms": "Murska Sobota (Σλοβενία)",
        "city_cluj": "Cluj Napoca (Ρουμανία)",
        "style_light": "Φωτεινός οδικός χάρτης",
        "style_dark": "Σκοτεινός χάρτης",
        "refresh": "🔄 Ανανέωση",
        "hide_chat": "💬 Απόκρυψη",
        "ask_aims": "💬 Ρωτήστε το A.I.M.S",
        "loading_map": "Φόρτωση χάρτη ρύπανσης από το DS2 Connector για {city}...",
        "na": "Μ/Δ",
        "metric_avg_pm10": "Μέσο PM10",
        "metric_sensors": "Ενεργοί αισθητήρες αέρα",
        "metric_counters": "Μετρητές κίνησης",
        "metric_latest_pm10": "Τελευταίο PM10",
        "metric_stations": "Ενεργοί σταθμοί ClujBike",
        "metric_free_bikes_now": "Ελεύθερα ποδήλατα τώρα",
        "layer_both": "Αέρας + δρόμοι κίνησης",
        "layer_traffic": "Μόνο δρόμοι κίνησης",
        "layer_air": "Μόνο ρύπανση αέρα",
        "legend_both": ["Κόκκινη περιοχή / δρόμος: υψηλό PM10 ή βαριά κίνηση", "Πορτοκαλί περιοχή / δρόμος: μέτριο PM10 ή μέτρια κίνηση", "Πράσινη περιοχή / δρόμος: ασφαλές PM10 ή ελαφριά κίνηση"],
        "legend_traffic": ["Κόκκινος δρόμος: βαριά κίνηση (55+ οχήματα/ώρα)", "Πορτοκαλί δρόμος: μέτρια κίνηση (25 έως 54 οχήματα/ώρα)", "Πράσινος δρόμος: ελαφριά κίνηση (κάτω από 25 οχήματα/ώρα)"],
        "legend_air": ["Κόκκινο: υψηλό PM10 (πάνω από το όριο ΕΕ 50 µg/m³)", "Πορτοκαλί: μέτριο PM10 (πάνω από την οδηγία ΠΟΥ 45 µg/m³)", "Πράσινο: χαμηλό PM10 (εντός ορίου ΠΟΥ)"],
        "legend_bikes": ["Πράσινη κουκκίδα: 5+ ελεύθερα ποδήλατα", "Πορτοκαλί κουκκίδα: 1 έως 4 ελεύθερα ποδήλατα", "Κόκκινη κουκκίδα: κανένα ελεύθερο ποδήλατο"],
        "caption_moms": "Περάστε τον δείκτη πάνω από οποιαδήποτε χρωματισμένη συνοικία, δρόμο ή αισθητήρα για ζωντανές μετρήσεις. Πηγή δεδομένων: DS2 Connector ({sources}).",
        "caption_cluj": "Κάντε κλικ σε οποιαδήποτε κουκκίδα ή ετικέτα σταθμού για να δείτε δεξιά τις ζωντανές λεπτομέρειες. Πηγή δεδομένων: DS2 Connector ({sources}).",
        "know_your_air": "Γνωρίστε τον αέρα σας",
        "what_to_do": "Τι να κάνετε τώρα",
        "high_title": "Υψηλή ρύπανση αέρα",
        "high_detail": "Πάνω από το ημερήσιο όριο της ΕΕ των 50 µg/m³.",
        "high_tips": [
            "Περιορίστε την έντονη άσκηση σε εξωτερικούς χώρους στις κόκκινες περιοχές.",
            "Οι ευαίσθητες ομάδες (παιδιά, ηλικιωμένοι, άτομα με άσθμα) καλό είναι να μένουν μέσα ή να φορούν μάσκα έξω.",
            "Κρατήστε τα παράθυρα κλειστά τις ώρες αιχμής.",
            "Επιλέξτε πιο πράσινες περιοχές ή πιο ήσυχες ώρες για ποδήλατο.",
        ],
        "moderate_title": "Μέτρια ποιότητα αέρα",
        "moderate_detail": "Πάνω από την οδηγία του ΠΟΥ των 45 µg/m³.",
        "moderate_tips": [
            "Το ελαφρύ περπάτημα και οι μετακινήσεις είναι εντάξει για τους περισσότερους.",
            "Οι ευαίσθητες ομάδες καλό είναι να αποφεύγουν τη μακρά παραμονή σε πορτοκαλί ή κόκκινες ζώνες.",
            "Προγραμματίστε το ποδήλατο σε ώρες με λιγότερη κίνηση.",
        ],
        "good_title": "Καλή ποιότητα αέρα",
        "good_detail": "Εντός της ασφαλούς οδηγίας του ΠΟΥ των 45 µg/m³.",
        "good_tips": [
            "Εξαιρετικές συνθήκες για περπάτημα, ποδήλατο και υπαίθριες δραστηριότητες.",
            "Απολαύστε τους σταθμούς κοινόχρηστων ποδηλάτων της Murska Sobota στις πράσινες ζώνες.",
        ],
        "no_pm10_title": "Καμία πρόσφατη μέτρηση PM10",
        "no_pm10_detail": "Το DS2 Connector δεν επιστρέφει τώρα τιμή PM10.",
        "bike_details": "Λεπτομέρειες σταθμού ποδηλάτων",
        "selected_station": "Επιλεγμένος σταθμός",
        "station_inactive": "Ο σταθμός είναι προσωρινά ανενεργός",
        "bikes_plenty": "Πολλά διαθέσιμα ποδήλατα ({n} έτοιμα)",
        "bikes_low": "Λίγα διαθέσιμα (απομένουν {n})",
        "bikes_none": "Κανένα ελεύθερο ποδήλατο αυτή τη στιγμή",
        "free_bikes": "Ποδήλατα",
        "free_docks": "Θέσεις",
        "docks_progress": "{b} από {t} θέσεις έχουν ποδήλατο",
        "station_id": "Κωδικός σταθμού",
        "total_capacity": "Συνολική χωρητικότητα",
        "docks_unit": "θέσεις",
        "out_of_service": "Θέσεις εκτός λειτουργίας",
        "status": "Κατάσταση",
        "active": "Ενεργός",
        "inactive": "Ανενεργός",
        "click_station": "Κάντε κλικ σε οποιονδήποτε σταθμό στον χάρτη για να δείτε τη διαθεσιμότητα σε πραγματικό χρόνο.",
        "drawer_kicker": "ΡΩΤΗΣΤΕ ΤΟ A.I.M.S · AIR IN MY STREET",
        "close_drawer": "Κλείσιμο συνομιλίας",
        "drawer_hero": "Ρωτήστε για την ποιότητα του αέρα, τις χρωματισμένες συνοικίες, τους δρόμους με κίνηση ή τους σταθμούς ποδηλάτων ενώ βλέπετε τον χάρτη.",
        "drawer_input_label": "Ρωτήστε το A.I.M.S",
        "drawer_placeholder": "Ρωτήστε το A.I.M.S οτιδήποτε...",
        "send": "ΑΠΟΣΤΟΛΗ",
        "drawer_caption": "Ζωντανές απαντήσεις μέσω των API του DS2 Connector και του Gemini.",
    },
}

# Which UI_STRINGS block each dropdown choice uses.
LANGUAGE_CODES = {
    "Auto": "en",
    "English": "en",
    "Slovenian (Slovenščina)": "sl",
    "Romanian (Română)": "ro",
    "Greek (Ελληνικά)": "el",
}

# English questions stay as SAMPLE_QUESTIONS: DEMO_SCRIPT.md clicks these exact texts.
SAMPLE_QUESTIONS = UI_STRINGS["en"]["samples"]

LANGUAGES = list(LANGUAGE_CODES.keys())


def t(key: str):
    """Return the UI text for `key` in the language picked in the sidebar (English if missing)."""
    code = LANGUAGE_CODES.get(st.session_state.get("ui_language", "Auto"), "en")
    return UI_STRINGS[code].get(key, UI_STRINGS["en"][key])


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


def _render_legend(labels: list[str], colors: list[str]) -> None:
    """Show colored legend pills (labels come from UI_STRINGS, colors match the map layers)."""
    pills = "".join(
        f'<span class="legend-pill" style="background:{color};">{label}</span>' for label, color in zip(labels, colors)
    )
    st.markdown(pills, unsafe_allow_html=True)


def _submit_question(prompt: str, language: str) -> None:
    """Send a question to A.I.M.S and store both user and assistant messages in shared state."""
    st.session_state.messages.append({"role": "user", "content": prompt, "original_content": prompt})
    with st.spinner(t("checking")):
        try:
            agent = _get_agent()
            result = agent.ask(prompt, language=language)
            answer = result["text"]
            tools_used = result["tools_used"]
            model_used = result["model"]
        except Exception as exc:
            answer = f"{t('error_reach')} `{exc}`"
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
            f"<div class='chat-drawer-kicker'>{t('drawer_kicker')}</div>",
            unsafe_allow_html=True,
        )
    with hdr_right:
        if st.button("✕", key=f"{key_prefix}_close_drawer", help=t("close_drawer"), use_container_width=True):
            st.session_state.map_chat_open = False
            st.rerun()

    chat_box = st.container(height=470, border=True)
    with chat_box:
        if not st.session_state.messages:
            st.markdown(
                f"""
                <div class="drawer-hero">
                    <div style="margin-bottom:0.85rem;">{_logo_img(size=72, radius=999)}</div>
                    <p style="font-size:0.9rem; opacity:0.8; margin:0; line-height:1.5;">
                        {t("drawer_hero")}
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
                t("drawer_input_label"),
                placeholder=t("drawer_placeholder"),
                label_visibility="collapsed",
            )
        with c_btn:
            sent = st.form_submit_button(t("send"), use_container_width=True)
        if sent and q.strip():
            _submit_question(q.strip(), language)
            st.rerun()
    st.caption(t("drawer_caption"))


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
                <div style="font-size:0.78rem; opacity:0.75;">{t("sidebar_tagline")}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # The fixed key keeps the choice when the label itself changes language.
    language = st.selectbox(
        t("lang_label"),
        LANGUAGES,
        index=0,
        key="ui_language",
        help=t("lang_help"),
    )

    if st.button(t("new_conversation"), key="new_conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.translation_cache = {}
        if "agent" in st.session_state:
            st.session_state.agent.reset()
        st.rerun()

    st.divider()
    st.markdown(f"#### {t('quick_prompts')}")
    for idx, q in enumerate(t("samples")):
        if st.button(q, key=f"sample_{idx}", use_container_width=True):
            st.session_state.pending_prompt = q

    st.divider()
    status = connector.dataset_status()
    connected = sum(1 for ok in status.values() if ok)
    with st.expander("🟢 " + t("connector_status").format(n=connected, total=len(status)), expanded=False):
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
            with st.spinner(t("translating").format(lang=language)):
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
        <span class="hero-badge">{t("hero_badge")}</span>
        <div style="display:flex; align-items:center; gap:0.9rem; margin-bottom:0.35rem;">
            {_logo_img(size=44, radius=12)}
            <p class="hero-title" style="margin:0;">A.I.M.S · Air In My Street</p>
        </div>
        <p class="hero-sub">{t("hero_sub")}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_chat, tab_map = st.tabs([t("tab_chat"), t("tab_map")])

# ---------- Tab 1: Chat ----------
with tab_chat:
    if not st.session_state.messages:
        st.markdown(
            f"""
            <div class="welcome-box">
                <h4 style="margin:0 0 0.35rem 0;">{t("welcome_title")}</h4>
                <p style="margin:0; opacity:0.82; font-size:0.92rem;">
                    {t("welcome_body").format(map=t("map_tab_name"))}
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        r1c1, r1c2 = st.columns(2, gap="small")
        r2c1, r2c2 = st.columns(2, gap="small")
        grid_cols = [r1c1, r1c2, r2c1, r2c2]
        for idx, (col, (title, q_text)) in enumerate(zip(grid_cols, zip(t("starter_titles"), t("samples")))):
            with col:
                if st.button(f"{title}\n\n{q_text}", key=f"starter_card_{idx}", use_container_width=True):
                    st.session_state.pending_prompt = q_text
                    st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                _render_tool_badges(msg.get("tools_used", []), msg.get("model_used", ""))

    user_input = st.chat_input(t("chat_placeholder"))
    prompt = user_input or st.session_state.pending_prompt
    if st.session_state.pending_prompt:
        st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt, "original_content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner(t("checking")):
                try:
                    agent = _get_agent()
                    result = agent.ask(prompt, language=language)
                    answer = result["text"]
                    tools_used = result["tools_used"]
                    model_used = result["model"]
                except Exception as exc:
                    answer = f"{t('error_reach')} `{exc}`"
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
        # Options are fixed codes; format_func shows them in the chosen language.
        map_city = st.radio(
            "Choose pilot city",
            ["moms", "cluj"],
            format_func=lambda c: t(f"city_{c}"),
            horizontal=True,
            key="map_city",
            label_visibility="collapsed",
        )
    with col_style:
        map_theme = st.radio(
            "Map style",
            ["light", "dark"],
            format_func=lambda c: t(f"style_{c}"),
            horizontal=True,
            key="map_theme",
            label_visibility="collapsed",
        )
    with col_refresh:
        if st.button(t("refresh"), key="refresh_map", use_container_width=True):
            _cached_map_data.clear()
            st.rerun()
    with col_chat_btn:
        chat_btn_label = t("hide_chat") if st.session_state.map_chat_open else t("ask_aims")
        if st.button(chat_btn_label, key="toggle_map_chat", use_container_width=True):
            st.session_state.map_chat_open = not st.session_state.map_chat_open
            st.rerun()

    basemap_url = (
        "https://tiles.openfreemap.org/styles/liberty"
        if map_theme == "light"
        else "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"
    )

    city_key = "cluj" if map_city == "cluj" else "murska sobota"
    with st.spinner(t("loading_map").format(city=t(f"city_{map_city}"))):
        try:
            mdata = _cached_map_data(city_key)
        except Exception:
            mdata = None
    if not mdata:
        # Never guess numbers: if the Connector gives nothing, say so and skip the map.
        st.warning(t("map_unavailable"))
        st.stop()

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
        c1.metric(t("metric_avg_pm10"), f"{pm10_val} µg/m³" if pm10_val is not None else t("na"))
        c2.metric(t("metric_sensors"), mdata.get("sensor_count", 0))
        c3.metric(t("metric_counters"), mdata.get("counter_count", 0))

        layer_mode = st.radio(
            "Visible layers",
            ["both", "traffic", "air"],
            format_func=lambda c: t(f"layer_{c}"),
            horizontal=True,
            key="layer_mode",
            label_visibility="collapsed",
        )
        show_air = layer_mode != "traffic"
        show_traffic = layer_mode != "air"

        if show_air and show_traffic:
            _render_legend(t("legend_both"), ["#dc2626", "#f59e0b", "#16a34a"])
        elif show_traffic:
            _render_legend(t("legend_traffic"), ["#dc2626", "#f59e0b", "#16a34a"])
        else:
            _render_legend(t("legend_air"), ["#dc2626", "#f59e0b", "#10b981"])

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
                t("caption_moms").format(
                    sources="MOMS Air quality measurements v2, MOMS Traffic count v2, MOMS Get Geo, MOMS City Districts, MOMS Streets"
                )
            )

        with col_guide:
            st.markdown(f"#### {t('know_your_air')}")
            if pm10_val is None:
                st.info(f"**{t('no_pm10_title')}**\n\n{t('no_pm10_detail')}")
            else:
                if pm10_val > 50:
                    level, show = "high", st.error
                elif pm10_val > 45:
                    level, show = "moderate", st.warning
                else:
                    level, show = "good", st.success
                show(f"**{t(level + '_title')} ({pm10_val} µg/m³)**\n\n{t(level + '_detail')}")
                tips = "\n".join(f"* {tip}" for tip in t(level + "_tips"))
                st.markdown(f"**{t('what_to_do')}**\n{tips}")
        if col_drawer is not None:
            with col_drawer:
                _render_side_chat("moms_map", language)
    else:
        c1, c2, c3 = st.columns(3)
        pm10_val = mdata.get("pm10_latest")
        c1.metric(t("metric_latest_pm10"), f"{pm10_val} µg/m³" if pm10_val is not None else t("na"))
        c2.metric(t("metric_stations"), mdata.get("active_stations", 0))
        c3.metric(t("metric_free_bikes_now"), mdata.get("total_free_bikes", 0))

        _render_legend(t("legend_bikes"), ["#10b981", "#f59e0b", "#ef4444"])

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
                        get_color=[15, 23, 42, 240] if map_theme == "light" else [248, 250, 252, 240],
                        get_background_color=[255, 255, 255, 215] if map_theme == "light" else [15, 23, 42, 210],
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
                t("caption_cluj").format(sources="ClujBike Stations, Cluj Airquality History")
            )

        clicked_name = None
        if chart_state and getattr(chart_state, "selection", None):
            objects = chart_state.selection.get("objects", {})
            for layer_objs in objects.values():
                if layer_objs:
                    clicked_name = layer_objs[0].get("name")
                    break

        with col_info:
            st.markdown(f"#### {t('bike_details')}")
            station_names = [s["name"] for s in stations]
            default_idx = station_names.index(clicked_name) if clicked_name in station_names else 0
            selected_name = (
                st.selectbox(
                    t("selected_station"),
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
                    st.error(f"**{sel['name']}**\n\n{t('station_inactive')}")
                elif free_b >= 5:
                    st.success(f"**{sel['name']}**\n\n{t('bikes_plenty').format(n=free_b)}")
                elif free_b >= 1:
                    st.warning(f"**{sel['name']}**\n\n{t('bikes_low').format(n=free_b)}")
                else:
                    st.error(f"**{sel['name']}**\n\n{t('bikes_none')}")

                m1, m2 = st.columns(2)
                m1.metric(t("free_bikes"), free_b)
                m2.metric(t("free_docks"), free_d)
                st.progress(min(free_b / total, 1.0), text=t("docks_progress").format(b=free_b, t=total))
                status_word = t("active") if sel.get("active", True) else t("inactive")
                st.markdown(
                    f"""
                    * **{t('station_id')}:** `{sel.get('id', 'N/A')}`
                    * **{t('total_capacity')}:** {sel.get('total_slots', 0)} {t('docks_unit')}
                    * **{t('out_of_service')}:** {serv_d}
                    * **{t('status')}:** {status_word}
                    """
                )
            else:
                st.info(t("click_station"))
        if col_drawer_ro is not None:
            with col_drawer_ro:
                _render_side_chat("cluj_map", language)
