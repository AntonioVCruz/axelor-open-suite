# Optional CRM browser tests

Four testRigor journeys check Axelor CRM through its generated forms and saved
records. Four overlapping [guide examples](guides/README.md) demonstrate the same
workflows for article readers. The manual CI workflow selects only TC-01 and
TC-02. TC-03/04 remain opt-in examples pending an expanded reliability streak.

| Journey | Saved behavior checked | Selection |
|---|---|---|
| TC-01 | Create a lead, reopen its enterprise value, update and reopen again | CI regression |
| TC-02 | Reject loss without a reason, then lose, reopen, reset and reopen a lead | CI regression |
| [TC-03](candidates/README.md) | Convert a lead into a company/contact and verify the resulting relationships | Additional example |
| [TC-04](candidates/README.md) | Create a lead meeting, update its subject and verify its association and schedule | Additional example |

See [execution evidence and limits](EVIDENCE.md). The original two cases have
separate historical three-run evidence. The complete eight-file scope has passed
one authoritative run; an expanded three-run streak remains pending. The strengthened
workflow passed a protected private hosted run of the two original TCs; its
evidence is separate from the earlier prototype.

## Build an isolated fixture

Use Docker Compose v2, Git, Bash and Python 3.13. Windows users should use Git
Bash for the shell installer. The fixture targets AOS 9.1.10 source
`e7cbea53bae88d2540f59a70b09bf0f326f1022e` and official webapp
`dc50bc5a5c4006c607579bafa18c48564a951d6e`. The webapp selects Java 21, Axelor
plugin 8.2.5 and Gradle 8.14.3. Builder and PostgreSQL digests are pinned in
[compose.yaml](compose.yaml). Another AOS line needs a compatible webapp and new
verification.

```bash
bash tests/E2E/scripts/install-axelor.sh install
bash tests/E2E/scripts/install-axelor.sh logs
bash tests/E2E/scripts/install-axelor.sh ready
python tests/E2E/scripts/provision-crm.py
```

Wait for readiness before provisioning. Provisioning uses the seed account on a
disposable loopback fixture, installs English Base/CRM without demo data and
refuses partial configuration or pre-existing lead/loss-reason data. Configure
the same application authentication securely in the dedicated testRigor suite.

The installer exports committed application source, not uncommitted changes.
Generated source, credentials and configuration stay under ignored
`build/e2e-runtime`. The app binds to `127.0.0.1:18080`; PostgreSQL has no host
port. A repeat install with the same revision preserves data and credentials.

For another revision or an interrupted unmarked export, preserve the old runtime
and choose a new `AXELOR_E2E_PROJECT` beginning `axelor-e2e-`, with an unused
`AXELOR_E2E_PORT`. This isolates source, database, attachments and workspace
volumes. A separate checkout alone does not isolate Docker volumes. Populated
unmarked exports and volumes are refused so retries cannot mix source revisions.
Do not delete markers to bypass these checks.

## Validate and run the two regression cases

Use Node compatible with CLI 3.0.0 (`^22.12.0` or `>=24.0.0`) and install
`@testrigor/testrigor-cli@3.0.0`. Supply `TESTRIGOR_API_KEY` securely through the
environment. Reserve exclusive suite access and use a fresh private report path.

```bash
: "${TESTRIGOR_SUITE_ID:?Set the dedicated suite ID}"
: "${TESTRIGOR_API_KEY:?Supply the token securely}"
testrigor test-suite validate-syntax "$TESTRIGOR_SUITE_ID" \
  --test-cases-path 'tests/E2E/test-cases/*.yaml' \
  --rules-path 'tests/E2E/rules/*.txt' --explicit-mutations
```

Validation checks syntax without starting browsers. Its `--explicit-mutations`
resolves only the supplied rules. An execution is a separately authorized cloud
operation; file-bearing runs may persist supplied content. Back up affected
content and use a suite dedicated to this project.

```bash
: "${REPORT_PATH:?Choose a fresh private JUnit path}"
testrigor test-suite run "$TESTRIGOR_SUITE_ID" \
  --localhost --url 'http://localhost:18080/axelor-erp/' \
  --min-port 44241 --max-port 44241 \
  --test-cases-path 'tests/E2E/test-cases/*.yaml' \
  --rules-path 'tests/E2E/rules/*.txt' --labels axelor-crm-regression \
  --junit-report-save-path "$REPORT_PATH"
```

This run omits authoritative replacement. Full root synchronization requires the
complete intended case/rule set, an appropriate backup and explicit replacement
approval. The additional cases and guides are outside the regression globs.

## Configure protected manual CI

