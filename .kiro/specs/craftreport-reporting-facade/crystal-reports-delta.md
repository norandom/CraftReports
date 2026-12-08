# Crystal Reports Delta: Capability, Behavior and Logic

Assessment: 2026-10-13. Baseline: SAP Crystal Reports 2025 documentation, with server/platform capabilities labeled separately. This is a researched planning comparison, not hands-on Crystal testing or formal requirements/design approval.

## Overall Assessment

Crystal's professional benchmark is a defined reporting execution model plus a mature designer/renderer/export surface. CraftReport currently has discovery documents and a narrow historical GridCraft live/chart/checkbox/XLSX prototype, not a reusable Python reporting engine. Most proposed core features therefore have implementation gaps as well as the semantic gaps below.

CraftReport's opportunity is a shared, testable contract for external Python data, visible live Craft sessions, deterministic app-to-app MCP, typed results and reproducibility evidence. These are prospective strengths, not demonstrated superiority. Crystal can refresh data, use saved data and be embedded through SDKs; do not position it as static-only or integration-free.

The user's required paths are live dashboard, XLSX export and app-to-app MCP. AI is optional. Financial/forensic accounting, invoices, book reports, tax sheets and later DIN-style letters broaden domain orientation without making them all first-release requirements. See [delivery priorities](delivery-priorities.md).

## Delta Matrix

Gap classifications: **implementation** = named direction but absent core; **semantic** = behavior still unspecified; **adapter** = target needs real proof; **deferred** = intentional scope exclusion; **extension** = potential differentiated behavior, not product parity claimed.

