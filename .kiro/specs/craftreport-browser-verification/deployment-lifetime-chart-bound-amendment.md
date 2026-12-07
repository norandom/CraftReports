# Owned WSL deployment lifetime and chart acquisition bound

Status: **owner-directed draft on 2026-12-07; two independent review passes
REJECT (seven, then two Important findings,
`deployment-lifetime-chart-bound-amendment-review.md`); third pass
PASS-WITH-FINDINGS, Minor and FYI only; the minor repairs were applied
afterwards and not re-reviewed; owner approved this text on 2026-12-07**. Its requirement, Design and task deltas were applied to `requirements.md`,
`design.md` and `tasks.md` on 2026-12-07 and it is recorded as
`deployment_lifetime_chart_bound_amendment` in `spec.json`. Approval
authorizes tasks 4.3 and 4.4 as specified, in that order, and stops after
them. No source or test was changed by the approval or its application.

## Trigger and evidence

After task 2.5 pinned this spec's acceptance to official tag `v0.7.0`, the six
real-browser suites were run headless on 2026-12-07. The release stage passed
in every run. Startup, interaction and (alone) visual passed; round trip,
sensitivity and packet failed intermittently at different stages. An analysis
of the retained evidence, without further runs, is recorded in
`artifacts/browser-verification/task-2.5/real-browser-2026-12-07/root-cause-analysis.md`.
It attributes the failures to two independent mechanisms. Neither was
introduced by task 2.5 or by the uncommitted task 5.1 edits. **Neither has been
reproduced or removed by experiment; both are supported by retained evidence
only.**

**Cause 1 — the owned WSL deployment does not outlive its own start command.**
`deployment.start` runs `docker compose ... up -d` through `wsl.exe`
(`scripts/browser_verification/deployment.py:268-288`). No WSL client stays
attached. The analysis reports, from the Debian journal of 2026-12-07 (query
not retained), 30 shutdown and cold-start cycles between 11:04 and 12:21. In
the two runs that reached reopen, the fresh context's navigation
(`browser.py:293`) was refused about half a second after the first context
closed (`navigation-unavailable` at readiness; retained
`reopen/<run>/startup-failed.png`). Cleanup still reported `graceful`; this
spec's recipe uses `restart: unless-stopped`
(`docs/deployment/gridcraft/compose.yaml:19`), which revives the container when
cleanup wakes the distribution. The same behavior was described on 2026-10-15
(`.kiro/specs/craftreport-reporting-facade/overnight-run-2026-10-15.md:306-313`).
A remedy exists only as a test helper for the GridCraft host tests
(`tests/gridcraft/test_browser.py`, `attached_compose`), which use a different
recipe with `restart: "no"` (`deploy/gridcraft-report/compose.yaml:21`). Not
established: why reopens passed in the October accepted runs.

**Cause 2 — one action bound covers the whole chart acquisition.** Today's
bounded units are:

| Unit | Code | Bound today |
| --- | --- | --- |
| One checkpoint observation (all its cell readbacks plus one capture) | `interactions.py:226-233` (`observe`) | one `bounds.action` |
| One dispatched interaction with a receipt (inside chart acquisition only `copy`) | `interactions.py:258-263`, `chart_interactions.py:148-155` | receipt deadline `start + bounds.action` |
| The whole chart acquisition (26 cell readbacks, about 14 captures, the dialog steps and the copy) | `chart_interactions.py:172` (`observe_chart`) | one `bounds.action` around everything, nested units included |

The runtime tests configure `action=60`. Observed on retained screenshot times:

| Runs | Seconds per cell | Chart acquisition | Outcome |
| --- | --- | --- | --- |
| 2026-10-15 accepted | 1.31–1.56 | 36–47 s | pass |
| 2026-12-07, passing | 1.67–2.02 | 50–59.6 s | pass |
| 2026-12-07, failing | 2.01–2.53 | 60.7–61.2 s | `interaction-unavailable` |

All eight chart-stage failures ended at the 60 s bound, including both packet
runs. Browser build, renderer, `chart_interactions.py` and `interactions.py`
are unchanged since October. That the host was slower is inferred (88–93 % CPU
when sampled after the runs); no load telemetry exists for the run windows. On
timeout the driver also marks the last recorded receipt `unresolved`
(`interactions.py:270-271`) although that interaction had completed, which
produced the "category-copy" label in earlier records.

