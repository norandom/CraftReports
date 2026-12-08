# Research and Architecture Proposals

## Summary

- **Feature:** `craftreport-reporting-facade`
- **Discovery scope:** complex integration; foundation requirements are generated and approved. Subsequent modularity/browser research produced a blueprint and decomposition roadmap. The owner has now approved the split; operation-kernel requirements are approved and its Design is approved and its task plan is generated for review. No implementation exists.
- **Date:** 2026-10-13.
- **Confirmed direction:** declarative definitions and AI/API access; advanced portfolio reporting; layout, template, consistency, compliance, accuracy; configurable house style; modularity; N Craft app integrations; separate feature and core-structure maps.
- **Future orientation:** letters and assessment reports through WordCraft; the common reporting workflow cannot require portfolio computation or GIPS policies for all document types.
- **Additional confirmed direction:** Jupyter dataframe/grid publication; Docker Compose deployment; PostgreSQL if a database is needed; DuckDB and `dbt-duckdb` excluded by the user.
- **Explicit external boundary:** Jupyter is an external caller. CraftReport implements the server-side data/API/update contract; notebooks, kernels, Jupyter integration and client SDK implementation are out of scope.
- **Publication direction:** public project with some private templates; private packs are configurable runtime inputs kept separate from public repository/package/image contents and public CI.
- **Development direction:** agent-driven real-action/artifact/reopen verification adapted from the supplied consistent-UI guide; isolated project browser/Compose environments; draft breadth ledger; typed Python/Ruff/pre-commit; user-requested initial LLOC/branching budget proposals.
- **Key findings:**
  - Separate data-source adapters, portfolio/domain semantics, calculation implementations, caller interfaces, and Craft app adapters.
  - A Python modular monolith with Polars is a suitable proposed starting point; dbt and full CQRS infrastructure need concrete use cases.
  - Craft apps offer broad automation primitives, but modes, authentication, command schemas, and document models differ. Capabilities and verification need app/version/mode-specific evidence.
  - Snapshots, metric results, report content, and quality evidence need stable identities across outputs and refreshes.
  - No current evidence establishes Crystal Reports-level rendering quality or firm-wide GIPS compliance.

Two independent read-only research agents investigated data/architecture choices and the app capability inventory. Their findings were synthesized into [feature-map.md](feature-map.md) and [core-structure-map.md](core-structure-map.md). No GUI processes were launched or documents mutated by these investigations.

## Research Log

### What Already Exists

- **Context:** determine whether the prototype supplies reusable architectural boundaries.
- **Sources consulted:** repository inventory, `gridcraft-live-demo.cjs`, `Start-GridCraftLive.ps1`, initialized spec metadata and brief.
- **Findings:** one updater currently combines transport, app commands, fixed sheet/cell bindings, generated values, timing, evidence logging, and a worksheet control. No reusable Python core or agreed financial calculation contract exists.
- **Implications:** migrate the behavior by responsibility rather than translating one large script into Python. Preserve its narrow live-app evidence without treating it as a financial method or a renderer guarantee.

### Polars and Financial Domain Boundaries

