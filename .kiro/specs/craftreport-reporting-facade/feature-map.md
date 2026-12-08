# CraftReport Feature Map

## Purpose and Status

This map describes **what a human or AI can ask CraftReport to do**. The separate [core structure map](core-structure-map.md) describes module responsibilities and dependencies. Feature names below are exploratory catalog keys, not approved API signatures or formal requirement IDs.

Status: research proposal, 2026-10-13. The shared Python implementation does not exist yet. Native app documentation and the earlier GridCraft prototype establish candidate capabilities, not implemented CraftReport coverage. Spec phase is `requirements-generated`, with requirements approved and Design discovery in progress. The foundation requirements use supplied data/metrics; local calculations, GIPS rule packs and richer operators remain future scope.

## Shared Reporting Features

| Capability family | Candidate high-level actions | User-visible result | Proposed owner |
| --- | --- | --- | --- |
| `data.sources` | Discover a configured source, inspect available fields, select a dataset. | Source schema, grain, period, units, provenance, access and availability findings. | Data contracts and source adapters. |
| `data.publish` | Accept a named dataset/grid from an external caller such as Jupyter. | Versioned snapshot reference, preserved schema and input validation findings; publication distinct from app-update completion. | Server HTTP ingress and shared data/application workflow; caller implementation remains external. |
| `data.snapshots` | Load, normalize, validate, capture a reproducible input snapshot. | Versioned dataset reference and input-quality evidence. | Data services; portfolio rules provide domain-specific checks. |
| `portfolio.metrics` | Select documented metrics, supply methodology parameters, calculate results. | Values and series with method versions, applicability, units, lineage, and calculation evidence. | Portfolio domain and calculation implementation. |
| `reports.definitions` | Define, parameterize, validate, reuse, and version a report. | A reusable declarative definition with precise diagnostics. | Reporting contracts and application use cases. |
| `reports.content` | Request summary metrics, grouped tables, charts, narrative, disclosures, and source notes. | Evaluated semantic report content tied to one run. | Report compilation. |
| `reports.templates` | Select a template and bind its required inputs and sections. | Repeatable report structure and template-conformance findings. | Reporting templates. |
| `reports.template_sources` | Load intentionally public examples or configured external private packs by qualified identifier/version. | Compatible validated templates with explicit source/publication policy and missing/conflict diagnostics. | Template registry, loader and application/deployment policy. |
| `reports.themes` | Select a profile and declared permitted overrides. | Resolved semantic styles and presentation-conformance findings. | Theme loader and reporting; each app maps styles to native objects. |
| `reports.outputs` | Preview, save, export, and inspect artifacts in supported target apps. | Visible output or saved artifacts with verified target identity and output findings. | Application workflow and selected app adapter. |
| `reports.live` | Start, pause, resume, stop, and inspect a visible report refresh. | Explicit live/paused/stopped/error status, with current snapshot identity and last successful update. | Runtime coordination; app adapters bind controls and update owned content. |
| `reports.evidence` | Trace a value, inspect issues, compare output revisions, inspect a completed run. | Input/method/template/theme/policy versions, validation scope, artifact references, and unresolved issues. | Evidence contracts, quality evaluation, and run persistence. |
| `apps.capabilities` | List apps, sessions, available features, formats, and constraints. | A version-specific capability catalog that distinguishes supported, untested, unavailable, and blocked actions. | App registry, adapters, and session services. |
| `apps.native` | Request an explicitly exposed, namespaced native action where enabled by policy. | Native result with the target, input validation, mutation scope, and audit record. | App adapter and application policy; optional breadth beyond portable report actions. |
| `interfaces.mcp` | Discover contracts, publish data, run/refresh/export and inspect completion from ordinary software. | Deterministic app-to-app operations and structured receipts, usable without AI. | Caller MCP interface over shared application use cases; distinct from native app MCP clients. |

Core features can exist without a running Craft app: loading data, calculating metrics, evaluating report definitions, and reviewing evidence. App-specific output features require a compatible adapter, session, and capability check.

