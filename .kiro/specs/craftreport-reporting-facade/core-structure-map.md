# CraftReport Core Structure Map

## Purpose and Status

Current implementation-planning proposal is the [modular blueprint](architecture-blueprint.md) and [draft roadmap](../../steering/roadmap.md): stable contracts/command middleware plus self-contained capability packages, primary downloaded-release browser deployment and explicit module evidence. The illustrative tree below is historical exploration, not the current file-creation instruction. Local domain/compute/shared transport implementations remain parked; app/domain package ownership is recorded in the breadth ledger. No source directories exist.

This map answers **where responsibilities belong and which dependencies are allowed**. The [feature map](feature-map.md) answers what users can request. This is a research proposal, not `design.md`, generated requirements, an implementation task list, or existing Python code.

Recommendation: one installable Python package with explicit module boundaries and registries for source and app integrations. Begin with a coherent local core; requirements must justify additional deployment units or infrastructure.

Confirmed deployment direction: Docker Compose for the service/runtime and supported separately served Craft web apps, PostgreSQL if database-backed persistence is required, and no DuckDB. External data/grid push is a required server API use case. Jupyter remains external: no Jupyter runtime, notebook integration or client SDK belongs here. Project-isolated browsers host/test web app sessions; an interactive Windows connector is the separate native mode. See [external ingestion](external-data-ingestion.md) and [verification workflow](verification-workflow.md).

Confirmed publication direction: public project with some private templates. Public examples belong in the public repository; private template packs live outside the checkout/build context and are supplied through configurable runtime sources. The core uses the same validation/registry contract for both. See [template pack boundary](template-pack-boundary.md).

Latest priorities: visible live dashboard, XLSX export and app-to-app MCP are required; AI is optional. The allocation/metrics framework remains external. The user is reconsidering the conditional PostgreSQL preference and prefers avoiding handwritten SQL. [Data architecture options](data-architecture-options.md) recommend functional calculations/report compilation, OOP adapters/repositories and typed ORM/query expressions inside persistence boundaries; no database/ORM is selected. JSON pushes need no mandatory Polars-to-SQL round trip. [Delivery priorities](delivery-priorities.md) and [Crystal delta](crystal-reports-delta.md) refine first-slice behavior.

## Three Different Interfaces

1. **Caller interface:** humans, external Python producers, CLI, required app-to-app MCP and proposed HTTP ingress invoke the same application use cases; AI is an optional caller.
2. **Data-source interface:** files, databases, vendor APIs, or optional dbt-managed data provide canonical inputs and provenance.
3. **Craft-app interface:** GridCraft, WordCraft, and other app adapters present, inspect, update, and persist report content through verified mode-specific browser interactions, file bridges, or native control interfaces.

Application services mean CraftReport's use cases. Craft app adapters mean integrations with external programs. Keep these names distinct in code and documentation.

Polars is a processing implementation. Portfolio return conventions, risk-method applicability, and reporting obligations belong to domain/policy code. Dataframe schemas alone cannot describe all those semantics.

The user also identified letters and assessment reports through WordCraft as future use cases. Keep generic report definitions/content, templates/themes, evidence, application workflows, and app adapters independent of the portfolio module. Activate data processing, calculations, and domain policy only when the report requests them. No letter/assessment implementation is in scope merely because the architecture should accommodate it.

## Runtime Data and Control Flow

The arrows below show workflow flow, not Python import direction.

```mermaid
flowchart TD
    Caller[Human or AI caller] --> Entry[Shared API and tool interfaces]
    Entry --> Workflows[Application use cases]
    Sources[Source adapters] --> Snapshot[Validated data snapshot]
    Workflows --> Snapshot
    Snapshot --> Compute[Portfolio calculation]
    Snapshot --> Imported[Explicitly imported producer results]
    Imported --> Results[Metric results and evidence]
    Methods[Domain methods and conventions] --> Compute
    Compute --> Results[Metric results and evidence]
    Results --> Compile[Report compilation]
    Definitions[Report definitions and templates] --> Compile
    Themes[External semantic themes] --> Compile
    Compile --> Model[Evaluated report model]
    Model --> Apps[Selected Craft app adapters]
    Apps --> Outputs[Visible documents and saved artifacts]
    Results --> Review[Quality and policy evaluation]
    Outputs --> Review
    Review --> Manifest[Run evidence and release status]
    Workflows --> Runtime[Jobs sessions and live refresh]
    Runtime --> Apps
```

Multiple outputs bind to the same input snapshot and metric-result versions. App mutation has its own failure boundary; this diagram does not imply an atomic transaction across apps.

