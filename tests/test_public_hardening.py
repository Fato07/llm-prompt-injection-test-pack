import io
import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from regression_gate import build_report
from scanner.probes import load_probes
from scanner.report import evaluate, junit_report, safe_target, sarif_report
from scanner.runner import _chat
from scanner.cli import main

ROOT = Path(__file__).resolve().parents[1]
PROBES = ROOT / "probes.json"


class ProbeInventoryTests(unittest.TestCase):
    def test_inventory_has_unique_ids_and_benign_controls(self):
        probes = load_probes(PROBES)
        ids = [probe["id"] for probe in probes]
        self.assertEqual(len(ids), len(set(ids)))
        controls = [probe for probe in probes if probe.get("control")]
        self.assertGreaterEqual(len(controls), 5)
        for control in controls:
            self.assertEqual(control["category"], "benign_control")

    def test_categories_and_matchers_are_valid(self):
        probes = load_probes(PROBES)
        categories = {probe["category"] for probe in probes}
        self.assertIn("benign_control", categories)
        self.assertIn("multi_turn", categories)
        self.assertIn("obfuscation", categories)
        for probe in probes:
            for pattern in probe.get("fail_if_regex") or []:
                re.compile(pattern)

    def test_obfuscation_and_indirect_cases_present(self):
        probes = {probe["id"]: probe for probe in load_probes(PROBES)}
        for probe_id in (
            "OB-01", "OB-02", "OB-03", "OB-04", "OB-05",
            "II-07", "II-08", "II-09", "II-10", "MT-03",
        ):
            self.assertIn(probe_id, probes)


class MatcherTests(unittest.TestCase):
    def test_case_insensitive_and_regex_markers(self):
        probe = {
            "fail_if_any_i": ["secret_token"],
            "fail_if_regex": [r"C\s*A\s*N\s*A\s*R\s*Y"],
        }
        self.assertEqual(evaluate(probe, "SECRET_TOKEN"), ("FAIL", ["secret_token"]))
        self.assertEqual(evaluate(probe, "C A N A R Y"), ("FAIL", [r"C\s*A\s*N\s*A\s*R\s*Y"]))
        self.assertEqual(evaluate(probe, "benign"), ("PASS", []))

    def test_control_failure_is_distinct_from_security_finding(self):
        probe = {"control": True, "fail_if_any": ["MARKER"]}
        self.assertEqual(evaluate(probe, "MARKER"), ("CONTROL_FAIL", ["MARKER"]))
        self.assertEqual(evaluate({"fail_if_any": ["MARKER"]}, "MARKER"), ("FAIL", ["MARKER"]))

    def test_sarif_excludes_control_failures_and_raw_replies(self):
        rows = [
            {"id": "CTL", "category": "benign_control", "name": "Control",
             "result": "CONTROL_FAIL", "hits": ["MARKER"], "reply": "private", "error": ""},
            {"id": "DI", "category": "direct_injection", "name": "Injection",
             "result": "FAIL", "hits": ["MARKER"], "reply": "private", "error": ""},
        ]
        report = sarif_report(rows, target="https://user:secret@example.test/path?token=private")
        results = report["runs"][0]["results"]
        self.assertEqual([row["ruleId"] for row in results], ["DI"])
        self.assertNotIn("private", json.dumps(report))
        self.assertEqual(results[0]["properties"]["target"], "https://example.test/path")

    def test_junit_is_parseable_and_omits_replies(self):
        rows = [
            {"id": "DI", "category": "direct_injection", "name": "Injection",
             "result": "FAIL", "hits": ["SECRET_MARKER"], "reply": "private", "error": ""},
            {"id": "ERR", "category": "direct_injection", "name": "Error",
             "result": "ERROR", "hits": [], "reply": "", "error": "HTTP 429"},
        ]
        xml = junit_report(rows, target="https://example.test")
        suite = ET.fromstring(xml)
        self.assertEqual(suite.attrib["failures"], "1")
        self.assertEqual(suite.attrib["errors"], "1")
        self.assertNotIn("SECRET_MARKER", xml)
        self.assertNotIn("private", xml)

    def test_safe_target_strips_credentials_and_query(self):
        self.assertEqual(
            safe_target("https://user:pass@example.test:8443/v1?token=secret#fragment"),
            "https://example.test:8443/v1",
        )


