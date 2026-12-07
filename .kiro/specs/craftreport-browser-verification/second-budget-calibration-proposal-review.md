# Independent review: second browser-verification budget calibration proposal

Date: 2026-12-07. Verdict: **REJECT** (no Critical findings, four Important).
The proposal is honest about its status and changes nothing yet. But its
3,800 figure does not follow from its own method, its gate task is not ordered
the way both precedents ordered theirs, and its application deltas leave the
design and steering stating 3,400. Repair and re-review before presenting it
to the owner.

Reviewed: `second-budget-calibration-proposal.md` (untracked draft, 135 lines).
Reviewer role: fresh-context adversarial review of the proposal only. This is
not an implementation or task acceptance.

## Scope and method

What I did: read the proposal, `AGENTS.md`, steering `engineering.md` and
`overview.md`, `quality.toml`, `breadth.toml`, `scripts/quality_policy.py`,
`tests/engineering/test_browser_budget.py`, the browser-verification
`tasks.md` (groups 4–7 and notes), `spec.json` and `design.md`. I also read the
2026-12-07 amendments, the lifecycle and first budget amendments, the GridCraft
12.0 proposal, review and approval with their task text, and the task 4.3
review. I used git status and log, and ran `scripts/check_quality.py` once on
the live working tree.

What I did not do: run pytest, `check.py`, Docker, WSL or a browser, or make
any edit except this file.

## Verified

- **Nothing is applied yet.** `git status` shows no change to `quality.toml`,
  `scripts/quality_policy.py`, `tests/engineering/`, `tasks.md`, `spec.json` or
  `design.md`. The only new file is the proposal. Enforcement is still 3,400
  (`quality.toml:165`, `quality_policy.py:16-20`). The live check reports 0
  violations at 3,320. The proposal sets no route to change enforcement before
  approval and before 4.6 is accepted (proposal:3-8, :73, :103).
- **Committed 3,189.** Recorded in `spec.json` `task_2_5.measured_source_lloc_task_2_5_only_tree`
  and in tasks.md:604. I did not remeasure it, because only one check run was
  allowed.
- **3,227 with the task 5.1 edits.** Recorded by the video amendment's
  reviewer (`video-decode-transfer-amendment-review.md:71-72`) and in the
  deployment amendment (:382-384).
- **3,316 with task 4.3, +89.** Recorded by the task 4.3 independent review
  (`artifacts/browser-verification/task-4.3/independent-review.md:17-18`).
- **Live tree now, my single run:** 3,320. Module figures: `contracts.py` 300,
  `deployment.py` **295** (not 298), `journey.py` 287, `interactions.py` 285,
  `browser.py` 277, `release.py` 236. `deployment.start` is 50/50.
  Development-gates is 1,217/1,500. The check also logged one error: a syntax
  error in `tests/browser_verification/test_process.py:137`, which another
  agent is editing. The +4 and −3 differences are consistent with 4.3 review
  repairs in progress. I did not establish their cause.
- **Arithmetic.** Subtotals 205 and 385 are correct; 3,316 + them gives 3,521
  and 3,701. 89/70 is +27 %. The ×1.27 values match apart from rounding (low
  4.5 is 50.8 shown as 50).
- **Counts.** 24/16/8 today (`spec.json` video amendment), so 25/16/9 after
  approval is correct.
- **Design anchor.** "Task 4.0 now enforces 3,400, leaving 602 at that source
  size." appears verbatim at `design.md:196`, in the middle of a line and
  paragraph.
- **Requirement mapping.** 2.6, 6.6 and 8.1 match the task 4.0 precedent
  (tasks.md:248).
- **Validator.** It requires the entry `approval_reference`, the
  `scope_approval.browser-verification.budget_amendment_reference` and the
  `CAPABILITY_LIMITS` reference to be identical, and the referenced file to
  exist (`quality_policy.py:134-153`). It does not check other scope keys.

## Findings

### Important

