# Root-cause analysis: real-browser suite failures, 2026-12-07

Analysis only. No project file, git state, test, browser journey or container was
changed or run. Two read-only `wsl.exe -d Debian` queries at 13:20 woke the Debian
distro for about 40 s each (its six unrelated containers auto-started and were shut
down again by WSL). Everything else is from retained evidence and source.

## Debug Report

- ROOT_CAUSE: Two independent causes.
  (A) `navigation-unavailable`: the owned deployment is started with detached
  `docker compose up -d`; WSL shuts the Debian distro down about 18 s after the last
  `wsl.exe` client exits, so the nginx origin is gone when the fresh reopen context
  navigates about 3 minutes later (`ERR_CONNECTION_REFUSED`).
  (B) `interaction-unavailable` at `chart-before`/`chart-after`: the whole chart
  acquisition (26 cell readbacks plus about 14 captures) runs under one 60 s
  `bounds.action` timeout; it needs 50-58 s on this host today even when run alone
  and 60 s or more whenever the per-cell cadence reaches about 2.0 s.
- CATEGORY: (A) RUNTIME_MISMATCH. (B) CONFIG_GAP (bound versus workload), triggered by host CPU contention.
- FIX_PLAN: see "Proposals". Neither belongs to task 2.5.
- VERIFICATION: see "Confirmation experiments".
- NEXT_ACTION: STOP_FOR_HUMAN (both fixes change accepted deployment/bound behaviour and need a task and owner decision).
- CONFIDENCE: (A) HIGH. (B) HIGH for the mechanism, MEDIUM for why the host is slower than on 2026-10-15.

## Failing step per run

Chart failures: `chart_interactions.py:172` (`asyncio.timeout(driver.config.bounds.action)`
around `acquire`), bound 60 s from `Bounds(action=60, cleanup=60)` in every runtime test.
The `TimeoutError` is caught at `chart_interactions.py:177`, turned into
`interaction-unavailable` with status `unresolved` at `interactions.py:265-290`. In every
failing run the dialog and `category-copy-*.png` captures already exist, so the timeout
fired during the post-dialog 11-cell readback (`chart_interactions.py:124` ->
`interactions.py:226-231`). The exact pending await is not recoverable.

"Elapsed" = last `fixture-*.png` of the previous stage to `chart-*-failed-*.png` (file mtimes).
"Cadence" = median gap between `selected-*.png` files.

| Suite / run | Stage | Elapsed | Cadence |
|---|---|---|---|
| visual_runtime 0586aaed | chart-before | 60.9 s | 2.17 s |
| roundtrip_runtime 70e2416a [healthy] | chart-before | 60.9 s | 2.05 s |
| sensitivity_runtime e7204e22 [challenge] | chart-before | 60.9 s | 2.22 s |
| sensitivity_runtime 21a92ad8 [recovery] | chart-after (chart-before passed in 59.6 s) | 60.7 s | 2.01 s |
| packet_runtime 9829fa23 [challenge] | chart-before | 61.1 s | 2.40 s |
| packet_runtime 63e6884f [recovery] | chart-before | 61.2 s | 2.53 s |
| packet_runtime-rerun 190f9593 [challenge] | chart-before | 60.9 s | 2.25 s |
| packet_runtime-rerun 008d1dac [recovery] | chart-after (chart-before passed in 59.3 s) | 60.7 s | 2.02 s |

The `'chart-before' == 'edit'` assertion (`test_sensitivity_runtime.py:27`, also used by the
packet test) is a consequence: the challenge scenario expects the rejection at `edit`, but
the chart timeout came first.

Readiness failures: `browser.py:293` (`page.goto(lease.origin, wait_until="networkidle")`)
in the second (reopen) context, checkpoint `navigation`, mapped to `navigation-unavailable`
at `browser.py:371-390`. Not a timeout: it failed within about 0.5 s.

| Suite / run | First context closed | `reopen/.../startup-failed.png` | Evidence |
|---|---|---|---|
| roundtrip_runtime-rerun e542bb0f [healthy] | 12:03:28.0 | 12:03:28.5 | screenshot shows "localhost refused to connect / ERR_CONNECTION_REFUSED"; reopen `diagnostics.json`: `request-failed` on `index.html`, `loaded: []` |
| sensitivity_runtime-rerun f730c46d [recovery] | 12:13:27.1 | 12:13:27.7 | same |

In both runs the first context completed chart-before, edit, chart-after, save and
inspection; only the reopen navigation failed.

## Cause A: WSL stops the distro under the detached deployment (established)

- `deployment.py:268-288` runs `wsl.exe -d Debian -- env ... docker compose ... up -d`; no
  `wsl.exe` client stays attached. The origin is `http://localhost:{port}` (`deployment.py:244`).
