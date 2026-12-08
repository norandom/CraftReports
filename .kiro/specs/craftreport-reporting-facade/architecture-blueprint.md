# Modular Architecture Blueprint

Status: architectural proposals for bounded Design reviews, 2026-10-13. The owner approved the five-part decomposition and starting the operation kernel; its requirements/Design are approved and its task plan is generated for review. Concrete mechanisms in this blueprint are not finalized Design decisions. Approved foundation requirements remain the acceptance baseline. This is not a finalized design.md, tasks, source code or a deployed service.

## Stable Core and Self-Contained Capabilities

Use a small shared core for typed values/contracts, operation dispatch, access/retry/version rules, operation receipts and evidence references. Generic snapshot handling, report compilation and themes remain cohesive capabilities with explicit ports; they do not acquire portfolio/GIPS/accounting logic.

Optional domain and app capabilities are installed packages, not forks of the core. Each package carries its descriptor, compatibility range, settings schema, typed commands/queries, implementation, tests, examples and documentation. An app package additionally declares mode/build-specific capabilities and actual output-verification support.

The first app package is GridCraft. Future portfolio-method, accounting, forensic, invoice, tax or WordCraft packages are activated one at a time through their own spec/breadth entry. Not every utility or persistent entity becomes a plugin.

Candidate layout (planned only):

```text
src/craftreport/
  contracts/                 Stable values and operation/plugin contracts
  application/               Facade, dispatcher, middleware, narrow ports
  data/                      Supplied-value/schema/snapshot preparation
  reporting/                 Generic semantic report compilation
  themes/                    Configurable semantic style resolution
  policies/                  Scoped reporting findings and release eligibility
  runtime/                   Jobs, bindings, refresh and reconciliation
  adapters/storage/          One selected metadata/artifact implementation
  interfaces/                Thin REST and MCP entry points
  composition/               Allowlisted capability assembly
packages/craftreport-gridcraft/
  pyproject.toml
  src/craftreport_gridcraft/  Descriptor, browser/native drivers and inspection
  tests/                     Package-owned contract and adapter tests
  docs/                      App modes, capabilities and troubleshooting
tests/e2e/                   Real facade-to-app reference journeys
deploy/                      Downloaded web assets and project Compose profile
examples/                    Public definitions, themes and synthetic packs
```

Local financial calculation/domain implementations remain parked; no unused module/package scaffolding is authorized by this tree. Native and browser drivers belong to the app package rather than leaking native operations into the generic reporting core. Native support is a separate optional execution profile; browser verification is the primary direction requested by the owner.

## Package and Dependency Contract

Discover operator-allowlisted installed packages through the standard Python entry-point group `craftreport.capabilities`. The selected package exports a descriptor/factory with plugin ID/version, core-contract compatibility, provided/required capability IDs, settings schema, operation descriptors and verification status. Reject duplicate IDs, incompatible schema ranges and dependency cycles at startup. Do not silently activate every installed entry point.

Each operation descriptor identifies a stable namespaced name, request/result contract, command-versus-query kind, required access/target capabilities, and mutation/evidence scope. Factories receive narrow typed ports; they do not receive a global container, raw database session or unrestricted native engine client.

Domain plugins reference app capabilities through semantic report contracts. They do not import `craftreport_gridcraft` or another concrete renderer. App plugins do not own financial formulas. Capability dependencies are explicit; cross-plugin imports are not the dependency mechanism.

Templates/themes remain declarative packs. Loading a private template is not permission to execute plugin code. Plugin installation/version upgrades are deployment actions; hot installation/reload, a marketplace and a sandbox for untrusted code are outside this foundation.

