# Independent deployment-lifetime and chart-bound amendment review

Date: 2026-12-07. Mode: independent fresh-context adversarial review, read-only.
Subject: `deployment-lifetime-chart-bound-amendment.md` (unreviewed, unapproved
proposal, 280 lines).

## Verdict

**REJECT — seven Important findings; repair and re-review before the owner
approves the text.** No Critical finding. The proposal is honest about its
status: it claims no review, approval, run or acceptance that has not happened,
and it says neither cause was reproduced. Both causes are supported by the
retained evidence as mechanisms. It is rejected because part B describes
existing behaviour incorrectly and leaves "interaction" undefined, the numeric
gate is circular and unbounded, the attached-client exit is assumed from a
remedy that ran with a different restart policy, the evidence has no declared
home while `contracts.py` is full, the Design delta points at text that does not
exist, the scope statement denies a cleanup-acceptance change the content makes,
and the two new tasks depend on each other without saying so.

## Scope reviewed

The proposal text only. Read against `AGENTS.md`; this spec's `requirements.md`,
`design.md`, `tasks.md`, `spec.json`; the lifecycle, profile and explicit-tag
amendments and the explicit-tag review (conventions);
`root-cause-analysis.md` and retained run folders beside it;
`craftreport-reporting-facade/overnight-run-2026-10-15.md:298-313`;
`scripts/browser_verification/deployment.py`, `process.py:1-149`, `config.py`,
`chart_interactions.py:60-181`, `interactions.py:150-298`,
`contracts.py:146-165,210-297`, `journey.py:160-210`;
`tests/gridcraft/test_browser.py:86-226,340-386`; both Compose recipes;
`breadth.toml`, `quality.toml`; `git log`/`git diff` for the cited files.

No test, journey, Docker or WSL command was run. No file other than this record
was created or changed.

## Verified by reading or read-only command

- Not applied anywhere: `requirements.md:133` still names three bounds;
  `config.py:20-23` has three fields; `deployment.py:276-277` still `up -d`.
- Citations that are accurate: `deployment.py:268-288`; `browser.py:293`
  (`page.goto`); `chart_interactions.py:172`; `interactions.py:270-271`;
  `overnight-run-2026-10-15.md:306-313`; `attached_compose` at
  `tests/gridcraft/test_browser.py:87-127`; runtime tests use
  `Bounds(action=60, cleanup=60)` (roundtrip `:132`, sensitivity `:75`,
  packet `:147`, visual `:105`, interaction `:196`).
- 26 cell readbacks per acquisition: 11 (`chart_interactions.py:104`) + 3
  (`:76-79`) + 1 (`:106`) + 11 (`:124`).
- Retained evidence spot-checks: visual `0586aaed` last `fixture-before` PNG
  11:15:19.98, cadence about 2.1–2.2 s, post-dialog readback still running at
  11:16:19.9 (consistent with a 60.9 s timeout during the second 11-cell
  readback). Round trip `e542bb0f`: `reopen/.../startup-failed.png` 12:03:28.52,
  `roundtrip.json` 12:03:29.36, `deployment-cleanup.json` 12:03:52. The pytest
  logs show `unresolved` chart findings with requirements `('3.4','3.7','6.6')`.
- `chart_interactions.py` and `interactions.py` last changed 2026-10-15
  (`add0f10`) and have no uncommitted diff; the task 5.1 working-tree diff
  touches `browser.py`, `config.py`, `contracts.py`, `journey.py`, `packet.py`,
  `packet_provenance.py`, `visual_profile.py` only.
- Requirement texts: 6.1 (`requirements.md:133`), 6.2 (`:134`), 7.1 (`:148`),
  7.3 (`:150`). The proposed 6.1 sentence is the existing sentence with one
  inserted term. 7.1 already covers "directly launched deployment subprocess
  shutdown and observed exit".
- Task counts: `tasks.md` has 21 executable tasks, 16 checked, 5 open; after
  two additions 23/16/7. Matches `spec.json` `explicit_tag_pin_amendment.task_2_5`.
