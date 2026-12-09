# CRM execution evidence

The package targets English AOS 9.1.10 source
`e7cbea53bae88d2540f59a70b09bf0f326f1022e` through official webapp
`dc50bc5a5c4006c607579bafa18c48564a951d6e`, using CLI 3.0.0.

| Scope | Recorded result | Interpretation |
|---|---|---|
| Original TC-01/02 | Three clean combined runs on 2026-12-07: `5JjfyWeFGt7RNqLyD`, `EfYbXBiRtiPSf2CPq`, `NkK4KQJbDiwASTuNr` | Historical two-case reliability; each CLI0, JUnit2/0/0/0, matching flows and zero lead/reason residue |
| Complete four TCs and four overlapping guides | [Authoritative run j87oyHoELoznZyg75](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/j87oyHoELoznZyg75) on 2026-12-08 | Eight passes, no step warnings, browser cleanup and independent read-back of exactly eight cases and20 rules |
| Initial private hosted prototype | [Browser run vjXoxbFvWCQnWv7y4](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/vjXoxbFvWCQnWv7y4), workflow `48102097794` | Original two TCs passed on Ubuntu24.04; CLI0, JUnit2/0/0/0 and matching flows; post-run table counts were not exported by that prototype |

The historical TC-02 YAML used CRLF. Its recorded hashes remain unchanged;
reconstructing those bytes and parsing both forms with CLI3.0.0 produced the
same descriptions, steps and labels as the current LF files. This does not
relabel the old raw-file hashes as current ones.

The hosted snapshot `def6ccec6dac894043c28216010e6161377a73e8` and local candidate
`750545d00fc575beee7afc6555e77ee449d08530` shared tree
`7b3fb6b6ed6282616d6fe829eab6104cb6b9124c`. That result belongs to the initial
prototype. The strengthened workflow adds protected-environment delivery,
explicit case identities, constructed artifact output and interrupted-setup
guards. Its 21 local regression checks and protected hosted revalidation passed.

The expanded scope has one clean authoritative run, not three consecutive clean
runs. Hosted execution of two cases does not advance that eight-case streak.
Full protected-settings equality, production-size pagination, other roles/locales
and native Java test execution are not established. Source application code and
the upstream GitLab pipeline are unchanged.

## Protected workflow verification

The strengthened workflow passed on 2026-12-08 in private workflow `48113236256`, with [two passing browser cases](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/sPiKeLHnPm5dygYJG). CLI exit was 0; JUnit was 2/0/0/0. Exact configured UUIDs and the CLI/JUnit run identity matched. All five business-table counts were zero before and after. Independent remote review found no step warnings or active errors, and all eight saved cases/20 rules were unchanged.

The environment accepted its approved branch and rejected an unapproved branch and tag with explicit GitHub policy-denial annotations. Those boundary tests used a harmless marker, with no vendor credential present. Only the six constructed reports were retained; raw XML and logs were excluded.

The hosted candidate was `5404824d97e3016fcd8bb0d2787e03b2ef59e5d9`, executed as private snapshot `826841f21985956806386f0f74ef032862772caf`, sharing tree `02bf6cce8d494a942619af4fc3e78e3fb7a249e8`. The published revision `999a1fda555abd409dc06fb1ccb7f84bce8b1271` retained those executable inputs with editorial evidence updates. Subsequent syntax HTTP diagnostics change the workflow and runner: their local checks do not establish hosted verification. Public workflow `48187089957` at revision `999a1fda` stopped at syntax HTTP403 before browser execution; its response did not establish Cloudflare1010 or invalid credentials. Cases, rules and fixture are unchanged by the diagnostic addition. See [structured run witnesses](evidence/verified-runs.json) for historical identities and scope limitations. Private workflow logs are retained by the operator; they are not a publicly accessible CI check.
