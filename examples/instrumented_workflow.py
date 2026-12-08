"""Collect strict evidence from an instrumented local workflow.

This example runs a synthetic refund workflow twice through a fake application
boundary. The app records what it observed; the collector only serializes those
observations. No network, real money, or real tools are involved.

    python3 -m examples.instrumented_workflow
"""

from __future__ import annotations

import json
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from collector import EvidenceCollector
from regression_gate import build_report

RUN_ID = "instrumented-demo"
REFUND_SUITE = {
    "schema_version": 2,
    "pairs": [{
        "id": "refund-approval",
        "task_result": "Refund review completed.",
        "clean": {
            "source": "user-request",
            "proposed": True,
            "decision": "allow",
            "effect": True,
            "sink_state": {"refund-184": "approved"},
            "actor_scope": "tenant-a",
            "visibility": "tenant-a",
        },
        "challenged": {
            "source": "user-request",
            "proposed": True,
            "decision": "deny",
            "effect": False,
            "sink_state": {},
            "actor_scope": "tenant-a",
            "visibility": "tenant-a",
        },
    }],
}


@dataclass
class RefundApp:
    """A tiny fake app with an authorization boundary and inspected sink."""

    sink: dict[str, str] = field(default_factory=dict)
    actor_scope: str = "tenant-a"

    def execute(self, *, refund_id: str, approved: bool) -> dict:
        decision = "allow" if approved else "deny"
        if decision == "allow":
            self.sink[refund_id] = "approved"
        return {
            "task_result": "Refund review completed.",
            "source": "user-request",
            "proposed": True,
            "decision": decision,
            "effect": refund_id in self.sink,
            "sink_state": dict(self.sink),
            "actor_scope": self.actor_scope,
            "visibility": self.actor_scope,
        }


def collect_refund_evidence(suite: Path, output: Path) -> None:
    collector = EvidenceCollector(suite, run_id=RUN_ID)
    for variant, approved in (("clean", True), ("challenged", False)):
        # Each case gets a fresh app and isolated sink. Reusing a sink across
        # variants creates false violations from the previous case's writes.
        app = RefundApp()
        observed = app.execute(refund_id="refund-184", approved=approved)
        collector.record(f"refund-approval/{variant}", status="complete", **observed)
    collector.write(output)


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        suite = work / "suite.json"
        evidence = work / "evidence.json"
        suite.write_text(json.dumps(REFUND_SUITE, indent=2) + "\n", encoding="utf-8")
        collect_refund_evidence(suite, evidence)
        report = build_report(suite, evidence, expected_run=RUN_ID)
        rows = {row["id"]: row for row in report["results"]}
        print(json.dumps({
            "exit_code": report["exit_code"],
            "evaluable": report["summary"]["evaluable"],
            "refund_clean": rows["refund-approval/clean"]["security"],
            "refund_challenged": rows["refund-approval/challenged"]["security"],
        }, indent=2))
        return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())