"""Streamlit interface for A.I.M.S (Air In My Street) by Team 2 + 1.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import base64
import time
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

import connector
from agent import AIMSAgent
from tools import get_map_data

LOGO_PATH = Path(__file__).parent / "assets" / "aims-logo.svg"
LOGO_DARK_PATH = Path(__file__).parent / "assets" / "aims-logo-dark.svg"
LOGO_RAW = LOGO_PATH.read_text(encoding="utf-8") if LOGO_PATH.exists() else ""
LOGO_B64 = base64.b64encode(LOGO_RAW.encode("utf-8")).decode("ascii") if LOGO_RAW else ""
LOGO_DATA_URI = f"data:image/svg+xml;base64,{LOGO_B64}" if LOGO_B64 else ""
# Dark surface logo variant: crisp off white leg (#F8FAFC) on dark obsidian glass
LOGO_DARK_RAW = LOGO_DARK_PATH.read_text(encoding="utf-8") if LOGO_DARK_PATH.exists() else LOGO_RAW.replace("#0F172A", "#F8FAFC")
LOGO_DARK_B64 = base64.b64encode(LOGO_DARK_RAW.encode("utf-8")).decode("ascii") if LOGO_DARK_RAW else ""
LOGO_DARK_DATA_URI = f"data:image/svg+xml;base64,{LOGO_DARK_B64}" if LOGO_DARK_B64 else ""
ASSISTANT_AVATAR = str(LOGO_DARK_PATH) if LOGO_DARK_PATH.exists() else (str(LOGO_PATH) if LOGO_PATH.exists() else None)
USER_AVATAR = ":material/person:"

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
        --aims-accent: #14b8a6;
        --aims-accent-deep: #0d9488;
        --aims-accent-soft: rgba(20, 184, 166, 0.12);
        --aims-border: rgba(255, 255, 255, 0.09);
        --aims-border-hover: rgba(20, 184, 166, 0.45);
        --aims-surface: rgba(255, 255, 255, 0.035);
        --aims-surface-card: rgba(16, 20, 25, 0.72);
        --aims-surface-elevated: rgba(20, 25, 31, 0.86);
        --aims-text: #f3f6f8;
        --aims-text-muted: #94a3b8;
        --aims-glass-highlight: inset 0 1px 0 rgba(255, 255, 255, 0.06);
    }

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Matte obsidian canvas with a restrained ambient teal horizon glow */
    .stApp {
        background:
            radial-gradient(ellipse 62% 34% at 54% 100%, rgba(20, 184, 166, 0.17) 0%, rgba(14, 165, 233, 0.06) 44%, transparent 74%),
            radial-gradient(ellipse 42% 28% at 88% 12%, rgba(20, 184, 166, 0.07) 0%, transparent 65%),
            #080a0d !important;
        background-attachment: fixed !important;
        color: var(--aims-text) !important;
    }

    /* Minimal dark glass sidebar (neutral obsidian, not blue) */
    [data-testid="stSidebar"] {
        background: rgba(10, 13, 17, 0.90) !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.07) !important;
        color: var(--aims-text) !important;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p {
        color: #dce4ea;
    }
    [data-testid="stSidebar"] hr {
        border-color: rgba(255, 255, 255, 0.07) !important;
    }

    h1, h2, h3, h4, .hero-title {
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        letter-spacing: -0.025em;
        color: #f8fafc !important;
    }

    /* Hide Streamlit default chrome clutter; disable pointer events on empty top header/toolbar so drawer buttons are always clickable */
    .stDeployButton, [data-testid="stAppDeployButton"], #MainMenu {
        display: none !important;
    }
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"] {
        background: transparent !important;
        pointer-events: none !important;
    }
    [data-testid="stHeader"] button,
    [data-testid="stHeader"] [data-testid="stSidebarCollapsedControl"],
    [data-testid="stHeader"] [data-testid="stExpandSidebarButton"] {
        pointer-events: auto !important;
    }

    .block-container {
        padding-top: 3.1rem !important;
        padding-bottom: 0.75rem !important;
    }

    /* Smooth entrance & live pulse keyframes */
    @keyframes aimsFadeUp {
        from {
            opacity: 0;
            transform: translateY(8px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    @keyframes aimsFadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    @keyframes aimsPulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.45; }
    }
    @keyframes aimsSlideInRight {
        from {
            opacity: 0;
            right: -36px;
        }
        to {
            opacity: 1;
            right: 0;
        }
    }
    @keyframes aimsPopIn {
        from {
            opacity: 0;
            transform: scale(0.96) translateY(4px);
        }
        to {
            opacity: 1;
            transform: scale(1) translateY(0);
        }
    }

    /* Tab content & sticky ancestors: keep overflow visible so sticky bottom input works cleanly */
    [data-testid="stMainBlockContainer"],
    [data-testid="stTabs"],
    [data-baseweb="tab-panel"],
    [role="tabpanel"] {
        overflow: visible !important;
    }
    [data-baseweb="tab-panel"],
    [role="tabpanel"] {
        animation: aimsFadeIn 220ms var(--aims-ease) both;
    }

    [data-testid="stChatMessage"] {
        animation: aimsFadeUp 260ms var(--aims-ease) both;
        border: 1px solid var(--aims-border);
        border-left: 2px solid rgba(20, 184, 166, 0.5);
        border-radius: 14px;
        padding: 1rem 1.2rem 1.05rem 1.2rem !important;
        margin-bottom: 0.9rem;
        background: var(--aims-surface-card) !important;
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        box-shadow: var(--aims-glass-highlight);
        color: var(--aims-text) !important;
        overflow: visible !important;
        transition: border-color 180ms var(--aims-ease);
    }
    [data-testid="stChatMessage"]:hover {
        border-color: rgba(255, 255, 255, 0.16);
        border-left-color: rgba(20, 184, 166, 0.75);
    }
    /* User messages: clean borderless layout (no card), neatly aligned with teal icon */
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarCustom"] [data-testid="stIconMaterial"]) {
        background: transparent !important;
        border: none !important;
        border-left: none !important;
        box-shadow: none !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        padding: 0.35rem 0.15rem 0.35rem 0.15rem !important;
        margin-top: 0.35rem !important;
        margin-bottom: 0.2rem !important;
        align-items: center !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"],
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarCustom"] [data-testid="stIconMaterial"]) [data-testid="stChatMessageContent"] {
        padding-top: 0 !important;
        padding-bottom: 0 !important;
        margin-top: 0 !important;
        display: flex !important;
        align-items: center !important;
        min-height: 32px !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stElementContainer"],
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarCustom"] [data-testid="stIconMaterial"]) [data-testid="stElementContainer"],
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stMarkdownContainer"],
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarCustom"] [data-testid="stIconMaterial"]) [data-testid="stMarkdownContainer"] {
        margin: 0 !important;
        padding: 0 !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarCustom"] [data-testid="stIconMaterial"]) [data-testid="stChatMessageContent"] p {
        font-weight: 500 !important;
        font-size: 0.96rem !important;
        line-height: 1.35 !important;
        margin: 0 !important;
        padding: 0 !important;
        color: #f8fafc !important;
    }

    /* Main chat tab: sticky bottom input directly inside main_chat_shell (never overlaps sidebar, always stays at bottom) */
    [class*="st-key-main_chat_shell"] {
        min-height: calc(100vh - 17.5rem) !important;
        display: flex !important;
        flex-direction: column !important;
        overflow: visible !important;
    }
    [class*="st-key-main_chat_shell"] > [data-testid="stVerticalBlock"] {
        flex: 1 1 auto !important;
        min-height: calc(100vh - 17.5rem) !important;
        display: flex !important;
        flex-direction: column !important;
        overflow: visible !important;
    }
    [class*="st-key-main_chat_scroll"] {
        padding-bottom: 1rem !important;
    }
    [class*="st-key-main_chat_input_widget"] {
        margin-top: auto !important;
        position: sticky !important;
        bottom: 0 !important;
        z-index: 40 !important;
        padding: 0.45rem 0 0.75rem 0 !important;
        background: transparent !important;
    }

    /* Collapsible full-height right-edge chat drawer for Live Map (flush top to bottom at any viewport size) */
    [class*="st-key-map_sidebar_panel"] {
        position: fixed !important;
        top: 0 !important;
        right: 0 !important;
        bottom: 0 !important;
        width: min(410px, 92vw) !important;
        height: 100vh !important;
        max-height: 100vh !important;
        z-index: 999999 !important;
        background: #0b0f14 !important;
        border-left: 1px solid rgba(255, 255, 255, 0.11) !important;
        border-radius: 0 !important;
        padding: 3.4rem 1.15rem 8.5rem 1.15rem !important;
        box-shadow: -18px 0 48px rgba(0, 0, 0, 0.72) !important;
        animation: aimsSlideInRight 260ms var(--aims-ease) both;
        overflow: hidden !important;
    }
    [class*="st-key-map_sidebar_messages"] {
        height: calc(100vh - 15rem) !important;
        max-height: calc(100vh - 15rem) !important;
        overflow-y: auto !important;
        padding-right: 0.25rem !important;
        padding-bottom: 1rem !important;
    }
    [class*="st-key-map_sidebar_input_wrap"] {
        position: fixed !important;
        right: 0 !important;
        bottom: 0 !important;
        width: min(410px, 92vw) !important;
        z-index: 1000001 !important;
        background: #0b0f14 !important;
        border-left: 1px solid rgba(255, 255, 255, 0.11) !important;
        border-top: 1px solid rgba(255, 255, 255, 0.08) !important;
        padding: 0.75rem 1.15rem 0.75rem 1.15rem !important;
        animation: aimsSlideInRight 260ms var(--aims-ease) both;
    }
    [class*="st-key-map_sidebar_close_drawer"],
    [class*="st-key-map_sidebar_close_drawer"] button {
        position: relative !important;
        z-index: 1000005 !important;
        pointer-events: auto !important;
        cursor: pointer !important;
    }
    [class*="st-key-map_sidebar_close_drawer"] button {
        border-radius: 999px !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        background: rgba(255, 255, 255, 0.05) !important;
        color: #e2e8f0 !important;
        padding: 0.3rem 0.75rem !important;
        min-height: 32px !important;
        justify-content: center !important;
        font-size: 0.8rem !important;
        font-weight: 600 !important;
    }
    [class*="st-key-map_sidebar_close_drawer"] button:hover {
        color: #ffffff !important;
        border-color: var(--aims-border-hover) !important;
        background: rgba(20, 184, 166, 0.16) !important;
        transform: none !important;
    }
    [data-testid="stChatMessageContent"] {
        padding-bottom: 0.2rem !important;
        overflow: visible !important;
    }
    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"],
    [data-testid="stChatMessageAvatarCustom"] {
        background: rgba(255, 255, 255, 0.06) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 10px !important;
        color: #2dd4bf !important;
        padding: 4px !important;
    }
    [data-testid="stChatMessageAvatarCustom"]:has([data-testid="stIconMaterial"]),
    [data-testid="stChatMessageAvatarUser"] {
        background: rgba(20, 184, 166, 0.14) !important;
        border-color: rgba(20, 184, 166, 0.36) !important;
        color: #2dd4bf !important;
    }
    [data-testid="stChatMessageAvatarCustom"] [data-testid="stIconMaterial"],
    [data-testid="stChatMessageAvatarUser"] [data-testid="stIconMaterial"] {
        color: #2dd4bf !important;
    }

    /* Clean breathing room between inline Material icons and label text (tabs & starter cards) */
    [data-testid="stTab"] p [data-testid="stIconMaterial"],
    [data-baseweb="tab"] p [data-testid="stIconMaterial"],
    [class*="st-key-starter_card_"] p [data-testid="stIconMaterial"] {
        margin-right: 0.45rem !important;
        vertical-align: -0.14em !important;
    }
    [class*="st-key-starter_card_"] p:first-child [data-testid="stIconMaterial"] {
        color: #2dd4bf !important;
    }

    /* Quiet premium glass header (no heavy color gradient wash) */
    .hero-card {
        position: relative;
        overflow: hidden;
        background:
            radial-gradient(ellipse 46% 120% at 96% 50%, rgba(20, 184, 166, 0.12) 0%, transparent 72%),
            rgba(16, 20, 26, 0.74);
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        padding: 1.35rem 1.7rem;
        border-radius: 18px;
        color: #f8fafc;
        margin-bottom: 1.2rem;
        border: 1px solid rgba(255, 255, 255, 0.09);
        box-shadow: var(--aims-glass-highlight), 0 12px 32px rgba(0, 0, 0, 0.34);
        animation: aimsFadeUp 300ms var(--aims-ease) both;
    }
    .hero-top-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.6rem;
        margin-bottom: 0.65rem;
    }
    .hero-badge {
        display: inline-flex;
        align-items: center;
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.10);
        color: #cbd5e1;
    }
    .hero-live-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        font-size: 0.75rem;
        font-weight: 500;
        padding: 0.24rem 0.72rem;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.10);
        color: #dce4ea;
    }
    .live-dot {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: #10b981;
        box-shadow: 0 0 8px rgba(16, 185, 129, 0.75);
        animation: aimsPulse 2.4s ease-in-out infinite;
        display: inline-block;
        flex-shrink: 0;
    }
    .status-row {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 0.82rem;
        color: #cbd5e1;
        padding: 0.22rem 0;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }
    .status-dot-off {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: rgba(148, 163, 184, 0.45);
        display: inline-block;
        flex-shrink: 0;
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 700;
        margin: 0 0 0.25rem 0;
        line-height: 1.15;
    }
    .hero-sub {
        font-size: 0.92rem;
        color: var(--aims-text-muted);
        margin: 0;
        max-width: 740px;
        line-height: 1.5;
    }

    /* Minimal neutral glass buttons with surgical teal accent on hover */
    .stButton > button, .stFormSubmitButton > button {
        border-radius: 10px !important;
        border: 1px solid var(--aims-border) !important;
        background: var(--aims-surface) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        box-shadow: var(--aims-glass-highlight) !important;
        color: #e2e8f0 !important;
        padding: 0.55rem 0.95rem !important;
        font-weight: 500 !important;
        text-align: left !important;
        transition: transform 160ms var(--aims-ease),
                    border-color 160ms var(--aims-ease),
                    background-color 160ms var(--aims-ease),
                    box-shadow 160ms var(--aims-ease) !important;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover {
        transform: translateY(-1px);
        border-color: var(--aims-border-hover) !important;
        background: rgba(255, 255, 255, 0.065) !important;
        box-shadow: var(--aims-glass-highlight), 0 6px 20px rgba(0, 0, 0, 0.28) !important;
    }
    .stButton > button:active, .stFormSubmitButton > button:active {
        transform: translateY(0px) scale(0.98) !important;
    }

    /* Compact centered pill buttons (New conversation, Refresh, Ask A.I.M.S, drawer SEND) */
    [class*="st-key-new_conversation"] button,
    [class*="st-key-refresh_map"] button,
    [class*="st-key-toggle_map_chat"] button,
    .stFormSubmitButton > button {
        border-radius: 999px !important;
        text-align: center !important;
        justify-content: center !important;
        font-weight: 600 !important;
    }
    .stFormSubmitButton > button {
        background: var(--aims-accent-deep) !important;
        color: #ffffff !important;
        border-color: transparent !important;
    }
    .stFormSubmitButton > button:hover {
        background: var(--aims-accent) !important;
        box-shadow: 0 4px 16px rgba(20, 184, 166, 0.34) !important;
    }

    /* Sidebar Quick Prompts: understated left aligned glass list items */
    [class*="st-key-sample_"] button {
        border-radius: 10px !important;
        padding: 0.56rem 0.85rem !important;
        height: auto !important;
        min-height: 38px !important;
        justify-content: flex-start !important;
        text-align: left !important;
        background: rgba(255, 255, 255, 0.025) !important;
        border-color: rgba(255, 255, 255, 0.07) !important;
    }
    [class*="st-key-sample_"] button > div,
    [class*="st-key-sample_"] button [data-testid="stMarkdownContainer"] {
        width: 100% !important;
        text-align: left !important;
    }
    [class*="st-key-sample_"] button p {
        text-align: left !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        font-size: 0.83rem !important;
        line-height: 1.4 !important;
        margin: 0 !important;
        width: 100% !important;
        color: #cbd5e1 !important;
    }
    [class*="st-key-sample_"] button:hover p {
        color: #f8fafc !important;
    }

    /* Four welcome starter cards: clean neutral glass cards like LIX */
    [class*="st-key-starter_card_"] button {
        border-radius: 14px !important;
        padding: 1.05rem 1.2rem !important;
        height: auto !important;
        min-height: 98px !important;
        align-items: flex-start !important;
        justify-content: flex-start !important;
        text-align: left !important;
        background: var(--aims-surface-card) !important;
        border: 1px solid var(--aims-border) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        box-shadow: var(--aims-glass-highlight), 0 6px 20px rgba(0, 0, 0, 0.22) !important;
        margin-bottom: 0.4rem !important;
    }
    [class*="st-key-starter_card_"] button > div,
    [class*="st-key-starter_card_"] button [data-testid="stMarkdownContainer"] {
        display: flex !important;
        flex-direction: column !important;
        align-items: flex-start !important;
        justify-content: flex-start !important;
        gap: 0.34rem !important;
        width: 100% !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
    }
    [class*="st-key-starter_card_"] button p {
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        text-align: left !important;
        margin: 0 !important;
        line-height: 1.44 !important;
        width: 100% !important;
    }
    [class*="st-key-starter_card_"] button p:first-child {
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        font-size: 0.95rem !important;
        font-weight: 600 !important;
        letter-spacing: -0.01em !important;
        color: #f8fafc !important;
    }
    [class*="st-key-starter_card_"] button p:last-child {
        font-size: 0.83rem !important;
        font-weight: 400 !important;
        color: var(--aims-text-muted) !important;
    }

    /* Pill segmented feel for horizontal radio toggles */
    [data-testid="stRadio"] > div[role="radiogroup"] {
        gap: 0.4rem;
    }
    [data-testid="stRadio"] label[data-baseweb="radio"] {
        background: var(--aims-surface);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid var(--aims-border);
        border-radius: 999px;
        padding: 0.3rem 0.82rem;
        color: #dce4ea !important;
        transition: border-color 160ms var(--aims-ease),
                    background-color 160ms var(--aims-ease);
    }
    [data-testid="stRadio"] label[data-baseweb="radio"]:hover {
        border-color: var(--aims-border-hover);
        background: rgba(255, 255, 255, 0.06);
    }

    /* Cohesive obsidian glass inputs, selectboxes, popovers, expanders, and map canvas */
    [data-testid="stChatInput"] > div {
        border-radius: 16px !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        background: var(--aims-surface-elevated) !important;
        backdrop-filter: blur(18px) !important;
        -webkit-backdrop-filter: blur(18px) !important;
        box-shadow: var(--aims-glass-highlight), 0 10px 30px rgba(0, 0, 0, 0.34) !important;
        transition: border-color 180ms var(--aims-ease), box-shadow 180ms var(--aims-ease);
    }
    [data-testid="stChatInput"] textarea {
        color: #f8fafc !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #64748b !important;
    }
    [data-testid="stChatInput"] > div:focus-within {
        border-color: rgba(20, 184, 166, 0.65) !important;
        box-shadow:
            var(--aims-glass-highlight),
            0 0 0 3px rgba(20, 184, 166, 0.16),
            0 10px 30px rgba(0, 0, 0, 0.36) !important;
    }
    [data-testid="stChatInputSubmitButton"] {
        background: var(--aims-accent-deep) !important;
        color: #ffffff !important;
        border-radius: 10px !important;
        border: none !important;
        transition: background-color 150ms var(--aims-ease), transform 150ms var(--aims-ease) !important;
    }
    [data-testid="stChatInputSubmitButton"]:hover {
        background: var(--aims-accent) !important;
        transform: scale(1.04);
    }

    /* Fix Streamlit selectbox & dropdown menu so they match the obsidian glass UI seamlessly */
    [data-testid="stSelectbox"] [data-baseweb="select"],
    [data-testid="stSelectbox"] [data-baseweb="select"] > div {
        background-color: #131820 !important;
        color: #f1f5f9 !important;
        border-radius: 10px !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] > div > div,
    [data-testid="stTextInput"] > div > div {
        background-color: transparent !important;
        color: #f1f5f9 !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] > div {
        border: 1px solid rgba(255, 255, 255, 0.11) !important;
        box-shadow: var(--aims-glass-highlight) !important;
        transition: border-color 160ms var(--aims-ease) !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] > div:hover,
    [data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within {
        border-color: var(--aims-border-hover) !important;
    }
    [data-testid="stSelectbox"] svg {
        fill: #94a3b8 !important;
    }
    [data-baseweb="popover"],
    [data-baseweb="popover"] > div,
    [data-baseweb="menu"],
    ul[role="listbox"] {
        background-color: #11151b !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        border-radius: 10px !important;
        color: #e2e8f0 !important;
    }
    ul[role="listbox"] li[role="option"] {
        background-color: transparent !important;
        color: #cbd5e1 !important;
    }
    ul[role="listbox"] li[role="option"]:hover,
    ul[role="listbox"] li[role="option"][aria-selected="true"] {
        background-color: rgba(20, 184, 166, 0.16) !important;
        color: #ffffff !important;
    }

    [data-testid="stExpander"] {
        border-radius: 12px !important;
        border: 1px solid var(--aims-border) !important;
        background: rgba(255, 255, 255, 0.025) !important;
        backdrop-filter: blur(12px) !important;
        overflow: hidden;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 14px !important;
        border-color: var(--aims-border) !important;
        background: var(--aims-surface-card) !important;
        backdrop-filter: blur(14px) !important;
    }
    [data-testid="stDeckGlJsonChart"] {
        border-radius: 16px;
        overflow: hidden;
        border: 1px solid var(--aims-border);
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.36);
    }

    /* Clean segmented pill switcher for Chat vs Live Map (solid teal accent, no loud gradient).
       Two sets of selectors: [data-testid="stTab"] is Streamlit 1.5x and newer (react aria tabs),
       [data-baseweb="tab"] is older Streamlit. */
    [data-testid="stTabs"] [role="tablist"],
    [data-baseweb="tab-list"] {
        display: inline-flex !important;
        width: fit-content !important;
        max-width: 100% !important;
        align-self: flex-start !important;
        gap: 0.25rem !important;
        padding: 0.28rem !important;
        background: rgba(16, 20, 26, 0.80) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 999px !important;
        box-shadow: var(--aims-glass-highlight) !important;
        margin-bottom: 1.15rem !important;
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
        padding: 0.48rem 1.2rem !important;
        border: none !important;
        outline: none !important;
        background: transparent !important;
        color: #94a3b8 !important;
        cursor: pointer;
        transition: background-color 160ms var(--aims-ease),
                    color 160ms var(--aims-ease) !important;
    }
    [data-testid="stTab"] p,
    [data-baseweb="tab"] p {
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        color: inherit !important;
        margin: 0 !important;
    }
    [data-testid="stTab"]:hover,
    [data-baseweb="tab"]:hover {
        background-color: rgba(255, 255, 255, 0.06) !important;
        color: #f1f5f9 !important;
    }
    [data-testid="stTab"]:focus,
    [data-testid="stTab"]:focus-visible,
    [data-baseweb="tab"]:focus,
    [data-baseweb="tab"]:focus-visible {
        outline: none !important;
        box-shadow: none !important;
    }
    [data-testid="stTab"][aria-selected="true"],
    [data-baseweb="tab"][aria-selected="true"] {
        background: var(--aims-accent-deep) !important;
        color: #ffffff !important;
        border: none !important;
        box-shadow: 0 2px 12px rgba(20, 184, 166, 0.30) !important;
    }

    /* Python-backed pill switcher (identical look to stTabs, zero hidden-tab lag) */
    [class*="st-key-nav_pill_bar"] {
        display: inline-flex !important;
        width: fit-content !important;
        max-width: 100% !important;
        gap: 0.28rem !important;
        padding: 0.28rem !important;
        background: rgba(16, 20, 26, 0.80) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 999px !important;
        box-shadow: var(--aims-glass-highlight) !important;
        margin-bottom: 1.15rem !important;
    }
    [class*="st-key-nav_pill_bar"] [data-testid="stHorizontalBlock"],
    [class*="st-key-nav_pill_bar"] > div {
        gap: 0.28rem !important;
        width: auto !important;
    }
    [class*="st-key-nav_tab_"] button {
        border-radius: 999px !important;
        padding: 0.48rem 1.2rem !important;
        min-height: 38px !important;
        border: none !important;
        background: transparent !important;
        color: #94a3b8 !important;
        box-shadow: none !important;
        transition: background-color 160ms var(--aims-ease),
                    color 160ms var(--aims-ease) !important;
    }
    [class*="st-key-nav_tab_"] button:hover {
        background: rgba(255, 255, 255, 0.06) !important;
        color: #f1f5f9 !important;
        transform: none !important;
        box-shadow: none !important;
    }
    [class*="st-key-nav_tab_"] button[kind="primary"] {
        background: var(--aims-accent-deep) !important;
        color: #ffffff !important;
        box-shadow: 0 2px 12px rgba(20, 184, 166, 0.30) !important;
    }
    [class*="st-key-nav_tab_"] button[kind="primary"]:hover {
        background: var(--aims-accent) !important;
        color: #ffffff !important;
    }
    [class*="st-key-nav_tab_"] button p {
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        color: inherit !important;
        margin: 0 !important;
    }

    /* Framed neutral glass KPI metric cards */
    [data-testid="stMetric"] {
        background: var(--aims-surface-card);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid var(--aims-border);
        border-radius: 14px;
        padding: 0.9rem 1.1rem;
        box-shadow: var(--aims-glass-highlight);
        animation: aimsFadeUp 280ms var(--aims-ease) both;
        transition: border-color 160ms var(--aims-ease);
    }
    [data-testid="stMetricValue"] {
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em;
        color: #f8fafc !important;
    }
    [data-testid="stMetric"]:hover {
        border-color: var(--aims-border-hover);
    }

    /* Legend & tool pills */
    .legend-pill {
        display: inline-block;
        padding: 0.26rem 0.72rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        margin-right: 0.4rem;
        margin-bottom: 0.45rem;
        color: #ffffff;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.24);
    }

    .tool-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.34rem;
        font-size: 0.73rem;
        font-weight: 500;
        line-height: 1.2;
        padding: 0.24rem 0.65rem;
        border-radius: 999px;
        background: var(--aims-accent-soft);
        color: #5eead4;
        border: 1px solid rgba(20, 184, 166, 0.26);
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }
    .tool-badge-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.4rem;
        margin-top: 0.6rem;
        margin-bottom: 0.2rem;
        padding-bottom: 0.15rem;
    }

    .welcome-box {
        border: none;
        padding: 0.25rem 0 0.35rem 0;
        background: transparent;
        margin: 0.2rem 0 1rem 0;
        animation: aimsFadeUp 300ms var(--aims-ease) both;
    }

    .logo-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.11);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 6px;
        box-shadow: var(--aims-glass-highlight);
        flex-shrink: 0;
    }

    /* Premium dark-glass status / advisory cards (Know Your Air & Bike Station status) */
    .advisory-card {
        position: relative;
        overflow: hidden;
        border-radius: 14px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.95rem;
        background: rgba(16, 20, 26, 0.82);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(255, 255, 255, 0.09);
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 10px 26px rgba(0, 0, 0, 0.30);
    }
    .advisory-card.level-high {
        border-color: rgba(239, 68, 68, 0.34);
        border-left: 3px solid #ef4444;
        background: radial-gradient(ellipse 85% 95% at 0% 0%, rgba(239, 68, 68, 0.16) 0%, transparent 65%), rgba(16, 20, 26, 0.84);
    }
    .advisory-card.level-moderate {
        border-color: rgba(245, 158, 11, 0.34);
        border-left: 3px solid #f59e0b;
        background: radial-gradient(ellipse 85% 95% at 0% 0%, rgba(245, 158, 11, 0.15) 0%, transparent 65%), rgba(16, 20, 26, 0.84);
    }
    .advisory-card.level-good {
        border-color: rgba(16, 185, 129, 0.34);
        border-left: 3px solid #10b981;
        background: radial-gradient(ellipse 85% 95% at 0% 0%, rgba(16, 185, 129, 0.15) 0%, transparent 65%), rgba(16, 20, 26, 0.84);
    }
    .advisory-card.level-info {
        border-color: rgba(56, 189, 248, 0.30);
        border-left: 3px solid #38bdf8;
        background: radial-gradient(ellipse 85% 95% at 0% 0%, rgba(56, 189, 248, 0.13) 0%, transparent 65%), rgba(16, 20, 26, 0.84);
    }
    .advisory-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem;
        flex-wrap: wrap;
        margin-bottom: 0.42rem;
    }
    .advisory-title-wrap {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
    }
    .advisory-dot {
        width: 8px;
        height: 8px;
        border-radius: 999px;
        flex-shrink: 0;
    }
    .advisory-title {
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
        font-size: 0.96rem;
        font-weight: 700;
        color: #f8fafc;
        line-height: 1.25;
    }
    .advisory-pill {
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.76rem;
        font-weight: 600;
        padding: 0.16rem 0.55rem;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.12);
    }
    .advisory-detail {
        font-size: 0.86rem;
        color: #cbd5e1;
        margin: 0;
        line-height: 1.48;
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

    /* Tactile hover, click, stagger, and surface micro-interactions */
    [class*="st-key-starter_card_"] button {
        animation: aimsPopIn 300ms var(--aims-ease) both;
        transition: transform 200ms var(--aims-ease),
                    border-color 200ms var(--aims-ease),
                    background-color 200ms var(--aims-ease),
                    box-shadow 200ms var(--aims-ease) !important;
    }
    [class*="st-key-starter_card_0"] button { animation-delay: 0ms; }
    [class*="st-key-starter_card_1"] button { animation-delay: 45ms; }
    [class*="st-key-starter_card_2"] button { animation-delay: 90ms; }
    [class*="st-key-starter_card_3"] button { animation-delay: 135ms; }
    [class*="st-key-starter_card_"] button:hover {
        transform: translateY(-3px) !important;
        border-color: rgba(20, 184, 166, 0.55) !important;
        box-shadow:
            inset 0 1px 0 rgba(20, 184, 166, 0.25),
            0 12px 28px rgba(0, 0, 0, 0.36),
            0 0 18px rgba(20, 184, 166, 0.14) !important;
    }
    [class*="st-key-starter_card_"] button:active {
        transform: translateY(-1px) scale(0.978) !important;
    }
    [class*="st-key-starter_card_"] button p:first-child [data-testid="stIconMaterial"] {
        display: inline-block;
        transition: transform 200ms var(--aims-ease) !important;
    }
    [class*="st-key-starter_card_"] button:hover p:first-child [data-testid="stIconMaterial"] {
        transform: scale(1.16) rotate(-4deg);
    }

    /* Sidebar quick prompts: crisp horizontal slide nudge on hover + press */
    [class*="st-key-sample_"] button {
        border-left: 2px solid transparent !important;
        transition: transform 180ms var(--aims-ease),
                    border-color 180ms var(--aims-ease),
                    background-color 180ms var(--aims-ease),
                    box-shadow 180ms var(--aims-ease) !important;
    }
    [class*="st-key-sample_"] button:hover {
        transform: translateX(4px) !important;
        border-left-color: var(--aims-accent) !important;
        background: rgba(20, 184, 166, 0.08) !important;
    }
    [class*="st-key-sample_"] button:active {
        transform: translateX(2px) scale(0.985) !important;
    }

    /* Segmented tabs: lift on hover, tactile press on click */
    [data-testid="stTab"],
    [data-baseweb="tab"] {
        transition: background-color 180ms var(--aims-ease),
                    color 180ms var(--aims-ease),
                    transform 160ms var(--aims-ease),
                    box-shadow 180ms var(--aims-ease) !important;
    }
    [data-testid="stTab"]:hover,
    [data-baseweb="tab"]:hover {
        transform: translateY(-1px);
    }
    [data-testid="stTab"]:active,
    [data-baseweb="tab"]:active {
        transform: scale(0.965);
    }

    /* Radio pills: springy hover lift & click press */
    [data-testid="stRadio"] label[data-baseweb="radio"] {
        cursor: pointer;
        transition: border-color 170ms var(--aims-ease),
                    background-color 170ms var(--aims-ease),
                    transform 160ms var(--aims-ease),
                    box-shadow 170ms var(--aims-ease) !important;
    }
    [data-testid="stRadio"] label[data-baseweb="radio"]:hover {
        transform: translateY(-1.5px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.24);
    }
    [data-testid="stRadio"] label[data-baseweb="radio"]:active {
        transform: scale(0.96);
    }

    /* KPI metric cards, map canvas, advisory cards, and pills */
    [data-testid="stMetric"] {
        transition: transform 200ms var(--aims-ease),
                    border-color 200ms var(--aims-ease),
                    box-shadow 200ms var(--aims-ease) !important;
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-2.5px);
        box-shadow: var(--aims-glass-highlight), 0 10px 24px rgba(0, 0, 0, 0.32), 0 0 14px rgba(20, 184, 166, 0.10);
    }
    [data-testid="stDeckGlJsonChart"] {
        animation: aimsFadeUp 320ms var(--aims-ease) both;
        transition: border-color 220ms var(--aims-ease), box-shadow 220ms var(--aims-ease);
    }
    [data-testid="stDeckGlJsonChart"]:hover {
        border-color: rgba(20, 184, 166, 0.35);
    }
    .advisory-card {
        animation: aimsPopIn 280ms var(--aims-ease) both;
        transition: transform 200ms var(--aims-ease), box-shadow 200ms var(--aims-ease);
    }
    .advisory-card:hover {
        transform: translateY(-2px);
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.11), 0 14px 32px rgba(0, 0, 0, 0.38);
    }
    .legend-pill {
        transition: transform 160ms var(--aims-ease), box-shadow 160ms var(--aims-ease);
    }
    .legend-pill:hover {
        transform: translateY(-1.5px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.32);
    }
    .tool-badge {
        animation: aimsPopIn 240ms var(--aims-ease) both;
        transition: transform 150ms var(--aims-ease), background-color 150ms var(--aims-ease);
    }
    .tool-badge:hover {
        transform: translateY(-1px);
        background: rgba(20, 184, 166, 0.22);
    }
    .logo-badge {
        transition: transform 220ms var(--aims-ease), border-color 220ms var(--aims-ease);
    }
    .logo-badge:hover {
        transform: scale(1.06);
        border-color: var(--aims-border-hover);
    }

    /* Chat submit button & dropdown pop animation */
    [data-testid="stChatInputSubmitButton"]:active {
        transform: scale(0.93) !important;
    }
    [data-baseweb="popover"] {
        animation: aimsPopIn 160ms var(--aims-ease) both;
    }
    ul[role="listbox"] li[role="option"] {
        transition: background-color 140ms var(--aims-ease), transform 140ms var(--aims-ease), color 140ms var(--aims-ease);
    }
    ul[role="listbox"] li[role="option"]:hover {
        transform: translateX(2px);
    }
    [data-testid="stExpander"] {
        transition: border-color 180ms var(--aims-ease), background-color 180ms var(--aims-ease);
    }
    [data-testid="stExpander"]:hover {
        border-color: rgba(255, 255, 255, 0.16) !important;
    }

    /* Keep the page fully visible while an answer is being fetched (no "reload" fade) */
    [data-stale="true"] { opacity: 1 !important; transition: none !important; }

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
        "tab_chat": "Ask Air In My Street",
        "tab_map": "Live Air Hazard Map",
        "map_tab_name": "Live Air Hazard Map",
        "welcome_title": "What would you like to know about your neighborhood?",
        "welcome_body": "Pick a starter card below, type your own question, or open the <strong>{map}</strong> tab to explore shaded districts, traffic roads, and bike stations.",
        "chat_placeholder": "Ask about air quality, traffic, bike stations, or compare cities...",
        "checking": "Checking live DS2 Connector data...",
        "error_reach": "Sorry, I could not reach the data right now:",
        "starter_titles": ["Check Live Air Quality", "Audit Data Quality", "Plan a Clean Commute", "Compare Slovenia and Romania"],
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
        "refresh": "Refresh",
        "hide_chat": "Hide Chat",
        "ask_aims": "Ask A.I.M.S",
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
        "tab_chat": "Vprašaj Air In My Street",
        "tab_map": "Zemljevid onesnaženosti v živo",
        "map_tab_name": "Zemljevid onesnaženosti v živo",
        "welcome_title": "Kaj bi radi izvedeli o svoji soseski?",
        "welcome_body": "Izberite začetno kartico spodaj, vpišite svoje vprašanje ali odprite zavihek <strong>{map}</strong> za pregled obarvanih četrti, prometnih cest in postaj za izposojo koles.",
        "chat_placeholder": "Vprašajte o kakovosti zraka, prometu, postajah za kolesa ali primerjajte mesti...",
        "checking": "Preverjam podatke DS2 Connector v živo...",
        "error_reach": "Žal trenutno ne morem dostopati do podatkov:",
        "starter_titles": ["Preveri kakovost zraka v živo", "Preveri zanesljivost podatkov", "Načrtuj čisto pot", "Primerjaj Slovenijo in Romunijo"],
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
        "refresh": "Osveži",
        "hide_chat": "Skrij klepet",
        "ask_aims": "Vprašaj A.I.M.S",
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
        "tab_chat": "Întreabă Air In My Street",
        "tab_map": "Harta poluării în timp real",
        "map_tab_name": "Harta poluării în timp real",
        "welcome_title": "Ce ați dori să aflați despre cartierul dumneavoastră?",
        "welcome_body": "Alegeți un card de mai jos, scrieți propria întrebare sau deschideți fila <strong>{map}</strong> pentru a explora cartierele colorate, drumurile cu trafic și stațiile de biciclete.",
        "chat_placeholder": "Întrebați despre calitatea aerului, trafic, stații de biciclete sau comparați orașele...",
        "checking": "Verific datele DS2 Connector în timp real...",
        "error_reach": "Ne pare rău, nu pot accesa datele acum:",
        "starter_titles": ["Verifică aerul în timp real", "Verifică calitatea datelor", "Planifică un traseu curat", "Compară Slovenia și România"],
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
        "refresh": "Reîmprospătează",
        "hide_chat": "Ascunde",
        "ask_aims": "Întreabă A.I.M.S",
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
        "tab_chat": "Ρωτήστε το Air In My Street",
        "tab_map": "Χάρτης ρύπανσης σε πραγματικό χρόνο",
        "map_tab_name": "Χάρτης ρύπανσης σε πραγματικό χρόνο",
        "welcome_title": "Τι θα θέλατε να μάθετε για τη γειτονιά σας;",
        "welcome_body": "Διαλέξτε μια κάρτα παρακάτω, γράψτε τη δική σας ερώτηση ή ανοίξτε την καρτέλα <strong>{map}</strong> για να εξερευνήσετε χρωματισμένες συνοικίες, δρόμους με κίνηση και σταθμούς ποδηλάτων.",
        "chat_placeholder": "Ρωτήστε για την ποιότητα του αέρα, την κίνηση, τους σταθμούς ποδηλάτων ή συγκρίνετε πόλεις...",
        "checking": "Έλεγχος ζωντανών δεδομένων DS2 Connector...",
        "error_reach": "Λυπούμαστε, δεν είναι δυνατή η πρόσβαση στα δεδομένα αυτή τη στιγμή:",
        "starter_titles": ["Έλεγχος αέρα τώρα", "Έλεγχος ποιότητας δεδομένων", "Καθαρή διαδρομή", "Σύγκριση Σλοβενίας και Ρουμανίας"],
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
        "refresh": "Ανανέωση",
        "hide_chat": "Απόκρυψη",
        "ask_aims": "Ρωτήστε το A.I.M.S",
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


# Pre-warm core DS2 datasets in a background thread so the very first prompt hits RAM cache.
connector.warm_cache_async()


_TOOL_SVG_RAW = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' "
    "stroke='#5eead4' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='3'/><path d='M12 2v4'/><path d='M12 18v4'/>"
    "<path d='M2 12h4'/><path d='M18 12h4'/></svg>"
)
TOOL_ICON_IMG = (
    f"<img src='data:image/svg+xml;base64,{base64.b64encode(_TOOL_SVG_RAW.encode()).decode()}' "
    "width='11' height='11' alt='' style='display:block; flex-shrink:0;' />"
)

STARTER_ICONS = [
    ":material/air:",
    ":material/fact_check:",
    ":material/directions_bike:",
    ":material/public:",
]


def _render_tool_badges(tools_used: list[str], model_used: str) -> None:
    if not tools_used and not model_used:
        return
    pills = "".join(f"<span class='tool-badge'>{TOOL_ICON_IMG}{t}</span>" for t in tools_used)
    model_pill = f"<span class='tool-badge' style='opacity:0.72;'>{model_used}</span>" if model_used else ""
    st.markdown(f"<div class='tool-badge-row'>{pills}{model_pill}</div>", unsafe_allow_html=True)


def _render_advisory_card(level: str, title: str, detail: str, metric_pill: str = "") -> None:
    """Render a sleek dark-glass status/advisory card instead of a flat Streamlit alert box."""
    palette = {
        "high": ("#ef4444", "rgba(239, 68, 68, 0.16)", "#fca5a5", "rgba(239, 68, 68, 0.34)"),
        "moderate": ("#f59e0b", "rgba(245, 158, 11, 0.16)", "#fcd34d", "rgba(245, 158, 11, 0.34)"),
        "good": ("#10b981", "rgba(16, 185, 129, 0.16)", "#6ee7b7", "rgba(16, 185, 129, 0.34)"),
        "info": ("#38bdf8", "rgba(56, 189, 248, 0.15)", "#7dd3fc", "rgba(56, 189, 248, 0.30)"),
    }
    dot_c, pill_bg, pill_fg, pill_bd = palette.get(level, palette["info"])
    pill_html = (
        f"<span class='advisory-pill' style='background:{pill_bg}; color:{pill_fg}; border-color:{pill_bd};'>{metric_pill}</span>"
        if metric_pill
        else ""
    )
    st.markdown(
        f"""
        <div class="advisory-card level-{level}">
            <div class="advisory-head">
                <span class="advisory-title-wrap">
                    <span class="advisory-dot" style="background:{dot_c}; box-shadow:0 0 8px {dot_c};"></span>
                    <span class="advisory-title">{title}</span>
                </span>
                {pill_html}
            </div>
            <p class="advisory-detail">{detail}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_legend(labels: list[str], colors: list[str]) -> None:
    """Show colored legend pills (labels come from UI_STRINGS, colors match the map layers)."""
    pills = "".join(
        f'<span class="legend-pill" style="background:{color};">{label}</span>' for label, color in zip(labels, colors)
    )
    st.markdown(pills, unsafe_allow_html=True)