- Debian journal for today (`journalctl -b 0`) shows a full systemd shutdown and cold start
  around every burst of docker commands, 30 cycles between 11:04 and 12:21. For the two failing runs:
  - e542bb0f: deployment prepared about 12:00:28; dockerd `Processing signal 'terminated'`
    12:00:46; `poweroff.target` 12:00:49; reopen navigation refused 12:03:28; dockerd
    initialised again 12:03:33 (woken by cleanup).
  - f730c46d: prepared about 12:10:12; terminated 12:10:32; power off 12:10:35; reopen refused
    12:13:27; dockerd initialised 12:13:34.
- `wsl.exe -l -v` at 13:20 showed Debian `Stopped` although its containers have restart
  policies, so running containers do not keep the distro alive.
- Cleanup still reports `graceful` because `restart: unless-stopped` brings the container
  back when cleanup wakes the distro. Cleanup takes 23-30 s today versus 12-17 s in the
  accepted October runs; the one run today whose docker calls were under 40 s apart
  (startup c537208f) took 13.2 s.
- Already diagnosed once: `.kiro/specs/craftreport-reporting-facade/overnight-run-2026-10-15.md:306-313`
  ("WSL shutting down Docker after detached Compose released its last client"; attached
  Compose kept the origin alive). That fix exists only as the test-only `attached_compose`
  helper for the GridCraft app route (`tests/gridcraft/test_gridcraft_host_lifecycle.py`);
  `scripts/browser_verification/deployment.py` was never changed.
- Not established: why the accepted reopens on 2026-10-15 (12:33-17:13) succeeded. An open
  Debian session at the time would be sufficient; no evidence retained either way.
- Latent risk, not observed: the first navigation also races the shutdown. Today the page
  finished loading 7-10 s before dockerd was terminated.

Every reopen attempted today failed (2 of 2). In the first runs no scenario reached reopen
because the chart stage timed out first, which is why the failure appeared to move.

## Cause B: 60 s bound versus chart workload (mechanism established, trigger partly inferred)

Established:
- One chart acquisition does 26 cell readbacks (11 + 3 + 1 + 11) and about 14 full-page
  captures under a single 60 s timeout. Each cell readback is roughly 20 CDP round trips
  plus at least one 1600x1100 screenshot with software rendering and video recording.
- Chart duration tracks cadence across all 70+ retained runs:

| Period | Cadence | Chart acquisition | Outcome |
|---|---|---|---|
| 2026-10-15 accepted runs (tasks 3.2-4.2) | 1.31-1.56 s | 36-47 s | pass |
| 2026-10-15 19:39, task-3.3 a70eaed1 | 2.12 s | 60 s | fail (the "unresolved chart-before/category-copy failure") |
| 2026-12-07 reruns "alone" | 1.67-1.88 s | 50-58.5 s | pass |
| 2026-12-07 first runs and both packet runs | 2.01-2.53 s | 59-60 s | fail |

  Break-even is about 2.0 s per cell. Today's passing reruns had 1.5-10 s of margin.
- The earlier "category-copy" attribution is an artefact: `interactions.py:270-271` marks
  the most recent receipt (`copy`) `unresolved` on any timeout, although the copy completed
  and its screenshot was written. The October failure a70eaed1 has the identical signature.
- Browser `156.0.8078.4`, renderer (SwiftShader) and OS string are identical between the
  October passes and today (recorded in `roundtrip.json`; `browser.py:304-311` would reject
  a different version). `chart_interactions.py` and `interactions.py` are unchanged since 2026-10-15.

Inferred:
- The slowdown is Windows-host CPU contention. First runs coincided with another agent's
  tests; at 13:20 the host was at 88-93 % CPU on 24 logical processors with a processor
  queue of 2-22. No host telemetry was retained for the run windows, so this is not proven.
- Evidence cannot distinguish "other load was still present during the reruns" from "the
  host is persistently about 25 % slower than in October" for the rerun cadence of 1.7-1.9 s.

## Hypotheses ranked

