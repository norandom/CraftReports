# Task 4.3 independent review (fresh context, 2026-12-07)

Verdict: **ACCEPT-WITH-FINDINGS** (Minor and FYI only).

Scope: uncommitted 4.3 delta in `scripts/browser_verification/deployment.py`,
`scripts/browser_verification/process.py`, `tests/browser_verification/test_deployment.py`,
`tests/browser_verification/test_deployment_hold.py` (untracked) and the cleanup assertions in the six
real-browser suites. Task 5.1 edits in the same tree were not reviewed.

## Mechanical results (rerun by reviewer)

| Command | Exit | Result |
| --- | --- | --- |
| `uv.exe run --frozen python -m pytest tests/browser_verification -q -m "not integration"` | 0 | 335 passed, 2 skipped (pre-existing Linux-only skips in test_process.py:236/249), 25 deselected |
| `uv.exe run --frozen python scripts/check.py --fast` | 0 | Ruff lint/format clean, Pyright strict 0 errors, budgets: violations [] waived [] errors [], breadth/import boundaries clean, focused tests 2275 passed |

Budgets from that run: browser-verification 3,316/3,400; deployment.py 298/300; `start` 50/50 LLOC;
process.py 161. The 4.3 delta is +89 LLOC (deployment +34, process +55), above the 40-70 estimate.
No `type: ignore`, `noqa`, skip markers or placeholder markers in the changed 4.3 files.

## Findings

Minor

1. `deployment.py:475` - the continuity read sits in the same `try` as the container/network
   closure. If it raises (for example a failed `wsl.exe docker inspect`/`ps`), `close_containers`
   and `close_networks` are skipped; the finding is reported failed with survivors (not silent), and
   the client is then waited for the rest of the bound and force-terminated. Before the change,
   closure was still attempted. Repair: catch failures of `continuity` on their own and record
   `{"unexpected_disconnect": True}` for that case, then always run the exact-ID closure. With
   deployment.py at 298/300, this needs a compensating LLOC saving in that module.
2. Six suites (`test_interaction_runtime.py:220-222`, `test_visual_runtime.py:129-131`,
   `test_roundtrip_runtime.py:161-163`, `test_sensitivity_runtime.py:126-128`,
   `test_startup.py:118-120`, `test_packet_runtime.py:240-243`): `all(process accepted)` still passes if
   the client finding is never recorded, because the `execute` findings make the list non-empty. A.8
   says "including the attached client's". Repair: in owned-wsl, assert exactly one `compose-client`
   process finding, as `test_deployment_hold.py:117` already does.
3. `test_startup.py:88-100` narrows an existing assertion, which differs from "adding assertions
   only". The change is legitimate: A.1 keeps the client open for the whole lease, the exclusion is
   exactly one token and applies only in owned-wsl (`:90`), and stronger assertions replace it
   (pending and acquired before close; accepted after close). The deviation is not yet recorded in the
   spec. Repair: record it in the task 4.3 implementation note and the commit message.

FYI

- Budget: 84 LLOC remain for 4.4 (est. 20-35), 4.5 (est. 40-70) and the remaining 5.1 work.
  deployment.py and `start` have no headroom. The amendment requires reporting this with a forecast
  to the owner before 4.4.
- Cleanup bound: closures with the attached client took 15.5/19.9/26.7 s (startup) and 20.5 s (hold)
  under a 60 s bound. The old code's control took 45.4 s. A timeout makes the finding unaccepted
  (timed-out and forced), never silently accepted. This is a recorded risk against the 30 s suggested
  default, not a defect. Carry it to the owner and task 6.1, and do not change bounds in 4.3.
- `compose.log` is truncated in `process.await_exit`, not deployment.py. This is acceptable because it
  is the deployment owner's command boundary, called only from `deployment.close`, and writes the same
  file. The byte tail can split a UTF-8 sequence at its start.
- The client finding's `started`/`deadline` are set inside `finish()` after the wait, the same as
  for `execute`. The wall-clock exit time is in `deployment-continuity.json`.
- Suggestion: pass `stdin=DEVNULL` for the long-lived client.
- Small orphan windows outside the declared limitation: an interrupt between Popen return and
  `attach` return, or a second interrupt during closure before `retain`. The token stays pending and
  visible, and the client exits when its container stops.

## Evidence split

- Verified by running: the two commands above.
- Verified by reading code and evidence: A.1-A.12 mapping, closure order, registration before launch,
  startup_uncertain handling, owned-linux `up -d` and external unchanged, accepted unit tests
  strengthened compared with HEAD, RED log (12 failing). Exit probe: Docker 29.9.2, Compose v5.6.1,
  `unless-stopped`, client exit 0 unforced. Control: Debian Stopped before and after the hold, second
  verification refused with WinError 10061, old cleanup reported graceful/accepted, other projects'
  containers "Up 3 seconds" after wake. Hold: Stopped before, 125 s idle, both verifications passed,
  StartedAt unchanged, deployment accepted, 27 process findings accepted including one compose-client
  with exit 0. Startup attempt-1 failed 3 at `:88`; attempt-2 passed 3.
