# Independent review of items 12.2, 12.3, 12.4 — 2026-12-07

- VERDICT: **REJECT** (kiro-review: REJECTED) — two Important findings
- TASK: 12.2, 12.3, 12.4 of `craftreport-gridcraft-web-reports` (parts of unaccepted task 12)
- BASE: uncommitted working tree at HEAD 2ab1de1; delta isolated by modification time
  (2026-12-07 10:47–10:57) in `operations.py`, `providers.py` and five test files.
- Mode: independent fresh-context adversarial review, read-only. Only this file was created.

## Mechanical results (rerun by the reviewer)

| Check | Result |
|---|---|
| `uv.exe run --frozen python -m pytest tests/gridcraft -q -m "not integration"` | 207 passed, 4 deselected, exit 0 |
| `ruff check` on the 7 changed files | clean, exit 0 |
| `ruff format --check` on the 7 changed files | clean, exit 0 |
| `pyright` on the 7 changed files | 0 errors, 0 warnings, exit 0 |
| `uv.exe run --frozen python scripts/check_quality.py` | exit 0, 0 violations, 0 waived, 0 errors |
| gridcraft production LLOC | 2,329 / 2,600 |
| `operations.py` / `providers.py` module LLOC | 299 / 300 and 241 / 300 |
| Changed functions LLOC | `discover` 4, `_stage_designated` 20, `_reverted` 7, `_inspect_publication` 23, `_inspect_app_ref` 15, `_retained` 10 |
| TBD/TODO/FIXME/HACK/XXX in changed files | none |
| `type: ignore` / `noqa` in changed production files | none |
| Secrets | none seen |
| RED phase | not supplied; replaced by in-memory mutation runs below |

In-memory mutation (pytest plugin kept outside the repository, no project file changed),
run over the five changed test files:

| Fix reverted | Tests that fail |
|---|---|
| 12.2 (`_reverted` reports no effect) | 3: all `test_failed_designation_revert_reports_retained_effect` cases |
| 12.3 (pre-change `_inspect_app_ref`) | 4: fabricated, foreign-principal, wrong-pin tests and the changed `test_app_providers` routing test |
| 12.3 (`_retained` always true) | 3: fabricated, foreign-principal, wrong-pin tests |
| 12.4 (all operations `supported`, no reasons) | 4: direct, composed REST/MCP, admission-safety and `test_app_operations` discovery tests |

## Findings

### Important

1. **12.3 — principal binding has no effect on any observation fact that production code writes.**
   `providers.py:359` accepts `fact.subject in (settings.principal_id, ref.operation.name)`.
   `_record_success` (`operations.py:360-373`) and `_reverted` (`operations.py:790-803`) store the
   operation name as `subject`, so the second alternative is always true for a retained reference.
   Verified by running: a genuine reference recorded through `_record_success` inspects
   AVAILABLE/PASSED for a reader configured with `principal_id="intruder"` on the same
   deployment (both the receipt reference and the retained observation reference).
   `test_foreign_principal_app_reference_is_rejected`
   (`tests/gridcraft/test_publication_providers.py:421-450`) does not cover this: its cases are
   no settings, a foreign deployment, a publication owned by another subject, and a synthetic
   fact with `subject="intruder"`, a shape production never writes.
   The item's done condition ("foreign-principal ... references are rejected") and the design
   ("bind principal/deployment") are therefore met only at deployment level.
   Repair, one of:
   - Record the owning principal on the observation fact (or a bound intent) and compare it in
     `_inspect_app_ref` and `_valid_dep`. This changes the fact format in `values.py`/`codecs.py`,
     outside the item's `AppProviders evidence inspection` boundary, so it needs owner approval.
   - Or the owner records that the fact root is single-principal by configuration and that
     observation evidence is bound at deployment level only. Then remove the vacuous alternative
     or document it, rename the test, and add a test that pins the real behaviour for a reader
     with a different principal.

