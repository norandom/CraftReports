# Handover — 2026-12-11 (third update: 5.1 unattended acceptance, re-forecast, dead-transport bounds)

Written at the end of the OpenCode session of 2026-12-08, for a session clear.
It carries forward and updates the Claude Code evening handover of the same
day (which replaced the morning handover at `8f10b7b`, the move from the old
Windows PC). This second update, from the evening continuation session,
records the finished work: the three units below and the flaky-test fix are
committed (`34e6d13` A, `61b8abc` B, `11e208f` C, `4fc14ea` the fix, on top
of `1d41e94`), the day's first push — `1d41e94` plus the five new commits
together, per the late-evening menu authorization — accompanies this commit,
and the working tree is clean afterwards. See "Committed work".

## Environment (this PC)

- Native Ubuntu 26.04, kernel 7.3, 14 cores, no Windows, no WSL. Docker 29.10
  and Compose 5.8 run natively; deployments use mode `owned-linux`.
- Toolchain installed: `uv sync --frozen`, Playwright Chromium 1248, pre-commit
  hook. Spec text says `uv.exe`; here it is `uv run --frozen ...`.
- Git identity is set repo-locally to match the history (no global identity on
  this PC).
- `uv run --frozen python scripts/check.py --fast` passes (about 2 min). It
  ran green at every commit of the evening continuation (2,333 passed,
  6 skipped).
- The machine is shared. Another project (QOpenBB `pipeline` pytest and mutation
  jobs, plus three `qopenbb-*` containers that must never be touched) often
  loads it to a load average of 20–40. Under that load the CPUs have been seen
  clamped at 800 MHz (max 5 GHz, governor `powersave`; cause unknown, needs
  root). Each real-browser scenario adds about 7 cores of software rendering
  (SwiftShader). **Check `uptime` and
  `grep MHz /proc/cpuinfo` before any timing-sensitive real run**; timing
  failures under load are not findings about the code.
- Large files are blocked from whole-file reads by an mmhmem hook; read them in
  ranges under 150 lines.

## Owner decisions of 2026-12-08 (menu answers)

1. **No per-OS tests.** One OS-independent headless profile, identified by
   pinned Chromium version and revision, graphics arguments and renderer,
   viewport, scale, locale, headless mode and GridCraft build hash. The OS
   string is recorded, not compared. The baseline is the reviewed
   `tests/fixtures/browser_verification/visual/linux-headless` set. GridCraft
   real-browser tests run on Linux. Recorded in
   `.kiro/specs/craftreport-browser-verification/portable-headless-profile-amendment.md`;
   the owner's answers are its approval ("one short amendment").
2. **Task 4.4:** about 2–5 s per cell read is accepted as this driver's cadence;
   the cadence stop condition is withdrawn. Calibration under load gave 280 s by
   the rule (above the 240 s ceiling); the owner chose **chart = 240 s, move on,
   no more calibration runs**.
3. **Snapshot 6.1:** interrupted `runtime.control` commands must reconcile
   exactly through an operation-id link saved with the change. The
   snapshot-storage budget was raised from **2,000 to 2,050 LLOC** for this fix.
   The reviewer's minor coverage gaps were closed in the same round.
4. **Fewer, shorter browser runs:** run only the real suites a change touches,
   one at a time. Never queue a full sweep without asking. Reuse a valid pass
   rather than repeat it. Run the long GridCraft export journey only when
   working on GridCraft task 12.
5. Flaky host-lifecycle fix: review, then commit (done, `1d41e94`).
6. **OS-agnostic browser review.** The visible journey of task 5.1 is no
   longer a "visible Windows browser" journey; a browser review is a browser
   review regardless of the OS. Recorded in
   `.kiro/specs/craftreport-browser-verification/os-agnostic-review-amendment.md`
   and its `spec.json` record; it also resolves the review's minor note about
   5.1's first bullet ("Windows development host"). The GridCraft local
   Windows launcher is not a browser review; see decision 7 for its
   OS-agnostic change, made later the same evening.
7. **OS-agnostic local viewing (GridCraft).** The first-release viewing
   topology is no longer a "local Windows launcher": the operator views the
   exact controlled workbook context — the session CraftReport controls, with
   its companion controls — in an owned local browser on the operator's
   current host. Session identity, owned cleanup and the disconnect-recovery
   contract stand; visible viewing acceptance stays `MANUAL_VERIFY_REQUIRED`
   on any host. Recorded in
   `.kiro/specs/craftreport-gridcraft-web-reports/os-agnostic-local-viewing-amendment.md`
   and its `spec.json` record; `local-browser-decision.md` stays as history.
   **The first release no longer needs a Windows machine at all.**

