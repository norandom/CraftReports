# Brief: craftreport-reporting-facade

## Status and Confirmed Direction

Current phase: requirements generated and approved by the owner's subsequent contextual acceptance. Design discovery is in progress; no Design/tasks/implementation approval is inferred. The owner selected a reporting foundation using supplied data/metrics, latest-complete resume after pause, and marked-draft export with validated release blocked by failed/unevaluated required checks. Local calculations and built-in GIPS rules are deferred. See [requirements](requirements.md) and [generation review](requirements-review.md).

Discovery captured and specification initialization authorized. The user selected **declarative report definitions + AI/API access**. The first domain is advanced portfolio reporting. The five professional priorities are **layout, template, consistency, compliance, and accuracy**. The user identified **GIPS** as the relevant performance-reporting standard.

The user clarified required paths: **visible live dashboards, XLSX export and app-to-app MCP**. AI is optional; required paths work without a model. A separate Python allocation framework supplies data and different metrics. Financial/forensic accounting, invoices, book reports and tax sheets extend future domain orientation; DIN-style letters remain later WordCraft scope. [Delivery priorities](delivery-priorities.md) capture these boundaries, [Crystal Reports delta](crystal-reports-delta.md) identifies behavior/logic gaps, and [data architecture options](data-architecture-options.md) assess ORM, functional/OOP structure and database choices. The earlier conditional PostgreSQL preference is being reconsidered; avoiding handwritten SQL is confirmed, no replacement database or ORM is selected.

The user further confirmed that modularity and breadth are essential: a shared core must interface with N Craft applications through their respective features. Keep a separate product feature map and code/core structure map. Distinguish data-source handling, portfolio/domain semantics, calculation implementations, incoming API/tool interfaces, and Craft app integrations. Polars is the requested processing direction; dbt and CQRS are possibilities to evaluate if needed, not confirmed mandatory dependencies.

The user identified letters and assessment reports through WordCraft as subsequent topics, for orientation. Preserve that extension path: generic content/templates/themes/evidence and app integration must work without mandatory portfolio calculations or GIPS rules. This does not add implementation scope or choose the assessment methodology.

The user requires pushing data/grids into the shared core from external callers such as Jupyter through REST or a similar interface. Jupyter remains outside this project: no notebooks, kernels, widgets, Jupyter integration or client SDK are implemented here. CraftReport owns the server API, validation, snapshots and report/grid update status. The preferred deployment direction is Docker Compose, with PostgreSQL if a database is needed. DuckDB is explicitly excluded, including `dbt-duckdb`; do not reintroduce it as an alternative. [External data ingestion and deployment notes](external-data-ingestion.md) capture the integration boundaries.

CraftReport is intended as a public project, with some templates private. Keep public engine/contracts/examples separate from externally supplied private template packs and deployment/runtime data. The engine must operate without private packs; private content is loaded through configurable sources using the same validation contract. Private packs are runtime input rather than public package/image contents. No license or publication action is inferred. [Template pack boundary](template-pack-boundary.md) records this direction.

The user supplied a consistent-UI/cc-sdd workflow and requires agent-driven end-to-end development verification. Craft apps may have their own Compose-served web builds and project-isolated browser sessions; native desktop connection is an additional mode, not the only deployment. Verification must prove same-session interactions, real effects, actual exported/saved artifacts and reopen/read-back. A native/headless MCP engine cannot substitute for web UI evidence. [Verification workflow](verification-workflow.md) records the adaptation.

The user also requires a breadth lifecycle/ownership ledger, feature/capability LLOC budgets, typed Python, Ruff and mandatory pre-commit checks. Root `breadth.toml` and `quality.toml` are draft contracts. Initial size/branching limits were requested for review; no numeric limits, map or executable gate is approved/implemented yet. Recurring rules are recorded in steering and generation templates without advancing Kiro phase approvals.

The requested investigation is retained in [feature-map.md](feature-map.md), [core-structure-map.md](core-structure-map.md), and [research.md](research.md). Their structure and rollout suggestions remain proposals for requirements/design review.

This brief records intent and proposed acceptance topics. It is not approved requirements, an approved design, a claim of GIPS compliance, or evidence that CraftReport has been implemented.

## Problem

The project owner needs repeatable, professional portfolio reports with the discipline associated with Crystal Reports. Reporting should require expressing the desired information and presentation at a high level rather than programming individual cells, document paragraphs, chart operations, or application commands. AI agents should use the same validated interface as other callers.

