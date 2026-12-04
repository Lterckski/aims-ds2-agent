"""Gemini agent for A.I.M.S (DS2 Hackathon — Team 2 + 1).

Uses `google-genai` (`client.chats.create` + `chat.send_message`) with automatic
function calling over the DS2 Connector tools in `tools.py`.
Primary model: `gemini-3.5-flash` | Backup model: `gemini-3.1-flash-lite`.
"""

from __future__ import annotations

import functools
import json
import os
import time
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import ALL_TOOLS

load_dotenv()

PRIMARY_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
BACKUP_MODEL = os.getenv("GEMINI_BACKUP_MODEL", "gemini-3.1-flash-lite")
MODEL_CHAIN = list(
    dict.fromkeys([PRIMARY_MODEL, BACKUP_MODEL, "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"])
)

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
- Every data tool returns a "data_age" note. Never call data "recent", "live" or "current" if that note says it is historical: say plainly how old it is (for example "traffic data ends on 2 Nov 2026, about a month ago").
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
            # thinking_budget=0 makes gemini-3.5-flash-lite reject every request (400); "minimal" works on both models.
            thinking_config=types.ThinkingConfig(thinking_level="minimal"),
        )
        return self.client.chats.create(model=model, config=config)

    def reset(self) -> None:
        """Start a fresh conversation."""
        self._chat = self._new_chat(self.model)

    def ask(self, message: str, language: str = "Auto") -> dict[str, Any]:
        """Send a user question to Gemini, automatically calling DS2 tools as needed.

        Retries transient 503 spikes briefly and cascades through MODEL_CHAIN if a model
        hits free-tier quota (429) or overload (503).
        """
        prompt = message.strip()
        if language and language != "Auto":
            prompt = f"[Please respond in {language}]\n{prompt}"

        # Try current model first, then the rest of MODEL_CHAIN
        candidates = [self.model] + [m for m in MODEL_CHAIN if m != self.model]
        last_err: Exception | None = None

        for candidate in candidates:
            if candidate != self.model:
                self.model = candidate
                self._chat = self._new_chat(candidate)

            for attempt in range(2):
                self._turn_tools = []
                try:
                    response = self._chat.send_message(prompt)
                    return {
                        "text": response.text or "(No text response returned.)",
                        "tools_used": list(self._turn_tools) or _extract_tool_calls(response),
                        "model": self.model,
                    }
                except Exception as exc:
                    last_err = exc
                    msg = str(exc)
                    # Retry once after a short pause on temporary 503 overload
                    if ("503" in msg or "UNAVAILABLE" in msg) and attempt == 0:
                        time.sleep(1.5)
                        continue
                    # On 429 quota or persistent error, move to next model in chain
                    break

        raise RuntimeError(
            "All Gemini models are momentarily busy or out of free quota. Please try again in a few seconds."
        ) from last_err

    def translate_texts(self, texts: list[str], target_language: str) -> list[str]:
        """Translate a list of chat messages into `target_language` in one fast API call."""
        if not texts or not target_language or target_language == "Auto":
            return texts

        payload = json.dumps(texts, ensure_ascii=False)
        prompt = (
            f"Translate every string in this JSON array into natural, everyday {target_language}. "
            "Preserve all numbers, units (µg/m³), dataset names, and markdown formatting (bold, bullets). "
            "Do not use hyphens or em dashes in prose. "
            "Return ONLY a valid JSON array of translated strings of the exact same length.\n\n"
            f"{payload}"
        )

        candidates = [self.model] + [m for m in MODEL_CHAIN if m != self.model]
        for candidate in candidates:
            for attempt in range(2):
                try:
                    resp = self.client.models.generate_content(
                        model=candidate,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            temperature=0.1,
                            response_mime_type="application/json",
                            thinking_config=types.ThinkingConfig(thinking_level="minimal"),
                        ),
                    )
                    parsed = json.loads(resp.text or "[]")
                    if isinstance(parsed, list) and len(parsed) == len(texts):
                        return [str(x) for x in parsed]
                except Exception as exc:
                    if ("503" in str(exc) or "UNAVAILABLE" in str(exc)) and attempt == 0:
                        time.sleep(1.5)
                        continue
                    break
        return texts