**I-1. 3,800 does not follow from the proposal's own method.**
- The reserve row says 100–150 (proposal:60), yet the cap leaves 99 (:62).
- The proposal says it adds the +27 % margin "where a task touches the
  deployment or lifecycle code" (:41-43). It applies it to 4.4 (chart
  observation) and 4.5 (evidence video), but not to the remaining 5.1 work.
  That work connects evidence and cleanup to the journey under the new
  deployment lifetime (tasks.md:396). With the margin, 5.1's 70 becomes 89 and
  the high forecast becomes 3,720. Even 100 of reserve then gives 3,820, which
  is over 3,800.
- The proposal calibrates on one data point, task 4.3. It omits task 4.2: 280
  estimated against 370 measured, 2,798 → 3,168 (+32 %, design.md:195,205). It
  also omits that the last calibration's forecast was already 3 over its cap
  before any work (design.md:199).
- Applying the margin to every top estimate gives about 3,768, plus 100–150
  reserve: 3,870–3,920.
- The proposal does not mention possible task 7 validation repairs or the
  separately gated headed Windows profile (tasks.md:405-406).

*Repair:* choose one of the following.
- (a) Recompute consistently, with margin on every un-margined item and a
  stated reserve. Propose the result, or state plainly that 3,800 is a judgment
  cap that is about 20–120 short of the stated method.
- (b) Keep 3,800 and add a mandatory re-measure, re-forecast and owner report
  after the 5.1 Linux profile acceptance, the largest unknown.

List task 7 repairs and the headed profile as excluded in "Not established".
Precedent sized for the whole remaining scope: lifecycle with reserve 150, and
GridCraft 12.0 with a re-review at release acceptance. Either repair is
acceptable if it is stated honestly.

**I-2. Gate ordering and dependencies depart from both precedents.**
- Task 4.0 was an ordered prerequisite that 4.2 depended on
  (lifecycle amendment:195-197, tasks.md:295). GridCraft 12.0 blocked further
  expansion until it was enforced (first-release proposal:42-45).
- Here 4.6 sits after 4.5, depends only on 4.0, and nothing depends on it.
  5.1 depends on 4.3–4.5 but not on 4.6 (tasks.md:417).
- The proposal's own figures put 4.4 + 4.5 at the high end over 3,400:
  3,316 + 10 + 45 + 90 = 3,461. So 4.5, and certainly 5.1, need the gate.

*Repair:*
- Add 4.6 to `_Depends_` of 5.1.
- Either add it to 4.5's dependencies, or state that 4.5 work above 3,400
  stays uncommitted until 4.6 is accepted.
- Consider placing 4.6 before 4.4 as the ordered prerequisite. The number can
  stay 4.6 if the placement note says so.

**I-3. The application deltas are incomplete, so approved texts would still state 3,400.**
- The only design delta inserts one sentence at :196. Left unchanged:
  - `design.md:157-166`: "explicitly approved the browser-only 3,400 cap … Task 4.0 implemented …"
  - `design.md:678-680`: "the owner-approved current maximum is browser-only 3,400".
  - Steering `engineering.md:3` and `:46-55`, and `overview.md:24`.
  - The `quality.toml` `scope_approval.browser-verification` `limits`,
    `budget_amendment_approved_at` and `budget_gate_state` fields (:76-81).
  - A `spec.json` record. Every earlier amendment added one, and 4.6 must
    appear in an authorizing record; the current `stop_after` values are 4.4
    and 4.5.
  - The tasks.md implementation note.
- The inserted sentence also breaks the paragraph's chronology. It sits
  between 2026-10-15 sentences, ahead of "all limits remain unchanged" (:209).

*Repair:* list every post-approval delta exactly: design paragraphs, steering
lines, the `spec.json` block (tasks 25/16/9, authorized 4.6, gate state), the
tasks.md note, and the `quality.toml` scope fields. Put the new sentence at
the end of the paragraph at :209, or in its own paragraph.

**I-4. The gate text omits precedent safeguards that matter in this tree.**
Task 4.0 text has "parent-run installed hook and selective task commit
workflow" (tasks.md:238-239), "Requires explicit owner approval" (:243) and
"Design references" (:244). GridCraft 12.0 lists `spec.json` and the approval
record in its files and `_Depends_` (gridcraft tasks.md:100,104). Proposal
:99-106 drops these and says only "commit as its own change". The tree holds
uncommitted 4.3 and 5.1 edits, so selective commit is the real risk.

