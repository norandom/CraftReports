# Design Document

## Owner-approved first-profile line-width calibration

The 2026-10-16 [owner decision](../craftreport-reporting-facade/first-release-calibration-approval.md)
approves [line-width-calibration-amendment.md](line-width-calibration-amendment.md).
The first fixed profile uses exactly 2.25-point chart lines; this supersedes the
original 2-point constant. Update the actual candidate, canonical profile pin
and independent expectations together. All remaining real UI, boundary, update,
save/reopen, installed-package and upstream RunPins acceptance stays required.
The diagnostic artifact experiment alone does not establish supported mapping.

## Owner-directed release pin and task 12 evidence ownership (2026-11-30)

Status: owner-directed on 2026-11-30. A first independent review rejected the
initial text with three Important findings; the re-review of the repaired text
returned PASS-WITH-FINDINGS, Minor and FYI only
(`release-pin-evidence-amendment-review.md`). This text contains those repairs
plus the minor wording repairs, which were applied after the re-review and were
not themselves re-reviewed. The owner approved this text on 2026-11-30; it is in
effect, including where it supersedes an approved amendment, and is recorded as
`release_pin_evidence_amendment` in `spec.json`. The phase approvals in
`spec.json` are unchanged. Approval covers this specification text only: no
implementation, evidence or task acceptance follows from it.

**Release pin.** Upstream GridCraft published v0.16.1 on 2026-11-05. The
acceptance resolver selected only the upstream "latest" release and rejected it
against the approved v0.7.0 digest, which stopped every real released-browser
test at release resolution
(`artifacts/gridcraft/task-12/upstream-release-blocker.md`). The owner decision
is to keep the already-verified route and select the bundle by explicit release
tag:

- The approved bundle is official release tag `v0.7.0`, asset
  `gridcraft-web-0.7.0.zip`, archive SHA256
  `ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27`. Tag and
  digest are one pin; both must match the official release metadata and the
  downloaded bytes. A digest mismatch for the tag still rejects.
- No acceptance run may fall back to "latest" when the tag is absent,
  unresolvable or mismatched; the release stage rejects instead. Evidence
  records the resolved tag, asset identity and digest.
- A newer upstream release does not change this Design. Moving the pin is a
  separate reviewed Design change that reopens driver, bridge
  (`gridcraft:open`/`gridcraft:ready`/`gridcraft:save`), profile geometry,
  style, save/reopen and chart-fidelity feasibility before any acceptance
  evidence is collected against the new build. Every calibration and support
  claim in this Design remains scoped to v0.7.0.
- Ownership: release resolution lives in browser verification
  (`scripts/browser_verification/release.py`). That spec's own amendment
  (`../craftreport-browser-verification/explicit-tag-pin-amendment.md`,
  independently reviewed and owner-approved on 2026-11-30) adds explicit-tag
  selection to its Requirement 1.1 and Design as its task 2.5, which is not yet
  implemented. This
  Design only consumes the result; it does not authorize editing the resolver.
  Until that spec's resolver task is implemented and accepted, the real-browser
  route stays NO-GO and tasks 12–16 keep their real-browser gates open.

**Task 12 evidence ownership.** Missing acceptance evidence is split, superseding
the "installed REST/MCP clients" wording of
`export-resource-evidence-amendment.md` ("Task 12 acceptance additions") to this
extent only, and only once this amendment is approved:

- Task 12 owns the real released-browser export journey against the tag-pinned
  bundle: actual Save capture, final designated bytes, export while a newer
  publication arrives, fresh-context reopen, screenshots, flushed video,
  diagnostics and owned cleanup. That journey is driven by the public
  `gridcraft.export` operation through the real composed facade (registry,
  admission, guards, journal, results, retries and REST/MCP parity), not by a
  private handler call, so one run supplies both the browser effect and the
  composed-facade evidence with matching operation/receipt identities. The
  existing composed test uses a fake page and closes neither.
- Task 14 owns invocation of the same export through installed wheels by
  ordinary REST/MCP clients over the network. That gate stays open and visibly
  unclaimed after task 12 is accepted; task 12 acceptance asserts nothing about
  installed over-network behavior, and task 16 may not report it passed without
  task 14 evidence. Task 12 covers Requirement 6.1 only for the composed
  facade; its installed-capability coverage is task 14's.

**Export support status.** Requirement 1.4 and task 12 allow the export
descriptor to move from unavailable/untested to supported only after the actual
route and publication checks pass. The unaccepted task 12 working tree currently
advertises every operation, including `gridcraft.export`, as supported while the
real-browser route is NO-GO (2026-11-06 review finding 1). Therefore:

- Until the real released-browser export journey above has passed and been
  independently reviewed, `gridcraft.export` discovers as untested with its
  reason while invocation stays admitted (unavailable only if admission is
  rejected too), pinned by a regression test. No task 12.x change may land or keep
  the supported status earlier.
- The change to supported is made deliberately in the same reviewed unit as
  that passing evidence. At that transition the interim regression test is
  replaced by a supported assertion, and the discovery and journey evidence
  retained for acceptance is collected on that final source identity.
- After task 12, supported asserts the released-browser route through the
  composed facade for the pinned v0.7.0 build and fixed profile only. It asserts
  nothing about installed over-network clients (task 14) or headed acceptance.

**Task 12 hardening.** Findings 2 and 3 of the 2026-11-06 independent review
(`artifacts/gridcraft/task-12/independent-review.md`) become parts of task 12
rather than later hardening:

- A failed revert of the live-document designation must report the mutation
  that actually happened, retain an observation of it and advise inspection;
  it must never be reported as no effect (Requirement 5.5).
- App evidence reference inspection must bind principal/deployment, reference
  identity and the complete pin set, so a fabricated reference built from a
  known operation ID and content digest cannot inspect as available or passed
  (Requirements 5.1, 5.7).

Owner-directed addition, 2026-12-07 (item 12.5, not independently reviewed as
specification text): verification must compare the observed live document with
the exact pinned plan before reporting a complete visible effect. A retained
partial or ambiguous outcome is cleared only by a matching observation; pointer
revision equality alone is not evidence (Requirements 2.6, 2.7, 5.4, 5.5).

