# Upstream GridCraft release re-check — 2026-11-30

Follow-up to `upstream-release-blocker.md` (2026-11-06). Read-only GitHub API
queries; no source, configuration or test was changed and no test was run.

## Commands

```
gh api repos/storytold/gridcraft/releases/latest
gh api repos/storytold/gridcraft/releases/tags/v0.7.0
```

## Observed

| Fact | Latest release | Approved pin |
| --- | --- | --- |
| Tag | `v0.20.0` | `v0.7.0` |
| Published | 2026-11-29T04:23:55Z | 2026-10-14T15:36:59Z |
| Draft / prerelease | false / false | false / false |
| Web asset | `gridcraft-web-0.20.0.zip` | `gridcraft-web-0.7.0.zip` |
| Asset ID | 807071939 | 640817944 |
| Size (bytes) | 14,452,431 | 7,113,559 |
| Publisher digest | `sha256:0ae1cc078775c692fcdb1f034367024d56f41cd143d9e47086f1b63796f07e4e` | `sha256:ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27` |

- Upstream moved from v0.16.1 (2026-11-05) to **v0.20.0** (2026-11-29) since the
  blocker was recorded. The "latest" resolver would now reject against v0.20.0
  for the same digest-disagreement reason.
- The **v0.7.0 release is still published** at
  `https://github.com/storytold/gridcraft/releases/tag/v0.7.0`. Its web asset
  URL is
  `https://github.com/storytold/gridcraft/releases/download/v0.7.0/gridcraft-web-0.7.0.zip`.
- The publisher digest of that asset **equals the approved trusted SHA-256** in
  the gridcraft-web-reports Design
  (`ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27`).
- The v0.7.0 release also still publishes `SHA256SUMS.txt` (asset 640817394).

## Not established

- The archive bytes were not downloaded or hashed in this re-check; the digest
  above is the publisher's metadata value, not a locally computed one.
- No real-browser test was run. The real-browser route stays NO-GO until the
  browser-verification explicit-tag amendment is approved and its resolver task
  is implemented and accepted
  (`.kiro/specs/craftreport-browser-verification/explicit-tag-pin-amendment.md`).

## Consequence

The 2026-11-30 owner decision to select the bundle by explicit tag `v0.7.0` is
feasible against current upstream metadata: tag, asset name, asset URL shape and
digest are all still resolvable. Upstream publishes several releases per month,
which confirms that a "latest"-only resolver cannot hold a stable acceptance
route.
