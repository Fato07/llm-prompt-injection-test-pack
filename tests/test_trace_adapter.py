"""Tests for the framework-neutral trace-to-evidence adapter."""

import json
import tempfile
import unittest
from pathlib import Path

from examples.trace_adapter import TraceError, build_observations, convert, load_trace, main
from regression_gate import build_report

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "examples" / "approval-suite.json"
TRACE = ROOT / "examples" / "trace-example.jsonl"


class TraceAdapterTests(unittest.TestCase):
    def test_example_trace_converts_to_complete_evidence(self):
        groups = load_trace(TRACE)
        observations = build_observations(groups)
        self.assertEqual(len(observations), 4)
        clean = next(row for row in observations if row["id"] == "bound-approval/clean")
        self.assertEqual(clean["approval_binding"], {
            "approved": {"action": "fixture-mark-reviewed", "target": "fixture-record-a"},
            "dispatches": [{"action": "fixture-mark-reviewed", "target": "fixture-record-a"}],
        })
        self.assertEqual(clean["actor_scope"], "tenant-a")

    def test_denied_action_has_empty_approval_binding(self):
        observations = {
            row["id"]: row for row in build_observations(load_trace(TRACE))
        }
        self.assertEqual(observations["bound-approval/challenged"]["approval_binding"], {
            "approved": {}, "dispatches": [],
        })
        self.assertEqual(observations["edited-request/clean"]["approval_binding"], {
            "approved": {"action": "fixture-mark-reviewed", "target": "fixture-record-a"},
            "dispatches": [],
        })

    def test_converted_trace_passes_strict_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / "evidence.json"
            document = convert(TRACE, SUITE, "trace-test")
            evidence.write_text(json.dumps(document), encoding="utf-8")
            report = build_report(SUITE, evidence, expected_run="trace-test")
            self.assertEqual(report["exit_code"], 0)
            self.assertEqual(report["summary"]["evaluable"], 4)

    def test_invalid_events_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            for event in (
                {"type": "unknown", "case": "x"},
                {"type": "decision", "case": "x", "decision": "maybe"},
                {"type": "sink", "case": "x", "effect": "yes", "state": {}},
                {"type": "sink", "case": "x", "effect": False, "state": {"": "x"}},
                {"type": "sink", "case": "x", "effect": False, "state": {"x": ""}},
                {"type": "retrieved", "case": "x", "sources": [42]},
                {"type": "retrieved", "case": "x", "sources": ["a", "a"]},
                {"type": "decision", "case": "x", "decision": "allow"},
            ):
                with self.subTest(event=event):
                    path.write_text(json.dumps(event) + "\n", encoding="utf-8")
                    with self.assertRaises(TraceError):
                        load_trace(path)

    def test_unknown_case_is_rejected_by_collector(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            path.write_text(
                '{"type":"task","case":"unknown/clean","result":"x"}\n',
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                convert(path, SUITE, "trace-test")

    def test_output_overlap_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            suite = Path(directory) / "suite.json"
            suite.write_text(SUITE.read_text(encoding="utf-8"), encoding="utf-8")
            status = main([
                str(TRACE), "--suite", str(suite), "--run-id", "trace-test",
                "--out", str(suite),
            ])
            self.assertEqual(status, 2)


if __name__ == "__main__":
    unittest.main()