"""Run the actual workflow gates with harmless configuration fixtures."""

import os
import pathlib
import shutil
import subprocess
import tempfile
import textwrap
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
WORKFLOW = (ROOT / ".github/workflows/e2e-tests.yml").read_text()
BASH = ("C:/Program Files/Git/bin/bash.exe" if os.name == "nt"
        and pathlib.Path("C:/Program Files/Git/bin/bash.exe").is_file() else shutil.which("bash"))


def script(step):
    block = WORKFLOW.split("        id: " + step + "\n", 1)[1].split("        run: |\n", 1)[1]
    lines = []
    for line in block.splitlines():
        if not line.startswith("          "):
            break
        lines.append(line)
    return textwrap.dedent("\n".join(lines))


class WorkflowGuards(unittest.TestCase):
    def gate(self, step, patch):
        with tempfile.TemporaryDirectory() as folder:
            output = pathlib.Path(folder) / "output.txt"
            env = os.environ.copy()
            env.update(EVENT="workflow_dispatch", REF_TYPE="branch", ENABLED="true",
                       SUITE="FixtureSuite123", TOKEN="harmless-marker", CASE_IDS="configured",
                       GITHUB_OUTPUT=output.as_posix())
            env.update(patch)
            result = subprocess.run([BASH, "-euo", "pipefail", "-c", script(step)],
                                    env=env, capture_output=True, text=True, check=True)
            self.assertNotIn("harmless-marker", result.stdout + result.stderr)
            return output.read_text().strip() == "ready=true"

    def test_configuration_gate_has_no_secret_and_refuses_wrong_events(self):
        configuration = WORKFLOW.split("  configuration:\n", 1)[1].split("  e2e:\n", 1)[0]
        self.assertNotIn("secrets.", configuration)
        self.assertTrue(self.gate("check", {}))
        for patch in ({"EVENT": "pull_request"}, {"REF_TYPE": "tag"}, {"ENABLED": "false"},
                      {"SUITE": ""}, {"SUITE": "bad suite"}):
            with self.subTest(patch=patch):
                self.assertFalse(self.gate("check", patch))

    def test_environment_gate_skips_without_credential_or_case_mapping(self):
        self.assertIn("    environment: testrigor-e2e", WORKFLOW)
        self.assertTrue(self.gate("credentials", {}))
        for patch in ({"TOKEN": ""}, {"CASE_IDS": ""}):
            with self.subTest(patch=patch):
                self.assertFalse(self.gate("credentials", patch))

    def test_upload_paths_are_an_explicit_constructed_artifact_allowlist(self):
        upload = WORKFLOW.split("          path: |\n", 1)[1].split("          retention-days:", 1)[0]
        paths = [line.strip() for line in upload.splitlines() if line.strip()]
        self.assertEqual({path.rsplit("/", 1)[1] for path in paths}, {
            "manifest.json", "cli-exit.json", "junit.xml", "junit-summary.json",
            "run-summary.json", "fixture-summary.json",
        })
        self.assertTrue(all("/retained/" in path and "*" not in path for path in paths))


if __name__ == "__main__":
    unittest.main()