Required first delivery paths are `reports.live`, XLSX in `reports.outputs`, and app-to-app `interfaces.mcp`. AI assistance is an optional consumer and cannot be required for execution. The external allocation/metrics framework and Jupyter are ordinary producers through shared contracts. [Delivery priorities](delivery-priorities.md) define imported calculation ownership; [Crystal delta](crystal-reports-delta.md) catalogs missing reporting semantics, and [data architecture options](data-architecture-options.md) separate transport, processing and persistence.

## External Data Publication and Deployment

External data/grid push is a confirmed API need. Jupyter is a caller outside the project; no notebook runtime, notebook integration or client SDK is implemented here. CraftReport exposes a proposed REST interface to accept typed snapshots and submit explicit report/grid refresh commands. Targets include the visible GridCraft workflow and, through the same core, WordCraft tables or other supported outputs. [External ingestion notes](external-data-ingestion.md) describe data, retry, validation and completion boundaries.

Docker Compose is the preferred deployment direction; PostgreSQL is the database option if durable relational state is needed. Supported Craft web builds can be served in separate project app services and verified in an isolated browser. A Windows connector remains the native-app mode. Native/headless MCP and web-tab engines have distinct session/control contracts. DuckDB and `dbt-duckdb` are excluded. No server, app service, browser harness or connector deployment is claimed by this map.

## Development Capabilities

| Family | Intended outcome | Evidence/ownership |
| --- | --- | --- |
| `development.verification` | Agent verifies real interaction, correct app/session, business effect, saved artifact, reopen and failure recovery. | Project testing steering and [verification workflow](verification-workflow.md); repeatable integration/browser/artifact checks after implementation. |
| `development.breadth` | Every real spec and top-level capability has lifecycle, ownership and closure disposition. | Root `breadth.toml`, overview/breadth steering; a gate is pending map approval. |
| `engineering.gates` | Typed Python, Ruff, pre-commit/CI parity and approved scoped LLOC/branching budgets. | Root `quality.toml` and engineering steering; tooling/limits remain explicitly pending. |

The ledger has two active specs: the umbrella with approved requirements and the operation kernel with approved requirements/Design and tasks generated for review. It also records planned module capabilities, a narrow existing GridCraft prototype and parked extensions. The remaining four approved roadmap scopes have no spec metadata yet. Lifecycle status and scope discovery do not imply implementation coverage.

## Future WordCraft Orientation

Public/private template separation applies to portfolio reports, letters and assessments alike. The public engine and generic examples work independently of private packs. Private template loading does not require a private core fork, and private source content is not automatically published with an exported report. See [template pack boundary](template-pack-boundary.md).

The user identified **letters and assessment reports** as the next topics after portfolio reporting. This is confirmed direction for extensibility, not approval to implement those features now or an assumption about assessment domain/scoring standards.

| Future feature family | Candidate high-level content | Shared core reuse | Domain-specific concerns to establish later |
| --- | --- | --- | --- |
| `correspondence.letters` | Recipient/sender fields, subject, reusable body sections, letter template, supplied facts and attachments. | Declarative definitions, field binding, templates, themes, WordCraft output, preview/export, versioning and review evidence. | Correspondence conventions, required fields, factual review and approval policy. |
| `assessment.reports` | Assessment subject/scope, evidence references, findings, reasoning, conclusions, and declared ratings where required. | Structured sections/tables/figures, evidence references, templates, themes, WordCraft output and validation status. | Assessment methodology, rating rules, source sufficiency, reviewers and applicable policies. |

Domain validation is selected by report type. Portfolio/GIPS checks are not defaults for letters or generic assessments. A content-only document can use the reporting core without a portfolio dataset or calculation stage. Narrative accuracy may require human evidence review; generated prose is not automatically verified truth.

## Five Independent Quality Dimensions

| Priority | Feature family | Candidate review evidence | Not established by this dimension |
| --- | --- | --- | --- |
| Layout | `quality.layout` | Rendered pages, bounds, readability, pagination, repetition, overflow, output-specific checks. | Calculation correctness or GIPS compliance. |
| Template | `quality.template` | Required bindings, reusable sections, version compatibility, fixtures with varied content. | Correct input data or financial assumptions. |
| Consistency | `quality.consistency` | Same snapshot and method versions across outputs, metric reconciliation, declared units and theme profile. | Accuracy of a consistently wrong method. |
| Compliance | `quality.compliance` | Applicable GIPS/policy rules, disclosures, referenced evidence, missing facts, required review. | Firm-wide compliance from a single report or partial checklist. |
| Accuracy | `quality.accuracy` | Data reconciliation, independent numerical references, boundary cases, invariants, explicit tolerances. | Professional page composition or complete disclosures. |

