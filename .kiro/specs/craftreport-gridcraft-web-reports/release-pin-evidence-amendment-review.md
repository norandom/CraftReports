# Independent release-pin and task 12 evidence amendment review

Date: 2026-11-30. Mode: independent fresh-context adversarial review, read-only.

## Verdict

**REJECT — three Important findings; repair and re-review before the owner
approves the amended text.** No Critical finding. The amendment records owner
decisions (a)–(d) honestly in substance and claims no review, approval, test run
or acceptance that has not happened. It is rejected for task well-formedness,
one unowned acceptance gate and steering wording that reaches past its scope.

## Scope reviewed

The uncommitted 2026-11-30 amendment only:

- `design.md` section "Owner-directed release pin and task 12 evidence
  ownership (2026-11-30)" (`design.md:13-78`) and Technology Stack "App" row
  (`design.md:166`).
- `tasks.md` new tasks 12.1–12.3 (`:107-129`), task 12 REST/MCP bullet, journey
  bullet and `_Depends_` (`:137-140`), task 14 bullet (`:154`), note "Task 12
  owner decisions, 2026-11-30" (`:223-241`).
- `brief.md:116-118`; steering `tech.md:16`, `roadmap.md:17,24,35`,
  `testing.md:57`.

Read against: `AGENTS.md`; steering overview/testing/engineering/breadth/tech/
roadmap; this spec's requirements, design, tasks, `spec.json` and
`export-resource-evidence-amendment.md`; the three `artifacts/gridcraft/task-12/`
records; browser-verification requirements, design and
`explicit-tag-pin-amendment.md` (context only, no verdict on it); the cited
source and tests; `breadth.toml`, `quality.toml`. Earlier uncommitted edits in
the same files (for example the 2026-11-06 reconciliation note and the
AppProviders `ResourceReader` paragraph) were not reviewed.

## Verified by reading or read-only command

- Decision (d): `spec.json` was last modified 2026-11-06 13:31; its only diff
  against HEAD (`export_resource_evidence_amendment.implementation_status`)
  predates the amendment. The browser-verification `spec.json` is also dated
  2026-11-06. The amendment did not touch approval metadata.
- Decision (a): tag `v0.7.0`, asset `gridcraft-web-0.7.0.zip` and digest
  `ad10af…8d27` agree across `design.md:27-31,166`, `tasks.md:108`,
  `tests/gridcraft/test_browser.py:37` and the re-check record. Re-queried
  upstream in this review (`gh api`, read-only): latest is `v0.20.0`
  (2026-11-29T04:23:55Z); `v0.7.0` is published, non-draft, asset 640817944,
  7,113,559 bytes, publisher digest equal to the pin.
- Resolver facts: `scripts/browser_verification/release.py:32` (`LATEST` only),
  `:143-144` (digest disagreement rejects), `:170` (no tag path);
  `config.py:42-62` has no tag field. The three named tests are the only
  `tests/gridcraft` users of the resolver (`test_browser.py:315,400-405`,
  `test_profile_browser.py:252-257`, `test_feasibility.py:376-381`).
- Ownership: `breadth.toml:267` assigns `scripts/browser_verification` and
  `tests/browser_verification` to browser verification; `breadth.toml:230`
  assigns `tests/gridcraft` to gridcraft. `design.md:40-47` and `tasks.md:109`
  explicitly withhold resolver authority. No text in this spec authorizes
  editing the resolver.
- Decision (c) citations: `operations.py:763` and `:766-770` (revert result
  reported through `_issue_proposal`, no retained fact) and
  `providers.py:341-367` (`_inspect_app_ref`) match the working tree and review
  findings 2 and 3 (`independent-review.md:68-77`). `_inspect_publication`
  (`providers.py:273-326`) and `_valid_dep` (`:328-339`) exist. Budget
  2,314/2,600 (`independent-review.md:14`), limit 2,600 (`quality.toml:129,192`).
- Decision (b): task 14 already claims 6.1 and all export requirements
  (`tasks.md:158`) and now names installed over-network `gridcraft.export`
  explicitly (`:154`); task 16 is barred from reporting it without task 14
  evidence (`design.md:60-64`). No requirement loses its final owner.
- Dependency graph as declared is acyclic: 12.0 → 12.1/12.2/12.3 → 12 → 13 →
  14. Placement before the parent follows the existing 12.0 convention.
- No new module, capability or owner path is introduced; no breadth-ledger
  registration is required by the amendment itself.

## Findings

### Important