The owner wants open decisions offered as menu choices with a recommendation,
in plain terms, and dislikes gates that fail on a machine change without a real
behavioral difference.

## Late-evening menu answers (tag and release)

- **Tag: `v0.1.0`** — annotated tag on the accepted first-release commit. The
  repo has no tags yet; `pyproject.toml` is already `version = "0.1.0"`, so no
  version bump is needed.
- **Release notes:** create `CHANGELOG.md` at first-release acceptance, in
  plain terms of what the release lets an integrator do. Nothing exists yet;
  do not start one earlier.
- **Review of the folded OS-agnostic wording:** no separate review; it goes
  into the already-planned independent review of 4.4 plus B's real evidence
  (next step 2), which should also glance at the GridCraft viewing amendment.
- **Push:** wait. Push `1d41e94` together with commits A/B/C only after the
  flaky `test_video_transfer.py` is fixed, so CI does not hit the flake. This
  menu answer is the owner's push authorization for that point; say what was
  pushed when it happens.

## Working rules (unchanged)

- Implementation goes to Opus subagents at high effort. Every task gets a
  fresh-context independent review (`.agents/skills/kiro-review`) before
  acceptance.
- No branches; commit on `main`; push only when the owner asks. Never bypass
  the pre-commit hook. With unrelated uncommitted work present, a partial
  commit needs the temporary-stash method, one commit per stash:
  1. Stage exactly the commit.
  2. Back up the changed and untracked files.
  3. `git stash push --keep-index --include-untracked`.
  4. Commit.
  5. Restore, verify, then drop the stash.
- Automated browser runs stay headless; visible-window checks stay
  `MANUAL_VERIFY_REQUIRED`.

## Committed work (2026-12-08 evening continuation)

### A. Snapshot-runtime task 6.1 — committed as `34e6d13`

- **Files:**
  - Production: `src/craftreport/adapters/storage/bindings.py`,
    `src/craftreport/runtime/{ports,scheduler,bindings,recovery}.py`.
  - Tests: `tests/snapshot_runtime/` (new `crash_host.py`, `purge_host.py`,
    `test_crash_recovery.py`).
  - Budget: `quality.toml`, `scripts/quality_policy.py`,
    `tests/engineering/test_{storage,adapter,gridcraft}_budget.py`.
  - Docs: the 2,050 hunks in `.kiro/steering/engineering.md` and `overview.md`,
    and the spec's `tasks.md` (6.1 ticked, two dated notes).
- **Reviews:** `artifacts/snapshot-runtime/task-6.1/independent-review{,-2,-3}.md`.
  The third is ACCEPT WITH NOTES.
- **Carried to 6.2** (recorded in the tasks.md note):
  - Two pre-existing races:
    - a pause read/save interleaved with a post-handoff observation write
      returns `VersionConflict` (`runtime/scheduler.py`);
    - reconciling a live pending control takes no lease (`runtime/recovery.py`).
  - Make the publication-race test deterministic (a guard-timeout
    `service_unavailable` for the loser is designed behavior).
  - Assert the cadence sleep with a scripted clock.
  - Wire the crash journeys into `--integration`.
  - Update the stale 2,000 figure in the spec's `design.md`.
- **Budget:** snapshot storage is at 2,016 of 2,050; storage `bindings.py` is at
  296/300 and `recovery.py` at 298/300.

### B. OS-agnostic amendments — committed as `61b8abc`, real evidence accepted

- **Files:**
  - Code: `scripts/browser_verification/{config,browser,visual_profile,contracts}.py`.
    `OwnedDeployment.native()` is now the single mode chooser. The id
    `chromium-download-fallback` is kept and `-linux` is retired. The Windows
    baseline files stay byte-identical but unused.
  - Tests: `tests/browser_verification/*` (`test_headless_profile.py` replaces
    `test_linux_profile.py`) and the four GridCraft real-browser tests. The
    Windows skips are gone; the facade is reached through the Docker bridge
    gateway.
  - Spec and steering: browser-verification `tasks.md` (4.4, 5.1, two notes),
    `spec.json` records `portable_headless_profile_amendment` and
    `os_agnostic_review_amendment`, a GridCraft `tasks.md` note,
    `engineering.md` and `roadmap.md` wording.
  - Folded into B by the owner's choice (one OS-agnostic theme, overlapping
    files): the OS-agnostic **review** amendment (decision 6) —
    `os-agnostic-review-amendment.md`, its `spec.json` record, and the task
    5.1/design wording it changed — **and** the OS-agnostic **viewing**
    amendment (decision 7) —
    `../craftreport-gridcraft-web-reports/os-agnostic-local-viewing-amendment.md`,
    its GridCraft `spec.json` record, and the viewing-topology wording in
    GridCraft `design.md`, `tasks.md` (task 15 bullet + a dated note).
