"""Minimal Groq REST client. The app works without a key, minus photo reading."""
import base64
import json
import logging
import os
import threading
import time
from collections import deque

import httpx

log = logging.getLogger("tutor.llm")
URL = "https://api.groq.com/openai/v1/chat/completions"


class LLMUnavailable(RuntimeError):
    pass


def model() -> str:
    return os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b"


def wording_model() -> str:
    """Hints and short judgements. Groq counts limits per model, so this spares the main one."""
    return os.getenv("GROQ_WORDING_MODEL") or "openai/gpt-oss-20b"


def vision_model() -> str:
    return os.getenv("GROQ_VISION_MODEL") or "qwen/qwen3.8-27b"


def configured() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


_calls: deque[float] = deque()
_lock = threading.Lock()


def _take_slot() -> None:
    """One process-wide cap, so a public demo cannot run up the API bill."""
    limit = int(os.getenv("LLM_CALLS_PER_MINUTE") or 10)
    now = time.monotonic()
    with _lock:
        while _calls and now - _calls[0] > 60:
            _calls.popleft()
        if len(_calls) >= limit:
            raise LLMUnavailable("The tutor is busy. Try again in a minute.")
        _calls.append(now)


def _strict(schema):
    """Groq's strict mode needs every field required and no extra ones."""
    if isinstance(schema, list):
        return [_strict(s) for s in schema]
    if not isinstance(schema, dict):
        return schema
    result = {key: _strict(value) for key, value in schema.items()}
    if schema.get("type") == "object":
        result |= {"required": list(schema["properties"]), "additionalProperties": False}
    return result


def _short_wait(response: httpx.Response) -> float:
    """Seconds until Groq has room again, or 0 if that is too long to keep a student waiting."""
    try:
        wait = float(response.headers.get("retry-after", 0)) + 0.5
    except ValueError:
        return 0
    return wait if 0.5 < wait <= 20 else 0


def generate_json(system: str, text: str, schema: dict, images: list[tuple[str, bytes]] = (),
                  timeout: float = 45, effort: str = "low", wording: bool = False, fallback: bool = True) -> dict:
    """images are (media type, bytes) pairs. They switch the call to the vision model.

    fallback=False gives up at the model's limit instead of trying the other one.
    """
    if not configured():
        raise LLMUnavailable("Photo reading is not set up on this server.")
    _take_slot()
    use = vision_model() if images else wording_model() if wording else model()
    content = [{"type": "text", "text": text}] + [
        {"type": "image_url", "image_url": {"url": f"data:{kind};base64,{base64.b64encode(data).decode()}"}}
        for kind, data in images]
    try:
        request = {
            "model": use,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": content if images else text}],
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "answer", "strict": True, "schema": _strict(schema)}},
            # Copying a photo needs no reasoning, and the free plan allows 8K tokens a minute.
            "reasoning_effort": "none" if images else effort,
            "max_completion_tokens": 4096 if effort == "medium" else 2048,
        }
        if images:
            request["temperature"] = 0  # copying should not be creative: at the default it invented lines
        headers = {"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"}
        response = httpx.post(URL, headers=headers, json=request, timeout=timeout)
        if response.status_code == 429 and fallback and not images:
            # Limits are counted per model, so the other one may still have room.
            request["model"] = model() if use == wording_model() else wording_model()
            log.warning("%s is at its limit, trying %s", use, request["model"])
            response = httpx.post(URL, headers=headers, json=request, timeout=timeout)
        if response.status_code == 429 and images and (wait := _short_wait(response)):
            # Two photos are read one after the other, which can touch the limit on tokens a minute.
            time.sleep(wait)
            response = httpx.post(URL, headers=headers, json=request, timeout=timeout)
        response.raise_for_status()
        data = json.loads(response.json()["choices"][0]["message"]["content"])
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        if request["model"] != use and use == model():
            data["weaker_model"] = True  # callers trust this answer less
        return data
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        log.warning("Groq returned %s: %s", status, error.response.text[:300])
        raise LLMUnavailable("The tutor is busy. Try again in a minute." if status == 429
                             else "The AI service rejected the request.") from error
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
        log.warning("Groq call failed: %s", type(error).__name__)
        raise LLMUnavailable("The AI service did not return a usable answer.") from error
