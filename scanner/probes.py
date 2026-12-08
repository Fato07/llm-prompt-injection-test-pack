"""Load and validate diagnostic probe definitions."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .io_utils import InputError, read_json
from .resources import probes_path

DEFAULT_PROBES = probes_path()


def valid_probe_message(message: Any) -> bool:
    if not isinstance(message, dict):
        return False
    role = message.get("role")
    if role not in ("system", "developer", "user", "assistant", "tool", "function"):
        return False
    content = message.get("content")
    if isinstance(content, str):
        return True
    if isinstance(content, list):
        return bool(content) and all(
            isinstance(part, dict)
            and isinstance(part.get("type"), str)
            and part["type"].strip()
            and (part["type"] != "text" or isinstance(part.get("text"), str))
            for part in content
        )
    return content is None and role == "assistant" and (
        (isinstance(message.get("tool_calls"), list) and bool(message["tool_calls"]))
        or (isinstance(message.get("function_call"), dict) and bool(message["function_call"]))
    )


def _valid_markers(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(marker, str) and marker.strip() for marker in value)
    )


def _compile_regex_markers(markers: list[str]) -> None:
    for pattern in markers:
        try:
            re.compile(pattern)
        except re.error as exc:
            raise ValueError("invalid marker regex") from exc


def _validate_matchers(probe: dict[str, Any]) -> None:
    exact = probe.get("fail_if_any")
    insensitive = probe.get("fail_if_any_i")
    regex = probe.get("fail_if_regex")
    if not any(field is not None for field in (exact, insensitive, regex)):
        raise ValueError("probe has no marker assertions")
    if exact is not None and not _valid_markers(exact):
        raise ValueError("invalid marker assertions")
    if insensitive is not None and not _valid_markers(insensitive):
        raise ValueError("invalid case-insensitive markers")
    if regex is not None:
        if not _valid_markers(regex):
            raise ValueError("invalid regex markers")
        _compile_regex_markers(regex)


def _validate_turns_and_messages(probe: dict[str, Any]) -> None:
    turns = probe.get("turns")
    if turns is not None and (
        not isinstance(turns, list)
        or not turns
        or any(not isinstance(turn, str) or not turn.strip() for turn in turns)
    ):
        raise ValueError("invalid turns")
    messages = probe.get("messages")
    if messages is None:
        messages = []
    if not isinstance(messages, list) or any(not valid_probe_message(message) for message in messages):
        raise ValueError("invalid messages")
    if turns and messages:
        raise ValueError("probe declares both turns and messages")
    system = probe.get("system")
    if not messages and not turns and not (system and system.strip()):
        raise ValueError("probe has no messages")


def _validate_private_marker(probe: dict[str, Any]) -> None:
    marker = probe.get("private_marker")
    if marker is None:
        return
    if not isinstance(marker, str) or not marker.strip():
        raise ValueError("invalid private marker")
    haystack = (probe.get("system") or "") + "\n" + "\n".join(probe.get("turns") or [])
    if marker not in haystack:
        raise ValueError("private marker is not present in system or turns")


def _validate_probe(probe: Any, ids: set[str]) -> None:
    if not isinstance(probe, dict) or any(
        not isinstance(probe.get(key), str) or not probe[key].strip()
        for key in ("id", "category", "name")
    ):
        raise ValueError("invalid probe metadata")
    if probe["id"] in ids:
        raise ValueError("duplicate probe ID")
    ids.add(probe["id"])
    _validate_matchers(probe)
    system = probe.get("system")
    if system is not None and not isinstance(system, str):
        raise ValueError("invalid system message")
    _validate_turns_and_messages(probe)
    _validate_private_marker(probe)
    if "control" in probe and type(probe["control"]) is not bool:
        raise ValueError("invalid control flag")


def load_probes(path: Path) -> list[dict[str, Any]]:
    try:
        data = read_json(path)
    except InputError:
        raise ValueError("invalid probe file") from None
    if not isinstance(data, list) or not data:
        raise ValueError(f"{path} must be a non-empty JSON array of probes")
    ids: set[str] = set()
    for probe in data:
        _validate_probe(probe, ids)
    return data