The manual dispatch defaults to hosted syntax validation. While that endpoint is
under investigation, an owner can explicitly select `local-attestation` to use
[recorded local validation](evidence/local-syntax-validation.json) for the exact
two regression cases and ten rules. The runner checks every input hash, the suite
and case identities, CLI version, successful result, and UTC expiry (at most
48 hours after validation). Changed, missing, extra or expired inputs stop the
job before execution. There is no automatic fallback after a hosted denial.

This is operator-attested evidence from a prior authorized local API check, not
a provider-signed certificate or a hosted credential check. A reviewed update
must follow a new successful local validation to renew it. The workflow records
the selected source and evidence hash in its manifest. The normal authenticated
idle check, execution request, JUnit/case identity checks and cleanup remain in
place; execution endpoints may still reject the hosted credential. Return to
`hosted` once support resolves the access problem.

To renew from a trusted checkout, install CLI3.0.0 and set `TESTRIGOR_API_KEY`,
`TESTRIGOR_SUITE_ID`, and `TESTRIGOR_CASE_IDS` to the authorized local credential,
suite and exact two-case UUID map. Run:

```bash
python tests/E2E/scripts/validate-local-syntax.py
```

This validates without starting browsers. It uses the runner's deterministic
UUID-resolved case rendering and records both source and resolved-file hashes.
Review and commit the renewed receipt before selecting `local-attestation`.
Only a successful validation renews it; a failure preserves the existing receipt.
For Windows npm shims, pass `--cli-entry` with the installed package's
`bin/run.js` path. Optional `--evidence` writes a credential-free invocation witness
to a private path for review; it is not needed by the hosted workflow.

Syntax validation records sanitized HTTP403 metadata and Ray-header presence,
omitting the response-controlled Ray value.
A textual mention of1010 is recorded only as an unconfirmed hint; it establishes
neither Cloudflare attribution nor a credential defect. Every denial stops without
resending or changing client identity. Provider investigation or a separately
authorized diagnostic may follow. The existing credential is preserved.

Body inspection stops at64KiB or one second. Response bodies, tokens and cookies
are not logged. Metadata uses a dedicated file channel; vendor stdout/stderr is
discarded for syntax validation, including semantic-validation details. Only
allowlisted metadata and the process exit code reach console and syntax logs.
Execution requests are never intercepted or retried by this diagnostic.

The offline diagnostic guards run with
`node --test tests/E2E/scripts/test_rest_diagnostics.cjs` in addition to the Python
CI/provisioning guards.

The [GitHub workflow](../../.github/workflows/e2e-tests.yml) is a fork prototype.
Axelor's existing GitLab pipeline is unchanged. Upstream hosting, target branch,
CLA status and external-service ownership need separate agreement.

1. Reserve a CI suite with protected app authentication and zero failed-test
   retries. Import the reviewed two cases and record their UUIDs. Assign an owner
   for token rotation, failure triage and removal. Verify who else can run the
   suite; repository concurrency cannot lock another repository or a local client.
2. Create GitHub environment **testrigor-e2e**. Configure deployment branch
   policies to permit only the reviewed branch names, with branch rules rather
   than broad tag/wildcard access. Protect those refs and their write access.
   Verify rejection of unapproved branches and tags with a harmless marker first.
3. Store **TESTRIGOR_CI_TOKEN** only as an environment secret, never a repository
   secret. Set environment variable **TESTRIGOR_CASE_IDS** to a JSON object
   mapping the exact case filenames without extensions to their saved UUIDs.
   Both names and UUIDs must be verified against the chosen suite. For example:

```json
{
  "TC-01 lead edits persist after reopening": "00000000-0000-4000-8000-000000000001",
  "TC-02 loss requires a reason and reset reopens the lead": "00000000-0000-4000-8000-000000000002"
}
```

4. Set repository variables **TESTRIGOR_SUITE_ID** and
   **TESTRIGOR_E2E_ENABLED=true** only after review and activation approval.
   Register the workflow on the fork's default branch and manually dispatch an
   approved ref. There are no PR, push or scheduled triggers. The configuration
   job receives no token. Missing environment credentials or case mapping skip
   the expensive E2E steps.

The worker builds the checked-out source, initializes English CRM and runs the
two exact case UUIDs through the tunnel. It checks the CLI run ID, suite, target,
case identities and outcomes against fresh JUnit, and reconciles fixture counts.
Per-step warnings/retries still require remote execution review before claiming
reliability. The status check is not an atomic cross-client lock.

Only six constructed JSON/XML reports are uploaded for seven days: provenance,
exit status, normalized JUnit, run summary, case summary and fixture counts.
Raw vendor XML, error messages and free-form logs are excluded. Job logs and
vendor execution pages have their own visibility controls; use synthetic data
and review access before enabling any public workflow. Disable the repository
opt-in and remove the environment secret when retiring CI.

Offline checks:

```bash
python -m unittest discover -s tests/E2E/scripts -p 'test_*.py' -v
bash -n tests/E2E/scripts/install-axelor.sh
```