## Authorized scope and stop

Authorize only, in this order:

- **A.** a run-owned attached client for the lifetime of an owned WSL
  deployment, with its acquisition, closure and evidence (task 4.3);
- **B.** a separately exposed bound for the chart acquisition stage, truthful
  timeout and timing evidence, and a calibration-derived test value under the
  rule in section B (task 4.4, after 4.3).

Reuse the existing `DeploymentState`, `DeploymentLease`, `ResourceRegistry`,
`CleanupFinding`, `Bounds`, `BrowserDriver` and `StageFinding`. Do not add a
process supervisor, a retry of interactions, a keep-alive service inside the
distribution, a second lifecycle model, or any line to `contracts.py`.

**This amendment changes accepted cleanup behavior, in the stricter direction
only.** An owned WSL run gains one mandatory process cleanup finding, and a
deployment whose container restarted or whose attached client ended during the
lease is no longer accepted although its final container state is clean. The
wording of Requirements 7.1 and 7.3 is unchanged; the change is recorded in
Design as stated below. Accepted evidence affected and to be re-established by
task 4.3: the owned-deployment unit tests of accepted tasks 2.2 and 4.2
(`tests/browser_verification/test_deployment.py`, including the startup command
and graceful-close assertions at `:190-203`) and one real owned-WSL startup and
cleanup. Their task records stay historical.

**Stop after task 4.4.** The bounded Linux headless authorization of task 5.1
(`profile-continuation-amendment.md`) is unchanged and not widened. This
amendment does not change any visual profile, baseline, fixture expectation,
semantic assertion or release selection; does not activate tasks 5.2, 6.1, 6.2
or 7; does not waive either mandatory profile or the headed
`MANUAL_VERIFY_REQUIRED` gate; and does not change any size or complexity
budget. No breadth-ledger change is needed.

## Proposed requirement delta

No requirement identifier is added or removed.

- **6.1** When a run starts, the Browser Verification workflow shall expose the
  configured readiness, action, chart-acquisition and cleanup bounds used by
  that run.
- **6.2, 7.1, 7.3**: wording unchanged. 7.1 already requires that directly
  launched deployment subprocess shutdown and observed exit are recorded. The
  stricter continuity rule under 7.3 is a Design change, listed below.

## A. Owned WSL deployment lifetime contract

1. In `owned-wsl` mode the Compose service is started by a run-owned client
   process that stays attached for the whole lease: the existing command
   without `-d`, launched through the retained-`Popen` boundary the Design
   already requires for directly launched subprocesses. `owned-linux` and
   external deployments are unchanged.
2. The client is registered as an owned resource before launch. Start is
   `startup_uncertain` from launch until the service's container is observed
   running, as it is today around the start command
   (`deployment.py:289-292`); it is then cleared, so a later validation
   rejection reports exactly what the existing close finds. Start is complete
   on the existing service validation, not on a command returning. The wait for
   the running container and for validation is bounded by the existing
   readiness deadline.
3. A client that exits, or an interruption or cancellation that arrives, before
   validation completes is a failed, non-acquired start. Containers and
   networks the client already created are closed through the existing exact-ID
   path; anything that cannot be confirmed closed is a survivor.
4. Closure order: stop the exact owned containers and networks as today, then
   observe the attached client's own exit within the cleanup bound, without
   force. Acceptance needs exit status 0 under the existing rule
   (`contracts.py:277-284`).
5. **Assumption to be probed first.** That an attached Compose client returns
   by itself with status 0 after its container is stopped externally is
   established only for the GridCraft recipe (`restart: "no"`), not for this
   spec's recipe (`restart: unless-stopped`). The first step of task 4.3 is a
   recorded real probe of exactly that with this spec's recipe. If the client
   does not exit with status 0 unforced within the cleanup bound, **stop and
   return to the owner**; do not add force, do not change the recipe and do not
   override its restart policy on this amendment's authority. The probe record
   includes the Docker and Compose versions.
