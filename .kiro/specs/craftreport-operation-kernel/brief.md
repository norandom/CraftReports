# Brief: craftreport-operation-kernel

## Problem and Intended Change

CraftReport's report owners, software integrators and capability authors need consistent operations as the product grows across Craft applications and reporting domains. The repository currently has an approved reporting-foundation acceptance baseline and a historical GridCraft prototype, but no production Python facade. Adding each integration independently would duplicate validation, access, retries and completion semantics.

Introduce the smallest shared operation foundation that lets an operator activate compatible installed capabilities and lets ordinary software discover and invoke their typed operations through one consistent contract. AI remains optional. New capabilities must be developable and verified individually without implementing the future domain/app horizon.

## Approval Provenance

On 2026-10-13 the owner replied "ok" to the five-part decomposition and starting the operation kernel. This approves the split and initiation of this bounded specification. It does not approve newly generated requirements, a finalized Design, tasks, implementation, a database choice or numeric code budgets.

The owner subsequently replied "approved" to the generated 36-criterion kernel requirements. Requirements approval is recorded in spec.json. The owner then explicitly approved the [Design](design.md), including scoped engineering selections. The [task plan](tasks.md) is generated for separate review; implementation remains unapproved.

## Scope

- Operation and capability discovery, declared request/result contracts and compatibility diagnostics.
- Explicit activation of installed capability packages with declared dependencies.
- Consistent request validation, access, capability, retry and version checks.
- Inspectable operation outcomes, stage evidence and failure diagnostics.
- Ordinary MCP and external software invocation using the same semantics, without AI.
- Conformance evidence using synthetic capabilities, with accurate limits on what this evidence proves.

## Boundary Candidates

- Shared typed contracts, operation dispatch, fixed command/query guards and narrow service contracts belong to this foundation.
- Capability authors supply their operations and verification cases; they cannot replace shared guards or make a template execute code.
- Persistence and runtime implementations are adjacent. The kernel defines their required behavior and fails closed when a required guarantee is unavailable; durable scheduling/restart implementation belongs to the snapshot/runtime spec.
- Concrete endpoint syntax, package discovery mechanism, middleware arrangement and storage interfaces are Design decisions informed by the [blueprint](../craftreport-reporting-facade/architecture-blueprint.md).

## Out of Scope

Dataset publication implementation, producer ordering storage, report definitions/compilation, themes/packs, quality rule evaluation, live scheduling, GridCraft drivers/deployment, file export/reopen, portfolio calculations, GIPS engines and later app/domain packages. No hot plugin installation, marketplace or untrusted-code sandbox. No source trees for parked capabilities.

## Upstream / Downstream

- **Upstream:** [approved umbrella requirements](../craftreport-reporting-facade/requirements.md), [roadmap](../../steering/roadmap.md), project steering and user-confirmed modularity/command-pattern direction.
- **Downstream:** browser verification consumes evidence identities; snapshot runtime supplies retained operation/state guarantees; report/model packs supply report semantics and scoped findings; GridCraft web reports supply actual target effects and output verification.
- A contract/version, retry-scope, receipt-state or access-policy change requires revalidation of these dependents when activated.

## Closure Evidence

The eventual kernel implementation must demonstrate supported and rejected capability activation, deterministic discovery/invocation, equivalent behavior through ordinary software and MCP, concurrent retry handling, access rejection, truthful outcomes and fail-closed unavailable dependencies using synthetic fixtures. This is contract/integration evidence only. The composed reporting flow still requires the real browser screenshots, videos and persisted XLSX/reopen evidence defined by the umbrella.

Typed Python, Ruff, Pyright strict, pre-commit/CI parity and scoped breadth/complexity budgets are approved kernel development constraints. Tool installation, locking, hook execution and enforcement remain pending implementation. Latest official GridCraft downloads without local compilation remain binding on the later browser/app specs.