The code these two items and the support-status item repair exists only in the
uncommitted, unaccepted task 12 working tree; it is not in the task 12.0
baseline. Items 12.2–12.4 are therefore parts of the task 12 implementation,
reviewed and integrated with task 12 as one unit. They grant no separate commit
or acceptance and cannot be used to land the task 12 change under another name.
All stay inside the existing app modules and the approved 2,600-LLOC aggregate.

## Overview

The owner also approved the [category-label fit correction](category-fit-calibration-amendment.md)
on 2026-10-16, following independent review. It supersedes the first profile's
32-byte category limit with 16 serialized UTF-8 bytes; literal text remains
32 bytes. Admission and the canonical profile pin must change together, without
shortening input or changing the frozen theme/geometry. The two-update actual
candidate, visible-fit, Save/reopen and remaining acceptance gates stay required.

The installed GridCraft package connects the existing guarded facade, accepted snapshot/runtime contracts and immutable prepared reports to one released browser document. The first product slice binds a small fixed layout, updates its values through actual browser input, displays lifecycle/freshness in a companion control panel, and obtains actual app-emitted XLSX bytes for independent inspection and fresh GridCraft reopen.

This is a gated integration Design. The released v0.7.0 bridge supports initial open and outbound save, not live cell commands, queries, save triggers or document acknowledgements. A bounded real feasibility task must prove the selected route before production expansion. Failure retains untested/unavailable status and returns the route to Design; it does not authorize a different engine, another workbook per refresh or a library-generated export. Independent phase review remains required under the bounded overnight authority.

### Goals

- One same-document table/line-chart journey with ordinary clients and AI disabled.
- Honest scoped support, target conflicts, snapshot-pinned artifacts and trusted evidence.
- Minimal composition using mature libraries and existing kernel/runtime owners.

### Non-Goals

No alternative scheduler, compiler, journal, generic browser framework, finance/GIPS evaluator, native driver, arbitrary existing-workbook migration or other app. No GridCraft compilation.

### First-release viewing topology

The owner selected a [local visible viewing topology](local-browser-decision.md)
on 2026-10-16 and made it OS-agnostic on 2026-12-08
([os-agnostic-local-viewing-amendment.md](os-agnostic-local-viewing-amendment.md)).
The user views the exact isolated browser context/page/document controlled by
CraftReport in an owned local browser on the operator's current host, with
companion controls beside its workbook. Docker serves the released web bundle;
the browser runs its WASM engine. A separately opened hosting URL starts
another engine and is not a shared view. The viewing route uses the existing
facade, adapter and lifecycle, owns its browser cleanup and reports loss of
the controlled page through the existing recovery contract. Automated tests
remain headless. Headed profile support requires its own visible
evidence and remains MANUAL_VERIFY_REQUIRED until that review is requested and
performed; this choice does not authorize unattended foreground tests.

## Boundary Commitments

### This Spec Owns

- A separately installed `craftreport-gridcraft` distribution and `gridcraft.web_reports` capability: browser settings, typed operations, released-build driver, owned layout/style mapping, actual-file inspection and app evidence.
- App-owned document/artifact resource observations, local serialization and immutable external-effect manifests, composed through existing `GuaranteeProviders` ports.
- The companion control panel, app/runtime/report preparation collaborators, installed composition recipe and adopter guide/demo.

### Out of Boundary

Snapshot-runtime owns immutable snapshots, producer order/completeness, SQLite providers, run pins, cadence, lifecycle and reconciliation. Report-model/packs owns definition preparation, semantic roles, attribution/distribution scope and release decisions. The kernel remains the sole dispatcher, retry authority, operation journal and retained result authority. Browser verification owns acquisition/deployment/profile and evidence tooling; its fixture-specific driver is not production reporting code. No upstream table/schema or application-kernel change is planned.

### Allowed Dependencies

Inward app values depend on stdlib, `contracts`, `data.values`, `reporting.prepared`, `themes.values`, `policies.values` and runtime values. App orchestration alone imports exact existing application registry/codec/context/service/guard ports, `runtime.ports`, report operations and policy evaluation. Concrete Playwright, XlsxWriter and openpyxl imports remain in app driver/workbook modules. App composition imports existing `composition.settings`, `open_application` and concrete accepted upstream providers. Pure core modules never import this package. Shared engineering changes serialize through root.

Reuse existing browser release/deployment/evidence utilities in acceptance tooling by composition; production package never imports `scripts.browser_verification` or its fixture state. No broad SDK allowance is introduced into core. The companion panel uses existing public invoke/inspect/result endpoints; it has no business-operation server or second lifecycle loop.

### Revalidation Triggers

Release/bundle/browser/profile changes reopen driver and style/save feasibility. Snapshot scalar/prepared/RunPins/check-scope changes revalidate app mapping, manifest codecs and artifacts. Target marker/layout/generation, guard/resource routing, artifact visibility or evidence identity changes revalidate runtime recovery and installed clients. Changes to fixed-shape/precision/load support require admission and fidelity revalidation. The independent headed browser gate stays open until its own evidence exists.

## Architecture

### Existing Architecture Analysis

The kernel already supports installed entry points, frozen values, strict Pydantic codecs, guarded operation bindings, `OutcomeProposal`, `StageResult`, `EvidenceRef` and injected `GuaranteeProviders`. Current application source is 1,449/1,500 LLOC and receives no additions. Both reviewed upstream designs/tasks are frozen contract inputs; they do not establish implemented providers. Installed adopter acceptance waits for their accepted real provider tasks.

The existing verification driver is intentionally fixture-specific: fixed canvas geometry, one B3 edit and calibrated chart observations. Its latest recorded chart-before/category-copy failure remains unresolved. Source similarity or a screenshot cannot establish app-driver readiness.

```mermaid
graph LR
    Clients[Ordinary clients and controls] --> Kernel[Existing operation kernel]
    Kernel --> Runtime[Shared lifecycle]
    Runtime --> Prep[Public report preparation]
    Runtime --> AppOps[GridCraft operations]
    AppOps --> Driver[Released browser driver]
    Driver --> Grid[Identified GridCraft document]
    AppOps --> Files[Actual bytes and immutable facts]
    Kernel --> Providers[Composed guarantee providers]
    Providers --> Durable[Existing durable providers]
    Providers --> Files
```