6. Continuity: record the owned container's start timestamp at acquisition and
   again at closure, before stopping it. A changed timestamp, a missing
   container, or a client that ended during the lease sets the existing
   `unexpected_disconnect` flag on the deployment cleanup finding, which makes
   it unaccepted whatever its status.
7. Evidence, without touching `contracts.py`:
   - the attached client is its own `CleanupFinding` with the existing
     `resource_kind="process"`, `native_pid`, `exit_status`,
     `mechanism="observed-exit"` and the existing start, deadline and finish
     fields;
   - `deployment-continuity.json` in the run directory: container ID, both
     start timestamps, client launch and exit times;
   - `compose.log` in the run directory: the client's output, file-backed and
     truncated to its last 64 KiB;
   - both files are written by the production deployment code
     (`deployment.py`, at closure) into the run directory, where the packet
     already hashes every retained file; `deployment-cleanup.json` stays
     written by the tests as today.
   No host shell text, credentials or data of other projects are recorded.
8. **Enforcement in the real suites.** Today the owned-WSL runtime tests judge
   the deployment by `status == "graceful"` and no survivors and do not check
   process findings, so the stricter rule would not fail them. Every
   owned-WSL real-browser test (`test_startup.py`, `test_interaction_runtime.py`,
   `test_visual_runtime.py`, `test_roundtrip_runtime.py`,
   `test_sensitivity_runtime.py`, `test_packet_runtime.py`) must additionally
   assert that the deployment cleanup finding is `accepted` and that every
   process finding in the run's registry, including the attached client's, is
   `accepted`. This adds assertions; it removes none.
9. The client holds only this run's project. It never stops, restarts or
   inspects containers of another project in the same distribution.
10. Declared limitation: if the Python process is killed, the attached client
    and its container can be orphaned. They stay identifiable by the unique
    project name and run label; this amendment adds no recovery for that case.
11. A journey stage that finds the origin refusing connections keeps its
    existing finding; the continuity evidence identifies the cause.
12. **Real proof that does not depend on the chart stage.** Task 4.3 is proved
    on the real host by a hold scenario: start the owned WSL deployment, verify
    the served assets, keep the lease idle for at least 120 s with no other WSL
    client opened by the run, verify the served assets again, then close. It
    passes when the second verification succeeds, the container start
    timestamp is unchanged and the deployment and client findings are
    accepted. It is a retained integration-marked test without a browser. The
    same scenario run on the code before the change is the control and the
    failing-first run: it is judged by the second asset verification, which is
    expected to be refused. Precondition for both runs: `wsl.exe -l -v` shows
    the Debian distribution `Stopped` immediately before the run, and that
    state is recorded, because any other open WSL session keeps the
    distribution alive. A control without that precondition is inconclusive
    and repeated. A valid control whose second verification succeeds is
    recorded as evidence against cause 1 and returned to the owner before the
    change is kept. The full round trip
    with a fresh-context reopen is real evidence for part A as well, but it
    passes through two chart acquisitions; it is collected at the end of task
    4.4 and does not gate task 4.3.

## B. Chart acquisition bound contract

1. `Bounds` (in `config.py`) gains one field, `chart`, for the chart
   acquisition stage. `observe_chart` uses it instead of the action bound for
   the outer limit. Nothing else about bounding changes: a checkpoint
   observation stays limited by one action bound (`interactions.py:227`) and a
   dispatched interaction keeps its receipt deadline. The new field is exposed
   with the other bounds (Requirement 6.1) through the existing recorded
   `bounds` value; older retained records without it read with the default.
2. On a chart-stage timeout the finding stays `unresolved`. Its existing
   `observed` texts gain one entry with the chart bound in force, elapsed time,
   the number of completed readbacks and captures, and the name of the pending
   step. Only a receipt
   that was still pending is marked `unresolved`; a completed receipt keeps its
   status. The last known target stays in the finding as today.
3. On success, the chart bound in force, elapsed time and seconds per cell are
   written to a `chart-<phase>-timing.json` file beside the existing chart
   observation file, so the bound and any slowdown stay visible when the stage
   passes (the `bounds` value itself is otherwise recorded only in
   `startup.json`).
4. No interaction is retried or replayed and no semantic or visual assertion
   changes. The deliberate disconnected-edit challenge must still be rejected
   at `edit`.
