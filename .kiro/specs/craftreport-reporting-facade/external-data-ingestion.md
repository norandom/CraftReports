# External Data Ingestion and Deployment Direction

## Confirmed Input and Status

The user needs to push data/grids from Jupyter notebooks through REST or a similar interface. The user also selected Docker Compose as the deployment direction, PostgreSQL if a database is needed, and explicitly excluded DuckDB based on practical experience.

The separate Python portfolio allocation framework is another confirmed external producer of data and computed metrics. Required results are visible live dashboards, XLSX exports and app-to-app MCP; AI is optional. The earlier conditional PostgreSQL preference is now under reconsideration; no replacement is selected. JSON publication does not imply a Polars-to-SQL storage step. See [delivery priorities](delivery-priorities.md) and [data architecture options](data-architecture-options.md).

**Scope boundary:** Jupyter remains external. This project owns the server-side ingestion, validation, snapshot, report-update and status contracts. It does not implement or deploy Jupyter, notebooks, kernels, widgets, notebook integration, or a notebook/client SDK. Any external caller can implement the published API contract.

This document records the required integration use case and proposed contracts/topology. It does not implement a server or client, approve formal design, or settle endpoint syntax, payload limits, authentication details, or a database requirement.

Latest direction is self-contained capability packages with shared typed command/query middleware, primary browser deployment through Debian WSL Docker or configured remote instances, and Playwright screenshots/review videos plus artifact/reopen evidence. Download the latest official GridCraft release (minimum 0.6.1); do not compile it locally or assume source-main file bridges exist in the released bundle. Latest input means producer-ordered versions per feed; unseen older arrivals are rejected. See [blueprint](architecture-blueprint.md) and [browser verification](browser-verification-plan.md).

## External Caller Interaction

An external producer, such as a notebook or the allocation framework, publishes named datasets/grids and explicitly identified imported results to CraftReport. The service returns an identified, validated input snapshot. The caller can bind that snapshot to a report/grid and request an update in a specific visible Craft app session. The same data can later feed WordCraft tables or other report targets.

The server-side interaction is: publish data -> receive snapshot identity and validation findings -> submit report/grid refresh with that identity and the selected target -> inspect run status and evidence. External applications own dataframe serialization and their calling code.

A composite API operation, if later specified, must distinguish data acceptance from rendering status. A successful upload is not evidence that the document has been updated.

## Operation Boundaries

| Operation | Side effects | Candidate result |
| --- | --- | --- |
| Inspect input contract or capabilities. | Read-only. | Supported schema/types, target features and constraints. |
| Publish a dataframe/grid. | Creates or resolves an immutable dataset version after validation. | Snapshot ID/version, row/column/schema summary, input findings and provenance. |
| Refresh a bound report/grid. | Starts work and can mutate the explicitly selected document. | Run/job ID, pinned input/definition versions, target identity and status. |
| Inspect run status/evidence. | Read-only. | Progress, completion/partial-failure receipt, resulting artifact and validation references. |

REST is a proposed common ingress, implemented by the HTTP interface over shared application use cases. Caller implementation and client-side serialization remain external; the server validates and decodes supported payloads. Jupyter has no privileged ingestion path or implementation dependency in CraftReport.

Candidate routes for design review are dataset snapshot publication, report-run submission, and run inspection. Route names and HTTP framework selection remain open; these are not documented live endpoints.

## Data and Grid Contract Topics

- Named datasets/grids bind through stable identifiers. A new push creates a version; report runs bind to explicit versions rather than mutable notebook memory.
- The first candidate update behavior is publishing a complete replacement snapshot under the same logical name. Append, keyed merge, and cell patches need explicit semantics and are not assumed from the word "push".
- Preserve schema, column order, nulls, supported numeric types, dates/timezones, and declared precision. Define behavior for NaN/infinity, decimals, large integers, nested types, and unsupported types rather than coercing silently.
- Row index/key meaning, display labels, units, number formats, and presentation ordering belong in explicit metadata, separate from the values.
- Strings are values by default. A text cell starting with `=` must not silently become an executable spreadsheet formula. Formula intent, if supported later, is a separate validated operation/field.
- Source provenance may include a caller-supplied notebook/reference, execution label and method/environment information. Such metadata is declared provenance, not proof the notebook was executed as claimed.
- Notebook-computed portfolio metrics enter as imported results. Transport/schema validation does not independently validate their methodology, calculations, or GIPS applicability.
- Data ingestion can support a direct grid presentation without a portfolio calculation stage. Domain checks are selected by the declared data/report contract.

