# Second browser-verification budget calibration

Status: **owner-directed draft on 2026-12-07; first independent review REJECT
(four Important findings), re-review PASS-WITH-FINDINGS (Minor and FYI only;
`second-budget-calibration-proposal-review.md`); the minor repairs were applied
afterwards and not re-reviewed; owner approved this text on 2026-12-07**. Approved; task 4.6, its dependencies, the task 5.1 re-forecast bullet and the
`spec.json` record were applied on 2026-12-07. Until task 4.6 is accepted nothing
else is applied: `quality.toml`,
`scripts/quality_policy.py`, tests, `design.md`, steering, `tasks.md` and
`spec.json` are unchanged, and the enforced limit stays **3,400**. The new limit
takes effect only after owner approval of the reviewed text, recorded in this
file, and after gate task 4.6 below is implemented, independently verified and
committed.

## Decision requested

Raise only the `browser-verification` aggregate source limit from **3,400 to
3,900 LLOC**, through the bounded Development-gates task 4.6 below, and require
a re-forecast after task 5.1's Linux acceptance. Retain **50 function LLOC,
300 module LLOC and McCabe 10**, the global **1,500** default and every other
capability calibration (`adapters` 1,800, `snapshot-storage` 2,000, `gridcraft`
2,600). No waiver is proposed. No acceptance criterion changes.

## Why now

The owner-approved amendments of 2026-12-07 require a separately reviewed
budget correction once approved work cannot fit
(`deployment-lifetime-chart-bound-amendment.md` and
`video-decode-transfer-amendment.md`, "Budgets and delivery limits"), and the
measured total is reported to the owner after task 4.3. That report was made on
2026-12-07; the owner directed drafting this correction before tasks 4.4 and 4.5
start (recorded in the review record below). Accordingly, gate task 4.6 comes
first: tasks 4.4, 4.5 and 5.1 depend on it.

## Measured state (2026-12-07, `scripts/check_quality.py`)

| Tree | Browser-verification production LLOC |
| --- | --- |
| Committed `main` (`650ab00`) | 3,189 |
| + uncommitted, unaccepted task 5.1 edits | 3,227 |
| + task 4.3 implementation (reviewed, review repairs in progress, not committed) | 3,316 |

A later live measurement during the 4.3 review repairs showed 3,320 (repairs in
progress); the committed 4.3 result will be measured again by task 4.6.
Headroom under the enforced cap: about 80 LLOC. Module pressure (limit 300,
unchanged): `contracts.py` 300, `deployment.py` 295–298 (its `start` function
50/50), `journey.py` 287, `interactions.py` 285, `browser.py` 277, `release.py`
236. Development-gates, which task 4.6 changes, is at 1,217/1,500.

## Forecast of remaining approved work

Estimates, not allocations or separate caps. Observed estimate errors in this
spec: task 4.2 measured 370 against 280 (+32 %); task 4.3 measured 89 against a
top estimate of 70 (+27 %). The earlier forecast was already 3 above its cap
before the work started. The high column therefore applies **+32 %** to the top
of every estimate, uniformly.

| Item | Basis | Low | High (+32 %) |
| --- | --- | --- | --- |
| Task 4.3 review repairs | code moved, small net change | 0 | 10 |
| Task 4.4 chart bound | amendment estimate 20–35 | 20 | 46 |
| Task 4.5 video decode helper | amendment estimate 40–70 | 40 | 92 |
| Task 5.1 remaining: Linux profile acceptance, integration repairs, visible Windows profile integration (its run stays MANUAL_VERIFY_REQUIRED) | historical allocation 100, about 38 already in the tree | 40 | 92 |
| Task 5.2 failure paths | mostly tests; production handling not yet sized against existing code | 30 | 79 |
| Task 6.1 CLI recipe `scripts/examples/verify_gridcraft_browser.py` | historical allocation 75, top 90 | 60 | 119 |
| Task 6.2 canonical browser mode, browser-verification share | mostly Development-gates | 0 | 26 |
| Task 7 validation repairs | no allocation so far | 0 | 40 |
| **Subtotal** | | **190** | **504** |
| Forecast total (3,316 + subtotal) | | **3,506** | **3,820** |