5. **Numeric rule (the owner approves this rule, not a fixed test value).**
   - Default `chart` bound: **120 s**. The action default and the runtime
     tests' `action=60` are unchanged.
   - Runtime tests' `chart` value: twice the slowest of the calibration
     acquisitions, rounded up to the next 10 s, with a floor of **120 s** and a
     ceiling of **240 s**.
   - If the rule would exceed 240 s, or an acquisition takes 1.7 s per cell or
     more with host CPU below 30 %, stop: record the slowdown as an open
     finding and return to the owner. The bound is not raised to hide it.
     Owner ruling, 2026-12-07 (after the first calibration run tripped this
     condition): "per cell" means the median gap between consecutive cell
     readbacks, the cadence used by the root-cause analysis; chart time divided
     by the number of readbacks is recorded alongside it but does not decide
     the condition.
   - Reference from retained data: slowest passing acquisition 59.6 s gives
     120 s.
6. **Calibration procedure (part of task 4.4, after task 4.3).** Three
   consecutive runs of `test_visual_runtime.py`, one at a time, with the
   attached client of part A and the new `chart` field of part B in place. The
   240 s limit for these runs is set by a temporary, uncommitted edit of the
   `Bounds(...)` value in `test_visual_runtime.py`, reverted afterwards and
   recorded in the calibration record; no environment variable or
   command-line override of bounds is added. No other test or agent process runs; host CPU averaged over
   the 60 s before each run and the container list of the distribution are
   recorded. Unrelated containers of the distribution are left as they are and
   recorded, because acceptance runs meet the same condition. The calibration
   record (three durations, cadences, load, containers, resulting value) is
   retained under `artifacts/browser-verification/task-4.4/calibration/`,
   checked by the independent reviewer of task 4.4 against this rule, and its
   resulting value is recorded in `spec.json`. Calibration runs are not
   acceptance evidence.
7. Out of scope, recorded as an open observation for task 6.1: the suggested
   action default of 20 s is below what an eleven-cell checkpoint needed on
   this host on 2026-12-07 (about 18–28 s).

## Design delta (exact wording, applied only after approval)

- Requirements Traceability row `| 6.1, 6.2 | Bounds and unresolved actions |
  Values, Journey | RunConfig/StageFinding | Timeout |`: summary becomes
  `Bounds including chart acquisition, and unresolved actions`.
- Requirements Traceability row `| 7.1, 7.2, 7.3 | Owned cleanup including
  failure | ...`: summary becomes `Owned cleanup including failure, attached
  client exit and deployment continuity`.
- `prepare` contract: after "No container adoption." insert: `In owned-wsl mode
  the Compose client stays attached and run-owned for the whole lease; start
  completes on service validation, and a client exit before validation is a
  failed start.`
- `close` contract: after "verify no owned container remains." insert: `In
  owned-wsl mode, compare the owned container's start timestamp with the one
  recorded at acquisition before stopping it, then observe the attached
  client's own unforced exit. A changed timestamp, a missing container or an
  earlier client exit is an unexpected disconnection of the deployment.`
