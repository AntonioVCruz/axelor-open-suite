#!/usr/bin/env python3
"""CI execution/reporting only. Never performs authoritative suite replacement."""

import hashlib
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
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


def expected_identities(value, selected):
    mapping = json.loads(value)
    require(isinstance(mapping, dict) and set(mapping) == {case["name"] for case in selected},
            "Configure exactly the selected case names in the protected environment")
    require(all(isinstance(item, str) and str(uuid.UUID(item)) == item for item in mapping.values()),
            "Expected case identities must be canonical UUIDs")
    require(len(set(mapping.values())) == len(mapping), "Expected case identities must be unique")
    return mapping


def verify_report(path, suite, url, expected, run_id=None):
    expected_count = len(expected)
    tree = ET.parse(path).getroot()
    cases = tree.findall(".//testcase")
    require(len(cases) == expected_count and int(tree.get("tests", "-1")) == expected_count,
            "JUnit execution count differs from local selection")
    for element in tree.iter():
        require(all(int(element.get(key, "0")) == 0 for key in ("failures", "errors", "skipped")),
                "JUnit reports a failure, error or skip")
    require(not any(tree.findall(".//" + tag) for tag in ("failure", "error", "skipped")),
            "JUnit contains a failure, error or skip")
    properties = {name: {item.get("value") for item in tree.iter() if item.get("name") == name}
                  for name in ("taskId", "testSuiteId", "siteUrl")}
    require(properties["testSuiteId"] == {suite} and properties["siteUrl"] == {url}
            and len(properties["taskId"]) == 1, "JUnit suite/target/run identity missing or mismatched")
    actual_run = next(iter(properties["taskId"]))
    require(isinstance(actual_run, str) and re.fullmatch(r"[A-Za-z0-9]{8,40}", actual_run)
            and (run_id is None or actual_run == run_id), "JUnit run differs from the CLI run URL")
    ids = []
    for case in cases:
        require(case.get("status") == "success", "JUnit case did not pass")
        matches = [item.get("value") for item in case.iter() if item.get("name") == "testCaseUuid"]
        require(len(matches) == 1 and matches[0], "JUnit case identity missing")
        ids.extend(matches)
    require(len(set(ids)) == expected_count, "Duplicate JUnit case identity")
    require(set(ids) == set(expected.values()), "JUnit cases differ from the intended case identities")
    return {"run_id": actual_run, "case_uuids": ids, "tests": expected_count}


def fixture_counts():
    project, folder = runtime()
    tables = ("crm_lead", "crm_lost_reason", "base_partner", "ical_event", "crm_opportunity")
    sql = "select " + ",".join("(select count(*) from " + table + ")" for table in tables)
    result = subprocess.run([
        "docker", "compose", "--project-name", project, "--env-file", str(folder / "local.env"),
        "-f", str(REPO / "tests/E2E/compose.yaml"), "exec", "-T", "db", "psql", "-U", "axelor",
        "-d", "axelor", "-Atc", sql,
    ], capture_output=True, text=True, check=True)
    values = result.stdout.strip().split("|")
    require(len(values) == len(tables) and all(re.fullmatch(r"[0-9]+", v) for v in values),
            "Fixture counts unavailable")
    return dict(zip(tables, map(int, values)))


def cli_run_id(log, suite):
    matches = set(re.findall(r"https://app\.testrigor\.com/test-suites/" + re.escape(suite)
                             + r"/runs/([A-Za-z0-9]{8,40})(?![A-Za-z0-9])", log.read_text()))
    require(len(matches) == 1, "CLI run identity unavailable or ambiguous")
    return next(iter(matches))


