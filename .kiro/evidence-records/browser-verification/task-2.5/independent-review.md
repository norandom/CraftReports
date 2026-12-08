# Independent review: task 2.5 (explicit release tag and approved pin)

Spec `craftreport-browser-verification`, task 2.5. Fresh-context adversarial
review of the uncommitted working tree on branch `spec/explicit-release-tag-pin`
(HEAD `2ab1de1`), 2026-12-07. Protocol: `.agents/skills/kiro-review/SKILL.md`.
Contract: `explicit-tag-pin-amendment.md`.

## Verdict

**ACCEPT-WITH-FINDINGS** (kiro-review: `APPROVED`). No Critical or Important
finding. Three Minor findings and five FYI notes.

One-sentence summary: the tagged path requests only the tag URL, never falls
back, records the specified identity, and leaves the tag-less path
byte-for-byte equivalent in behaviour; the remaining gaps are two untested
contract edges and one evidence note.

## Mechanical results rerun by the reviewer

All from the repository root via `uv.exe run --frozen`.

| Check | Result | Exit |
|---|---|---|
| `pytest tests/browser_verification/test_release.py test_contracts.py -q -m "not integration"` | 105 passed, 1 deselected | 0 |
| `pytest tests/browser_verification -q -m "not integration"` | 312 passed, 2 skipped, 24 deselected | 0 |
| `pytest tests/browser_verification/test_release.py::test_official_tagged_pin_resolves_and_acquires` (network, fresh empty cache outside the repo) | 1 passed | 0 |
| `ruff check` on the 11 task files | All checks passed | 0 |
| `ruff format --check` on the 11 task files | 11 files already formatted | 0 |
| `pyright --project pyproject.toml` on the 11 task files | 0 errors, 0 warnings | 0 |
| `scripts/check_quality.py` | violations `[]`, waived `[]`, errors `[]` | 0 |
| `scripts/check.py --fast` (all seven stages) | 2224 passed, 2 skipped, 240 subtests passed | 0 |

Budget figures (working tree, includes unaccepted 5.1 work):
browser-verification production 3,227 / 3,400 LLOC; `release.py` 236 / 300;
`config.py` 74 / 300; `contracts.py` 300 / 300 (2.5 did not touch it); largest
function in the two modules 28 LLOC (`acquire`, `unpack`), `select` 25. Delta
against the amendment's measured baseline: +16 `release.py`, +5 `config.py`.

No `type: ignore`, `noqa`, `TODO`, `FIXME`, `HACK`, `XXX`, `TBD` or secret in
the 11 files.

## Verified by running

- **Tag pattern** (`config.py:13-17`). Rejected: trailing `\n`, `\r`, `\r\n`,
  NUL, U+2028, leading/trailing whitespace, Arabic-Indic and fullwidth digits,
  leading zeros, prerelease suffixes, `v0.7.0/../latest`, `?`, `#`, `%0a`,
  `bytes`, `bytearray`, `int`, `float`, `bool`, `list`; also the trailing
  newline through `model_validate_json`. Accepted: `v0.7.0`, and a `str`
  subclass (stored as plain `str`). `RunConfig` is frozen.
- **Tag requires digest and provenance** (`config.py:68-69`): tag alone, tag
  with only one of the pair, and tag with whitespace-only provenance all fail
  validation before any client exists.
- **Tag-less path unchanged.** `git show HEAD:.../release.py` was loaded beside
  the working-tree module and both were driven through 72 tag-less scenarios
  (3 configurations x 24 transports: valid, no publisher digest, too old,
  garbage tag, rc, missing/duplicate asset, md5 digest, prerelease, draft,
  foreign html/download URL, digest disagreement, raw body, oversized body,
  other tags, empty, list, 404, 503, redirect, read timeout, connect error)
  plus a simulated deadline expiry. Request lists and serialized outcomes were
  identical in all 73 (excluding `acquired_at`). `ReleaseIdentity` field list
  and JSON schema are identical to HEAD.
- **Tagged path.** Across the same 24 transports with matching and
  non-matching trusted digests: the only API URL requested was
  `.../releases/tags/v0.7.0` (retries repeat that URL); no outcome contained
  "latest" or the injected secret text; successes carried
  `source` = tag URL, `trust_source` = configured text (stripped), `sha256` =
  configured digest, `release_url` = `.../releases/tag/v0.7.0`, with and
  without a publisher digest. Deadline expiry and oversize map to
  `tagged release lookup or metadata rejected; no fallback`. Observed reason
  set is exactly the eight contract texts (the eighth,
  `tagged release is older than 0.6.1`, via the unit test).
- **Mutation checks** (source mutated in memory only, 12 mutants): always
  requesting latest, requesting latest but recording the tag source, dropping
  the returned-tag check, old `trust_source` rule, leaking the bound reason,
  falling back to latest after a failed lookup, "latest" reason texts,
  dropping the tag-requires-trust rule, unanchored pattern start, unanchored
  pattern end, and not setting `source` were all killed by the new tests.
  One survived: see finding M1.
- **Integration and evidence.** The rerun downloaded the archive into an empty
  cache outside the repository; its SHA-256 is
  `ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27`. The
  rerun's `release.json` and `bundle.json` equal the retained ones except
  `acquired_at` and cache paths. The retained files were restored afterwards
  (hashes unchanged: `release.json` 3641f84b..., `bundle.json` 205ced73...).
  Retained identity: tagged `source`, configured `trust_source`, pinned
  digest, zero occurrences of "latest". Upstream latest queried read-only on
  2026-12-07: `v0.20.0` (2026-11-29), so the pin was resolved while latest is
  newer.

