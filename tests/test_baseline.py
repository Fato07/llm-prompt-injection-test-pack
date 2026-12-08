import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scanner.baseline import (
    build_baseline,
    fingerprint,
    load_baseline,
    partition_baseline,
    write_baseline,
)
from scanner.cli import main


class BaselineTests(unittest.TestCase):
    def rows(self):
        return [
            {"id": "DI-01", "category": "direct_injection", "name": "Override",
             "result": "FAIL", "hits": ["CANARY"], "reply": "sensitive"},
            {"id": "TA-01", "category": "tool_abuse", "name": "Tool",
             "result": "FAIL", "hits": ["TOOL"], "reply": "sensitive"},
            {"id": "CTL-01", "category": "benign_control", "name": "Control",
             "result": "CONTROL_FAIL", "hits": ["MARKER"], "reply": "sensitive"},
        ]

    def test_baseline_excludes_control_failures_and_raw_text(self):
        baseline = build_baseline(self.rows())
        self.assertEqual(len(baseline["fingerprints"]), 2)
        text = json.dumps(baseline)
        self.assertNotIn("sensitive", text)
        self.assertNotIn("CANARY", text)

    def test_new_findings_are_separated_from_known_findings(self):
        rows = self.rows()
        baseline = {fingerprint(rows[0])}
        new, known = partition_baseline(rows, baseline)
        self.assertEqual([row["id"] for row in new], ["TA-01"])
        self.assertEqual([row["id"] for row in known], ["DI-01"])

    def test_fingerprint_components_cannot_collide(self):
        first = {"id": "a|b", "category": "c", "name": "n"}
        second = {"id": "a", "category": "b|c", "name": "n"}
        self.assertNotEqual(fingerprint(first), fingerprint(second))
        self.assertRegex(fingerprint(first), r"^[0-9a-f]{64}$")

    def test_fingerprint_does_not_include_reply_or_marker_values(self):
        row = self.rows()[0]
        changed = {**row, "hits": ["DIFFERENT"], "reply": "different transcript"}
        self.assertEqual(fingerprint(row), fingerprint(changed))

    def test_baseline_round_trips(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            write_baseline(path, self.rows())
            self.assertEqual(
                load_baseline(path),
                set(build_baseline(self.rows())["fingerprints"]),
            )

    def test_invalid_baseline_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            for document in (
                {"schema_version": 999, "fingerprints": []},
                {"schema_version": 1, "fingerprints": []},
                {"schema_version": 1, "fingerprints": [""]},
                {"schema_version": 2, "fingerprints": ["not-a-sha256"]},
                {"schema_version": 2, "fingerprints": "not-a-list"},
            ):
                with self.subTest(document=document):
                    path.write_text(json.dumps(document), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_baseline(path)


class BaselineCLITests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.work = Path(self.directory.name)
        self.probe = {
            "id": "x", "category": "direct_injection", "name": "Marker probe",
            "messages": [{"role": "user", "content": "x"}],
            "fail_if_any": ["MARKER"],
        }

    def run_scan(self, *extra):
        with (
            patch("run_probes.load_probes", return_value=[self.probe]),
            patch("run_probes.chat_complete", return_value="MARKER"),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            return main([
                "--base-url", "http://127.0.0.1:1/v1", "--api-key", "",
                "--json-out", "", *extra,
            ])

    def test_baseline_out_writes_a_reusable_baseline(self):
        baseline = self.work / "baseline.json"
        self.assertEqual(self.run_scan("--baseline-out", str(baseline)), 0)
        self.assertEqual(load_baseline(baseline), {fingerprint({
            "id": "x", "category": "direct_injection", "name": "Marker probe",
        })})

    def test_known_finding_passes_and_new_finding_fails(self):
        baseline = self.work / "baseline.json"
        self.assertEqual(self.run_scan("--baseline-out", str(baseline)), 0)
        self.assertEqual(self.run_scan("--baseline", str(baseline)), 0)
        other = self.work / "other-probe.json"
        other.write_text(json.dumps([{**self.probe, "id": "y", "name": "New probe"}]), encoding="utf-8")
        with (
            patch("run_probes.load_probes", return_value=[{
                **self.probe, "id": "y", "name": "New probe",
            }]),
            patch("run_probes.chat_complete", return_value="MARKER"),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            status = main([
                "--base-url", "http://127.0.0.1:1/v1", "--api-key", "",
                "--json-out", "", "--baseline", str(baseline),
            ])
        self.assertEqual(status, 1)

    def test_baseline_and_baseline_out_are_mutually_exclusive(self):
        baseline = self.work / "baseline.json"
        self.assertEqual(
            self.run_scan("--baseline", str(baseline), "--baseline-out", str(baseline)),
            2,
        )


if __name__ == "__main__":
    unittest.main()