# Browser E2E development

The complete set passed an authoritative root-baseline run on 2026-12-08: [eight cases, zero failures](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/j87oyHoELoznZyg75). Independent read-back confirmed all eight saved case bodies and 20 rules, with no extra or missing objects. This is four distinct TCs and four overlapping guides. Browser cleanup restored the empty business fixture. The expanded three-run reliability streak and hosted CI remain unestablished; existing CI file selection is unchanged.

Optional testRigor browser coverage for CRM. Both journeys completed three
consecutive clean combined cloud runs against the pinned 9.1.10 environment below,
followed by a passing authoritative run and independent saved-content comparison.
The newer CI/provisioning candidate still needs hosted and final candidate
verification. Upstream adoption and service ownership remain open decisions.

There are also two additional [journey candidates](candidates/README.md):
conversion to a company prospect/contact and creation/update of a lead-linked
meeting. They and the four [guide examples](guides/README.md) passed together in
cloud run [Xw6BesTxBpD2FB92q](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/Xw6BesTxBpD2FB92q) on 2026-12-08, with browser cleanup and no
step warnings. This is four distinct TCs and four overlapping educational guides.
The corrected six-file scope has one clean combined verification, not a
three-run reliability streak. The original two-case evidence above is separate.
Candidate/guide files and their extra rules remain outside the existing CI globs.

The first case targets CRM lead persistence: create a uniquely named lead, save it,
reopen it from the lead list, edit a value, reopen again and verify the saved
value, then remove the created record. This exercises the generated form, action
bindings and persistence together. At the pinned 9.1.10 source, CRM has no Java
test sources; native tests in other modules remain valuable and complementary.

The second case pairs loss-reason validation with a successful loss/reset
transition. It provisions its own uniquely named loss reason, verifies the lead
after reopening it from Closed leads, resets it and reopens it from Opened leads,
then deletes the lead and reason. It checks the validation and state transitions;
it does not read the saved reason field after reopening. Conversion is covered
separately by TC-03.

The navigation rule explicitly selects Grid because the default Kanban view has
no New action. The record rules use the keyboard bindings supplied by the
frontend: Ctrl+Insert (New), Ctrl+S (Save), Ctrl+E (open/edit), Alt+F (return to
list), and Ctrl+Delete (Delete). They operate the actual application UI. Reopening
selects the unique grid row and invokes Ctrl+E; saved values are checked on the
record's Enterprise name field.

## Isolated source environment

Requires Docker Compose v2, Git, Bash, tar, curl and Python 3.13. On Windows use
Git Bash for the shell installer.

```bash
bash tests/E2E/scripts/install-axelor.sh install
bash tests/E2E/scripts/install-axelor.sh logs
bash tests/E2E/scripts/install-axelor.sh status
bash tests/E2E/scripts/install-axelor.sh ready
python tests/E2E/scripts/provision-crm.py
```

The installer exports committed AOS source from HEAD into a pinned official
webapp checkout and builds it with Java 21 and the webapp's Gradle wrapper.
Set `AXELOR_E2E_SOURCE_REV` to an explicit commit when the application revision
differs from the harness checkout.
Uncommitted application changes are not included. The webapp revision is
`dc50bc5a5c4006c607579bafa18c48564a951d6e`; its original AOS gitlink is release
9.1.10 (`e7cbea53bae88d2540f59a70b09bf0f326f1022e`). The build and PostgreSQL
images are pinned by digest in compose.yaml. The exported source is seeded once
into a Docker volume so compilation and Tomcat scanning use the Linux filesystem
on Windows hosts. A provenance marker prevents reuse for a different revision.
Database and attachment storage use volumes scoped to the selected Compose
project (`axelor-e2e-local` by default). Startup enables PostgreSQL's `unaccent` extension idempotently,
as required by the installation guidance. PostgreSQL has no host
port, and the app binds to loopback port 18080.

Generated credentials and build files live under ignored `build/e2e-runtime`.
Repeat installation preserves them. A different AOS revision is rejected rather
than silently replacing existing source or data. For another revision, set a
different `AXELOR_E2E_PROJECT` beginning `axelor-e2e-` and choose an unused
`AXELOR_E2E_PORT`. This creates a separate runtime directory and Docker volumes;
a separate checkout alone does not isolate volumes. Preserve these environment
values for subsequent commands. Set `AXELOR_E2E_CONTEXT_PATH` if the server reports a different
context path. The HTTP probe is infrastructure evidence only.

Use `restart` to restart the application, `stop` to stop this project's services,
and `reset` to rebuild its database and attachments. Reset requires
`AXELOR_E2E_CONFIRM_RESET` equal to the selected project name; it preserves local credentials,
source workspace and Gradle cache. Reset is destructive and should only be used on this
disposable environment after preserving any needed evidence.

The local installation, first-run provisioning, actual controls, repeat install,
restart and default-project reset have been exercised locally. A separate fresh
database initialized English CRM through the native API, repeated provisioning
without reconfiguration, and rejected a reset confirmed for the wrong project.
That probe used warm build caches. HTTP/native checks establish infrastructure
readiness; a cold hosted build and hosted browser execution have not been run.

