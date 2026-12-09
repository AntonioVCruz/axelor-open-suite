"""Offline tests for CI false-pass and access boundaries."""

import importlib.util
import json
import os
import pathlib
import tempfile
import sys
import io
from contextlib import redirect_stdout
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location("ci_run", pathlib.Path(__file__).with_name("ci-run.py"))
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)

CASE_ID = "00000000-0000-4000-8000-000000000001"
OTHER_ID = "00000000-0000-4000-8000-000000000002"
EXPECTED = {"fixture case": CASE_ID}
XML = """<testsuites tests="1"><testsuite tests="1" failures="0">
<testcase status="success"><properties><properties name="testCaseUuid" value="00000000-0000-4000-8000-000000000001"/>
</properties></testcase><properties><properties name="taskId" value="FixtureRun123"/>
<properties name="testSuiteId" value="fixture-suite"/>
<properties name="siteUrl" value="http://localhost:18080/axelor-erp/"/>
</properties></testsuite></testsuites>"""


class CIGuards(unittest.TestCase):
    def test_syntax_output_is_allowlisted_on_console_and_disk(self):
        marker = "harmless-body-cookie-credential-marker"
        diagnostic = {"kind": "testrigor-syntax-http-diagnostic", "status": 403,
                      "bodyReadable": True, "body": marker, "clientIdentity": marker}
        script = ("import os,pathlib; print(" + repr(marker) + "); print(" + repr(json.dumps(diagnostic)) + "); "
                  "pathlib.Path(os.environ['AXELOR_E2E_SYNTAX_METADATA_FILE']).write_text(" +
                  repr(json.dumps({"kind": "testrigor-syntax-http-diagnostic", "status": 403})) + "); raise SystemExit(1)")
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as console:
            output = pathlib.Path(folder) / "syntax.log"
            code = ci.logged([sys.executable, "-c", script], os.environ.copy(), output, syntax_only=True)
            saved = output.read_text()
        self.assertEqual(code, 1)
        for value in (saved, console.getvalue()):
            self.assertNotIn(marker, value)
            self.assertIn('"status": 403', value)
            self.assertIn("Syntax validation process exit: 1", value)

    def test_syntax_diagnostic_is_scoped_without_mutating_execution_environment(self):
        original = {"TESTRIGOR_API_KEY": "harmless-marker", "NODE_OPTIONS": "--no-warnings"}
        scoped = ci.syntax_environment(original)
        self.assertEqual(original, {"TESTRIGOR_API_KEY": "harmless-marker", "NODE_OPTIONS": "--no-warnings"})
        self.assertEqual(scoped["AXELOR_E2E_SYNTAX_DIAGNOSTIC"], "1")
        self.assertEqual(scoped["TESTRIGOR_API_KEY"], original["TESTRIGOR_API_KEY"])
        self.assertTrue(scoped["NODE_OPTIONS"].startswith("--no-warnings --require="))
        self.assertIn("testrigor-rest-diagnostics.cjs", scoped["NODE_OPTIONS"])

    def test_report_rejects_failure_skip_wrong_identity_or_count(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "junit.xml"
            path.write_text(XML)
            path.write_text(XML.replace("fixture-run", "FixtureRun123"))
            self.assertEqual(ci.verify_report(path, "fixture-suite", ci_url(), EXPECTED)["tests"], 1)
            variants = (
                XML.replace('failures="0"', 'failures="1"'),
                XML.replace("</testcase>", "<failure/></testcase>"),
                XML.replace("</testcase>", "<skipped/></testcase>"),
                XML.replace('value="fixture-suite"', 'value="wrong-suite"'),
                XML.replace('value="FixtureRun123"', 'value=""'),
                XML.replace('tests="1"', 'tests="2"'),
                XML.replace(CASE_ID, OTHER_ID),
            )
            for index, body in enumerate(variants):
                with self.subTest(variant=index):
                    path.write_text(body)
                    with self.assertRaises(RuntimeError):
                        ci.verify_report(path, "fixture-suite", ci_url(), EXPECTED)

    def test_passing_wrong_case_or_wrong_run_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "junit.xml"
            good = XML.replace("fixture-run", "FixtureRun123")
            path.write_text(good)
            ci.verify_report(path, "fixture-suite", ci_url(), EXPECTED, "FixtureRun123")
            path.write_text(good.replace(CASE_ID, OTHER_ID))
            with self.assertRaises(RuntimeError):
                ci.verify_report(path, "fixture-suite", ci_url(), EXPECTED, "FixtureRun123")
            path.write_text(good)
            with self.assertRaises(RuntimeError):
                ci.verify_report(path, "fixture-suite", ci_url(), EXPECTED, "DifferentRun123")

    def test_expected_case_mapping_must_match_selection(self):
        selected = [{"name": "fixture case"}]
        self.assertEqual(ci.expected_identities(json.dumps(EXPECTED), selected), EXPECTED)
        for value in ({}, {"other case": CASE_ID}, {"fixture case": "not-a-uuid"}):
            with self.subTest(value=value), self.assertRaises((RuntimeError, ValueError)):
                ci.expected_identities(json.dumps(value), selected)

    def test_retained_artifacts_exclude_raw_xml_and_diagnostic_secrets(self):
        for passed in (True, False):
            with self.subTest(passed=passed), tempfile.TemporaryDirectory() as folder:
                report = pathlib.Path(folder)
                raw = report / "raw"
                raw.mkdir()
                marker = "harmless-sensitive-marker"
                manifest = {"application_revision": "a" * 40, "harness_revision": "a" * 40,
                            "expected_case_ids": EXPECTED, "intended_cases": [{"name": "fixture case"}],
                            "suite_id": "FixtureSuite123", "target": ci_url(), "input_sha256": {},
                            "scope": "branch run", "command": [marker], "password": marker}
                preflight = ({"source": "hosted"} if passed else {"source": "local-attestation",
                    "evidence_sha256": "b" * 64, "validated_at": "2026-12-09T00:00:00+00:00", "expires_at": "2026-12-10T00:00:00+00:00"})
                manifest["syntax_preflight"] = dict(preflight, extra={"secret": marker})
                (raw / "manifest.json").write_text(json.dumps(manifest))
                (raw / "cli-exit.json").write_text(json.dumps({"cli_exit": 0 if passed else 1}))
                if passed:
                    (raw / "junit-summary.json").write_text(json.dumps({
                        "run_id": "FixtureRun123", "case_uuids": [CASE_ID], "tests": 1, "secret": marker,
                    }))
                vendor = XML.replace("</testsuite>", "<system-out>" + marker + "</system-out></testsuite>")
                if not passed:
                    vendor = vendor.replace("</testcase>", '<failure message="' + marker + '"/></testcase>')
                (raw / "junit.xml").write_text(vendor)
                (raw / "cli.log").write_text(marker)
                (raw / "containers.log").write_text(marker)
                ci.retain(report)
                files = list((report / "retained").iterdir())
                self.assertEqual({p.name for p in files}, {
                    "manifest.json", "cli-exit.json", "junit.xml", "junit-summary.json",
                    "run-summary.json", "fixture-summary.json",
                })
                self.assertNotIn(marker, "".join(p.read_text() for p in files))
                self.assertEqual(json.loads((report / "retained/manifest.json").read_text())["syntax_preflight"], preflight)
                tree = ET.parse(report / "retained/junit.xml").getroot()
                self.assertEqual(bool(tree.findall(".//error")), not passed)

    def test_active_or_unknown_status_prevents_a_run(self):
        for status in (227, 228, 403, 500):
            response = Mock()
            response.__enter__ = Mock(return_value=response)
            response.__exit__ = Mock(return_value=False)
            response.status = status
            opener = Mock()
            opener.open.return_value = response
            with self.subTest(status=status), patch.object(
                ci.urllib.request, "build_opener", return_value=opener
            ), self.assertRaises(RuntimeError):
                ci.require_idle("fixture-suite", "not-a-real-token")

    def test_status_authentication_is_not_forwarded(self):
        with self.assertRaises(RuntimeError):
            ci.RefuseRedirect().redirect_request(None, None, 302, "Found", {}, "https://example.com")

    def test_token_is_removed_before_log_retention(self):
        with patch.dict(os.environ, {"TESTRIGOR_API_KEY": "fixture-not-a-token"}):
            self.assertNotIn("fixture-not-a-token", ci.redact("value=fixture-not-a-token"))

    def test_missing_opt_in_never_launches_cli(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
            "AXELOR_E2E_REPORT_DIR": folder,
            "TESTRIGOR_E2E_ENABLED": "false",
        }), patch.object(ci.subprocess, "Popen") as launch:
            with self.assertRaises(RuntimeError):
                ci.main()
            launch.assert_not_called()


def ci_url():
    return "http://localhost:18080/axelor-erp/"


if __name__ == "__main__":
    unittest.main()