| Area | Crystal benchmark | CraftReport current/proposed state | Gap and recommended disposition |
| --- | --- | --- | --- |
| Design/authoring | Visual design and preview alongside reusable report structure. [Guide](https://help.sap.com/docs/r/p/SAP_CRYSTAL_REPORTS). | Declarative definitions selected; visual designer deferred; schema/compiler absent. | Implementation/deferred: define fields, sections, bindings and actionable diagnostics first; don't call a JSON editor full designer parity. |
| Data access and joins | Data-source selection, linked tables and partial filter pushdown. [Connections](https://www.sap.com/documents/2025/04/029d7b47-007f-0010-bca6-c68f7e60039b.html), [linking](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/474c2bc66e041014910aba7db0e91070.html). | External push/source ports and Polars proposed. | Implementation/semantic: grain, cardinality, keys, orphan handling and double-count prevention; bounded joins before connector breadth. |
| Filters, grouping, totals | Selection, sorting, grouping and summaries in a specified processing stage. [Pass 1](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/4775cbb16e041014910aba7db0e91070.html). | Semantic tables/charts named; operators/order largely undefined. | Semantic: distinguish row filter vs group filter, sort-before-window, running vs group totals, subtotal basis and empty groups. |
| Formula evaluation | Explicit record/print-time stages and evaluation ordering. [Evaluation time](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/474ab1d26e041014910aba7db0e91070.html). | Python/Polars methods and template compilation proposed. | Semantic: calculation dependencies, cycle detection, null/error rules and materialized results before rendering. Define report totals separately from page/display labels; no silent Crystal formula compatibility. |
| Parameters | Editable/read-only parameters; data changes can query again while presentation changes use saved data. [Parameter panel](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/e7aabed414da4c95955b2213e7a87a2a.html). | Parameters are a catalog feature, not a concrete contract. | Semantic: types/defaults/ranges/required values, dependencies and invalidation scope; reject invalid combinations before mutation. |
| Subreports/composition | Linked or independent subreports combine data/content. [Subreports](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/47797a9d6e041014910aba7db0e91070.html). | Reusable sections/templates intended; reusable component evaluation undefined. | Semantic/deferred: component inputs, parent/group scope and version binding; avoid per-row query multiplication. Complex nesting need not enter first slice. |
| Pagination/document behavior | Section visibility, keep-together, blank suppression and bottom-of-page placement. [Section Expert](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/477eec3d6e041014910aba7db0e91070.html). | Layout quality gate exists in notes; no verified paginated adapter. | Semantic/adapter: repeated headers, overflow, continuation, long sections, font/locale and page limits. Essential before invoices/letters/report books claim professional layout. |
| Data freshness/caching | Explicit refresh vs saved-data behavior; widening selection can require retrieval. [Data handling](https://www.sap.com/documents/2025/04/98537f51-007f-0010-bca6-c68f7e60039b.html). | Snapshot versions/live lifecycle proposed; earlier prototype has a simple 10-second feed. | Semantic/extension: cache invalidation, last-good version, late updates, backpressure and visible staleness; no invisible fallback. |
| Excel export | Page-oriented and data-oriented XLSX, with format-specific behavior. [2025 platform guide](https://help.sap.com/doc/6dba07dcab5f44e0a29008d4a7c648f6/2025/en-US/sbo2025_bip_user_en.pdf). | Prototype Save As exists; reusable snapshot/fidelity contract absent. | Semantic/adapter: distinguish formatted dashboard, data table and future editable model; typed values, formulas/cache, charts, names, merged cells and print behavior need declared support. |
| Schema evolution | Verify Database adapts/maps changed source structure. [Verify Database](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/47413acf6e041014910aba7db0e91070.html). | Versioning/validation intended, no migration policy. | Semantic: compatibility classification, explicit mapping/migration, breaking-field rejection and revalidation. Do not imitate silently ignoring financially required missing fields. |
| Integration | Viewer/developer SDKs exist. [Official development entry](https://help.sap.com/docs/r/p/SAP_CRYSTAL_REPORTS). | Shared REST/MCP facade proposed; native app MCP used by prototype. | Implementation/semantic: facade MCP discovery/publish/run/refresh/export/status, structured errors and contracts. Native MCP access is not an implemented CraftReport server. |
| Scheduling/distribution | Scheduling, instances and destination/publication workflows are server/platform features. [Platform guide](https://help.sap.com/doc/6dba07dcab5f44e0a29008d4a7c648f6/2025/en-US/sbo2025_bip_user_en.pdf). | Jobs/live runtime intended; distribution not specified. | Implementation/deferred: retries, cancellation, retention and durable receipts first; email/bursting need a separate bounded use case and authorization. |
| Advanced metric assurance | Crystal has formulas/summaries; rendering a report is distinct from assurance of a selected financial method. | Method registry, provenance, independent checks and policy packs proposed. | Semantic/extension: explicit imported vs locally computed ownership, method conventions, references, tolerances and evidence; domain support still unimplemented. |
| Shared house style | Report formatting exists; it does not by itself define our cross-app style contract. | External semantic themes/private packs proposed. | Implementation/extension: style precedence, template compatibility and stable spreadsheet/document mappings, with output reconciliation. |

## Behavior and Logic Gaps to Resolve First

1. **Grain and aggregation authority.** A position row, trade row and daily return observation have different meaning. A one-to-many lookup can multiply a portfolio value. Specify input grain and valid join cardinality, test totals before/after joins and expose violations. Many finance/risk metrics are non-additive; report grouping must use registered aggregation semantics rather than summing everything.
2. **Calculation ownership.** Producer and local metrics can share a name but differ in period, denominator, fee basis or annualization. Declare the authoritative result and parameter/version identity. Imported/schema-valid is distinct from independently checked.
3. **Snapshot boundaries.** Positions, prices, FX and metrics arriving independently cannot immediately form a coherent run. Use a complete manifest or declared as-of policy. One dashboard/export consumes a pinned result set. PostgreSQL transactions alone cannot make multiple app outputs atomic.
4. **Refresh state and races.** Specify scheduled vs push-triggered refresh, one-in-flight policy, late input handling, pause buffering, stop/cancel semantics, reconnection and change of target document. Source freshness and visible apply latency are separate measurements. The reference cadence remains 10 seconds; acceptance latency/load budgets need review.
5. **Export while live.** Pin one complete run, capture its values/styles/charts and manifest, then continue refreshing. If the adapter lacks atomic capture, select a verified pause/lock/copy mechanism rather than assuming Save returns a consistent workbook. Editable formulas and native user edits require explicit authority/revalidation rules.
6. **Data interpretation.** Define null vs missing vs zero, empty groups, deterministic ordering/ties, decimal precision, rounding stage, currency, timezone/calendar and division-by-zero behavior. ORM types and dataframe schemas do not decide these rules.
7. **Failure and release behavior.** Distinguish accepted, calculated, applied, persisted, reopened and approved results. Preserve last-good evidence on rejected input. A partial output cannot receive a complete receipt; idempotency and recovery need operation-specific rules.
8. **Document/accounting lifecycle.** Mutable dashboards and issued invoices/period reports have different correction rules. Establish draft/review/issued/superseded behavior, source corrections and restricted actions in the relevant domain spec. Forensic exceptions need evidence/reviewer treatment; tax/DIN/GIPS policy needs its own applicability and version. No jurisdiction/edition is inferred here.
9. **Access and private content.** Define caller identity, target permissions, private-template discovery, permitted sources and artifact visibility. AI and ordinary MCP callers use the same policy; keeping a pack outside Git is not runtime authorization.
10. **Bounded performance.** Agree payload size, history/window size, active dashboards, render/export limits and acceptable apply latency. Benchmarks choose SQL pushdown, Polars processing or a later analytical store; product names are not performance evidence.

## Where CraftReport Could Excel

These are design opportunities requiring proof, not claims that Crystal lacks equivalent customization/integration possibilities:

- External Python allocation/metric producers publish directly through typed contracts without becoming part of the reporting deployment.
- One deterministic facade serves app-to-app MCP, REST and optional AI, sharing validations and completion semantics.
- Live operational viewing and frozen reproducible artifacts are separate, coordinated first-class workflows.
- Metric/method identity, source lineage, independently checked status and output reconciliation can be included in the report contract from the start.
- Configurable public/private packs share one validation interface; the same semantic report targets GridCraft and later WordCraft without duplicating financial logic.
- Functional calculations plus typed adapters support isolated tests and real end-to-end evidence; source/renderer changes trigger focused revalidation.

## Data-Pipeline Recommendation

Use `JSON -> typed validation -> snapshot -> Polars/selected methods -> report -> app/XLSX` for pushes. Persistence is separate, not a mandatory Polars -> SQL step. A database source can query into a snapshot; imported result-only reports can skip recomputation.

Prefer functional calculations/report compilation and OOP repositories/adapters/runtime boundaries. Typed ORM/query expressions can serve durable metadata without handwritten SQL in report/domain code. PostgreSQL is a candidate, not a universal reporting compiler; temp tables do not replace durable run snapshots. Alternative database tradeoffs and primary documentation are in [data architecture options](data-architecture-options.md).

## Proposed Closure Sequence

The additional Crystal deltas worth further consideration are ranked below. These are candidates inside existing capability boundaries, not automatically new modules or active specs.

| Priority | Delta worth considering | CraftReport contract to add | Boundary |
| --- | --- | --- | --- |
| First slice | Declarative parameters and refresh invalidation | Portfolio/period/currency choices distinguish source, calculation and presentation changes; dependent values validate before execution. | Contracts/reporting/application. |
| First slice | Grouped tables, cross-tabs and registered totals | Dimensions, stable order, subtotal basis and non-additive aggregation are explicit; charts consume the same results. Crystal defines stage-dependent summaries/cross-tabs. [Processing](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/4775cbb16e041014910aba7db0e91070.html). | Domain/compute/reporting. |
| First slice | Conditional presentation and empty/error states | Declarative thresholds, warnings, suppression and fallback text respect style precedence; hidden content cannot silently change totals or remove required evidence. [Crystal highlighting](https://help.sap.com/docs/SAP_CRYSTAL_REPORTS/dfc124becfa845ffa91b1e717b20e3ec/477e4f6f6e041014910aba7db0e91070.html?locale=en-US). | Themes/reporting/policies. |
| First slice | Calculation dependency order and export mode | Materialize identified results before rendering; distinguish dashboard workbook vs data table vs future editable model. Export pins one run. | Compute/reporting/adapters/runtime. |
| Before WordCraft expansion | Reusable report components/subreports | Metric summary, holdings table, disclosure and evidence appendix declare typed bindings, version and parent/group scope. No unbounded per-row source calls. | Reporting/templates. |
| Before invoices/letters | Section/page contracts | Report/page/group header/footer, keep-together, repeated table headings, continuation and overflow have explicit supported behavior. | Reporting and paginated app adapter. |
| Later bounded use | Drill-through to evidence | A summary can resolve to permitted source rows/method/validation evidence from the same snapshot; first implementation can return links/data rather than require every app to implement native drill-down. | Evidence/application/adapters. |
| Later bounded use | Report packages and recipient personalization | A run can bundle a workbook/document/appendix; per-recipient data scope and disclosure rules are validated before generation. Crystal personalization/distribution is a server/platform benchmark. [Publication personalization](https://help.sap.com/docs/SAP_BUSINESSOBJECTS_BUSINESS_INTELLIGENCE_PLATFORM/2710d05c6f7f452baddb4ca72b72fdc2/46ee3dcc6e041014910aba7db0e91070.html?locale=en-US&state=PRODUCTION&version=4.3.1). | Application/runtime/policies; activate only for a distribution use case. |

Parameter semantics, aggregation, dependency order, snapshot/export behavior and visible failures are more valuable early than a large connector catalog or designer clone. Reusable components and pagination protect later breadth; personalized distribution can remain deferred. Evidence drill-through and cross-output reconciliation are opportunities to strengthen trust beyond a presentation-focused reference report.

| Order | Bounded outcome | Required proof |
| --- | --- | --- |
| 1 | Contract and source semantics | Typed external snapshot/imported metrics; grain, versions, missing/error and calculation authority fixtures. |
| 2 | Live GridCraft + XLSX + MCP | Ordinary producer/MCP client, AI disabled, visible 10-second reference updates and controls, export during refresh, actual bytes/reopen, retry/disconnection. |
| 3 | Reporting execution semantics | Parameters, declared grouping/aggregation, reusable components, calculation dependencies and schema migration, with independent reference results. |
| 4 | Professional paginated documents | WordCraft feasibility, long tables/text, keep-together/continuations, actual file export/reopen before letters/invoices claim support. |
| 5 | Domain packs and distribution | Each accounting/forensic/tax/correspondence use gets bounded requirements, methodology/lifecycle evidence and its own breadth activation. |

Reusable snapshots, themes/templates, run receipts and validation are part of the first slice, not postponed until a large metric catalog exists. Full visual designer parity, Crystal .rpt/formula compatibility, all source drivers, universal app support, enterprise bursting and every domain remain deliberate deferrals.

This delta remains analysis, not phase approval. The owner subsequently selected foundation-only scope, latest-complete resume and marked drafts with validated-release gating; the generated requirements own that scope. Later modularity discovery warranted a five-part split, now approved, with only the operation-kernel child initialized. Local financial calculations, GIPS rules and richer operators remain deferred. No implementation or deployed infrastructure is claimed.
