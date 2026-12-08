#!/usr/bin/env python3
"""CI execution/reporting only. Never performs authoritative suite replacement."""

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

REPO = pathlib.Path(__file__).resolve().parents[3]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def runtime():
    project = os.environ.get("AXELOR_E2E_PROJECT", "axelor-e2e-ci")
    require(re.fullmatch(r"axelor-e2e-[a-z0-9][a-z0-9-]*", project), "Invalid fixture project")
    name = "e2e-runtime" if project == "axelor-e2e-local" else "e2e-runtime-" + project
    return project, REPO / "build" / name


def redact(text):
    secrets = [os.environ.get("TESTRIGOR_API_KEY"), os.environ.get("AXELOR_E2E_APP_PASSWORD")]
    _, folder = runtime()
    if (folder / "local.env").exists():
        secrets.extend(line.partition("=")[2] for line in (folder / "local.env").read_text().splitlines()
                       if line.startswith("AXELOR_E2E_DB_PASSWORD="))
    for value in secrets:
        if value:
            text = text.replace(value, "[REDACTED]")
    return text


class RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise RuntimeError("Unexpected status redirect; authentication not forwarded")


def require_idle(suite, token):
    request = urllib.request.Request(
        "https://app.testrigor.com/api/v1/apps/" + suite + "/status",
        headers={"auth-token": token, "Accept": "application/json",
                 "User-Agent": "axelor-open-suite-e2e-ci/1.0"},
    )
    try:
        with urllib.request.build_opener(RefuseRedirect()).open(request, timeout=20) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    # CLI 3.0.0 uses HTTP status:200 passed,229 cancelled,230 failed,227/228 active.
    require(status in (200, 229, 230), "Suite active or status unverified; no run started")


def verify_report(path, suite, url, expected_count):
    tree = ET.parse(path).getroot()
    cases = tree.findall(".//testcase")
    require(len(cases) == expected_count and int(tree.get("tests", "-1")) == expected_count,
            "JUnit execution count differs from local selection")
    for element in tree.iter():
        require(all(int(element.get(key, "0")) == 0 for key in ("failures", "errors", "skipped")),
                "JUnit reports a failure, error or skip")
    require(not any(tree.findall(".//" + tag) for tag in ("failure", "error", "skipped")),
            "JUnit contains a failure, error or skip")
    properties = {item.get("name"): item.get("value") for item in tree.iter()
                  if item.get("name") in ("taskId", "testSuiteId", "siteUrl")}
    require(properties.get("testSuiteId") == suite and properties.get("siteUrl") == url
            and properties.get("taskId"), "JUnit suite/target/run identity missing or mismatched")
    ids = []
    for case in cases:
        require(case.get("status") == "success", "JUnit case did not pass")
        matches = [item.get("value") for item in case.iter() if item.get("name") == "testCaseUuid"]
        require(len(matches) == 1 and matches[0], "JUnit case identity missing")
        ids.extend(matches)
    require(len(set(ids)) == expected_count, "Duplicate JUnit case identity")
    return {"run_id": properties["taskId"], "case_uuids": ids, "tests": expected_count}


