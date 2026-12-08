# Independent task 12 review — 2026-11-06

- VERDICT: **ACCEPT-WITH-FINDINGS** (code acceptance; task completion not claimed)
- TASK: 12 — Publish only policy-permitted verified draft or final validated bytes
- BASE: current working tree (unstaged/untracked) at HEAD 2ab1de1, read-only review.
- Mode: independent fresh-context adversarial review per the kiro-review protocol.

## Mechanical results (independently rerun)

- Focused export/publication/admission suites: **66 passed** in 41.74s (exit 0).
- Historical adversarial repro `artifacts/task12approved-2026-10-25/contract-review-repro.py`:
  prints `unavailable pending` (failed foreign-principal/wrong-run/fabricated-identity
  dependency correctly rejected).
- `scripts/check_quality.py`: gridcraft 2,314/2,600 production LLOC, 0 violations.
- TBD/TODO/FIXME and secrets greps over the app package: clean.
- Import boundary: core `src/` never imports `craftreport_gridcraft`. Clean.
- Boundary: changes confined to the app package, its tests and spec/docs; no new
  journal, database, adapter or task-13 reconcile behavior; `AppResourceEffects`
  fails closed on app kinds (`providers.py:376-382`).

## Verified repairs (all seven Oct-25 rejections + dependency authentication)

1. Publication evidence trust boundary SOUND: `_inspect_publication`
   (`providers.py:273-326`) binds principal/deployment, exact ref equality,
   operation key `gridcraft.export@1`, destination allowlist, effect APPLIED,
   retained-bytes digest readback, publish stage present, all stages PASSED
   with evidence, and every dependency via `_valid_dep` (`providers.py:328-339`)
   which binds observation existence, outcome `complete`, the complete original
   pin set (`dep.resource_versions == fact.preconditions`), identity in
   {operation_id, `evidence-<operation_id>`}, subject in {fact.subject,
   dep.operation.name}, and exact `(deployment_id, target, run)` equality.
2. Final designation CORRECT: two-pass provisional/final designation
   (`operations.py:744-771`), drafts DRAFT+summary, validated requires
   `provisional.draft_eligible` + all findings passed; external
   methodology/compliance claims forced UNEVALUATED
   (`src/craftreport/policies/evaluate.py:76-79`) and block.
3. Publication destination CORRECT: exclusive-create `"xb"` (`artifacts.py:319`),
   explicit-overwrite replace with expected-digest reassertion before
   `os.replace` (`:323-327`), guard reasserted before write
   (`operations.py:682`), fsync + destination readback digest (`:384-388`),
   prepublication conflict leaves destination unchanged, postpublication
   lost-ack retains UNKNOWN/PARTIAL publication fact with INSPECT (never RETRY)
   recovery (`operations.py:782-804`, `:222`).
4. Retry semantics CORRECT (kernel-owned): duplicate admission returns the
   retained receipt without re-invoking the handler
   (`src/craftreport/application/execution.py:115-120`).
5. Captured/staged bytes CORRECT: lane-held capture with marker/run precheck,
   bounds/encryption/macro/external-link/DOCTYPE rejection, distinct-context
   verifier reopen requirement, published bytes equal staged digest.
6. Composed REST/MCP exposure CONSISTENT with kernel contracts: the
   202-then-poll pattern is the designed behavior for commands exceeding
   `Execution.response_seconds` (default 5.0s); the composed test runs the real
   registry/admission/guards/journal/results through REST and MCP with all
   seven stages, 7-pin evidence, retry identity and result parity.
7. Policy/ownership/budget CLEAN: exactly the three owner-approved app resource
   kinds local; generic kinds delegated; gridcraft 2,314/2,600.

## Findings

1. **Important — task-12 acceptance evidence still missing: real released-browser
   export journey.** All export-pipeline tests drive `VerifierFakePage`; the
   amendment (`export-resource-evidence-amendment.md:83-85`) requires real
   released-browser, final designation, independent reopen, screenshots/video
   and cleanup. Additionally blocked by the upstream v0.16.1 release change
   (see `upstream-release-blocker.md` in this directory). The task-12 checkbox
   and the unconditional `"supported"` discovery (`operations.py:314`) stand on
   fake-page + composed evidence only.
2. **Minor — failed live-document revert is reported as no-effect**
   (`operations.py:763`, `:766-770`): the live page has actually been mutated
   (designation applied) when the revert fails, but the proposal reports
   `EffectDisposition.NONE` and no observation fact retains the intermediate
   mutation. Fails closed downstream; deserves a regression test and truthful
   disposition in a later hardening pass.
3. **Minor — `_inspect_app_ref` does not bind ref identity or pin set**
   (`providers.py:341-367`): a fabricated app-scope ref with known operation_id +
   content digest inspects AVAILABLE/PASSED. Unreachable from the publication
   chain; hardening gap only.
4. FYI — `_read_versions` silently keeps stale pins on failed readback
   (`operations.py:228-235`); practical impact nil because `_inspect_publication`
   compares against the fact's own validated `observed_versions`.
5. FYI — export intent records `subject=principal_id` while other intents record
   the operation name (`operations.py:865` vs `:422`). Harmless, inconsistent.

## Missing acceptance evidence (explicit)

- Real released-browser export journey (Ctrl+s save capture, final designated
  bytes, export during newer live input, fresh-context reopen, screenshots/
  flushed video/diagnostics, owned cleanup) — blocked on the release-pin owner
  decision.
- Installed over-network REST/MCP invocation (current composed evidence is
  in-process ASGI).
- RED-phase output for the current task-12 behavioral changes (not supplied).
- Full fast suite rerun by the controller: completed 2026-11-06 — 2,188 passed,
  2 skipped, 240 subtests (controller record, `artifacts/gridcraft/task-12.0/verification.md`).

## Disposition

Task 12 remains unaccepted pending the real released-browser/installed evidence
and the upstream release-pin owner decision. Findings 2-3 are non-blocking
hardening for a later pass; finding 2 should get a regression test before
feature-level validation (task 16).
