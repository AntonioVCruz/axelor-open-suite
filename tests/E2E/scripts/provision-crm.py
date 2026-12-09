#!/usr/bin/env python3
"""Initialize English CRM on a disposable loopback fixture through Axelor's API."""

import csv
import http.cookiejar
import json
import os
import pathlib
import sys
import time
import urllib.parse
import urllib.request


class SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, origin):
        self.origin = origin

    def redirect_request(self, request, stream, code, message, headers, new_url):
        parsed = urllib.parse.urlsplit(new_url)
        if (parsed.scheme, parsed.hostname, parsed.port) != self.origin:
            raise ValueError("Fixture redirect changed origin")
        return super().redirect_request(request, stream, code, message, headers, new_url)


class Fixture:
    def __init__(self, url):
        parsed = urllib.parse.urlsplit(url)
        if (parsed.scheme != "http" or parsed.hostname not in ("localhost", "127.0.0.1", "::1")
                or parsed.username or parsed.password or parsed.query or parsed.fragment):
            raise ValueError("Provisioning requires a disposable loopback HTTP fixture")
        self.url = url.rstrip("/") + "/"
        self.cookies = http.cookiejar.CookieJar()
        self.client = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookies),
            SameOriginRedirect((parsed.scheme, parsed.hostname, parsed.port)),
        )

    def request(self, path, body=None, timeout=20):
        headers = {"Accept": "application/json"}
        csrf = next((cookie.value for cookie in self.cookies if cookie.name == "CSRF-TOKEN"), None)
        if csrf:
            headers["X-CSRF-Token"] = urllib.parse.unquote(csrf)
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self.url + path, data=json.dumps(body).encode() if body is not None else None, headers=headers
        )
        with self.client.open(request, timeout=timeout) as response:
            result = json.loads(response.read())
        if "status" in result and result["status"] != 0:
            raise RuntimeError("Axelor rejected the fixture request; response withheld")
        return result

    def login(self):
        self.request("ws/public/app/info")
        repo = pathlib.Path(__file__).resolve().parents[3]
        seed_file = repo / "axelor-base/src/main/resources/data-init/input/auth_user.csv"
        with seed_file.open(encoding="utf-8-sig") as stream:
            seed = next(row for row in csv.DictReader(stream, delimiter=";") if row["code"] == "admin")
        self.request("callback", {
            "username": os.environ.get("AXELOR_E2E_APP_USER", seed["code"]),
            "password": os.environ.get("AXELOR_E2E_APP_PASSWORD", seed["password"]),
        })

    def search(self, model, fields, domain=None):
        return self.request("ws/rest/" + model + "/search", {
            "fields": fields, "limit": 10, "offset": 0,
            "data": {"_domain": domain} if domain else {},
        })

    def apps(self):
        rows = self.search("com.axelor.studio.db.App", [
            "id", "version", "code", "active", "initDataLoaded", "languageSelect"
        ], "self.code in ('base', 'crm')")["data"]
        result = {row["code"]: row for row in rows}
        if set(result) != {"base", "crm"}:
            raise RuntimeError("Expected Base and CRM module definitions")
        return result

    def require_empty(self):
        for model in ("Lead", "LostReason"):
            result = self.search("com.axelor.apps.crm.db." + model, ["id"])
            if type(result.get("total")) is not int or result["total"] != 0:
                raise RuntimeError("Provisioning requires empty lead and loss-reason tables")


def ready(apps):
    return set(apps) == {"base", "crm"} and all(
        row.get("active") is True and row.get("initDataLoaded") is True
        and row.get("languageSelect") == "en" for row in apps.values()
    )


def main():
    fixture = Fixture(os.environ.get("AXELOR_E2E_URL", "http://localhost:18080/axelor-erp/"))
    fixture.login()
    fixture.require_empty()
    apps = fixture.apps()
    if ready(apps):
        print("English Base/CRM already initialized; empty fixture verified")
        return
    if any(row.get("active") for row in apps.values()):
        raise RuntimeError("Partially configured fixture; preserve it and use a fresh project")
    crm = apps["crm"]
    fixture.request("ws/rest/com.axelor.studio.db.App", {
        "data": {"id": crm["id"], "version": crm["version"], "languageSelect": "en"}
    })
    # Studio 4.0.7's Install button saves this field, then invokes this action.
    # AppService installs Base as a dependency; demo data remains disabled.
    print("Installing English CRM and its Base dependency", flush=True)
    fixture.request("ws/action/action-app-method-install-app", {
        "model": "com.axelor.studio.db.App",
        "data": {"context": {"_model": "com.axelor.studio.db.App", "id": crm["id"]}},
    }, timeout=300)
    for attempt in range(30):
        if ready(fixture.apps()):
            fixture.require_empty()
            print("English Base/CRM initialized; empty fixture verified")
            return
        if attempt % 6 == 0:
            print("Waiting for module initialization", flush=True)
        time.sleep(2)
    raise RuntimeError("CRM initialization did not complete")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        message = str(error) if isinstance(error, (RuntimeError, ValueError)) else "Provisioning failed; response withheld"
        print(type(error).__name__ + ": " + message, file=sys.stderr)
        sys.exit(1)
