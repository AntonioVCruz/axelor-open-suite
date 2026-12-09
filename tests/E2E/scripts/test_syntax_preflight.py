"""Offline refusal paths for temporary, operator-attested local validation."""
import datetime
import hashlib
import importlib.util
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("ci_preflight", pathlib.Path(__file__).with_name("ci-run.py"))
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)
NOW = datetime.datetime(2026, 12, 9, tzinfo=datetime.timezone.utc)
EXPECTED = {"case": "00000000-0000-4000-8000-000000000001"}


class SyntaxPreflight(unittest.TestCase):
    def fixture(self, root):
        paths = [root / "tests/E2E/test-cases" / (str(i) + ".yaml") for i in range(2)]
        paths += [root / "tests/E2E/rules" / (str(i) + ".txt") for i in range(10)]
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("synthetic steps\n")
        data = {"schema": 1, "result": "passed", "cli_version": "3.0.0", "suite_id": "FixtureSuite",
                "expected_case_ids": EXPECTED, "validated_at": (NOW - datetime.timedelta(hours=1)).isoformat(),
                "expires_at": (NOW + datetime.timedelta(hours=1)).isoformat(),
                "input_sha256": {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
        evidence = root / "tests/E2E/evidence/local-syntax-validation.json"
        evidence.parent.mkdir()
        resolved = root / "resolved"
        resolved.mkdir()
        for index in range(2):
            (resolved / (str(index) + ".yaml")).write_text("resolved fixture")
        data["resolved_case_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in resolved.glob("*.yaml")}
        evidence.write_text(json.dumps(data))
        return data, evidence, paths

    def test_exact_evidence_passes_and_changed_inventory_or_bytes_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            _, _, paths = self.fixture(root)
            self.assertEqual(ci.verify_syntax_attestation("FixtureSuite", EXPECTED, root / "resolved", root, NOW)["source"], "local-attestation")
            resolved = root / "resolved/0.yaml"
            resolved.write_text("changed resolved steps with unchanged source and identities")
            with self.assertRaisesRegex(RuntimeError, "Resolved case hash"):
                ci.verify_syntax_attestation("FixtureSuite", EXPECTED, root / "resolved", root, NOW)
            resolved.write_text("resolved fixture")
            original = paths[0].read_bytes()
            paths[0].write_text("changed")
            with self.assertRaisesRegex(RuntimeError, "hash mismatch"):
                ci.verify_syntax_attestation("FixtureSuite", EXPECTED, root / "resolved", root, NOW)
            paths[0].write_bytes(original)
            extra = paths[0].with_name("extra.yaml")
            extra.write_text("extra")
            with self.assertRaises(RuntimeError):
                ci.verify_syntax_attestation("FixtureSuite", EXPECTED, root / "resolved", root, NOW)
            extra.unlink()
            paths[0].unlink()
            with self.assertRaises(RuntimeError):
                ci.verify_syntax_attestation("FixtureSuite", EXPECTED, root / "resolved", root, NOW)

    def test_evidence_rejects_expiry_future_extended_lifetime_and_wrong_identities(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            data, evidence, _ = self.fixture(root)
            variants = [{"result": "failed"}, {"schema": 2}, {"cli_version": "other"}, {"suite_id": "Other"},
                        {"expected_case_ids": {}}, {"input_sha256": {}},
                        {"expires_at": NOW.isoformat()}, {"validated_at": (NOW + datetime.timedelta(minutes=1)).isoformat()},
                        {"expires_at": (NOW + datetime.timedelta(days=3)).isoformat()}, {"validated_at": "2026-12-08T23:00:00"}]
            for variant in variants:
                with self.subTest(variant=variant):
                    evidence.write_text(json.dumps(dict(data, **variant)))
                    with self.assertRaises(RuntimeError):
                        ci.verify_syntax_attestation("FixtureSuite", EXPECTED, root / "resolved", root, NOW)

    def test_default_requires_hosted_success_and_never_falls_back(self):
        with patch.object(ci, "logged", return_value=1) as hosted, patch.object(ci, "verify_syntax_attestation") as local:
            with self.assertRaisesRegex(RuntimeError, "Syntax failed"):
                ci.syntax_preflight([], {}, pathlib.Path("unused"), "FixtureSuite", EXPECTED, pathlib.Path("resolved"))
            hosted.assert_called_once()
            local.assert_not_called()
        with patch.object(ci, "logged") as hosted, patch.object(ci, "verify_syntax_attestation", return_value={"source": "local-attestation"}) as local:
            ci.syntax_preflight([], {"AXELOR_E2E_SYNTAX_SOURCE": "local-attestation"}, pathlib.Path("unused"), "FixtureSuite", EXPECTED, pathlib.Path("resolved"))
            hosted.assert_not_called()
            local.assert_called_once_with("FixtureSuite", EXPECTED, pathlib.Path("resolved"))
            with self.assertRaises(RuntimeError):
                ci.syntax_preflight([], {"AXELOR_E2E_SYNTAX_SOURCE": "skip"}, pathlib.Path("unused"), "FixtureSuite", EXPECTED, pathlib.Path("resolved"))


if __name__ == "__main__":
    unittest.main()
