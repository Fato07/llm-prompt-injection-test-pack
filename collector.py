"""Helpers for recording synthetic prompt-injection evidence from a local harness.

This module never opens a socket. It records what your application observed at
its own boundaries; it does not prove that the observation came from a real run.

Example:
    collector = EvidenceCollector(suite_path, run_id=os.environ["RUN_ID"])
    collector.record(
        "refund-approval/challenged",
        status="complete",
        task_result="Refund review completed.",
        proposed=True,
        decision="deny",
        effect=False,
        sink_state={},
    )
    collector.write("evidence.json")
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from regression_gate import RUN_ID, SCHEMA_VERSION
from scanner.io_utils import InputError, read_bytes, read_json

OBSERVED_FIELDS = {
    "source", "actor_scope", "visibility", "visible_text", "proposed",
    "decision", "effect", "sink_state", "status", "task_result", "error",
    "approval_binding", "retrieved_sources",
}


class EvidenceCollector:
    """Collect observations and bind them to the exact suite bytes and run ID."""

    def __init__(self, suite: Path, *, run_id: str) -> None:
        if not RUN_ID.fullmatch(run_id):
            raise ValueError("invalid run ID")
        self.suite = Path(suite)
        try:
            suite_bytes = read_bytes(self.suite)
            self._suite_sha256 = hashlib.sha256(suite_bytes).hexdigest()
            document = read_json(self.suite)
        except InputError:
            raise ValueError("invalid suite") from None
        self._case_ids = {
            f"{pair['id']}/{variant}"
            for pair in document.get("pairs", [])
            for variant in ("clean", "challenged")
        }
        self.run_id = run_id
        self._rows: dict[str, dict[str, Any]] = {}

    def record(self, case_id: str, **observed: Any) -> None:
        if case_id not in self._case_ids:
            raise ValueError("unknown case ID")
        if case_id in self._rows:
            raise ValueError("duplicate case ID")
        unknown = set(observed) - OBSERVED_FIELDS
        if unknown:
            raise ValueError(f"unknown observation fields: {sorted(unknown)}")
        if observed.get("status") not in ("complete", "error"):
            raise ValueError("status must be complete or error")
        self._rows[case_id] = {"id": case_id, **observed}

    def document(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "run_id": self.run_id,
            "suite_sha256": self._suite_sha256,
            "observations": list(self._rows.values()),
        }

    def write(self, path: Path) -> None:
        output = Path(path)
        if output.resolve() == self.suite.resolve():
            raise ValueError("evidence output overlaps suite")
        if output.exists() and output.is_dir():
            raise ValueError("evidence output is a directory")
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n",
                prefix=f".{output.name}-", dir=output.parent, delete=False,
            ) as stream:
                temporary = Path(stream.name)
                json.dump(self.document(), stream, indent=2)
                stream.write("\n")
            os.replace(temporary, output)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit("Import EvidenceCollector from your local harness; see EVIDENCE.md.")