- Inferred: separability (the packet_runtime 4.3 hunk is distinct from the 5.1 hunks; not checked
  out alone), Windows inheritance of the file-backed handle, and behaviour under real interruption.

## Re-review of repairs (2026-12-07)

Verdict for the repairs: **ACCEPT-WITH-FINDINGS** (Minor and FYI only).

### Mechanical results (rerun)

| Command | Exit | Result |
| --- | --- | --- |
| `uv.exe run --frozen python -m pytest tests/browser_verification -q -m "not integration"` | 0 | 336 passed, 2 skipped (pre-existing Linux-only skipif), 25 deselected |
| `uv.exe run --frozen python scripts/check.py --fast` | 0 | Ruff clean, Pyright strict 0 errors, budgets violations [], focused tests 2276 passed (no flake in this run) |
| Reviewer mutation probes (scratchpad only, outside the repo) | 0 | 7 passed; see below |

Budgets: browser-verification 3,321/3,400 (79 left); deployment.py 295/300; process.py 169;
`start` 50/50; `continuity` 9; `retain` 7; `close_owned` 36. No new suppressions or skips.

### Repairs verified

- M1: `continuity` (deployment.py:428-450) wraps only the `ps`/`inspect` read; on ValueError, OSError
  or SubprocessError, `started_at_closure` is None and `unexpected_disconnect` is True. Exact-ID
  closure then always runs. Mutation probe: with the pre-repair `continuity` patched in,
  `test_failed_continuity_read_still_closes_by_exact_identity` fails; with the repair it passes. The
  failing read is the continuity read, because it is the first unfiltered `ps -aq --no-trunc` in
  closure. The retained `red-m1.log` fails at the `rm` assertion (`:588`).
- `retain` was moved to process.py with an identical body; only the comment became a docstring.
- stdin: `launch(..., stdin=None)` keeps short commands unchanged, and only `attach` passes DEVNULL.
  `test_owned_and_exact_cleanup[owned-wsl]` asserts DEVNULL; a probe that drops it makes that test
  fail. `test_process.py` asserts None for short commands.
- M2: `assert_owned_cleanup` (test_deployment_hold.py:39-46) is used by startup, interaction,
  visual, roundtrip, sensitivity and hold. Probes confirm it fails when the client finding is missing
  but other process findings exist, when a client appears in owned-linux mode, and when the client
  exits non-zero. The packet-runtime checks are inline in hunk `@@ -220,6 +237,12 @@`, which contains
  only 4.3 lines, use only HEAD API (`config.deployment.mode`), and can be staged alone.
- Gridcraft flake: `test_attached_log_retention_is_bounded` uses the GridCraft test's own
  `attached_compose` (direct Popen) and the unchanged `process.finish`. The only 4.3 contact is two
  defaulted `DeploymentState` fields. The retained failure is a 5 s `child.wait` TimeoutExpired on a
  `python -c print(...)` child under xdist load, and it passed in this rerun. A load flake is
  plausible.

### Findings

Minor

1. Real-host evidence predates the final code and assertions. The startup attempt-2 log (16:22) and
   the hold run were produced before the repairs (deployment.py 18:02, process.py 18:02, helper
   18:03). The real client launch path has changed (stdin=DEVNULL), and the stricter helper (exactly
   one compose-client finding) has never run on the host. Retained evidence supports it: each
   attempt-2 `startup.json` holds exactly one compose-client token, and hold.json lists exactly one
   client finding. Repair: before commit, either rerun the headless startup suite once (and ideally
   the hold scenario) under `task-4.3/` with the final tree, or state this gap explicitly in the
   note and commit.
2. The proposed M3 wording ends "The suite then passed (startup/attempt-2)" right after describing
   `assert_owned_cleanup`. That implies the helper and final code ran on the host, which they did
   not. In attempt-1, "every new cleanup assertion passed" refers to the earlier inline set (accepted
   deployment and all processes accepted), not the helper. Repair: say attempt-2 ran with those inline
   assertions before the repairs, and add the rerun result or the declared gap from finding 1. The
   rest of the wording matches the code (`test_startup.py:88-100`) and the evidence (attempt-1: 3
   failures at `:88`, no chained finally failure, continuity unexpected_disconnect false, client exit
   0).

FYI

- deployment-continuity.json and compose.log are now both written from process.py, while A.7 says
  "deployment.py, at closure". It is still the deployment owner's command boundary, called only from
  `deployment.close`, and was moved for the 300-LLOC module cap. Name it in the implementation note.
- 79 LLOC remain for 4.4, 4.5 and the rest of 5.1. The owner report with a forecast is still due
  before 4.4.

### Evidence split

- Verified by running: unit suite, `check.py --fast`, and the seven mutation probes (M1 test detects
  the old behaviour; the helper detects a missing, unexpected or unaccepted client; the stdin
  assertion detects a missing DEVNULL).
- Verified by reading: repair diffs, `retain` body identity, packet hunk content, gridcraft test
  code, RED/GREEN and check logs, attempt-1/attempt-2 and hold evidence, and file timestamps.
- Inferred: that `wsl.exe` with stdin from NUL keeps `docker compose up` attached on the real host
  (not run after the change), and the cause of the gridcraft flake (load).
