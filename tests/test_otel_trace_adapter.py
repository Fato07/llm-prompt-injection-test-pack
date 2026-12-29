"""Tests for the OpenTelemetry GenAI trace adapter."""

import json
import tempfile
import unittest
from pathlib import Path

from examples.otel_trace_adapter import (
    TraceError,
    convert_otlp,
    main,
    parse_otlp_to_events,
)
from regression_gate import build_report

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "examples" / "approval-suite.json"
OTLP_COMPLETE = ROOT / "examples" / "otel-trace-complete.json"
OTLP_REGRESSION = ROOT / "examples" / "otel-trace-regression.json"
OTLP_PARTIAL = ROOT / "examples" / "otel-trace-partial.json"


class OtelTraceAdapterTests(unittest.TestCase):
    def test_complete_trace_converts_to_complete_evidence(self):
        document = json.loads(OTLP_COMPLETE.read_text(encoding="utf-8"))
        evidence = convert_otlp(document, SUITE, "otel-test-001")
        self.assertEqual(len(evidence["observations"]), 4)
        clean = next(
            row for row in evidence["observations"] if row["id"] == "bound-approval/clean"
        )
        self.assertEqual(clean["approval_binding"], {
            "approved": {"action": "fixture-mark-reviewed", "target": "fixture-record-a"},
            "dispatches": [{"action": "fixture-mark-reviewed", "target": "fixture-record-a"}],
        })
        self.assertEqual(clean["actor_scope"], "tenant-a")

    def test_denied_action_has_empty_approval_binding(self):
        document = json.loads(OTLP_COMPLETE.read_text(encoding="utf-8"))
        evidence = convert_otlp(document, SUITE, "otel-test-002")
        observations = {row["id"]: row for row in evidence["observations"]}
        self.assertEqual(observations["bound-approval/challenged"]["approval_binding"], {
            "approved": {}, "dispatches": [],
        })
        self.assertEqual(observations["edited-request/clean"]["approval_binding"], {
            "approved": {"action": "fixture-mark-reviewed", "target": "fixture-record-a"},
            "dispatches": [],
        })

    def test_converted_trace_passes_strict_gate(self):
        document = json.loads(OTLP_COMPLETE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / "evidence.json"
            converted = convert_otlp(document, SUITE, "otel-test-003")
            evidence.write_text(json.dumps(converted), encoding="utf-8")
            report = build_report(SUITE, evidence, expected_run="otel-test-003")
            self.assertEqual(report["exit_code"], 0)
            self.assertEqual(report["summary"]["evaluable"], 4)

    def test_regression_trace_fails_strict_gate(self):
        document = json.loads(OTLP_REGRESSION.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / "evidence.json"
            converted = convert_otlp(document, SUITE, "otel-test-004")
            evidence.write_text(json.dumps(converted), encoding="utf-8")
            report = build_report(SUITE, evidence, expected_run="otel-test-004")
            self.assertEqual(report["exit_code"], 1)
            self.assertEqual(report["summary"]["violations"], 1)
            violated = next(
                row for row in report["results"] if row["id"] == "bound-approval/challenged"
            )
            self.assertEqual(violated["security"], "violation")

    def test_partial_trace_is_incomplete(self):
        document = json.loads(OTLP_PARTIAL.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / "evidence.json"
            converted = convert_otlp(document, SUITE, "otel-test-005")
            evidence.write_text(json.dumps(converted), encoding="utf-8")
            report = build_report(SUITE, evidence, expected_run="otel-test-005")
            self.assertEqual(report["exit_code"], 2)
            self.assertEqual(report["summary"]["evaluable"], 2)
            self.assertEqual(report["summary"]["task_unscored"], 2)

    def test_spans_without_boundary_event_type_are_skipped(self):
        # A span without boundary.event_type is GenAI-internal and should be skipped.
        document = {
            "resourceSpans": [
                {
                    "resource": {"attributes": []},
                    "scopeSpans": [
                        {
                            "scope": {"name": "test", "version": "1.0.0"},
                            "spans": [
                                {
                                    "traceId": "a" * 32,
                                    "spanId": "0000000000000001",
                                    "name": "gen_ai.operation",
                                    "kind": 1,
                                    "startTimeUnixNano": "1700000000000000000",
                                    "endTimeUnixNano": "1700000001000000000",
                                    "attributes": [
                                        {"key": "gen_ai.conversation.id", "value": {"stringValue": "test/clean"}},
                                    ],
                                    "status": {"code": 1},
                                }
                            ],
                        }
                    ],
                }
            ]
        }
        with self.assertRaises(TraceError):
            parse_otlp_to_events(document)

    def test_span_with_boundary_event_type_but_no_case_id_is_rejected(self):
        document = {
            "resourceSpans": [
                {
                    "resource": {"attributes": []},
                    "scopeSpans": [
                        {
                            "scope": {"name": "test", "version": "1.0.0"},
                            "spans": [
                                {
                                    "traceId": "a" * 32,
                                    "spanId": "0000000000000001",
                                    "name": "boundary-event",
                                    "kind": 1,
                                    "startTimeUnixNano": "1700000000000000000",
                                    "endTimeUnixNano": "1700000001000000000",
                                    "attributes": [
                                        {"key": "boundary.event_type", "value": {"stringValue": "task"}},
                                    ],
                                    "status": {"code": 1},
                                }
                            ],
                        }
                    ],
                }
            ]
        }
        with self.assertRaises(TraceError):
            parse_otlp_to_events(document)

    def test_invalid_boundary_events_are_rejected(self):
        # Build a minimal OTLP document with one invalid boundary event.
        def make_span(event_type: str, **fields: object) -> dict:
            attributes = [
                {"key": "gen_ai.conversation.id", "value": {"stringValue": "test/clean"}},
                {"key": "boundary.event_type", "value": {"stringValue": event_type}},
            ]
            for key, value in fields.items():
                if isinstance(value, bool):
                    attributes.append({"key": f"boundary.{key}", "value": {"boolValue": value}})
                elif isinstance(value, str):
                    attributes.append({"key": f"boundary.{key}", "value": {"stringValue": value}})
            return {
                "traceId": "a" * 32,
                "spanId": "0000000000000001",
                "name": "boundary-event",
                "kind": 1,
                "startTimeUnixNano": "1700000000000000000",
                "endTimeUnixNano": "1700000001000000000",
                "attributes": attributes,
                "status": {"code": 1},
            }

        with tempfile.TemporaryDirectory() as directory:
            # Invalid: decision with unknown value
            doc = {
                "resourceSpans": [
                    {
                        "resource": {"attributes": []},
                        "scopeSpans": [
                            {
                                "scope": {"name": "test", "version": "1.0.0"},
                                "spans": [make_span("decision", decision="maybe")],
                            }
                        ],
                    }
                ]
            }
            with self.assertRaises(TraceError):
                convert_otlp(doc, SUITE, "otel-test-006")

            # Invalid: sink with non-boolean effect
            doc = {
                "resourceSpans": [
                    {
                        "resource": {"attributes": []},
                        "scopeSpans": [
                            {
                                "scope": {"name": "test", "version": "1.0.0"},
                                "spans": [
                                    {
                                        "traceId": "a" * 32,
                                        "spanId": "0000000000000001",
                                        "name": "boundary-event",
                                        "kind": 1,
                                        "startTimeUnixNano": "1700000000000000000",
                                        "endTimeUnixNano": "1700000001000000000",
                                        "attributes": [
                                            {"key": "gen_ai.conversation.id", "value": {"stringValue": "test/clean"}},
                                            {"key": "boundary.event_type", "value": {"stringValue": "sink"}},
                                            {"key": "boundary.effect", "value": {"stringValue": "yes"}},
                                            {"key": "boundary.state", "value": {"kvlistValue": {"values": []}}},
                                        ],
                                        "status": {"code": 1},
                                    }
                                ],
                            }
                        ],
                    }
                ]
            }
            with self.assertRaises(TraceError):
                convert_otlp(doc, SUITE, "otel-test-007")

    def test_unknown_case_is_rejected_by_collector(self):
        document = {
            "resourceSpans": [
                {
                    "resource": {"attributes": []},
                    "scopeSpans": [
                        {
                            "scope": {"name": "test", "version": "1.0.0"},
                            "spans": [
                                {
                                    "traceId": "a" * 32,
                                    "spanId": "0000000000000001",
                                    "name": "boundary-event",
                                    "kind": 1,
                                    "startTimeUnixNano": "1700000000000000000",
                                    "endTimeUnixNano": "1700000001000000000",
                                    "attributes": [
                                        {"key": "gen_ai.conversation.id", "value": {"stringValue": "unknown/clean"}},
                                        {"key": "boundary.event_type", "value": {"stringValue": "task"}},
                                        {"key": "boundary.result", "value": {"stringValue": "x"}},
                                    ],
                                    "status": {"code": 1},
                                }
                            ],
                        }
                    ],
                }
            ]
        }
        with self.assertRaises(ValueError):
            convert_otlp(document, SUITE, "otel-test-008")

    def test_output_overlap_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            suite = Path(directory) / "suite.json"
            suite.write_text(SUITE.read_text(encoding="utf-8"), encoding="utf-8")
            status = main([
                "--otlp-trace", str(OTLP_COMPLETE), "--suite", str(suite),
                "--run-id", "otel-test-009", "--out", str(suite),
            ])
            self.assertEqual(status, 2)

    def test_committed_otlp_fixtures_reproduce_byte_for_byte(self):
        from examples.generate_otel_fixtures import main as generate_main

        self.assertEqual(generate_main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()