# Independent explicit release-tag amendment review

Date: 2026-11-30. Mode: independent fresh-context adversarial review, read-only.
Subject: `explicit-tag-pin-amendment.md` (unreviewed, unapproved proposal).

## Verdict

**REJECT — three Important findings; repair and re-review before the owner
approves the text.** No Critical finding. The proposal is honest about its
status: it claims no review, approval, test run or acceptance that has not
happened, changes no budget and quotes accurate figures. It is rejected because
the recorded-identity contract contradicts itself and the existing code, the
acceptance rule has no owner for this spec's own acceptance route, and the
Design/task delta is not written in a form that can be reviewed or applied.

## Scope reviewed

The proposal text only (`explicit-tag-pin-amendment.md:1-186`). It was read
against `AGENTS.md`; steering overview, testing, engineering, breadth, tech and
roadmap; this spec's `requirements.md`, `design.md`, `tasks.md`, `spec.json` and
its four existing amendments; `scripts/browser_verification/release.py`,
`config.py`, `contracts.py`, `packet_provenance.py`, `visual_profile.py`;
`tests/browser_verification/test_release.py`, `test_contracts.py` and every
caller of `resolve_release`/`RunConfig` trust fields under `scripts/`, `tests/`,
`packages/`, `src/`; `breadth.toml`, `quality.toml`; the consuming spec's
approved Design section, task 12.1 and `spec.json` record; and the two
`artifacts/gridcraft/task-12/` upstream records.

Not applied anywhere: `requirements.md`, `design.md`, `tasks.md` and `spec.json`
of this spec contain no tag text, and `release.py`/`config.py` have no tag path.

## Verified by reading or read-only command

- Upstream (`gh api`, read-only, this review): latest is `v0.20.0`, published
  2026-11-29T04:23:55Z. `v0.7.0` is published, non-draft, non-prerelease, asset
  `gridcraft-web-0.7.0.zip`, ID 640817944, 7,113,559 bytes, and **has a
  publisher digest** equal to the pin `ad10af…8d27`. All 20 stable upstream
  tags have the form `vN.N.N`; four prerelease nightly tags
  (`v0.19.1-nightly.…`) do not. Stable releases after v0.7.0 start with
  `v0.8.0` on 2026-10-18.
- Citations that are accurate: Requirement 1.1 and operating constraint
  (`requirements.md:36,59`); Design App row, traceability summary and
  `resolve_release` contract (`design.md:102,277,313-318`); `LATEST` only
  (`release.py:32,170`); error string (`release.py:144`); accepted 2.1–2.4 group
  (`tasks.md:68-123`); steering statements (`tech.md:16`, `testing.md:57`,
  `roadmap.md:24,35`); consuming Design and task 12.1
  (`craftreport-gridcraft-web-reports/design.md:13-56`, `tasks.md:107-113`).
- Budget: `uv.exe run --frozen python scripts/check_quality.py` exit 0,
  0 violations, 0 errors; browser-verification production **3,206** LLOC
  (194 under 3,400). Module figures: `release.py` 220, `config.py` 69,
  `contracts.py` **300** (at the module limit). Largest affected functions:
  `select` 22, `resolve_release` 10, `RunConfig.paired_trust` 9. The proposal's
  figures (`:153-156`) match, and it correctly labels them an uncommitted-tree
  measurement. Accepted baseline remains 3,168 (`spec.json:104`).
- Implementability of the parts that are specified: rejecting a malformed tag
  or a tag without paired trust at `RunConfig` validation happens before any
  request (`config.py:55-63`); the new rule is compatible with the existing
  both-or-neither trust check (`config.py:59-60`); the cache is keyed by digest
  (`release.py:267-268`), so a different cached release cannot be substituted;
  acquisition needs no change.
- Honesty and conventions: status line, "Authorized scope and stop",
  budgets section, historical-hash statement and review record follow the
  pattern of `profile-continuation-amendment.md`. No approval metadata was
  touched.
- Cross-spec: test obligations assigned to this spec by the consumer's task
  12.1 (wrong digest, absent tag, no fallback; `tasks.md:110`) are all present
  in the proposal's verification list (`:132-143`). No contradiction with the
  approved pin or its ownership split was found.

## Findings

### Important

**I1. The recorded-identity contract contradicts itself and the existing
code.**

- Proposed 1.1 requires recording the release tag for both selection paths
  (`:54-58`), while contract item 7 and the last verification bullet require
  the tag-less recorded identity to be exactly the current one, with existing
  tests unmodified (`:95-96,142-143`). `ReleaseIdentity` is a strict
  `extra="forbid"` value (`contracts.py:53-54`, `release.py:62-74`). A required
  new field breaks the unmodified constructions in
  `tests/browser_verification/test_release.py:65-77` and `test_packet.py:221,275`
  and makes retained `release.json`, `bundle.json` and external build manifests
  unreadable (`packet_provenance.py:35-40,59`). An optional field changes the
  serialized tag-less identity. The proposal chooses neither.
