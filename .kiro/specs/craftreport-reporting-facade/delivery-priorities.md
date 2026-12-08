# Delivery Priorities and External Portfolio Producer

Status: confirmed product direction, 2026-10-13. [Generated requirements](requirements.md) formalize the selected foundation and have owner approval with subsequent scoped clarifications. Design/tasks remain unapproved; no runtime implementation is claimed.

## Required Paths

| Path | Priority | Outcome to specify |
| --- | --- | --- |
| Live dashboard | Required | Incoming versions update the selected visible sheet/chart; controls, freshness and failures are inspectable. |
| XLSX export | Required | Actual saved bytes represent one named completed snapshot, with values and declared presentation verified after reopen. |
| App-to-app MCP | Required | An ordinary software client discovers contracts, publishes data, requests updates/exports and inspects completion through the facade. |
| AI assistance | Optional | AI can help author definitions or call validated operations; all required paths work without a model. |

This refines the earlier declarative definitions plus AI/API choice. AI is an optional consumer, not a required execution engine. REST remains the external push direction; MCP transport and endpoint syntax need design.

The owner selected foundation-only implementation using supplied data/metrics, latest-complete resume instead of replay, and clearly marked draft export while required failed/unevaluated checks block validated release. Local portfolio calculations and built-in GIPS rules are outside this spec. Draft export still obeys input/access and save/reopen validation.

Latest is ordered by the producer's snapshot version within an identified feed. Previously unseen older arrivals are rejected; receipt time does not define latest. Known identical retries return their prior identity without reapplying old content.

The proposed first slice is external publication -> visible GridCraft refresh -> snapshot-pinned XLSX export -> MCP inspection/read-back. WordCraft/PDF are additional scope only when explicitly required. The prototype's 10-second cadence is a reference test, not a general latency or throughput guarantee.

Specify accepted, processed and visibly applied versions, overlapping updates, pause buffering, late/out-of-order inputs, recovery and export-during-refresh before implementation.

## External Allocation Framework

The user's separate Python framework allocates portfolios and sends data and different metrics. It remains outside CraftReport, like Jupyter. Receiving results does not transfer optimization, allocation or trade-execution ownership into this project.

Candidate inputs include portfolio identity, positions/weights, valuations, allocation outputs, time series and producer-computed metrics. Exchange typed versioned contracts rather than shared mutable dataframes.

Imported metrics identify value/series type, units, period/as-of time, relevant currency/conventions, source snapshot, producer/method versions and declared validation evidence. Observation, producer and receipt time are distinct. Exact mandatory fields depend on each metric contract.

Each request selects calculation ownership: consume imported results, calculate a supported CraftReport method, or reconcile both independently. Do not silently replace a producer's number with a similarly named local result. Preserve imported/unchecked, independently checked and failed/unavailable states. Related datasets forming one allocation snapshot need a complete version manifest.

## Future Domains

| Use | Scope to establish before activation |
| --- | --- |
| Portfolio/finance | First use case: metrics, performance/risk basis, lineage and applicable GIPS evidence. |
| Financial accounting | Accounts/entries, periods, mappings, precision, reconciliation and corrections; reporting does not automatically mean ledger posting. |
| Forensic accounting | Source evidence, reproducible tests, findings and review; anomalies are distinct from established wrongdoing. |
| Invoices | Supplied facts, amount/rounding policy, document identity and draft/issued/corrected lifecycle; rendering differs from issuance/posting. |
| Book reports | Meaning unresolved: accounting-books reports or reports about publications. |
| Tax sheets | Jurisdiction/year, source facts, versioned calculations and review; producing a sheet differs from filing. |
| DIN-style letters | Later WordCraft use: confirm intended standard/edition and template rules. |
| Assessments | Later WordCraft use: methodology, evidence, findings, ratings where requested and review. |

These are domain orientation, not accounting/legal advice or standards-conformance claims. Detailed standards research belongs to each activated spec. Future domains remain parked in the ledger; shared report composition, themes, evidence and adapters are reused.

## Acceptance Candidates

1. With AI disabled, a synthetic producer publishes a complete allocation/metric snapshot and receives precise validation findings.
2. The intended visible GridCraft sheet/chart shows that version; actual controls affect refresh and freshness is inspectable.
3. Export during incoming updates captures one declared complete version. XLSX bytes reopen with matching values and supported styles/charts.
4. An ordinary MCP client exercises discovery, publication, refresh, export and status against the real facade; shared operations agree with REST contract fixtures.
5. Rejected inputs, retries, out-of-order versions, disconnection and partial mutation preserve last-good state and expose status according to explicit policy.

See [external ingestion](external-data-ingestion.md), [feature map](feature-map.md), [core structure](core-structure-map.md), [verification workflow](verification-workflow.md), [Crystal delta](crystal-reports-delta.md) and [data architecture options](data-architecture-options.md).
