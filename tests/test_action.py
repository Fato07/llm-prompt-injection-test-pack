import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "action.yml"


def action_script(directory: Path) -> Path:
    """Extract the composite action's run script without a YAML dependency."""
    lines = ACTION.read_text(encoding="utf-8").splitlines()
    script = []
    in_run = False
    for line in lines:
        if line.strip() == "run: |":
            in_run = True
            continue
        if in_run:
            if line.startswith("      "):
                script.append(line[6:])
            else:
                break
    path = directory / "action-step.sh"
    path.write_text("\n".join(script) + "\n", encoding="utf-8")
    return path


@unittest.skipUnless(shutil.which("bash"), "the composite action requires Bash")
class CompositeActionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.work = Path(self.directory.name)
        self.script = action_script(self.work)
        self.env = {
            **os.environ,
            "GITHUB_ACTION_PATH": str(ROOT),
            "RUNNER_TEMP": str(self.work),
            "PYTHON": sys.executable,
            "INPUT_MODE": "self-test",
            "INPUT_PROBES": "",
            "INPUT_BASE_URL": "",
            "INPUT_MODEL": "",
            "INPUT_REPEAT": "1",
            "INPUT_RETRIES": "2",
            "INPUT_FAIL_ON_FINDINGS": "true",
            "INPUT_SUITE": "",
            "INPUT_EVIDENCE": "",
            "INPUT_EXPECT_RUN": "",
            "INPUT_JSON_OUT": "",
            "INPUT_SARIF_OUT": "",
            "INPUT_JUNIT_OUT": "",
            "INPUT_BASELINE": "",
        }

    def run_action(self, **overrides):
        env = {**self.env, **overrides}
        return subprocess.run(
            ["bash", str(self.script)], cwd=self.work, env=env,
            capture_output=True, text=True,
        )

    def test_self_test_mode_runs_and_writes_reports(self):
        report = self.work / "report.json"
        sarif = self.work / "report.sarif"
        result = self.run_action(
            INPUT_MODE="self-test",
            INPUT_JSON_OUT=str(report),
            INPUT_SARIF_OUT=str(sarif),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(json.loads(report.read_text(encoding="utf-8"))), 59)
        self.assertTrue(sarif.is_file())

    def test_strict_mode_runs_the_bundled_reference(self):
        result = self.run_action(
            INPUT_MODE="strict",
            INPUT_SUITE=str(ROOT / "fixtures" / "suite.json"),
            INPUT_EVIDENCE=str(ROOT / "fixtures" / "observations.json"),
            INPUT_EXPECT_RUN="reference-v2",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("28/28 cases evaluable", result.stdout)

    def test_invalid_mode_fails_closed(self):
        result = self.run_action(INPUT_MODE="unknown")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unknown mode", result.stderr)

    def test_strict_mode_requires_all_inputs(self):
        result = self.run_action(INPUT_MODE="strict")
        self.assertEqual(result.returncode, 2)
        self.assertIn("strict mode requires", result.stderr)

    def test_scan_mode_requires_base_url(self):
        result = self.run_action(INPUT_MODE="scan")
        self.assertEqual(result.returncode, 2)
        self.assertIn("scan mode requires base-url", result.stderr)


if __name__ == "__main__":
    unittest.main()