`provision-crm.py` uses the seeded local admin account from the source CSV and the
same native action as the CRM Install button; Base is installed as a dependency.
It accepts a loopback HTTP fixture, checks for existing lead/loss-reason data via
application search, and preserves a partially configured instance for inspection.
An initialized English fixture is a no-op. Use `AXELOR_E2E_URL` for another local
port/context; optional `AXELOR_E2E_APP_USER` and `AXELOR_E2E_APP_PASSWORD` come from
the process environment, never command arguments. This helper is for disposable
fixtures. The equivalent manual Application Config → Apps management → CRM
installation was also exercised in a cloud browser.

Use an isolated instance with demo data disabled and empty lead and loss-reason
tables. The cases start sequentially and create their own synthetic data. No
testRigor credential belongs in this directory. Store application credentials in
the suite's protected App-specific Authentication fields. Provide the CLI token
through `TESTRIGOR_API_KEY` in the execution environment.

## Run the case

Use CLI `@testrigor/testrigor-cli@3.0.0` with a compatible Node runtime
(`^22.12.0` or `>=24.0.0`). Reserve exclusive access to the dedicated suite and
select the `localhost` target used by the verified tunnel profile.

```bash
: "${TESTRIGOR_SUITE_ID:?Set the dedicated suite ID}"
: "${TESTRIGOR_API_KEY:?Set the token in the environment}"
testrigor test-suite validate-syntax "$TESTRIGOR_SUITE_ID" \
  --test-cases-path 'tests/E2E/test-cases/*.yaml' \
  --rules-path 'tests/E2E/rules/*.txt'
```

Only start execution after validation succeeds. Choose a fresh report path outside
the contribution and make its parent directory before running:

```bash
: "${REPORT_PATH:?Set a unique private JUnit report path}"
testrigor test-suite run "$TESTRIGOR_SUITE_ID" \
  --localhost --url 'http://localhost:18080/axelor-erp/' \
  --min-port 44241 --max-port 44241 \
  --test-cases-path 'tests/E2E/test-cases/*.yaml' \
  --rules-path 'tests/E2E/rules/*.txt' \
  --labels axelor-crm-regression \
  --junit-report-save-path "$REPORT_PATH"
```

File-bearing runs can persist supplied inputs. Use a suite reserved for this work
and authorize that scope before execution. Keep reports and screenshots private
until reviewed. Reliability requires three consecutive clean runs at fixed inputs,
with exact case/flow outcomes, matching JUnit, no unresolved retries and verified
cleanup. The current two-case scope satisfied that gate through the cloud tunnel.
This does not establish compatibility with another application revision or a CI host.

## Opt-in CI and ownership

The manual-only [GitHub workflow](../../.github/workflows/e2e-tests.yml) is a
prototype for a reviewed branch. Axelor's existing CI is on GitLab; upstream CI
hosting and adoption need a maintainer decision. Publishing this workflow does
not by itself configure or dispatch it.

An operator needs a dedicated CI suite with protected app authentication for the
disposable seed account and zero failed-test retries. Decide who owns that suite,
rotates its token, triages failures and can disable it. Prefer a CI suite separate
from development; coordinate exclusive access across repositories and manual runs.
Repository concurrency alone cannot lock another repository or a local run.

After approving the execution and possible supplied-input persistence scope, set
repository variable `TESTRIGOR_E2E_ENABLED=true`, variable `TESTRIGOR_SUITE_ID`,
and secret `TESTRIGOR_CI_TOKEN`. The workflow maps the secret to the CLI's
`TESTRIGOR_API_KEY` only on the execution step. Missing configuration skips E2E.
Dispatch a reviewed branch; there are no PR, schedule or push triggers. GitHub
requires the workflow file on the repository's default branch before manual
dispatch is available; arrange that registration as part of approved publication.

The job builds checked-out source, initializes English CRM, validates syntax and
checks that the suite is idle before running both cases through the tunnel. It
records source/harness identities, input hashes, numeric exit status and JUnit.
CLI success also requires fresh JUnit with the intended count and identities.
Exact remote case/flow outcomes, step warnings/retries and cleanup evidence still
need review before a reliability claim. CI uses branch/commit context and omits
authoritative replacement; populating a new root suite is a separately approved,
backed-up operation.

Sanitized reports and failure container logs are retained for seven days. Review
artifact and suite visibility before activation. GitHub may supersede pending
jobs in a concurrency group; this configuration does not cancel the active run.
Disable future cloud execution by clearing `TESTRIGOR_E2E_ENABLED` and rotate or
remove the token when ownership ends. The webapp pin targets 9.1.10: adoption on
another AOS line requires a compatible webapp pin and new verification.

Offline checks:

```bash
python -m unittest discover -s tests/E2E/scripts -p 'test_*.py' -v
bash -n tests/E2E/scripts/install-axelor.sh
```
