# Handover — 2026-12-08

Written at the end of the Claude Code sessions of 2026-11-30 to 2026-12-08, for
continuing on a different PC. It replaces the handover of 2026-11-06.
Everything described here is committed and pushed to `origin/main`; nothing
needed for the work remains only on the old workstation except the full
evidence folder (see "Evidence").

## State of `main`

The project uses `main` only (no branches; releases are tagged). Commits of
these sessions, oldest first:

| Commit | What |
| --- | --- |
| `118c135` | specs: GridCraft v0.7.0 explicit-tag pin, task 12 evidence split |
| `51f297f` | browser-verification task 2.5: tagged release resolver, v0.7.0 pin — accepted |
| `650ab00` | specs: deployment-lifetime/chart-bound and video-decode amendments |
| `f45bd96` | specs: budget calibration to 3,900 LLOC, gate task 4.6 |
| `e9e41da` | browser-verification task 4.3: attached WSL client — accepted |
| `974fafa` | gate task 4.6: 3,900 LLOC enforced — accepted |
| `85e3fd6` | specs: 3,900 wording in design and steering |
| `a31d9cf` | browser-verification task 4.5: video decode transfer — accepted |
| `c024ff2` | specs: task 4.4 calibration status, per-cell ruling |
| `4052fc9` | **wip** browser-verification task 4.4 — not reviewed, not accepted |
| `eb44949` | **wip** browser-verification task 5.1 — not accepted |
| `0468f0a` | **wip** GridCraft task 12 — not accepted |
| `dd32fec` | owner's API title/description/docs URLs and `/swagger` redirect |
| later | test rounding fix, agent tooling and spec documents, evidence records, this handover |

**The three `wip` commits were made only to move the work between machines.**
They passed the commit hook (lint, strict typing, budgets, unit tests) but are
not accepted work: their task checkboxes stay open, and each still needs its
remaining steps and an independent review as described below. Before this move,
unaccepted work was deliberately kept uncommitted.

Accepted so far: browser verification 19 of 25 tasks; GridCraft web reports
tasks 1–11 and 12.0 (task 12 and items 12.1–12.5 open).

## Working rules set by the owner

- Implementation tasks go to Opus subagents at high or xhigh effort. Every task
  gets a fresh-context independent review before it is accepted.
- Open decisions are offered as menu choices with a recommendation.
- No branches. Commit on `main`. Push only when the owner asks.
- Follow `AGENTS.md`: Kiro phases, steering in `.kiro/steering/`, real
  external-effect evidence for acceptance, headless only for unattended runs
  (headed scenarios stay `MANUAL_VERIFY_REQUIRED`).
- Never bypass the pre-commit hook. It checks the whole tree; with a clean tree
  an ordinary commit works. Only when unrelated uncommitted work is present does
  a partial commit need the temporary-stash method (stage exactly the commit,
  back up changed and untracked files, `git stash push --keep-index
  --include-untracked`, commit, restore, verify, drop) — one commit per stash.

## First steps on the new PC

1. Clone or pull `main`. Install the toolchain: `uv` (the project pins Python
   `>=3.12,<3.13`; `uv sync --frozen`), the pinned Playwright Chromium
   (`uv run --frozen playwright install chromium`), pre-commit hooks
   (`uv run --frozen pre-commit install`), WSL 2 with a **Debian** distribution
   and Docker inside it, and the GitHub CLI if upstream release checks are
   wanted. The owner's workstation rules put caches and build output under
   `D:\BuildArtifacts`; adapt them to the new machine.
2. Run `uv.exe run --frozen python scripts/check.py --fast`. Expected: all
   stages pass (about 2,340 tests). The kernel packaging tests install locked
   dependencies offline from the uv cache; on a fresh cache they fail with
   "Network connectivity is disabled" until the cache is warmed once by syncing
   the locked export online (`uv export --frozen --no-dev --no-emit-project
   -o pylock.toml`, then `uv pip sync` into a scratch venv).
3. Known flake: `tests/gridcraft/test_gridcraft_host_lifecycle.py` has two
   `child.wait(timeout=5)` waits (lines 245 and 257) that time out under load
   and fail the hook; retrying passes. The owner approved fixing it (item 2
   below).
4. Real-browser tests need the official GridCraft `v0.7.0` web archive
   (resolved by tag, SHA-256
   `ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27`); the
   first run downloads it into `artifacts/browser-verification/cache`.
5. The Claude Code project memory (owner preferences above) lives on the old PC
   under the user profile and does not travel; this file repeats what matters.

## Work queue, in the order the owner chose

### 1. Finish browser-verification task 4.4 (chart acquisition bound)

Spec: `.kiro/specs/craftreport-browser-verification/tasks.md` task 4.4 and
`deployment-lifetime-chart-bound-amendment.md` part B. Code and unit tests are
in `4052fc9` (not independently reviewed).

- **Recalibrate on the new PC** (owner decision): the old PC's numbers do not
  transfer. Procedure: three consecutive runs of
  `tests/browser_verification/test_visual_runtime.py` (`-m integration`,
  headless, one at a time) with a temporary, uncommitted `chart=240` in its
  `Bounds(...)`; record host CPU averaged over the 60 s before each run and the
  distribution's container list after each run.