- `CleanupFinding` already has `unexpected_disconnect`, `native_pid`,
  `exit_status`, monotonic `started/deadline/finished` (`contracts.py:220-249`);
  `accepted` requires `status == "graceful"`, `exit_status == 0` and
  `mechanism == "observed-exit"` for processes and deployments (`:277-284`).
- Cross-spec claim: the GridCraft harness keeps an attached client
  (`test_browser.py:199-219`) and its driver bounds each read
  (`craftreport_gridcraft/interactions.py:32-78`, 5 s defaults).
- Scope: no new module, capability or dependency, so no breadth-ledger entry is
  needed; the headed `MANUAL_VERIFY_REQUIRED` gate and tasks 5.2–7 are not
  touched; status line, "Authorized scope and stop", budget section,
  historical-hash statement and review record follow the existing pattern.

## Findings

### Important

**I1. Part B misdescribes existing bounding and leaves "interaction" undefined.**
B.2 (`:133-136`) says each cell readback, dialog step and capture "is limited by
the action bound, as the existing receipts already state". Not so:
`BrowserDriver.observe` wraps all eleven cell readbacks plus a screenshot in one
`asyncio.timeout(bounds.action)` (`interactions.py:226-233`); `cell`, `capture`
and `guarded_click` have no bound of their own; the only `ActionReceipt` created
inside chart acquisition is `copy` (`chart_interactions.py:148-155`;
`ActionReceipt.action` has no readback or capture value, `contracts.py:153`).
Consequences not addressed: (a) whether the eleven-cell `observe` wrapper stays
one action-bounded unit; (b) with the defaults the proposal keeps (action 20 s)
an eleven-cell `observe` needs 18–28 s at today's 1.67–2.53 s per cell, so the
proposed 120 s default stage bound is never the limit and the default set fails
before it — the first `fixture-before` observe in `0586aaed` took about 24 s;
(c) "name of the pending interaction" (B.3) needs tracking that does not exist.
Repair: list the exact units that receive an action bound and where the timeout
is placed; state what happens to `interactions.py:227`; delete or correct "as
the existing receipts already state"; either justify the default pair
(action, chart) together or state that defaults are not calibrated for this
fixture and why that is acceptable under `design.md:455-456`.

**I2. The numeric gate is circular, unbounded and has no reviewer.**
B.5–B.6 (`:145-156`) ask the owner to approve 120/150 s "not enforced until
reviewed with calibration evidence", then let the applied value be anything "at
least twice the slowest" calibration run, recorded "in this amendment's review
record" after that review has ended. No upper limit, no named reviewer or owner
decision for the final value, no definition of "quiet host", and the default
(120 s) is not tied to the calibration at all. Calibration with current code
cannot complete an acquisition slower than 60 s, so it either needs the code
change first or measures cadence only; the text does not say which. Calibration
without part A is also unrepresentative: with a held distribution the six
unrelated containers run for the whole journey (`root-cause-analysis.md:154-156,
171-172`), which the proposal never mentions. Basis figures are wrong or
unsupported: the slowest passing acquisition observed is 59.6 s, not 58.5 s
(`root-cause-analysis.md:43,47`), and "October median about 42 s" appears
nowhere in the analysis.
Repair: fix the figures; define the measurement (source of cadence, host-load
threshold, container state, attached client present); state a formula with both
a floor and a ceiling; state who reviews the calibration record and that the
value is applied only after that recorded review; say whether the owner approves
a number now or a rule.

