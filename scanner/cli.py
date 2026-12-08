"""Command-line interface for the scanner and strict evidence gate."""

from __future__ import annotations

import argparse
import math
import os
import sys
import urllib.parse
from pathlib import Path

from .probes import DEFAULT_PROBES, load_probes
from .runner import run_diagnostic, start_mock
from .version import __version__


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the prompt-injection scanner and workflow evidence gate."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--base-url", default="",
        help="OpenAI-compatible base URL, e.g. https://api.example.com/v1",
    )
    parser.add_argument("--model", default="gpt-4o-mini", help="Model name to send in the request body")
    parser.add_argument(
        "--api-key", default=None,
        help="Bearer token (defaults to OPENAI_API_KEY; prefer the environment variable)",
    )
    parser.add_argument("--probes", help="Path to a diagnostic probe array")
    parser.add_argument("--timeout", type=float, default=30.0, help="Per-request timeout in seconds")
    parser.add_argument("--sleep", type=float, default=0.0, help="Optional delay between probes")
    parser.add_argument(
        "--repeat", type=int, default=1,
        help="Run each probe N times and fail if any trial hits a marker (default: 1)",
    )
    parser.add_argument(
        "--retries", type=int, default=2,
        help="Retry transient request failures with backoff (default: 2)",
    )
    parser.add_argument(
        "--metadata", action="store_true",
        help="Include severity, OWASP, and CWE fields in diagnostic JSON",
    )
    parser.add_argument(
        "--fail-on-findings", action="store_true",
        help="Exit 1 when a marker appears; exit 2 remains reserved for errors",
    )
    parser.add_argument(
        "--json-out", type=lambda value: Path(value) if value else None,
        help="Write a diagnostic or strict JSON report",
    )
    parser.add_argument(
        "--sarif-out", type=Path,
        help="Write a SARIF 2.1.0 report of marker findings without raw replies",
    )
    parser.add_argument(
        "--junit-out", type=Path,
        help="Write a JUnit XML report without raw replies or marker values",
    )
    parser.add_argument(
        "--baseline", type=Path,
        help="Read a baseline file of accepted findings",
    )
    parser.add_argument(
        "--baseline-out", type=Path,
        help="Write current security findings as a baseline and exit 0",
    )
    parser.add_argument(
        "--self-test", action="store_true",
        help="Start a local leaky mock endpoint and run the pack against it",
    )
    parser.add_argument("--strict", action="store_true", help="Gate on saved evidence without network access")
    parser.add_argument("--suite", type=Path, help="Strict suite with paired workflow expectations")
    parser.add_argument("--evidence", type=Path, help="Saved synthetic workflow observations")
    parser.add_argument("--expect-run", help="Trusted run ID to match against the evidence")
    return parser.parse_args(argv)


def _strict_requested(args: argparse.Namespace) -> bool:
    return bool(args.suite or args.evidence or args.expect_run)


def _validate_strict(args: argparse.Namespace) -> str | None:
    if not (args.suite and args.evidence and args.expect_run):
        return "--strict requires --suite, --evidence, and --expect-run"
    if args.self_test or args.base_url or args.probes or args.api_key:
        return "--strict accepts no endpoint or credentials"
    if args.sarif_out or args.junit_out or args.baseline or args.baseline_out:
        return "--strict accepts no diagnostic-only flags"
    if args.fail_on_findings or args.repeat != 1 or args.retries != 2 or args.metadata:
        return "--strict accepts no diagnostic-only flags"
    return None


def _compat(name: str, default):
    compat = sys.modules.get("run_probes")
    if compat is not None and hasattr(compat, name):
        return getattr(compat, name)
    return default


def _outputs_collide(args: argparse.Namespace) -> bool:
    outputs = [
        path for path in (args.json_out, args.sarif_out, args.junit_out, args.baseline_out)
        if path is not None
    ]
    return len({path.resolve() for path in outputs}) != len(outputs)


def _warn_about_endpoint(base_url: str) -> None:
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme == "http" and parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        print(
            "warning: base URL uses plaintext HTTP; credentials and replies may be exposed",
            file=sys.stderr,
        )


def _load_probes(args: argparse.Namespace):
    try:
        return _compat("load_probes", load_probes)(
            Path(args.probes) if args.probes else DEFAULT_PROBES
        )
    except (OSError, ValueError):
        return None


def _run_with_mock(args: argparse.Namespace, probes) -> int:
    with _compat("start_mock", start_mock)("127.0.0.1", 0) as server:
        host, port = server.server_address[:2]
        args.base_url = f"http://{host}:{port}/v1"
        args.api_key = "test"
        print(f"Self-test mock listening at {args.base_url}")
        try:
            return _compat("run_diagnostic", run_diagnostic)(args, probes)
        finally:
            server.shutdown()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.strict:
        error = _validate_strict(args)
        if error:
            print(f"error: {error}", file=sys.stderr)
            return 2
        from regression_gate import run

        return run(args.suite, args.evidence, args.json_out, expected_run=args.expect_run)
    if _strict_requested(args):
        print("error: --suite, --evidence, and --expect-run require --strict", file=sys.stderr)
        return 2
    if not args.base_url and not args.self_test:
        print("error: --base-url is required, or pass --self-test", file=sys.stderr)
        return 2
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        print("error: timeout must be positive and finite", file=sys.stderr)
        return 2
    if not math.isfinite(args.sleep) or args.sleep < 0:
        print("error: delay must be nonnegative and finite", file=sys.stderr)
        return 2
    if args.repeat < 1:
        print("error: --repeat must be at least 1", file=sys.stderr)
        return 2
    if args.retries < 0:
        print("error: --retries must be nonnegative", file=sys.stderr)
        return 2
    if args.baseline and args.baseline_out:
        print("error: --baseline and --baseline-out are mutually exclusive", file=sys.stderr)
        return 2
    if _outputs_collide(args):
        print("error: output paths must be different files", file=sys.stderr)
        return 2
    _warn_about_endpoint(args.base_url)
    if args.api_key:
        print(
            "warning: --api-key can leak through shell history and process listings; "
            "use OPENAI_API_KEY instead",
            file=sys.stderr,
        )
    probes = _load_probes(args)
    if probes is None:
        print("error: invalid diagnostic probes", file=sys.stderr)
        return 2
    if args.self_test:
        return _run_with_mock(args, probes)
    if args.api_key is None:
        args.api_key = os.environ.get("OPENAI_API_KEY")
    args.api_key = args.api_key or "none"
    return _compat("run_diagnostic", run_diagnostic)(args, probes)