- **Code/spec review:** `artifacts/browser-verification/portable-profile/independent-review.md`,
  ACCEPT WITH NOTES. Main note: identity fields such as locale, scale and
  graphics arguments are class defaults, not observed (pre-existing). Minor:
  task 5.1's first bullet still said "Windows development host" — the folded
  amendment resolves it. The folded amendment wording gets its review inside
  the planned 4.4/B review (menu answer), which also glances at the viewing
  amendment.
- **Real runs on this PC** (`artifacts/browser-verification/portable-profile/idle/summary.txt`):

  | Suite | Result |
  | --- | --- |
  | sensitivity | passed (2) |
  | packet | passed (2) |
  | interaction | passed (5) |
  | startup, headless scenarios | passed (3) |
  | deployment hold | passed |
  | GridCraft `test_browser` | passed |
  | GridCraft `test_feasibility` | passed |
  | visual | failed at `chart-before`, CPUs at 800 MHz |
  | round trip | `conflict` case failed at `edit` (60 s action bound) under load average 17; the other 2 passed |
  | GridCraft `test_profile_browser` | `TimeoutError`, started under heavy load |
  | GridCraft `test_export_journey` | not run (deliberately; belongs to task 12) |
  | GridCraft `test_profile_visual` | not run |

  The visual journey also passed unmodified in calibration runs 1 and 2 (below),
  so pixels match on this host.

### C. Task 4.4 chart bound — committed as `11e208f`, task accepted

- `Bounds(action=60, chart=240, cleanup=60)` in
  `tests/browser_verification/test_{visual,roundtrip,sensitivity,packet}_runtime.py`.
- **Calibration** (`artifacts/browser-verification/task-4.4/calibration-linux/run-{1,2,3}`):

  | Run | Chart before | Chart after | Result |
  | --- | --- | --- | --- |
  | 1 | 90.5 s | 100.5 s | passed |
  | 2 | 86.3 s | 139.5 s | passed |
  | 3 | 114.4 s | timed out at 240 s (7.1 s per cell) | failed; CPUs at 800 MHz |

  Every chart phase read 26 cells. The earlier failed attempts at
  `artifacts/browser-verification/task-4.4/calibration/run-1..3` were
  `profile-unavailable` before the amendment. A quiet-host scratch probe in the
  morning (`artifacts/probe-linux/full`, not evidence) took 56 s with a 2.09 s
  median read gap.
- **Done (evening continuation):** the visual and round-trip suites passed
  on a quiet host with the 240 s value — visual chart before 71.135 s at
  2.736 s per cell and after 69.91 s at 2.689 s per cell (26 readbacks
  each); round trip all three cases (healthy chart 68.776/71.001 s,
  fresh-context reopen, container start timestamp unchanged). Sensitivity
  and packet passed with the old, stricter 120 s bound and were reused per
  the owner's decision. GridCraft `test_profile_browser` also passed (6:01).
  Host gates are retained in
  `artifacts/browser-verification/task-4.4/final/summary.txt`.

### The acceptance review and the flaky-test fix — `4fc14ea`

- The single fresh-context review covering 4.4, B's real evidence and the
  folded amendments returned APPROVED on all three verdicts (one Important,
  five Minor, six FYI):
  `artifacts/browser-verification/task-4.4/independent-review.md`. Its
  remediation was applied in the acceptance records: run 3's calibration
  stop is described accurately (the 60 s action bound stopped the
  `fixture-after-readbacks` checkpoint at 64.265 s elapsed with 9 readbacks
  at 7.141 s per cell under a CPU clamp; the 240 s chart bound was never
  reached), the reused sensitivity/packet evidence paths are named, and the
  portable amendment's `tasks_sha256` is annotated as the at-application
  snapshot. Carried to GridCraft task 12: the export journey with its
  bounds re-checked, the `test_profile_visual` re-point, and the OS string
  in GridCraft readiness evidence.
