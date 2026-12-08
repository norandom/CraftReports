# Portable headless profile and chart cadence

Status: **owner-approved on 2026-12-08** through menu decisions and the
follow-up direction "designing per OS tests for a project like this is not
smart". The owner chose one short amendment with those answers as its approval.
Code and evidence still get the usual fresh-context independent review. This
amendment also applies to `craftreport-gridcraft-web-reports`, which references
it from its own task notes.

## Trigger

Development moved to a native Ubuntu 26.04 workstation (no Windows, no WSL).
On it:

- The runtime suites select profile `chromium-download-fallback`, which
  `browser.profile_supported` accepts on Windows only, and read the Windows
  visual baseline. Three task 4.4 calibration runs stopped at readiness with
  `profile-unavailable`
  (`artifacts/browser-verification/task-4.4/calibration/run-1..3`).
- Profile `chromium-download-fallback-linux` compares the full
  `platform.platform()` string frozen at calibration
  (`Linux-6.18.33.2-microsoft-standard-WSL2-x86_64-with-glibc2.36`); this host
  reports `Linux-7.3.4-3-t2-resolute-x86_64-with-glibc2.43`.
- The GridCraft real-browser tests skip unless the platform is Windows.
- A scratch probe (not acceptance evidence) that selected the Linux profile and
  substituted only that OS string ran the complete visual chart journey on this
  host and passed every check, pixel comparisons included
  (`artifacts/probe-linux/full`). Browser version, revision, renderer, viewport,
  scale and locale all matched without substitution.
- In that probe the median gap between cell readbacks was 2.09 s (76
  readbacks; 26 chart cells in 56.0 s) with host CPU at 12–16 %. The old
  workstation measured 1.68–2.29 s. Two unrelated machines and operating
  systems give the same cadence, so it is not a host fault.

## Decisions

1. **One headless profile, not one per operating system.** Unattended
   real-browser tests use a single profile identified by what determines
   rendering: pinned Chromium version and revision, graphics arguments and
   renderer (SwiftShader), viewport, device scale, locale and headless mode,
   plus the GridCraft build hash. The operating-system string is recorded in
   evidence but is no longer compared. Its baseline is the reviewed
   `linux-headless` fixture set, unchanged.
2. **No platform branches in tests.** Runtime and GridCraft real-browser tests
   stop selecting profiles or skipping by `platform.system()`. The only
   remaining platform choice is the deployment mode (`owned-wsl` on Windows,
   `owned-linux` elsewhere), which decides how `docker` is invoked and nothing
   else.
3. **Consequence for Windows hosts.** The separate Windows headless baseline is
   no longer an acceptance target. If the single profile's pixels ever differ
   on a Windows host, that is a finding to resolve within the one profile, not
   by adding an OS profile. The **visible** Windows browser journey of task 5.1
   and the local Windows launcher of the first release are unaffected and stay
   `MANUAL_VERIFY_REQUIRED`.
4. **Task 4.4 cadence.** About 2.1 s per cell is accepted as this driver's
   normal cadence. The stop condition "median readback gap of 1.7 s or more
   with host CPU below 30 %" is withdrawn. The rest of the rule stands: chart
   bound = 2 × slowest acquisition, rounded up to the next 10 s, floor 120 s,
   ceiling 240 s; stop for the owner above 240 s. Calibration is three
   consecutive headless visual runs on this host.

## Deltas

- Task 5.1: "explicitly select a separately identified Linux headless profile"
  becomes "use the single headless profile"; its Linux acceptance is the
  acceptance of that profile. The requirement that unknown or mismatching
  profiles reject remains, on the identity fields of decision 1.
- Task 4.4: calibration procedure and "Done when" follow decision 4; the four
  suites run on the single profile.
- GridCraft tasks 3 and 12–16: "exact Windows headless profile" reads "the
  single headless profile"; Debian WSL is one deployment mode, not a
  requirement.
- Steering and the first-release continuation still say "run Windows tests";
  for unattended tests that wording is superseded by this amendment.

## Limits

No new dependency, display service or budget exception. Thresholds, crops,
masks and baseline bytes are not changed. Removing the per-OS branches is
expected to reduce logical lines in `browser.py`, `config.py` and
`visual_profile.py`; the 3,900 LLOC cap and the 300 LLOC module limit stay in
force.