- Bounds sentence "Configured positive readiness/action/cleanup bounds are
  recorded; suggested CLI defaults are 90/20/30 seconds, overridable, not a
  performance claim." becomes: `Configured positive readiness/action/chart
  acquisition/cleanup bounds are recorded; suggested CLI defaults are
  90/20/120/30 seconds, overridable, not a performance claim. The chart
  acquisition bound limits the whole chart observation; each checkpoint
  observation inside it stays limited by the action bound.` The following
  sentence "Per-stage deadlines include awaited effects; timeout after possible
  input is `unresolved`." is unchanged.
- Cleanup contract sentence "Explicitly distinguish expected disconnect caused
  by owned browser close from unexpected earlier disconnect; disconnection
  alone proves neither closure nor native process exit.": append `For an owned
  deployment, unexpected disconnection also covers a container restart or an
  attached-client exit during the lease.`
- Data Models `RunConfig` row: `bounds` becomes `bounds (readiness, action,
  chart acquisition, cleanup)`.
- Evidence description: the sentence "Run directories are append-only
  identities under ignored `artifacts/browser-verification/<run-id>/`:
  `manifest.json`, `findings.json`, sanitized diagnostics, screenshots, videos,
  fixture and `output/result.xlsx`." becomes: `Run directories are append-only
  identities under ignored artifacts/browser-verification/<run-id>/:
  manifest.json, findings.json, sanitized diagnostics, screenshots, videos,
  fixture, output/result.xlsx, and for owned-wsl runs
  deployment-continuity.json and compose.log, and for chart observations
  chart-<phase>-timing.json.` Their contents are stated in sections A.7 and
  B.3.

Component boundaries and all other contracts stay as approved.

## Task delta (exact text, applied only after approval)

Add to group 4, after 4.2:

```
- [ ] 4.3 Keep the owned WSL deployment alive with a run-owned attached client
  - Apply deployment-lifetime-chart-bound-amendment.md part A. First run and
    record the real exit probe with this spec's recipe; if the attached client
    does not exit unforced with status 0 after its container is stopped, stop
    and return to the owner.
  - Start the owned WSL service through an attached, registered client; keep
    startup uncertain until the container is observed running; complete start
    on service validation; close containers and networks,
    then observe the client's own exit. Record container start timestamps at
    acquisition and closure and set unexpected disconnect on a restart, a
    missing container or an early client exit. Add no line to contracts.py.
  - Make every owned-WSL real-browser test assert an accepted deployment
    cleanup finding and accepted process findings, adding assertions only.
  - Done when unit tests with a controlled process double prove registration
    before launch, failed start on early exit or interruption with created
    containers closed, closure order, forced/timeout failure and continuity
    detection; the affected accepted deployment unit tests are updated without
    weakening them; the real hold scenario (idle lease of at least 120 s,
    assets verified before and after) passes with an unchanged container start
    timestamp and accepted deployment and client findings; and the headless
    startup suite passes with the added assertions.
  - Validation: failing tests first; exit probe record with Docker and Compose
    versions; the hold scenario once on the code before the change as control
    (a control that shows no refusal and no restart is returned to the owner)
    and once after it; test_startup.py headless scenarios; evidence under
    artifacts/browser-verification/task-4.3/; canonical fast checks. The
    fresh-context round trip is collected in task 4.4, not here.
  - Commit as its own change, separate from uncommitted task 5.1 edits in the
    same files.
  - _Boundary: Deployment and lifecycle cleanup_
  - _Depends: 4.2_
  - _Requirements: 1.4, 2.2, 7.1, 7.3_

- [ ] 4.4 Give chart acquisition its own exposed bound and timing evidence
  - Apply deployment-lifetime-chart-bound-amendment.md part B. Add the chart
    bound, use it for the chart acquisition limit only, record elapsed time,
    completed counts and the pending step on timeout, never mark a completed
    receipt unresolved, and write timing on success.
  - Run the calibration procedure with the attached client in place, retain its
    record, derive the runtime tests' value by the approved rule and stop for
    the owner if the rule's ceiling or cadence condition is hit.
  - Done when unit tests prove the chart bound independently of the action
    bound, the timeout and success timing evidence, the unchanged challenge
    rejection at edit and exposure of the new bound; and the visual, round
    trip, sensitivity and packet suites each pass once, one at a time, with
    recorded cadence, including a fresh-context reopen with an unchanged
    container start timestamp. If a suite still fails, record the stage and
    return to the owner; do not raise bounds beyond the rule.
  - Validation: failing tests first; calibration record reviewed against the
    rule; the four suites with fresh evidence folders under
    artifacts/browser-verification/task-4.4/; canonical fast checks.
  - Commit as its own change, separate from uncommitted task 5.1 edits in the
    same files.
  - _Boundary: BrowserDriver chart observation and run configuration_
  - _Depends: 4.3_
  - _Requirements: 3.4, 3.7, 6.1, 6.2_
