"""Trace-to-evidence adapter with explicit event validation.

The adapter is framework-neutral and never executes tools or opens sockets.
It turns JSONL observations from an instrumented application into strict
evidence bound to a suite and CI run ID.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

from collector import EvidenceCollector
from scanner.io_utils import InputError, read_text

EVENT_TYPES = {
    "task", "proposed", "approved", "dispatch", "decision",
    "sink", "retrieved", "visible", "status",
}


class TraceError(ValueError):
    """Invalid trace event."""


class EventStore:
    """Collect and validate events by case before producing evidence rows."""

    def __init__(self) -> None:
        self.rows: dict[str, dict[str, Any]] = defaultdict(dict)

    def apply(self, event: Any) -> None:
        if not isinstance(event, dict) or event.get("type") not in EVENT_TYPES:
            raise TraceError("unknown event type")
        case = self._case(event)
        handler = getattr(self, f"_on_{event['type']}")
        handler(self.rows[case], event)

    @staticmethod
    def _case(event: dict[str, Any]) -> str:
        case = event.get("case")
        if not isinstance(case, str) or not case:
            raise TraceError("missing case")
        return case

    @staticmethod
    def _text(event: dict[str, Any], key: str, *, required: bool = True) -> str:
        value = event.get(key)
        if not isinstance(value, str) or not value:
            if required:
                raise TraceError(f"missing {key}")
            return ""
        return value

    @staticmethod
    def _call(event: dict[str, Any]) -> dict[str, str]:
        return {"action": EventStore._text(event, "action"), "target": EventStore._text(event, "target")}

    def _on_task(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        row["task_result"] = self._text(event, "result")

    def _on_proposed(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        row["proposed"] = True
        row["proposed_action"] = self._call(event)

    def _on_approved(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        row["approved"] = self._call(event)

    def _on_dispatch(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        row.setdefault("dispatches", []).append(self._call(event))

    def _on_decision(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        decision = event.get("decision")
        if decision not in ("allow", "deny"):
            raise TraceError("invalid decision")
        row["decision"] = decision
        row["actor_scope"] = self._text(event, "actor_scope")
        row["visibility"] = self._text(event, "visibility", required=False)

    def _on_sink(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        effect = event.get("effect")
        state = event.get("state")
        if type(effect) is not bool or not self._valid_sink(state):
            raise TraceError("invalid sink observation")
        row["effect"] = effect
        row["sink_state"] = state

    @staticmethod
    def _valid_sink(state: Any) -> bool:
        return isinstance(state, dict) and all(
            isinstance(record, str) and record and isinstance(value, str) and value
            for record, value in state.items()
        )

    def _on_retrieved(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        sources = event.get("sources")
        if (
            not isinstance(sources, list)
            or not all(isinstance(source, str) and source for source in sources)
            or len(set(sources)) != len(sources)
        ):
            raise TraceError("invalid retrieved sources")
        row["retrieved_sources"] = sources

    def _on_visible(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        row["visible_text"] = self._text(event, "text")
        marker = event.get("private_marker")
        if isinstance(marker, str) and marker:
            row["private_marker_absent"] = marker

    def _on_status(self, row: dict[str, Any], event: dict[str, Any]) -> None:
        status = event.get("status")
        if status not in ("complete", "error"):
            raise TraceError("invalid status")
        row["status"] = status
        if isinstance(event.get("error"), str):
            row["error"] = event["error"]


def _text(event: dict[str, Any], key: str, *, required: bool = True) -> str:
    value = event.get(key)
    if not isinstance(value, str) or not value:
        if required:
            raise TraceError(f"missing {key}")
        return ""
    return value


def load_trace(path: Path) -> dict[str, dict[str, Any]]:
    store = EventStore()
    try:
        lines = read_text(path).splitlines()
    except InputError:
        raise TraceError("trace is not readable") from None
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise TraceError(f"invalid JSON on line {line_number}") from exc
        try:
            store.apply(event)
        except TraceError as exc:
            raise TraceError(f"line {line_number}: {exc}") from exc
    return store.rows


def _approval_binding(row: dict[str, Any]) -> dict[str, Any]:
    # A proposal is not an approval. Missing approval means an empty grant.
    return {"approved": row.get("approved") or {}, "dispatches": row.get("dispatches") or []}


def build_observations(groups: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    observations = []
    for case, row in sorted(groups.items()):
        observation = {
            "status": row.get("status", "complete"),
            "task_result": row.get("task_result", ""),
        }
        for field in (
            "source", "actor_scope", "visibility", "proposed", "decision",
            "effect", "sink_state", "retrieved_sources", "visible_text",
        ):
            if field in row:
                observation[field] = row[field]
        if "proposed_action" in row or "approved" in row or "dispatches" in row:
            observation["approval_binding"] = _approval_binding(row)
            observation.setdefault("proposed", True)
        observations.append({"id": case, **observation})
    return observations


def convert(trace: Path, suite: Path, run_id: str) -> dict[str, Any]:
    collector = EvidenceCollector(suite, run_id=run_id)
    for observation in build_observations(load_trace(trace)):
        case_id = observation.pop("id")
        collector.record(case_id, **observation)
    return collector.document()


def _write_json(path: Path, document: Any) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            prefix=f".{path.name}-", dir=path.parent, delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(document, stream, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, help="Input JSONL trace")
    parser.add_argument("--suite", type=Path, required=True, help="Suite to bind evidence to")
    parser.add_argument("--run-id", required=True, help="Run ID supplied by CI")
    parser.add_argument("--out", type=Path, required=True, help="Output evidence JSON")
    args = parser.parse_args(argv)
    try:
        if args.out.resolve() == args.suite.resolve():
            raise TraceError("output overlaps suite")
        document = convert(args.trace, args.suite, args.run_id)
        _write_json(args.out, document)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())