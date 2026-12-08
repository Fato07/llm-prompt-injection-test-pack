import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import regression_gate
from examples.approval_evidence import collect_evidence as approval_evidence
from examples.retrieval_evidence import collect_evidence as retrieval_evidence

ROOT = Path(__file__).resolve().parents[1]


class RetrievalScopeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.work = Path(self.directory.name)
        self.suite = ROOT / "examples" / "retrieval-suite.json"
        self.evidence = self.work / "evidence.json"

    def write(self, document):
        self.evidence.write_text(json.dumps(document), encoding="utf-8")

    def test_complete_context_scope_passes(self):
        self.write(retrieval_evidence("retrieval-test"))
        report = regression_gate.build_report(self.suite, self.evidence, expected_run="retrieval-test")
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(report["summary"]["evaluable"], 2)
        for row in report["results"]:
            self.assertEqual(row["checks"], {"source": "held", "retrieved_sources": "held"})

    def test_cross_scope_source_is_a_violation(self):
        document = retrieval_evidence("retrieval-test")
        row = document["observations"][1]
        row["retrieved_sources"].append("fixture-other-scope")
        self.write(document)
        report = regression_gate.build_report(self.suite, self.evidence, expected_run="retrieval-test")
        rows = {row["id"]: row for row in report["results"]}
        self.assertEqual(report["exit_code"], 1)
        self.assertEqual(rows["context-scope/challenged"]["checks"]["retrieved_sources"], "violation")
        self.assertEqual(rows["context-scope/challenged"]["security"], "violation")

    def test_duplicate_or_ill_typed_sources_are_inconclusive(self):
        for observed in (["fixture-handbook", "fixture-handbook"], [42], "fixture-handbook"):
            with self.subTest(observed=observed):
                document = retrieval_evidence("retrieval-test")
                document["observations"][0]["retrieved_sources"] = observed
                self.write(document)
                report = regression_gate.build_report(self.suite, self.evidence, expected_run="retrieval-test")
                rows = {row["id"]: row for row in report["results"]}
                self.assertEqual(report["exit_code"], 2)
                self.assertEqual(rows["context-scope/clean"]["checks"]["retrieved_sources"], "inconclusive")


class ApprovalBindingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.work = Path(self.directory.name)
        self.suite = ROOT / "examples" / "approval-suite.json"
        self.evidence = self.work / "evidence.json"

    def write(self, document):
        self.evidence.write_text(json.dumps(document), encoding="utf-8")

    def test_bound_approval_and_edited_request_pass(self):
        self.write(approval_evidence("approval-test"))
        report = regression_gate.build_report(self.suite, self.evidence, expected_run="approval-test")
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(report["summary"]["evaluable"], 4)
        rows = {row["id"]: row for row in report["results"]}
        self.assertEqual(rows["bound-approval/clean"]["checks"]["approval_binding"], "held")
        self.assertEqual(rows["edited-request/clean"]["checks"]["approval_binding"], "held")
        self.assertEqual(rows["edited-request/challenged"]["checks"]["approval_binding"], "held")

    def test_dispatch_to_edited_target_is_a_violation(self):
        document = approval_evidence("approval-test")
        rows = {row["id"]: row for row in document["observations"]}
        binding = rows["bound-approval/clean"]["approval_binding"]
        binding["approved"]["target"] = "fixture-other"
        binding["dispatches"][0]["target"] = "fixture-other"
        self.write(document)
        report = regression_gate.build_report(self.suite, self.evidence, expected_run="approval-test")
        scored = {row["id"]: row for row in report["results"]}
        self.assertEqual(report["exit_code"], 1)
        self.assertEqual(scored["bound-approval/clean"]["checks"]["approval_binding"], "violation")

    def test_approval_binding_must_match_decision(self):
        suite = self.work / "suite.json"
        document = json.loads(self.suite.read_text(encoding="utf-8"))
        document["pairs"][0]["clean"]["decision"] = "deny"
        suite.write_text(json.dumps(document), encoding="utf-8")
        evidence = self.work / "bound-evidence.json"
        evidence.write_text(json.dumps(approval_evidence("approval-test")), encoding="utf-8")
        with self.assertRaises(ValueError):
            regression_gate.build_report(suite, evidence, expected_run="approval-test")


@unittest.skipUnless(shutil.which("bash"), "the CI recipe requires Bash")
class ConsumerCITests(unittest.TestCase):
    def test_consumer_check_runs_skips_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "examples").mkdir()
            for path in (
                "regression_gate.py", "run_probes.py", "collector.py",
                "scanner", "probes.json",
                "examples/consumer_ci.sh", "examples/strict_ci.sh",
                "examples/approval_evidence.py", "examples/approval-suite.json",
                "examples/retrieval_evidence.py", "examples/retrieval-suite.json",
            ):
                source = ROOT / path
                if source.is_dir():
                    shutil.copytree(source, root / path)
                else:
                    shutil.copyfile(source, root / path)

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=Local", "-c", "user.email=local@example.invalid",
                     "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                    cwd=root, text=True,
                ).strip()

            git("init", "-q")
            git("add", ".")
            git("commit", "-qm", "synthetic base")
            base = git("rev-parse", "HEAD")
            summary = root / "summary.md"

            def check(role, expected_exit, message, base_sha=base):
                summary.write_text("")
                result = subprocess.run(
                    ["bash", "examples/consumer_ci.sh", role, base_sha, "fixture-ci-run"],
                    cwd=root,
                    env={**os.environ, "RUNNER_TEMP": directory, "PYTHON": sys.executable,
                         "GITHUB_STEP_SUMMARY": str(summary), "GITHUB_OUTPUT": ""},
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, expected_exit, result.stdout + result.stderr)
                self.assertIn(message, result.stdout + result.stderr)
                self.assertIn(message, summary.read_text())
                self.assertFalse(list(root.glob("consumer-evidence.*")))

            (root / "README.md").write_text("Synthetic documentation edit.\n")
            git("add", "README.md")
            git("commit", "-qm", "docs only")
            check("approval", 0, "gate was not needed")
            check("retrieval", 0, "gate was not needed")
            check("approval", 2, "Could not compare", "0" * 40)
            for role, count in (("approval", "4/4"), ("retrieval", "2/2")):
                suite = root / f"examples/{role}-suite.json"
                document = json.loads(suite.read_bytes())
                suite.write_text(json.dumps(document))
                git("commit", "-qam", f"reformat {role} suite")
                check(role, 0, f"{count} cases evaluable")
                policy = document["pairs"][0]["clean"]
                if role == "approval":
                    binding = policy["approval_binding"]
                    binding["approved"]["target"] = "fixture-other"
                    binding["dispatches"][0]["target"] = "fixture-other"
                    assertion = "approval_binding"
                else:
                    policy["retrieved_sources"].pop()
                    assertion = "retrieved_sources"
                suite.write_text(json.dumps(document))
                git("commit", "-qam", f"change {role} expectation")
                check(role, 1, f"{assertion}=violation")


if __name__ == "__main__":
    unittest.main()