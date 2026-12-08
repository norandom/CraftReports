# Agent and Playwright Verification Plan

Status: proposed executable workflow, 2026-10-13. Reference code was inspected read-only; no Craft browser, service or test was launched. This plan does not claim acceptance evidence exists yet.

## Reference and Adaptation

The owner identified `D:/Source/because-security-quant-terminal`. Its real-app fixture launches owned workers, uses fresh browser contexts, fails unexpected diagnostics and enforces cleanup. Its acceptance policy requires real view -> facade -> adapter -> external effect, including saved artifacts and reopen.

Key references:

- [Real-app fixture](D:/Source/because-security-quant-terminal/perspective/tests/app-fixtures.mjs): owned app/context lifetime, diagnostics and selectively enabled review video.
- [Playwright configuration](D:/Source/because-security-quant-terminal/perspective/playwright.config.js): actual-app versus renderer-only projects; screenshot/video/trace defaults are off.
- [Testing policy](D:/Source/because-security-quant-terminal/.kiro/steering/testing.md): external-effect evidence and a temporary disconnected-binding challenge.
- [Reference handoff](D:/Source/because-security-quant-terminal/.kiro/specs/terminal-control-surface/handoff.md): task 3.1 remained unaccepted because cleanup failed despite eight passing assertions.

Adopt the process and ownership rules, not its Angular application, filesystem paths, source fixtures, legacy quality workflow or unfinished browser CI gate. Explicitly enable Craft screenshots/videos instead of copying the off defaults. Use public/synthetic data for recorded journeys; private evidence remains in its configured private environment.

## Run Ownership and Deployment

One run identity owns its Compose project, ports/origins, fixtures, browser profile/context, downloads, logs and artifact directory. Core and Craft static-app services have separate roles. Docker runs inside Debian WSL; Windows paths and WSL bind-mount paths are explicit.

Deployment downloads the latest official GridCraft web release, verifies checksum and records version/asset hash. No local GridCraft compilation. The current 0.6.1 release's browser save path needs a real picker/download capability proof; unreleased file-bridge source is not the deployed product.

Local development can use a headed isolated browser so the owner can watch. CI uses isolated headless browser execution with screenshots, video and traces. These are execution modes of the same browser app/path, not permission to test an unrelated engine.

For operator-provisioned remote instances, configuration identifies service and browser origins, app release/build, permitted credentials and artifact destinations. Teardown closes only owned browsers/downloads; it never destroys the operator's server/deployment.

## Agent Development Loop

1. Read the approved bounded spec, prior reference evidence and capability status.
2. Check actual available browser tooling and configured target; a Playwright/Chrome MCP tool name is not execution evidence.
3. Boot owned core/app services or inspect externally provisioned readiness, then wait for the actual canvas/app to become usable.
4. Run the deterministic regression harness through the real facade, dataset publication and selected browser adapter.
5. Inspect operation/version evidence, actual visible state, screenshots, console/network failures and actual saved workbook content.
6. Review the video for the requested user journey and state transitions; inspect trace when timing/focus/transport failures need explanation.
7. Repair at the owning module, rerun affected contract/journey checks and retain the failed attempt alongside recovery evidence.
8. Close/flush the browser context and recording, then gracefully tear down owned resources and record cleanup status.
9. Issue feature GO only when requirement coverage, actual effects, artifacts/reopen and cleanup pass. Missing mandatory capability/tooling is MANUAL_VERIFY_REQUIRED; established failures are NO-GO.

AI drives this development loop or invokes the repeatable runner. AI remains optional to the shipped product. Exploration through browser MCP is converted into regression tests; an agent's screenshot-only pass is insufficient.

## Reference Journeys