- **Context:** the user wants a Polars-based data/domain core with numerical accuracy and reproducibility.
- **Sources consulted:** [Polars lazy usage](https://docs.pola.rs/user-guide/lazy/using/), [schema checks](https://docs.pola.rs/user-guide/lazy/schemas/), [streaming](https://docs.pola.rs/user-guide/concepts/streaming/).
- **Findings:** Polars provides useful typed/lazy processing. Schema correctness is narrower than portfolio semantics; engine execution does not independently validate a financial method. Some operations can run in memory even when streaming is requested.
- **Implications:** keep engine-neutral result/data contracts, explicit portfolio conventions, and independent numerical references. Native Polars frames/expressions are appropriate within their implementation; avoid a speculative universal dataframe abstraction.

### When dbt Adds Value

- **Context:** the user proposed dbt as a possible part of the data layer.
- **Sources consulted:** [dbt Python models](https://docs.getdbt.com/docs/build/python-models), [supported platforms](https://docs.getdbt.com/docs/supported-data-platforms).
- **Findings:** execution and dataframe support depend on the selected dbt adapter. The initial survey included dbt-duckdb, but the user subsequently excluded DuckDB based on practical experience.
- **Implications:** keep dbt optional and remove `dbt-duckdb` from current alternatives. Integrating established dbt outputs/provenance is different from requiring every local Polars operation to become a dbt model. Any future dbt integration needs an explicitly justified, compatible backend without DuckDB.

### External Data Publication

- **Context:** the user requires pushing data/grids from Jupyter through REST or a similar interface.
- **Sources consulted:** [Polars IPC writing](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.write_ipc.html), [Polars Parquet writing](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.write_parquet.html), [Arrow IPC format](https://arrow.apache.org/docs/format/Columnar.html#serialization-and-interprocess-communication-ipc).
- **Findings:** typed columnar payloads and explicit metadata are suitable candidates. Dataset/grid publication and visible report mutation have different completion and validation boundaries.
- **Implications:** implement server HTTP ingestion over shared use cases; caller code and serialization remain external. Preserve schema/precision, input snapshot versions, retry identities and target identity. Uploaded notebook calculations remain imported results until their numerical validation is established. Remove the previously proposed notebook client SDK from project scope.
- **Detail:** [external-data-ingestion.md](external-data-ingestion.md).

### Compose Core, Craft Web Sessions, Conditional PostgreSQL and Native Connector

- **Context:** Docker Compose is the preferred deployment; PostgreSQL is conditional. The user further clarified that Craft apps can have separate Compose-served/browser sessions and agent verification per project. Native visible-app use remains another mode.
- **Sources consulted:** [Compose networking](https://docs.docker.com/compose/how-tos/networking/), [Docker Desktop networking](https://docs.docker.com/desktop/features/networking/networking-how-tos/), [Compose readiness](https://docs.docker.com/compose/how-tos/startup-order), app loopback/control contracts.
- **Findings:** container network addressing, published host ports and native Windows interactive sessions are separate boundaries. A host-address name does not prove native loopback/desktop integration. Startup order alone does not establish database readiness.
- **Implications:** propose one initial API/core service, persistent storage, conditional PostgreSQL, separately served supported Craft web bundles with isolated browser identities, and a Windows connector for native mode. Mode-specific execution/credentials/control belong at the app boundary; a separate worker still needs workload justification. This supersedes a native-connector-only topology.
- **Required evidence:** server contract round trips with representative external-request fixtures, persistence/recovery, app identity/key rotation, visible completion, and mutation/acknowledgement crash reconciliation. No exactly-once app-effects claim follows merely from deduplicated HTTP or job delivery. Jupyter runtime testing/implementation is not a project prerequisite.

### What CQRS Would Mean Here

- **Context:** the user proposed CQRS if needed.
- **Sources consulted:** [Microsoft CQRS pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs).
- **Findings:** command/query models can share a store. Separate stores and synchronization introduce additional complexity; event sourcing and messaging are not inherent requirements.
- **Implications:** propose clear mutating/job-submission commands and read-only inspection queries initially. Do not introduce separate stores, a broker, event sourcing, or a service split without demonstrated requirements.

### N Craft Apps and Feature Breadth

- **Context:** the user wants shared core services with modular app-specific interfaces and respective feature coverage.
- **Sources consulted:** official app READMEs, MCP/control docs linked in [feature-map.md](feature-map.md); read-only inventory of installed app folders.
- **Findings:** twelve candidate apps span spreadsheets, narrative documents, presentations, PDF assembly, publication layout, vectors, images, catalog/development, drawings, video, audio, and motion graphics. Their native features naturally extend beyond portable reporting primitives.
- **Implications:** use app-specific adapter/capability registration and explicit support status. Keep native feature namespaces separate from shared report intent. Installation and command discovery alone are not semantic coverage evidence.

### Transport and Session Differences

- **Sources consulted:** [GridCraft control](https://github.com/storytold/gridcraft/blob/main/docs/control-protocol.md), [WordCraft control](https://github.com/storytold/wordcraft/blob/main/docs/control-protocol.md), [PdfCraft agent interfaces](https://github.com/storytold/pdfcraft#built-for-agents-too).
- **Findings:** published GridCraft control uses loopback JSON lines; WordCraft adds a per-window key and request bounds; PdfCraft documents a separate token/manifest desktop-control surface. Shared transport mechanics do not establish one interchangeable app API.
- **Implications:** app adapters select credentials, envelopes, modes, command mappings, and session behavior. Maintain a mode-specific capability contract and test the supported installed versions. Never infer a visible session from a headless fallback.

### Professional Rendering and Refresh

- **Sources consulted:** [WordCraft MCP](https://github.com/storytold/wordcraft/blob/main/docs/mcp.md), [DeckCraft MCP](https://github.com/storytold/deckcraft/blob/main/docs/mcp.md), [DesignCraft gaps](https://github.com/storytold/designcraft/blob/main/docs/gaps.md); earlier prototype observations.
- **Findings:** document, slide, and publication models differ. Rendering primitives do not prove professional pagination/fidelity. Native command operations do not establish transactional report refresh or cross-app rollback.
- **Implications:** use evaluated semantic content and app-specific layout mappings; verify representative page/slide/workbook fixtures. Persist report-owned bindings and partial-failure evidence. Full fidelity is a validation obligation, not a result of listing commands.

### Themes and GIPS Evidence

- **Sources consulted:** [house-style reference](https://github.com/norandom/Skills/tree/main/financial-modeling-sheet), [GIPS handbook](https://www.gipsstandards.org/standards/gips-standards-for-firms/gips-standards-handbook-for-firms/); prior discovery brief.
- **Findings:** presentation profiles, numerical methods, and reporting-rule evidence have different responsibilities.
- **Implications:** store theme and policy choices/versioning independently; keep five quality dimensions independently inspectable. A theme must not change a method. Report-level checks do not substitute for firm-wide compliance evidence.

### Public Engine and Private Template Packs

- **Context:** the user intends a public project with some private templates.
- **Sources consulted:** explicit user direction; [Docker build context](https://docs.docker.com/build/concepts/context/#dockerignore-files), [Docker bind mounts](https://docs.docker.com/engine/storage/bind-mounts/#use-a-read-only-bind-mount).
- **Findings:** private content can remain outside the public checkout/build context and be supplied at runtime; read-only mounting is an available deployment mechanism. Public source does not imply public deployment/data/template access.
- **Implications:** one public engine/contracts and validation path, public redistributable examples, configured external private pack sources, version compatibility/identity and explicit visibility. Public CI/package/image validation must work without or include no private packs. Template contents are not default catalog/log output. Do not infer software licensing or a repository-publication authorization from this planning direction.
- **Detail:** [template-pack-boundary.md](template-pack-boundary.md).

### Web Hosting and Same-Session Browser Verification

- **Sources consulted:** [GridCraft hosting](https://github.com/storytold/gridcraft/blob/main/packaging/web/README.md), [WordCraft hosting](https://github.com/storytold/wordcraft/blob/main/packaging/web/README.md), [GridCraft file bridge](https://github.com/storytold/gridcraft/blob/main/apps/gridcraft-web/src/host.rs), [Chrome DevTools MCP configuration](https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/docs/configuration.md), [advanced usage](https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/docs/advanced-usage.md).
- **Findings:** official web bundles can be hosted statically. The browser owns its WASM engine session; native TCP/headless MCP sessions are independent. GridCraft has a same-origin file bridge, not a general command bridge. No general WordCraft web command bridge was established by this survey. Canvas UI and actual file picker/download behavior need browser evidence.
- **Implications:** add separately pinned Compose app services, isolated browser/profile/page identity, exact mode capability checks, actual control actions, captured artifacts and reopen comparisons. Do not presume a static-server volume persists browser edits or invent an upstream Compose image that was not found.
- **Scope:** no app service/browser harness was deployed or tested in this research. Details are in [verification-workflow.md](verification-workflow.md).

### Breadth Ledger, Typed Python, Ruff and Complexity Caps

- **Sources consulted:** the user's ledger example/explicit requirements, [Radon raw metrics](https://radon.readthedocs.io/en/stable/api.html), [Ruff C901](https://docs.astral.sh/ruff/rules/complex-structure/), [Ruff FAQ](https://docs.astral.sh/ruff/faq/), [Ruff pre-commit integration](https://docs.astral.sh/ruff/integrations/#pre-commit), [pre-commit](https://pre-commit.com/), [Pyright configuration](https://github.com/microsoft/pyright/blob/main/docs/configuration.md).
- **Findings:** lifecycle breadth, Kiro approval and code complexity are distinct. Radon raw LLOC is a logical-size metric; C901 measures McCabe function complexity. Ruff is not a typechecker. Local hooks require installation and CI parity; aggregate checks need whole-scope execution.
- **Implications:** root draft `breadth.toml` now counts two real specs and zero production modules following the approved split and kernel initiation; phase is sourced from spec metadata and proposed ownership remains distinguishable from code. Root `quality.toml` proposes 50 function LLOC, 300 module LLOC, 1,500 capability LLOC and McCabe 10 for review. Typed Python, Ruff and pre-commit are mandatory direction; Pyright strict is proposed, not selected. A gate/hook implementation follows approved foundation work and map/limit review.
- **Guide adaptation:** explicit typed interaction/state/effect contracts, mandatory acceptance-critical wiring/persistence tests, current task/feature evidence, upstream ownership/revalidation, and no false-success placeholders. Steering and generation-template fields make the rules loadable; they do not themselves enforce running code.

## Architecture Pattern Evaluation

| Option | Description | Strengths | Risks or costs | Current disposition |
| --- | --- | --- | --- | --- |
| Direct Polars modular core | One Python package, explicit module boundaries, adapters, versioned snapshots/results. | Local operation, small initial footprint, reusable methods and reporting contract. | Project owns manifests, validation, and selected pipeline behavior. | Recommended proposal. |
| Polars consuming dbt-managed data | Source adapter reads established relations/artifacts and captures provenance. | Reuses an existing organizational transformation process. | Snapshot/provenance mapping, credentials and platform requirements. | Optional integration when a dbt estate or equivalent need exists. |
| DuckDB/dbt-duckdb | Initially surveyed as a possible local SQL/dbt preparation path. | Not evaluated further for this project. | User reports unsatisfactory practical behavior and explicitly excludes it. | Excluded; no dependency, store, engine, optional adapter or example may reintroduce it. |
| Compose core plus interactive desktop connector | Service/API/Polars runtime in Compose; native app adapters execute on the Windows desktop. | Shared API for notebooks/AI while preserving visible local apps. | Requires versioned job/capability contracts and recovery across process boundaries. | User chose Compose; connector arrangement is a proposal. |
| Compose-served Craft web apps plus isolated browser | Pinned static web bundles, separate app services and identified project browser engines. | Containerized app hosting and repeatable real-browser verification. | Requires mode-specific file/control integration; native/headless MCP is not the web session. | Added after user clarification; hosting is documented, deployment/adapter behavior untested. |
| Conditional PostgreSQL persistence | Relational storage for definitions, jobs, evidence and manifests; columnar inputs/artifacts stored separately. | Durable coordination and queryable evidence if required. | Database readiness, migrations, retention and recovery must be specified. | Preferred database if a database requirement is established. |
| Command/query API separation | Commands start/change work; queries read existing state/results. | Clear side effects and consistent AI/API behavior. | Requires disciplined operation classification. | Recommended proposal. |
| Full CQRS, separate stores and event sourcing | Specialized read projections and write history/infrastructure. | Potential benefit for specific concurrency, audit-replay, or scale requirements. | Synchronization, eventual consistency, operational overhead. | Deferred pending a concrete requirement. |
| Independent microservices per module or app | Separate deployed services. | Isolation where deployment/scale/ownership requires it. | More integration and operational failure modes. | No demonstrated need in current scope. |

## Design Decisions Under Consideration

These are recommendations for requirements/design review. They are not approved design commitments.

### Proposal: Keep Meaning Separate from Engine and App Operations

- **Context:** numerical accuracy must survive changes of source, processor, target app, and theme.
- **Alternatives:** one script per app; one universal native-command wrapper; shared domain/results with explicit source/app adapters.
- **Proposed approach:** shared contracts, portfolio conventions, and method results; Polars implementations and app-native mappings depend inward.
- **Rationale:** the first two apps already have materially different document models. Independent calculation and rendering validation require distinct ownership.
- **Trade-off:** a small number of explicit ports and result contracts must be maintained.
- **Follow-up:** define the minimum contracts from the first actual report; avoid hypothetical abstractions beyond proven seams.

### Proposal: Generic Reporting Core with Optional Domain Modules

- **Context:** the user identified WordCraft letters and assessments as subsequent work.
- **Proposed approach:** definitions, structured content, templates/themes, evidence and app output are shared; portfolio methods and GIPS checks are activated only by the applicable report definition/policy.
- **Rationale:** a letter can bind supplied facts directly to a template; an assessment can bind evidence/findings. Neither necessarily needs a return series or risk engine.
- **Follow-up:** establish correspondence and assessment requirements in later scopes. Do not invent the assessment method, required rating model, or automated narrative-veracity guarantee now.

### Proposal: Preserve Breadth through Capabilities

- **Context:** N apps have both shared reporting roles and unique native feature sets.
- **Proposed approach:** versioned adapter/capability registries, optional namespaced native operations, and explicit compatibility/evidence status.
- **Rationale:** this supports extension without duplicating the financial core or claiming every native action is a verified report feature.
- **Follow-up:** select mandatory first outputs, prototype representative workflows, and define handling of unsupported required features.

### Proposal: One Identified Result across All Outputs

- **Context:** consistency and accuracy need more than matching colors.
- **Proposed approach:** immutable input references, versioned metric results, evaluated report content, separate app bindings, and a run manifest.
- **Trade-off:** snapshot retention and manifests need an explicit storage/retention policy.
- **Follow-up:** settle source mutability, precision/tolerances, output authority, editable-formula policy, and cross-format reconciliation.

### Proposal: Adopt Libraries, Keep Integrations Optional

- **Adopt:** Polars execution and supported app automation primitives; select mature configuration/serialization/transport libraries during design.
- **Build:** the report/domain contracts, method catalog, evidence semantics, template/theme resolution and reporting workflow that express this project's needs.
- **Defer:** mandatory dbt, a custom dataframe abstraction, separate command/query stores, event sourcing, a broker, and service decomposition.
- **Follow-up:** benchmark representative data and rendering workloads; do not use architecture labels as a substitute for requirements.

### Confirmed Constraint: DuckDB Excluded

- **Source:** explicit user instruction, based on practical experience.
- **Effect:** remove the previously proposed DuckDB/dbt-duckdb path. It is not an optional fallback, dependency, store or calculation backend.
- **Remaining direction:** Polars processing; PostgreSQL if database-backed state is needed; dbt optional only with a justified compatible integration.

### Proposal: External Publication and App Refresh Have Separate Receipts

- **Context:** notebook users need visible grid/report updates while preserving validation.
- **Proposed approach:** publication yields a snapshot and input findings; report refresh references the snapshot and target and yields a run/status receipt. Jupyter or any other external caller uses the published server contract; this project supplies no notebook integration or client SDK.
- **Follow-up:** agree on supported schemas/payloads, publication modes, targets, exact server routes and snapshot/run retention. Test imported-result validation separately from wire/schema fidelity.

## Risks and Mitigations

- **Data-engine validity mistaken for financial validity:** define domain conventions and independently checked numerical fixtures.
- **Changing files behind lazy scans:** retain/version input data before binding it to a reproducible report run.
- **Native capability confused with verified semantic coverage:** track documentation, installed-version compatibility, and end-to-end evidence separately.
- **App-specific commands leaking into the core:** keep native mappings and session handles in app adapters/runtime.
- **Partial refresh or duplicate writes:** identify report-owned objects and operation state; establish retry rules for each mutation.
- **Theme changes affecting calculations:** use separate contracts and invariants; require cross-output result reconciliation.
- **GIPS evidence incomplete:** expose rule applicability and missing evidence, retain human review and claim authorization boundaries.
- **Premature platform complexity:** begin with module/import boundaries in one Python distribution; add infrastructure for measured needs.
- **Undefined first report:** retain open domain/output questions; do not substitute invented methods, tolerances, or compliance scope.

## References and Guidance Applied

- Latest delivery clarification: visible live dashboard, XLSX export and app-to-app MCP are mandatory; AI is optional. An external allocation framework supplies datasets/imported metrics. [Delivery priorities](delivery-priorities.md) captures calculation ownership and future accounting/forensic/invoice/book/tax/DIN domains; their ledger entries remain parked.
- [Crystal delta](crystal-reports-delta.md): SAP 2025 documentation comparison, implementation versus semantic/adapter gaps, prospective strengths and prioritized reporting behaviors. Server/platform scheduling and personalization are labeled separately; no product benchmark execution is claimed.
- [Data architecture options](data-architecture-options.md): JSON is transport, Polars is optional processing, persistence is separate. The user prefers avoiding handwritten SQL and is reconsidering PostgreSQL; typed ORM/query expressions and functional core/OOP boundaries are recommendations. No database replacement or ORM approval is inferred.

- [Feature map](feature-map.md): shared features, native app breadth and evidence status.
- [Core structure map](core-structure-map.md): proposed paths, dependency rules, contracts and technology options.
- [External ingestion](external-data-ingestion.md): server API for external callers, typed payloads, visible update receipts, Compose/desktop boundary and PostgreSQL/DuckDB direction.
- [Template packs](template-pack-boundary.md): public code/examples, private runtime sources, packaging separation and verification topics.
- [Verification workflow](verification-workflow.md): guide adaptation, runtime modes, project browser isolation, real effect/artifact/reopen evidence and engineering/ledger integration.
- [Discovery brief](brief.md): confirmed goals, quality gates, financial questions and evidence limits.
- Kiro design guidance was consulted for boundary-first discovery, synthesis and review. Requirements were generated after elicitation/inline review and subsequently accepted by the owner, with scoped ordering/deployment/evidence amendments. Formal Design remains ungenerated because independent responsibility seams need decomposition. See [requirements review](requirements-review.md) and [Design discovery review](design-discovery-review.md).
- The research template was used to retain findings and alternatives. Kiro status/completion guidance is used to verify the limited documentation/status claim, not implementation readiness.

## Revalidation Triggers

Revisit these proposals when the first metric/data/output scope is agreed, GIPS applicability is resolved, an app version changes, a new target capability is required, a mutable/remote source is introduced, workload measurements show a processing bottleneck, or durable collaboration/replay requirements justify different runtime/store architecture.

## Design Discovery Update: Modular Foundation and Browser Evidence

Date: 2026-10-13. Full discovery for a complex integration was applied. Three read-only research agents examined app contracts/prototype, persistence/interfaces and actual structure/tooling. A scoped explorer examined the owner's reference Playwright repository. Main-context synthesis followed the Kiro generalization, build-versus-adopt and simplification lenses.

### Confirmed Scope and Approval

- The owner accepted foundation requirements, then selected producer-ordered versions with rejection of older arrivals. The current baseline has 12 areas and 110 criteria after explicit deployment/evidence amendments.
- The owner prioritizes self-contained modules, shared command-pattern middleware and one-by-one delivery across a wide horizon.
- Primary verification is the actual Docker-hosted browser app, with screenshots/review videos and artifact/reopen evidence. Docker is in Debian WSL; remote operator-provided instances are an alternative.
- GridCraft is the latest official downloadable release, at least 0.6.1. Do not compile GridCraft locally. Resolve/verify/archive deployment identity rather than assuming source-main features exist in a release with the same version string.

### App Contract Findings

- The [release page](https://github.com/storytold/gridcraft/releases) showed latest v0.6.1 on inspection, including the downloadable web bundle and checksum manifest. No bundle was downloaded or checksum locally verified during Design discovery.
- The release does not contain the parent file bridge present on a later source commit. That later workspace also says 0.6.1; app version alone is insufficient compatibility evidence. [Released web entry](https://github.com/storytold/gridcraft/blob/v0.6.1/apps/gridcraft-web/src/main.rs), [source bridge](https://github.com/storytold/gridcraft/blob/84acf6293b1dc1fc09837524e035d674eb4d6741/apps/gridcraft-web/src/host.rs), [workspace metadata](https://github.com/storytold/gridcraft/blob/84acf6293b1dc1fc09837524e035d674eb4d6741/Cargo.toml).
- The primary browser path uses actual range selection, clipboard paste, chart/control interactions and released Save/picker/download behavior. The engine lives in the identified browser context. Canvas targeting and the actual clipboard/file route need an executable feasibility proof. [Released paste code](https://github.com/storytold/gridcraft/blob/v0.6.1/crates/engine/src/cmd/edit.rs), [web hosting](https://github.com/storytold/gridcraft/blob/v0.6.1/packaging/web/README.md), [Playwright input](https://playwright.dev/python/docs/input).
- Native document inspection lacks stable document UUID and chart series references/values. Native file.open(path) may just activate an existing document. Same-session byte capture, semantic XLSX inspection and genuine fresh-byte reopen are required to close those evidence gaps. Native commands and a separate headless engine do not prove the primary browser path. [Native inspection](https://github.com/storytold/gridcraft/blob/84acf6293b1dc1fc09837524e035d674eb4d6741/crates/engine/src/cmd/inspect.rs), [file operations](https://github.com/storytold/gridcraft/blob/84acf6293b1dc1fc09837524e035d674eb4d6741/crates/engine/src/cmd/file.rs).
- Shared numeric input reaches binary64 and text can be parsed as spreadsheet input. Target mapping must preserve literal text/formula markers and reject unsupported precision, rather than equating a correct JSON/schema with a correct workbook. No broader installed-version behavior was tested in this pass.

### Persistence and API Findings

Retained retries, source-version conflicts, binding CAS, job stages and restart reconciliation justify transactional metadata; full frame values can remain immutable files. PostgreSQL plus typed SQLAlchemy is a proposal for review. Files-only would need real equivalent transaction/journal/recovery behavior, while bounded SQLite remains an alternative—not a second backend to build by default.

Use generated typed ORM/query expressions within persistence adapters; no required Polars-to-SQL round trip or observation-per-ORM-object ingestion. Pin run inputs in short transactions, serialize app mutation by target/scope, persist effect intent before dispatch and treat lost acknowledgements as ambiguous. Conditional metadata update cannot undo an already executed app effect. [Typed mappings](https://docs.sqlalchemy.org/en/21/orm/declarative_tables.html), [version-counter limitations](https://docs.sqlalchemy.org/en/20/orm/versioning.html), [PostgreSQL isolation](https://www.postgresql.org/docs/current/transaction-iso.html).

Strict validation still needs explicit field/key/unit/precision rules. Polars schema inference and Pydantic strict JSON/Python behavior do not replace the common normalization contract. [Polars construction](https://docs.pola.rs/api/python/version/2/reference/api/polars.from_dicts.html), [strict validation](https://docs.pydantic.dev/latest/concepts/strict_mode/).

Official current MCP Python APIs use MCPServer. Mounted ASGI needs the host lifespan to enter the session manager, with a correctly composed mount path and explicit host/origin settings. Authentication/resource audience and shared authorization are separate; a static test token is not generic OAuth interoperability. [SDK ASGI](https://py.sdk.modelcontextprotocol.io/run/asgi/), [authorization](https://py.sdk.modelcontextprotocol.io/run/authorization/).

Read-only PyPI metadata inspection reported FastAPI 0.143.0, Pydantic 2.14.1, MCP 2.3.0, Polars 2.0.0, SQLAlchemy 2.1.4, psycopg 3.3.6, Alembic 1.20.0, Uvicorn 0.54.0, defusedxml 0.7.1, Ruff 0.17.0, Pyright 1.1.414, Radon 6.0.1, pre-commit 4.7.0, pytest 9.1.1 and httpx 0.28.1. These are dated registry observations, not installed/resolved dependency pins or a compatibility test. The bounded foundation resolves/locks selected dependencies before implementation checks. [PyPI metadata example](https://pypi.org/pypi/mcp/json).

### Browser Reference and Actual Host Findings

The explorer resolved `D:/Source/because-security-quant-terminal`, read its applicable guidance and inspected its real-app fixtures/runner. The actual runner defaults screenshot/video/trace off; safe review groups opt into recording. Adopt the ownership, diagnostics and external-effect process while explicitly enabling Craft evidence. The reference's terminal-control handoff remained unaccepted because cleanup failed despite passing assertions; its browser release gate was unfinished. Do not present it as completed Craft coverage. See [browser-verification-plan.md](browser-verification-plan.md) for concrete local links and the adapted journey/evidence packet.

Direct read-only host probes confirmed Windows docker is a PowerShell WSL wrapper; `wsl.exe -d Debian -- docker info` returned server 29.7.2 on Debian GNU/Linux 13, and Compose reported 5.4.0. No Craft services or browser were launched.

### Synthesis and Decomposition

- **Generalization:** stable typed operation/value/evidence contracts, shared fixed middleware, and self-contained capability packages support later domains/apps without implementing their behavior now.
- **Adopt:** standard Python entry-point packaging and established HTTP/MCP/ORM/browser tools; avoid custom plugin packaging, query engines, event stores or identity providers. [Entry-point specification](https://packaging.python.org/en/latest/specifications/entry-points/).
- **Build:** reporting-specific contracts, controlled compilation/theme resolution, application receipts and mode-specific GridCraft mapping/semantic validation.
- **Simplify:** one coordinated service profile and one reviewed metadata backend; no broker, full CQRS infrastructure, notebook/client SDK, unused domain/compute/shared transport implementation, automatic plugin installation or GridCraft source build.
- **Split:** kernel operations, browser verification, snapshot/runtime, report/packs and app reporting are independently closable seams. The Design gate requires a roadmap split rather than a single all-feature implementation spec. [Blueprint](architecture-blueprint.md), [draft roadmap](../../steering/roadmap.md), [discovery review](design-discovery-review.md).

Core steering is consolidated. The ledger records 13 planned core module capabilities and 19 planned app/domain package candidates, separately from zero actual production modules/packages. At the original proposal there was one real spec; after the owner's approval there are two, with operation-kernel requirements/Design approved and its task plan generated for review. No umbrella design.md was created. The other four roadmap scopes remain uninitialized.