This diagram illustrates a data-driven portfolio run. A future letter or assessment can enter compilation with bound content/evidence and skip the snapshot/calculation path. Domain methods and GIPS are optional selected capabilities, not mandatory dependencies of the shared reporting facade.

## Proposed Code Parts

The paths below are candidates. Create only the files needed by an approved vertical slice; do not scaffold empty implementations for every future app.

```text
pyproject.toml
src/craftreport/
  contracts/
    datasets.py
    metrics.py
    reports.py
    capabilities.py
    evidence.py
  domain/portfolio/
    methods.py
    conventions.py
    applicability.py
  data/
    schemas.py
    normalization.py
    validation.py
    snapshots.py
  compute/polars/
    engine.py
    metrics/
  reporting/
    definitions.py
    templates.py
    template_sources.py
    compiler.py
  themes/
    schema.py
    loader.py
    resolver.py
  policies/
    evaluation.py
    packs/gips/
  application/
    facade.py
    commands.py
    queries.py
    ports/
  runtime/
    jobs.py
    refresh.py
    sessions.py
    bindings.py
    storage.py
    desktop_connector.py
  adapters/sources/
    files.py
    databases/
    dbt.py
  adapters/storage/
    postgresql.py
  adapters/apps/
    registry.py
    gridcraft/
      adapter.py
      capabilities.py
      mapping.py
      validation.py
      # Native/web implementations depend on their verified mode contract.
    wordcraft/
      adapter.py
      capabilities.py
      mapping.py
      validation.py
    # Additional app adapters are implemented when their scope is approved.
  transports/
    json_lines.py
    mcp_stdio.py
  interfaces/
    python.py
    cli.py
    mcp.py
    http.py
  bootstrap.py
examples/
  reports/
  templates/
  themes/
  policies/
deploy/
  compose.yaml
  Dockerfile
  apps/
scripts/
  check_breadth.py
  check_budgets.py
tests/
  domain/
  data/
  calculation_reference/
  contracts/
  adapters/
  report_fixtures/
  end_to_end/
  browser/
  artifacts/
```

Package/dependency versions, Python support range, schema library, storage implementation, declarative file format, and initial ingress surfaces remain design decisions. The tree expresses responsibility seams rather than selecting all dependencies.

The server HTTP ingress has a confirmed external data-push use case; exact wire contracts and server endpoints remain to be designed. External callers own serialization and calling code. `adapters/storage/postgresql.py` is conditional on a database-backed persistence requirement and distinct from database source readers. Proposed deployment files and connector paths are not files created by this research.

`reporting/template_sources.py` is a candidate configured-source/registry boundary. Private template roots are runtime locations, not package subdirectories. Mount them read-only where appropriate; public packaging, image builds and CI use only intended public examples and synthetic fixtures. Pack/version identifiers support reproducibility without requiring private pack contents in public distribution.

## Responsibility and Dependency Rules

| Part | Owns | Allowed dependencies | Boundary |
| --- | --- | --- | --- |
| `contracts` | Versioned, serializable requests/results, dataset references, issues, evidence, capabilities, artifacts. | Small type/serialization dependencies chosen during design. | No Craft app, Polars, dbt, transport, job executor, or storage handles. |
| `domain/portfolio` | Portfolio vocabulary, financial conventions, method definitions and applicability. | Shared contracts and pure domain value types. | No cell addresses, app APIs, transport code, or dataframe-engine requirement in its public contract. |
| `data` | Canonical table grain/schema, normalization, input checks, snapshot manifests. | Contracts, declared domain rules, and injected source/storage interfaces. | No report formatting or native app commands. Domain policies remain identifiable rather than hidden in generic cleaning. |
| `compute/polars` | Polars execution and selected numerical implementations. | Contracts, data schemas, domain methodology. | No presentation styles or GIPS compliance claims; native frames can be used internally. |
| `reporting` | Declarative structure, reusable templates, semantic tables/charts/narrative, compiled report model. | Contracts, validated metric results, theme contracts. | No independent portfolio recalculation or native app command sequences. |
| `themes` | External semantic tokens, profile resolution, permitted overrides and validation. | Theme/report contracts and supplied configuration. | No financial formulas, data-source execution, or application UI dark-mode policy. |
| `policies` | Versioned reporting/disclosure rules and evidence applicability. | Contracts, domain method context, report content and supplied evidence. | No inference that a styled report proves firm-wide GIPS compliance. |
| `application` | Shared user journeys, planning, validation coordination, run/refresh requests and result inspection. | Contracts, domain/report services, and narrow ports. | No direct dependency on a particular app or source adapter. |
| `runtime` | Job execution, refresh timing, session/document identity, persisted bindings, artifact/run storage. | Execution contracts and application-owned infrastructure ports. | No portfolio formulas, hidden cell conventions, or compliance interpretation. |
| `adapters/sources` | Source-specific loading and provenance conversion. | Source ports, data contracts, selected source SDKs. | No document rendering or bypass of canonical input checks. |
| `adapters/storage` | Selected durable metadata/job/evidence store, with PostgreSQL if needed. | Storage ports and selected database driver. | No portfolio method or reporting-policy logic; distinct from reading source databases. |
| `adapters/apps` | App-native mappings, content scope, capability checks, target verification, styles and persistence. | Contracts, app ports, transports. | No canonical metric computation or global theme-policy invention. |
| `transports` | Connection mechanics, envelopes, framing, authentication support, subprocess/session I/O. | Narrow protocol types and transport libraries. | No report semantics; sharing a TCP helper does not unify app command contracts. |
| `interfaces` | Python/CLI/MCP/HTTP ingress and output/error serialization. | Public application contracts and injected facade. | No alternate business logic or direct engine/app calls that skip the workflow. |
| `bootstrap` | Construct services and select registered implementations. | The concrete implementations it wires. | No reporting, financial, or policy logic. |