A missing or unevaluated check is distinct from a passing check. The release policy still needs requirements review. Draft availability, numerical validity, output fidelity, and authorization for a compliance statement are separate results.

## Craft Application Coverage

The following inventory covers the twelve installed app folders observed on this workstation. Installation alone does not establish current version, automation compatibility, renderer quality, or a CraftReport adapter implementation.

### Reporting and Publication Targets

| App | Candidate reporting role | Documented native feature families | Automation evidence | Current evidence level and important limits |
| --- | --- | --- | --- | --- |
| GridCraft | Workbooks, tables, charts, live dashboards, companion calculations. | Ranges, formulas, formatting, charts, names, filtering, workbook persistence, printing/export. | [MCP](https://github.com/storytold/gridcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/gridcraft/blob/main/docs/control-protocol.md). | Earlier installed-version prototype verified a narrow live-data/chart/checkbox/XLSX workflow. Broader reporting coverage and export fidelity remain untested. |
| WordCraft | Narrative tear sheets and paginated reports. | Styled text, tables, pictures, sections, headers/footers, references, review, document/PDF output and page render. | [MCP](https://github.com/storytold/wordcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/wordcraft/blob/main/docs/control-protocol.md). | Documented only. Installed-version behavior, document-position mapping, layout overflow, and export fidelity need tests. |
| DeckCraft | Investment committee briefings and presentation versions of a report. | Slides, layouts/masters, themes, charts, tables, images, notes, presentation/PDF/image output. | [MCP](https://github.com/storytold/deckcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/deckcraft/blob/main/docs/control-protocol.md). | Documented only. Slide composition and inheritance require a target-specific layout contract. |
| PdfCraft | Assemble, inspect, review, and distribute final PDF artifacts. | Page assembly/extraction/reordering, bookmarks, metadata, text search, annotations, forms, rendering. | [Agent tools and desktop control](https://github.com/storytold/pdfcraft#built-for-agents-too), [MCP](https://github.com/storytold/pdfcraft/blob/main/docs/mcp.md). | Documented only. Desktop control is a separate surface; do not assume the other apps' connected-MCP invocation. This is not evidence of Office conversion or universal PDF preflight capability. |
| DesignCraft | Publication layouts and potential advanced pagination. | Pages/spreads, text frames/stories, styles, grids, columns, swatches, publication/PDF/image outputs and overset inspection. | [MCP](https://github.com/storytold/designcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/designcraft/blob/main/docs/control-protocol.md). | Documented only. [Official gaps](https://github.com/storytold/designcraft/blob/main/docs/gaps.md) require a feasibility test before relying on it for production pagination. |
| VectorCraft | Reusable diagrams, vector figures, and graphical report assets. | Paths, shapes, text, layers, swatches, styles, vector/PDF/raster output. | [MCP](https://github.com/storytold/vectorcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/vectorcraft/blob/main/docs/control-protocol.md). | Documented only. Explicitly select visible or headless mode; it is an asset target, not a general portfolio calculation engine. |

### Other Independently Selectable App Extensions

These apps demonstrate the breadth the registry can accommodate. Their media-specific features do not need to become mandatory capabilities of every report target.

| App | Native feature families and possible report contribution | Automation evidence | Evidence level |
| --- | --- | --- | --- |
| PhotoCraft | Raster images, layers/masks, crop/resize, adjustments, text/shape assets. | [MCP](https://github.com/storytold/photocraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/photocraft/blob/main/docs/control-protocol.md). | Documented only; image preparation extension. |
| LightCraft | Image catalog/metadata, development controls, image exports and contact sheets. | [MCP](https://github.com/storytold/lightcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/lightcraft/blob/main/docs/control-protocol.md). | Documented only; library ownership and contact-sheet constraints require explicit checks. |
| CADCraft | Geometry/entities, dimensions, drawing tables, layers, layouts/viewports, technical exhibits and plotting. | [MCP](https://github.com/storytold/cadcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/cadcraft/blob/main/docs/control-protocol.md). | Documented only; coordinates, units, and import preservation are app-specific. |
| FilmCraft | Timeline assembly, titles, captions, review markers, video and frame artifacts. | [Control and MCP](https://github.com/storytold/filmcraft/blob/main/docs/control-protocol.md). | Documented only; timecode, export jobs, and media formats need their own contracts. |
| SoundCraft | Tracks, clips, markers, mixing, loudness analysis, audio artifacts and spoken briefings. | [MCP](https://github.com/storytold/soundcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/soundcraft/blob/main/docs/control-protocol.md). | Documented only; audio-device behavior differs between live and headless sessions. |
| EffectCraft | Compositions, animated text/figures, layers, keyframes and rendered motion assets. | [MCP](https://github.com/storytold/effectcraft/blob/main/docs/mcp.md), [control](https://github.com/storytold/effectcraft/blob/main/docs/control-protocol.md). | Documented only; rendering and exchange-format limitations require representative tests. |

Proposed rollout: prove required live GridCraft, XLSX and app-to-app MCP paths first, with AI disabled. WordCraft paginated output follows when its first use case is bounded; evaluate DeckCraft and PdfCraft when output requirements justify them. Keep other apps discoverable candidates with explicit support status. This sequence is a proposal, not approved implementation scope.

## Portable Features and Native Features

- A semantic `table`, `chart`, `paragraph`, or `figure` describes report intent. An adapter supports an explicit subset with specified constraints.
- A native GridCraft pivot, WordCraft review operation, VectorCraft path, or FilmCraft timeline has app-specific semantics. Expose such features under their app namespace when intentionally supported.
- Shared transports do not make native commands interchangeable. Adapters own command names, authentication, argument mappings, object identity, and target-specific behavior.
- The common contract must not shrink to the weakest app's capabilities or promise that all targets can express every feature. Evaluate the selected target against the requested report.
- Missing required features produce diagnostics before mutation. An acceptable alternative format or degraded result must be explicit in the report policy.
- Native editing of report-owned content can invalidate prior evidence. Define scope preservation and revalidation before such operations qualify as reporting features.

## Capability Catalog Proposal

A future capability entry should identify:

1. App/adapter identity and versions; selected visible/headless mode; session and document identity when applicable.
2. The semantic or native feature name, contract version, accepted inputs, output type, and whether it mutates anything.
3. Availability and evidence level for that app version and mode, including the reason a feature is blocked or untested.
4. Relevant format, size, authentication, threading, concurrency, and document-model constraints.
5. Preview/export/persistence checks available for that feature, with test evidence references.

A native command catalog is useful discovery input. A command count or a menu item is not proof that the corresponding semantic report workflow works correctly.

## First Portfolio Reporting Flow

Describe report -> select inputs and methods -> capture input snapshot -> validate data -> calculate and independently check metrics -> evaluate disclosures -> compile template/theme -> negotiate target capabilities -> render -> verify outputs -> review release status -> save/export.

Every target in a coordinated run consumes the same identified metric results. Editable workbook formulas, if later supported, need an explicit authority and reconciliation policy. A document and workbook that independently recompute ungoverned methods do not establish consistency.

Live reporting adds a refresh lifecycle and visible controls to this flow. It must identify complete updates and partial failures, preserve content outside the declared report scope, and keep a saved snapshot separate from a continuing feed.

## Scope Questions Still Open

The actual-performance/backtest distinction, audience, metric inventory, producer/input contracts, applicable GIPS context, release policy and additional formats beyond required live/XLSX paths remain pending. Financial accounting, forensic accounting, invoices, book reports and tax sheets are parked domain candidates alongside later DIN-style letters/assessments; see delivery priorities. Their catalog keys are `accounting.reports`, `forensic_accounting.reports`, `invoicing.documents`, `books.reports` and `tax.sheets`. This map adds breadth and ownership clarity without deciding those domain rules.