- Rule: runtime tests' chart value = 2 × slowest acquisition, rounded up to the
  next 10 s, floor 120 s, ceiling 240 s. Stop and return to the owner if the
  rule would exceed 240 s, or if the **median gap between cell readbacks** is
  1.7 s or more with host CPU below 30 %.
- History from the old PC: charts took 49–68 s with a median readback gap of
  1.68–2.29 s at low CPU, with and without six unrelated containers in the
  distribution; October's accepted runs were 1.31–1.56 s. The stop condition
  was met there and the cause was never found. It is only reopened if the new
  PC is slow too.
- Then set the value in the runtime tests, run the four real suites one at a
  time (visual, round trip, sensitivity, packet) with fresh evidence folders
  under `artifacts/browser-verification/task-4.4/`, get an independent review
  of code and evidence, mark the task and record the calibration result in
  `spec.json`.

### 2. Fix the flaky host-lifecycle test

Give the two 5-second child waits in
`tests/gridcraft/test_gridcraft_host_lifecycle.py` a robust bound without
changing what the tests assert. Small separate commit after a quick review.

### 3. GridCraft export journey, next pass (task 12)

Spec: `.kiro/specs/craftreport-gridcraft-web-reports/tasks.md` task 12 and
items 12.1–12.5; plan in
`.kiro/evidence-records/gridcraft/task-12/export-journey-plan.md`. Code in
`0468f0a`.

- Done and reviewed per pass, but unaccepted: 12.1 (tag pin in the three
  real-browser tests, they passed on the old PC), 12.2, 12.3, 12.4 (export
  discovers as `untested`), 12.5, the S1 bootstrap fix, the `type_cell` driver
  fix, and the first journey slice (`tests/gridcraft/test_export_journey.py`):
  on the old PC a draft export through the composed facade completed every
  journey step; only the video check failed, which task 4.5 has since fixed.
- Next pass, as ruled by the owner: report a **partial effect** and keep the
  failed observation when bootstrap fails the plan comparison (M2); **list
  every stubbed part** (allow-all authorization, capability check, health,
  handoffs, dummy upstream providers) in the evidence instead of calling it the
  real composed execution (M3); fix the self-referential summary check and tie
  published-equals-staged to the save-candidate file (M4, M5); keep pytest logs
  for every real run (M6); add MCP parity, the newer-publication-during-export
  step and the validated case.
- Then item 12.4's switch to `supported` in the same reviewed unit as a passing
  final run on the final source, and a review of task 12 as one unit.
- Open owner dispositions: R4 (facts record the configured principal, not the
  invoking one), R5 (a stored fact's digest is not recomputed on read), S2 (the
  plan comparison is displayed text of owned cells only), S3 (a `failed`
  document stays blocked until task 13 adds reconcile).
- One export does about 490 cell reads; on the old PC it took about 13 minutes.
  Bounds in the journey test were calibrated there and need re-checking.

### 4. Remaining browser verification

Task 5.1 (code in `eb44949`): Linux headless profile acceptance; the visible
Windows profile stays `MANUAL_VERIFY_REQUIRED`. After its Linux acceptance,
**re-forecast the budget** with the method of
`second-budget-calibration-proposal.md` and report it; stop before exceeding
3,900 LLOC. Then tasks 5.2, 6.1 (recipe and quickstart, must describe the
release pin, the attached client and the chart bound), 6.2 and 7.

Budget state: browser verification about 3,458 of 3,900 LLOC. Modules near the
300-LLOC limit: `contracts.py` 300, `browser.py` 295, `deployment.py` 295,
`evidence.py` 294, `journey.py` 287, `interactions.py` 285. GridCraft: about
2,400 of 2,600; `artifacts.py` 296, `app_values.py` 293, `operations.py` 290.

## Things learned that are easy to trip over

- WSL stops an idle distribution. A detached `docker compose up -d` deployment
  dies with it; task 4.3 keeps a client attached for the lease. A `wsl.exe`
  call wakes the distribution and auto-starts every container with a restart
  policy in it.
- The whole-scope hook hides uncommitted tracked changes but not untracked
  files; untracked tests of uncommitted code make it fail.
- Recordings above about 78 MB could not be decoded before task 4.5.
- The production GridCraft driver first met a real page on 2026-12-07; tasks
  7–11 were accepted on fake pages. Expect further driver findings in real
  runs.

## Evidence

`artifacts/` is git-ignored and stayed on the old PC. Text copies of the
records the specs cite (independent reviews, journey plan, root-cause analysis,
calibration summaries, video-decode reproduction) are in
`.kiro/evidence-records/`, mirroring the `artifacts/` paths. Screenshots,
videos, run folders and logs were not copied; evidence that depends on them has
to be reproduced on the new PC.

## Where the records are

- GridCraft: `.kiro/specs/craftreport-gridcraft-web-reports/` — `tasks.md`
  Implementation Notes carry the dated status entries.
- Browser verification: `.kiro/specs/craftreport-browser-verification/` —
  `tasks.md` Implementation Notes, the amendments and their `-review.md` files,
  `spec.json` records.
- Steering: `.kiro/steering/` (tech, testing, engineering, overview, roadmap).
- Agent skills used by reviews and debugging: `.agents/skills/kiro-*`.