1. Detached deployment plus WSL idle shutdown: established cause of both `navigation-unavailable` failures.
2. Fixed 60 s chart bound with insufficient margin, pushed over by host load: established mechanism for all eight chart failures; the load source is inferred.
3. Pre-existing instability: confirmed as the same two phenomena, not a third. a70eaed1 (2026-10-15) is cause B; the 2026-10-15 overnight note is cause A.
4. Unrelated containers in the Debian distro: contradicted as a cause of chart slowness. The distro is powered off during every chart window (journal times above); the containers run only for about 20-50 s around each docker burst. They do lengthen deployment start and cleanup.
5. Uncommitted task 5.1 edits: contradicted. `git diff HEAD` adds only once-per-context profile checks (`journey.py:352-354`, `browser.py:224-239, 322-323`); nothing in the per-cell or capture path. Failing and passing runs use the same tree. A profile problem would surface as `selected-visual-profile-mismatch` or `profile-unavailable`, not a 60 s timeout.
6. Task 2.5 change (51f297f): contradicted. It touches release resolution and test configuration only; the release stage passed in every run and startup, interaction and visual passed with the pin.
7. Environment drift (browser, GPU, ports, leftovers): no evidence. Same browser and renderer; every `deployment-cleanup.json` is `graceful` with no survivors; `docker ps -a` shows no `craftreport-browser-*` container; ports are ephemeral per run.
8. Test interdependence: no shared mutable state found (own run id, compose project, port and run directory; shared bundle cache is read-only). The only coupling is the distro restart cycle in cause A.

## Is the packet failure the same phenomenon?

Yes for the failure itself: same code path, same 60 s elapsed, same `unresolved` status and
`copy` receipt, cadence 2.0-2.5 s. In October the packet journey ran at 1.34-1.36 s per cell
and 37-39 s per chart, like the other suites. What the evidence cannot say is why both packet
runs were the slowest of their batch (it ran last both times, 11:29-11:34 and 12:14-12:20);
host load at those times is unknown. Had the chart stage passed, the recovery scenario would
have hit cause A at reopen.

## Confirmation experiments (not run)

Run on a quiet host with no other agent. Use a fresh `CRAFTREPORT_BROWSER_EVIDENCE` folder
for each, from the repository root. Record `Get-Counter '\Processor(_Total)\% Processor Time'`
before each.

1. Control for A: `uv.exe run --frozen pytest "tests/browser_verification/test_roundtrip_runtime.py::test_actual_save_inspect_and_fresh_reopen[healthy]"`.
   Expected: chart stages pass, reopen fails with `navigation-unavailable` about 0.5 s after the
   first context closes, journal shows dockerd terminated about 18 s after deployment start.
2. Treatment for A: stop the six unrelated containers (owner consent needed; with a held
   distro they would otherwise run for the whole journey and confound timing), keep
   `wsl.exe -d Debian -- sleep 3600` open in a second terminal, repeat command 1.
   Reopen reaching readiness with no dockerd termination in the journal proves A. A refused
   connection with the distro still running disproves it.
3. Baseline for B: with the holder still open, run
   `uv.exe run --frozen pytest tests/browser_verification/test_visual_runtime.py` three times
   and compute cadence and chart duration from file mtimes. At most 1.55 s and 45 s means
   today's slowness was transient load. 1.7 s or more on a verifiably idle host means a
   persistent host-side slowdown to investigate separately (ProcessLasso, power plan, antivirus).
4. Load sensitivity for B: repeat 3 while the non-integration unit suite runs in another
   terminal. Cadence of 2.0 s or more with a 60 s chart timeout proves the load dependency.
5. Packet comparison: under the conditions of 3, alternate
   `"tests/browser_verification/test_sensitivity_runtime.py::test_actual_disconnected_edit_and_restored_roundtrip[recovery]"`
   and `"tests/browser_verification/test_packet_runtime.py::test_current_headless_final_packet[recovery]"`
   twice each. Equal cadence means the packet suite has no cause of its own.

Stopping the unrelated containers is not needed for experiment 1 (the distro powers off
anyway) but is needed for 2-5.

## Proposals (not implemented)

- P-A: give the owned deployment a run-owned attached client for the lease lifetime
  (attached Compose or an owned keep-alive handle; `DeploymentState.processes` already
  exists), closed and evidenced in `close_owned`. This changes accepted deployment and
  cleanup behaviour in the browser-verification spec, so it needs its own task or an
  amendment before task 5.1 can be accepted; it is not part of 2.5. LLOC headroom is
  3,189 of 3,400.
- P-B: decide how `bounds.action` applies to chart acquisition: bound each interaction
  (cell readback, capture, copy) and give the stage its own reviewed bound, or raise the
  runtime tests' value with calibration evidence. This is a numeric bound change that
  `quality.toml` rules require to be reviewed. Record elapsed time and the pending step on
  timeout, and stop marking the unrelated last receipt `unresolved`. Owner: browser-verification
  task 5.1 (integrated acceptance); the GridCraft web-reports task that says "Resolve the
  recorded chart-before/category-copy problem" depends on the same decision.
- Update the "cause not yet determined" note in
  `.kiro/specs/craftreport-browser-verification/tasks.md:514-518` and the caution in
  `.kiro/specs/craftreport-gridcraft-web-reports/research.md:67-77` once the experiments confirm.
