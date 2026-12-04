"""Streamlit chat interface for A.I.M.S (DS2 Hackathon — Team 2 + 1).

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

import connector
from agent import AIMSAgent

st.set_page_config(
    page_title="A.I.M.S · DS2 Pilot Data Agent",
    page_icon="🌍",
    layout="wide",
)

SAMPLE_QUESTIONS = [
    "How is the air quality in Murska Sobota right now? Are any pollutants above WHO or EU limits?",
    "Can I trust the Murska Sobota air quality dataset? Check for missing values, stuck sensors, or odd readings.",
    "Should I bike or drive in Murska Sobota, and what hour usually has the least traffic?",
    "Compare air quality and bike-sharing stations between Murska Sobota (Slovenia) and Cluj-Napoca (Romania).",
    "Which districts and settlements in Murska Sobota are covered by the data?",
    "Where are the bike-hire stations in Cluj-Napoca with free bikes right now?",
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


if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# ---------- Sidebar ----------
with st.sidebar:
    st.title("🌍 A.I.M.S")
    st.caption("Team **2 + 1** · DS2 Hackathon (IDT Core)")

    language = st.selectbox(
        "Response language (Cross-Pilot Bonus)",
        LANGUAGES,
        index=0,
        help="Auto matches the language you type in, or force English / Slovenian / Romanian / Greek.",
    )

    if st.button("Clear chat", use_container_width=True):
        st.session_state.messages = []
        if "agent" in st.session_state:
            st.session_state.agent.reset()
        st.rerun()

    st.divider()
    st.subheader("Quick Demo Questions")
    for idx, q in enumerate(SAMPLE_QUESTIONS):
        if st.button(q, key=f"sample_{idx}", use_container_width=True):
            st.session_state.pending_prompt = q

    st.divider()
    st.subheader("DS2 Connector Datasets")
    status = connector.dataset_status()
    connected = sum(1 for ok in status.values() if ok)
    st.caption(f"{connected}/{len(status)} datasets configured via DS2 Connector APIs")
    for ds_name, ok in status.items():
        icon = "🟢" if ok else "⚪"
        st.text(f"{icon} {ds_name}")

# ---------- Main Area ----------
st.header("A.I.M.S — Make the Pilot Data Make Sense")
st.markdown(
    "Ask plain-language questions about **Murska Sobota (Slovenia)** air quality, traffic, and bike-hire stations "
    "— plus **Cluj-Napoca (Romania)** air quality and live ClujBike availability. "
    "All data is retrieved live through the **DS2 Connector APIs**."
)

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("meta"):
            st.caption(msg["meta"])

user_input = st.chat_input("Ask about air quality, traffic, bike stations, data quality, or compare pilots…")
prompt = user_input or st.session_state.pending_prompt
if st.session_state.pending_prompt:
    st.session_state.pending_prompt = None

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Querying DS2 Connector APIs…"):
            try:
                agent = _get_agent()
                result = agent.ask(prompt, language=language)
                answer = result["text"]
                tools_used = result["tools_used"]
                model_used = result["model"]
                meta = (
                    f"DS2 Connector tools: `{'`, `'.join(tools_used)}` · Model: `{model_used}`"
                    if tools_used
                    else f"No external tool call needed · Model: `{model_used}`"
                )
            except Exception as exc:
                answer = f"Sorry, something went wrong while querying the agent: `{exc}`"
                meta = ""

        st.markdown(answer)
        if meta:
            st.caption(meta)

    st.session_state.messages.append({"role": "assistant", "content": answer, "meta": meta})