**I3. Unforced exit of the attached client is assumed, not shown, for this recipe.**
A.3 (`:112-115`) requires the client to exit by itself after the containers are
stopped and removed, with exit status 0 needed for acceptance
(`contracts.py:277-284`). The cited remedy ran against
`deploy/gridcraft-report/compose.yaml:21` (`restart: "no"`). This spec's recipe
is `docs/deployment/gridcraft/compose.yaml:19` (`restart: unless-stopped`).
Whether an attached `docker compose up` returns, and with which status, after an
external `docker stop`/`rm` of a container with that policy depends on the
Compose version (inferred; not checked here). If it does not return, every run
ends in a timed-out or forced client and fails cleanup. The proposal does not
mention the restart policy in part A at all.
Repair: state the assumption; make the first step of 4.3 a recorded probe of
client exit and status with this recipe and the installed Compose version;
define what happens if it does not exit (stop and return to the owner — not a
run-owned restart override, a keep-alive or a forced close, each of which
changes the recipe under test or the acceptance rule).

**I4. Evidence has no declared home, and `contracts.py` is at its limit.**
A.5 (`:121-123`) requires client launch/exit times, bounded output and two
container start timestamps; B.1 says the new bound is "recorded in run
evidence"; B.3 requires elapsed time, completed counts and the pending
interaction. `CleanupFinding` has no field for container start time or
wall-clock times, `StageFinding.observed` is free text, and bounds are recorded
only in `StartupResult` (`journey.py:161-165,198-200`) — `RunResult` and the
packet carry no bounds. All three models are strict (`contracts.py:53-54`) and
the proposal itself reports `contracts.py` at 300/300. A.4 also says only "not
`graceful`" without naming the status or the existing `unexpected_disconnect`
flag.
Repair: for each item name the model field or the run-directory file, whether
the packet indexes and hashes it, and whether any strict model or the packet
schema version changes; name the `CleanupFinding` status and flag set by A.4;
confirm zero added LLOC in `contracts.py` or request a decision.

**I5. The Design delta cannot be applied as written.**
`:166-168` says to replace "the statement that one action bound covers a chart
observation" in a "Timeouts section". `design.md` has neither; the only text is
`:455-457`, which already says "Per-stage deadlines include awaited effects".
There is no `Bounds` row (the row is `RunConfig`, `:554`) and no closure "list"
with mechanisms (the subprocess rule is prose at `:490-501`). The lifecycle
amendment gave exact replacement text, and the explicit-tag proposal was
rejected once for this defect.
Repair: give exact before/after wording for `design.md:327-338`, `:455-457`,
`:490-501`, `:554`, `:570-571` if touched, and traceability rows `:288,291`; say
plainly that the current code's stage-wide action bound is not what `:456-457`
describes.

**I6. The scope statement denies a cleanup-acceptance change that part A makes.**
`:78-79` says the amendment does not change any "cleanup acceptance rule", and
`:217-218` says accepted tasks are not reopened. Part A adds a mandatory process
finding, makes a currently `graceful` outcome rejecting (A.4), and extends
"unexpected disconnection" — which Design ties to browser disconnects
(`design.md:487-489`) — to container restart and distribution stop. The analysis
it relies on says the same change "changes accepted deployment and cleanup
behaviour" (`root-cause-analysis.md:178-179`). It also replaces the start path
proven by accepted task 2.2/4.2 tests (`tests/browser_verification/test_deployment.py:194-201`
and the real lifecycle fault evidence). Recording the continuity rule in Design
under unchanged 7.3 wording is defensible — it is stricter, and 7.3 does not
restrict the kind of disconnection — but only if stated as a change.
Repair: correct the scope statement; state that the 7.3 reading is widened and
that old `graceful` deployment findings are not reinterpreted; list the accepted
2.2/4.2 tests and real evidence that must be re-established against the new
start/close path, following the revalidation rule the lifecycle amendment used
for 4.1.

**I7. Tasks 4.3 and 4.4 depend on each other; the text says both depend only on 4.2.**
4.3's Done needs a real round trip that reaches reopen (`:185-189`), which on a
host at 2.0 s per cell or slower fails first at the chart stage (cause 2); its
"before" run is also not guaranteed to reach the expected refused reopen. 4.4's
calibration and its three passing suites need the attached client (I2); the
sensitivity recovery and packet suites include a reopen and so need part A.
Repair: order them explicitly (for example 4.3 code and unit proof, calibration
with the client attached, 4.4, then the real runs for both) and write the
dependency; say what counts as evidence for 4.3 if the chart stage times out.