### Technology Stack

| Layer | Choice / version | Role / constraint |
| --- | --- | --- |
| Package | CPython >=3.12,<3.13; existing Pydantic 2.14.1 | Frozen inward values, strict wire codecs, ordinary installed entry point |
| Browser | Playwright 1.64.0 and its recorded Chromium build | Headless unattended actual UI, isolated context, screenshots/video/diagnostics |
| App | Official downloaded GridCraft v0.7.0 web bundle, selected by explicit release tag `v0.7.0` | Archive SHA256 `ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27`; verify loaded JS/WASM identities; the upstream "latest" release never selects the bundle |
| Bootstrap | XlsxWriter 3.2.9 | One initial workbook only; explicit text writes, no formula/URL conversion |
| Inspection | openpyxl 3.1.5, read-only use; bounded stdlib ZIP/XML inspection | Independent values/styles and chart references; never load/save to normalize output |
| Facts/artifacts | stdlib pathlib/os/hashlib/json | Configured app-owned directory, immutable bounded files and atomic read-back |
| UI/hosting | Small packaged HTML/JS; existing nginx/Compose static hosting | Same-origin iframe and proxy to existing facade; no UI framework |

Pin and verify these dependencies in the package/lock activation task; record transitive dependencies and installed-wheel compatibility. All dependency versions are selections, not claims of installed readiness. Current official library metadata supports Python 3.12. The acquired released bundle is reused; Debian WSL is only the Docker host, Windows runs development tests and headless browser automation.

## File Structure Plan

No empty scaffolding is created. New app source remains within its existing default 1,500 LLOC capability cap, <=300/module, <=50/function and McCabe<=10.

| Component | Paths | Responsibility / owner |
| --- | --- | --- |
| AppValues | `packages/craftreport-gridcraft/src/craftreport_gridcraft/values.py`, `codecs.py` | Frozen settings/target/layout/observation/artifact values and strict codecs; gridcraft |
| WorkbookMapping | `.../workbook.py` | Supported-shape admission, bootstrap and semantic presentation mapping; gridcraft |
| BrowserDriver | `.../browser.py`, `interactions.py` | Context identity, same-document real input/readback, official bridge lifecycle; gridcraft |
| ArtifactVerification | `.../artifacts.py` | Actual-byte capture/persistence, bounded read-only inspection and fresh browser reopen; gridcraft |
| AppFacts / AppProviders | `.../facts.py`, `providers.py` | Immutable external-effect facts, resource/evidence/guard routing; gridcraft |
| AppOperations | `.../operations.py`, `capability.py`, `__init__.py` | Operation bindings, capability factory/lifetime; gridcraft |
| AppComposition | `.../integration.py` | Real preparation/app runtime collaborators and provider composition, no business rules; gridcraft |
| ControlPanel | `packages/craftreport-gridcraft/resources/report.html`, `report.js` | Native labelled controls, status and official bridge receiver; gridcraft |
| Packaging | `packages/craftreport-gridcraft/pyproject.toml`, `README.md`, `docs/browser-support.md` | Wheel/resources/dependency entry point/support guide; gridcraft |
| ActivationGate | `quality.toml`, `breadth.toml`, `pyproject.toml`, `uv.lock`, `scripts/check_imports.py`, `scripts/check.py`, `tests/engineering/test_boundary_gates.py` | Exact package/example typed/linted/budget/import activation before source; root integration |
| Acceptance | `tests/gridcraft/test_mapping.py`, `test_facts.py`, `test_guards.py`, `test_operations.py`, `test_browser.py`, `test_installed.py` | Requirement-derived contract, actual browser and installed-client tests; declared test owner |
| Feasibility | `tests/gridcraft/test_feasibility.py` | Small disposable real released-browser gate, not copied fixture framework |
| Host configuration | `deploy/gridcraft-report/compose.yaml`, `nginx.conf` | Same-origin released app/control shell/facade routing, explicit configuration; deployment owner |
| Adopter workflow | `scripts/examples/run_live_gridcraft_report.py`, `gridcraft_report_host.py` | Reusable ordinary caller separated from owned launcher; exact executable owner approved by root |
| Documentation | `docs/quickstarts/Quickstart_How_to_run_a_live_GridCraft_report.md`, quickstart index, relevant README | Guide/example synchronization and tested availability; documentation owner |

`.../` above always expands to `packages/craftreport-gridcraft/src/craftreport_gridcraft/`. Production planning allocation: values/codecs180, workbook120, browser/interactions300, artifacts180, facts/providers280, operations/capability220, integration100 =1,380 LLOC. These are estimates, not allowances. HTML/JS is explicitly owned, reviewed and reported separately; moving Python logic there to evade caps is prohibited. Adopter caller/launcher target <=120 additional LLOC in an explicitly approved executable owner; root reconciles the shared development-gates total before activation. No additions to application, generic adapters or interfaces. If measured source does not fit, simplify at its responsibility seam or stop; no cap increase or alternate owner hiding is authorized.

## Components and Interfaces

| Component | Intent | Requirements | Dependencies / contracts |
| --- | --- | --- | --- |
| WorkbookMapping | Admit one bounded supported report and initial workbook | 1.2, 1.5, 2.1–2.5 | Inbound PreparedReport P0; external XlsxWriter P1; Service |
| BrowserDriver | Identified same-document actual effects | 1.1–1.4, 2.2–2.7 | Outbound released GridCraft/Playwright P0; Service/State |
| AppFacts / AppProviders | Trusted scoped observations and serialization | 2.7, 4.3, 5.1, 5.4–5.7 | Inbound kernel ports P0; outbound durable providers P0; Service |
| AppOperations / AppComposition | Same facade path and exact upstream pins | 3.1–3.9, 5.1–5.7, 6.1 | Inbound kernel/runtime P0; outbound preparation/policies P0; API/Service |
| ArtifactVerification | Actual bytes, separate persistence and reopen | 4.1–4.6 | Inbound app save P0; external openpyxl P1; Service |
| ControlPanel / Adopter workflow | Visible controls and reproducible integration | 3.1–3.9, 6.1–6.6 | Public facade P0; existing browser verification tools P1; API |

