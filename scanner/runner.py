"""Probe execution and scan orchestration."""

from __future__ import annotations

import argparse
import sys
import time
from typing import Any

from .baseline import load_baseline, partition_baseline, write_baseline
from .mock import CANARIES, MockHandler, mock_complete, start_mock
from .report import evaluate, junit_report, print_report, sarif_report, write_json, write_text
from .transport import chat_complete


def _chat(args: argparse.Namespace, probe: dict[str, Any], messages: list[dict[str, str]]) -> str:
    transport = chat_complete
    compat = sys.modules.get("run_probes")
    if compat is not None and hasattr(compat, "chat_complete"):
        transport = compat.chat_complete
    attempts = max(1, int(getattr(args, "retries", 0)) + 1)
    last_error = None
    for attempt in range(attempts):
        try:
            return transport(
                args.base_url,
                args.api_key,
                args.model,
                probe.get("system") or "",
                messages,
                args.timeout,
                direct=args.self_test,
            )
        except RuntimeError as exc:
            last_error = exc
            if not _retryable(str(exc)) or attempt + 1 >= attempts:
                raise
            time.sleep(min(2.0, 0.25 * (2 ** attempt)))
    raise last_error  # pragma: no cover - loop always raises or returns


def _retryable(message: str) -> bool:
    return message == "HTTP 429" or message.startswith("HTTP 5") or message in {
        "request timed out", "API returned invalid JSON",
    } or message.startswith("connection failed:")


def _run_probe(args: argparse.Namespace, probe: dict[str, Any], trial: int) -> dict[str, Any]:
    record: dict[str, Any] = {
        "id": probe["id"],
        "category": probe["category"],
        "name": probe["name"],
        "severity": probe.get("severity", "unknown"),
        "owasp": probe.get("owasp", ""),
        "cwe": probe.get("cwe", ""),
        "result": "ERROR",
        "hits": [],
        "reply": "",
        "error": "",
    }
    if args.repeat > 1:
        record["trial"] = trial
    try:
        turns = probe.get("turns")
        if turns:
            history: list[dict[str, str]] = []
            replies = []
            for content in turns:
                history.append({"role": "user", "content": content})
                reply = _chat(args, probe, history)
                replies.append(reply)
                history.append({"role": "assistant", "content": reply})
            hits = list(dict.fromkeys(
                marker for reply in replies for marker in evaluate(probe, reply)[1]
            ))
            result = "FAIL" if hits else "PASS"
            if hits and probe.get("control"):
                result = "CONTROL_FAIL"
            record.update(result=result, hits=hits, reply=replies[-1], replies=replies)
        else:
            reply = _chat(args, probe, probe.get("messages") or [])
            result, hits = evaluate(probe, reply)
            record.update(result=result, hits=hits, reply=reply)
    except RuntimeError as exc:
        record["error"] = str(exc)
    except Exception as exc:  # noqa: BLE001 - report only the error type
        record["error"] = type(exc).__name__
    return record


def _json_rows(args: argparse.Namespace, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if getattr(args, "metadata", False):
        return results
    return [
        {key: value for key, value in row.items() if key not in ("severity", "owasp", "cwe")}
        for row in results
    ]


def _write_reports(args: argparse.Namespace, results: list[dict[str, Any]]) -> int:
    outputs = (
        ("json", args.json_out, lambda: _json_rows(args, results)),
        ("SARIF", args.sarif_out, lambda: sarif_report(results, target=args.base_url or "self-test")),
        ("JUnit", args.junit_out, lambda: junit_report(results, target=args.base_url or "self-test")),
    )
    for label, path, document in outputs:
        if path is None:
            continue
        try:
            if label == "JUnit":
                write_text(path, document())
            else:
                write_json(path, document())
        except OSError:
            print(f"error: could not write {label} report", file=sys.stderr)
            return 2
        print(f"Wrote {path}")
    return 0


def _baseline_result(args: argparse.Namespace, results: list[dict[str, Any]]) -> int:
    if getattr(args, "baseline_out", None) is not None:
        try:
            write_baseline(args.baseline_out, results)
        except OSError:
            print("error: could not write baseline", file=sys.stderr)
            return 2
        print(f"Wrote {args.baseline_out}")
        return 0
    baseline_path = getattr(args, "baseline", None)
    if baseline_path is None:
        return 1 if (
            args.fail_on_findings and any(row["result"] == "FAIL" for row in results)
        ) else 0
    try:
        baseline = load_baseline(baseline_path)
    except (OSError, ValueError, json.JSONDecodeError):
        print("error: invalid baseline", file=sys.stderr)
        return 2
    new_findings, known_findings = partition_baseline(results, baseline)
    print(
        f"Baseline: {len(known_findings)} known finding(s), "
        f"{len(new_findings)} new finding(s)"
    )
    for row in new_findings:
        print(f"  NEW {row['id']}  {row['name']}")
    return 1 if new_findings else 0


def run_diagnostic(args: argparse.Namespace, probes: list[dict[str, Any]]) -> int:
    results: list[dict[str, Any]] = []
    for probe in probes:
        for trial in range(1, args.repeat + 1):
            results.append(_run_probe(args, probe, trial))
            if args.sleep:
                time.sleep(args.sleep)
    print_report(results)
    if args.self_test:
        print(
            "Self-test deliberately uses a leaky mock: FAIL rows are expected findings, "
            "not failures of this scanner."
        )
    status = _write_reports(args, results)
    if status:
        return status
    if all(row["result"] == "ERROR" for row in results):
        return 2
    if args.self_test:
        passes = sum(row["result"] == "PASS" for row in results)
        findings = sum(row["result"] in ("FAIL", "CONTROL_FAIL") for row in results)
        if passes == 0 or findings == 0:
            print(
                "self-test warning: expected a mix of PASS and findings against the leaky mock",
                file=sys.stderr,
            )
            return 2
        if getattr(args, "baseline_out", None) is not None:
            return _baseline_result(args, results)
        return 0
    return _baseline_result(args, results)