"""Exercise actual bootstrap guards in disposable directories without Docker/network."""

import os
import pathlib
import shutil
import subprocess
import tempfile
import textwrap
import unittest

E2E = pathlib.Path(__file__).resolve().parents[1]
BASH = ("C:/Program Files/Git/bin/bash.exe" if os.name == "nt"
        and pathlib.Path("C:/Program Files/Git/bin/bash.exe").is_file() else shutil.which("bash"))
WEBAPP = "dc50bc5a5c4006c607579bafa18c48564a951d6e"


class BootstrapGuards(unittest.TestCase):
    def shell(self, script, root, revision="a" * 40, interrupt=False):
        env = os.environ.copy()
        env.update(PROBE_ROOT=root.as_posix(), SOURCE_REV=revision, PROBE_REV=revision,
                   PROBE_INTERRUPT="yes" if interrupt else "no")
        return subprocess.run([BASH, "-euo", "pipefail", "-c", script], env=env,
                              capture_output=True, text=True)

    def prepare_script(self):
        source = (E2E / "scripts/install-axelor.sh").read_text()
        function = "prepare() {" + source.split("prepare() {", 1)[1].split("\nready()", 1)[0]
        return '''repo="$PROBE_ROOT"
runtime="$repo/build/e2e-runtime"
webapp="$runtime/open-suite-webapp"
webapp_revision=''' + WEBAPP + '''
source_revision="$PROBE_REV"
requested_port=18080
native_path() { printf '%s\\n' "$1"; }
git() { case "$*" in *archive*) printf 'archive';; *) printf '%s\\n' "$webapp_revision";; esac; }
tar() { printf 'old revision' > "$webapp/modules/axelor-open-suite/obsolete.txt"; return 9; }
''' + function + "\nprepare\n"

    def seed_script(self, interrupt=False):
        compose = (E2E / "compose.yaml").read_text()
        source = textwrap.dedent(compose.split("      - |\n", 1)[1].split("    environment:", 1)[0])
        source = source.replace("$$", "$").replace("/workspace", '"$PROBE_ROOT/work"').replace("/seed", '"$PROBE_ROOT/seed"')
        prefix = ""
        if interrupt:
            prefix = '''tar() {
  if [[ "$*" == *"$PROBE_ROOT/work"* ]]; then
    printf 'old revision' > "$PROBE_ROOT/work/obsolete.txt"
    return 9
  fi
  command tar "$@"
}
'''
        return prefix + source

    def test_interrupted_source_export_cannot_be_reused_for_another_revision(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            module = root / "build/e2e-runtime/open-suite-webapp/modules/axelor-open-suite"
            module.mkdir(parents=True)
            (module.parents[1] / ".git").mkdir()
            (module.parents[1] / "gradlew").write_text("# fixture\n")
            first = self.shell(self.prepare_script(), root, interrupt=True)
            self.assertNotEqual(first.returncode, 0)
            self.assertFalse((root / "build/e2e-runtime/source.sha").exists())
            second = self.shell(self.prepare_script(), root, revision="b" * 40)
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("Unmarked source directory", second.stderr)
            self.assertEqual((module / "obsolete.txt").read_text(), "old revision")
            self.assertFalse((root / "build/e2e-runtime/source.sha").exists())

    def test_marked_source_repeat_preserves_the_export(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            runtime = root / "build/e2e-runtime"
            module = runtime / "open-suite-webapp/modules/axelor-open-suite"
            module.mkdir(parents=True)
            (module.parents[1] / ".git").mkdir()
            (module.parents[1] / "gradlew").write_text("# fixture\n")
            (module / "source.txt").write_text("complete export")
            (runtime / "source.sha").write_text("a" * 40)
            result = self.shell(self.prepare_script(), root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((module / "source.txt").read_text(), "complete export")

    def test_interrupted_volume_seed_refuses_an_unmarked_partial_workspace(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            (root / "work").mkdir()
            (root / "seed").mkdir()
            (root / "seed/source.txt").write_text("complete source")
            first = self.shell(self.seed_script(interrupt=True), root)
            self.assertNotEqual(first.returncode, 0)
            self.assertFalse((root / "work/.e2e-source").exists())
            second = self.shell(self.seed_script(), root, revision="b" * 40)
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("Unmarked workspace", second.stderr)
            self.assertEqual((root / "work/obsolete.txt").read_text(), "old revision")
            self.assertFalse((root / "work/.e2e-source").exists())

    def test_normal_seed_and_same_revision_repeat_succeed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            (root / "work").mkdir()
            (root / "seed").mkdir()
            (root / "seed/source.txt").write_text("complete source")
            for _ in range(2):
                result = self.shell(self.seed_script(), root)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((root / "work/source.txt").read_text(), "complete source")
            self.assertEqual((root / "work/.e2e-source").read_text().strip(), "a" * 40 + ":" + WEBAPP)


if __name__ == "__main__":
    unittest.main()
