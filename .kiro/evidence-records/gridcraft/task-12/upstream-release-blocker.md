# Real-browser route blocker: upstream GridCraft release moved past the approved pin

Date: 2026-11-06. Discovered while collecting task 12 real external-effect evidence.

## Finding

The GridCraft upstream published release **v0.16.1 on 2026-11-05** (GitHub API
`storytold/gridcraft/releases/latest`, verified 2026-11-06). The project's
approved Design pins the official v0.7.0 web archive with trusted SHA-256
`ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27`
(`tests/gridcraft/test_browser.py` ARCHIVE, trust_source "approved v0.7.0 Design").

`scripts/browser_verification/release.py` resolves only the **latest** release
(`LATEST = .../releases/latest`, `select()` line 143-144 rejects when the
published digest disagrees with the configured trusted digest). There is no
explicit-tag pinning path. Result:

```
uv.exe run --frozen python -m pytest tests/gridcraft/test_profile_browser.py -q
-> Rejected(status='rejected', finding=StageFinding(stage='release', ...,
   observed=('published and configured trusted digests disagree',)))
```

All real released-browser integration tests
(`test_profile_browser.py::test_candidate_real_save_and_reopen`,
`test_browser.py::test_released_same_origin_bridge_prerequisites`,
`test_feasibility.py` integration route) are therefore blocked at release
resolution. The v0.16.1 release does publish `gridcraft-web-0.16.1.zip` and
`SHA256SUMS.txt`, so a future pin update has independent published digests.

## Consequence for task 12

Task 12 acceptance requires real external-effect evidence: actual final
designation, exact captured/published bytes and separate-context reopen through
the released browser. That evidence cannot currently be collected because the
real route cannot start. Task 12 remains unaccepted (consistent with the
handover instruction: keep task 12 unaccepted if required proof is absent).
The October 28 `browser-export` run was prerequisite-only and does not close
this gap.

## Owner decision required

Two candidate paths (not decided here; no source was changed):

1. Update the trusted pin to the latest official release (v0.16.1) per the
   tech.md "latest official downloadable release" direction. This requires an
   independent trust/Design review: the approved v0.7.0 bridge protocol
   (`gridcraft:open`/`gridcraft:ready`/`gridcraft:save`), profile geometry,
   save/reopen behavior and chart fidelity must be re-verified against the new
   build before any acceptance evidence is collected.
2. Extend the resolver to pin an explicit release tag (v0.7.0) instead of
   "latest". This is a browser-verification SDK change requiring review, and
   deviates from the recorded "latest official release" direction while
   preserving the already-verified v0.7.0 route.

Until one is chosen and reviewed, real-browser acceptance evidence for tasks
12-16 is blocked (NO-GO for the real-browser route; synthetic/fake-page suites
remain green).