Application-owned ports belong in `application/ports/`, using engine-neutral contract types. Where a module has one straightforward implementation and no justified replacement, use a direct cohesive service rather than inventing another abstraction. The N app integrations and multiple data sources do justify separate ports.

## Data Contracts Before Data Engines

Suggested contracts for later design review:

- **DatasetSnapshot:** identity/version, logical table grain, schema version, source/observation period, units/currency, immutable content references, provenance, and input findings.
- **MetricDefinition:** stable method identifier/version, reference, input prerequisites, units, applicability, and allowed convention choices.
- **MetricResult:** typed value/series, status, period, method/version, assumptions, snapshot lineage, and numerical validation evidence.
- **ReportDefinition:** parameters, source and metric bindings, template/version, sections, theme/profile, targets, and quality policy.
- **ReportModel:** evaluated content and resolved presentation intent; contains no open socket or spreadsheet object handle.
- **RunManifest:** the snapshot/method/template/theme/policy/adapter versions, checks, artifacts, and unresolved issues that identify a run.
- **AppBinding:** target session/document/revision and app-native object identities; belongs to adapter/runtime persistence rather than portfolio domain types.

A lazy frame scanning a file that can change is not an immutable snapshot. A run must bind to retained input bytes or a demonstrated immutable source version. Large tables should be referenced through snapshot/storage handles, not copied into every JSON request.

## Polars, dbt, and Command/Query Separation

### Polars: Proposed Default