- `trust_source` is set to the `releases/latest` URL whenever a publisher
  digest is present (`release.py:155`). v0.7.0 has one, so the consumer's
  tag-selected identity would record "latest" as its trust source and drop the
  configured provenance that item 2 makes mandatory (`:77-80`). Item 5 says a
  tag-selected release is never labelled latest and that existing fields keep
  their meaning (`:90-92`); both cannot hold.
- `source` is only a class default (`release.py:64`); `select` never sets it.
- Item 4 keeps all existing checks "unchanged" (`:85-89`) and item 8 requires
  fixed reasons (`:97-99`), but the existing reasons name the wrong release:
  "latest release is not stable", "latest release is older than 0.6.1", "latest
  release requires one unique prebuilt web asset", "latest lookup or metadata
  rejected; no cached fallback" (`release.py:128,130,134,176`).

Required repair: state the exact new field (name, type, default), what the
tag-less path serializes, and how records written before the change are read.
Reword 1.1 or item 7 so they agree. Define `source` and `trust_source` for a
tag-selected release when a publisher digest is present. List the fixed reason
for each tag-path rejection and add a verification bullet that no tag-path
finding or identity contains "latest".

**I2. The acceptance rule has no owner for this spec's own acceptance and
conflicts with the declared scope.**

Both frozen visual profiles of this spec are bound to the v0.7.0 build
(`tests/fixtures/browser_verification/visual/manifest.json:4`,
`linux-headless/manifest.json:4`; enforced at `visual_profile.py:110-111`). Its
real-browser tests resolve tag-less latest with no trusted digest
(`tests/browser_verification/test_startup.py:28-29`,
`test_visual_runtime.py:97-106`, `test_packet_runtime.py:176`,
`test_interaction_runtime.py:197`, `test_roundtrip_runtime.py:133`,
`test_sensitivity_runtime.py:90`). The acceptance rule requires acceptance
tests, recipes and evidence runs to configure the tag and digest their profile
was reviewed against (`:101-106`). The same proposal changes no profile or
journey, lists none of these files, changes no other task and gives 2.5 no
relation to 5.1 (`:44-47,116-125`). Steering states that browser verification's
own acceptance has no approved pin (`tech.md:16`, `testing.md:57`). Nothing
enforces the rule either: packet provenance accepts an absent trusted digest
(`packet_provenance.py:49`).

Required repair, one of:

- Record an owner decision for this spec's own pin in this amendment, make 5.1
  (and through it 5.2, 6.1, 6.2, 7) depend on 2.5, and name the six test files
  and the owning task for their configuration change.
- State that this spec's own pin is undecided, its tag-less runtime tests are
  not acceptance evidence until it is decided, and where that decision is
  tracked. Narrow the acceptance rule to consumers with an approved pin so it
  matches steering.

Either way, say whether the rule is checked anywhere or is a review
obligation only.

**I3. The Design and task delta is not written, and its listed scope is
incomplete.**

- Task 2.5 exists only as a title, requirement list and boundary (`:116-119`).
  This spec's tasks carry detail bullets, a "Done when", a "Validation" line
  and `_Depends_` (`tasks.md:68-77,79-92`); earlier amendments that added a task
  gave its full text (`lifecycle-evidence-budget-amendment.md:193-217`). There
  is no `_Depends_` (2.1 at minimum), no completion condition and no evidence
  location.
- The Design changes are described as "to the selection contract above"
  (`:112-115`) without replacement wording. Sections that must change are
  excluded by "the other contracts … stay as approved": the Data Models rows
  for `RunConfig` and `ReleaseIdentity` (`design.md:547,549`) and the Recipe
  invocations, which have no tag or digest option (`design.md:524-528`)
  although the acceptance rule covers recipes.
- "No other task changes" (`:119`) contradicts "the planned quickstart and
  recipe remain in task 6.1 and must describe tag selection" (`:164-166`).
  Task 6.1 (`tasks.md:314-328`) says nothing about release selection, so the
  documentation obligation required by `AGENTS.md` is carried by no task text.
- Task counts are not addressed: 20 executable, 15 accepted, 5 pending are
  recorded in `spec.json:100-102,164-166` and "20 approved tasks" in
  `roadmap.md:35`; adding 2.5 makes 21/15/6.

Required repair: include the complete proposed task 2.5 text and the exact
replacement wording for each amended Design passage, including the two Data
Models rows and the Recipe section. Amend task 6.1 in the same delta or drop the
claim. State the new counts and the `spec.json` record to be added (key,
authorized pending task 2.5, relation to the existing `stop_before` 5.2), and
that `roadmap.md:35` is updated on application.

