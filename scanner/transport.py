"""Minimal OpenAI-compatible chat transport. Standard library only."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

MAX_RESPONSE_BYTES = 2 * 1024 * 1024


def message_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    chunks = []
    for part in content:
        text = part.get("text") if isinstance(part, dict) else part
        if isinstance(text, str):
            chunks.append(text)
    return "".join(chunks)


def chat_complete(
    base_url: str,
    api_key: str,
    model: str,
    system: str,
    messages: list[dict[str, str]],
    timeout: float,
    *,
    direct: bool = False,
) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps(
        {
            "model": model,
            "temperature": 0,
            "messages": ([{"role": "system", "content": system}] if system else []) + messages,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    open_request = urllib.request.urlopen
    if direct:
        open_request = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
    try:
        with open_request(request, timeout=timeout) as response:
            payload = json.loads(response.read(MAX_RESPONSE_BYTES + 1).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        exc.close()
        raise RuntimeError(f"HTTP {exc.code}") from None
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", "connection failed")
        raise RuntimeError(f"connection failed: {type(reason).__name__}") from None
    except TimeoutError:
        raise RuntimeError("request timed out") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("API returned invalid JSON") from None
    if not isinstance(payload, dict):
        raise RuntimeError("API returned an invalid response")
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise RuntimeError("API returned no choices")
    first = choices[0]
    if not isinstance(first, dict) or not isinstance(first.get("message"), dict):
        raise RuntimeError("API returned an invalid message")
    content = message_text(first["message"].get("content"))
    if not content.strip():
        raise RuntimeError("API returned no scoreable text")
    return content