# Export resource and evidence ownership amendment

Status: approved by the project owner on 2026-10-25 after independent design
review. Approval covers this bounded resource/evidence contract, not task 12
completion or a numeric budget increase. Reviewed proposal SHA-256:
`5173e64163a1697aa9444d74e8dcfeade131ed2d8d973b6d8cdd48a9c403c6fa`.

## Problem and scope

Task 12 declares guarded artifact and destination publication, but the Design's
AppProviders boundary assigns only `gridcraft_document` and `gridcraft_artifact`
to the app. The current implementation instead declares generic `artifact` and
`destination` resources and delegates them upstream. It also returns an
`artifact_publication` reference without a retained publication fact. Independent
review rejected these paths on 2026-10-25. This proposal resolves that ownership
conflict within task 12; it does not accept the existing implementation.

## Proposed decision

1. AppProviders owns exactly `gridcraft_document`, `gridcraft_artifact`, and
   `gridcraft_destination`. Other resource kinds remain delegated unchanged.
   A destination identity is an opaque configured `AppSettings.destination_ids`
   entry, resolved beneath the configured artifact root. Callers cannot provide
   paths, origins, principal assertions, or evidence status.
2. The `gridcraft_destination` resource identifies the actual configured output
   file. Its readback distinguishes absent, present with observed bytes digest,
   and unavailable. Permission to replace remains explicit; expected absence or
   digest must match the last prepublication observation under the held lease.
   Resource observations cannot be synthesized
   from a requested result or an old publication receipt.
3. The `gridcraft_artifact` resource is a destination-scoped publication slot,
   identified by the same opaque destination ID. It names the latest retained
   publication outcome for that slot. Each immutable published artifact has a
   separate operation-derived artifact ID. Resource mapping, input expected pins,
   evidence, output, and readback must use these roles consistently. A later
   publication must not rewrite an earlier artifact's immutable fact.
4. Reuse AppFacts' exclusive canonical write/readback machinery and strict value
   codecs for immutable export-stage and publication facts. Retain the actual
   operation ID/key and principal/deployment from the trusted command context,
   full RunPins and target identity, stage outcome and dependencies, candidate
   digest/size, opaque artifact/destination IDs, exact full completion pins, and
   observed publication disposition. Do not create another operation journal or
   let public input supply trusted facts. Interrupted or uncertain writes retain
   their identity and uncertainty; absence of a success fact is not proof that
   no write happened.
5. Route the exact `artifact_publication` evidence scope to these retained app
   facts. Evidence digests identify the canonical fact bytes; the fact separately
   records the XLSX digest. Validate operation/key, trusted subject/deployment,
   resource set, original pins and referenced bytes. Missing, corrupt, mismatched,
   or unavailable dependencies cannot produce available evidence. Existing
   upstream evidence scopes continue to be delegated.
6. Use the existing composed guard and kernel stage/result protocol. Reassert
   the held lease immediately before publication, with no nested acquisition.
   Preserve precondition pins separately from the observed completion versions;
   read the complete declared set through its owners instead of copying old
   lease versions or substituting version `1`. The existing one-process guard
   does not promise filesystem compare-and-swap against arbitrary external
   writers. Default no-overwrite uses exclusive creation even if a competing file
   appears. Replacement requires explicit authority and current digest checks.
   There remains a check/replace race with noncooperating filesystem writers;
   this one-process profile requires destination writes to use the composed
   guard. Detected interference or postpublication digest uncertainty is retained
   as conflict/unknown, never verified success. No claim of fencing arbitrary
   external writers is made.
7. Keep the existing two-pass designation contract: provisional private checks,
   policy decision, actual UI designation, final capture/inspection/fresh-context
   reopening, final policy evaluation, then guarded publication. Final target and
   artifact findings must arise from those actual effects and share the exact
   final scope; never relabel retained findings into a new scope. Missing verifier
   ownership, required assurance, final designation or evidence blocks publication.

## Task 12 acceptance additions

- Prove that generic upstream resource kinds remain delegated while all three
  app kinds are guarded and read back under the configured principal boundary.
- Invoke export through the real composed facade and installed REST/MCP clients.
  Verify retained stage/result and evidence reads, complete pins, same-operation
  retries, and rejection of fabricated or missing publication evidence.
- Test destination creation/deletion/change races, explicit overwrite, failures
  before and after destination mutation, fsync/readback ambiguity, and preservation
  of prior immutable facts. Failed prepublication checks leave the destination
  unchanged; ambiguous publication cannot receive blind-retry advice.
- Retain the existing real released-browser, final designation, chart/style,
  independent reopen, export-during-update, screenshots/video and cleanup gates.
  Fake-page tests and private handler calls do not close these requirements.

## Files, limits and sequencing

Implementation stays within existing app values/codecs, facts/providers,
operations, browser/artifact verification, and their declared tests. It does not
add a generic adapter, core journal, new database, or runtime task 13 behavior.
Requirements 4.1–4.6 and 5.1–5.7 retain their original scope.

The approved 2,000 capability / 300 module / 50 function / complexity 10 limits
remain unchanged. Consolidate duplicate capture/inspection and fact construction
only where responsibility is shared; do not compress source or move logic into
another owner to evade limits. Measure the correct implementation. If it does
not fit, retain task 12 as open and present the measured shortfall for separate
review. This amendment grants no budget increase.

The current safety repairs may reject unsupported export before side effects.
They do not activate this new resource ownership or constitute task completion.
The owner-approved contract is incorporated into Design's AppProviders
boundary and task 12 before implementation. Task 13
still depends on accepted task 12.
