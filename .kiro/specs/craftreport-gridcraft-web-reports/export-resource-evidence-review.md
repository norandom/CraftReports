# Independent export ownership amendment review

Date: 2026-10-25. Reviewer: `/root/review_export_ownership_amendment`.

## Verdict

**PASS — design proposal only; human design/task approval remains required.**

Reviewed `export-resource-evidence-amendment.md`, SHA256
`5173e64163a1697aa9444d74e8dcfeade131ed2d8d973b6d8cdd48a9c403c6fa`,
against the approved Design, requirements 4–6, task 12, project steering,
`breadth.toml`, `quality.toml`, and the rejected implementation review at
`artifacts/state-review-2026-10-25/export12-review.md`.
No source, tests or browser behavior were reviewed or executed here.

## Findings

No blocking design issue remains in the proposed ownership change. The three
explicit app resource kinds resolve the generic upstream artifact/destination
routing conflict. Destination IDs denote configured output files; artifact
resource IDs denote publication slots, while operation-derived IDs identify
immutable historical artifacts. Those roles must remain distinct in codecs,
declarations, evidence and readback.

The amendment retains canonical app facts with trusted operation/principal,
RunPins, target, dependencies, byte identity and publication disposition. It
correctly separates canonical fact digests from XLSX digests and requires real
composed evidence/resource readback. Original precondition pins remain separate
from the complete observed completion set; the approved Design also requires
that complete set on every stage evidence reference. Existing kernel authority
and exact-set checks remain authoritative. No second journal or caller-supplied
assurance is authorized.

The guard guarantee is bounded to cooperating operations in one process.
Exclusive creation protects deny-overwrite against a competing creation.
Explicit replacement plus a digest precheck does **not** establish atomic
compare-and-swap against an external writer. Revised decisions 2 and 6 explicitly
check the last prepublication observation and require destination writers in the
supported profile to use the composed guard. Detected interference or uncertain
postpublication digest cannot become verified success. A successful readback
establishes the observed bytes then; it cannot promise the destination never
changes afterward. The requested wording clarification is resolved; the design
does not promise detection or fencing of every noncooperating external write.

## Scope and next gate

The existing 2,000/300/50/10 limits, declared app ownership, real installed-client
and released-browser gates, and task 13 dependency remain intact. No budget
feasibility claim follows from this review. Guide/demo delivery stays in its
existing task 15 ownership and remains necessary for feature acceptance.

Obtain human approval of this proposal, then reconcile the Design's provider
boundary and task 12 contract before implementation. This PASS neither accepts
the rejected implementation nor closes task 12 or authorizes task 13.