def _ask(prompt: str, language: str) -> tuple[str, list[str], str]:
    """Ask A.I.M.S one question. Returns (answer, tools_used, model_used); errors become a friendly answer."""
    try:
        result = _get_agent().ask(prompt, language=language)
        return result["text"], result["tools_used"], result["model"]
    except Exception as exc:
        return f"{t('error_reach')} `{exc}`", [], ""


def _typing(text: str):
    """Yield the answer in crisp chunks so it streams smoothly without blocking clicks."""
    for i in range(0, len(text), 28):
        yield text[i : i + 28]
        time.sleep(0.004)


def _answer_live(prompt: str, language: str, box) -> None:
    """Show the question at once, then a thinking spinner, then type the answer out. Saves both to the chat history."""
    st.session_state.messages.append({"role": "user", "content": prompt, "original_content": prompt})
    with box:
        with st.chat_message("user", avatar=USER_AVATAR):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
            with st.spinner(t("checking")):
                answer, tools_used, model_used = _ask(prompt, language)
            st.write_stream(_typing(answer))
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
    uri = LOGO_DARK_DATA_URI or LOGO_DATA_URI
    if not uri:
        return ""
    return (
        f"<span class='logo-badge' style='border-radius:{radius}px; width:{size + 12}px; height:{size + 12}px;'>"
        f"<img src='{uri}' width='{size}' height='{size}' alt='A.I.M.S logo' style='display:block;' />"
        f"</span>"
    )