## Transport Proposal

Use JSON for request metadata and small explicitly typed grids. Evaluate Arrow IPC as the preferred dataframe payload and Parquet as an optional persisted/interchange format where useful. Polars supports IPC and Parquet writing; end-to-end compatibility must be tested for supported types. [Polars IPC](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.write_ipc.html), [Polars Parquet](https://docs.pola.rs/api/python/stable/reference/dataframe/api/polars.DataFrame.write_parquet.html).

The selected Arrow IPC file/stream format and decoder must agree. An IPC file and an IPC record-batch stream are different framing choices. Supported payload formats, compression, maximum sizes and upload buffering/chunking belong in the negotiated/versioned ingestion contract. [Arrow serialization](https://arrow.apache.org/docs/format/Columnar.html#serialization-and-interprocess-communication-ipc).

JSON alone needs explicit schema and value encoding when its native representation cannot preserve the required type or precision. Do not choose a convenient serialization that invalidates the numerical accuracy contract.

## Validation, Retries, and Visible Completion

- Publish a usable snapshot only after upload, decoding, declared-schema checks and selected input checks complete. Preserve the prior accepted version on rejection.
- Return actionable dataset/column/row-level findings where applicable, including unsupported types and malformed payloads.
- Bind retry identity to the caller, operation and payload/version. A retry of the same upload/run submission should resolve to the same accepted operation; reuse with different content should be rejected.
- Define version/concurrency checks for named dataset bindings and document updates. Do not overwrite a newer binding or unrelated document through an ambiguous target.
- Distinguish ingestion receipt, queued/running work, successful native update, verified output, and partial/ambiguous failure.
- A disconnected or incompatible target is explicit; do not fall back to an invisible headless result when the caller requested a visible window.
- Native mutation retry safety is separate from HTTP request deduplication. A crash after app mutation but before acknowledgement needs reconciliation or an ambiguous outcome, not blind replay of insert/append commands.

## Docker Compose, Browser and Native App Boundaries

```mermaid
flowchart LR
    Notebook[External notebook or allocation producer] --> Api[CraftReport facade REST and MCP in Compose]
    Ai[Optional AI and ordinary clients] --> Api
    Api --> Core[Shared core and Polars runtime]
    Core --> Files[Snapshot and artifact storage]
    Core --> Db[Optional PostgreSQL]
    Core --> WebAdapter[Mode specific web adapter]
    WebAdapter --> Browser[Identified project browser session]
    WebService[Craft app web service in Compose] --> Browser
    Desktop[Interactive Windows connector] --> Api
    Api --> Desktop
    Desktop --> Grid[GridCraft native session]
    Desktop --> Word[WordCraft native session]
    Desktop --> Other[Other registered Craft apps]
```

The native connector/API arrows describe outbound registration, work retrieval and result acknowledgement; they do not require opening native app ports to the network. The web path is separate: the app service serves assets while the browser hosts its engine; the adapter's same-session control/file-transfer mechanism must be specified and verified.

Proposed responsibilities:

- **Compose service:** HTTP/shared API and Polars/application runtime. Begin together; a separate worker is an option only if job duration or isolation warrants it.
- **Craft app web services:** separately configured/pinned supported web bundles served in the project Compose environment; each selected browser session is a distinct engine instance. This hosting arrangement is not proof of a general web command bridge.
- **Persistent artifact storage:** immutable inputs and generated artifacts, with manifests referencing them. Container replacement must not silently erase reproducibility evidence.
- **Optional PostgreSQL:** definitions, job/lease/status records, manifests, evidence metadata and durable coordination where those requirements justify a relational store. Large frames need not become relational rows merely because PostgreSQL is available.
- **Windows desktop connector:** an interactive user-session process outside the container, registering capabilities, retrieving assigned work, resolving target windows/documents, running native app adapters, and acknowledging results.
- **Project browser:** isolated profile/context, configured origin and explicit page/session identity for web app use and verification; no attachment to the user's ordinary browser. Same-session interaction/export/reopen evidence is required.
- **External caller:** uses the published API address. Jupyter and other callers run outside this project's deployment and implementation scope.

Container loopback and Windows app loopback are different endpoints. Docker host-address discovery does not establish access to every loopback-bound app server or to an interactive desktop. The connector avoids that assumption. [Compose networking](https://docs.docker.com/compose/how-tos/networking/), [Docker Desktop networking](https://docs.docker.com/desktop/features/networking/networking-how-tos/).

GridCraft and WordCraft native control are JSON/MCP app protocols; the HTTP endpoint is owned by CraftReport. The connector maps validated jobs to each app's protocol and retains native app credentials locally. A Windows service must not be presumed equivalent to the visible logged-in desktop session. [GridCraft control](https://github.com/storytold/gridcraft/blob/main/docs/control-protocol.md), [WordCraft control](https://github.com/storytold/wordcraft/blob/main/docs/control-protocol.md).

Supported web/WASM bundles can be served statically from Compose. Native control and separate headless engines do not automatically target a web tab. Browser saves/pickers/downloads and any supported file bridge need their own adapter contract and evidence; static-server storage does not persist edited browser memory. See [verification workflow](verification-workflow.md) and official [GridCraft](https://github.com/storytold/gridcraft/blob/main/packaging/web/README.md)/[WordCraft](https://github.com/storytold/wordcraft/blob/main/packaging/web/README.md) web hosting guidance.

If PostgreSQL is selected, health checks/readiness and application reconnect behavior are required; startup order alone does not prove database readiness. Persistent storage, recovery, and snapshot/manifest reconciliation need explicit validation. [Compose startup/readiness](https://docs.docker.com/compose/how-tos/startup-order).

## Storage and Excluded Technology

CraftReport is intended as a public project while some templates remain private. The service loads private packs from separately configured runtime sources; they are not copied into the public build context or image. Runtime datasets, artifacts, logs and database contents have deployment-specific visibility, independent of source-code publication. See [template pack boundary](template-pack-boundary.md).

**DuckDB is excluded**, including embedded stores, computation backends, and `dbt-duckdb`. Do not reintroduce it through an optional dependency or example.

Polars remains the proposed data/calculation engine. PostgreSQL is the user's preferred database if database-backed persistence is needed. dbt remains optional and requires a separately justified, compatible integration without DuckDB; no replacement SQL engine is selected by this document.

## Meaningful Verification Candidates

1. Server-side API/contract round trips using representative external-request fixtures: types, nulls, precision, timezone metadata, schemas and payload sizes. No Jupyter runtime is required for these tests.
2. Invalid schema/type/data rejection preserves the prior snapshot and visible report.
3. Upload and refresh retries do not create duplicate accepted operations; conflicting content under the same key is detected.
4. A named report refresh targets the intended visible window/document and preserves content outside its declared scope.
5. Connector loss, app restart/key rotation, and crash between native mutation and acknowledgement expose recoverable or ambiguous state.
6. Compose restarts preserve accepted snapshots/artifacts and, where enabled, PostgreSQL metadata; references reconcile after recovery.
7. Imported producer metrics retain method/version/unit/convention identity and remain distinguishable from independently validated metrics and approved output.
8. Browser mode targets the same identified engine/page, captures actual saved/downloaded bytes, reopens them and verifies the promised state; native/headless evidence is not substituted for it.

These are candidate acceptance topics. No REST server, Compose stack or PostgreSQL integration has been implemented in this specification phase. Jupyter, notebook code and client SDK implementation are explicitly outside this project's scope.
