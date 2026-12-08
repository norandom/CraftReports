# Agent End-to-End Verification Workflow

## Scope and Source

The user supplied the 2026-10-12 consistent-UI/cc-sdd development guide and requested equivalent discipline for Craft apps during development. They also require isolated per-project browser testing, a breadth ledger, complexity caps, typed Python, Ruff and mandatory pre-commit hooks.

This adapts the guide's interaction-contract and real-persistence checks to CraftReport. It does not adopt its Angular/PrimeNG example stack, claim Craft apps used cc-sdd, or claim that any new environment/tests ran.

Recurring project rules are in steering `testing.md`, `engineering.md`, and `breadth.md`. Requirements are generated and approved; formal design/tasks remain pending. The current browser-specific proposal is [browser-verification-plan.md](browser-verification-plan.md), adapted from the owner's reference repository with screenshots/review videos and the latest downloaded GridCraft release. This older guide adaptation remains supporting research, not a command to compile Craft apps locally.

## Deployment and Browser Modes

| Mode | Runtime/control relationship | What must be verified |
| --- | --- | --- |
| Compose-served web/WASM app | A pinned web bundle is served by an isolated app service; its engine executes in the selected browser session. | Real browser input, same-tab state change, actual file/bridge export, and reopen. |
| Native Windows app | The interactive user-session connector drives native JSON/MCP controls. | The intended visible window/document, read-back, screenshot/render, persistence and restart behavior. |
| Headless CLI/MCP | Separate engine used for supported computation/inspection/export paths. | Its own results and artifact round trips; it does not prove a browser or native control is wired. |

Containerized Craft app services and a native connector are supported architectural directions for different modes. Do not force every app into one native-only deployment or imply that all apps have identical web/control support.

Official [GridCraft web hosting](https://github.com/storytold/gridcraft/blob/main/packaging/web/README.md) and [WordCraft web hosting](https://github.com/storytold/wordcraft/blob/main/packaging/web/README.md) describe static web bundles. Hosting those pinned assets through separate Compose services is a proposed deployment arrangement; no supplied upstream Compose stack or image was verified in this research.

GridCraft's documented/source [same-origin file bridge](https://github.com/storytold/gridcraft/blob/main/apps/gridcraft-web/src/host.rs) exchanges open/save/dirty/failure messages and artifact bytes. It is not a general arbitrary-command bridge. No general browser command bridge was established for WordCraft by this survey. A web adapter must choose and prove browser actions, supported file interchange, or a separately implemented control bridge for the exact web session.

## One Project, One Identified Test Environment

Record a project/run identity, Compose project, pinned core/app versions, health/readiness checks, configured origins/ports, browser version/backend, profile/context, explicit page/session IDs, public fixtures and output directories.

Use a dedicated browser profile or isolated context for the project/run. The user's ordinary browser, cookies, downloads and production documents are not the test environment. Browser clients and app origins must not accidentally route to another project's session.

Chrome DevTools MCP is one candidate agent driver; select available tooling and record it rather than asserting availability. Its [configuration](https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/docs/configuration.md) and [advanced usage](https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/docs/advanced-usage.md) describe profile/connection/page routing options. CI may use a repeatable browser harness with the same outcome assertions.

Craft web UIs render primarily to canvas. Verify supported pointer/key/screenshot/upload/download operations; DOM locators and a healthy static server alone cannot establish working menus or editable content.

## Reference Vertical Slice

1. Boot the pinned Compose core and selected Craft app service; verify usable runtime state and fresh logs.
2. Open the target app in the isolated project browser with an identified fixture/document.
3. Publish a small typed synthetic grid through the real CraftReport API, preserving snapshot/schema identity.
4. Request a report/grid update through the shared facade and real selected app adapter. Confirm the result belongs to that same browser/native session.
5. Use a real rendered control or input to perform an agreed change; verify its typed operation, guards and state transition reach the external effect.
6. Where live updates are included, pause via the actual control, confirm data/count stability across an update interval, resume and confirm a new identified update.
7. Invoke actual Save/export and capture the saved/downloaded bytes or supported host-bridge payload.
8. Inspect content, styles/charts/sections and lineage against the expected fixture/result, with independent numerical checks where applicable.
9. Reopen the saved artifact through the same supported user path and verify persisted content and presentation.
10. Exercise the highest-risk failure at an external boundary; verify recoverable state, visible error, no false success, and the agreed retry/reconciliation behavior.

This is a proposed reference flow, not invented requirement IDs. The first agreed report scope determines exact assertions, timing, formats and numerical tolerances.

## Interaction Contract Fields

Each acceptance-critical action needs caller/UI entry points, typed operation owner, captured report/session/document/revision, preconditions, duplicate policy, pending meaning, success receipt, failure/recovery behavior, external effect and requirement-linked tests.

Changing documents or refreshing during an operation must not apply a stale completion to a new target. Browser file-picker cancellation must be distinguished from save success. A report accepted by the backend is not a report confirmed in the app.

## Evidence Packet

Retain code/build identity, app/runtime mode, environment/browser/session identity, input and result versions, operation receipts, relevant console/network/log errors, exact validation commands and exit codes, artifact content identifiers, inspection/read-back assertions, and screenshots needed for layout review.

An independent headless engine may inspect a captured artifact, but the original artifact must come from the tested app flow. Its inspection complements rather than replaces actual control and save/reopen evidence.

Public automation uses synthetic/public fixtures and no private template dependencies. Optional private-pack verification happens in a separately configured private environment with its own evidence visibility.

## Agent Development Loop

1. Load approved spec, boundary/interaction contracts, steering and current ledger/budget state.
2. Choose one bounded task and the real verification commands/tests that prove it.
3. Implement within its responsibility; use review mode required by the implementation workflow.
4. Run task-local domain/contract checks, relevant real adapter/browser path, and output verification.
5. Resolve failures at their owning boundary, restoring scope and revalidating affected consumers.
6. Before completion, run the fresh-evidence gate; record actual results and missing validation.
7. At feature completion, validate current full-suite/runtime/critical-flow evidence, requirement coverage, cross-task integration, design alignment, boundaries and blocked work.

`GO` means the required current evidence passes. `NO-GO` identifies established defects. `MANUAL_VERIFY_REQUIRED` identifies a mandatory check or environment that could not be exercised. Tool installation, process startup, a mock PASS, or spec/task checkboxes alone cannot produce GO.

## Engineering and Breadth Integration

Pre-commit/CI must enforce approved Ruff, strict typing, size/complexity, import/boundary and breadth rules when the corresponding foundation is implemented. Slow Compose/browser/artifact checks remain a distinct mandatory integration stage for acceptance-critical paths.

`breadth.toml` records lifecycle/ownership and closure; `quality.toml` records measurement/tool/limit decisions. The ledger's initial counts come from the real one-spec/no-production-package state. Its enforcing script is to be implemented after map approval, not falsely reported as installed now.

Numeric budgets and the primary typechecker remain unapproved. Measurements should use a pinned operational definition; LLOC does not replace McCabe branching or financial/behavioral validation.