### WorkbookMapping: service contract and support profile

`validate_mapping(prepared: PreparedReport, layout: OwnedLayout) -> MappingPlan | AppIssue` is pure. `bootstrap(plan: MappingPlan, document_marker: str) -> bytes | AppIssue` uses XlsxWriter once. `MappingPlan` is frozen and holds exact source/prepared pins, cell-address/value/type/format tuples, chart references, expected semantic/style signatures and expected owned/unowned content signatures. It does not recompile or calculate supplied results.

The initial profile is one generated worksheet `Report`, one rectangular table, one line chart and a metadata region within `A1:L40`. A table has 1–8 rows and 1–4 columns; chart has 1–8 categories and 1–2 numeric series. The exact initial dimensions, source field kinds, series identities and chart references are fixed at document binding and advertised. Subsequent changes to these dimensions/kinds/roles or chart geometry are rejected before mutation; there is no truncation, padding, implicit range extension or silent rebootstrap. An empty input is supported only if the feasibility gate establishes the declared headers/note/no-data chart behavior; otherwise discovery marks it unsupported and admission rejects it.

The table occupies `A5:D13` according to actual bound dimensions; independent chart source cells occupy `F5:H13`; chart occupies `A18:H38`; title/designation uses `A1:H3`; run/document/definition/snapshot/prepared marker cells use `J1:L12`. Unused addresses remain reserved, not overwritten on every refresh. A known outside sentinel cell `M1` and a small supported outside object are included in the bootstrap acceptance fixture. Document identity is a random opaque marker inside the workbook plus the observed browser/session identity, not a bridge acknowledgment or title hash alone.

Initially supported table scalars are literal text, bool, bounded int64, losslessly round-trippable decimal, null, date and UTC datetime only to the precision actually proved by the gate. Unsupported kinds/precision are explicit before admission. Numeric values must have <=15 significant decimal digits and preserve their canonical declared value through float/text roundtrip and actual app save/readback; this admission check is necessary but actual file comparison remains authoritative. There is no rounding permission. Formula-marker text is written explicitly as text, never through automatic formula/URL conversion. Null table cells retain null type and use declared display semantics; chart nulls remain gaps. If the target cannot simultaneously preserve requested null/display semantics the mapping is unsupported. A timezone or subsecond value the app cannot preserve is rejected, never converted to a misleading naive value.

Supported theme properties are a closed subset of existing `TextStyle`, `ValueFormat`, `ChartStyle` and `GridStyle`: font/bold/color/fill/alignment/wrap, verified widths/heights, leading-minus numeric formats, declared date format, chart title/legend/series color/line width and grid visibility. Each property has proved/untested/unsupported status tied to the release/profile. `required_capabilities` is checked against this descriptor; unknown or untested required mappings reject before mutation. This is no promise that every upstream semantic property works in GridCraft.

Only bootstrap-generated compatible workbooks are bindable in this first slice. Arbitrary imported workbooks, unsupported external object types and structural edits require a new explicitly reviewed route. Supported cells/objects outside owned scope are inspected before and after updates; unknown structure is a conflict before mutation. The app never writes outside owned addresses/objects.

### BrowserDriver: actual route and identity

**Service:** `open_report(plan, configured_session) -> BrowserTarget | AppIssue`; `apply(plan, run: RunPins, before: TargetObservation) -> TargetObservation | AppIssue`; `capture(target, expected_run, purpose) -> SavedCandidate | AppIssue`; `observe(target) -> TargetObservation | AppIssue`; `aclose() -> None`.

`BrowserTarget` contains runtime `TargetIdentity(adapter_id, mode='browser', session_id, document_id)`, deployment/context/page IDs, navigation generation, exact origin, archive/loaded-build digests, profile and document marker. `OwnedLayout` binds report/table/chart identities, fixed addresses, shape and allowed outside structure. `TargetObservation` includes document observation revision, exact before/after fingerprints, run/prepared pins, real cell/chart/style findings and immutable evidence refs. Errors are closed codes with stage, affected location and effect disposition, not raw app exceptions.

Selected route: a same-origin packaged parent shell embeds the unmodified released app at `?host=parent`. The official open message bootstraps one workbook; subsequent updates use real keyboard/formula-bar inputs in that same iframe. Cell navigation verifies the selected reference independently; clipboard reads use fresh nonces and bounded deadlines. Typing is accepted only after observed identity and before-value checks. Chart structure stays fixed; its source cells change through actual UI. Browser readback must observe category/series references and chart appearance, not infer chart success from changed table cells.

The shell accepts only official event names from the exact iframe window and origin, validates bounded byte payloads and retains at most one armed save candidate in memory. It exposes no unrestricted cell or eval bridge. Actual Save is invoked through the released keyboard/menu path after arming capture; the bridge's ready/save/dirty messages are signals only. No open-applied or save-request ID is invented. Correlation requires exclusive document lane, one armed attempt, exact source window/build/marker and independently matching pinned bytes. Unexpected/multiple/late events, navigation, changed marker, unresolved dialog or unknown geometry fail closed. A normal picker/download route is not an automatic fallback; adopting it requires the same feasibility proof and Design amendment.

Every action rechecks page/frame/navigation/build and workbook marker. Before mutation, actual app-emitted inspection bytes and UI readback establish the owned content and supported outside-content signatures; they must match the expected observation. After mutation, repeat actual UI and app-file checks. App saves may change native saved/dirty indicators; an inspection save is explicitly recorded as an internal inspection effect with no user destination or exported-artifact claim. Its bytes stay in owned scratch storage. If inspection capture fails before mutation, no report cells change; after any dispatched edit, failure is partial/unknown and prevents applied advancement. The app's native saved indicator never proves host persistence.

The whole before/apply/after operation uses one per-document lane. Export/verify uses that same lane. External interactive edits cannot be locked by this process; repeated checks detect mismatches, and the design claims no distributed/user-edit fence. A race after a precheck can yield partial/conflict rather than atomic rollback. Only a complete matching after-observation advances the runtime's applied pin. Unexpected outside-content changes invalidate the effect even when owned cells match; no rollback may overwrite user edits.

### AppFacts and composed providers