def retain(report):
    """Export only constructed metadata. Never upload vendor XML or free-form logs."""
    raw, output = report / "raw", report / "retained"
    require(not output.exists(), "Retained outputs already exist")
    output.mkdir(parents=True)
    load = lambda name: json.loads((raw / name).read_text()) if (raw / name).exists() else {}
    source, exit_data, summary = load("manifest.json"), load("cli-exit.json"), load("junit-summary.json")
    manifest_keys = ("application_revision", "harness_revision", "intended_cases", "expected_case_ids",
                     "suite_id", "target", "input_sha256", "resolved_case_sha256", "scope")
    manifest = {key: source[key] for key in manifest_keys if key in source}
    preflight = source.get("syntax_preflight", {})
    if preflight.get("source") == "hosted":
        manifest["syntax_preflight"] = {"source": "hosted"}
    elif preflight.get("source") == "local-attestation":
        require(re.fullmatch(r"[a-f0-9]{64}", preflight.get("evidence_sha256", "")), "Invalid syntax evidence hash")
        for key in ("validated_at", "expires_at"):
            require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00", preflight.get(key, "")),
                    "Invalid retained syntax timestamp")
        manifest["syntax_preflight"] = {key: preflight[key] for key in ("source", "validated_at", "expires_at", "evidence_sha256")}
    manifest["cli_version"] = "3.0.0"
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    code = exit_data.get("cli_exit")
    require(code is None or type(code) is int, "Invalid CLI exit metadata")
    verified = code == 0 and bool(summary)
    safe_summary = {key: summary[key] for key in ("run_id", "case_uuids", "tests") if key in summary}
    (output / "cli-exit.json").write_text(json.dumps({"cli_exit": code}), encoding="utf-8")
    (output / "junit-summary.json").write_text(json.dumps(safe_summary), encoding="utf-8")
    (output / "run-summary.json").write_text(json.dumps({
        "execution_verified": verified, "cli_exit": code,
        "cloud_launch_attempted": (raw / "launch.json").exists(),
        "diagnostics": "Raw vendor XML, error messages and logs are excluded from artifacts",
    }), encoding="utf-8")
    fixture = load("fixture-summary.json")
    safe_fixture = {key: {table: count for table, count in values.items()
                          if table in ("crm_lead", "crm_lost_reason", "base_partner", "ical_event", "crm_opportunity")
                          and type(count) is int and count >= 0}
                    for key, values in fixture.items() if key in ("before", "after") and isinstance(values, dict)}
    (output / "fixture-summary.json").write_text(json.dumps(safe_fixture), encoding="utf-8")
    # Rebuild JUnit from trusted local names/IDs and the validated execution summary.
    expected = source.get("expected_case_ids", {}) or {"CI verification": ""}
    tree = ET.Element("testsuites", tests=str(len(expected)), failures="0",
                      errors="0" if verified else str(len(expected)), skipped="0")
    group = ET.SubElement(tree, "testsuite", tests=str(len(expected)))
    properties = ET.SubElement(group, "properties")
    for name, value in (("taskId", safe_summary.get("run_id", "")),
                        ("testSuiteId", source.get("suite_id", "")), ("siteUrl", source.get("target", ""))):
        ET.SubElement(properties, "property", name=name, value=value)
    for name, identity in expected.items():
        case = ET.SubElement(group, "testcase", name=name, status="success" if verified else "failure")
        props = ET.SubElement(case, "properties")
        ET.SubElement(props, "property", name="testCaseUuid", value=identity)
        if not verified:
            ET.SubElement(case, "error", message="CI execution verification did not pass; inspect protected run")
    ET.ElementTree(tree).write(output / "junit.xml", encoding="utf-8", xml_declaration=True)


def syntax_metadata(line):
    try:
        value = json.loads(line)
        require(isinstance(value, dict) and value.get("kind") == "testrigor-syntax-http-diagnostic", "Not metadata")
        safe = {"kind": value["kind"]}
        for key in ("status",):
            item = value.get(key)
            if type(item) is int and 100 <= item <= 599:
                safe[key] = item
        for key in ("textMentions1010", "bodyReadable", "rayHeaderPresent"):
            if type(value.get(key)) is bool:
                safe[key] = value[key]
        patterns = {"nodeVersion": r"v[0-9]+\.[0-9]+\.[0-9]+",
                    "path": r"/api/v1/apps/[A-Za-z0-9]+/validate-syntax"}
        for key, pattern in patterns.items():
            if isinstance(value.get(key), str) and re.fullmatch(pattern, value[key]):
                safe[key] = value[key]
        for key, allowed in {"method": ("POST",), "origin": ("https://api2.testrigor.com",)}.items():
            if value.get(key) in allowed:
                safe[key] = value[key]
        return json.dumps(safe) + "\n"
    except (ValueError, RuntimeError, TypeError):
        return ""