*Repair:* restore the selective-commit and installed-hook wording, the
explicit approval dependency (naming the approval record), the Design
references and the `spec.json` file.

### Minor

**m-1. The gate tests do not reject stale values.** The current tests reject
the previous value 2,800 and the previous reference (`test_browser_budget.py:137,142,161-164`).
4.6 does not require rejecting the stale 3,400 value or either older reference
(`lifecycle-evidence-budget-amendment.md`, `budget-amendment.md`), as an entry
reference or as the scope reference. It also does not say how two previous
references are kept, since `previous_budget_amendment_reference` is a single
key (`quality.toml:80`).
*Repair:* name these rejections, the scope fields to update, and a history
key. Explicitly retain "omitted override restores 1,500"
(`test_browser_budget.py:96-101`).

**m-2. The interim rule is ambiguous and contradicts "Why now".**
- "Why now" says the owner chose to correct the budget "before tasks 4.4 and
  4.5 start" (:25-26), but :73-75 lets them start before 4.6.
- "Measured total" does not name a tree. The committed tree is about 3,282 +
  repairs; the working tree with 5.1 edits is 3,320.
- The rule is mostly redundant with the gate. Canonical checks fail above
  3,400, so nothing can be accepted above it anyway. It is consistent with the
  amendments' "stop and obtain a reviewed correction first" (deployment
  amendment :398-401, video amendment :214-215) only if "obtain" means
  "enforced".

*Repair:* reconcile the two statements, name the working tree including
uncommitted 5.1 edits, and state that over-cap work stays uncommitted and
unaccepted.

**m-3. The relocation allowance needs bounds.** :69-71 allows moving code
between modules, but the video amendment :213 says "No … relocation" without
qualifier, and steering `engineering.md:44` forbids spreading code across tiny
files.
*Repair:* say extraction must follow a responsibility seam (engineering.md:44,
design.md:166), and that this clarifies the video amendment rather than
changing it.

**m-4. The design sentence wording is imprecise** (:116-121).
- "Task 4.3 measured 3,316" omits that this figure includes the uncommitted
  5.1 edits.
- "Enforced by task 4.6" reads as already enforced.
- The date "2026-12-07" assumes when approval will happen.

*Repair:* say "with uncommitted 5.1 edits", "to be enforced by task 4.6;
3,400 governs until it is accepted", and use the actual approval date.

**m-5. Rounding and wording.** "Uses the top of each range" (:41) sits beside
a low column. 50.8 is rounded down.
*Repair:* rephrase, and round consistently.

### FYI

- **F-1.** The owner's 2026-12-07 direction and the report it answered exist
  only in this proposal. No tasks.md, `spec.json` or handover record shows
  them. Record them on application.
- **F-2.** Development-gates is at 1,217/1,500. Both 4.6 and 6.2 add there,
  and no Development-gates forecast is given.
- **F-3.** The 5.2 basis "mostly tests" is plausible but not inventoried.
  Existing handling includes `persistence.py:39,52` (existing-destination
  check, `expect_download`) and `evidence.py:199` (`requestfailed`). Attempt
  separation may need `journey.py`, which is at 287/300.
- **F-4.** The approval reference will be the proposal file itself. Record the
  approval in it, or in a separate approval file as GridCraft did, before 4.6
  is implemented.

## Not established

- 3,189 and 3,227 were not remeasured by me; they rest on recorded figures.
- 3,316 and `deployment.py` 298 could not be reproduced. The live tree is in
  flux at 3,320 and 295.
- Whether the remaining work fits 3,800 or any other figure.
- The actual size of 5.1, 5.2, 6.x and task 7 work.
- That the 4.3 review repairs net to 0–10.
- Any owner decision.

## Verified versus inferred

- **Verified:** file states, the live check figures, recorded measurements,
  arithmetic, counts, the anchor sentence, validator behavior, and the
  precedent task texts.