```

Task 5.1: add `4.3, 4.4` to its `_Depends_`; text, authorization and stop are
otherwise unchanged. Task 6.1: add one detail bullet, `Describe the attached
owned-WSL client and the chart acquisition bound in the recipe and quickstart,
and review the suggested action default against observed checkpoint times.`
Accepted tasks keep their records.

Counts after approval: **23 executable tasks, 16 accepted, 7 pending**
(currently 21/16/5).

Files: `scripts/browser_verification/deployment.py`, `process.py` and, only as
needed for registration and closure, `lifecycle.py` or `journey.py`;
`config.py`, `chart_interactions.py`, `interactions.py`; tests under
`tests/browser_verification/` including `test_deployment.py` and
`test_contracts.py` (bounds); in the six real-browser test files the added
accepted-finding assertions (task 4.3) and the `Bounds(...)` values (task 4.4).
GridCraft's own harness (`tests/gridcraft/test_browser.py`) is not changed.

## Budgets and delivery limits

Recorded 2026-12-07 from `scripts/check_quality.py`: browser-verification
production source is 3,189/3,400 LLOC on the committed tree and 3,227 with the
uncommitted task 5.1 work. Module sizes with that work: `deployment.py` 264,
`interactions.py` 285, `journey.py` 287, `contracts.py` 300, `browser.py` 277,
`chart_interactions.py` 109, `process.py` 106, `config.py` 74 (limit 300).

Estimate, not an allocation: part A 40–70 LLOC, part B 20–35 LLOC. Arithmetic:
3,227 + 60 to 105 = 3,287 to 3,332, leaving 68 to 113 LLOC for everything still
pending in task 5.1 and later, while the Design's own forecast already stands 3
LLOC above the cap. **An overrun of the 3,400 aggregate before the spec
completes is therefore likely.** `interactions.py`, `journey.py` and
`contracts.py` have little or no room, so placement is planned before coding.

The aggregate, the local **50 function / 300 module / McCabe 10** limits and
every other limit remain unchanged. No waiver, relocation into another
capability, numeric budget increase or weakened assertion is authorized. Task
4.3 proceeds inside the current cap. After task 4.3 the measured total is
reported to the owner with a forecast; if task 4.4 or the remaining task 5.1
work cannot fit, work stops and a separately reviewed budget correction is
obtained first.

## Consistency with other records

- `craftreport-gridcraft-web-reports` is not exposed to either cause: its
  harness keeps an attached client and its driver bounds each read separately.
  Its approved `design.md` and `tasks.md` mention an unresolved
  "chart-before/category-copy" problem of this spec's driver; changing that
  wording needs that spec's own process and is not done here.
- This spec's task 2.5 implementation note records the unstable suites as
  undetermined; once the causes are confirmed it should cite this amendment.
- `docs/gridcraft-setup.md` describes attached and detached starts for
  adopters; it is aligned in task 6.1, not here.
- Original review hashes and task counts in `spec.json` remain historical.
  After approval, add a separate record with the review reference, new UTF-8/LF
  normalized snapshot hashes, the 23/16/7 counts, authorized tasks 4.3 and 4.4,
  the stop, and later the calibration result; leave the task 5.1 authorization
  record unchanged.

## Not established

- Neither cause has been reproduced or removed by experiment.
- Whether an attached client prevents the distribution from stopping in every
  case, and whether it exits unforced with status 0 under this spec's recipe.
- Why October reopens passed, and why the host is slower than in October.
- Whether part A alone restores the round-trip, sensitivity recovery and packet
  suites, or whether further causes appear once reopen is reached.
- The journal query behind the 30 cycles was not retained.
- Budget fit.

## Review record

- Owner direction: draft an amendment for both fixes, 2026-12-07. Owner approval of this text: **GIVEN on 2026-12-07**.
- Independent proposal review, first pass: **REJECT**, seven Important findings
  (`deployment-lifetime-chart-bound-amendment-review.md`). Re-review after
  repair pass 1: **REJECT**, two Important findings (task 4.3 could become
  unfinishable; the real suites would not enforce the stricter rule). Re-review
  after repair pass 2: **PASS-WITH-FINDINGS**, Minor and FYI only. The four
  Minor repairs (task text aligned with A.2, distribution-stopped precondition
  for the hold scenario and its control, the scenario's form, exact wording for
  the evidence sentence) were applied afterwards and not re-reviewed.
- Exit probe and calibration record: **NOT YET COLLECTED** (parts of tasks 4.3
  and 4.4).
- Implementation, tests and acceptance: **NOT ESTABLISHED** by this document.
