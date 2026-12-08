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
guards. Its local regression checks passed; hosted revalidation is pending.

The expanded scope has one clean authoritative run, not three consecutive clean
runs. Hosted execution of two cases does not advance that eight-case streak.
Full protected-settings equality, production-size pagination, other roles/locales
and native Java test execution are not established. Source application code and
the upstream GitLab pipeline are unchanged.