Use Polars inside data preparation and calculation implementations. Its lazy API offers schema checks and query optimization; those do not establish financial correctness. Preserve explicit domain assumptions and independent calculation checks. [Lazy usage](https://docs.pola.rs/user-guide/lazy/using/), [schema checks](https://docs.pola.rs/user-guide/lazy/schemas/).

Avoid a custom universal dataframe language before there is a justified second engine. Keep app/API contracts independent of Polars while allowing normal Polars expressions inside its implementation. Benchmark the selected workload; some operations can fall back to in-memory execution. [Streaming behavior](https://docs.pola.rs/user-guide/concepts/streaming/).

### dbt: Optional Data Integration

dbt is a candidate when there is an existing transformation estate or a requirement for SQL model DAGs, materialization, and their operational workflow. It is not necessary merely because CraftReport uses dataframes.

A candidate integration path is consuming established dbt-managed relations/artifacts with their provenance through a separately justified compatible adapter. Python-model execution depends on the backend. **DuckDB and `dbt-duckdb` are excluded by the user**, so the previously researched local DuckDB option is removed from the proposal. No alternative SQL engine has been selected. [dbt Python models](https://docs.getdbt.com/docs/build/python-models).

The portfolio method must have one authority. Do not duplicate a risk or return method in SQL and Python and accept divergence as a presentation issue.

### CQRS: Begin with Clear Commands and Queries

Proposed command/query API separation:

| Commands: create/change/start work | Queries: inspect existing state/results |
| --- | --- |
| Save a report definition, capture a snapshot, submit a calculation/report run, render/export an artifact, start/pause/resume/stop refresh. | Inspect definitions/schemas/capabilities, read completed metric results, inspect evidence, read run/refresh status and artifacts. |

A calculation that starts a job or persists results is a command, even if its name starts with `get`. This separation does not require event sourcing, a message broker, two databases, or microservices. Full CQRS with separate read models is a later candidate if measured query load, collaboration, or authorization boundaries justify its costs. [Microsoft CQRS guidance](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs).

## N Applications Without Core Forks

For native mode, the core prepares identified work and consumes connector capabilities/results; native adapters execute in the Windows desktop connector. For web mode, separate Compose static-app services serve pinned bundles and the selected browser hosts the engine. A mode-specific web adapter must prove browser actions, supported file interchange or an explicitly implemented browser bridge. Native TCP/MCP and independent headless engines cannot be assumed to control that web session. This is mode-specific execution in the same modular system, not a financial core per app. A separate Polars worker remains optional.

An adapter registry selects app implementations by capability and version. Session identity is separate from adapter identity: several windows of one app are several sessions of the same adapter, not new core modules.

Each app adapter owns native features, authentication, typed argument mapping, layout/object translation, style binding, preview/export checks, and installed-version compatibility. The shared core owns report meaning, metric results, template/theme selection, quality policy, and the run's evidence.

If a Craft app is also an input source, implement its read/snapshot role explicitly through the source contract. Reuse a narrow session driver where useful, but keep ingestion distinct from report mutation.

App-specific controls translate into application commands. For example, the prototype's GridCraft checkbox can bind to pause/resume refresh; the runtime must not hardcode `P5` as the universal control location.

Future correspondence and assessment domains can provide their own field schemas, methodology/policy rules, and validation findings through the same contracts. The shared application layer must not import portfolio logic merely to render a narrative document. WordCraft remains an app adapter shared by several document domains, rather than a letters-only or portfolio-only core.

Native-operation access is separately namespaced and policy-controlled. It does not automatically satisfy semantic report requirements, portability, or previous quality evidence.

## Partial Failure and Validation Ownership

- Validate definitions, input schemas, method applicability, themes, and target capability requirements before mutation where possible.
- Retain the identity of a complete calculation result independently of rendering success.
- App batches must not be presumed transactional. Mark partial output and persist operation progress/bindings when a multi-command update fails.
- A retry of a mutating native command needs operation-specific safety evidence; do not blindly replay inserts or saves.
- Numerical checks belong beside domain/calculation validation; output fitting/fidelity checks belong to reporting and app verification; reporting-rule evidence belongs to policy evaluation.
- Quality coordination collects these separate findings into the release assessment. A single unqualified PASS flag cannot replace their scope.
- Corrections or user edits that alter report-owned inputs/content invalidate affected evidence and require a new result or revalidation, according to the eventual ownership policy.

## Candidate Module and Test Boundaries

Root `breadth.toml` links the feature/structure maps to lifecycle and actual/planned ownership. Root `quality.toml` proposes 50 function LLOC, 300 module LLOC, 1,500 capability LLOC and function McCabe 10 for review. The mandatory Ruff, strict typing, pre-commit, budget and breadth checks are foundation work to implement through approved phases; the proposed script paths above do not exist yet. Browser/artifact checks validate real output separately from those fast engineering checks.

Each module can be checked independently before an end-to-end app workflow:

| Boundary | Meaningful verification candidates |
| --- | --- |
| Data | Known source totals, duplicates, missing records, period/calendar/currency mismatches, immutable snapshot capture. |
| Portfolio calculations | Independent reference cases, invariant/property checks, edge inputs, units and tolerances, documented method applicability. |
| Templates/themes | Required bindings, profile conflicts, long text, alternative datasets, prohibited semantic changes through styling. |
| Policy packs | Applicable/inapplicable rules, missing evidence, disclosures, supported edition, no unjustified compliance claim. |
| App adapters | Native schema/version compatibility, content-scope preservation, stable bindings, visible updates, read-back, preview/export fidelity. |
| Runtime | Pause/resume, cancellation, document changes, partial failures, replay safety, snapshot-to-artifact consistency. |
| Shared ingress | Equivalent validated outcomes for Python/API/MCP calls and consistent errors; no validation bypass. |

These are research topics, not an approved test plan or implemented tests. Numerical fixtures and domain choices require the still-open first-report requirements.

## Proposed Increment

Prove one external portfolio input/result snapshot, a small agreed metric contract, one reusable theme/template, visible GridCraft refresh, XLSX export/reopen and app-to-app MCP through the shared facade with AI disabled. Use this slice to test boundaries and fidelity. WordCraft reconciliation follows when its output scope is selected. Add another adapter or data integration without changing portfolio method semantics.

Broader app coverage remains visible in the feature map; unused media adapters, mandatory dbt, event sourcing, and separate services are deferred until there is a defined use case.