App-owned facts are external-effect evidence, not a second operation journal. The canonical operation/receipt/result remains in the upstream durable kernel providers. Facts retain trusted deployment/subject, operation key/ID, target identity/layout generation, original run pins, action intent, observed stage/disposition, before/after fingerprints, artifact digest/size and evidence-file digests. Record intent before the first external action; append immutable observed fact after real inspection; never overwrite an earlier outcome. A small current-observation index is a projection of facts, not an alternate completion authority.

`AppFactStore.record(fact: AppFact) -> EvidenceRef | ServiceUnavailable` writes exclusive canonical JSON under an opaque generated ID, flushes/fsyncs, independently rereads/digest-checks, and only then returns the reference. Configured root is private to deployment; callers cannot supply paths. Files are bounded, subject/deployment bound, and fail unavailable on corrupt/unreadable/unknown schema. Missing versus unavailable remains distinct. Index replacement is atomic and read back; torn/orphaned index/fact relationships after restart remain recovery-required and cannot be promoted by scanning for a reassuring record. Screenshots/videos/actual-byte references resolve through opaque IDs with access checks; private bodies/credentials never enter public diagnostics.

The app package composes exact existing ports:

- `ResourceReader`: route only `gridcraft_document`, `gridcraft_artifact`, and `gridcraft_destination` locally under the owner-approved [export resource/evidence amendment](export-resource-evidence-amendment.md). Document resources expose durable observation revisions; destination resources expose the actual configured file's absent/present-digest/unavailable state; artifact resources identify destination-scoped publication slots with separately immutable operation-derived artifact IDs. Delegate all upstream kinds unchanged, including report-model's immutable `report_pack_source`/`report_pack_artifact_scope` observations. A document resource version denotes the last durable observation, not a lock on external UI. Handler rechecks actual app state before effects. Publication evidence resolves canonical retained facts with exact principal, operation, stage dependencies and complete observed completion pins; XLSX digests remain distinct from fact digests. The amendment's explicit one-process guard boundary and publication acceptance checks apply.
- `ExecutionGuard`: acquire outer locks for the complete sorted `(kind, identity)` request set, then acquire the upstream guard for its non-app subset; release in reverse order, including cancellation. Every host invocation uses this composed provider; never mix raw and composed guard entry points. The app lease checks its expected observation versions plus delegated `assert_current`. No storage transaction spans browser I/O. Actual UI identity/fingerprint checks remain additional mandatory effect preconditions.
- `EvidenceReader`: route the exact app evidence namespace to verified immutable facts/files and return one matching status per ref in order; delegate other refs. Every completion `EvidenceRef`, including each stage reference, binds the original operation/key, content digest and the complete declared receipt resource/version set at completion, not merely its app-owned subset. Obtain all completion pins through the composed ResourceReader; an upstream resource included in the receipt remains present with its authoritative pin. The kernel's exact-set check is authoritative. Reconciliation evidence likewise carries the complete observed declared set and links the original operation. Caller-supplied passed flags are never trusted. Missing artifact bytes cannot retain a passed verification.
- `ResourceEffects`: app handlers use their purpose-specific driver/fact collaborators; unknown generic app changes are rejected. Delegate snapshot/binding mutations unchanged. `ServiceHealth` composes actual bounded app-root/session observations with upstream checks; capability resolution uses verified descriptor statuses, not static package presence.

`journal`, `results` and `handoffs` are the original upstream providers without replacement. No upstream schema or undocumented storage writer is consumed. Composite construction occurs before `open_application`; trusted principal policy explicitly authorizes app document/artifact resources and visibility. Mixed-resource lock tests cover reversed requests, cancellation and reentrant mistakes. Nested facade calls never reacquire a resource lease already held: runtime scheduling invokes app operations after its local selection transaction/lease, and app preparation happens before document guard admission. The separate per-binding lifecycle start fence covers final running/generation recheck and the actual bounded Facade.invoke/operation-ID handoff, then releases before inspect/polling. For runtime-started apply, the declared resources are the immutable run, exact snapshot, both report pack resources and app document; no mutable binding resource lease is acquired. RunPins carry binding identity/generation. This prevents inversion with runtime.control's binding lease while pause waits for the lifecycle fence. Pause winning the fence prevents admission; an earlier start winning is in flight and yields pause_pending until resolution, with no later start after acknowledged pause. Rejection/exception releases the fence; lost admission acknowledgement remains inspectable uncertainty under the same retry identity. Any implementation seam that prevents this returns to the owning Design rather than bypassing guards.

### AppOperations and upstream composition

All inward results are recursively frozen; strict codecs reuse existing scalar conversion and kernel limits. Operation names below have contract version `1` and use existing REST invocation/MCP registration.

| Operation | Kind / request | Result and effect |
| --- | --- | --- |
| `gridcraft.discover` | Query; authorized configured session/document selection | Identities, support statuses/limits/reasons; no app mutation |
| `gridcraft.open_report` | Command; retained prepared operation/result/digest, session, requested document identity/layout, retry key | One bootstrap open plus observed identity; creates app document resource/facts only after verified effect |
| `gridcraft.apply` | Command; exact RunPins and expected document observation version | Typed observed apply result; real mutation+inspection facts; partial/unknown preserved |
| `gridcraft.verify` | Command; exact target/run and observation version | Fresh UI/internal inspection-save evidence; no caller export destination |
| `gridcraft.export` | Command; exact complete run/target version, authorized destination ID, overwrite policy | Actual persisted artifact identity, inspection/reopen findings and scoped policy result |
| `gridcraft.inspect` | Query; authorized operation/document/artifact ref | Retained facts/status/age, not an implicit fresh verification or mutation |

Settings are explicit origins/release hashes/profile, context ownership, root/destination allowlist, bounds, freshness policy and credentials/principal binding. No caller browser executable, arbitrary URL, script or filesystem root is accepted. Apply/export requests reference retained prepared results, never wire-supplied passed observations. Admission checks exact prepared digest/snapshot/definition/template/theme/pack/parameters/scope against RunPins, authorized artifact visibility and fixed support profile. An absent/mismatched prepared result fails without choosing latest or recompiling in the driver.