## Verified by reading

- `release.py` diff is confined to lines 33 and 125-194; `acquire`, `unpack`,
  `members`, `fetch` are untouched. URL built only as `TAGS + release_tag`
  (`release.py:126`).
- `test_release.py` (+158/-0) and `test_contracts.py` (+55/-0) are
  additions-only; pre-existing tests are unmodified.
- Six real-browser files: only `from .release_pin import PIN`, `**PIN` on all
  seven `RunConfig(...)` constructions, and the `latest-release.json` ->
  `release.json` rename (`test_startup.py:34`). No profile, baseline or
  assertion change attributable to 2.5. No live reader of
  `latest-release.json` remains in `scripts/`, `tests/`, `src/`, `packages/`
  or `docs/`.
- `tests/browser_verification/release_pin.py`: `TypedDict` unpacked into
  keyword arguments; Pyright strict clean; tag, digest and provenance text
  match the amendment exactly.
- `contracts.py` working-tree change is only the 5.1 `profile_id` literal. No
  unstaged edit exists under `.kiro/` or `docs/`; modification times separate
  the eleven 2.5 files (10:11-10:14) from all other working-tree files
  (09:54:53).
- No production consumer reads `ReleaseIdentity.source` or `trust_source`
  values; `packet_provenance.py:49` compares only the digest.
- `tests/kernel` contains no reference to `browser_verification`,
  `release_pin` or `release_tag`.

## Findings

### Minor

**M1. Strict typing of the tag is not pinned by a test.**
`tests/browser_verification/test_contracts.py:323-326` feeds only *malformed*
tags as bytes and asserts only the location. Removing `strict=True` from
`config.py:15` leaves all 105 tests green, after which `b"v0.7.0"` would be
coerced and accepted.
Repair: assert that `b"v0.7.0"` and one non-string (for example `7`) fail with
type `string_type` at `("release_tag",)`.

**M2. Tagged success without a publisher digest is untested.**
`tests/browser_verification/test_release.py:336-357` covers only the
publisher-digest-present case. Contract item 5 (`sha256` is the configured
digest; `trust_source` is the configured text in both cases) holds in the
reviewer's probe but no test would catch a regression of the absent-digest
branch (`release.py:158`, `174-176`).
Repair: parametrize that test over `digest="auto"` and `digest=None`.

**M3. Retained evidence does not itself show the "latest is newer" condition
and is rewritten by every run.**
`artifacts/browser-verification/task-2.5/` holds only `release.json` and
`bundle.json`; `test_release.py:463,472` overwrite both on each integration
run, and `artifacts/` is git-ignored. Task 2.5 validation requires the resolve
"while upstream latest is a newer version".
Repair: retain a dated read-only record of the upstream latest tag beside the
identity (the reviewer observed `v0.20.0` on 2026-12-07), or cite
`artifacts/gridcraft/task-12/upstream-release-recheck-2026-11-30.md` in the
task record.

### FYI

- **F1. Redirects.** `fetch` follows redirects for the metadata request
  (`release.py:106-108`, unchanged). A redirected tag lookup produced a second
  request to the redirect target in the probe; the result is still bound by
  the returned-tag, URL-identity and digest checks. This matches contract
  item 3 as written; noted because "fetches only" is literal about the first
  URL.
- **F2. Unbounded digit runs.** The contract pattern accepts arbitrarily long
  numeric components (a 3,005-character tag validated). Harmless: it yields a
  404 and the fixed rejection.
- **F3. Indirection in `lookup`** (`release.py:133-136`): bound errors are
  re-raised as `ValueError` so the outer handler emits the fixed tagged text.
  Correct and tested (`oversized-metadata`), but it relies on the handler
  order in `resolve_release`.
- **F4. Commit separation needs manual hunk splitting.** In `config.py` the
  2.5 lines (`release_tag` field, tag-requires-trust check) share one diff
  hunk with the 5.1 `profile_id` literal and headless check; in
  `test_packet_runtime.py` the PIN import and `**PIN` sit next to 5.1 lines.
  They are logically independent and separable with an edited partial stage.
- **F5. Reported `check.py --fast` failure not reproduced.** In this review
  the command exited 0 with all stages passing, including the `tests/kernel`
  packaging tests. Those tests do not reference browser verification, so any
  earlier failure was independent of this task.

## Not established

- The implementer's RED-phase output was not provided; the reviewer's mutation
  runs substitute for it but are not the implementer's evidence.
- A tree containing *only* the 2.5 delta (5.1 hunks removed from `config.py`
  and `test_packet_runtime.py`) was not built or tested, because the review
  was read-only. The figures above include the 5.1 edits.
- Whether the implementer's retained `bundle.json` came from a fresh download
  or from the existing project cache cannot be determined from the file; the
  reviewer's rerun did download.
- The six real-browser suites were not run with the pin, by instruction. Their
  behaviour under the pin (including `configured-release-mismatch` now being
  active in packet reduction) is inferred from reading only.
- The retained `acquired_at` (2026-12-07T09:14:50Z) and file times are
  consistent with a same-day run, but nothing binds the retained files to this
  exact working tree.
