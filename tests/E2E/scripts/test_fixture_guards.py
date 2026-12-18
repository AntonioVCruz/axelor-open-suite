"""Offline checks for provisioning boundaries; no network or real credentials."""

import importlib.util
import pathlib
import unittest
import urllib.request
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location(
    "provision_crm", pathlib.Path(__file__).with_name("provision-crm.py")
)
provision = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provision)


class FixtureGuards(unittest.TestCase):
    def test_remote_or_credential_bearing_url_is_rejected(self):
        for url in ("https://example.com/", "http://localhost.example.com/",
                    "http://user:password@localhost/", "http://localhost/?token=x"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                provision.Fixture(url)

    def test_redirect_cannot_leave_fixture_origin(self):
        handler = provision.SameOriginRedirect(("http", "localhost", 18080))
        request = urllib.request.Request("http://localhost:18080/axelor-erp/")
        for target in ("https://example.com/", "http://localhost:18081/"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                handler.redirect_request(request, None, 302, "Found", {}, target)

    def test_residue_or_unknown_count_prevents_provisioning(self):
        fixture = provision.Fixture("http://localhost:18080/axelor-erp/")
        for count in (1, None, False):
            with self.subTest(count=count), patch.object(
                fixture, "search", return_value={"total": count}
            ), self.assertRaises(RuntimeError):
                fixture.require_empty()

    def test_missing_module_does_not_count_as_ready(self):
        self.assertFalse(provision.ready({}))
        self.assertFalse(provision.ready({
            "crm": {"active": True, "initDataLoaded": True, "languageSelect": "en"}
        }))

    def test_initialized_fixture_is_not_reconfigured(self):
        fixture = Mock()
        fixture.apps.return_value = {
            name: {"active": True, "initDataLoaded": True, "languageSelect": "en"}
            for name in ("base", "crm")
        }
        with patch.object(provision, "Fixture", return_value=fixture):
            provision.main()
        fixture.request.assert_not_called()

    def test_partial_install_is_preserved(self):
        fixture = Mock()
        fixture.apps.return_value = {
            "base": {"active": True, "initDataLoaded": True, "languageSelect": "en"},
            "crm": {"active": False, "initDataLoaded": False, "languageSelect": "en"},
        }
        with patch.object(provision, "Fixture", return_value=fixture), self.assertRaises(RuntimeError):
            provision.main()
        fixture.request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
