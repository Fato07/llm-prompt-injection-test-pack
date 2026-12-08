#!/usr/bin/env python3
"""Backward-compatible entry point. The implementation lives in scanner/."""

import urllib.error
import urllib.request

from scanner.cli import main, parse_args
from scanner.probes import DEFAULT_PROBES, load_probes, valid_probe_message
from scanner.report import evaluate, junit_report, print_report, sarif_report
from scanner.runner import (
    CANARIES,
    MockHandler,
    _chat,
    _run_probe,
    mock_complete,
    run_diagnostic,
    start_mock,
)
from scanner.transport import chat_complete, message_text

if __name__ == "__main__":
    raise SystemExit(main())