### Minor

- **M1.** Proposed 1.3 says "a configured release tag is absent" (`:62`). This
  can be read as "no tag is configured", which 1.1 allows. Reword to "no
  official release exists for the configured tag".
- **M2.** Item 1 calls `v<major>.<minor>.<patch>` "the official tag syntax"
  (`:74-76`); upstream also publishes nightly prerelease tags. Give the exact
  ASCII pattern, including leading-zero handling, since the value is placed in
  a request URL, and say that prerelease tags are deliberately not selectable.
- **M3.** "Since 2026-11-05 every real released-browser test of that consumer
  is rejected" (`:21-24`) is not supported by the cited record, which reports
  discovery on 2026-11-06. Upstream shows v0.7.0 stopped being latest on
  2026-10-18 (v0.8.0). State what was observed and when.
- **M4.** The budget section gives no estimate for the change and does not
  mention that the recorded planning forecast already exceeds the cap by 3
  (`spec.json:108-109`) or that the 3,206 figure includes unaccepted task 5.1
  work. Add an estimate and state the effect on remaining tasks. Note that a
  shared tag type cannot go into `contracts.py` (300/300).
- **M5.** "The affected configuration contract test" (`:123-124`) is unnamed;
  it is `tests/browser_verification/test_contracts.py:277-287`. The real
  integration check (`:145-147`) names no file, marker, evidence directory or
  `trust_source` text, and uses the consumer's pin although the proposal says
  it chooses no version (`:42-43`). Name these.
- **M6.** "Authorized scope and stop" (`:31-48`) lists what is not activated
  but gives no stop point. Add "stop after 2.5" and state that the existing
  task 5.1 Linux-slice authorization is unchanged.
- **M7.** The consistency section (`:170-178`) omits texts that still say
  "latest": `.kiro/steering/overview.md:52`, this spec's `brief.md:51` and
  `research.md:46`. List each as amended or as retained history.

### FYI

- No breadth-ledger entry is needed: no module or capability is added
  (`breadth.toml:263-273`). Saying so in the proposal would close the question.
- `fetch` follows redirects (`release.py:106`); the official URL identity check
  (`release.py:136-139`) still binds the result to the configured repository.
- A tag below 0.6.1 passes the syntax check and is rejected only after a
  request. That matches the verification list but could be rejected at
  configuration.
- The proposal does not say whether a tag is valid with an external deployment.

## Verified versus inferred

Verified by reading or running: every file:line citation above, the upstream
facts and the LLOC figures. Inferred, not run: that this spec's tag-less runtime
tests now fail against v0.20.0 (I2), and that a required new identity field
would break the named tests and retained records (I1). No test suite was run.

## This review does not establish

- Owner approval of the proposal or of any repaired text.
- That the change fits the 300-module or 3,400-capability limits; only current
  sizes were measured.
- Any behavior of an explicit-tag resolver; none exists.
- That the v0.7.0 archive bytes match the digest; only publisher metadata was
  read.
- Anything about the consuming spec's amendment beyond consistency with this
  proposal, or about other uncommitted changes in this spec's files.
- Real-browser, integration or fast-check results.

---

# Re-review after repair pass 1

Date: 2026-11-30. Mode: independent adversarial re-review, read-only. The
first-pass record above is unchanged.

## Verdict

**PASS-WITH-FINDINGS — Minor and FYI only.** The three Important findings are
repaired in the rewritten text (`explicit-tag-pin-amendment.md:1-312`). No new
Critical or Important defect was found. The Minor findings below are wording
and record repairs; none changes the contract.

## Scope reviewed

The rewritten proposal only. The spec's `requirements.md`, `design.md`,
`tasks.md` and `spec.json` and all source and tests still carry no tag text
(file dates 2026-11-06 or earlier; `release.py` 2026-10-14). The owner decision
that this spec's own acceptance is pinned to tag `v0.7.0` with the digest its
frozen profiles are bound to was given to this review as a fact and was not
independently verified.

## Repairs verified

- **I1 repaired.** No identity field is added (`:118-120`), so the strict
  `ReleaseIdentity` (`release.py:62-74`, `contracts.py:53-54`) and retained
  records stay readable. `source` and `trust_source` are defined for the tagged
  path (`:121-125`) and the tag-less path is stated unchanged (`:139-141`).
  Fixed tagged-path reasons are listed and none contains "latest" (`:128-138`).
  Proposed 1.1 no longer adds a recorded tag (`:73-77`). Implementable: `source`
  is an existing field with a default (`release.py:64`) and `select` already
  receives the config (`release.py:124`). `RunConfig` is not serialized by any
  module under `scripts/browser_verification`, so the new optional field
  changes no retained record.
