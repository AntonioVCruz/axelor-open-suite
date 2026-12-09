#!/usr/bin/env python3
"""Renew operator-attested syntax evidence; never starts browser execution."""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import tempfile

spec = importlib.util.spec_from_file_location("ci", pathlib.Path(__file__).with_name("ci-run.py"))
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--evidence", type=pathlib.Path, help="Optional private invocation witness destination")
    args.add_argument("--cli-entry", type=pathlib.Path, help="Installed CLI bin/run.js when using Windows npm shims")
    options = args.parse_args()
    suite = os.environ["TESTRIGOR_SUITE_ID"]
    token = os.environ["TESTRIGOR_API_KEY"]
    ci.require(token and ci.re.fullmatch(r"[A-Za-z0-9]+", suite), "Suite/credential missing")
    cli = options.cli_entry or pathlib.Path(shutil.which("testrigor") or "")
    ci.require(cli.is_file(), "Install testRigor CLI3.0.0")
    cli_command = ["node", str(cli)] if options.cli_entry else [str(cli)]
    env = os.environ.copy()
    version = subprocess.check_output(cli_command + ["--version"], env=env, text=True).strip()
    ci.require("/3.0.0 " in version, "Unexpected CLI version")
    parser = cli.resolve().parents[1] / "dist/util/parser.js"
    code = "require(process.argv[1]).parseTestCases(process.argv[2]).then(c=>console.log(JSON.stringify(c)))"
    cases = json.loads(subprocess.check_output(["node", "-e", code, str(parser), "tests/E2E/test-cases/*.yaml"], cwd=ci.REPO, env=env, text=True))
    for case in cases:
        case["name"] = case.pop("description")
    ci.require(len(cases) == 2, "Exactly two regression cases required")
    expected = ci.expected_identities(os.environ["TESTRIGOR_CASE_IDS"], cases)
    paths = sorted((ci.REPO / "tests/E2E/test-cases").glob("*.yaml")) + sorted((ci.REPO / "tests/E2E/rules").glob("*.txt"))
    ci.require(len(paths) == 12, "Exactly two cases and ten rules required")
    hashes = {p.relative_to(ci.REPO).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    with tempfile.TemporaryDirectory(prefix="axelor-local-syntax-") as folder:
        root = pathlib.Path(folder)
        resolved = root / "resolved"
        resolved.mkdir()
        rules = root / "rules"
        rules.mkdir()
        for path in paths:
            if path.suffix == ".txt":
                data = path.read_bytes()
                ci.require(hashlib.sha256(data).hexdigest() == hashes[path.relative_to(ci.REPO).as_posix()], "Rule changed during snapshot")
                (rules / path.name).write_bytes(data)
        for case in cases:
            (resolved / (case["name"] + ".yaml")).write_text(ci.resolved_case_text(case, expected), encoding="utf-8", newline="\n")
        resolved_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in resolved.glob("*.yaml")}
        command = cli_command + ["test-suite", "validate-syntax", suite, "--test-cases-path", (resolved / "*.yaml").as_posix(),
                   "--rules-path", (rules / "*.txt").as_posix(), "--explicit-mutations"]
        ci.require(ci.logged(command, ci.syntax_environment(env), root / "syntax.log", syntax_only=True) == 0,
                   "Local syntax failed; existing evidence was not renewed")
    ci.require(hashes == {p.relative_to(ci.REPO).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
               "Inputs changed during validation; evidence not renewed")
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    receipt = {"schema": 1, "result": "passed", "cli_version": "3.0.0", "suite_id": suite, "expected_case_ids": expected,
               "validated_at": now.isoformat(), "expires_at": (now + datetime.timedelta(hours=48)).isoformat(),
               "input_sha256": hashes, "resolved_case_sha256": resolved_hashes,
               "provenance": "Operator-attested local API validation; not provider-signed or hosted credential verification"}
    if options.evidence:
        witness = dict(receipt, command_without_credentials=command, cli_exit=0, browser_run=False, saved_mutations=False)
        options.evidence.write_text(json.dumps(witness, indent=2) + "\n", encoding="utf-8", newline="\n")
    destination = ci.REPO / "tests/E2E/evidence/local-syntax-validation.json"
    destination.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("Validated two resolved cases and ten rules; receipt expires " + receipt["expires_at"])


if __name__ == "__main__":
    main()