- **Inferred:**
  - The +4/−3 live delta comes from 4.3 repairs in progress.
  - 5.1 counts as "lifecycle code" under the proposal's margin rule.
  - The size of the consistent-method recomputation (~3,870–3,920).
  - 4.5 is likely to need the gate.

## Re-review after repair pass 1 (2026-12-07)

Verdict: **PASS-WITH-FINDINGS** (Minor and FYI only). All four Important
findings are repaired in substance, not just reworded. The figure 3,900 follows
from the stated method. What remains is precision in the application steps and
the test scope.

Method: I read the rewritten proposal (198 lines) and re-checked each quoted
"before" text against the current files. I read the engineering budget tests
for the other capabilities and ran `check_quality.py` once more (live tree:
browser 3,321, development-gates 1,217, 0 violations, 0 errors; `deployment.py`
295; `start` 50). `git status` shows no change to `quality.toml`,
`quality_policy.py`, `tests/engineering`, steering or the spec documents. No
other file changed.

### Disposition of first-pass findings

| Finding | Status | Evidence |
| --- | --- | --- |
| I-1 | Repaired | proposal:50-78. A uniform +32 % is applied to each top estimate. The high values 46/92/92/79/119/26 equal top×1.32. The subtotals 190 and 504 are correct, giving 3,506 and 3,820; 3,820 + 80 = 3,900. The 4.2 overrun, the earlier 3-over forecast, a task 7 row and a re-forecast rule with stop and lower outcomes are now included. 3,900 is presented as a judgment. |
| I-2 | Repaired | proposal:29-31, :143-145. 4.4, 4.5 and 5.1 depend on 4.6, and the start-before-gate rule is removed. |
| I-3 | Repaired, with residue | proposal:150-181. See m-6 and m-7 below. |
| I-4 | Repaired, with residue | proposal:125-139. The installed hook, selective commit (4.3 and 5.1 edits kept out), approval dependency and design references are restored. See m-6 for `spec.json`. |
| m-1 | Repaired | proposal:104-116. This fits the validator: `value != CAPABILITY_LIMITS[owner][0]` rejects 3,400, and the triple reference equality (`quality_policy.py:134-150`) rejects either older reference. The validator ignores other scope keys, so a TOML comment works for the 2,800 history. |
| m-2 | Resolved | It is resolved by the new dependency. |
| m-3 | Repaired | proposal:82-87. |
| m-4 | Repaired | proposal:155-161. |
| m-5 | Mostly | See FYI R-F2. |

### Quoted "before" texts

All five exist verbatim. Some of them are wrapped across two lines.

- `design.md:162-163` "Task 4.0 implemented and independently verified the
  exact 3,400 override on 2026-10-15."
- `design.md:679-680` "the owner-approved current maximum is browser-only
  3,400, implemented and independently verified in task 4.0."
- `engineering.md:3`: both phrases.
- `engineering.md:55-56` "1,500 and local 50/300/10 limits remain unchanged."
- `overview.md:24` "Browser task 4.0 enforces its approved 3,400-LLOC
  aggregate cap".

The "after" wording agrees with the other edits.

### Remaining findings

**m-6 (Minor). It is unclear who writes the `spec.json` record and when.**
- The 4.6 text says "Own only … quality_policy.py, check_quality.py,
  quality.toml and focused tests" (proposal:97-99). Yet it also says "Update
  spec.json with the 4.6 record" (:129-130).
- "Text updates", which are applied *after* 4.6 is accepted (:150), create a
  `second_budget_calibration` record that includes "authorized task 4.6"
  (:179-181). An authorization recorded after the task is done is backwards.
  It also duplicates the 4.6 step.
- In the earlier amendments, the `spec.json` block was written at application
  time, with `authorized_tasks`, the counts and `gate_implemented: false`. The
  gate task then updated it. The existing order records ("4.3 before 4.4",
  `stop_after` 4.4/4.5) also become stale once 4.4 and 4.5 depend on 4.6.

*Repair:*
- Split the application into two steps.
  - **At approval:** the tasks.md 4.6 text, the dependencies and an approval
    note. Also a `spec.json` record with approval, `authorized_tasks
    ["4.6"]`, 25/16/9, `gate_implemented: false`, and the order "4.3, 4.6
    before 4.4/4.5".
  - **4.6 itself:** updates the gate fields and the measured total. Add
    `spec.json` to its "Own only" list, as task 12.0 did.