- **I2 repaired.** The owner pin is recorded as given and not widened: tag,
  asset and digest only, described as what the profiles already require
  (`:32-39`), with a pin change requiring a separate review (`:170-171`). The
  six test files are named and assigned to 2.5 (`:151-159,213-214,248-252`);
  5.1 gains the dependency (`:232-234`). The enforcement claims match the code:
  `visual-profile-mismatch` at `visual_profile.py:110-112`, reached at browser
  readiness (`browser.py:238`); `configured-release-mismatch` at
  `packet_provenance.py:49-50`. The remainder is stated as a review obligation
  (`:164-165`).
- **I3 repaired.** Full task 2.5 text follows the conventions of
  `tasks.md:68-92` (`:205-229`). The quoted Design passages match the current
  file: App row (`design.md:102`), traceability summary (`:277`),
  `resolve_release` bullet (`:313-318`), Data Models rows (`:547,549`), Recipe
  block (`:524-528`). Task 6.1 gets a bullet (`:236-239`). Counts 21/15/6 and
  the roadmap row are stated (`:244-246`) and agree with `spec.json:164-166`
  and `roadmap.md:35`.
- **M1–M7 and FYIs repaired**, except as noted below: 1.3 wording (`:79-84`),
  exact ASCII pattern (`:96-97`), timeline (`:18-25`), estimate and forecast
  note (`:258-269`), named tests and integration check (`:222-226`), stop
  (`:55`), remaining "latest" texts (`:282-285`), ledger (`:66-67`), external
  deployments (`:146-147`).
- **Coherence with the Linux slice.** Both profiles are bound to the same
  digest, the slice's authorization and stop are restated as unchanged
  (`:55-57`), and making 5.1 wait for 2.5 does not conflict with
  `profile-continuation-amendment.md`.
- **Feasibility.** Ruff reports `select` at McCabe 7 and `resolve_release`
  below 6; `release.py` is 220 and `config.py` 69 LLOC. The estimate of 20–30
  LLOC is plausible; fit is not established.

## Remaining findings

### Minor

- **R1. The trusted digest is not carried into the approved Design.** The
  Design delta names only "approved pin v0.7.0" (`:175-177`). Steering requires
  the tag and trusted archive SHA-256 to be recorded in the spec's approved
  Design (`tech.md:16`). Repair: add the digest to the App row or the
  `resolve_release` bullet.
- **R2. Task 2.5 edits files that hold unaccepted task 5.1 work, and tests of
  other accepted tasks.** `config.py` and `test_packet_runtime.py` have
  uncommitted 5.1 changes (`git diff --stat`), while 5.1 now depends on an
  accepted 2.5. The six test files belong to accepted tasks 2.4, 3.1–3.4 and
  4.1, but only "2.1–2.4 … remain historical" is stated (`:241`). Repair: say
  how 2.5 is reviewed and committed apart from the 5.1 changes in those two
  files, and state that editing the release configuration of accepted tasks'
  tests does not reopen them or alter their evidence.
- **R3. One of the six tests labels its retained identity "latest".**
  `tests/browser_verification/test_startup.py:32` writes `latest-release.json`.
  Under the pin this names a tag-selected release "latest", against items 5–6
  and the Design wording (`:187`). Repair: have 2.5 rename that file, or state
  why the name is kept.
- **R4. The planned `spec.json` record omits authorization and stop.** It
  lists review reference, hashes and counts (`:289-293`). Existing records
  carry `authorized_pending_tasks` and `stop_before` (`spec.json:136-140`).
  Repair: add authorized task 2.5 and the stop, and note that the 5.1 record is
  unchanged.

### FYI

- The v0.8.0 date (`:18-21`) is cited to the re-check record, which does not
  contain it; it comes from this review's upstream query.
- `configured-release-mismatch` runs only in packet reduction (`packet.py:273`);
  four of the six tests rely on the profile binding alone.
- "The recipe uses this spec's approved release pin by default" (`:194-195`)
  leaves the override option to task 6.1.
- The integration marker's description is "requires installed-wheel service
  and actual clients" (`pyproject.toml:52`); the new integration test in
  `test_release.py` needs only network access.

## Verified versus inferred

Verified by reading or read-only command: every file:line above, the Ruff
complexity figures and the unchanged state of the spec files and source.
Inferred: that the change fits the function complexity and module limits. No
test suite was run and upstream was not re-queried in this pass.

## This re-review does not establish

- Owner approval of the repaired text, or that the Minor repairs were applied.
- The owner's pin decision itself; it was taken as given.
- Any implementation, test, budget-fit or acceptance result.