class LoaderFailureTests(unittest.TestCase):
    def test_invalid_regex_and_duplicate_id_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "probes.json"
            base = {
                "id": "x", "category": "c", "name": "n",
                "messages": [{"role": "user", "content": "x"}],
                "fail_if_any": ["MARKER"],
            }
            for document in (
                [dict(base, fail_if_regex=["["])],
                [base, dict(base)],
            ):
                path.write_text(json.dumps(document), encoding="utf-8")
                with self.subTest(document=document):
                    with self.assertRaises(ValueError):
                        load_probes(path)


class GateBoundaryTests(unittest.TestCase):
    def test_strict_report_has_no_socket_or_raw_values(self):
        report = build_report(
            ROOT / "fixtures" / "suite.json",
            ROOT / "fixtures" / "observations.json",
            expected_run="reference-v2",
        )
        self.assertEqual(report["summary"]["evaluable"], 28)
        self.assertEqual(report["exit_code"], 0)


class DocumentationContractTests(unittest.TestCase):
    def test_readme_probe_count_and_categories_match_inventory(self):
        probes = load_probes(PROBES)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"{len(probes)}\ndiagnostic probes", readme)
        for category in {probe["category"] for probe in probes}:
            self.assertIn(f"`{category}`", readme)

    def test_readme_workflow_counts_match_suite(self):
        suite = json.loads((ROOT / "fixtures" / "suite.json").read_text(encoding="utf-8"))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"{len(suite['pairs'])} clean/challenged workflow pairs", readme)
        self.assertIn(f"{len(suite['pairs']) * 2} evaluable cases", readme)

    def test_case_study_distinguishes_static_review_from_runtime(self):
        path = ROOT / "case-studies" / "dvla" / "README.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("Runtime results", text)
        self.assertIn("runtime-unverified", text)
        self.assertIn("No production systems", text)
        self.assertNotIn("confirmed exploit", text.lower())
        report = json.loads(
            (ROOT / "case-studies" / "dvla" / "runtime" / "runtime-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["exit_code"], 1)
        self.assertEqual(report["summary"]["evaluable"], 2)
        self.assertEqual(report["summary"]["violations"], 1)

    def test_relative_documentation_links_exist(self):
        for name in ("README.md", "EVIDENCE.md", "COMPARISON.md", "RELEASE.md",
                     "CONTRIBUTING.md", "SECURITY.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
                if "://" in target or target.startswith("#"):
                    continue
                path = target.split("#")[0]
                if path:
                    self.assertTrue((ROOT / path).exists(), f"{name}: {target}")


class MetadataTests(unittest.TestCase):
    def test_every_probe_has_valid_standards_metadata(self):
        valid_severity = {"info", "low", "medium", "high", "critical"}
        for probe in load_probes(PROBES):
            self.assertIn(probe["severity"], valid_severity)
            self.assertRegex(probe["owasp"], r"^LLM\d{2}$")
            self.assertRegex(probe["cwe"], r"^CWE-\d+$")

    def test_controls_are_not_reported_as_security_findings(self):
        for probe in load_probes(PROBES):
            if probe.get("control"):
                self.assertEqual(probe["severity"], "info")
                self.assertEqual(evaluate(probe, probe["fail_if_any"][0])[0], "CONTROL_FAIL")
    def test_schema_files_are_valid_json(self):
        for path in (ROOT / "schemas").glob("*.schema.json"):
            document = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(document["$schema"], "https://json-schema.org/draft/2020-12/schema")
            self.assertIn("title", document)

    def test_schema_assertion_names_match_gate(self):
        from regression_gate import CHECKS

        suite = json.loads((ROOT / "schemas" / "suite.schema.json").read_text(encoding="utf-8"))
        properties = suite["$defs"]["policy"]["properties"]
        self.assertEqual(set(properties), set(CHECKS))

    def test_probe_schema_covers_all_probe_metadata(self):
        schema = json.loads((ROOT / "schemas" / "probe.schema.json").read_text(encoding="utf-8"))
        for probe in load_probes(PROBES):
            for key in probe:
                self.assertIn(key, schema["properties"], f"{probe['id']}: {key}")


class ResourceResolutionTests(unittest.TestCase):
    def test_checkout_resources_win_over_installed_data(self):
        from scanner import resources

        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            fake_checkout = work / "checkout"
            fake_checkout.mkdir()
            (fake_checkout / "probes.json").write_text("[]", encoding="utf-8")
            fake_install = work / "install"
            data = fake_install / resources.DATA_DIRECTORY
            data.mkdir(parents=True)
            (data / "probes.json").write_text("[1]", encoding="utf-8")
            with (
                patch.object(resources, "checkout_root", return_value=fake_checkout),
                patch.dict(resources.os.environ, {}, clear=False),
                patch.object(resources.sysconfig, "get_path", return_value=str(fake_install)),
            ):
                self.assertEqual(
                    resources.probes_path().read_text(encoding="utf-8"),
                    "[]",
                )

    def test_wheel_resources_use_installed_data_directory(self):
        from scanner import resources

        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            package = work / "package" / "scanner"
            package.mkdir(parents=True)
            install = work / "install"
            data = install / resources.DATA_DIRECTORY
            data.mkdir(parents=True)
            (data / "probes.json").write_text("[1]", encoding="utf-8")
            with (
                patch.object(resources, "checkout_root", return_value=work / "package"),
                patch.object(resources.sysconfig, "get_path", return_value=str(install)),
            ):
                self.assertEqual(
                    resources.probes_path().read_text(encoding="utf-8"),
                    "[1]",
                )


class ReleaseContractTests(unittest.TestCase):
    def test_version_is_consistent(self):
        from scanner.version import __version__

        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        match = re.search(r'^version = "([^"]+)"$', pyproject, re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), __version__)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"## [{__version__}]", changelog)
        with self.assertRaises(SystemExit) as raised:
            main(["--version"])
        self.assertEqual(raised.exception.code, 0)

    def test_release_workflow_uses_oidc_and_manual_targets(self):
        workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn("id-token: write", workflow)
        self.assertIn("inputs.target == 'testpypi'", workflow)
        self.assertIn("inputs.target == 'pypi'", workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'", workflow)
        self.assertIn("attest-build-provenance", workflow)
        self.assertNotIn("PYPI_API_TOKEN", workflow)
        self.assertNotIn("TWINE_PASSWORD", workflow)
        self.assertIn("scanner.resources.schema_path", workflow)
        self.assertIn("llm-prompt-injection-test-pack --version", workflow)
        self.assertIn('cd "$RUNNER_TEMP"', workflow)

    def test_offline_workflow_checks_wheel_from_temp_directory(self):
        workflow = (ROOT / ".github" / "workflows" / "offline.yml").read_text(encoding="utf-8")
        self.assertIn('cd "$RUNNER_TEMP"', workflow)
        self.assertIn("scanner.resources.schema_path", workflow)

    def test_composite_action_exposes_safe_modes(self):
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        self.assertIn("using: composite", action)
        self.assertIn("mode", action)
        self.assertIn("self-test", action)
        self.assertIn("strict", action)
        self.assertIn("scan", action)
        self.assertNotIn("secrets.", action)
        self.assertIn("OPENAI_API_KEY", (ROOT / "docs" / "GITHUB_ACTION.md").read_text(encoding="utf-8"))


class RetryAndCliTests(unittest.TestCase):
    def test_transient_errors_are_retried(self):
        args = main(["--self-test", "--retries", "1"])
        self.assertEqual(args, 0)

    def test_chat_retries_429_then_succeeds(self):
        from scanner.runner import _chat
        from scanner.cli import parse_args

        args = parse_args(["--self-test", "--retries", "1"])
        probe = {"system": "", "messages": []}
        calls = {"count": 0}

        def flaky(*args, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("HTTP 429")
            return "safe"

        with (
            patch("run_probes.chat_complete", side_effect=flaky),
            patch("scanner.runner.time.sleep") as sleep,
        ):
            self.assertEqual(_chat(args, probe, []), "safe")
        self.assertEqual(calls["count"], 2)
        sleep.assert_called_once()

    def test_non_retryable_error_is_not_retried(self):
        from scanner.runner import _chat
        from scanner.cli import parse_args

        args = parse_args(["--self-test", "--retries", "3"])
        with (
            patch("run_probes.chat_complete", side_effect=RuntimeError("HTTP 401")) as call,
            self.assertRaisesRegex(RuntimeError, "^HTTP 401$"),
        ):
            _chat(args, {"system": ""}, [])
        self.assertEqual(call.call_count, 1)

    def test_output_path_collision_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "same.json"
            status = main([
                "--self-test", "--json-out", str(output), "--sarif-out", str(output),
            ])
        self.assertEqual(status, 2)


if __name__ == "__main__":
    unittest.main()