An attractive workbook is insufficient. The owner needs trustworthy source data, advanced portfolio metrics, reusable templates, consistent presentation, applicable disclosures, and evidence that the calculations and rendered reports are correct.

## Current State

- The repository contains a narrow GridCraft live-dashboard prototype, a saved workbook, a JavaScript updater, and PowerShell launch/stop scripts.
- Earlier session evidence demonstrated visible cell updates, a persistent line chart, a worksheet checkbox that pauses/resumes the feed, and Save As through GridCraft's connected MCP bridge.
- The prototype hardcodes its sheet, cells, simulated data, formulas, layout, and timing. It is a feasibility example, not a portfolio calculation engine or reporting framework.
- No CraftReport Python/Polars core, report-definition schema, theme loader, formal metric validation, or GIPS rule pack exists in this repository.
- No active specifications or core steering files existed when this discovery began. Product, technology, and structure steering will need establishment before implementation planning.
- WordCraft integration and professional pagination/export behavior have not been verified in the installed environment.

## Desired Outcome

CraftReport is a reporting facade over Craft applications. A human or AI describes a reusable report, its data, analytical methods, parameters, template/theme, destinations, and quality policies. CraftReport validates that request, prepares a consistent result, renders it through supported Craft apps, and provides reviewable evidence about the result.

The interface is declarative in the first release. A visual report designer is a possible later consumer of the same contract. Python and Polars are the user's requested implementation direction; this specification starts by defining user-observable behavior and the high-level interaction contract.

Portfolio tear sheets are the first reference use case. Advanced methods inspired by Marcos Lopez de Prado and, provisionally, Giuseppe Paleologo are candidates. Named authors are not sufficient metric specifications: each selected method will need an exact reference, applicable inputs, methodological choices, validation cases, and limitations.

## Approach

**Selected interaction approach:** declarative report definitions with AI/API access. The definition expresses reporting intent instead of low-level application commands. Syntax, schemas, transport surfaces, packaging, and internal module ownership remain design-phase decisions.

**Suggested guided progression:**

1. Agree on one portfolio reference report, its audience, data, and applicable reporting obligations.
2. Generate and review testable requirements for the interface and its five quality gates.
3. Define the common reporting contract and application capability boundaries in design.
4. Establish versioned templates, theme profiles, methods, and evidence requirements.
5. Prove a small end-to-end report with numerical fixtures and rendered/exported output before expanding the metric catalog.

The user chose definitions and AI/API access over a visual designer or both interfaces in the first release. This avoids making designer interaction and layout editing prerequisites for the reporting contract. It does not waive the professional quality expectations.

## Scope

- **In:** reusable high-level report definitions; parameters and data bindings; template and theme selection; declared methods and quality policies; validation/preview/run/export/refresh interaction; visible status and evidence; common behavior across supported app adapters.
- **First reference inputs:** externally supplied portfolio datasets and metrics. Local method calculations, detailed financial tear-sheet requirements and built-in GIPS rules are deferred to bounded domain work.
- **Requested implementation direction:** Python/Polars and a shared core that loads configurable themes and drives Craft applications through their automation interfaces.
- **Out of this specification's initial boundary:** a visual designer, a replacement spreadsheet or word-processing engine, exhaustive quantitative-method implementation, blanket support for every Craft app command, and automatic certification of a firm's GIPS compliance.
- **Not established:** Crystal Reports file-format compatibility, a complete Crystal Reports feature clone, target connector inventory, or guaranteed identical pagination across different application engines.

## Professional Quality Gates to Turn into Requirements

The following discovery review candidates informed the generated foundation requirements. Broader financial-method and standards checks remain deferred; the requirements document owns current acceptance scope.

