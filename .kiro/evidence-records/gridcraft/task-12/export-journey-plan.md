# Plan: real released-browser export journey for task 12

Drafted 2026-12-07 by a read-only planning pass. Nothing was run or changed.
Status: proposal for an owner decision; not approved.

Key point: the journey can be built almost entirely as test code on the existing
gridcraft harness, but it will be the first time the production `BrowserDriver`
touches a real GridCraft page. Tasks 7–11 were accepted on fake pages, so the
first real runs are likely to surface driver defects.

## 1. Reusable today

- Deployment/browser/cleanup/video harness: `host.readiness()` in
  `tests/gridcraft/test_browser.py:328-394` (replaceable `observe_bridge`,
  asserts accepted cleanup and a decoded video frame at `:393-394`).
- Attached WSL client: `attached_compose` / `wait_compose` / `compose_start`
  (`test_browser.py:86-137`, `:153-227`; `docker compose up` without `-d` at
  `:199-218`), lifetime rules tested in
  `tests/gridcraft/test_gridcraft_host_lifecycle.py:179-280`.
- Journey template: `tests/gridcraft/test_profile_browser.py:245-361` (real
  `BrowserTarget`, `MappingPlan`, second independent browser for reopen at
  `:327-349`); same fresh-context pattern in `test_feasibility.py:332-370`.
- Composed facade fixture: `_build_composed_execution`
  (`tests/gridcraft/test_app_export.py:1089-1193`): real registry, admission,
  guards, durable journal/results, `compose_app_providers`; upstream providers
  and preparation are dummies (`:137-153`). REST/MCP client code `:1243-1312`.
- Production seams: `AppOperations.set_page(page, verifier_page)`
  (`operations.py:292-295`); driver methods take an injected `Page`
  (`browser.py:253-502`). The package never launches a browser.
- Release pin: `RunConfig.release_tag` (`scripts/browser_verification/config.py:59`),
  tag selection (`release.py:125-126`, `:139-143`); task 2.5 committed.
- Deploy recipe: `deploy/gridcraft-report/compose.yaml`, `nginx.conf`.

Evidence history: tasks 7, 8, 11 used fake pages; task 10 used Chromium against
the control panel only. The only real-GridCraft tests are the three
integration tests from tasks 2–4 (`test_browser.py:397`, `test_feasibility.py:373`,
`test_profile_browser.py:243`). `artifacts/gridcraft/task-12/browser-export/`
holds one readiness-only run from 28 October with no video.

## 2. Missing pieces

1. Item 12.1 tag configuration (~10 lines, three files): the three
   `RunConfig(...)` calls pass no `release_tag` (`test_browser.py:400-406`,
   `test_feasibility.py:376-382`, `test_profile_browser.py:252-258`). Add a
   gridcraft-local `RELEASE_TAG = "v0.7.0"` beside `ARCHIVE` (`test_browser.py:37`)
   and record resolved tag, asset and digest. (12.1; Req 1.1, 1.4, 6.4)
2. Journey parent shell (~15 lines, test code): production `RECEIVER_SCRIPT`
   (`browser.py:36-39`) collides with `host.PARENT` (`test_browser.py:46-47`);
   the journey needs a shell with only the iframe and the production script so
   the production receiver is what is evidenced.
3. New `tests/gridcraft/test_export_journey.py` (~350–450 lines, one
   integration test plus helpers), inside a probe passed to `host.readiness`:
   live context plus a distinct verifier context at the origin (export
   admission needs it, `operations.py:871-881`); real `AppSettings`, `AppFacts`,
   `BrowserDriver`, `AppOperations`, `_build_composed_execution`; public REST
   discover, `gridcraft.open_report`, `gridcraft.export`, poll, retry, result,
   then MCP parity; while export is pending publish a newer snapshot and invoke
   public `gridcraft.apply` for run 2, then show the live document moved and
   the destination digest did not; reopen the published bytes in a third,
   brand-new context; screenshots per stage; identity manifest.
   (Req 4.1–4.5, 5.1, 6.1 composed; `tasks.md` task 12 evidence bullet)
4. Per-run preparation double (~30 lines, test code): run 2 needs different
   values (pattern `profile_cases.py:44`).
5. Polling sized for real time (existing loop gives up after 30 s,
   `test_app_export.py:1279-1282`).
6. Status transition, final pass only: `operations.py:312-319`,
   `assert_export_untested` (`test_app_export.py:247-260`, used at
   `test_export_admission_safety.py:79`), `test_app_operations.py:322-324`. (12.4)
7. Production seam: none by design. Driver fixes found on real runs fit in
   `interactions.py` (97 lines) or `browser.py` (241/300); keep out of
   `artifacts.py` (296) and `operations.py` (286).