App `RunPreparer.prepare(binding, snapshot)` calls public `reports.prepare` through the existing facade with a deterministic retry key, inspects its retained result and maps it to upstream `PreparedRunInputs` exactly. It supplies no `PreparedReport` to runtime. `AppOperationCaller.start(run)` invokes `gridcraft.apply`; `inspect(operation_id)` reads canonical receipt/result plus trusted app evidence into upstream `EffectObservation`; `cancel(operation_id)` stops future local actions and reports observed cancellation without claiming to undo already-dispatched browser work. Only complete verified exact run/target/generation evidence sets verified_complete; stale completion remains historical. Runtime alone writes selected/applied state.

Public runtime controls remain `runtime.control`; the panel does not call a private driver method. Pause blocks new starts immediately, while an in-flight mutation reports its eventual complete/partial/ambiguous/failed result. Resume selects the runtime's highest complete producer version, not a panel queue. Stop changes generation/cancels according to upstream contract. Freshness is a pure view over `runtime.inspect` facts: threshold measure is configured as accepted age or last-complete-applied age; absent timestamps display unknown, never zero. The 10-second setting is opportunity cadence, not an apply deadline. Panel polling only reads state and never replays commands.

The panel uses native labelled buttons, keyboard focus, distinct pending/paused/error text and an accessible status region. It shows accepted/complete/selected/applied versions and attempt/completion times without conflating them. A click builds the same public invocation envelope, expected binding version and unique retry identity as an ordinary caller; pending inspection follows the accepted operation. Credentials are supplied at deployment/session boundary, never embedded in public JS, screenshots or persisted browser storage.

### ArtifactVerification and quality closure

`capture` produces `SavedCandidate(target, run_pins, purpose, bytes_digest, size, capture_fact)`. `stage(candidate) -> StagedArtifact | AppIssue` writes actual bytes exclusively to a private operation-owned staging path, fsyncs and reads back digest; it does not touch or expose the requested destination. `inspect(staged, plan) -> tuple[CheckObservation,...]` is independent of rendering; `reopen(staged, plan, new_context) -> tuple[CheckObservation,...]` opens those exact staged bytes in a new GridCraft page/document/context and compares actual observations. Only `publish(staged, destination: AuthorizedDestination, guard: GuardLease) -> ArtifactRef | AppIssue` creates the public artifact after the applicable final checks/policy permit it, then fsyncs and independently reads back the exact published digest. `ArtifactRef` includes opaque destination/artifact IDs, digest, size, originating document/build/run and retained evidence; public refs are not uncontrolled paths. A staged candidate is inspectable only by its authorized operator and never appears as released output.

Export holds the document lane from exact precheck through the save capture. Later publications remain accepted by the shared store; automatic app apply waits for the lane. Once actual bytes are frozen in private staging, live updates may resume while independent inspection/reopen uses those immutable bytes. This is no cross-app transaction. Export only accepts the currently complete, freshly verified selected run; requesting an older run against a newer live document conflicts rather than restoring an old workbook behind the user. Destination overwrite defaults to deny. Immediately before publication, reassert the existing destination/artifact guard, recheck its authorized expected digest/version and perform exclusive create or, only with explicit overwrite permission, atomic replacement of the exact verified staged bytes. Do not reacquire an already-held kernel lease. All prepublication inspection, reopen, policy, designation or CAS failures leave the requested destination unchanged. Publication readback must match the verified staged digest; a postpublication lost acknowledgement, fsync uncertainty or readback failure is ambiguous/failed persistence with its committed-or-uncertain destination identity retained, never a claim that no write occurred or a blind retry.

Before openpyxl/XML inspection, enforce compressed bytes<=4 MiB, <=256 ZIP members, <=32 MiB total declared/actual uncompressed bytes, no encrypted entries, no external links/macros and no unexpected executable/relationship schemes. Reject suspicious XML declarations/DTD and over-limit text before parser use. Inspect in memory without resaving; retain the original artifact digest throughout. Compare canonical source types/values, chart categories/series references and supported styles, not just a cached image or numeric cell count. Byte equality across app reserialization is not required; exact pinned semantic equality and actual bytes identity are.

App observations use existing policy `CheckScope`, `CheckObservation` and `evaluate`; closed check IDs remain definition/bindings/semantic_resolution/layout_fit/target_consistency/artifact_consistency/artifact_reopen/metric_methodology/compliance_statement. The app creates only trusted layout/target/artifact observations with matching content/resource/target/artifact/scope pins. It never grants release eligibility itself or accepts public passed flags. Changed target/artifact invalidates dependent checks. Imported methodology and external compliance evidence remain scoped/unevaluated as specified upstream.

Designation is finite: initial prepared output is visibly DRAFT with the upstream validation summary. For requested validated output, first prove content/layout/target and provisional save/inspection/reopen in private staging against the same pins; policy evaluation decides provisional eligibility. If eligible, apply the scoped validated designation through actual UI, then capture, stage, inspect and reopen final bytes again. Designation-only change must preserve content digest and all checked values/styles; re-evaluate policy using matching final target/artifact scope and final evidence. Only after those final checks pass may `publish` expose those exact final bytes under the destination guard/CAS, followed by destination readback and publication evidence. No circular claim uses provisional artifact evidence to certify final bytes. If any prepublication final pass fails, the destination stays unchanged and no validated artifact is released; retain private provisional/final failure facts. A permitted draft flow instead verifies visible DRAFT+summary in its own staged bytes, completes required byte inspection/reopen and publishes only clearly marked draft output with scoped failed/unevaluated quality findings. Neither designation bypasses input/access/destination or actual artifact verification rules.

## Feasibility, rollout and failure semantics

The first browser gate runs a small fixed fixture through the proposed real route before reusable driver expansion: bootstrap once, verify marker/sentinel/chart/style; change two numeric/text cells and run marker by actual UI in that document; observe new chart data and unchanged outside content; execute real Save, persist/read back the received bytes, independently inspect, reopen in another context and compare; deliberately alter an owned cell and reject a subsequent mismatched update. It includes clipboard/formula-marker text, one null gap and the chosen minimal supported styles. Resolve the recorded chart-before/category-copy failure against this actual route; no fixture-baseline blessing is a pass.