def logged(command, env, path):
    with path.open("w", encoding="utf-8") as output:
        child = subprocess.Popen(command, cwd=REPO, env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for line in child.stdout:
            safe = redact(line)
            output.write(safe)
            output.flush()
            print(safe, end="", flush=True)
        return child.wait()


def main():
    report = pathlib.Path(os.environ["AXELOR_E2E_REPORT_DIR"])
    project, folder = runtime()
    if len(sys.argv) > 1 and sys.argv[1] == "logs":
        report.mkdir(parents=True, exist_ok=True)
        command = ["docker", "compose", "--project-name", project, "--env-file",
                   str(folder / "local.env"), "-f", str(REPO / "tests/E2E/compose.yaml"),
                   "logs", "--no-color", "--tail=250", "app", "db"]
        result = subprocess.run(command, capture_output=True, text=True, errors="replace")
        (report / "containers.log").write_text(redact(result.stdout + result.stderr), encoding="utf-8")
        return
    require(os.environ.get("TESTRIGOR_E2E_ENABLED") == "true", "CI cloud execution is not enabled")
    suite, token = os.environ.get("TESTRIGOR_SUITE_ID", ""), os.environ.get("TESTRIGOR_API_KEY", "")
    require(re.fullmatch(r"[A-Za-z0-9]+", suite) and token, "Dedicated suite/token missing")
    branch, commit = os.environ.get("CI_BRANCH", ""), os.environ.get("CI_COMMIT", "")
    require(branch and re.fullmatch(r"[a-f0-9]{40}", commit), "Reviewed branch/commit identity missing")
    require(not report.exists() or not any(report.iterdir()), "Choose a fresh report directory")
    report.mkdir(parents=True, exist_ok=True)
    cli = pathlib.Path(shutil.which("testrigor") or "")
    require(cli.is_file(), "Install verified testRigor CLI 3.0.0")
    env = os.environ.copy()
    env.pop("TR_BRANCH", None)
    env.pop("TR_COMMIT", None)
    env["TESTRIGOR_CLI_HOME"] = str(report.parent / (".testrigor-cache-" + report.name))
    version = subprocess.check_output([str(cli), "--version"], env=env, text=True).strip()
    require("/3.0.0 " in version, "Unexpected CLI version")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    require(head == commit == (folder / "source.sha").read_text().strip(), "Source/harness revision mismatch")
    pattern, rules = "tests/E2E/test-cases/*.yaml", "tests/E2E/rules/*.txt"
    parser = cli.resolve().parents[1] / "dist/util/parser.js"
    code = ("require(process.argv[1]).parseTestCases(process.argv[2]).then(c=>"
            "console.log(JSON.stringify(c.map(x=>({name:x.description,labels:x.labels||[]})))));")
    selected = json.loads(subprocess.check_output(["node", "-e", code, str(parser), pattern],
                                                 cwd=REPO, env=env, text=True))
    require(selected and all("axelor-crm-regression" in case["labels"] for case in selected),
            "Local case/label selection mismatch")
    validation = [str(cli), "test-suite", "validate-syntax", suite, "--test-cases-path", pattern,
                  "--rules-path", rules, "--explicit-mutations"]
    require(logged(validation, env, report / "syntax.log") == 0, "Syntax failed; no run started")
    require_idle(suite, token)
    url = "http://localhost:18080/axelor-erp/"
    command = [str(cli), "test-suite", "run", suite, "--localhost", "--url", url,
               "--min-port", "44241", "--max-port", "44241", "--test-cases-path", pattern,
               "--rules-path", rules, "--labels", "axelor-crm-regression", "--branch", branch,
               "--commit", commit, "--junit-report-save-path", str(report / "junit.xml")]
    manifest = {"application_revision": commit, "harness_revision": head, "intended_cases": selected,
                "suite_id": suite, "target": url, "cli_version": version,
                "input_sha256": {str(path.relative_to(REPO)): hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in (REPO / "tests/E2E").rglob("*")
                                 if path.is_file() and "__pycache__" not in path.parts},
                "scope": "branch run; no authoritative replacement", "command": command}
    (report / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    result = logged(command, env, report / "cli.log")
    (report / "cli-exit.json").write_text(json.dumps({"cli_exit": result}), encoding="utf-8")
    if result:
        sys.exit(result)
    summary = verify_report(report / "junit.xml", suite, url, len(selected))
    summary["limits"] = "Step/flow identities, warnings/retries and browser cleanup need remote evidence review"
    (report / "junit-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        message = str(error) if isinstance(error, RuntimeError) else "CI verification failed; response withheld"
        print(redact(type(error).__name__ + ": " + message), file=sys.stderr)
        sys.exit(1)