## 3. Prerequisites and order

1. Item 12.1, then re-run the three existing real-browser tests green.
2. Items 12.2, 12.3, 12.5 settled (they change `apply`, `verify`, `observe`).
3. Journey on the interim (`untested`) source, then the flip, then the final
   evidence run.

Known browser-verification instabilities and this route
(`artifacts/browser-verification/task-2.5/real-browser-2026-12-07/root-cause-analysis.md`):

- WSL powering the distro off: not exposed. The gridcraft harness keeps an
  attached client until after deployment close (`test_browser.py:380-387`).
- Single 60 s chart bound: not exposed. The gridcraft driver bounds each read
  at 5 s (`interactions.py:56-79`) and save at 10 s (`browser.py:412`).

Own timing exposures: one outer bound around the whole probe
(`test_browser.py:367`); a fixed 2 s sleep after open (`browser.py:215`); read
volume — 58 plan cells (`workbook.py:174-230`, `conftest.py:108-134`) and about
494 `read_cell` calls per export (`artifacts.py:409-454`, `:568`, `:583`). Per-read
cost is unmeasured; at 0.5–2 s per read one export takes 4–16 minutes.
Calibrate before fixing any bound.

The journey imports uncommitted task 5.1 work in
`scripts/browser_verification/browser.py`; those hashes become part of the
recorded source identity.

## 4. Run procedure and evidence

1. Quiet host, no other agent; record CPU load and `docker ps` in the distro.
2. Run A (interim source): `uv.exe run --frozen pytest
   tests/gridcraft/test_export_journey.py -m integration`, headless, output
   under `artifacts/gridcraft/task-12/browser-export/<run>/`; asserts discovery
   `untested` and the journey passes.
3. Flip the status (piece 6); `scripts/check.py --fast`.
4. Run B (final source): same command; asserts `supported` over REST and MCP
   in the same run as the export.
5. Independent review of Run B plus the diff; one commit; confirm recorded
   hashes equal the committed files.

Retain per run: `bundle.json` (tag, asset, digest), `compose.log`, loaded
JS/WASM digests; `identity.json` (git HEAD plus dirty-file hashes,
`implementation_digest()`, test module hash, deployment/browser/context/page/
document/run pins); REST and MCP transcripts (operation id, receipt, seven
stages, evidence pins); staged and destination files with digests and `facts/`;
screenshots (opened, designated, post-revert, run 2 live, fresh reopen); videos
for all three contexts with decoded-frame checks; `diagnostics.json`, console
logs; cleanup findings. Nothing goes into public docs. Headed coverage stays
`MANUAL_VERIFY_REQUIRED`.

## 5. Open decisions (recommended answers)

1. Stop the six unrelated containers in the Debian distro during acceptance
   runs? Recommended: yes, with owner consent, for acceptance runs only.
2. Is the synthetic upstream (dummy snapshot/pack providers and preparer)
   acceptable for task 12? Recommended: yes, stated in the evidence; real
   providers belong to task 14. A "no" adds about two passes.
3. Is one reused verifier page a "fresh-context reopen"? Production reopens
   provisional and final bytes in the same verifier page (`artifacts.py:562`,
   `:573`); for a draft both hold the same owned cells (`artifacts.py:402-406`),
   so a stale verifier document would pass. Recommended: keep production,
   add the harness-side third-context reopen, and record this as a review
   finding. Whether GridCraft replaces a document on a second `gridcraft:open`
   is unproven.
4. Driver fixes found on the first real run (the production read path skips
   the selection wait the accepted route used, `test_profile_browser.py:122-127`
   versus `interactions.py:56-79`). Recommended: part of task 12, test-first,
   stop and report if a module limit would be breached.
5. Pin location. Recommended: gridcraft-local constant, not an import of the
   browser-verification pin helper.
6. Draft, validated, or both? Recommended: draft first, validated as a second
   parametrised case in the same module.
7. Outer time bound. Recommended: from a measured calibration run with about
   2x margin; record per-stage elapsed times.

## 6. Effort and smallest slice

About 5–7 implementation passes: 12.1 and green re-runs (1); parent shell,
harness and open/discover on the real page (1); export through the facade to a
published file (1–2, driver defects most likely here); newer-publication step,
fresh reopen and manifest (1); flip, Run B and review (1); contingency (1).

Smallest first slice that still honours the contract: 12.1, then a draft
export through the facade with save capture, publication and third-context
reopen, on the `untested` source. It proves feasibility and accepts nothing;
validated designation, MCP parity and the newer-publication step follow before
the flip.