1. **Tasks 12.2 and 12.3 declare a baseline they do not have.** Both say
   `_Depends: 12.0_` (`tasks.md:120,128`) and are prerequisites of task 12
   (`:140`). The code they repair exists only in the uncommitted, unaccepted
   task 12 working tree: HEAD `operations.py` has no `_stage_designated`, HEAD
   `providers.py` has no `_inspect_publication` or `_valid_dep` (checked with
   `git show HEAD:`). They therefore cannot be implemented, reviewed or
   committed on the 12.0 baseline; committing either would land the whole
   unaccepted task 12 change to `operations.py`/`providers.py` under a
   subtask's name. Decision (c) says "task-12 subtasks"; the amendment made them
   independent predecessors.
   *Repair:* state in both tasks (and `design.md:66-78`) that they apply to the
   current unaccepted task 12 working-tree implementation, are reviewed and
   integrated with task 12 as one unit, and grant no separate commit or
   acceptance of task 12 source; correct the `_Depends_` wording accordingly.

2. **The export descriptor is left advertising "supported" with no owner while
   the route is declared NO-GO.** `operations.py:314` returns `"supported"` for
   every operation including `gridcraft.export` unconditionally (HEAD reported
   per-operation statuses). Review finding 1 named this
   (`independent-review.md:65-67`); the amendment adopts findings 2 and 3 only.
   Task 12 still requires the transition "only after tasks11–12's actual route
   and publication checks pass" (`tasks.md:133`), Requirement 1.4 requires
   untested/unavailable without current evidence, and `design.md:45-47` now
   keeps the real-browser route NO-GO for an open-ended period while 12.2/12.3
   authorize further work in the same files. Nothing in 12.x or the task 12
   "Done when" makes the status evidence-dependent or testable, and nothing
   says what "supported" asserts after task 12 while the task 14 installed gate
   is open.
   *Repair:* add an explicit, testable condition to task 12 (or a 12.x item):
   `gridcraft.export` discovers as unavailable/untested with its reason until
   the real released-browser journey has passed, with a regression test; no
   12.x integration may land the supported status earlier. State in
   `design.md:49-64` that the post-task-12 status is scoped to the verified
   browser route and does not assert installed over-network behavior.

