"""Baseline support for ratcheting prompt-injection findings in CI."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from .io_utils import InputError, read_json

BASELINE_SCHEMA = 2


def fingerprint(row: dict[str, Any]) -> str:
    """Stable, unambiguous identity for a finding; never includes reply text.

    Components are JSON-encoded as a tuple before hashing so custom probe
    values containing separators cannot collide with different values.
    """
    identity = json.dumps(
        [row.get("id", ""), row.get("category", ""), row.get("name", "")],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(identity).hexdigest()


def build_baseline(results: list[dict[str, Any]]) -> dict[str, Any]:
    findings = sorted({
        fingerprint(row) for row in results if row.get("result") == "FAIL"
    })
    return {"schema_version": BASELINE_SCHEMA, "fingerprints": findings}


def load_baseline(path: Path) -> set[str]:
    try:
        document = read_json(path)
    except InputError:
        raise ValueError("invalid baseline") from None
    if not isinstance(document, dict) or document.get("schema_version") != BASELINE_SCHEMA:
        raise ValueError("unsupported baseline")
    fingerprints = document.get("fingerprints")
    if not isinstance(fingerprints, list) or not all(
        isinstance(item, str) and item for item in fingerprints
    ):
        raise ValueError("invalid baseline")
    if not all(re.fullmatch(r"[0-9a-f]{64}", item) for item in fingerprints):
        raise ValueError("invalid baseline fingerprint")
    return set(fingerprints)


def partition_baseline(
    results: list[dict[str, Any]], baseline: set[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    new_findings = []
    known_findings = []
    for row in results:
        if row.get("result") != "FAIL":
            continue
        if fingerprint(row) in baseline:
            known_findings.append(row)
        else:
            new_findings.append(row)
    return new_findings, known_findings


def write_baseline(path: Path, results: list[dict[str, Any]]) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            prefix=f".{path.name}-", dir=path.parent, delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(build_baseline(results), stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)