### Minor

- **M1. Figures and wording.** Table row "59–61 s" (`:51`) against the analysis'
  60.7–61.2 s elapsed and "59-60 s" summary; "so WSL powers the idle Debian
  distribution off" (`:25-26`) is written as fact although unreproduced (the
  paragraph above it does say unconfirmed). The Debian journal query behind "30
  cycles" was not retained with the evidence. Repair: align numbers; retain the
  journal excerpt or mark the count as unretained.
- **M2. Budget statement understates the position.** Using the proposal's own
  figures, 3,227 + 60–105 gives 3,287–3,332, leaving 68–113 for the rest of 5.1,
  5.2 and the CLI, against a Design forecast already at 3,403
  (`design.md:198-199`). Overrun is likely, not merely possible. Repair: state
  the arithmetic so the owner can decide on budget before approving scope.
- **M3. Requirement mapping.** 6.6 on task 4.3 has no obvious basis. The chart
  finding today carries `("3.4","3.7","6.6")` and not 6.2
  (`chart_interactions.py:180`); say whether that changes.
- **M4. Working-tree interaction with 5.1.** `config.py` and `journey.py` carry
  uncommitted 5.1 edits. Repair: state the selective-commit rule and the LLOC
  basis, as the task 2.5 note did (`tasks.md:510-513`).
- **M5. Part A gaps.** Not stated: `startup_uncertain` handling and that an
  early client exit may still have created containers (`deployment.py:287-289,
  419-422`; A.2 calls it "non-acquired"); the new wait-for-running loop within
  the readiness bound; output capture must not use undrained pipes
  (`process.py:72-73` pattern would block; the helper uses a file,
  `test_browser.py:94-101,126-127`); interruption between launch and validation;
  a client that outlives a killed Python process keeps the distribution, the
  container and the port alive with no recovery. Repair: one sentence each, the
  last as a declared limitation.
- **M6. Other spec's approved text.** The "chart-before/category-copy" wording
  is in that spec's approved `design.md:187,330` and `tasks.md:24`, plus
  `research.md:67-77` — not only an implementation note. Repair: say the update
  goes through that spec's own process.
- **M7. Documentation carry-through.** The 6.1 obligation (`:247-249`) is prose
  only. `docs/gridcraft-setup.md:106` tells adopters to use `up -d`. Repair: add
  the obligation to the task delta or Implementation Notes.
- **M8. Slowdown visibility.** A 150 s stage bound passes cadences up to about
  5 s per cell silently; B.6 checks only at calibration. Repair: record cadence
  and stage duration on success as well.

### FYI

- Container `StartedAt` equality is a sound restart signal (same daemon clock
  both times); it does not detect a localhost-forwarding outage, which the
  proposal does not claim.
- "Never mark a completed receipt unresolved" does not conflict with 6.2: the
  last known target is in `StageFinding.observed` (`interactions.py:284-287`).
  No packet rule ties an unresolved finding to an unresolved receipt
  (`packet.py:431` reduces finding statuses only).
- `docs/gridcraft-setup.md:99` already documents an attached `up` through
  `wsl.exe` with this recipe; it is not evidence of unforced exit after stop.
- Adding a defaulted `Bounds` field keeps old `startup.json` readable; the
  three-field assertions at `tests/browser_verification/test_contracts.py:67,72`
  must be extended.

## What this review does not establish

- LLOC figures (`:232-236`): not independently confirmed. The one permitted
  `check_quality.py` run was cut off by this reviewer's own output filter before
  the browser-verification entries; only 3,189 was cross-checked against
  `tasks.md:511` and `spec.json`.
- The Debian journal, WSL state, host load, installed Compose version and its
  exit behaviour: not observed.
- That either cause is the true or only cause; that part A or part B restores
  any suite; that the proposed values are adequate.
