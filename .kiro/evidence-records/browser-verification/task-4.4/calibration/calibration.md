# Task 4.4 chart-bound calibration (2026-12-07) — STOPPED

Not acceptance evidence. Machine-readable record: `calibration.json`.

Tree: HEAD a31d9cf plus the task 4.4 part B working-tree change (and the pre-existing
uncommitted 5.1/gridcraft/owner edits). Temporary, uncommitted edit for the run:
`tests/browser_verification/test_visual_runtime.py:106`
`Bounds(action=60, cleanup=60)` -> `Bounds(action=60, chart=240, cleanup=60)`; reverted
after run 1 (no diff against HEAD remains). No environment or CLI override was added.

| Run | Host CPU (60 s before) | Phase | Chart elapsed | s per cell (elapsed / 26) | Readback cadence (median gap) | pytest |
|---|---|---|---|---|---|---|
| 1 | 21.74 % | before | 68.063 s | 2.618 | 2.292 s | passed, 244.28 s |
| 1 | | after | 53.859 s | 2.071 | 1.736 s | |
| 2 | not run | | | | | |
| 3 | not run | | | | | |

Containers after run 1 (`wsl.exe -d Debian -- docker ps`): mvibe-proxy-proxy-1,
qopenbb-browser-gallery-9837f409fc09-workspace-1, qopenbb-browser-gallery-9837f409fc09-data-api-1,
qopenbb-workspace-1, qopenbb-data-api-1, quant_terminal — all "Up 3 minutes", i.e. started
with the distribution during this run. None was stopped or modified.

## Rule applied literally

- Cadence condition: an acquisition took 1.7 s per cell or more (2.618 on the elapsed basis,
  2.292 on the readback-cadence basis; the after phase is also above 1.7 on both) with host CPU
  below 30 % (21.74 %). **Triggered — stop and return to the owner.**
- Ceiling condition (for information only): 2 x 68.063 = 136.126 s -> 140 s, inside
  [120, 240]; not triggered.
- Resulting value: **none applied.** Runs 2 and 3 were not executed; the runtime tests keep
  `Bounds(action=60, cleanup=60)` (chart default 120 s).

## Open finding

Persistent-looking host-side slowdown: the chart-before acquisition ran at 2.6 s per cell on
a host whose CPU averaged 21.74 % before the run. The pre-run sample cannot see load inside
the WSL distribution, which was stopped while sampling and booted six unrelated containers
during the run.
