"""Tests for bounded, strict file and JSON input handling."""

import json
import tempfile
import unittest
from pathlib import Path

from collector import EvidenceCollector
from regression_gate import build_report, run
from scanner.baseline import load_baseline
from scanner.io_utils import DEFAULT_MAX_BYTES, InputError, read_json, read_text
from scanner.probes import load_probes
from examples.trace_adapter import TraceError, load_trace


class IOUtilsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.work = Path(self.directory.name)

    def test_invalid_utf8_is_rejected(self):
        path = self.work / "bad.json"
        path.write_bytes(b"\xff\xfe\x00")
        for call in (
            lambda: read_text(path),
            lambda: read_json(path),
            lambda: load_probes(path),
            lambda: load_baseline(path),
            lambda: load_trace(path),
            lambda: EvidenceCollector(path, run_id="run"),
            lambda: build_report(path, path, expected_run="run"),
        ):
            with self.subTest(call=call):
                with self.assertRaises((InputError, ValueError)):
                    call()

    def test_oversized_input_is_rejected_before_json_parsing(self):
        path = self.work / "large.json"
        path.write_bytes(b" " * (DEFAULT_MAX_BYTES + 1))
        with self.assertRaises(InputError):
            read_json(path)

    def test_duplicate_keys_and_nonstandard_constants_are_rejected(self):
        for content in (
            '{"schema_version": 2, "schema_version": 2}',
            '{"value": NaN}',
            '{"value": Infinity}',
            '{"value": -Infinity}',
        ):
            with self.subTest(content=content):
                path = self.work / "input.json"
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(InputError):
                    read_json(path)

    def test_strict_gate_returns_clean_error_for_invalid_utf8(self):
        path = self.work / "bad.json"
        path.write_bytes(b"\xff\xfe")
        self.assertEqual(run(path, path, None, expected_run="run"), 2)

    def test_trace_errors_are_sanitized(self):
        path = self.work / "trace.jsonl"
        path.write_text('{"type": "unknown"}\n', encoding="utf-8")
        with self.assertRaises(TraceError) as raised:
            load_trace(path)
        self.assertIn("line 1", str(raised.exception))
        self.assertNotIn('{"type"', str(raised.exception))


if __name__ == "__main__":
    unittest.main()