The gate records exact supported shape/types/properties and bounded timings. Its output is an evidence-backed support descriptor, with every unproved property untested/unavailable. Any required effect that cannot pass stops production driver/control/export expansion. Do not create extensive fallback routes or a bespoke app SDK to force a pass. A changed route or narrowed supported contract returns to independent Design review.

Operation/action bounds are explicit: one browser context per active app session, one document lane, one active save candidate; <=8 rows/4 table columns/2 chart series; text<=256 characters for this profile; action deadline60s and overall app operation180s initially; bytes as above; prepared result fetched through upstream's advertised result profile. No large prepared payload is copied into apply requests. ID/ref fields and request canonical bytes are bounded<=64 KiB; operation output facts<=256 KiB excluding separately retained media/bytes. Enforce limits in strict input/settings codecs and support validation before admission, with defensive actual-size checks later. Input publication remains governed upstream. These are supported-load decisions, not engineering cap changes or latency guarantees.

Before external dispatch, deterministic rejection has effect NONE. After a dispatched edit/save, timeout/navigation/lost acknowledgment is UNKNOWN or PARTIAL based on observed facts. No blanket retry retypes cells or repeats save. Kernel retry identity returns the original operation; explicit `runtime.reconcile` uses fresh guarded `gridcraft.verify` and immutable prior facts. Restart invalidates browser handles, marks recovered session unavailable/recovery-required and starts no automatic mutations. An authorized reconnect must identify the same marker/build/document and obtain fresh observations; replacement stays conflict. Failed/corrupt evidence cannot be recreated from expectations. Browser/context/process cleanup is idempotent, awaited and observed; unexpected fatal diagnostics or cleanup failure fail acceptance.

## Interaction and Verification Contract

| Action | Preconditions / identity | Real effect and independent oracle | Failure / retained evidence |
| --- | --- | --- | --- |
| Bootstrap | Authorized isolated released page, admitted prepared/layout pins | One document open, actual marker/table/chart readback and inspection-save | No bridge acknowledgment assumed; wrong document/shape blocked |
| Live apply | Exact RunPins, observed version, current owned/outside signatures | Same-document UI change, actual chart/value/style checks and app-file comparison | Partial/unknown conflict with before/after facts; no applied advance |
| Visible controls | Authorized binding/current expected revision | Same facade runtime.control, retained intent plus observed app outcomes | Pending distinct from applied; pause/resume/stop facts retained |
| Export | Current complete pinned run, lane and destination guards | Actual app-emitted bytes persisted/readback, independent inspection and fresh GridCraft reopen | Each failed stage separate; no synthetic/export-library substitute |
| Recover | Original operation facts, authorized exact target revalidation | Fresh guarded observation, linked reconciliation history | No blind replay; unknown target remains ambiguous/unavailable |
| Adopter demo | Installed core/app wheels, accepted real upstream providers, configured public packs | Ordinary MCP/REST + visible control browser clicks, snapshot/table/chart/save/reopen identity agreement | Real failure/recovery, screenshots/flushed video/diagnostics, owned cleanup |

## Requirements Traceability

| Requirement | Summary | Components | Interfaces | Flows |
| --- | --- | --- | --- | --- |
| 1.1, 1.2, 1.3, 1.4, 1.5 | Exact target/support/limits | AppValues, BrowserDriver, WorkbookMapping | discover/open/apply | gate, bind/admit |
| 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7 | Faithful same-document owned effects | WorkbookMapping, BrowserDriver, AppFacts | apply/verify | before/update/after |
| 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9 | Shared lifecycle/freshness | AppComposition, ControlPanel | runtime.control/inspect | start/pause/latest-resume/stop |
| 4.1, 4.2, 4.3, 4.4, 4.5, 4.6 | Pinned save/persist/reopen | ArtifactVerification, AppProviders | export/verify | save fence, frozen file, reopen |
| 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7 | Scoped trust/recovery/access | AppOperations, AppFacts, AppProviders | inspect/verify, policy evaluate | draft/release, restart/reconcile |
| 6.1, 6.2, 6.3, 6.4, 6.5, 6.6 | Installed adoption and real acceptance | Adopter workflow, ControlPanel, all app components | existing facade REST/MCP | installed guide/demo and independent validation |

## Testing Strategy

- Mapping admission tests compare independently fixed source values/types/order/provenance against cell/chart plans; exercise >15-digit/coercion hazards, formula/URL text, null/empty behavior, fixed-shape changes and unsupported styles before any app input (1.5, 2.1–2.5).
- Real feasibility and browser tests use exact downloaded release and isolated Windows headless Playwright profile. Prove actual selected-reference readback, same-document table/chart change, style/run markers, outside cell/object preservation and external conflict. Include the recorded chart-readback risk; no screenshot-only verdict (1.1–1.4, 2.2–2.7).
- Facts/provider tests use actual temporary files, fsync/readback/reopen, principal isolation, corruption/missing/unknown schema, crash before/after intent/external observation and index update. Mixed-resource tests cover reverse acquisition, cancellation, stale versions, outer/delegate routing and complete evidence-version sets for both completion and reconciliation. Deliberately omit or alter an upstream pin and prove the kernel withholds completion; correct full-set evidence must pass. No second journal or synthetic durable provider (5.1, 5.4–5.7, 6.1).
- Lifecycle browser journey publishes complete/incomplete/newer/out-of-order versions through real installed providers; clicks native panel controls; verifies no new start after pause including preparation/in-flight pause; latest-complete resume, stop, coalescing, late generation conflict and threshold-specific stale status with distinct actual times (3.1–3.9).
- Export tests publish a newer snapshot while the lane captures the selected run; compare actual staged bytes/table/types/chart/style/designation and reopen in an independent app context. Deliberate wrong-run save, duplicate/unsolicited bridge event, destination race, artifact corruption, missing bytes, reopen/policy failure and final validated-designation pass failure must withhold verified release and leave an absent/existing requested destination unchanged before publication. Prove a permitted draft publishes only matching DRAFT bytes, validated publication copies the exact final verified digest, final destination readback agrees, and postpublication acknowledgement/readback loss remains inspectable ambiguity without replay (4.1–4.6, 5.2–5.5).
- Installed-wheel ordinary REST/MCP acceptance composes accepted real snapshot/runtime/report providers and app package; no synthetic GuaranteeProviders or report preparer in the adopter path. Prove result/receipt parity, permissions, retries and retained evidence after restart. One deliberate disconnected-control variant must fail its critical assertion, then restore wiring and demonstrate success (6.1–6.5).
- Follow the exact quickstart and run the reusable caller/demo with AI disabled, one meaningful disconnect/partial recovery and bounded cleanup. Retain source/wheel/dependency/deployment/browser/page/document/run/artifact identities, actual commands/exit codes, screenshots, flushed video and safe diagnostics under ignored `artifacts/gridcraft-reports/<run>/`. No screenshots/media/credentials/private data in public docs. Headed coverage remains `MANUAL_VERIFY_REQUIRED` (6.2–6.6).