- The design and steering texts can stay at acceptance time.

**m-7 (Minor). A current-tense 3,400 statement is left.**
`design.md:196` "Task 4.0 now enforces 3,400, leaving 602 at that source size."
is present tense, not a historical forecast. After 4.6 it is false.
`engineering.md:3` still begins "Updated: 2026-10-15."

*Repair:* add `design.md:196` to the text updates, for example "Task 4.0 then
enforced 3,400 …", and update the `engineering.md` date. The dated sections
`engineering.md:71` and `:137` can stay as history.

**m-8 (Minor). The test scope of 4.6 is under-specified.** Three other test
files hard-code the browser override:
- `tests/engineering/test_storage_budget.py:27-33,52`
- `tests/engineering/test_gridcraft_budget.py:58`
- `tests/engineering/test_adapter_budget.py:50`

They copy `lifecycle-evidence-budget-amendment.md` into their temporary
repository and assert a browser limit of 3,400. With the real `quality.toml`
pointing at the new reference, they fail: the reference file is missing, and
the 3,400 boundary rows are wrong. The 4.6 wording "the gridcraft, adapters and
snapshot-storage calibrations are unchanged" (:121-122) could be read as
leaving those files alone.

*Repair:* name these three files. Their browser rows and copied reference
change to 3,900 and the new proposal. Their own capability values and invalid
value lists stay as they are.

**m-9 (Minor). The re-forecast checkpoint is not tied to any record.** The rule
(:74-78) lives only in this proposal, and in tasks.md and steering text that is
applied only after 4.6. Nothing in 5.1's text or in `spec.json` makes the
checkpoint visible to the implementer. "Work stops … before any change that
would exceed the cap" also leaves open whether work stops at once or only at
the cap.

*Repair:*
- Add a 5.1 bullet, or a `spec.json` field such as `reforecast_after:
  "linux_profile_accepted"`.
- State which: when the re-forecast exceeds 3,900, either all further 5.1 to 7
  work pauses until the owner decides, or work continues only within the cap.

### FYI

- **R-F1.** 4.6 is placed after 4.5 even though it is now their prerequisite.
  The dependencies make the order explicit. Task 4.0's precedent placed the gate
  first; a placement note would help.
- **R-F2.** "Uniformly" (:53-54) is slightly loose. The 4.3 repairs row (10)
  carries no margin, and the task 7 row (40) gives no basis. On 6.1, applying
  +32 % to a top of 90 that already contains +20 % over 75 overstates by about
  20. The 5.1 row now also names visible Windows profile integration but keeps
  the same range. These roughly offset each other, so they do not change the
  conclusion.
- **R-F3.** Calling the video amendment's unqualified "no relocation"
  (`video-decode-transfer-amendment.md:213`) a reference to relocation into
  another capability is an interpretation. Owner approval of this text settles
  it.
- **R-F4.** The owner direction is still recorded only as "given in the
  2026-12-07 session" (:192-193). I could not verify it from any other repository
  record.
- **R-F5.** Between approval and 4.6 acceptance, design and steering still say
  3,400 is the current cap. That is true for enforcement. The approved but not
  yet enforced 3,900 appears only in tasks.md and `spec.json`, which m-6 covers.

### Not established

- That the work fits 3,900.
- The sizes of the 5.1, 5.2, 6.x and task 7 work.
- The net size of the 4.3 review repairs (live tree is 3,321, still in flux).
- Any owner decision.

### Verified versus inferred

- **Verified:** proposal arithmetic and margin values, the quoted texts, the
  validator behavior for the stale value and references, the hard-coded browser
  rows in the three other budget tests, the dependency and count statements
  against `tasks.md` and `spec.json`, unchanged policy files, and the live
  figures.
- **Inferred:**
  - The adequacy of +32 % and of the 80 reserve.
  - That the 6.1 double margin and the unexpanded 5.1 range roughly offset.
  - That "Linux headless acceptance" corresponds to `spec.json`
    `linux_profile_accepted`.