3. **Steering overstates the decision and leaves approved "latest" text
   unacknowledged.** `tech.md:16` states explicit-tag pinning as current fact
   and claims to supersede "`roadmap.md`, `testing.md` and spec briefs", but:
   (i) both steering files were changed in the same edit, so that clause is
   stale; (ii) it is silent that approved requirements still say "latest" —
   browser-verification `requirements.md:36,59` and `design.md:102,277,313`,
   umbrella `craftreport-reporting-facade/requirements.md:16`, kernel
   `requirements.md:15`, and browser-verification `brief.md:51`; only
   `roadmap.md:35` and `tasks.md:235-238` admit the browser-verification gap;
   (iii) the resolver cannot select a tag, and core steering read alone could be
   taken as authority to change it; (iv) `testing.md:57` ("never collected
   against an unpinned latest release") and "pinned … in the owning spec's
   approved Design" are project-wide, yet browser-verification's own approved
   Design names no version and its real tests resolve tag-less latest with no
   digest (`tests/browser_verification/test_startup.py:28-29`), while
   `explicit-tag-pin-amendment.md:42-43,95-96` declines to choose a version for
   anyone and keeps the tag-less path. Under the new steering that spec's open
   acceptance has no approved pin.
   *Repair:* in `tech.md` and `testing.md` remove the stale clause; name the
   approved texts that still say "latest" as open, not superseded; state that
   the resolver change needs the browser-verification amendment and that
   steering does not authorize it; say "consuming spec" instead of "owning
   spec"; and either scope the "never" rule to consumers with an approved pin or
   record browser-verification's own missing pin as an open gap.

### Minor

4. **Task 12.1 dependency is weaker than the Design.** `tasks.md:112` requires
   only the *approved* amendment; `design.md:45` says "approved and
   implemented". *Repair:* depend on the accepted browser-verification resolver
   task (proposed 2.5), not on approval alone.
5. **Task 12.1 negative checks have no stated home.** "Wrong digest rejects" and
   "absent or unresolvable tag rejects without fallback" (`tasks.md:110`) are
   resolver behavior owned by browser verification. *Repair:* say whether 12.1
   consumes that spec's accepted evidence or adds consumer-level tests under
   `tests/gridcraft` with recorded metadata; it must not add tests under
   `tests/browser_verification`.
6. **Task 12 still lists Requirement 6.1 unscoped** (`tasks.md:141`) although
   6.1 is worded for the *installed* capability and the bullet at `:137`
   disclaims it. *Repair:* annotate 6.1 as composed-facade coverage only, with
   installed coverage in task 14.
7. **The real-browser journey is not tied to the public operation.**
   `tasks.md:138` and `design.md:53-58` list the journey and the composed
   REST/MCP evidence separately; the existing composed test uses a fake page
   (`independent-review.md:50-54,61`). Read literally, task 12 could close with
   the two never joined. *Repair:* require the journey to be driven by
   `gridcraft.export` through the composed facade's public REST or MCP entry and
   add operation/receipt identity to the matching identities.
8. **Supersession of an approved, reviewed amendment is stated as effective.**
   `design.md:49-52` supersedes `export-resource-evidence-amendment.md:76`
   while its own status (`:15-16`) is "review pending", and the text was written
   directly into approved `design.md`/`tasks.md` rather than as a separate
   proposal as before. *Repair:* say the supersession takes effect only on
   owner approval of the reviewed text; record the amendment and review in
   `spec.json` afterwards (controller action).
9. **"Still published with the approved digest"** (`tasks.md:238-240`) omits
   that the bytes were not downloaded or hashed
   (`upstream-release-recheck-2026-11-30.md:39-40`). *Repair:* say "publisher
   metadata digest".
10. **User-facing guide still directs "latest" on upgrade**
    (`docs/gridcraft-setup.md:232`; `:8` is historical). *Repair:* record it as
    an open documentation follow-up under the documentation owner; task 15's
    quickstart must describe the tag pin.

### FYI

11. `roadmap.md:38` ("16-task plan") and `spec.json` `executable_tasks: 16` no
    longer match 20 listed items; already stale since 12.0.
12. `spec.json` carries `implementation_status: "implemented-task-12"` from
    2026-11-06 while task 12 is reopened. Outside this amendment, but
    misleading next to it.
13. The proposal's task-less "latest" path (`explicit-tag-pin-amendment.md:95`)
    and its requirement that a tag always carries a trusted digest are
    consistent with `design.md:27-34`; no contradiction found there beyond
    finding 3(iv).

## What this review does not establish

- No verdict on `craftreport-browser-verification/explicit-tag-pin-amendment.md`.
- No test, check, browser journey or quality gate was run; LLOC figures and
  test counts are quoted from records, not re-measured.
- The v0.7.0 archive was not downloaded or hashed; upstream facts are publisher
  metadata as of this review. The v0.16.1 date was not re-queried.
- The owner decisions were taken as given in the review request; this review
  did not see the owner's original instruction.
- Earlier uncommitted edits in the same files, the task 12 implementation, and
  the 2026-11-06 review's conclusions were not re-reviewed.
- Requirement mappings of 12.1–12.3 were judged plausible by reading; no
  traceability tool was run.
- This record approves nothing and changes no approval metadata.

## Re-review after repair pass 1

Date: 2026-11-30. Same reviewer context, scope and read-only constraints as the
first pass. The first-pass record above is unchanged.

### Verdict

**PASS-WITH-FINDINGS — Minor and FYI only.** The three Important findings are
repaired in substance, not merely reworded. This is a proposal-text verdict; the
owner has not approved the repaired text, and nothing is implemented or
accepted by it.

### What changed, verified from the files

- Modified after the first pass (file times 12:42–12:43): `design.md`,
  `tasks.md`, `tech.md`, `testing.md`, the 2026-11-30 re-check record.
  Unchanged: `roadmap.md`, `brief.md`, `docs/gridcraft-setup.md`, both
  `spec.json` files (still 2026-11-06), the browser-verification proposal.
  `git status` shows no new source or test changes.

### Disposition of first-pass findings

1. **Repaired.** `tasks.md:116,121,125,130` and `design.md:103-108` state that
   12.2–12.4 repair working-tree-only code, are integrated and reviewed with
   task 12 as one unit and grant no separate commit or acceptance. Task 12 now
   reads `_Depends: 11, 12.0, 12.1; includes 12.2, 12.3, 12.4_` (`:152`) with a
   matching bullet (`:150`). The graph is coherent: only 12.0 → 12.1 → 12 are
   ordering edges; 12.2–12.4 are contained parts.
2. **Repaired.** New "Export support status" block (`design.md:78-91`) and task
   12.4 (`tasks.md:133-140`) withhold the export status behind a regression
   test, forbid any 12.x integration landing it early, tie the change to the
   unit carrying the passing journey, and scope the post-task-12 meaning to the
   composed-facade route for v0.7.0. Consistent with Requirement 1.4, with the
   unchanged approved sentence at `tasks.md:144`, and with HEAD, where export
   discovers as `"unavailable"`. Citations checked: `operations.py:314`,
   `tests/gridcraft/test_app_export.py:249`,
   `test_export_admission_safety.py:73`. See new findings R1 and R2.
3. **Repaired in `tech.md:16` and `testing.md:57`.** The stale supersession
   clause is gone; the rule is scoped to a consuming spec with an approved pin;
   the approved texts still saying "latest" are listed as open; resolver
   authority is disclaimed; browser verification's missing pin is recorded.
   `roadmap.md` was not aligned — see R3.
4. **Repaired.** `tasks.md:112` depends on the implemented and accepted resolver
   task; `design.md:46-47` agrees.
5. **Repaired.** `tasks.md:110` confines 12.1 to `tests/gridcraft` configuration
   and cites the resolver task's evidence for rejection behavior.
6. **Repaired.** `tasks.md:153`, `design.md:67-68`.
7. **Repaired.** `tasks.md:149`, `design.md:56-62`: the journey is driven by
   public `gridcraft.export` through the composed facade with matching
   operation/receipt identities; the fake-page composed test closes neither.
8. **Repaired.** `design.md:15-20,51-52`: effect and supersession only on owner
   approval of the reviewed text; controller records `spec.json` afterwards.
9. **Repaired.** `tasks.md:258-262`.
10. **Recorded as open follow-up** (`tasks.md:253-258`); acceptable for this
    amendment. `docs/gridcraft-setup.md:232` itself is unchanged.

### Remaining findings

#### Minor

R1. **Task 12.4 leaves the interim status and its test scope loose.**
   (i) `tasks.md:135,137` and `design.md:84-85` allow "unavailable or
   untested". The working tree admits and executes export, so "unavailable"
   would misdescribe it; Requirement 1.1 distinguishes the two and asks for a
   reason. (ii) `tasks.md:134` names two test files, but
   `tests/gridcraft/test_app_operations.py:322` also asserts export
   `"supported"`.
   *Repair:* specify `untested` with a stated reason while invocation remains
   admitted (or require admission rejection if `unavailable` is chosen), and
   add the third assertion to the cited list.

R2. **The 12.4 end state and the task 12 end state are mutually exclusive but
   accepted "as one unit".** 12.4 is done when export discovers
   unavailable/untested (`tasks.md:137`); task 12 is done with export supported
   (`:144,148`). The text gives the sequence (`:136`, `design.md:84-88`) but not
   what happens to the regression test at the transition, nor that evidence must
   match the final source: a journey run before the status flip is evidence for
   different source than the unit being accepted. `design.md:84` ("passed and
   been independently reviewed") also sits awkwardly beside `:87-88` ("same
   reviewed unit").
   *Repair:* state that 12.4 describes the interim state; at the transition the
   test is replaced by an assertion of supported, and the public discovery and
   journey evidence retained for acceptance are collected on the final source
   identity.

R3. **`roadmap.md` now overstates relative to the scoped steering.**
   `roadmap.md:24` still says, unscoped, that GridCraft is "pinned by explicit
   release tag and trusted checksum", and `:17` "pinned official-release browser
   deployment", while `tech.md:16` limits the rule to consuming specs with an
   approved pin and records browser verification's pin as open. `tasks.md:251-253`
   says all three steering files state pinning "for consuming specs", which is
   not true of `roadmap.md`.
   *Repair:* scope `roadmap.md:24` the same way (or reduce it to a pointer to
   `tech.md`), or correct the note.

R4. **The 2026-11-30 implementation note contradicts itself in places.**
   `tasks.md:236-237` says independent review "is pending" and `:245-246` then
   reports the first review; `:239-240` says 12.1 is blocked on a *reviewed*
   amendment while `:112` requires an implemented and accepted resolver task.
   *Repair:* align both phrases with the current state.

#### FYI

R5. `upstream-release-recheck-2026-11-30.md:40-41` still says NO-GO "until the
    … amendment is approved and implemented"; the Design now says implemented
    and accepted.
R6. `design.md:15-18` and `tasks.md:245-250` describe the review state as of
    repair pass 1; the controller should update them with this re-review's
    outcome when recording hashes.
R7. First-pass FYI 11 and 12 (stale `executable_tasks: 16`, "16-task plan",
    `implemented-task-12`) are now acknowledged at `tasks.md:263-265` and remain
    unrepaired by design (decision (d)).

### What this re-review does not establish

- Everything listed under "What this review does not establish" above still
  applies. No test, check or browser journey was run in either pass.
- Task 12.4 is a plan item; the working tree still discovers export as
  `"supported"` (`operations.py:314`) and three tests still assert it.
- Owner approval of the repaired text, and any `spec.json` record, are still
  outstanding.
