# Handover — 2026-12-11 (evening, session clear)

Written at the end of the OpenCode continuation session of 2026-12-10/11,
for a session clear. It carries forward the 2026-12-08 evening handover
(earlier versions are in git history around `8f10b7b` and `5819eb9`).
Everything is committed and pushed through `d41b9d2`: the working tree is
clean and `origin/main` is in sync. See "State".

## Environment (this PC)

- Native Ubuntu 26.04, kernel 7.3, 14 cores, no Windows, no WSL. Docker 29.10
  and Compose 5.8 run natively; deployments use mode `owned-linux`.
- Toolchain installed: `uv sync --frozen`, Playwright Chromium 1248, pre-commit
  hook. Spec text says `uv.exe`; here it is `uv run --frozen ...`.
- Git identity is set repo-locally to match the history (no global identity on
  this PC).
- `uv run --frozen python scripts/check.py --fast` passes (about 2 min; last
  run 2,339 passed, 6 skipped, 243 subtests). It ran green at every commit of
  this cycle.
- The machine is shared. Another project (QOpenBB `pipeline` pytest and mutation
  jobs, plus three `qopenbb-*` containers that must never be touched) often
  loads it to a load average of 20–40 and can clamp CPUs at 800 MHz (governor
  `powersave`; cause unknown). **Check `uptime` and `grep MHz /proc/cpuinfo`
  before any timing-sensitive real run**; timing failures under load are not
  findings about the code. Load alone is not the killer — the Dec 11 runs
  passed at load ~17 with cores at 2400 MHz — but the clamp is.
- Large files are blocked from whole-file reads by an mmhmem hook; read them in
  ranges under 150 lines.
- Browser runs stay strictly serialized (owner preference, mmhmem observation
  #103): one suite at a time, at most two concurrent contexts (only the
  roundtrip fresh-reopen proof), and verify zero Playwright processes and zero
  `craftreport-*` containers after every run.

## Owner decisions of 2026-12-10/11 (menu answers)

1. **Fresh full 5.1 acceptance sweep** — all seven suites re-run on the frozen
   source rather than reusing the Dec 8 passes.
2. **Visible journey kept pending** — 5.1 stays unchecked; it is
   MANUAL_VERIFY_REQUIRED on any host, waiting for an explicit owner request.
3. **Push, then continue 5.2** — and after 5.2, **stop at a clean boundary**.
4. **Queue order after 6.1: finish browser-verification** (6.2, then 7),
   then GridCraft 12, then snapshot 6.2/6.3 and report-model packs.
5. **Dependabot alerts left for now** — the 100 pre-existing alerts
   (6 critical, 28 high, 36 moderate, 30 low) get a dedicated triage after
   `v0.1.0`, not before it.

