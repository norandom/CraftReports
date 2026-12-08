# Upstream latest release at task 2.5 verification — 2026-12-07

Read-only record for independent review finding M3 (the retained `release.json`
and `bundle.json` do not themselves show that upstream "latest" differed from
the pinned tag when the tagged resolution was exercised).

- Command: `gh api repos/storytold/gridcraft/releases/latest` (2026-12-07).
- Observed latest release: tag `v0.20.0`, published 2026-11-29T04:23:55Z,
  non-draft, non-prerelease. The independent reviewer observed the same tag on
  2026-12-07.
- Pinned release resolved by the integration test
  `tests/browser_verification/test_release.py::test_official_tagged_pin_resolves_and_acquires`:
  tag `v0.7.0`, published 2026-10-14T15:36:59Z, asset `gridcraft-web-0.7.0.zip`
  (ID 640817944), SHA-256
  `ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27`.
- Earlier record: `artifacts/gridcraft/task-12/upstream-release-recheck-2026-11-30.md`.

The tagged resolution therefore ran while upstream latest was a different, newer
release. `release.json` and `bundle.json` in this directory are overwritten by
each run of that integration test and are not bound to a source revision;
`artifacts/` is git-ignored.