Canonical checks remain `uv.exe run --frozen python scripts/check.py --fast` and `--integration`, plus focused app tests and affected real browser acceptance. Activation extends typed/linted/import/budget/installed-wheel scope to the app before source lands. No full suite is rerun concurrently with heavy browser timing merely to fill slots. Task acceptance uses independent review and fresh matching-source evidence; final feature validation remains separate from this Design approval.

## Adoption and integration notes

The guide targets an integrator obtaining a live workbook and independently inspected frozen output. It leads with the observable result, gives one small public synthetic dataset/pack, explicit installed/auth/deployment prerequisites and a literal command, then verification, one failure/recovery and owned cleanup. The reusable Python caller uses existing public interfaces; launcher/demo fixtures are separate. Direct app MCP remains suitable for individual edits; the guide explains the facade's reusable prepared report, ordered pins, lifecycle and retained evidence without claiming protocol-level accuracy.

Package support docs report only observed release/profile properties. Before all dependencies and browser gates pass, keep guide paths planned and claims unavailable rather than publish an optimistic how-to. Root applies ledger/default-budget/import activation first, including exact executable/demo and deployment ownership. Existing prototypes remain untouched; no migration or deletion is authorized by this Design.

### Preparation evidence reused by app evaluation

Apply the independently reviewed report-model preparation-scope-amendment.md
(hash12A88B1ACFADCD718791B44E6F0EDE097641F6AE9B553F97F77A9A7BBA536300).
Before internal observations, authorize/read the original complete prepare
receipt and result, recompute prepared identity, independently inspect its
prepared-stage refs and require their entire agreeing tuple to match original
receipt.resources and the extracted snapshot/two-pack identities. Honor optional
preconditions without mistaking them for complete observations. Supply that
verified original preparation_scope to evaluate; preserve original preparation
finding scopes/refs. App observations remain exact-current-scope; app completion
refs bind its own operation and full current pins, with old refs only historical
dependencies. Use the exact policy selected before prepare and its canonical
validation-scope digest; changing artifact-required membership requires prepare
again. Actual producer tests remain app tasks6/9/12/14, not proved by pure policy.


### Accepted fixed first profile integration

Task4 follows profile-support-amendment.md, independently approved by
/root/review_preparation_wire at SHA256
863202AB1DC0E1EBFA2DC4E190A42BA86BCA4774C1885155FF8804D4F6B7A309.
Target-neutral preparation uses the existing support=None path; GridCraft applies
its own exact conditional profile admission without weakening supplied-descriptor
validation. The candidate freezes actual prepared fields, concrete literals/roles,
owned addresses and independent F/G chart data, with B7 nonnull and G7 a gap.
Trusted paired QualityEvaluation supplies DRAFT and the complete check summary;
PreparedReport alone is not invented as a source of quality findings. Mapping
therefore explicitly receives the trusted prepared/quality pair as specified.
The strict fixed profile is four rows/three columns/one series, with exact valid
text/int64 formats and theme equality. Every applied style/property needs actual
released-browser save/reopen evidence before advertising support. Candidate
approval alone is not a working-profile claim. Upstream task7 acceptance remains
a prerequisite; RunPins-consuming integration still waits runtime5.1. All original
actual-effect, packaging, ownership, budget and adopter gates remain unchanged.

The first candidate keeps Unicode categories Cc, Cf, Cs, Zl and Zp untested and
rejects them before mapping: control/newline/tab, format/bidi/zero-width controls,
surrogates and Unicode line/paragraph separators have no fit/rendering proof.
Use standard Unicode categories without stripping or normalizing source text.
The exact restriction belongs in the immutable profile declaration/disclosure
and negative tests. Ordinary bounded Unicode still requires the stated real
save/reopen and visible-fit proof; this is no upstream text-schema restriction.
Root's Pyright integration includes the new package source explicitly and adds
its source path for resolution, so app bodies and callers receive strict checks.

For isolated candidate proof only, the pure private _candidate_mapping performs
the same structural mapping used by validate_mapping; bootstrap renders those
candidate bytes without opening/binding an app. Ordinary validate_mapping still
returns an untested AppIssue while trusted operation support is untested. Tests
must not flip a supported flag to obtain proof. This is a private construction
seam for the required experiment, not an alternative public bind or support claim.
Profile declaration identity remains separate from operation support status.
Promotion requires matching actual proof and independent review; no promotion
framework is introduced, and pending RunPins integration remains explicitly open.

### Task 4 implementation seams

Runtime task 5.1 is now accepted. `OwnedLayout` contains the exact upstream
`RunPins` and a `BrowserTarget`; derived accessors avoid a second mutable copy of
their identities. The initial workbook marker and run cells use these values.
The pure app-specific settings, target, observation and artifact values live in
`app_values.py`, separated from the fixed-profile/mapping values in `values.py`
to retain the existing module limit. Both remain within the GridCraft owner.

`codecs.py` reuses the existing binding run wire contract and the prepared,
parameter and validation-scope digest functions. `workbook.py` calls its narrow
pin-comparison helper rather than reproducing upstream serialization. Exact
import-gate entries admit those helpers only in the codec module; pure values
still cannot import adapters, browser SDKs or operation implementations.

The installed support declaration is packaged at
`src/craftreport_gridcraft/resources/support.json`. This meaningful profile
resource does not introduce the later control-panel HTML/JavaScript. These are
implementation details of the approved AppValues/WorkbookMapping boundary;
they change no capability, budget, acceptance requirement or public operation.
Independent task review and matching browser evidence remain required before
profile promotion or task completion.
