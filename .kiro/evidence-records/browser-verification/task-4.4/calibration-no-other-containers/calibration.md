# Task 4.4 calibration without the unrelated containers (2026-12-07)

Not acceptance evidence. Machine-readable record: `calibration.json`. The six unrelated Debian
containers were stopped by the controller (owner permission) and stayed `Exited` after every
run. Temporary edit `Bounds(action=60, chart=240, cleanup=60)` in
`tests/browser_verification/test_visual_runtime.py:106`, reverted afterwards (no diff
against HEAD). Per-cell measure for the stop rule: median gap between readbacks (owner
decision); elapsed / 26 is also shown.

| Run | Host CPU (60 s before) | Phase | Chart elapsed | Median readback gap | Elapsed / 26 | pytest |
|---|---|---|---|---|---|---|
| 1 | 8.73 % | before | 63.406 s | 2.163 s | 2.439 s | passed, 216.67 s |
| 1 | | after | 61.313 s | 2.048 s | 2.358 s | |
| 2 | 40.24 % | before | 56.766 s | 1.907 s | 2.183 s | passed, 237.41 s |
| 2 | | after | 58.797 s | 2.084 s | 2.261 s | |
| 3 | 11.52 % | before | 49.187 s | 1.675 s | 1.892 s | passed, 184.19 s |
| 3 | | after | 52.046 s | 1.778 s | 2.002 s | |
| earlier run 1, containers running | 21.74 % | before | 68.063 s | 2.292 s | 2.618 s | passed |
| | | after | 53.859 s | 1.736 s | 2.071 s | |

## Rule

- Numeric value: slowest acquisition 63.406 s; 2 x 63.406 = 126.812 s -> 130 s (floor 120,
  ceiling 240). Ceiling not reached. **Not applied** (owner asked for report only).
- Stop condition (median gap >= 1.7 s with CPU < 30 %): **still met** — run 1 (8.73 %,
  2.163 / 2.048 s) and run 3 (11.52 %, after phase 1.778 s). Run 2 is not eligible (40.24 %).

## Reading

The unrelated containers do not explain the slowdown. Without them the acquisitions took
49-63 s at 1.68-2.16 s per readback, overlapping the single with-container run (54-68 s,
1.74-2.29 s); the quietest no-container run (8.73 % CPU) was among the slowest. Durations
fell steadily over the three consecutive runs (63 -> 57 -> 49 s before), so run-to-run
variation is at least as large as any container effect. Cadence stays above October's
1.31-1.56 s, which points to a host-side or browser-side slowdown not visible in the
pre-run host CPU figure.
