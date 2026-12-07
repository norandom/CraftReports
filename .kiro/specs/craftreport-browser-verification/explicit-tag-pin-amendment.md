# Explicit release-tag selection and approved release pin

Status: **owner-directed on 2026-11-30; first independent review REJECT (three
Important findings); re-review of the repaired text PASS-WITH-FINDINGS, Minor
and FYI only (`explicit-tag-pin-amendment-review.md`); the minor repairs were
applied afterwards and not re-reviewed; owner approved this text on
2026-11-30**. Its requirement, Design and task deltas were applied to
`requirements.md`, `design.md` and `tasks.md` the same day and it is recorded
as `explicit_tag_pin_amendment` in `spec.json`. Approval authorizes task 2.5 as
specified and stops after it. No source or test was changed by the approval or
its application; implementation, evidence and acceptance of task 2.5 are not
established.

## Owner decisions and trigger

The approved Requirements and Design select the prebuilt web asset from the
**latest** official GridCraft release (Requirement 1.1; Design "Release and
Deployment", `resolve_release`). `scripts/browser_verification/release.py`
resolves only `releases/latest`.

Upstream publishes several stable releases per month. v0.7.0 (2026-10-14)
stopped being the latest release on 2026-10-18 (v0.8.0, from a read-only
upstream release listing on 2026-11-30); the latest release is v0.20.0
(2026-11-29)
(`artifacts/gridcraft/task-12/upstream-release-recheck-2026-11-30.md`). The
resulting release-stage rejection `published and configured trusted digests
disagree` was recorded on 2026-11-06 for the consuming
`craftreport-gridcraft-web-reports` tests
(`artifacts/gridcraft/task-12/upstream-release-blocker.md`).

Two owner decisions of 2026-11-30 are recorded here:

1. The consuming `craftreport-gridcraft-web-reports` spec keeps its verified
   v0.7.0 route and selects the bundle by explicit release tag. That decision is
   approved and recorded in that spec; it needs the resolver capability below.
2. **This spec's own acceptance is pinned to the same build**: official tag
   `v0.7.0`, asset `gridcraft-web-0.7.0.zip`, trusted archive SHA-256
   `ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27`. Both
   frozen visual profiles are already bound to that build digest
   (`tests/fixtures/browser_verification/visual/manifest.json:4`,
   `.../linux-headless/manifest.json:4`, enforced by
   `visual_profile.py:110-111`), so this pin records what the reviewed profiles
   already require; it does not select a new build.

## Authorized scope and stop

Authorize only:

- **explicit release-tag selection in the existing Release component**: one
  optional typed configuration value, the corresponding resolution path, its
  recorded identity and its tests;
- **configuring this spec's approved pin** in its existing real-browser tests.

Reuse the existing `RunConfig`, `ReleaseIdentity`, `select`/`resolve_release`,
`acquire` and `StageFinding` ownership. Do not add a release catalogue, a
version-range resolver, a mirror, an offline metadata cache, a second trust
mechanism or a new identity field.

**Stop after task 2.5.** The existing owner authorization of the bounded Linux
headless slice of task 5.1 (`profile-continuation-amendment.md`) is unchanged
and not widened. This amendment does not:

- change visual profiles, baselines, fixture expectations, deployment, browser,
  journey, evidence or lifecycle behavior;
- activate tasks 5.2, 6.1, 6.2 or 7, or waive either mandatory profile or the
  headed `MANUAL_VERIFY_REQUIRED` gate;
- re-verify any GridCraft version, or approve a pin for any other spec;
- change any budget (see "Budgets and delivery limits").

No breadth-ledger change is needed: the Release component and its tests are
already owned by `browser-verification` in `breadth.toml`.

## Proposed requirement delta

Requirement 1 keeps its objective and identifiers. Proposed wording:

- **1.1** When an evaluator prepares an owned GridCraft deployment, the Browser
  Verification workflow shall select the prebuilt web asset from the official
  release identified by the configured release tag, or from the latest official
  release where no release tag is configured, and record its version, release
  source and asset identity.
- **1.2** unchanged.
- **1.3** If the selected release is older than 0.6.1, the archive
  identity/checksum is inconsistent, the required official prebuilt asset is
  absent, or no official release exists for the configured release tag or the
  returned release does not carry that tag, the Browser Verification workflow
  shall reject that deployment preparation with a specific reason and shall not
  select any other release.

"Confirmed Operating Constraints" changes "Use the latest official downloaded
GridCraft release, minimum 0.6.1" to "Use an official downloaded GridCraft
release, minimum 0.6.1, selected by explicit release tag where one is
configured; this spec's acceptance uses its approved pin". No requirement
identifier is added or removed. The recorded "release source" of 1.1 is the
actual metadata source, which names the tag for a tag-selected release.

## Release selection contract

1. **Configuration.** `RunConfig` gains one optional field
   `release_tag: ReleaseTag | None = None`. `ReleaseTag` is ASCII text matching
   exactly `^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$`. Upstream also
   publishes nightly prerelease tags; those are deliberately not selectable. The
   pattern is the only text placed into a request URL. Any other value fails
   configuration validation, before network access. The type lives in
   `config.py`; `contracts.py` is at its 300-LLOC module limit.
2. **One pin.** A configured tag requires `trusted_release_sha256` and
   `trust_source`; a tag without both fails configuration validation. This
   extends, and does not replace, the existing paired-trust rule. The publisher
   digest alone does not satisfy it, because a tag can be re-pointed or its
   asset replaced.
3. **Lookup.** With a tag, resolution fetches only
   `https://api.github.com/repos/storytold/gridcraft/releases/tags/<tag>`. It
   never requests, compares against or falls back to `releases/latest`, and a
   failed lookup never substitutes a cached or other release. Redirects stay
   bound by the existing official release and asset URL identity check.
4. **Checks.** The returned `tag_name` must equal the configured tag. The
   existing checks apply with the same conditions: non-draft, non-prerelease
   stable version, minimum 0.6.1, one unique `gridcraft-web-<version>.zip`
   asset, official release and asset URL identity, valid `sha256:` publisher
   digest when present, and equality of publisher and configured trusted
   digests. A tag below 0.6.1 may be rejected only after the metadata request.
5. **Recorded identity, tagged path.** `ReleaseIdentity` keeps its current
   fields; no field is added, so retained `release.json`, `bundle.json` and
   external manifests and the strict model stay readable.
   - `source` is the tag metadata URL of item 3 (today it is only a class
     default naming `releases/latest`; the tagged path sets it explicitly).
   - `release_url` is the official `.../releases/tag/<tag>` URL, as today.
   - `trust_source` is always the configured `trust_source`, also when a
     publisher digest is present. It is never the `releases/latest` URL.
   - `sha256` is the configured trusted digest, equal to the publisher digest
     when one is published.
6. **Fixed reasons, tagged path.** Rejections use the existing `release`
   `StageFinding` with these fixed texts: `tagged release is not stable`,
   `tagged release is older than 0.6.1`,
   `tagged release requires one unique prebuilt web asset`,
   `returned release does not match configured tag`,
   `official release URL identity mismatch`,
   `missing or invalid independent trusted release digest`,
   `published and configured trusted digests disagree`, and
   `tagged release lookup or metadata rejected; no fallback`. No tagged-path
   reason or identity value contains the word "latest". No external exception
   text is serialized.
7. **Tag-less path.** Without a tag, requests, checks, fixed reasons and every
   serialized identity value are exactly as today, including `source` and
   `trust_source`. Existing tag-less unit tests stay green unmodified.
8. **Acquisition.** `acquire` is unchanged. The cache is keyed by digest, so a
   cached archive of another release is never reused for a tagged selection;
   digest verification on download and on reuse, archive bounds and path safety
   apply identically.
9. **External deployments.** Selection of an explicit external target and its
   supplied build manifest is unchanged by this amendment.

## Acceptance pin rule for this spec

- This spec's acceptance evidence is collected only against its approved pin
  above. Its real-browser tests currently resolve tag-less latest with no
  trusted digest: `tests/browser_verification/test_startup.py`,
  `test_visual_runtime.py`, `test_packet_runtime.py`,
  `test_interaction_runtime.py`, `test_roundtrip_runtime.py` and
  `test_sensitivity_runtime.py`. Task 2.5 configures all six with the pinned
  tag, trusted digest and the provenance text
  `approved browser-verification explicit-tag pin 2026-11-30`, through one
  shared test helper.
- Enforcement: no new mechanism is added. The rule is mechanically backed by
  the existing frozen-profile build binding, which rejects any build other than
  the pinned digest (`visual-profile-mismatch`), and, in packet reduction only,
  by the existing `configured-release-mismatch` provenance check once the
  trusted digest is configured. Beyond that it is a review obligation: evidence for task 5.1 and
  later must show the tagged `source` in its retained release identity.
- Tag-less latest resolution remains available for explicitly scoped discovery
  of a newer release, for example the feasibility review that must precede any
  future pin change. Such findings name that scope and are not acceptance
  evidence.
- Moving this spec's pin is a separate reviewed change that re-reviews both
  visual profiles against the new build first.

## Design delta (exact wording, applied only after approval)

- Technology Stack, "App" row: `| App | Official release selected by explicit
  release tag; approved pin v0.7.0 with trusted archive SHA256
  ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27, minimum
  0.6.1; latest only for scoped discovery | Resolve then freeze archive/build
  hashes per run |`
- Requirements Traceability, first row summary: `Official tagged or latest
  archive and trust`.
- "Release and Deployment", `resolve_release` bullet: `fetch the official
  non-draft stable release metadata for the configured release tag, or the
  latest official release where no tag is configured; require minimum version,
  the configured tag where given, and a unique web asset. A configured tag
  requires an explicit trusted expected digest plus provenance and never falls
  back to latest or to a cached release. Save metadata, the actual metadata
  source, acquisition time and asset digest. Never label a cached older release
  latest after a failed lookup, and never label a tag-selected release latest.
  Missing publisher digest requires an explicit trusted expected digest plus
  provenance; trust cannot be derived from the just-downloaded bytes alone.`
- Data Models, `RunConfig` row: append `, optional release tag (requires
  trusted digest and provenance)`.
- Data Models, `ReleaseIdentity / BundleIdentity` row: change `trust source` to
  `actual metadata source (tag or latest), trust source`.
- Recipe "Planned invocation": unchanged; add one sentence after the block:
  `The recipe uses this spec's approved release pin by default.`

Component boundaries, all other contracts and the remaining traceability stay
as approved.

## Task delta (exact text, applied only after approval)

Add after task 2.4:

```
- [ ] 2.5 Resolve an explicitly tagged official release and apply the approved pin
  - Apply explicit-tag-pin-amendment.md. Add the optional validated release tag
    to RunConfig; a tag requires the trusted digest and provenance and any other
    tag text fails before network access.
  - With a tag, resolve only that tag's official metadata, require the returned
    tag to match, keep every existing release check, record the actual metadata
    source and the configured trust source, and never fall back to latest or a
    cached release. The tag-less path and its recorded identity stay unchanged.
  - Configure the six real-browser test files with the approved v0.7.0 pin
    through one shared test helper; change no profile, baseline or assertion.
    Rename the retained identity file `latest-release.json` written by
    test_startup.py to `release.json`-style naming without "latest".
  - Done when recorded official metadata proves: only the tag URL is requested;
    matching tag/asset/digests resolve with tagged source and configured trust
    source; a different returned tag, an unknown tag, a failed lookup, a digest
    disagreement, a too-old or unstable release and a missing or duplicated
    asset reject without fallback; a malformed tag or a tag without trust fails
    configuration validation; no tagged-path reason or identity contains
    "latest"; and existing tag-less tests pass unmodified.
  - Validation: failing tests first in tests/browser_verification/test_release.py
    and test_contracts.py; one integration-marked official resolve and acquire
    of v0.7.0 in test_release.py while upstream latest is a newer version, with
    its identity retained under artifacts/browser-verification/task-2.5/;
    canonical fast checks including the budget gate.
  - _Boundary: Release; real-browser test release configuration_
  - _Depends: 2.1_
  - _Requirements: 1.1, 1.2, 1.3, 6.6_
```

Task 5.1: change its `_Depends_` line to add `2.5`; its text, authorization and
stop are otherwise unchanged. Tasks 5.2, 6.1, 6.2 and 7 depend on it
transitively.

Task 6.1: add one detail bullet, `Use and explain the approved explicit release
pin (tag and trusted digest) in the recipe and quickstart, and align the
upgrade guidance in docs/gridcraft-setup.md with it.` This carries the
documentation gate for the pin; nothing is delivered for it before 6.1.

Accepted tasks 2.1–2.4 and their records remain historical and unchanged. The
six test files were delivered by accepted tasks 2.4, 3.1–3.4 and 4.1; changing
only their release configuration (and the one retained file name) under task
2.5 does not reopen those tasks or their acceptance, and no assertion of theirs
changes. No other task changes.

Separation from unaccepted work: `config.py` and `test_packet_runtime.py`
currently carry uncommitted task 5.1 changes. Task 2.5 is implemented, reviewed
and committed as its own change containing only the 2.5 delta in those files;
the 5.1 changes stay uncommitted and unaccepted, are not reviewed or landed
under 2.5, and are rebased onto the accepted 2.5 result.

Counts after approval: **21 executable tasks, 15 accepted, 6 pending**, 7 major
groups (currently 20/15/5). `.kiro/steering/roadmap.md` row 2 changes "20
approved tasks" to "21" and drops its "pending review" note.

Files changed by task 2.5: `scripts/browser_verification/config.py`,
`scripts/browser_verification/release.py`,
`tests/browser_verification/test_release.py`,
`tests/browser_verification/test_contracts.py`, and the six real-browser test
files named above with their shared helper. Consumer test configuration under
`tests/gridcraft/` is owned by `craftreport-gridcraft-web-reports` task 12.1,
which cites this task's accepted resolver evidence, and is not changed here.

## Budgets and delivery limits

Measured on the current working tree on 2026-11-30 by
`scripts/check_quality.py`: browser-verification production source is
**3,206/3,400 LLOC** (194 remaining), 0 violations; `release.py` 220,
`config.py` 69, `contracts.py` 300 of 300 per module. The 3,206 includes
unaccepted task 5.1 work; the accepted baseline recorded in `spec.json` is
3,168. The recorded planning forecast is already 3 LLOC above the approved cap,
before this change.

Estimate, not an allocation: about 20–30 production LLOC, in `release.py` and
`config.py` only, leaving both far inside the module limit. Test changes do not
count toward the production aggregate. This estimate adds to the existing
forecast pressure on task 5.1 and later.

The browser-only 3,400 aggregate, local **50 function / 300 module / McCabe 10**
limits, every other capability limit, ownership and mandatory engineering checks
remain unchanged. No waiver, relocation, numeric increase or weakened assertion
is authorized. If measured work cannot fit, retain the blocker and obtain a
separately reviewed correction.

## Consistency with other records

- Steering `tech.md`, `testing.md` and `roadmap.md` scope explicit-tag pinning
  to specs with an approved pin and record this spec's pin as open. After
  approval of this amendment they must say this spec is pinned to v0.7.0.
- Texts that still say "latest" and are not changed by this amendment:
  `.kiro/steering/overview.md`, this spec's `brief.md` and `research.md`
  (historical discovery records), the reporting-facade and operation-kernel
  requirements, and `docs/gridcraft-setup.md` (aligned in task 6.1).
- `craftreport-gridcraft-web-reports` depends on task 2.5 being implemented and
  accepted through its task 12.1. That spec does not authorize editing the
  resolver.
- Original review hashes and task counts in `spec.json` remain historical.
  After approval, add a separate `explicit_tag_pin_amendment` record with the
  review reference, new UTF-8/LF normalized snapshot hashes of the amended
  files, the 21/15/6 counts, `authorized_tasks: ["2.5"]` and
  `stop_after: "2.5"`, leaving the existing task 5.1 authorization record
  unchanged; do not relabel old hashes as reviews of the
  amended files.

## Not established

- Whether this spec's six tag-less real-browser tests currently fail against
  v0.20.0 was not run; it is expected from the profile build binding.
- The v0.7.0 archive bytes were not downloaded or hashed for this proposal; the
  digest equality rests on publisher metadata and the existing profile binding.
- Budget fit of the eventual change is an estimate.

## Review record

- Owner decisions: explicit `v0.7.0` tag pin for the consuming GridCraft
  reports spec, and the same pin for this spec's own acceptance, both on
  2026-11-30. Owner approval of this amendment's text: **GIVEN on
  2026-11-30**.
- Independent proposal review, first pass: **REJECT**, three Important findings
  (`explicit-tag-pin-amendment-review.md`). Re-review after repair pass 1:
  **PASS-WITH-FINDINGS**, Minor and FYI only; the minor repairs (digest in the
  Design row, separation from 5.1 work, retained file name, `spec.json` record
  fields) were applied afterwards and not re-reviewed.
- Implementation, tests and acceptance: **NOT ESTABLISHED** by this document.