The 2026-12-08 decisions remain in force: one OS-independent headless profile
(no per-OS tests; OS string recorded, never compared), task 4.4's cadence
acceptance and chart = 240 s, fewer/shorter serialized browser runs, the two
OS-agnostic amendments (no Windows machine is needed anywhere in the first
release), tag `v0.1.0` + `CHANGELOG.md` only at first-release acceptance, and
push only when the owner asks (each cycle's push was menu-authorized).

## Working rules (unchanged)

- Implementation goes to subagents at high effort. Every task gets a
  fresh-context independent review (`.agents/skills/kiro-review`) before
  acceptance. RED-first for code changes; mutation-check coverage claims.
- No branches; commit on `main`; push only when the owner asks. Never bypass
  the pre-commit hook. With unrelated uncommitted work present, a partial
  commit needs the temporary-stash method, one commit per stash.
- Automated browser runs stay headless; visible-window checks stay
  MANUAL_VERIFY_REQUIRED.

## State (2026-12-11 evening)

This cycle's commits (all pushed):

- `8d5c599` — task 5.1 unattended acceptance records + the budget re-forecast.
- `3cf0e71` — the I1 dead-transport bounds fix (review: rejected first round,
  approved repair pass).
- `bcbae04` — handover touch-up for the push.
- `d41b9d2` — task 5.2 accepted, with the S3/S4/S1 cleanups folded in.

Browser-verification stands at **21 of 25 executable tasks accepted**:
5.1 is unchecked solely for the visible journey (its unattended acceptance
is complete and reviewed); 5.2 is accepted; 6.1, 6.2 and 7 remain.

- **5.1 unattended acceptance**: seven suites green on the frozen source,
  evidence with host gates under `artifacts/browser-verification/task-5.1/
  acceptance/` (summary.txt); review APPROVED at
  `artifacts/browser-verification/task-5.1/independent-review.md`. The
  `[headed]` startup scenario is environment-blocked on this display-less
  host (readiness rejects at grid-input) and is deselected there with its
  honest failure record retained.
- **Incident (recorded, non-blocking)**: the first interaction attempt hung
  ~16 h — the browser/node driver died mid-journey and an unprotected await
  bypassed the 60 s bounds; the owned compose lease had to be removed
  manually (only that project; qopenbb untouched). Evidence:
  `task-5.1/acceptance/interaction/3a41400b-…`; mmhmem observation #113.
- **I1 fix** (`3cf0e71`): `protected` gained an optional deadline watchdog
  (caller cancellation cannot interrupt a dead-transport await — only a hard
  deadline can); `navigate`'s poll is deadline- and per-screenshot-bounded
  (`poll_selection`); `VideoServer.close` bounds `wait_closed`;
  `browser.close` converts a watchdog trip into the settled findings and
  `BrowserState.finalize_abandoned` guards the journey's force second close.
  Regression tests fail in ~5 s, never hang. Review with both rounds:
  `artifacts/browser-verification/task-5.1/dead-transport-bounds/
  independent-review.md`.
- **5.2 accepted** (`d41b9d2`): the failure paths retain honest results —
  fresh startup/roundtrip/sensitivity runs plus the audit matrix in
  `artifacts/browser-verification/task-5.2/acceptance/summary.txt`; review
  APPROVED at `artifacts/browser-verification/task-5.2/independent-review.md`.
  S3 (the force close after an abandoned finalize contributes no findings;
  the packet back-fill stays the late-finding source), S4
  (`next_context` resets `finalize_abandoned`) and S1 (a
  `document-title-mismatch` fault now drives the title check,
  mutation-verified) are all in.
- **Budget**: measured **3,478/3,900** (modules: interactions 289/300,
  evidence 295/300, browser 285/300, lifecycle 148/300, contracts at the
  300 cap); re-forecast **3,549–3,763** — under the cap, recorded in
  `spec.json` `second_budget_calibration.reforecast_result` and reported to
  the owner. No stop required.
- The flaky `test_video_transfer.py` fix (`4fc14ea`, 2026-12-08) held: no
  recurrence across the cycle's many suite runs.

## Next steps, in order

1. **Browser 6.1 (P) — the executable adopter recipe and feature quickstart**
   (`tasks.md` group 6). Expose the same Journey through the ordinary Python
   CLI (`scripts/examples/verify_gridcraft_browser.py`): owned WSL/Linux and
   explicit external-target options, finite bounds, a visible local default
   for human runs (automation stays headless), the approved explicit release
   pin explained, the attached owned client and chart bound documented, and
   the suggested action default reviewed against observed checkpoint times.
   Deliver the COBESY-structured quickstart under `docs/quickstarts/`
   (`Quickstart_How_to_<task>.md` from `_template.md`, linked from the index)
   and align `docs/gridcraft-setup.md` upgrade guidance with the pin. Done
   when a clean-checkout adopter follows the guide, runs the real example,
   inspects file/video/evidence and observes owned cleanup — no AI, private
   packs or sibling dependencies. The `documentation.md` steering gates
   apply end to end.
2. **Browser 6.2 (P)** — the separate browser verification command and hosted
   workflow: real-browser tests excluded from fast checks through declared
   markers, the canonical browser mode, a dedicated CI job with pinned
   dependencies and isolated serving of the official verified bytes; scoped
   evidence upload even on failure. Hosted execution is only claimed from an
   actual hosted run.
3. **Browser 7** — independent final validation of the complete browser
   feature: fresh canonical checks plus the actual recipe/regression
   journeys, all 49 criteria reconciled with real current evidence; only
   accepted completion updates lifecycle/roadmap.
4. **GridCraft task 12** next pass (the morning handover in git history at
   `8f10b7b:.kiro/handover.md`, section 3, items M2–M6, R4/R5/S2/S3), then
   13–16. The 5.1/5.2 reviews carried to task 12: run and review the export
   journey with its old-PC-calibrated bounds re-checked on this host; re-point
   the five `test_profile_visual` evidence-presence skips to on-host
   evidence; record the host OS string in the GridCraft readiness evidence.
5. **Snapshot 6.2** with its carried items (the two known races: a pause
   read/save interleaved with a post-handoff observation write returning
   `VersionConflict`, and lease-less pending-control reconciliation; the
   guard-timeout determinism, the scripted cadence sleep, wiring the crash
   journeys into `--integration`, the stale 2,000 figure in the spec's
   `design.md`), then 6.3. Report-model packs 11 and 12.
6. On owner request, any time: the **visible journey** (5.1's last mandatory
   item — a visible owned browser window on this or any host while the owner
   observes). After `v0.1.0`: the Dependabot triage pass.

## Tag and release

- **What "release" means:** the first user release
  (`.kiro/specs/craftreport-reporting-facade/first-release-continuation.md`).
  The bar (docs/roadmap.md): an integrator follows the setup guide and runs
  the public Python example through the whole journey, including its failure
  and recovery cases; the demo prints the actual published `.xlsx` path and
  the verified reopen outcome; live viewing and start/pause/resume/stop are
  first-release requirements, not extras.
- **Tag plan:** annotated `v0.1.0` on the accepted first-release commit
  (`pyproject.toml` is already `version = "0.1.0"`); create `CHANGELOG.md`
  at acceptance, not before.
- **Remaining open tasks toward that bar:** operation-kernel complete
  (34/34); browser-verification 5.1's visible journey, 6.1, 6.2, 7;
  snapshot-runtime 6.2, 6.3; report-model-packs 11, 12; GridCraft 12
  (12.1–12.5), 13, 14, 15, 16.
- **Manual gates:** the visible browser journey (5.1) and the visible
  GridCraft viewing acceptance stay `MANUAL_VERIFY_REQUIRED`, each pending an
  explicit owner request — both run on any host now. **No Windows machine is
  needed anywhere in the first release.**

## Where things are

- Task status: each spec's `tasks.md` checkboxes and Implementation Notes;
  approvals in `spec.json`. Reviews and run evidence: `artifacts/`
  (git-ignored, on this PC only).
- Session checkpoint: mmhmem project `CraftReports`, task
  `CraftReports-1796723121738`; this cycle's decisions and acceptances are
  searchable observations (#103 Playwright concurrency preference, #113 the
  16-hour hang incident, #116 the I1 fix, #120 the 5.2 acceptance).
- Claude Code project memory on this PC:
  `~/.claude/projects/-home-mc-Source-CraftReports/memory/`. It holds two
  feedback notes: simple portable gates and menus, and fewer/shorter browser
  runs.
