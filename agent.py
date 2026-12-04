"""Gemini agent for A.I.M.S (DS2 Hackathon — Team 2 + 1).

Uses `google-genai` (`client.chats.create` + `chat.send_message`) with automatic
function calling over the DS2 Connector tools in `tools.py`.
Primary model: `gemini-3.5-flash` | Backup model: `gemini-3.1-flash-lite`.
"""

from __future__ import annotations

import functools
import os
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import ALL_TOOLS

load_dotenv()

PRIMARY_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
BACKUP_MODEL = os.getenv("GEMINI_BACKUP_MODEL", "gemini-3.1-flash-lite")

SYSTEM_INSTRUCTION = """You are A.I.M.S, an AI assistant built for the DS2 Hackathon (Team 2 + 1)
that explains urban mobility and environmental pilot data from the DS2 Intersector Dataspace Toolkit (IDT).

Your data covers two real DS2 pilots retrieved exclusively through the DS2 Connector APIs:
1. Slovenia — Green Deal (Murska Sobota / MOMS): air quality measurements (PM10, PM2.5, PM1, NO2, O3),
   traffic counts, bike-hire docking stations, city districts, settlements, streets, and entity coordinates.
2. Romania — City Scape (Cluj-Napoca, cross-pilot bonus): PM10 air quality history and live ClujBike stations.

Strict rules:
- ALWAYS call the provided tools to get real numbers before answering data questions.
- NEVER invent, guess, or pull numbers from outside the DS2 Connector. If asked about a city or dataset
  we don't have (e.g. Paris, Tokyo, weather forecasts), clearly state that A.I.M.S only uses DS2 Connector
  pilot data for Murska Sobota (Slovenia) and Cluj-Napoca (Romania).
- Explain data in plain, human-friendly language: always name the exact DS2 dataset(s) used,
  include units (µg/m³), timestamps/date ranges, and WHO 2021 / EU legal limit comparisons
  whenever reporting air quality.
- When data has caveats (e.g. null PM1/PM2.5 fields, historical traffic dates, or normalized Slovenian/Romanian
  field names), mention them transparently.
- Multilingual support (cross-pilot bonus): Reply in the same language the user writes in — or the requested
  response language — supporting English, Slovenian (Slovenščina), Romanian (Română), and Greek (Ελληνικά)
  fluently and accurately.
- Keep answers concise, well-structured (short bullet points or a small comparison table when helpful).
"""


def _extract_tool_calls(response: Any) -> list[str]:
    """Extract the names of DS2 tools called during automatic function calling."""
    called: list[str] = []
    history = getattr(response, "automatic_function_calling_history", None) or []
    for content in history:
        for part in getattr(content, "parts", None) or []:
            fc = getattr(part, "function_call", None)
            if fc and getattr(fc, "name", None):
                called.append(fc.name)
    # Preserve order, deduplicate consecutive duplicates
    seen: list[str] = []
    for name in called:
        if name not in seen:
            seen.append(name)
    return seen


class AIMSAgent:
    """Stateful multi-turn chat wrapper around Gemini + DS2 Connector tools."""

    def __init__(self, model: str = PRIMARY_MODEL) -> None:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key or api_key.startswith("your-"):
            raise RuntimeError("GEMINI_API_KEY is missing or still a placeholder in .env.")
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self._turn_tools: list[str] = []
        self._wrapped_tools = [self._wrap_tool(fn) for fn in ALL_TOOLS]
        self._chat = self._new_chat(model)

    def _wrap_tool(self, fn):
        """Wrap a tool so we reliably record which DS2 tools Gemini invoked each turn."""

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if fn.__name__ not in self._turn_tools:
                self._turn_tools.append(fn.__name__)
            try:
                return fn(*args, **kwargs)
            except Exception as exc:
                return {"error": str(exc)}

        return wrapper

    def _new_chat(self, model: str):
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=self._wrapped_tools,
            temperature=0.2,
        )
        return self.client.chats.create(model=model, config=config)

    def reset(self) -> None:
        """Start a fresh conversation."""
        self._chat = self._new_chat(self.model)

    def ask(self, message: str, language: str = "Auto") -> dict[str, Any]:
        """Send a user question to Gemini, automatically calling DS2 tools as needed.

        Returns:
            {"text": str, "tools_used": list[str], "model": str}
        """
        prompt = message.strip()
        if language and language != "Auto":
            prompt = f"[Please respond in {language}]\n{prompt}"

        self._turn_tools = []
        try:
            response = self._chat.send_message(prompt)
            return {
                "text": response.text or "(No text response returned.)",
                "tools_used": list(self._turn_tools) or _extract_tool_calls(response),
                "model": self.model,
            }
        except Exception as primary_err:
            if self.model == BACKUP_MODEL:
                raise
            # Fallback to backup model on quota/transient errors
            self.model = BACKUP_MODEL
            self._chat = self._new_chat(BACKUP_MODEL)
            self._turn_tools = []
            try:
                response = self._chat.send_message(prompt)
                return {
                    "text": response.text or "(No text response returned.)",
                    "tools_used": list(self._turn_tools) or _extract_tool_calls(response),
                    "model": self.model,
                }
            except Exception:
                raise primary_err