| Journey | Real assertions | Evidence |
| --- | --- | --- |
| Publish and render | Accepted typed producer feed/version; actual table/line-chart update in the registered browser; unrelated sentinel retained. | Operation/run IDs, screenshot, XLSX cell/type/chart references and styles. |
| Controls and ordering | Actual worksheet pause control; two publications while paused leave report values unchanged; resume applies only highest complete producer version; older arrivals rejected. | Visible pending/paused/running states, version sequence, video, workbook capture. |
| Export during refresh | One complete pinned run; a newer publication waits/continues separately; real save/download bytes persist and hash-match. | Saved artifact, capture/persistence receipts, chart/value reconciliation, fresh-page reopen. |
| Draft/release | Required failed/unevaluated check produces visible draft designation and findings; validated-release request rejected. | Workbook designation/summary, quality scope and structured refusal. |
| Failure/recovery | Disconnection/reload/wrong document marker; partial/ambiguous mutation; retries cannot duplicate inserts or claim completion. | Failure stage, session generations, diagnostics, retry attempt and recovery recording. |
| Restart/cleanup | Retained identities remain inspectable; unknown effects stay ambiguous; browser recordings flush and owned shutdown succeeds. | Restart receipts, video finalization, resource ownership/cleanup exit status. |

Requirement mapping uses 2.1–2.11, 3.1–3.11, 6.1–6.8, 7.1–7.12, 8.1–8.8, 9.1–9.12, 10.1–10.8, 11.1–11.9 and 12.1–12.9. Exact per-criterion mapping belongs in each bounded design/test plan; this research table does not mark coverage complete.

## Screenshot, Video and Trace Contract

Capture named checkpoints: usable app, initial report, update applied, pause acknowledged, resumed latest version, draft/failure, exported artifact and reopened workbook. Include actual app/session/page identity, viewport and run/version in the evidence manifest.

Record the safe reference journeys with video enabled on success as well as failure. Flush/save videos after browser context closure; file existence before closure is not a complete recording. Retain failure screenshots and traces for diagnostics. Do not label a renderer-only video as an end-to-end facade journey. [Playwright videos](https://playwright.dev/docs/videos), [trace viewer](https://playwright.dev/docs/trace-viewer-intro).

Proposed evidence layout:

```text
artifacts/<run-id>/
  manifest.json
  environment.json
  checks.json
  screenshots/<checkpoint>.png
  videos/<journey>.webm
  traces/<failed-journey>.zip
  diagnostics/browser.jsonl
  operations/<operation-id>.json
  exports/<artifact-id>.xlsx
  readback/<artifact-id>.json
  cleanup.json
```

Environment evidence includes source revision, spec/requirement refs, resolved app release/asset checksum, browser/backend/version, Compose project or remote deployment identity and exact target/frame generation. Logs/recordings have the fixture's visibility policy; don't publish private content automatically.

## Semantic Oracle and False-Pass Challenge

Canvas pixels prove visible presentation, not typed cell values, chart references, persistence or numerical correctness. Inspect the captured XLSX's cells/types, chart formulas/caches, selected styles and report binding marker against the pinned run, then reopen the persisted bytes in a fresh verifier page without replacing the dashboard.

A native or headless workbook capture can be supplementary evidence; it cannot replace the browser interaction path. Browser Save's UI success or a bridge message would still need host persistence/hash/read-back.

In a disposable test variant, disconnect the real control/adapter wiring and require the critical journey to fail for missing business effect. Restore the binding and demonstrate pass. Never ship that defect, and don't mock away the facade or persistence boundary in the test claiming they work.

## Prerequisite Closure and Current Limits

Before broad feature implementation, prove one downloaded-release browser slice: fixture open, owned-cell paste, chart preservation, real control activation, actual save capture and fresh-page reopen. The selected clipboard/file route, canvas targeting and control polling must pass; availability from source docs is not enough.

This host's Docker daemon and Compose were probed successfully. The Craft stack, browser context, screenshots, videos, tests and canonical project test commands have not been implemented/run. Command names and checks are defined by the bounded foundation tasks, then recorded from actual execution rather than invented here.