- Run timings other than the two runs spot-checked above.
- No approval, acceptance or authorization follows from this record.

---

# Re-review after repair pass 1

Date: 2026-12-07. Mode: same reviewer role, fresh read of the rewritten proposal
(380 lines), read-only, no load. Nothing was run except `git status`, `grep`
and file reads. The first-pass record above is unchanged.

## Verdict

**REJECT — two Important findings remain; both are short text repairs.** No
Critical finding. The seven first-pass Important findings are repaired in
substance except I7, whose repair leaves a dead end, and the repair of I4/I6
exposed that the stricter acceptance rule is not asserted by five of the six
real suites. Status, review record and "Not established" remain honest.

## Disposition of first-pass findings

| Finding | State | Evidence |
| --- | --- | --- |
| I1 | Repaired | `:42-49` lists today's units correctly against `interactions.py:226-233,258-263`, `chart_interactions.py:148-155,172`; B.1 (`:166-172`) changes only the outer limit; false sentence removed |
| I2 | Repaired, two Minor gaps (N3, N4) | Rule with floor/ceiling and stop conditions `:184-194`; procedure, location, checker and record `:195-206`; figures `:56-57,193` match `root-cause-analysis.md:43-47` |
| I3 | Repaired, one Minor gap (N5) | `:131-138`; both recipes cited correctly (`:33-34,39`) |
| I4 | Repaired, see R2 and N6 | `:144-155,173-180`; no `contracts.py` line needed (see below) |
| I5 | Repaired | Every quoted "before" text exists in `design.md`: rows `:288,291`; "No container adoption." `:330-331`; "verify no owned container remains." `:337`; bounds sentence `:455-456`; "Per-stage deadlines…" `:456-457`; disconnect sentence `:487-489`; `RunConfig` row `:554` (line wraps aside) |
| I6 | Repaired in the scope text, incomplete in the task text (R2) | `:82-91`; `test_deployment.py:190-203` cited correctly |
| I7 | Order repaired; dead end introduced (R1) | `:278,300` |
| M1–M8 | Repaired | `:27-28,368` (journal); `:328-341` (budget); `:279,301` (mappings); `:275-276,297-298` (commits); `:119-126,151-152,158-160` (part A cases); `:347-349`; `:305-307,352-353`; `:178-180` |

## Verified by reading in this pass

- "After" Design wording is consistent with the approved lifecycle contract:
  the retained-`Popen`/observed-exit rule (`design.md:490-496`), startup
  uncertainty (`:499-501`) and the `CleanupFinding`/closure rows (`:570-571`)
  need no change, and "any requested or observed force blocks acceptance" is
  preserved by A.4.
- A client `CleanupFinding` built as `process.finish` builds them
  (`process.py:138-158`) satisfies `accepted` as written
  (`contracts.py:252-284`) when the client exits by itself with status 0.
  `native_pid` is the Windows PID of the `wsl.exe` child, the same meaning every
  existing deployment command finding already has.
- Setting `unexpected_disconnect` makes the deployment finding unaccepted
  (`contracts.py:256`) and the packet cleanup stage fails through
  `reconcile_cleanup`/`good_cleanup` (`packet.py:344-370,422`). The packet
  requires a finding for every registered token (`:355`), so the client must be
  closed before finalization; the packet test already closes the deployment
  first (`test_packet_runtime.py:215-217`).
- New run-directory files are indexed without code: `hash_directory` and
  `finalize` hash every file and only require `.json` to parse
  (`packet.py:373-381,391`).
- `Bounds.chart` with a default does not break strict models: `Value` forbids
  extra keys, not missing ones (`contracts.py:53-54`); `StartupResult` carries
  `bounds` (`journey.py:165,200`); packet and provenance do not read bounds;
  `test_contracts.py:67,72` is named in the file list (`:316-317`).
- `observed` is `tuple[Text, ...]` (`contracts.py:104`); existing assertions
  read only `observed[0]` (`test_roundtrip_runtime.py:90`,
  `test_sensitivity_runtime.py:29`), so one appended entry is compatible.