- The flaky `tests/browser_verification/test_video_transfer.py` (~1 run in
  9, `'NoneType' object has no attribute 'call_soon'` instead of
  `video-server-close-failed`) is fixed in `4fc14ea`: `VideoServer.close()`
  aborted transports whose buffered normal close had already finished, and
  the stdlib's `connection_lost` releases the transport's loop reference,
  so the late abort raised and escaped the protected close. The abort is
  now guarded with `is_closing()`. Reproduced twice before the fix (logs in
  `artifacts/browser-verification/flaky-video-transfer/`), 150 of 150 clean
  runs after it; independently reviewed (accept; suggested follow-up: a
  deterministic dead-transport regression test).
- Dec 11 continuation: `8d5c599` records the 5.1 unattended acceptance
  (seven-suite sweep on this host, review APPROVED; 5.1 stays unchecked
  for the visible journey, evidence under
  `artifacts/browser-verification/task-5.1/acceptance/`) and the budget
  re-forecast (measured 3,459 then, 3,477 after the I1 fix; forecast
  3,549–3,763, under the 3,900 cap); `3cf0e71` bounds the dead-transport
  awaits (review: rejected first round, approved repair pass; evidence
  under `artifacts/browser-verification/task-5.1/dead-transport-bounds/`).
  Both push with this handover touch-up, together with the day's first
  push of 2026-12-08 already described above.

## Next steps, in order

1. Browser verification 5.2 (failure paths). The 5.1 unattended acceptance
   is complete and reviewed (`8d5c599`; evidence under
   `artifacts/browser-verification/task-5.1/acceptance/`), the budget
   re-forecast is recorded (3,477/3,900 measured; forecast 3,549–3,763,
   under the cap) and the review's I1 dead-transport bounds fix is in
   (`3cf0e71`). Fold in the two carried cleanups: dedupe or back-fill the
   force close's re-read findings (S3) and reset `finalize_abandoned` in
   `next_context` (S4). 5.1 itself stays unchecked until the visible
   journey is requested (MANUAL_VERIFY_REQUIRED, any host). Then 6.1,
   6.2 and 7.
2. GridCraft task 12 next pass (see the morning handover in git history at
   `8f10b7b:.kiro/handover.md`, section 3, items M2–M6, R4/R5/S2/S3), then
   13–16. The review also carried to task 12: run and review the export
   journey with its old-PC-calibrated bounds re-checked on this host;
   re-point the five `test_profile_visual` skips to on-host evidence; and
   record the host OS string in the GridCraft readiness evidence.
3. Snapshot 6.2 (with the carried items above), then 6.3. Report-model packs
   11 and 12.

## Tag and release

- **What "release" means:** the first user release
  (`.kiro/specs/craftreport-reporting-facade/first-release-continuation.md`).
  The bar (docs/roadmap.md): an integrator follows the setup guide and runs
  the public Python example through the whole journey, including its failure
  and recovery cases; the demo prints the actual published `.xlsx` path and
  the verified reopen outcome; live viewing and start/pause/resume/stop are
  first-release requirements, not extras.
- **Tag plan (menu answers):** annotated `v0.1.0` on the accepted
  first-release commit; no pyproject bump needed. Create `CHANGELOG.md` at
  acceptance, not before.
- **Remaining open tasks toward that bar** (live checkbox counts at this
  handover): operation-kernel complete (34/34); snapshot-runtime 6.2, 6.3;
  report-model-packs 11, 12; GridCraft 12 (12.1–12.5), 13, 14, 15, 16;
  browser-verification 5.1, 5.2, 6.1, 6.2, 7 (4.4 was accepted on 2026-12-08).
- **Manual gates:** the visible browser journey (browser-verification 5.1)
  and the visible GridCraft viewing acceptance stay `MANUAL_VERIFY_REQUIRED`,
  each pending an explicit owner request — both run on any host now
  (decisions 6 and 7). **No Windows machine is needed anywhere in the first
  release anymore.**

## Where things are

- Task status: each spec's `tasks.md` checkboxes and Implementation Notes;
  approvals in `spec.json`.
- Reviews and run evidence: `artifacts/` (git-ignored, on this PC only).
- Session checkpoint: mmhmem project `CraftReports`, task
  `CraftReports-1796723121738`; today's decisions are recorded as searchable
  observations (tag/release gap analysis, both OS-agnostic amendments, the
  late-evening menu answers, the low-concurrency Playwright preference #103,
  the 4.4/commits acceptance #105 and the flaky-video-transfer fix).
- Claude Code project memory on this PC:
  `~/.claude/projects/-home-mc-Source-CraftReports/memory/`. It holds two
  feedback notes: simple portable gates and menus, and fewer/shorter browser
  runs.