def logged(command, env, path, syntax_only=False):
    metadata = path.with_suffix(".metadata.jsonl")
    if syntax_only:
        metadata.write_text("", encoding="utf-8")
        env = dict(env, AXELOR_E2E_SYNTAX_METADATA_FILE=str(metadata))
    with path.open("w", encoding="utf-8") as output:
        child = subprocess.Popen(command, cwd=REPO, env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for line in child.stdout:
            safe = "" if syntax_only else redact(line)
            output.write(safe)
            output.flush()
            print(safe, end="", flush=True)
        code = child.wait()
        child.stdout.close()
        if syntax_only:
            require(metadata.stat().st_size <= 65536, "Diagnostic metadata exceeds limit")
            for line in metadata.read_text(encoding="utf-8").splitlines():
                safe = redact(syntax_metadata(line))
                output.write(safe)
                print(safe, end="", flush=True)
            safe = "Syntax validation process exit: " + str(code) + "\n"
            output.write(safe)
            print(safe, end="", flush=True)
        return code


def syntax_environment(env):
    result = env.copy()
    preload = (REPO / "tests/E2E/scripts/testrigor-rest-diagnostics.cjs").as_posix()
    result["NODE_OPTIONS"] = (result.get("NODE_OPTIONS", "") + " --require=" + json.dumps(preload)).strip()
    result["AXELOR_E2E_SYNTAX_DIAGNOSTIC"] = "1"
    return result


def resolved_case_text(case, expected):
    body = {"customSteps": case["customSteps"], "labels": case["labels"], "testCaseUuid": expected[case["name"]]}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"


def verify_syntax_attestation(suite, expected, resolved, root=REPO, now=None):
    evidence = root / "tests/E2E/evidence/local-syntax-validation.json"
    data = json.loads(evidence.read_text(encoding="utf-8"))
    require(data.get("schema") == 1 and data.get("result") == "passed" and data.get("cli_version") == "3.0.0",
            "Unrecognized local syntax evidence")
    require(data.get("suite_id") == suite and data.get("expected_case_ids") == expected,
            "Local syntax evidence suite/case identity mismatch")
    issued = datetime.datetime.fromisoformat(data["validated_at"])
    expires = datetime.datetime.fromisoformat(data["expires_at"])
    now = now or datetime.datetime.now(datetime.timezone.utc)
    require(issued.utcoffset() == expires.utcoffset() == datetime.timedelta(0), "Syntax evidence must use UTC")
    require(issued <= now < expires and datetime.timedelta(0) < expires - issued <= datetime.timedelta(hours=48),
            "Local syntax evidence expired, future-dated or invalid")
    paths = sorted((root / "tests/E2E/test-cases").glob("*.yaml")) + sorted((root / "tests/E2E/rules").glob("*.txt"))
    require(len(paths) == 12 and sum(path.suffix == ".yaml" for path in paths) == 2,
            "Local syntax evidence requires the exact two-case/ten-rule scope")
    actual = {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    require(actual == data.get("input_sha256"), "Local syntax evidence input inventory/hash mismatch")
    rendered = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in resolved.glob("*.yaml")}
    require(len(rendered) == 2 and rendered == data.get("resolved_case_sha256"), "Resolved case hash mismatch")
    return {"source": "local-attestation", "validated_at": data["validated_at"], "expires_at": data["expires_at"],
            "evidence_sha256": hashlib.sha256(evidence.read_bytes()).hexdigest()}


def syntax_preflight(validation, env, raw, suite, expected, resolved):
    mode = env.get("AXELOR_E2E_SYNTAX_SOURCE", "hosted")
    require(mode in ("hosted", "local-attestation"), "Unknown syntax preflight source")
    if mode == "local-attestation":
        proof = verify_syntax_attestation(suite, expected, resolved)
        print("Syntax preflight: matching unexpired local validation evidence; no hosted syntax request", flush=True)
        return proof
    require(logged(validation, syntax_environment(env), raw / "syntax.log", syntax_only=True) == 0,
            "Syntax failed; no run started")
    return {"source": "hosted"}


def main():
    report = pathlib.Path(os.environ["AXELOR_E2E_REPORT_DIR"])
    project, folder = runtime()
    if len(sys.argv) > 1 and sys.argv[1] == "retain":
        retain(report)
        return
    require(os.environ.get("TESTRIGOR_E2E_ENABLED") == "true", "CI cloud execution is not enabled")
    suite, token = os.environ.get("TESTRIGOR_SUITE_ID", ""), os.environ.get("TESTRIGOR_API_KEY", "")
    require(re.fullmatch(r"[A-Za-z0-9]+", suite) and token, "Dedicated suite/token missing")
    branch, commit = os.environ.get("CI_BRANCH", ""), os.environ.get("CI_COMMIT", "")
    require(branch and re.fullmatch(r"[a-f0-9]{40}", commit), "Reviewed branch/commit identity missing")
    require(not report.exists() or not any(report.iterdir()), "Choose a fresh report directory")
    report.mkdir(parents=True, exist_ok=True)
    raw = report / "raw"
    raw.mkdir()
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
            "console.log(JSON.stringify(c)));")
    selected = json.loads(subprocess.check_output(["node", "-e", code, str(parser), pattern],
                                                 cwd=REPO, env=env, text=True))
    require(selected and all("axelor-crm-regression" in case["labels"] for case in selected),
            "Local case/label selection mismatch")
    for case in selected:
        case["name"] = case.pop("description")
    expected = expected_identities(os.environ.get("TESTRIGOR_CASE_IDS", "{}"), selected)
    resolved = raw / "resolved-cases"
    resolved.mkdir()
    for case in selected:
        (resolved / (case["name"] + ".yaml")).write_text(resolved_case_text(case, expected), encoding="utf-8", newline="\n")
    pattern = (resolved / "*.yaml").as_posix()
    validation = [str(cli), "test-suite", "validate-syntax", suite, "--test-cases-path", pattern,
                  "--rules-path", rules, "--explicit-mutations"]
    syntax_proof = syntax_preflight(validation, env, raw, suite, expected, resolved)
    require_idle(suite, token)
    url = "http://localhost:18080/axelor-erp/"
    command = [str(cli), "test-suite", "run", suite, "--localhost", "--url", url,
               "--min-port", "44241", "--max-port", "44241", "--test-cases-path", pattern,
               "--rules-path", rules, "--labels", "axelor-crm-regression", "--branch", branch,
               "--commit", commit, "--junit-report-save-path", str(raw / "junit.xml")]
    manifest = {"application_revision": commit, "harness_revision": head, "syntax_preflight": syntax_proof,
                "intended_cases": [{"name": c["name"], "labels": c["labels"]} for c in selected],
                "expected_case_ids": expected,
                "suite_id": suite, "target": url, "cli_version": version,
                "input_sha256": {str(path.relative_to(REPO)): hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in (REPO / "tests/E2E").rglob("*")
                                 if path.is_file() and "__pycache__" not in path.parts},
                "scope": "branch run; no authoritative replacement", "command": command}
    manifest["resolved_case_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in resolved.glob("*.yaml")}
    (raw / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    before = fixture_counts()
    require(before["crm_lead"] == before["crm_lost_reason"] == 0, "Fixture contains CRM records")
    fixture = {"before": before}
    (raw / "fixture-summary.json").write_text(json.dumps(fixture), encoding="utf-8")
    (raw / "launch.json").write_text('{"attempted": true}', encoding="utf-8")
    result = logged(command, env, raw / "cli.log")
    (raw / "cli-exit.json").write_text(json.dumps({"cli_exit": result}), encoding="utf-8")
    fixture["after"] = fixture_counts()
    (raw / "fixture-summary.json").write_text(json.dumps(fixture), encoding="utf-8")
    if result:
        sys.exit(result)
    require(fixture["after"] == before, "Browser run changed fixture baseline counts")
    summary = verify_report(raw / "junit.xml", suite, url, expected, cli_run_id(raw / "cli.log", suite))
    summary["limits"] = "Step/flow identities, warnings/retries and browser cleanup need remote evidence review"
    (raw / "junit-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        message = str(error) if isinstance(error, RuntimeError) else "CI verification failed; response withheld"
        print(redact(type(error).__name__ + ": " + message), file=sys.stderr)
        sys.exit(1)