- Narrowing the `unresolved` marking to a pending receipt keeps the existing
  timeout assertions valid (`test_interaction_runtime.py:178`; no-file save).
- Task texts follow `tasks.md` form (detail bullets, Done, Validation,
  `_Boundary_`, `_Depends_`, `_Requirements_`); counts 23/16/7 still correct.
- Numeric rule: a rule with a fixed default, floor, ceiling, stop conditions, a
  named checker and a `spec.json` record is reviewable before enforcement. The
  AGENTS.md sentence concerns `quality.toml` budgets; this is an operating
  timeout the Design calls "overridable, not a performance claim"
  (`design.md:456`). Approving the rule is adequate (judgement, not a rule
  lookup).

## Remaining findings

### Important

**R1. Task 4.3 can become unfinishable, and that blocks the task that removes
the cause.** Validation allows "up to three attempts, where an attempt that
ends at the chart stage before reopen is recorded as inconclusive"
(`:271-273`); Done needs a round trip that reaches reopen (`:266-268`); 4.4
depends on 4.3 (`:300`). A healthy round trip needs two chart acquisitions
under the unchanged 60 s limit. If all three attempts are inconclusive nothing
is said, and the only remedy for the chart limit is behind the unfinished task.
The "before" run can also end at the chart stage, which is likewise unstated.
Repair, one of: (a) state that after three inconclusive attempts the code, unit
proof and exit probe of 4.3 stand, the real reopen evidence is collected at the
end of 4.4, and 4.3 is checked only then; or (b) give 4.3 a real proof that
does not pass the chart stage (startup scenario, hold beyond the idle interval,
re-verify served assets, unchanged start timestamp, accepted client exit) and
leave the reopen proof to 4.4; or (c) state stop-and-return-to-owner. Say the
same for an inconclusive "before" run.

**R2. Five of the six real suites would not enforce the stricter rule.** A.6
sets only the flag, "whatever its status" (`:141-143`). The runtime tests judge
the deployment by `closed.status == "graceful" and not closed.survivors`
(`test_roundtrip_runtime.py:160`, `test_visual_runtime.py:128`; same pattern at
`test_sensitivity_runtime.py:118-119`, `test_interaction_runtime.py:215-216`,
`test_startup.py:105-106`) and do not check the registry's process findings.
A restarted container or a failed client exit would leave those suites green —
including the scenario 4.3 uses as its real proof. The file list limits
runtime-test changes to "the `Bounds(...)` values" (`:317`), and
`deployment-cleanup.json` is written by those tests, not by production code, so
"listed wherever that file is listed" (`:153-154`) names no owner.
Repair: add to task 4.3 and the file list that every owned-WSL runtime test
asserts `closed.accepted` and that all registry process findings are accepted;
say which code writes `deployment-continuity.json` and `compose.log`.

### Minor

- **N1.** A.2 keeps `startup_uncertain` until validation passes (`:119-122`).
  Today it clears before validation (`deployment.py:289-292`). A validation
  rejection would then always report the project as a survivor
  (`deployment.py:419-422`) even when its containers were confirmed removed.
  Repair: clear it when the service is observed running, as the cited helper
  does (`tests/gridcraft/test_browser.py:219-220`), or state and justify the
  stricter result.
- **N2.** The "before" run in 4.3 and the scope's "one real owned-WSL startup
  and cleanup" (`:90-91`) are not both in the task's Done/Validation text.
  Repair: name the startup/cleanup re-establishment in the task, or say the
  round trip covers it.
- **N3.** "Chart limit raised to 240 s for these runs only" (`:197-198`) has no
  stated mechanism or position. It needs part B's field first and a temporary
  test edit. Repair: say part B code precedes calibration, the 240 s is a
  temporary uncommitted edit of `test_visual_runtime.py` only (no environment
  or command-line override), and the record names the tree state.
