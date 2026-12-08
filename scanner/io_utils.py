"""Bounded, strict file reads and JSON parsing.

All external files are treated as untrusted input. Reads are size-limited,
UTF-8 decoding is strict, and JSON parsing rejects duplicate keys and
nonstandard constants.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_MAX_BYTES = 8 * 1024 * 1024


class InputError(ValueError):
    """Input is malformed, too large, or unreadable."""


def read_bytes(path: Path, *, max_bytes: int = DEFAULT_MAX_BYTES) -> bytes:
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise InputError("input is not readable") from exc
    if size > max_bytes:
        raise InputError("input is too large")
    data = path.read_bytes()
    if len(data) > max_bytes:
        raise InputError("input is too large")
    return data


def read_text(path: Path, *, max_bytes: int = DEFAULT_MAX_BYTES) -> str:
    data = read_bytes(path, max_bytes=max_bytes)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InputError("input is not valid UTF-8") from exc


def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise InputError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(_: str) -> None:
    raise InputError("nonstandard JSON constant")


def read_json(path: Path, *, max_bytes: int = DEFAULT_MAX_BYTES) -> Any:
    text = read_text(path, max_bytes=max_bytes)
    try:
        return json.loads(
            text,
            object_pairs_hook=unique_keys,
            parse_constant=reject_constant,
        )
    except InputError:
        raise
    except json.JSONDecodeError as exc:
        raise InputError("invalid JSON") from exc