| Priority | Expected observable outcome | Candidate evidence |
| --- | --- | --- |
| Layout | Titles, tables, charts, disclosures, and page furniture are legible and fit their intended output. Pagination and overflow have deliberate behavior. | Rendered page review, clipping/overflow checks, repeated-header and page-break fixtures, export comparison. |
| Template | A versioned template can be reused with different portfolios, parameters, and datasets without rewriting application operations. | Multiple datasets, long labels, empty/short histories, changed reporting periods, template migration fixtures. |
| Consistency | Each output uses the declared semantic theme, units, precision, methodology, and data snapshot. Document and workbook outputs reconcile. | Resolved profile inspection, cross-output metric reconciliation, persisted definition/theme/method versions and snapshot identifiers. |
| Compliance | Applicable reporting rules and disclosures are evaluated against supplied evidence, with unresolved obligations visible. | Rule-by-rule applicability and evidence results; documented policy edition; human review where required. |
| Accuracy | Source data and calculations are validated independently of presentation, and unavailable results cannot masquerade as valid numbers. | Input reconciliation, independent numerical references, boundary cases, invariants, explicit tolerances, traceable lineage. |

### Data and Calculation Validation Topics

- Establish what each source represents: observations, valuations, positions, trades, cash flows, fees, benchmarks, or research output.
- Declare source provenance, observation timing, reporting period, currency/FX treatment, missing-data handling, duplicate handling, and valuation/calendar conventions where relevant.
- Specify performance basis and methodology, including gross/net treatment, benchmark and risk-free inputs, annualization, compounding, cash-flow treatment, and risk-model assumptions for selected metrics.
- Validate selected advanced methods against independent reference cases; record methodological dependencies and uncertainty rather than presenting research diagnostics as compliance proof.
- Define calculation tolerances by metric and units. Re-evaluating the same implementation twice is not independent validation.
- Preserve reproducibility through the report definition, input snapshot, method version, parameters, and relevant randomness controls.
- Make errors, insufficient history, unavailable evidence, and stale inputs explicit. Do not replace them with reassuring zeros or undifferentiated PASS labels.

### Reporting and Review Topics

- A layout check does not establish numerical accuracy; a numerical check does not establish disclosure completeness; a rule-pack check does not establish firm-wide compliance.
- Separate preview/draft availability from the eventual eligibility of an output for release. The exact blocking and approval policy needs requirements review.
- A saved report needs an identifiable data snapshot; a live dashboard may continue updating. Snapshot/export behavior and pause/resume semantics must be explicit.
- Report status and evidence should identify the scope checked, failed or unevaluated checks, and which definition and output they concern.
- Define how reruns and live updates preserve authored content, identify report-owned regions, and expose partial failures. Do not assume transactional behavior from app command batching.

## Configurable House Style

