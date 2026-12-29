"""Locate bundled probe, fixture, example, and schema files.

Works both from a source checkout and from an installed wheel. The lookup never
uses the current working directory, so a package cannot accidentally read a
nearby checkout or an unrelated file.
"""

from __future__ import annotations

import os
import sysconfig
from pathlib import Path

DATA_DIRECTORY = "share/llm-prompt-injection-test-pack"


def checkout_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _candidate_roots() -> tuple[Path, ...]:
    roots = []
    override = os.environ.get("LLM_PROMPT_INJECTION_DATA")
    if override:
        roots.append(Path(override))
    checkout = checkout_root()
    if (checkout / "probes.json").is_file():
        # Source checkout: its files are authoritative, even if a different
        # version is installed in the active Python environment.
        roots.append(checkout)
        roots.append(checkout / DATA_DIRECTORY)
    else:
        roots.append(Path(sysconfig.get_path("data")) / DATA_DIRECTORY)
        roots.append(checkout / DATA_DIRECTORY)
    return tuple(roots)


def resource_path(*parts: str) -> Path:
    """Return the first existing resource, or the preferred location."""
    relative = Path(*parts)
    for root in _candidate_roots():
        candidate = root / relative
        if candidate.is_file():
            return candidate
    return _candidate_roots()[0] / relative


def probes_path() -> Path:
    override = os.environ.get("LLM_PROMPT_INJECTION_PROBES")
    if override:
        return Path(override)
    return resource_path("probes.json")


def fixture_path(name: str) -> Path:
    return resource_path("fixtures", name)


def example_suite_path(name: str) -> Path:
    return resource_path("examples", name)


def schema_path(name: str) -> Path:
    return resource_path("schemas", name)


def otel_trace_path(name: str) -> Path:
    return resource_path("otel-traces", name)