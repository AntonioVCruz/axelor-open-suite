"""Exercise the copyable commands with a stub CLI and no services or network."""

import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import socket
import threading
import time
import unittest

E2E = pathlib.Path(__file__).resolve().parents[1]
BASH = ("C:/Program Files/Git/bin/bash.exe" if os.name == "nt"
        and pathlib.Path("C:/Program Files/Git/bin/bash.exe").is_file() else shutil.which("bash"))


class ReadmeCommands(unittest.TestCase):
    def commands(self, syntax_exit, install_exit=0, ready_exit=0, ready_failures=0, provision_exit=0,
                 ready_timeout="2400"):
        blocks = re.findall(r"```bash\n(.*?)```", (E2E / "README.md").read_text(), re.S)
        fixture = next(block for block in blocks if "install-axelor.sh install" in block)
        execution = next(block for block in blocks if "test-suite run" in block)
        stubs = '''
record_fixture() {
  printf '%s|%s|%s|%s\\n' "$1" "$AXELOR_E2E_PROJECT" "$AXELOR_E2E_PORT" "$AXELOR_E2E_URL" >> "$PROBE_LOG"
}
bash() {
  record_fixture "$2"
  if [[ $2 == install ]]; then return "$PROBE_INSTALL_EXIT"; fi
  ready_calls=$(( ${ready_calls:-0} + 1 ))
  if (( ready_calls <= PROBE_READY_FAILURES )); then return 1; fi
  return "$PROBE_READY_EXIT"
}
sleep() { :; }
timeout() {
  if [[ $PROBE_READY_EXIT != 0 ]]; then record_fixture ready; return 124; fi
  eval "${!#}"
}
python() { record_fixture provision; return "$PROBE_PROVISION_EXIT"; }
testrigor() {
  printf 'cli' >> "$PROBE_LOG"
  printf '|%s' "$@" >> "$PROBE_LOG"
  printf '\\n' >> "$PROBE_LOG"
  if [[ $2 == validate-syntax ]]; then return "$PROBE_SYNTAX_EXIT"; fi
}
'''
        with tempfile.TemporaryDirectory() as folder:
            log = pathlib.Path(folder) / "commands.log"
            env = dict(os.environ, PROBE_LOG=log.as_posix(), PROBE_SYNTAX_EXIT=str(syntax_exit),
                       PROBE_INSTALL_EXIT=str(install_exit), PROBE_READY_EXIT=str(ready_exit),
                       PROBE_READY_FAILURES=str(ready_failures), PROBE_PROVISION_EXIT=str(provision_exit),
                       AXELOR_E2E_PROJECT="axelor-e2e-second", AXELOR_E2E_PORT="18089",
                       AXELOR_E2E_URL="http://localhost:18080/stale/",
                       AXELOR_E2E_READY_TIMEOUT=ready_timeout,
                       TESTRIGOR_SUITE_ID="FixtureSuite123", TESTRIGOR_API_KEY="harmless-marker",
                       REPORT_PATH=(pathlib.Path(folder) / "junit.xml").as_posix())
            result = subprocess.run([BASH, "-c", stubs + fixture + execution], env=env,
                                    capture_output=True, text=True)
            return result.returncode, log.read_text().splitlines() if log.exists() else []

    def test_failed_validation_never_invokes_run(self):
        code, lines = self.commands(41)
        self.assertEqual(code, 41)
        self.assertTrue(any("|validate-syntax|" in line for line in lines))
        self.assertFalse(any("|run|" in line for line in lines))

    def test_invalid_timeout_cannot_skip_the_readiness_gate(self):
        for value in ("0", "0.0", "--help", "-1", "1e3", "0.0000000000001", "999999999999999", "inf"):
            with self.subTest(value=value):
                code, lines = self.commands(0, ready_timeout=value)
                self.assertNotEqual(code, 0)
                self.assertFalse(lines)

    def test_failed_setup_cannot_reach_provisioning_or_test_execution(self):
        for install_exit, ready_exit in ((1, 0), (0, 1)):
            with self.subTest(install_exit=install_exit, ready_exit=ready_exit):
                code, lines = self.commands(0, install_exit, ready_exit)
                self.assertNotEqual(code, 0)
                self.assertFalse(any(line.startswith("provision|") or line.startswith("cli|") for line in lines))
                if install_exit:
                    self.assertFalse(any(line.startswith("ready|") for line in lines))
                else:
                    self.assertEqual(sum(line.startswith("ready|") for line in lines), 1)

    def test_real_timeout_stops_a_stalled_loopback_probe(self):
        blocks = re.findall(r"```bash\n(.*?)```", (E2E / "README.md").read_text(), re.S)
        fixture = next(block for block in blocks if "install-axelor.sh install" in block)
        execution = next(block for block in blocks if "test-suite run" in block)
        stop, accepted = threading.Event(), threading.Event()
        # Git Bash can release a terminated child's Windows directory handle asynchronously.
        with socket.socket() as listener, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            listener.settimeout(3)
            port = listener.getsockname()[1]

            def stalled_response():
                try:
                    connection, _ = listener.accept()
                    with connection:
                        accepted.set()
                        stop.wait(4)
                except OSError:
                    pass

            thread = threading.Thread(target=stalled_response, daemon=True)
            thread.start()
            script = pathlib.Path(folder) / "tests/E2E/scripts/install-axelor.sh"
            script.parent.mkdir(parents=True)
            script.write_text('''if [[ $1 == ready ]]; then
  curl --silent "http://127.0.0.1:$AXELOR_E2E_PORT/"
fi
''')
            stubs = '''python() { echo provision; }
testrigor() { echo cli; }
'''
            env = dict(os.environ, AXELOR_E2E_PROJECT="axelor-e2e-stalled", AXELOR_E2E_PORT=str(port),
                       AXELOR_E2E_URL="http://localhost:18080/stale/", AXELOR_E2E_READY_TIMEOUT="0.4",
                       TESTRIGOR_SUITE_ID="FixtureSuite123", TESTRIGOR_API_KEY="harmless-marker", REPORT_PATH="junit.xml")
            started = time.monotonic()
            try:
                result = subprocess.run([BASH, "-c", stubs + fixture + '\necho "URL=${AXELOR_E2E_URL-unset}"\n' + execution],
                                        cwd=folder, env=env, capture_output=True, text=True, timeout=4)
                elapsed = time.monotonic() - started
            finally:
                stop.set()
                thread.join(3)
            self.assertTrue(accepted.is_set())
            self.assertLess(elapsed, 3)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("URL=unset", result.stdout)
            self.assertNotIn("provision", result.stdout)
            self.assertNotIn("cli", result.stdout)

    def test_transient_readiness_failure_recovers_before_provisioning(self):
        code, lines = self.commands(0, ready_failures=2)
        self.assertEqual(code, 0)
        self.assertEqual(sum(line.startswith("ready|") for line in lines), 3)
        self.assertEqual(sum(line.startswith("provision|") for line in lines), 1)
        self.assertTrue(any("|run|" in line for line in lines))

    def test_failed_provisioning_does_not_leave_a_stale_browser_target(self):
        code, lines = self.commands(0, provision_exit=1)
        self.assertNotEqual(code, 0)
        self.assertFalse(any(line.startswith("cli|") for line in lines))

    def test_second_fixture_url_is_used_for_setup_provisioning_and_execution(self):
        code, lines = self.commands(0)
        self.assertEqual(code, 0)
        suffix = "|axelor-e2e-second|18089|http://localhost:18089/axelor-erp/"
        for action in ("install", "ready"):
            self.assertIn(action + "|axelor-e2e-second|18089|", lines)
        self.assertIn("provision" + suffix, lines)
        run = next(line for line in lines if "|run|" in line)
        self.assertIn("|--url|http://localhost:18089/axelor-erp/|", run)
        self.assertNotIn(":18080/", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
