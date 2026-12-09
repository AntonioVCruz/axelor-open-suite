# CRM execution evidence

[Public workflow 48298765643](https://github.com/AntonioVCruz/axelor-open-suite/actions/runs/48298765643)
passed on 2026-12-09 at `16dc3b4a132707ffb93f509f5d13afdada99df52`.
[Browser run KYWmMgyPqrxEYSvWj](https://app.testrigor.com/test-suites/jrwzLKHc8JP2oAQyW/runs/KYWmMgyPqrxEYSvWj)
passed TC-01 and TC-02 with no step warnings or active errors.

- Hosted syntax validation and JUnit retrieval succeeded; CLI3.0.0 exited0.
- JUnit: two tests, zero failures, errors or skips; exact configured case UUIDs
  and CLI/JUnit run identities matched.
- Leads, loss reasons, partners, events and opportunities were all zero before
  and after browser cleanup. Saved eight cases and20 rules were unchanged.
- The worker built English AOS9.1.10 with webapp
  `dc50bc5a5c4006c607579bafa18c48564a951d6e` on Ubuntu24.04, Node24.23.0 and
  Python3.13.18, using the pinned builder and PostgreSQL images in compose.yaml.

The earlier syntax/JUnit HTTP403 blocker did not recur after the owner reset the
credential. The original denial cause is unproven. The temporary local syntax
attestation and HTTP diagnostic preload have been removed from this package.

[The run witness](evidence/verified-runs.json) records the tested revision and
selected execution-input hashes. The workflow artifacts contain the full manifest.
The passing workflow predates the package trim: it is evidence for the recorded
revision, not a hosted pass for later changes. The two case bodies, ten rules,
installer, Compose fixture and provisioning script remain unchanged.

Three clean combined two-case runs were also recorded on 2026-12-07:
`5JjfyWeFGt7RNqLyD`, `EfYbXBiRtiPSf2CPq`, `NkK4KQJbDiwASTuNr`.
Those historical runs used CRLF in TC-02; they do not supply current raw-file
hashes. This package makes no eight-case reliability, Axelor9.2.3 compatibility,
other-role/locale, native Java test or upstream CI adoption claim.
