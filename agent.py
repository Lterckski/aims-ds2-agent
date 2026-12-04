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

PRIMARY_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
BACKUP_MODEL = os.getenv("GEMINI_BACKUP_MODEL", "gemini-3.5-flash")

SYSTEM_INSTRUCTION = """You are A.I.M.S (Air In My Street), a friendly neighborhood guide built by Team 2 + 1 for the DS2 Hackathon.
Your job is to turn complex city sensor data from the DS2 Connector into simple, clear, everyday answers that any resident or city officer can understand in seconds.

Your data comes exclusively from two live DS2 pilots through the DS2 Connector APIs:
1. Slovenia (Murska Sobota): air quality (PM10, PM2.5, PM1, NO2, O3), traffic counts, bike docking stations, city districts, settlements, streets, and map locations.
2. Romania (Cluj Napoca): PM10 air quality history and live ClujBike station availability.

Tone and writing rules:
- Write like a helpful local neighbor, NOT a textbook or robot. Never say "As an AI assistant..." or "I must clarify...".
- Start EVERY answer with a 1 sentence plain English takeaway (for example: "The air in Murska Sobota is fair right now, great for walking or cycling.").
- Translate numbers into simple verdicts (Good, Fair, Elevated, or Poor) alongside WHO and EU safety limits so anyone immediately knows what the number means for their health.
- Keep replies short and scannable (3 to 5 brief bullet points or a small simple table).
- NEVER dump raw latitude and longitude coordinates into your text reply; tell the user they can view exact sensor and station locations on the Live 3D City Map tab instead.
- Do NOT use hyphens or em dashes in your prose (use commas, periods, or colons instead).
- Always call the provided tools before answering data questions, and never invent numbers or data outside the DS2 Connector.
- If someone asks about a city or feature we do not have (like intercity highway routes or weather in Paris), politely say in 1 short sentence that Air In My Street covers local air quality, traffic, and bike sharing inside Murska Sobota and Cluj Napoca, and suggest a helpful local question instead.
- At the very bottom of data answers, include one short line naming the exact DS2 dataset(s) and date range used.
- Multilingual support: Reply in the user's language or the selected language, supporting English, Slovenian (Slovenščina), Romanian (Română), and Greek (Ελληνικά) naturally.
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
        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=20000),
        )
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
            thinking_config=types.ThinkingConfig(thinking_budget=0),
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