Adopt standard entry-point discovery rather than invent plugin packaging. [Python metadata](https://docs.python.org/3.12/library/importlib.metadata.html), [entry-point specification](https://packaging.python.org/en/latest/specifications/entry-points/).

## Command Pattern and Middleware

Commands express intended changes or work: publish snapshot, save definition, run report, start/pause/resume/stop and export. Queries inspect definitions, capabilities, versions, operation status, findings and artifacts. A request that starts work is a command regardless of its name.

```mermaid
flowchart LR
    Caller[REST MCP or UI caller] --> Decode[Shared typed decoding]
    Decode --> Dispatch[Operation dispatcher]
    Dispatch --> Access[Access and capability checks]
    Access --> Retry[Retry and version checks]
    Retry --> Handler[Registered operation handler]
    Handler --> Job[Owned effect and reconciliation]
    Job --> Receipt[Stage receipts and evidence]
```

Thin transport handlers use one dispatcher. UI/worksheet controls translate into the same typed operations; they do not own another live scheduler. MCP transport sessions are not durable business jobs. This is command/query separation, not a requirement for event sourcing, two databases or a message broker.

Proposed public contracts are `CommandEnvelope[T]`, `QueryEnvelope[T]`, `Principal`, `OperationDescriptor[T, R]`, `OperationReceipt[R]`, `StageResult`, `FailureDiagnostic` and `EvidenceRef`. An envelope carries operation/schema identity, typed input, caller scope, retry identity for mutations and expected binding generation where relevant. Results distinguish accepted/pending, complete, partial, ambiguous, failed and denied outcomes.

Fixed shared middleware owns decoding/normalization, authorization, capability/version guards, retry identity and receipt/evidence handling. Capability handlers own domain behavior. Query execution cannot mutate canonical state. Do not offer plugins arbitrary middleware ordering that bypasses shared guards.

Stateful commands record intent before external effect, release database transactions during app work, then reconcile read-back and conditionally advance binding state. A database generation check protects the receipt; per-target serialization and actual content read-back protect external mutation. Unknown external outcomes are ambiguous, not automatic retries.

## Data and Persistence Responsibilities

External JSON is a transport envelope. Validate declared types, precision, units, feed identity and producer version before creating immutable input references. Polars can prepare supplied frames inside the data capability; report/model contracts do not expose live frames. There is no mandatory JSON -> Polars -> SQL round trip.

Latest is the highest complete producer-ordered snapshot version for the bound feed. Reject unseen older arrivals; identical retained retries return their existing receipt without reapplying old data. Distinct feeds do not share an implicit sequence, and incomplete bundles do not advance a report's complete pointer.

The persistence proposal is PostgreSQL transactional metadata through typed SQLAlchemy/query expressions, plus immutable input/artifact files. Metadata covers definitions, feed/version references, retry keys, binding generations, jobs/attempts, run pins, findings and artifact receipts. Full observation frames need not become ORM entities. Files-only metadata would require equivalent transactional/journal/recovery machinery; it is not selected merely to avoid handwritten SQL. Database/ORM selection remains a Design decision for review.

Atomic publication promotes and verifies immutable bytes before committing accepted metadata. Interrupted precommit writes can be orphaned; accepted snapshots cannot reference unpublished bytes. Pin run inputs in a short transaction. Retention exposes unavailable content truthfully. Temporary SQL tables do not serve as durable snapshots shared across requests/workers.

## GridCraft Deployment and Browser Adapter

The owner requires the **latest official release**, version **0.6.1 or newer**, downloaded from [GridCraft releases](https://github.com/storytold/gridcraft/releases). Resolve latest once for deployment, verify the selected web archive against the published checksum, and record release/build/asset hash in evidence. Do not build GridCraft locally, use a source-commit build to obtain unreleased features, or change app versions during a run.

As inspected on 2026-10-13, latest is v0.6.1 and its web archive is available. Its released bundle does not include the parent file bridge found on a later source commit with the same workspace version. The release version string alone is therefore insufficient capability evidence.

Docker serves the downloaded static app assets. The browser owns the WASM engine. The host's `docker` command was confirmed as a PowerShell function invoking WSL; Debian WSL reports Docker 29.7.2 on Debian GNU/Linux 13 and Compose 5.4.0. Run deployment commands inside that distro, with explicit WSL paths and published browser origins. A separately provisioned server may provide configured URLs; tests must not tear down infrastructure they do not own.

The browser driver uses actual UI input: range selection, typed paste, chart controls, worksheet controls, Save/Save As and actual file input/download handling. Cells/ribbon controls are canvas content, so ordinary DOM locators are not assumed. Use a pinned viewport/layout with screenshots and semantic workbook inspection as the outcome oracle.

For the released build, prove a real picker/download save route in the selected browser. A browser-native file-system picker is not a Playwright download event. Do not replace save APIs with a mock and claim persistence. A file bridge may be used only when a later downloaded release actually contains it and passes capability tests; it is not an arbitrary command bridge.

The first bounded browser proof must update owned cells and line-chart data, preserve unrelated sentinel content, activate a real worksheet control, capture XLSX, persist/read bytes and reopen them in a fresh verifier page/context. Keep the dashboard session intact. A headless/native engine's success does not prove this browser path.

Native GridCraft remains a distinct profile: newline-delimited JSON, guarded same-session byte capture, and separately identified verifier. It must not substitute for the primary browser acceptance journey.

## Module Acceptance and Growth Rules

Each capability closes with its own contract tests and actual boundary evidence. App packages additionally need same-session user actions, persisted output and reopen evidence. The integrated reference journey proves the composed system; package tests do not replace it.

New capabilities declare spec, dependency/API compatibility, paths, commands, outputs, validation scope, LLOC budget and closure/evidence in the ledger before tasks/code expand. Proposed limits remain 50 function LLOC, 300 module LLOC, 1,500 capability LLOC and McCabe 10, awaiting review. Tests are measured separately; moving code across files does not reset a capability budget.

Keep core interfaces stable through versioned contracts and conformance fixtures. An incompatible plugin upgrade fails closed with a diagnostic; activate/migrate explicitly. Revalidate dependent modules when contract, app bundle, output schema, template or method versions change.

## Decomposition Readiness

The umbrella's 110 acceptance criteria span independently deliverable operation/kernel, snapshot/runtime, report/packs, browser verification and app-adapter seams. The Kiro Design gate requires splitting independent seams instead of forcing them into one implementation spec. The owner approved the five-part [roadmap](../../steering/roadmap.md); only the operation-kernel child is initialized, with requirements/Design approved and task-plan review pending. This does not approve tasks or create the other four specifications.

This blueprint makes the architecture reviewable; a finalized design.md must follow the chosen bounded spec boundaries and executable browser prerequisite evidence plan. See [browser verification](browser-verification-plan.md) and [research](research.md).