Proposed cap 3,900: the high forecast plus an 80 LLOC reserve. The earlier
calibration kept 150; the reserve here is smaller because the high column
already carries a uniform +32 %. This is a judgment within the forecast, not
proof that the work fits.

**Re-forecast rule.** After task 5.1's Linux headless acceptance is measured,
the remaining forecast is recomputed with the same method and reported to the
owner. If it then exceeds 3,900, work stops and a further reviewed correction
is required before any change that would exceed the cap. If it is far below,
the owner may lower the cap through the same gate procedure.

## What stays unchanged

- Local limits 50 / 300 / McCabe 10. Splitting code between modules of this
  capability is allowed only along a responsibility seam
  (`.kiro/steering/engineering.md`, "Extraction follows a responsibility seam"),
  never to evade a cap, and does not change the aggregate; relocation into
  another capability is not allowed. The amendments' "no relocation" refers to
  relocation into another capability.
- Test code stays reported separately and is not counted in the aggregate.
- The 3,400 limit stays enforced until task 4.6 is accepted and committed.

## Gate task (exact text, applied only after approval)

Add to group 4, after 4.5:

```
- [ ] 4.6 Implement the approved browser-only 3,900-LLOC calibration gate
  - Own only the Development-gates budget integration in
    scripts/quality_policy.py, scripts/check_quality.py, quality.toml, the
    spec.json gate fields and focused tests/engineering regressions, including
    tests/engineering/test_storage_budget.py, test_gridcraft_budget.py and
    test_adapter_budget.py, whose browser rows and copied browser approval
    reference move to 3,900 and this proposal while their own capability values
    stay. Amend the existing exact 3,400
    browser override to exact 3,900 with explicit owner decision, rationale and
    the approval reference second-budget-calibration-proposal.md, in both the
    quality.toml entry and the quality_policy.py mapping; retain the parser's
    approval and narrow-scope validation.
  - In quality.toml [scope_approval.browser-verification] set limits to
    "approved 50 function / 300 module / 3900 browser capability LLOC and
    McCabe 10", budget_amendment_reference to the proposal,
    budget_amendment_approved_at to its approval date, budget_gate_state to
    "implemented-task-4.6; exact-browser-3900-enforced; task-review-accepted",
    move the lifecycle amendment to previous_budget_amendment_reference with
    previous_budget_gate_state
    "implemented-task-4.0; exact-browser-3400-enforced; task-review-accepted",
    and record the earlier 2,800 calibration (budget-amendment.md, task 2.3) in
    a history comment beside it, since only one previous key exists.
  - Reject unapproved, unknown, duplicate, wildcard or malformed overrides,
    unsupported rules and missing approval metadata, including the old value
    3,400 and either older approval reference used as the current reference.
    Do not accept limits from environment, command-line or browser run
    configuration. Preserve whole-scope ownership accounting and separate test
    reporting.
  - Prove browser 3,899 and 3,900 pass and 3,901 fails; another capability
    passes 1,500 and fails 1,501; the gridcraft, adapters and snapshot-storage
    calibrations are unchanged. Retain 50/300/10 boundary enforcement and the
    existing malformed/approval checks. Use the bounded RED/GREEN/removal
    sensitivity procedure for the changed gate behavior.
  - Run focused engineering tests and canonical fast checks, obtain an
    independent task review, then use the installed hook and the selective task
    commit workflow: commit only the 4.6 files, keeping the uncommitted task 4.3
    and 5.1 edits out of the commit. Remain within the Development-gates
    capability's unchanged 1,500 cap. Update the spec.json record written at
    approval: gate_implemented true and the measured browser total at commit.
  - Done only when the approved exact browser override is implemented,
    independently verified and committed. Until then the implemented 3,400
    limit governs.
  - Requires explicit owner approval recorded in
    second-budget-calibration-proposal.md.
  - Design references: Proposed Ownership and Budgets (budget paragraphs),
    File Structure Plan, Allowed Dependencies.
  - _Boundary: Development-gates budget enforcement integration_
  - _Depends: 4.0; owner approval of second-budget-calibration-proposal.md_
  - _Requirements: 2.6, 6.6, 8.1_
```

Dependencies after approval: tasks 4.4 and 4.5 gain `4.6` in their `_Depends_`;
task 5.1's `_Depends_` becomes `2.5, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6`. Task 4.3
does not depend on 4.6 (it fits under 3,400). Task 4.6 is placed after 4.5 in
the file for numbering only; it is their prerequisite.

