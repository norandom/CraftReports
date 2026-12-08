# Design Discovery and Decomposition Review

Date: 2026-10-13. Discovery result: **DECOMPOSITION_REQUIRED**, subsequently addressed by owner approval of the five-part split. Current status: **DECOMPOSITION_APPROVED; KERNEL_TASKS_PENDING_REVIEW**. This is not a passing finalized-Design gate.

## Approval and Requirements Baseline

The owner accepted generated requirements with "ok", then explicitly chose producer-ordered snapshots with older-arrival rejection. The owner subsequently requested self-contained modules/command middleware, Playwright screenshot/video evidence, Docker in Debian WSL, and latest official GridCraft downloads without local compilation.

The current foundation baseline has 12 requirement areas and 110 criteria. Requirements approval is recorded; Design/tasks approval and implementation readiness remain false. Numeric engineering caps and the breadth map remain unapproved.

## Discovery and Synthesis

Read-only research examined native/web GridCraft contracts and the prototype, data/persistence choices, actual repository/tooling and the owner's Playwright reference. Main-context synthesis identified shared typed operation contracts, self-contained app/domain packages, fixed middleware, immutable snapshot/artifact pins and real browser external-effect evidence as the reusable seams.

Adopt Python entry-point discovery and established typed HTTP/MCP/ORM libraries where selected; do not invent packaging, a universal query language, broker/event store or identity provider. Build the report-specific operation/evidence contracts and app mapping; keep future domains and unused scaffolding parked.

The primary browser adapter uses the released app UI/file paths. Its first executable prerequisite slice proves paste/control/save/reopen on the downloaded bundle before broader renderer functionality. A documented upstream primitive is not a runtime pass.

## Why the Umbrella Design Is Not Finalized

The Design review gate states: "If the design reveals multiple independent responsibility seams that could move separately, stop and split the spec or return to roadmap discovery instead of forcing them into one spec."

This umbrella now includes independently closable kernel/operation contracts, browser verification, snapshot/runtime state, report/packs and app-driver work. The owner explicitly prioritizes one-by-one modular delivery across a wide horizon. A single all-feature file/task plan would obscure these boundaries.

The [architecture blueprint](architecture-blueprint.md) and [roadmap](../../steering/roadmap.md) made the split reviewable. The owner's subsequent "ok" approved that split and starting the kernel. [Kernel requirements](../craftreport-operation-kernel/requirements.md) are now explicitly approved and the [kernel Design](../craftreport-operation-kernel/design.md) is approved and [tasks](../craftreport-operation-kernel/tasks.md) are generated for review; the other four scopes remain uninitialized. No umbrella design.md was written and its Design-generation flag remains false. Concrete implementation choices in the blueprint remain proposals until their bounded Design reviews.

## Evidence Scope

Verified observations include actual project inventory and Docker/Compose availability in Debian WSL. Published GridCraft release assets/source, library APIs and the reference Playwright flow were researched. No dependencies were installed, Craft web assets downloaded/deployed, browser opened, new workbook exported, video captured or runtime acceptance tests run.

Document/configuration validation checks requirement IDs/EARS, links, approval flags, truthful spec/module/package counts, parked scopes and source-build exclusions. Those checks do not establish a working product.