2. **12.2 / Requirement 5.5 — designation apply that fails after its input was dispatched is
   still reported as no effect.** `operations.py:765-768` returns
   `_issue_proposal(app, "capture")`, which discards `app.effect`.
   Verified by running (lost acknowledgement on the designation input): the driver returns
   `AppIssue(unavailable, ("mutate",), effect="unknown")`, live cell A3 is changed, the handler
   returns `EffectDisposition.NONE`, no observation fact is retained, the pointer stays
   `complete` at revision 1, and through the composed kernel the receipt is `failed` with
   `effect_none`. No revert is attempted. `gridcraft.inspect` reports `orphan_intent` with
   recovery required only because the export intent has no fact.
   This is outside the literal trigger of 12.2 ("its revert fails") but inside its boundary
   (`AppOperations designation and effect facts`) and its listed Requirement 5.5 ("mutation ...
   may have occurred before acknowledgement is lost ... retain an ambiguous/partial outcome").
   Task 12 cannot be accepted with it open.
   Repair: when `app.effect != "none"`, retain a partial/ambiguous observation fact and pointer
   and report PARTIAL/UNKNOWN, as `_reverted` does (use `p1[1]` as the last verified
   observation); add the regression case. `operations.py` is at 299/300 LLOC, so this needs
   an extraction first (see FYI 1).

### Minor

3. **Staging failure cause is dropped when the revert also fails (Requirement 5.1).**
   `_reverted` (`operations.py:816-817`) discards `done`; the receipt shows one failed stage
   named `capture` carrying the revert issue. The original `reopen`/`inspect`/`stage` failure is
   not reported, and a revert failure is labelled `capture`.
   Repair: when `done` is a proposal, return its stages followed by the revert stage.

4. **No revert is attempted when an exception or cancellation occurs between designation and
   revert** (`operations.py:769-777`, no `try/finally`). Verified by running with a raising
   reopen: the exception propagates, the designation stays live, no fact is retained, the
   pointer stays `complete`. The kernel maps this to UNKNOWN (`src/craftreport/application/execution.py:188-189`,
   read only), so it is never no-effect, but nothing records the mutated document.
   Repair: revert in a `finally` path and route a failed revert through `_reverted`.

5. **`_retained` scans every retained publication fact synchronously for each reference that is
   not retained by its observation** (`providers.py:382-391`). Cost grows with publication
   count and is paid for every fabricated reference. Corruption handling depends on sort order:
   a corrupt `publication-*.json` rejects a dependency only if it sorts before the matching
   fact (verified by running: corrupt file sorting later, dependency still PASSED). Both
   directions are fail-closed. Repair: look up by the citing operation or keep an index;
   decide and test one corruption behaviour.

6. **Changed accepted test is a legitimate tightening but lost its discriminating cases.**
   `tests/gridcraft/test_app_providers.py:293-348`: the reader has no settings, so the
   fabricated and digest-mismatch references are both rejected for that reason alone. Routing is
   still asserted (`upstream_evidence.inspected == [(up_ref,)]`), and the positive and
   digest-mismatch cases moved to `test_publication_providers.py:364-386`. No task 9 routing
   promise is masked. Related: `compose_app_providers(settings=None)` (`providers.py:425`) now
   yields a reader that rejects all app evidence. No production call site exists. Repair:
   give that test a settings-bearing reader with one genuine reference, and make `settings`
   required or document the default.

7. **12.2 test does not assert recovery advice.** It calls the handler directly. Verified by
   running through the composed REST facade: failed revert with partial effect gives receipt
   `partial` with `effect_partial` → `inspect`; lost acknowledgement gives `ambiguous` with
   `effect_unknown` → `reconcile`; no `retry` diagnostic; a retry returns the same receipt
   without another apply. Repair: add that assertion to the suite.

8. **Ordinary apply failure does not update the document pointer** (`operations.py:469-490`,
   present at HEAD). Inferred from reading: a partial/ambiguous apply leaves the pointer
   `complete`, so `gridcraft.inspect` reports `clean`. Outside the 12.2 delta; repair with
   finding 2 or record it for task 13.

### FYI

1. `operations.py` is at 299/300 LLOC. Any further task 12 change there, including repairs 2–4,
   needs code moved out first (for example the designation/revert helper into `artifacts.py`,
   258 LLOC). Aggregate headroom is 271 LLOC.
2. `src/craftreport/composition/app.py` and `src/craftreport/interfaces/http.py` are modified in
   the working tree (OpenAPI metadata, `/swagger` redirect). Modification time 09:54:53, before
   the delta and unrelated to these items, but core changes must be attributed before task 12
   integrates.
3. `tests/gridcraft/test_app_export.py:1066` has `# type: ignore[method-assign]` and
   `tests/gridcraft/test_export_admission_safety.py:3` a file-level `noqa: F811`. Not
   attributable to this delta.
4. Inferred from reading (`operations.py:543-606`, `browser.py:277-302`): `gridcraft.verify`
   checks only the pointer revision, not its outcome, and `observe` does not compare cells
   to the plan, so a verify at the retained revision can mark a partial pointer complete.
   Pre-existing; later export still inspects staged bytes against the plan.
5. `_build_composed_execution` now builds the catalog from the journal's real epoch and
   retention profile (`tests/gridcraft/test_app_export.py:795-796`). Needed for the discovery
   query readback; hides nothing.

## Verified items

- 12.2: every revert-failure path in `_stage_designated` (`operations.py:769-777`) goes through
  `_reverted` (`:779-817`): staging failed then revert failed, quality failed then revert failed,
  staging succeeded then revert failed. Effect is PARTIAL for revert effect `none`/`partial`
  and UNKNOWN for `unknown`. The fact is immutable, read back, pointed to by the current index
  at the applied revision, and exposed by `gridcraft.inspect` with recovery required. Later
  exports at either revision report no effect and publish nothing; nothing is published for the
  failed operation. (Run: suite, mutation, composed probe.)
- 12.3: fabricated identity, scope, operation, wrong/missing/extra pins, foreign deployment,
  missing settings, a dependency cited only by another subject's publication, path-like and
  over-long operation IDs, and a publication ID used as an observation ID are all rejected
  without content. Genuine receipt, retained and dependency references and the publication
  chain inspect PASSED; digest mismatch stays AVAILABLE/FAILED. `_inspect_publication`
  (`providers.py:311-320`) checks at least what the recursive form did. (Run: suite, mutation,
  probes; chain equivalence by reading.)
- 12.4: `gridcraft.export` is `untested` with a reason in `operation_reasons`; the other five
  stay `supported`; export stays admitted and in the catalog; direct, REST and MCP agree
  (`operations.py:304-325`, `tests/gridcraft/test_app_export.py:246-269`, `:937-1017`). The
  status is a literal with no mechanism to flip it. No other consumer of the discover result
  exists in package resources, docs or other tests; the result codec has an open schema.
- Boundary: the delta touches only the two production modules and five test files named above.

## Not established

- Real released-browser behaviour of any of this; all evidence is fake-page and in-process.
- Installed over-network REST/MCP invocation.
- Cancellation (as opposed to exception) between designation and revert: read only.
- Finding 8 and FYI 4: read only, not run.
- Per-function McCabe figures: the quality JSON carries no per-function complexity; only
  "0 violations" is established.
- Whether the principal gap in finding 1 is reachable in a deployed composition; no production
  code composes these providers yet.
- `scripts/check.py --fast`, the full suite and integration tests were not run, as instructed.

---

# Re-review after repair pass 1 — 2026-12-07

- VERDICT: **ACCEPT-WITH-FINDINGS** for the 12.2–12.4 delta (kiro-review: APPROVED with
  findings). All nine first-pass findings are repaired in code, not reworded.
- One **Important** finding against task 12 is confirmed and recorded here by owner decision,
  not fixed in this pass (R1, `gridcraft.verify`). It is outside this verdict and blocks task 12
  acceptance.
- BASE: working tree on `main` at 2ab1de1; repair delta 12:28–12:35 in `values.py`, `codecs.py`,
  `facts.py`, `artifacts.py`, `operations.py`, `providers.py` and three test files. Read-only;
  only this section was written.

## Mechanical results (rerun)

| Check | Result |
|---|---|
| `uv.exe run --frozen python scripts/check.py --fast` | 2,250 passed, 2 skipped, 240 subtests, exit 0 |
| `ruff check` / `ruff format --check` on the gridcraft package and 3 changed test files | clean, exit 0 / 0 |
| `pyright` on the same | 0 errors, exit 0 |
| `scripts/check_imports.py` | exit 0 (117 files) |
| `scripts/check_quality.py` | exit 0, 0 violations, 0 waived |
| gridcraft production LLOC | 2,365 / 2,600 |
| Module LLOC | `artifacts.py` 291, `operations.py` 277, `providers.py` 243, `values.py` 280, `facts.py` 206, `codecs.py` 194 (limit 300) |
| Changed functions LLOC | `export` 23, `_inspect_publication` 24, `inspect` 16, `_inspect_app_ref` 15, `_retained` 7, `_export_effect` 4 (limit 50) |
| Placeholder markers, `type: ignore`, `noqa` in gridcraft production files | none |

In-memory mutation of the repairs (plugin outside the repository), over the three changed test files:

| Repair neutralised | Failing tests |
|---|---|
| `_export_effect` reports no effect | 9 |
| `retain_effect` does not move the pointer | 7 |
| operations stop recording `principal_id` | 10 |

## First-pass findings: status

| # | Status | Evidence |
|---|---|---|
| 1 principal binding | Repaired | `_record_success`, `_handle_apply_issue`, `_export_effect` record `principal_id` (`operations.py:368`, `:483`, `:764`); compared at `providers.py:374-375` and `:350`. Run: intruder reader on the same deployment rejects the genuine receipt reference, the retained reference and the dependency. |
| 2 designation apply after dispatch | Repaired | `artifacts.py:568-569`. Run: UNKNOWN, fact retained, pointer `ambiguous`, recovery required. |
| 3 staging cause dropped | Repaired | `artifacts.py:583`; stages `reopen` then `mutate`. |
| 4 no revert on exception | Repaired, residual R3 | `artifacts.py:572-583`; revert runs for exception and `CancelledError`. |
| 5 unbounded scan | Repaired, side effect R2 | `providers.py:401-408`; bounded by configured destinations; corrupt slot rejects in either order. |
| 6 weakened accepted test | Repaired | `tests/gridcraft/test_app_providers.py:305-382` has genuine, fabricated, upstream, digest-mismatch and missing cases again. |
| 7 `settings=None` default | Repaired | `providers.py:441`; test asserts `TypeError` without settings. |
| 8 recovery advice untested | Repaired | `test_composed_designation_effect_advises_recovery_never_retry`. |
| 9 apply pointer | Repaired | `operations.py:472` via `facts.py:172-187`. No accepted test changed; full fast suite green. |

## Findings

### Important — against task 12, recorded not fixed (owner decision 5)

R1. **`gridcraft.verify` clears a retained partial/ambiguous effect without checking the document.**
`operations.py:541-606` checks only the pointer revision, and `observe`
(`browser.py:277-302`, `_build_observation`) emits PASSED findings without comparing cells to
the plan. Verified by running, for both a failed revert (pointer `partial`, revision 2) and a
lost designation acknowledgement (pointer `ambiguous`, revision 1): verify returns APPLIED with
`target_consistency` PASSED, the pointer becomes `complete`, `gridcraft.inspect` reports `clean`
with no recovery required, and the live document still differs from the pinned run (A3 and
others). A following export fails closed at `inspect` (`conflict`, cell A3) and publishes
nothing. Publication stays safe, but the recovery state of 12.2 and of the apply path is erased
by one call and a verify receipt asserts consistency that does not hold (Requirements 2.6,
5.4, 5.5). Repair: verify must compare observed cells to the pinned plan before reporting
complete, and must not mark a non-complete pointer complete without that comparison.

### Minor

R2. **A dependency of a publication no longer in its destination slot is rejected when inspected
without that publication** (`providers.py:401-408`). Verified by running: after another
publication takes the slot, the old dependency alone is UNAVAILABLE; together with its
publication it is PASSED. Successful export receipts carry both, so they are unaffected.
A failed or ambiguous publication receipt carries only dependencies, so its receipt inspection
would be rejected as `evidence_unavailable` (`src/craftreport/application/dispatch.py:103-105`,
`:141-152`, read). That would breach Requirements 5.1/5.6. It is not reachable today: a slot
holding a non-applied publication makes `gridcraft_artifact` unavailable (`providers.py:79-84`,
read), which blocks every later export to that destination. It becomes Important when task 13
adds reconcile. Repair: write a cited-by index (dependency operation → citing publication
operation) in `record_publication` and look up through it.

R3. **Revert that raises, or a second cancellation during the revert, retains nothing**
(`artifacts.py:581`). Verified by running: designation stays live, no fact, pointer `complete`;
`gridcraft.inspect` reports `orphan_intent`. The kernel reports UNKNOWN, so it is never
no-effect. Repair: catch `BaseException` around the revert, call `fail` with an
`unavailable`/`unknown` issue, re-raise.

R4. **The recorded principal is the configured `settings.principal_id`, not the invoking
principal** (`operations.py:368`, `:483`, `:764`). Nothing compares `context.principal` with
the configured one. Isolation therefore holds between compositions, not between two principals
invoking through one composition. Consistent with publication facts. Repair: reject a command
whose principal differs from the configured one, or record `context.principal.subject`.

R5. **Stored `content_digest` is never recomputed on read** (`values.py:47-53`). Verified by
running: adding `principal_id` to a stored legacy fact while keeping its digest makes it
inspect PASSED. This needs write access to the private fact root and predates this delta; it
applies to every field. Repair: recompute and compare on decode.

### FYI

- "Digest only when present" is sound for compatibility: a fact without principal has the
  pre-change digest input (read), and none/own/other principals give three distinct digests
  (run). The colon join is not injective in general (pre-existing).
- A fact without the field decodes, reads, and leaves `gridcraft.inspect` working; an explicit
  null fails closed as `FactUnavailable` on read (run and test).
- The retained `fact.subject in (principal, operation name)` clause is now harmless.
- Revert failures are now staged as `mutate` instead of `capture`; intended.
- `test_failed_ordinary_apply_points_document_at_retained_effect` does not assert the recorded
  principal on the apply effect fact.
- `artifacts.py` is at 291/300; repairs R2–R3 need room elsewhere.
- Moved code: same order of capture, evaluate, apply, stage, revert and the same lane hold;
  callbacks are passed from `operations.py`, `artifacts.py` imports only `browser` and `values`.
  Admission-safety hooks still patch `operations` names and pass.
- After a retained apply effect the next lifecycle apply returns `conflict`; before it failed
  on the fingerprint check in most cases. No accepted test expectation changed.

## Not established

- Real released-browser and installed over-network behaviour.
- Real task cancellation by the kernel (tests and probes raise `CancelledError` from a stub).
- Multi-principal use of one composition (R4).
- R2 end-to-end through the kernel; the unreachability argument is by reading.
- Per-function McCabe figures beyond "0 violations".

---

# Review of item 12.5 and R2/R3 repairs — 2026-12-07

- VERDICT: **ACCEPT-WITH-FINDINGS** (kiro-review: APPROVED with findings; Minor/FYI only).
- Scope: item 12.5 (R1), R3 and R2 repairs, in the uncommitted working tree on `main` at
  51f297f. Delta 13:18–13:21 in `browser.py`, `operations.py`, `artifacts.py`, `facts.py`,
  `providers.py`, `tests/gridcraft/test_app_export.py`, `test_publication_providers.py`.
  Read-only; only this section was written.

## Mechanical results (rerun)

| Check | Result |
|---|---|
| `uv.exe run --frozen python scripts/check.py --fast` | 2,255 passed, 2 skipped, 240 subtests, exit 0 |
| `ruff check` / `ruff format --check` (gridcraft package, `tests/gridcraft`) | clean, exit 0 / 0 |
| `pyright` (gridcraft package, two changed test files) | 0 errors, exit 0 |
| `scripts/check_imports.py` | exit 0 |
| `scripts/check_quality.py` | exit 0, 0 violations, 0 waived |
| gridcraft production LLOC | 2,396 / 2,600 |
| Module LLOC | `artifacts.py` 296, `app_values.py` 293, `operations.py` 286, `values.py` 280, `providers.py` 242, `browser.py` 241, `facts.py` 224 (limit 300) |
| `type: ignore` / `noqa` / placeholder markers in gridcraft production files | none |

In-memory mutation (plugin outside the repository) over the two changed test files:

| Change neutralised | Failing tests |
|---|---|
| `observe` never reports a mismatch | 3 |
| `_unverified` treats every pointer as complete | 2 |
| revert `except BaseException` retains nothing | 2 |
| `citing_publications` returns nothing | 3 |

## Verified

- **12.5 / R1 repaired.** `browser.py:74-84`, `:316-320`, `operations.py` `_unverified` and the
  findings check in `verify`. Run, both R1 probes (failed revert; lost designation
  acknowledgement): verify returns a `conflict` issue with a failed `verify` stage, the retained
  `partial`/`ambiguous` pointer stays current, `gridcraft.inspect` still requires recovery, a
  following export is rejected at admission, nothing is published. A matching document verifies
  complete; a restored one clears the retained effect and then exports. `10` and `10.00` both
  match a planned `10`; `10.0` does not.
- A mismatch on a `complete` pointer moves it to `failed` with a retained `gridcraft.verify`
  fact (outcome `failed`, `target_consistency` FAILED, owning principal). That fact cannot
  inspect as passed evidence: its raw observation reference is MISSING and a constructed
  reference is UNAVAILABLE (run). Apply and export are then rejected; a matching verify restores
  `complete` (run).
- Sharing `_plan_mismatch` does not change apply or reopen: same accepted forms, same issue
  and location (diff read; full fast suite green).
- **R3 repaired.** `artifacts.py:581-589`. Run: a raising revert and a second cancellation
  during the revert both retain an unknown-effect fact, pointer `ambiguous`, recovery
  required; the exception still propagates. The suite's cancellation test cancels a real task
  twice.
- **R2 repaired.** `facts.py` `record_publication`/`_citations`/`citing_publications`,
  `providers.py:394-407`. Run: a superseded publication's dependency inspected alone is
  PASSED for its own principal and rejected for another principal, another deployment, an
  unconfigured destination and a wrong pin set. A missing, corrupt or badly named entry
  rejects; with its publication the dependency still passes. Path-like and over-long
  dependency IDs raise before any path is built.
- Index entries use the same immutable write, fsync and readback as other facts. It is a
  derived index under `indexes/`, like the destination slot, not a second journal.
- R4 and R5 are unchanged (R5 probe gives the same result). No reconcile behaviour was added.
  Tracked gridcraft test diffs are unchanged since the last pass; no pre-existing assertion
  was removed. The earlier slot-lookup test was replaced by the citation-index test with the
  corruption cases kept.

## Findings

### Minor

S1. **`open_report` still records `complete` whatever the observation finds**
(`operations.py:448-464`). `observe` can now return TARGET_CONSISTENCY FAILED, and
`_record_success` stores it under a complete pointer with an APPLIED receipt. Read only.
A later verify fails it and a later apply rewrites the cells, so it is recoverable, but it is
the same claim 12.5 removes from verify (Requirement 2.6). Repair: treat a non-passed finding
after bootstrap as a failed bootstrap, or route it through `_unverified`.

S2. **The comparison is displayed text of the plan's owned cells only** (`browser.py:74-84`).
It does not observe value types (text `30` equals number `30`), and chart categories/series
are covered only through their source cells; the chart object is checked only in staged bytes.
This is the same comparison accepted for apply and reopen, so 12.5 is consistent with them,
but Requirement 2.6 is met to that extent only. Repair: record the limit in the support
descriptor or extend the observation when the real-browser route allows it.

S3. **A `failed` pointer can be cleared only by a matching verify of the same run.** Apply is
rejected while the pointer is not complete, and apply is the only operation that rewrites
owned cells. A document that is not restored stays blocked until reconcile exists. This
follows Requirement 2.7 and was a dead end before as well (fingerprint conflict); record it
for task 13.

### FYI

- A failed verify reports no effect although it moves a complete pointer to `failed`; that
  is app state, not a document effect.
- The revert's own exception propagates with the staging exception as context. The kernel
  maps either to UNKNOWN and carries no exception detail, so nothing is lost there.
- A crash between the publication fact and its index entries, and publications recorded
  before the index existed, leave the dependency rejected when inspected alone. Both fail
  closed; acceptable for an unreleased feature.
- `citing_publications` reads every entry for one dependency (two reads each); it grows with
  exports of the same observation.
- Headroom: `artifacts.py` 4, `app_values.py` 7, `operations.py` 14, `values.py` 20 LLOC;
  aggregate 204. Further task 12 work in those modules needs extraction first.

## Blockers still between this working tree and task 12 acceptance

1. Item 12.1 and the real released-browser export journey against tag-pinned v0.7.0, driven
   through the composed facade, with retained evidence. Nothing here has run in a real
   browser; export stays `untested` until then.
2. Real-browser confirmation that the 12.5 comparison does not fail a correct document
   (number and merged-cell text as the released app displays them), including after bootstrap.
3. Owner disposition of R4 (configured, not invoking, principal) and R5 (stored digest not
   recomputed), recorded but open.
4. `src/craftreport/composition/app.py` and `src/craftreport/interfaces/http.py` are modified
   in the working tree and are not part of task 12; they must be attributed or excluded.
5. S1 should be closed with task 12; S2 and S3 need an owner note.
6. Task 12 as one unit still needs its own final review on the final source identity,
   including RED evidence, which has not been supplied for any pass.

## Not established

- Real released-browser and installed over-network behaviour.
- S1 by running.
- Kernel-level receipts for a failed verify (handler level only).
- Per-function McCabe figures beyond "0 violations".
