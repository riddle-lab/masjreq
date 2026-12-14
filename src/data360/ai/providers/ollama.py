"""Optional Ollama-style local model provider (best-effort; falls back on failure)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from data360.config.settings import get_settings


def complete(prompt: str, purpose: str = "assistant") -> str | None:
    """Return completion text or None if Ollama is unavailable."""
    settings = get_settings()
    url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
    payload = {
        "model": settings.ollama_model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0},
        "system": (
            "You are Data360 private AI for Mashreq treasury. "
            "Never suggest sending data outside the bank. Purpose=" + purpose
        ),
    }
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3) as resp:  # local ollama only
            body = json.loads(resp.read().decode("utf-8"))
        text = body.get("response")
        return str(text) if text else None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None
