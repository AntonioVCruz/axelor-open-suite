"""Offline tests for CI false-pass and access boundaries."""

import importlib.util
import os
import pathlib
import tempfile
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location("ci_run", pathlib.Path(__file__).with_name("ci-run.py"))
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)

XML = """<testsuites tests="1"><testsuite tests="1" failures="0">
<testcase status="success"><properties><properties name="testCaseUuid" value="fixture-case"/>
</properties></testcase><properties><properties name="taskId" value="fixture-run"/>
<properties name="testSuiteId" value="fixture-suite"/>
<properties name="siteUrl" value="http://localhost:18080/axelor-erp/"/>
</properties></testsuite></testsuites>"""


class CIGuards(unittest.TestCase):
    def test_report_rejects_failure_skip_wrong_identity_or_count(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "junit.xml"
            path.write_text(XML)
            self.assertEqual(ci.verify_report(path, "fixture-suite", ci_url(), 1)["tests"], 1)
            variants = (
                XML.replace('failures="0"', 'failures="1"'),
                XML.replace("</testcase>", "<failure/></testcase>"),
                XML.replace("</testcase>", "<skipped/></testcase>"),
                XML.replace('value="fixture-suite"', 'value="wrong-suite"'),
                XML.replace('value="fixture-run"', 'value=""'),
                XML.replace('tests="1"', 'tests="2"'),
            )
            for index, body in enumerate(variants):
                with self.subTest(variant=index):
                    path.write_text(body)
                    with self.assertRaises(RuntimeError):
                        ci.verify_report(path, "fixture-suite", ci_url(), 1)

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