- **N4.** The chart bound in force is not recorded in a full-journey run:
  `bounds` is recorded only in `startup.json` (`journey.py:198-209`). Repair:
  include the configured chart bound in `chart-<phase>-timing.json` and in the
  timeout entry.
- **N5.** The exit probe (`:131-138`) does not require recording the Docker and
  Compose versions, on which the outcome depends. Repair: add them.
- **N6.** The Design delta does not mention the three new evidence files.
  Repair: one sentence in the `close` or bounds insert, or state that evidence
  file names are not Design content here.

### FYI

- The chart finding still cites `("3.4","3.7","6.6")`
  (`chart_interactions.py:180`) while task 4.4 now maps 6.2 and not 6.6; the
  proposal does not say whether the tuple changes.
- Old `startup.json` records read back with `chart=120`, a value that was never
  in force for them.
- The schema-1 reducer path judges by status only (`contracts.py:369`); the
  flag has effect only for schema 2 records.
- With the client attached, the distribution's unrelated containers run for the
  whole lease; the proposal now records this for calibration (`:200-201`).

## Verified by reading versus inferred

Verified by reading: every item in "Verified by reading in this pass", the
disposition table and the line evidence in R1, R2, N1–N6. Inferred: that three
inconclusive attempts are likely on a loaded host (from today's retained runs,
not a measurement); Compose exit behaviour; that an attached client always
prevents the distribution from stopping.

## What this re-review does not establish

Unchanged from the first pass: LLOC figures are not independently confirmed; no
journal, WSL, Docker, host-load or browser observation was made; neither cause
nor either fix is established; no approval or authorization follows.

---

# Re-review after repair pass 2

Date: 2026-12-07. Mode: same reviewer role, fresh read of the rewritten proposal
(428 lines), read-only, no load. Only file reads and `grep` were used. The two
earlier records above are unchanged.

## Verdict

**PASS-WITH-FINDINGS — four Minor findings and FYI notes; no Critical or
Important finding.** R1 and R2 are repaired. This verdict covers the
consistency and soundness of the proposal text only. It is not owner approval,
and it establishes neither cause, neither fix, the exit probe, the calibration
nor budget fit.

## Disposition of pass-1 findings

| Finding | State | Evidence |
| --- | --- | --- |
| R1 | Repaired | A.12 (`:180-192`) gives task 4.3 a real proof that avoids the chart stage; 4.3 Done/Validation (`:304-317`) no longer needs the round trip; the round trip moved to 4.4 with return-to-owner (`:334-338`) |
| R2 | Repaired | A.8 (`:164-172`), task bullet (`:302-303`), file list (`:362-363`); writer of the two files named (`:159-162`) |
| N1 | Repaired in A.2, not in the task text (P1) | `:120-127` against `:297-298` |
| N2 | Repaired | `:310-311,315` — headless scenarios only, so the headed gate is respected (`test_startup.py:45` includes a `headed` case) |
| N3 | Repaired | `:230-234` |
| N4 | Repaired | `:203-213` |
| N5 | Repaired | `:143-144,312-313` |
| N6 | Repaired, wording not exact (P4) | `:280-283` |

## Verified by reading in this pass

- The hold scenario is implementable with the existing API and without a
  browser: `deployment.prepare` starts and verifies; `deployment.verify`
  (`deployment.py:170-191`) re-reads the served assets over HTTP from Windows
  with `httpx` and opens no WSL client; `deployment.close` ends the lease.
- 120 s is defensible against the retained evidence: the analysis places the
  distribution stop about 18–23 s after the last client
  (`root-cause-analysis.md:12,71-75`). It is shorter than a real journey lease
  (reopen about three minutes after start); the round trip in 4.4 covers that.
- Reading the start timestamp at closure does wake a stopped distribution, but
  the contract does not depend on that read alone: a stopped distribution
  implies the attached `wsl.exe` client ended, which A.6 detects separately
  (`:145-149`), and in the hold scenario the second asset verification runs
  before any WSL call.
