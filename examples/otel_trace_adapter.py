"""Convert an OpenTelemetry GenAI trace export into strict evidence.

This module is a producer, not a runner. It reads an OTLP/JSON trace
export (the standard OTel wire format) and produces the same evidence
document that trace_adapter.py produces from the project's neutral JSONL
event format.

The GenAI semantic conventions are used for span identification
(gen_ai.conversation.id carries the case ID). The application-boundary
facts that the GenAI conventions do not model -- approval bindings, sink
state, retrieval provenance -- are carried in span attributes with a
documented boundary.* prefix. This keeps the adapter honest: it maps
what the application observed, it does not invent approvals.

The OTel SDK is NOT imported. The adapter parses the JSON encoding of
OTLP traces directly, so it works offline with zero runtime dependencies.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from collector import EvidenceCollector
from examples.trace_adapter import EventStore, TraceError, build_observations

BOUNDARY_PREFIX = "boundary."
# Neutral event field names that differ from their boundary.* attribute key.
# Everything else maps by stripping the boundary.* prefix.
_FIELD_ALIASES = {
    "boundary.event_type": "type",
    "boundary.result": "result",
    "boundary.action": "action",
    "boundary.target": "target",
    "boundary.decision": "decision",
    "boundary.actor_scope": "actor_scope",
    "boundary.visibility": "visibility",
    "boundary.effect": "effect",
    "boundary.state": "state",
    "boundary.source": "source",
    "boundary.sources": "sources",
    "boundary.text": "text",
    "boundary.private_marker": "private_marker",
    "boundary.status": "status",
    "boundary.error": "error",
}


def _unwrap_any_value(value: dict[str, Any]) -> Any:
    """Unwrap a single OTLP AnyValue to a native Python type."""
    if "stringValue" in value:
        return value["stringValue"]
    if "boolValue" in value:
        return value["boolValue"]
    if "intValue" in value:
        return int(value["intValue"])
    if "doubleValue" in value:
        return value["doubleValue"]
    if "arrayValue" in value:
        return [
            _unwrap_any_value(item.get("value", {}))
            for item in value["arrayValue"].get("values", [])
        ]
    if "kvlistValue" in value:
        return _flatten_attributes(value["kvlistValue"].get("values", []))
    return None


def _flatten_attributes(attributes: list[dict[str, Any]]) -> dict[str, Any]:
    """Convert an OTLP attribute list (typed AnyValue) to a flat dict."""
    return {attr["key"]: _unwrap_any_value(attr.get("value", {})) for attr in attributes}


def _extract_spans(document: dict[str, Any]) -> list[dict[str, Any]]:
    """Walk the OTLP resourceSpans structure and collect all spans."""
    spans: list[dict[str, Any]] = []
    for resource_span in document.get("resourceSpans", []):
        for scope_span in resource_span.get("scopeSpans", []):
            spans.extend(scope_span.get("spans", []))
    return spans


def _span_to_event(span: dict[str, Any]) -> dict[str, Any] | None:
    """Map one OTel span to a neutral boundary event.

    A span carries a boundary fact when it has a boundary.event_type
    attribute. The case ID comes from gen_ai.conversation.id. Spans
    without boundary.event_type are GenAI-internal and carry no boundary
    fact, so they are skipped.
    """
    attrs = _flatten_attributes(span.get("attributes", []))
    event_type = attrs.get(f"{BOUNDARY_PREFIX}event_type")
    if event_type is None:
        return None

    case = attrs.get("gen_ai.conversation.id")
    if not isinstance(case, str) or not case:
        raise TraceError(
            f"span '{span.get('name', '?')}' has {BOUNDARY_PREFIX}event_type "
            "but no gen_ai.conversation.id; the case ID is required"
        )

    event: dict[str, Any] = {"type": event_type, "case": case}
    for key, value in attrs.items():
        neutral_key = _FIELD_ALIASES.get(key)
        if neutral_key is not None and neutral_key != "type":
            event[neutral_key] = value
    return event


def parse_otlp_to_events(document: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert an OTLP/JSON trace document to neutral boundary events."""
    events = []
    for span in _extract_spans(document):
        event = _span_to_event(span)
        if event is not None:
            events.append(event)
    if not events:
        raise TraceError("OTLP document contains no boundary spans")
    return events


def convert_otlp(document: dict[str, Any], suite: Path, run_id: str) -> dict[str, Any]:
    """Convert an OTLP/JSON trace document to a strict evidence document.

    Reuses the same EventStore validation and EvidenceCollector binding as
    the neutral JSONL adapter, so the evidence contract is identical.
    """
    store = EventStore()
    for event in parse_otlp_to_events(document):
        store.apply(event)
    collector = EvidenceCollector(suite, run_id=run_id)
    for observation in build_observations(store.rows):
        case_id = observation.pop("id")
        collector.record(case_id, **observation)
    return collector.document()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--otlp-trace", required=True, type=Path)
    parser.add_argument("--suite", required=True, type=Path)
    parser.add_argument("--run-id", required=True, help="Run ID supplied by CI")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.out.resolve() == args.suite.resolve():
            raise TraceError("output overlaps suite")
        with args.otlp_trace.open(encoding="utf-8") as handle:
            document = json.load(handle)
        evidence = convert_otlp(document, args.suite, args.run_id)
        args.out.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (TraceError, OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())