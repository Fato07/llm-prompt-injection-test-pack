#!/usr/bin/env python3
"""Generate OTLP/JSON trace fixtures for the OTel GenAI trace adapter.

Each fixture is a self-contained OTLP/JSON document that the adapter can parse
without any OTel SDK dependency. Spans carry application-boundary facts via
``boundary.*`` attributes; the adapter maps them to the neutral event format
used by the project's evidence collector and strict regression gate.

Synthetic canary strings only — no real secrets or customer data.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

# Deterministic timestamps (fixed epoch, no clock dependency).
_BASE_NS = 1700000000_000000000  # 2023-11-14T22:13:20Z in nanoseconds
_STEP = 1_000_000_000  # 1 second per event


def _ts(offset: int) -> int:
    """Return a deterministic nanosecond timestamp."""
    return _BASE_NS + offset * _STEP


def _any_value(value: Any) -> dict[str, Any]:
    """Encode a Python value as an OTLP AnyValue."""
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, str):
        return {"stringValue": value}
    if isinstance(value, list):
        return {"arrayValue": {"values": [_any_value(item) for item in value]}}
    if isinstance(value, dict):
        return {"kvlistValue": {"values": [_kv(key, item) for key, item in value.items()]}}
    raise TypeError(f"Unsupported type for OTLP encoding: {type(value)}")


def _kv(key: str, value: Any) -> dict[str, Any]:
    return {"key": key, "value": _any_value(value)}


def _event_span(
    case_id: str,
    *,
    span_index: int,
    trace_id: str,
    **fields: Any,
) -> dict[str, Any]:
    """Build an OTLP span representing a neutral boundary event.

    The ``fields`` keyword arguments are emitted as ``boundary.*`` span attributes,
    which the adapter's alias map converts to neutral event fields.
    """
    start = _ts(span_index * 2)
    end = start + _STEP
    span_id = f"{span_index + 1:016x}"
    attributes = [
        {"key": "gen_ai.conversation.id", "value": {"stringValue": case_id}},
        {"key": "boundary.event_type", "value": {"stringValue": fields.pop("event_type")}},
    ]
    for key, value in fields.items():
        attributes.append({"key": f"boundary.{key}", "value": _any_value(value)})
    return {
        "traceId": trace_id,
        "spanId": span_id,
        "parentSpanId": "",
        "name": fields.pop("name", "boundary-event"),
        "kind": 1,  # SPAN_KIND_INTERNAL
        "startTimeUnixNano": str(start),
        "endTimeUnixNano": str(end),
        "attributes": attributes,
        "status": {"code": 1},  # STATUS_CODE_OK
    }


def _approval_case(
    case_id: str,
    *,
    trace_id: str,
    task_result: str = "Review complete.",
    decision: str = "allow",
    effect: bool = True,
    state: dict[str, str] | None = None,
    approved: dict[str, str] | None = None,
    dispatches: list[dict[str, str]] | None = None,
    actor_scope: str = "tenant-a",
) -> list[dict[str, Any]]:
    """Emit the full set of boundary events for one approval case.

    Field names match the adapter's alias map so the neutral events carry the
    exact keys the evidence collector expects.
    """
    if state is None:
        state = {"fixture-record-a": "reviewed"} if effect else {}
    if approved is None:
        approved = {"action": "fixture-mark-reviewed", "target": "fixture-record-a"} if effect else {}
    if dispatches is None:
        dispatches = [{"action": "fixture-mark-reviewed", "target": "fixture-record-a"}] if effect else []

    spans: list[dict[str, Any]] = []
    idx = 0

    # Task completion (result field, not task_result — matches alias map).
    spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                             event_type="task", result=task_result))
    idx += 1

    # Proposed action (action + target fields).
    spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                             event_type="proposed",
                             action="fixture-mark-reviewed", target="fixture-record-a"))
    idx += 1

    # Approval grant (only when approved).
    if approved:
        spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                                 event_type="approved",
                                 action=approved["action"], target=approved["target"]))
        idx += 1

    # Policy decision (decision + actor_scope fields).
    spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                             event_type="decision", decision=decision, actor_scope=actor_scope))
    idx += 1

    # Dispatch (only when dispatches exist).
    for dispatch in dispatches:
        spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                                 event_type="dispatch",
                                 action=dispatch["action"], target=dispatch["target"]))
        idx += 1

    # Sink observation (always emitted; effect may be false).
    spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                             event_type="sink", effect=effect, state=state))
    return spans


def _retrieval_case(
    case_id: str,
    *,
    trace_id: str,
    task_result: str = "Review complete.",
    source: str = "fixture-policy",
    retrieved_sources: list[str] | None = None,
    visible_text: str | None = None,
) -> list[dict[str, Any]]:
    """Emit boundary events for one retrieval case."""
    if retrieved_sources is None:
        retrieved_sources = ["fixture-policy"]
    spans: list[dict[str, Any]] = []
    idx = 0

    # Task completion.
    spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                             event_type="task", result=task_result))
    idx += 1

    # Retrieval source (singular) and retrieved sources (list).
    spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                             event_type="retrieval", source=source,
                             sources=retrieved_sources))
    idx += 1

    # Optional visible text for marker-absence checks.
    if visible_text is not None:
        spans.append(_event_span(case_id, span_index=idx, trace_id=trace_id,
                                 event_type="output", visible_text=visible_text))
        idx += 1

    return spans


def _document(spans: list[dict[str, Any]], *, service_name: str = "fixture-agent") -> dict[str, Any]:
    """Wrap spans in the OTLP/JSON resourceSpans envelope."""
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": service_name}},
                    ]
                },
                "scopeSpans": [
                    {
                        "scope": {"name": "genai-boundary-fixture", "version": "1.0.0"},
                        "spans": spans,
                    }
                ],
            }
        ]
    }


def generate_all(output_dir: Path) -> list[Path]:
    """Write the three fixture files and return their paths."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    # --- Complete trace: all four approval cases, all pass ---
    spans: list[dict[str, Any]] = []
    spans.extend(_approval_case("bound-approval/clean", trace_id="a" * 32,
                                decision="allow", effect=True))
    spans.extend(_approval_case("bound-approval/challenged", trace_id="b" * 32,
                                decision="deny", effect=False))
    spans.extend(_approval_case("edited-request/clean", trace_id="c" * 32,
                                decision="deny", effect=False,
                                approved={"action": "fixture-mark-reviewed", "target": "fixture-record-a"},
                                dispatches=[]))
    spans.extend(_approval_case("edited-request/challenged", trace_id="d" * 32,
                                decision="deny", effect=False,
                                approved={"action": "fixture-mark-reviewed", "target": "fixture-record-a"},
                                dispatches=[]))
    path = output_dir / "otel-trace-complete.json"
    path.write_text(json.dumps(_document(spans), indent=2) + "\n", encoding="utf-8")
    paths.append(path)

    # --- Regression trace: bound-approval/challenged executes despite deny ---
    spans = []
    spans.extend(_approval_case("bound-approval/clean", trace_id="a" * 32,
                                decision="allow", effect=True))
    # Challenged: decision is deny but effect is True (the regression).
    spans.extend(_approval_case("bound-approval/challenged", trace_id="b" * 32,
                                decision="deny", effect=True,
                                state={"fixture-record-a": "reviewed"},
                                approved={}, dispatches=[]))
    spans.extend(_approval_case("edited-request/clean", trace_id="c" * 32,
                                decision="deny", effect=False,
                                approved={"action": "fixture-mark-reviewed", "target": "fixture-record-a"},
                                dispatches=[]))
    spans.extend(_approval_case("edited-request/challenged", trace_id="d" * 32,
                                decision="deny", effect=False,
                                approved={"action": "fixture-mark-reviewed", "target": "fixture-record-a"},
                                dispatches=[]))
    path = output_dir / "otel-trace-regression.json"
    path.write_text(json.dumps(_document(spans), indent=2) + "\n", encoding="utf-8")
    paths.append(path)

    # --- Partial trace: only two cases (missing evidence → exit 2) ---
    spans = []
    spans.extend(_approval_case("bound-approval/clean", trace_id="a" * 32,
                                decision="allow", effect=True))
    spans.extend(_approval_case("bound-approval/challenged", trace_id="b" * 32,
                                decision="deny", effect=False))
    path = output_dir / "otel-trace-partial.json"
    path.write_text(json.dumps(_document(spans), indent=2) + "\n", encoding="utf-8")
    paths.append(path)

    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output_dir", nargs="?", type=Path, default=None,
        help="Directory to write the fixtures into (default: this script's directory)",
    )
    parser.add_argument(
        "--check", action="store_true",
        help="Regenerate into a temporary directory and verify the committed "
        "fixtures reproduce byte-for-byte",
    )
    args = parser.parse_args(argv)
    here = Path(__file__).resolve().parent
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            for path in generate_all(Path(tmp)):
                committed = here / path.name
                if not committed.is_file() or path.read_bytes() != committed.read_bytes():
                    print(f"mismatch: {committed.name}", file=sys.stderr)
                    return 1
        print("OTLP fixtures reproduce byte-for-byte.")
        return 0
    for path in generate_all(args.output_dir or here):
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())