@st.fragment
def _render_side_chat(key_prefix: str, language: str) -> None:
    """Collapsible full-height right-edge chat drawer for the Live Air Hazard Map."""
    with st.container(key="map_sidebar_panel"):
        hdr_left, hdr_right = st.columns([2.3, 1.4], vertical_alignment="center")
        with hdr_left:
            st.markdown(
                f"<div class='chat-drawer-kicker'>{t('drawer_kicker')}</div>",
                unsafe_allow_html=True,
            )
        with hdr_right:
            if st.button(
                t("hide_chat"),
                key=f"{key_prefix}_close_drawer",
                icon=":material/close:",
                help=t("close_drawer"),
                use_container_width=True,
            ):
                st.session_state.map_chat_open = False
                st.rerun(scope="app")

        st.markdown(
            "<div style='border-bottom:1px solid rgba(255,255,255,0.08); margin:0.15rem 0 0.75rem 0;'></div>",
            unsafe_allow_html=True,
        )

        chat_box = st.container(key="map_sidebar_messages", border=False)
        pending_q = st.session_state.pending_prompt
        if pending_q:
            st.session_state.pending_prompt = None

        with chat_box:
            drawer_hero = st.empty()
            if not st.session_state.messages and not pending_q:
                drawer_hero.markdown(
                    f"""
                    <div class="drawer-hero" style="padding:2.2rem 0.75rem 1rem 0.75rem;">
                        <div style="margin-bottom:1rem;">{_logo_img(size=72, radius=999)}</div>
                        <p style="font-size:0.88rem; color:#94a3b8; margin:0; line-height:1.55;">
                            {t("drawer_hero")}
                        </p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            for msg in st.session_state.messages:
                avatar = ASSISTANT_AVATAR if msg["role"] == "assistant" else USER_AVATAR
                with st.chat_message(msg["role"], avatar=avatar):
                    st.markdown(msg["content"])

        with st.container(key="map_sidebar_input_wrap"):
            q = st.chat_input(t("drawer_placeholder"), key=f"{key_prefix}_chat_widget")
            st.caption(t("drawer_caption"))

        prompt_to_run = (q.strip() if q and q.strip() else None) or pending_q
        if prompt_to_run:
            drawer_hero.empty()
            _answer_live(prompt_to_run, language, chat_box)


if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

if "active_tab" not in st.session_state:
    st.session_state.active_tab = "chat"

if "active_language" not in st.session_state:
    st.session_state.active_language = "Auto"

if "translation_cache" not in st.session_state:
    st.session_state.translation_cache = {}

if "map_chat_open" not in st.session_state:
    st.session_state.map_chat_open = False


def _queue_sidebar_prompt(prompt_text: str) -> None:
    st.session_state.pending_prompt = prompt_text
    if st.session_state.get("active_tab") == "map":
        st.session_state.map_chat_open = True


def _set_active_tab(tab_name: str) -> None:
    st.session_state.active_tab = tab_name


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

    if st.button(t("new_conversation"), key="new_conversation", icon=":material/edit_square:", use_container_width=True):
        st.session_state.messages = []
        st.session_state.translation_cache = {}
        if "agent" in st.session_state:
            st.session_state.agent.reset()
        st.rerun()

    st.divider()
    st.markdown(f"#### {t('quick_prompts')}")
    for idx, q in enumerate(t("samples")):
        st.button(
            q,
            key=f"sample_{idx}",
            on_click=_queue_sidebar_prompt,
            args=(q,),
            use_container_width=True,
        )

    st.divider()
    status = connector.dataset_status()
    connected = sum(1 for ok in status.values() if ok)
    with st.expander(t("connector_status").format(n=connected, total=len(status)), icon=":material/sensors:", expanded=False):
        rows = "".join(
            f"<div class='status-row'><span class='{'live-dot' if ok else 'status-dot-off'}'></span><span>{ds_name}</span></div>"
            for ds_name, ok in status.items()
        )
        st.markdown(rows, unsafe_allow_html=True)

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
        <div class="hero-top-row">
            <span class="hero-badge">{t("hero_badge")}</span>
            <span class="hero-live-pill"><span class="live-dot"></span>{t("connector_status").format(n=connected, total=len(status))}</span>
        </div>
        <div style="display:flex; align-items:center; gap:0.9rem; margin-bottom:0.35rem;">
            {_logo_img(size=44, radius=12)}
            <p class="hero-title" style="margin:0;">A.I.M.S · Air In My Street</p>
        </div>
        <p class="hero-sub">{t("hero_sub")}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.container(key="nav_pill_bar", horizontal=True):
    st.button(
        t("tab_chat"),
        key="nav_tab_chat",
        icon=":material/forum:",
        type="primary" if st.session_state.active_tab == "chat" else "secondary",
        on_click=_set_active_tab,
        args=("chat",),
    )
    st.button(
        t("tab_map"),
        key="nav_tab_map",
        icon=":material/map:",
        type="primary" if st.session_state.active_tab == "map" else "secondary",
        on_click=_set_active_tab,
        args=("map",),
    )

# ---------- Tab 1: Chat ----------
# A fragment reruns only itself, so asking a question never reloads the sidebar or header.
@st.fragment
def _chat_panel(language: str) -> None:
    with st.container(key="main_chat_shell"):
        chat_scroll = st.container(key="main_chat_scroll", border=False)
        user_input = st.chat_input(t("chat_placeholder"), key="main_chat_input_widget")

        prompt = user_input or st.session_state.pending_prompt
        st.session_state.pending_prompt = None

        with chat_scroll:
            if not st.session_state.messages and not prompt:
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
                for idx, (col, (icon, title, q_text)) in enumerate(
                    zip(grid_cols, zip(STARTER_ICONS, t("starter_titles"), t("samples")))
                ):
                    with col:
                        if st.button(f"{icon}  {title}\n\n{q_text}", key=f"starter_card_{idx}", use_container_width=True):
                            st.session_state.pending_prompt = q_text
                            st.rerun(scope="fragment")

            for msg in st.session_state.messages:
                avatar = ASSISTANT_AVATAR if msg["role"] == "assistant" else USER_AVATAR
                with st.chat_message(msg["role"], avatar=avatar):
                    st.markdown(msg["content"])

        if prompt:
            _answer_live(prompt, language, chat_scroll)


if st.session_state.active_tab == "chat":
    _chat_panel(language)
else:
    # ---------- Tab 2: Interactive Hazard Map ----------
    # Render the fixed right-edge drawer before the heavy PyDeck map so clicked Quick Prompts appear instantly.
    if st.session_state.map_chat_open:
        _render_side_chat("map_sidebar", language)

    map_main_col = st.container()

    with map_main_col:
        col_pick, col_style, col_refresh, col_chat_btn = st.columns([2.5, 1.7, 0.95, 1.15], vertical_alignment="center")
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
            if st.button(t("refresh"), key="refresh_map", icon=":material/refresh:", use_container_width=True):
                _cached_map_data.clear()
                st.rerun()
        with col_chat_btn:
            chat_btn_label = t("hide_chat") if st.session_state.map_chat_open else t("ask_aims")
            chat_btn_icon = ":material/dock_to_left:" if st.session_state.map_chat_open else ":material/chat_bubble:"
            if st.button(chat_btn_label, key="toggle_map_chat", icon=chat_btn_icon, use_container_width=True):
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

            col_map, col_guide = st.columns([2.25, 1.15], gap="medium")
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
                    _render_advisory_card("info", t("no_pm10_title"), t("no_pm10_detail"))
                else:
                    if pm10_val > 50:
                        level = "high"
                    elif pm10_val > 45:
                        level = "moderate"
                    else:
                        level = "good"
                    _render_advisory_card(level, t(level + "_title"), t(level + "_detail"), f"{pm10_val} µg/m³")
                    tips = "\n".join(f"* {tip}" for tip in t(level + "_tips"))
                    st.markdown(f"**{t('what_to_do')}**\n{tips}")
        else:
            c1, c2, c3 = st.columns(3)
            pm10_val = mdata.get("pm10_latest")
            c1.metric(t("metric_latest_pm10"), f"{pm10_val} µg/m³" if pm10_val is not None else t("na"))
            c2.metric(t("metric_stations"), mdata.get("active_stations", 0))
            c3.metric(t("metric_free_bikes_now"), mdata.get("total_free_bikes", 0))

            _render_legend(t("legend_bikes"), ["#10b981", "#f59e0b", "#ef4444"])

            stations = mdata.get("points", [])
            col_map, col_info = st.columns([2.25, 1.15], gap="medium")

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
                        _render_advisory_card("high", sel["name"], t("station_inactive"))
                    elif free_b >= 5:
                        _render_advisory_card("good", sel["name"], t("bikes_plenty").format(n=free_b), f"{free_b}/{total}")
                    elif free_b >= 1:
                        _render_advisory_card("moderate", sel["name"], t("bikes_low").format(n=free_b), f"{free_b}/{total}")
                    else:
                        _render_advisory_card("high", sel["name"], t("bikes_none"), f"0/{total}")

                    with st.container(horizontal=True, gap="small"):
                        st.metric(t("free_bikes"), free_b)
                        st.metric(t("free_docks"), free_d)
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