Task 5.1 gains one bullet: `After the Linux headless profile is accepted,
recompute the browser-verification forecast with the method of
second-budget-calibration-proposal.md and report it to the owner before
further work; if it exceeds 3,900, stop before any change that would exceed
the cap and obtain a reviewed correction.`

**At approval** (before task 4.6 starts) `spec.json` gains a record
`second_budget_calibration`: approval date, reference, review reference,
`authorized_tasks: ["4.6"]`, `order: "4.3, then 4.6 before 4.4 and 4.5"`,
`stop_after: "4.6"`, `cap: 3900`, `gate_implemented: false`,
`reforecast_after: "linux_profile_accepted"` with the stop direction above,
counts 25/16/9 (or 25/17/8 if task 4.3 was accepted first), and file hashes.
The `order` and `stop_after` fields of the earlier records stay as history;
this record governs the new sequencing.

Counts after approval: **25 executable tasks**, one more pending than before
approval.

## Text updates (exact wording, applied after task 4.6 is accepted)

These change only the current-limit statements; historical forecasts and
records stay as written.

- `design.md`, budget paragraph: after "Task 4.0 implemented and independently
  verified the exact 3,400 override on 2026-10-15." insert: `On <approval date>
  the owner approved a second browser-only calibration to 3,900 in
  [second-budget-calibration-proposal.md](second-budget-calibration-proposal.md),
  after independent proposal review, measured at 3,316 including then
  uncommitted task 4.3 and 5.1 work; task 4.6 implemented and independently
  verified the exact 3,900 override. 3,400 applied until then.`
- `design.md`, history paragraph: "Task 4.0 now enforces 3,400, leaving 602 at
  that source size." becomes `Task 4.0 then enforced 3,400, leaving 602 at that
  source size.`
- `design.md`, status paragraph: "the owner-approved current maximum is
  browser-only 3,400, implemented and independently verified in task 4.0."
  becomes `the owner-approved current maximum is browser-only 3,900,
  implemented and independently verified in task 4.6 (previously 3,400, task
  4.0).`
- `.kiro/steering/engineering.md` line 3: "Updated: 2026-10-15." becomes
  `Updated: <date task 4.6 is accepted>.`, and "using 50/300/3,400/10 limits" becomes
  `using 50/300/3,900/10 limits`, and "is implemented and independently
  verified in task 4.0 (following historical task 2.3)" becomes `is implemented
  and independently verified in task 4.6 (following historical tasks 2.3 and
  4.0)`. After the sentence ending "1,500 and local 50/300/10 limits remain
  unchanged." (line 56) insert: `A second browser calibration to 3,900 was
  owner-approved after review and is enforced by task 4.6; it requires a
  re-forecast after task 5.1's Linux acceptance.`
- `.kiro/steering/overview.md` line 24: "Browser task 4.0 enforces its approved
  3,400-LLOC aggregate cap" becomes `Browser task 4.6 enforces its approved
  3,900-LLOC aggregate cap (previously 3,400, task 4.0)`.
- `tasks.md` implementation note recording task 4.6 acceptance and the measured
  total (the `spec.json` record is written at approval and updated by task 4.6,
  as stated above).

## Not established

- That the remaining work fits in 3,900; the forecast is an estimate.
- The size of task 5.1's remaining work, of task 5.2's production changes and
  of task 7's repairs; none has been sized against code yet.
- Development-gates growth from tasks 4.6 and 6.2 (current 1,217/1,500).

## Review record

- Owner direction: draft a budget correction now, given in the 2026-12-07
  session after the task 4.3 measurement. Owner approval of this text: **GIVEN on 2026-12-07** (3,900).
- Independent proposal review, first pass: **REJECT**, four Important findings
  (`second-budget-calibration-proposal-review.md`). Re-review after repair pass
  1: **PASS-WITH-FINDINGS**, Minor and FYI only. The four Minor repairs
  (`spec.json` written at approval and updated by 4.6; the remaining
  current-tense 3,400 sentence and the steering date; the three other budget
  test files named in 4.6; the re-forecast anchored in task 5.1 and
  `spec.json`) were applied afterwards and not re-reviewed.
- Gate implementation: **NOT ESTABLISHED** by this document.