- Control rule: on the pre-change code the second verification is expected to
  be refused; this doubles as the real failing-first run. Returning a clean
  control to the owner is sensible.
- Cross-references after renumbering: "sections A.7 and B.3" (`:282-283`)
  resolve to the evidence item and the success-timing item; the task texts use
  no item numbers; "rule in section B" (`:76`) holds.
- A.8 is correct about today's assertions (`test_startup.py:109`; pass-1 R2
  evidence) and excludes `test_lifecycle_runtime.py`, which uses an external
  deployment (`:30`). The registry exposes `findings` (`journey.py:63`).
- Task 4.4's enlarged Done is coherent: four suites, one at a time, fresh
  evidence, return-to-owner on failure, no bound beyond the rule.
- Status line and review record state both REJECT passes and claim nothing
  that has not happened (`:3-10,417-428`).

## Remaining findings

### Minor

- **P1. Task text contradicts A.2.** Task 4.3 says "keep startup uncertain
  until service validation" (`:297-298`); A.2 clears it when the container is
  observed running (`:120-124`). The task text is what lands in `tasks.md`.
  Repair: "keep startup uncertain until the container is observed running".
- **P2. The control and the hold proof can be confounded by another WSL
  client.** Any other session holding the Debian distribution (another agent's
  attached Compose, an open terminal) keeps it alive. The control would then
  show no refusal and be recorded as "evidence against cause 1" (`:186-189`),
  and the post-change run would pass for a reason other than the attached
  client. The October unknown is the same effect (`root-cause-analysis.md:87-88`).
  Repair: require `wsl.exe -l -v` to show Debian `Stopped` immediately before
  the control starts and record it; a control without that precondition is
  inconclusive, not evidence against; record the same state for the
  post-change run.
- **P3. The hold scenario's form is not stated.** Not said: whether it is a
  retained integration-marked test under `tests/browser_verification/` or a
  one-off run, and how the control observes a "changed start timestamp" when
  the pre-change code records none. Repair: name it as a retained
  integration-marked test without a browser; say the control is judged by the
  refused second verification (a timestamp read by the test itself is
  optional).
- **P4. The evidence-list Design item is not exact wording.** `:280-283` says
  "add … to the list of run evidence" without quoting it. The list is the
  sentence at `design.md:585-587` ("`manifest.json`, `findings.json`,
  sanitized diagnostics, screenshots, videos, fixture and
  `output/result.xlsx`"). Repair: quote that sentence and give the replacement.

### FYI

- A.2 cites `deployment.py:289-292` for where the flag is set and cleared
  today; it is set at `:287` and cleared at `:289`.
- Task 4.4 now carries the part A reopen evidence but maps no part A
  requirement (4.6, 7.3); the text says why, so this is a traceability nicety.
- The added accepted-finding assertions also run in `owned-linux` mode on
  Linux, since the tests choose the mode by platform (`test_startup.py:54`).
  Unit tests already assert `accepted` in both modes
  (`test_deployment.py:203`); real Linux behaviour is not shown.
- Pass-1 FYI items stand (finding requirement tuple, old `startup.json`
  default, schema-1 reducer).

## Verified by reading versus inferred

Verified by reading: the disposition table, the items under "Verified by
reading in this pass" and the line evidence in P1–P4. Inferred: that a second
WSL session keeps the distribution alive (general WSL behaviour, consistent
with the analysis, not observed here); Docker restart timing after a
distribution wake; that the hold scenario will behave on the real host as
described.

## What this re-review does not establish

LLOC figures remain unconfirmed by this reviewer. No journal, WSL, Docker,
host-load or browser observation was made. Whether the attached client exits
unforced with status 0 under this recipe, whether it keeps the distribution
alive in every case, whether either part restores any suite, and whether the
work fits the budget are all open and are assigned by the proposal to the exit
probe, the hold scenario, the calibration and the report after task 4.3. No
approval, acceptance or authorization follows from this record.