The user-supplied [financial-modeling-sheet reference](https://github.com/norandom/Skills/tree/main/financial-modeling-sheet) informs a selectable preset. Its semantic roles, profile separation, named styles, structure, formatting, and presentation checks should be configurable data rather than hardcoded rules in the analytical core.

Theme discussion should cover semantic roles, typography, colors, numeric/date formats, units, chart styles, grid layout, document layout, navigation, disclosures, and conformance policies. A report theme concerns document content, not merely application light/dark preferences.

Document layouts and spreadsheet layouts need distinct mappings for the same reporting meaning. Spreadsheet coordinates should not become universal document-layout rules. Theme changes must not silently change the calculation method or data.

Reference text/assets must not be assumed redistributable without checking their licensing. Capturing a configurable preset's behavior does not require vendoring the original skill.

## Boundary Candidates

- Report definitions and the common human/AI interaction contract.
- Theme/template loading and semantic presentation profiles.
- Portfolio data preparation, method catalog, and independent numerical validation.
- GIPS applicability, reporting rules, disclosures, and evidence tracking.
- GridCraft, WordCraft, and future application adapters and capability discovery.
- Report execution, rendering/export verification, live refresh, and run evidence.

These are candidates for later design commitments or separate specifications. One shared core does not require one oversized implementation task list.

## Out of Boundary

- Rewriting Craft applications or assuming their command sets and authentication mechanisms are interchangeable.
- Making investment recommendations or automatically approving portfolio strategies.
- Inferring complete GIPS compliance from a styled tear sheet or from a partial automated checklist.
- Silently generating arbitrary executable code from report definitions as the no-code default.
- Implementing all methods associated with a named author without identifying which results the first report needs.

## Upstream / Downstream

- **Upstream:** the user's reporting policies and house-style reference, applicable GIPS materials, selected quantitative-method references, source data, and the supported app versions and automation capabilities.
- **Downstream:** portfolio tear-sheet templates, additional domain reports, other Craft app adapters, a possible visual designer, and reusable AI tools that call the same report contract.

## Existing Spec Touchpoints

- **Extends:** none; this is the first specification.
- **Adjacent:** the existing GridCraft live-update prototype remains historical feasibility evidence and an eventual migration candidate. It is not automatically the architecture of CraftReport.

## Constraints and Viability Findings

- Windows-first local Craft application use and visible live reporting are grounded in the user's prototype experience.
- Use Python/Polars for the future core/data-processing implementation. Pin supported dependencies during design, not based on assumptions in this brief.
- Application adapters must expose supported capabilities and reject unsupported report features instead of silently dropping them.
- [GridCraft control](https://github.com/storytold/gridcraft/blob/main/docs/control-protocol.md) and [WordCraft control](https://github.com/storytold/wordcraft/blob/main/docs/control-protocol.md) expose JSON-lines command interfaces, but their authentication and request limits differ. Runtime compatibility needs version-specific testing.
- The [WordCraft MCP contract](https://github.com/storytold/wordcraft/blob/main/docs/mcp.md) and [GridCraft MCP contract](https://github.com/storytold/gridcraft/blob/main/docs/mcp.md) need separate mappings. Published primitives do not prove professional report fidelity.
- Treat pagination, content fitting, repeated headers, group breaks, and cross-format exports as verification obligations rather than presumed adapter capabilities.
- No numerical-performance or scalability guarantee is established by this discovery. Dataset sizes, acceptable latency, and deployment constraints remain to be agreed.

## Standards and Research References

- [CFA Institute: GIPS overview](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/overview-of-the-global-investment-performance-standards): compliance depends on applicable obligations across the firm, not a fixed tear-sheet grid.
- [GIPS Standards Handbook for Firms](https://www.gipsstandards.org/standards/gips-standards-for-firms/gips-standards-handbook-for-firms/): distinguish reporting support and evaluated rules from a claim of compliance or partial compliance.
- [CFA Institute: Standard III(D), Performance Presentation](https://www.cfainstitute.org/standards/professionals/code-ethics-standards/standards-of-practice-iii-d): performance presentation and supporting records/disclosures are substantive concerns.
- [SAP: Crystal Reports design model](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/4760a0d86e041014910aba7db0e91070.html): use reusable report structure as a benchmark for professional reporting behavior, not a promise of proprietary compatibility.
- [SAP: report/page sections](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS_FOR_ENTERPRISE/14191c53df3a4d13aeb24ea3bef63abd/478e1e176e041014910aba7db0e91070.html?version=4.3.3): the distinction between report-wide and repeated page content informs pagination test candidates.
- [Lopez de Prado: publications](https://quantresearch.org/Publications.htm): identify exact methods and prerequisites during metric selection.
- [Polars: lazy data processing](https://docs.pola.rs/user-guide/lazy/using/): candidate processing foundation, not validation evidence for a selected portfolio method.

## Deferred Domain Decisions and Additional Outputs

1. Is the first report actual investment performance, research/backtests, or both with explicit separation? The question has been posed; no answer is inferred yet.
2. Who consumes the first tear sheet: internal research, investment committee, existing clients, or prospective investors?
3. Which entity and GIPS reporting context apply, and which official edition, guidance, reporting period, and supplied policy evidence must be supported?
4. Which portfolio metrics and exact Lopez de Prado/Paleologo methods are essential to the first report? Confirm the intended Paleologo reference.
5. What source datasets and calculation references are available for validation?
6. Live GridCraft and XLSX paths are required, as is app-to-app MCP; AI is optional. Do initial outputs additionally require WordCraft or PDF? Those destinations remain undecided.
7. Foundation policy is settled: required failed/unevaluated checks permit marked draft export and block validated release. Future domain specs must identify their applicable checks and any additional human evidence/review obligations.

## Next Kiro Step

Requirements approval is recorded and core steering is consolidated. Latest is producer-ordered within a feed, with older arrivals rejected and known duplicate retries returning prior receipts. The owner approved the five-part [decomposition roadmap](../../steering/roadmap.md); [operation-kernel requirements](../craftreport-operation-kernel/requirements.md) are now approved and its [Design](../craftreport-operation-kernel/design.md) is approved, with [tasks](../craftreport-operation-kernel/tasks.md) generated for review. The other four child scopes remain uninitialized. Formal Design/tasks/implementation remain phase-gated; the [modular blueprint](architecture-blueprint.md) supplies proposals for those bounded reviews.
