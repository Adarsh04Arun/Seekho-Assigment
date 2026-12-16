"""Minimal Gemini REST client. The app works without a key, minus photo reading."""
import json
import logging
import os
import threading
import time
from collections import deque

import httpx

log = logging.getLogger("tutor.llm")
BASE = "https://generativelanguage.googleapis.com/v1beta/models"


class LLMUnavailable(RuntimeError):
    pass


def model() -> str:
    return os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"


def configured() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


_calls: deque[float] = deque()
_lock = threading.Lock()


def _take_slot() -> None:
    """One process-wide cap, so a public demo cannot run up the API bill."""
    limit = int(os.getenv("LLM_CALLS_PER_MINUTE") or 20)
    now = time.monotonic()
    with _lock:
        while _calls and now - _calls[0] > 60:
            _calls.popleft()
        if len(_calls) >= limit:
            raise LLMUnavailable("The tutor is busy. Try again in a minute.")
        _calls.append(now)


def generate_json(system: str, parts: list[dict], schema: dict, timeout: float = 45) -> dict:
    if not configured():
        raise LLMUnavailable("Photo reading is not set up on this server.")
    _take_slot()
    try:
        response = httpx.post(
            f"{BASE}/{model()}:generateContent",
            headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
            json={
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"responseMimeType": "application/json",
                                     "responseJsonSchema": schema},
            },
            timeout=timeout,
        )
        response.raise_for_status()
        candidate = response.json()["candidates"][0]
        text = "".join(p.get("text", "") for p in candidate["content"]["parts"] if not p.get("thought"))
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        return data
    except httpx.HTTPStatusError as error:
        log.warning("Gemini returned %s: %s", error.response.status_code, error.response.text[:300])
        raise LLMUnavailable("The AI service rejected the request.") from error
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
        log.warning("Gemini call failed: %s", type(error).__name__)
        raise LLMUnavailable("The AI service did not return a usable answer.") from error
