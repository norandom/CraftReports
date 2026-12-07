# Bounded Linux headless continuation within task 5.1

Status: **owner-authorized on 2026-10-15; independent proposal consistency review PASS**.
The reviewed bounded slice below is authorized for implementation.
Task 5.1 remains unchecked; this record does not accept a profile or journey.

## Owner decision and environment

After accepted task 4.2, the owner instructed continuation (`go on`), clarified
that the development host is Windows with no X server in WSL, and accepted the
stated next step, Linux headless calibration, with `ok`. This is authorization
for the bounded route below. No additional owner approval is needed for this
same route. It does not authorize headed execution or waive headed acceptance.

The development host remains Windows. Debian WSL provides Linux execution and
Docker hosting. The Linux browser runs headlessly inside the selected isolated
Linux environment; record whether that environment is Debian WSL itself or an
owned Linux container, its exact identity and the Docker/browser boundary.
Windows browser execution against a WSL-hosted app is still the Windows browser
profile. It cannot establish Linux browser coverage. No X server, Xvfb, WSLg or
other display service is introduced or assumed.

## Authorized scope and stop

Authorize only the **Linux headless calibration and acceptance integration slice
of existing task 5.1**, after accepted 4.1 and 4.2. This covers a separately
reviewed Linux visual profile, explicit profile selection at the existing typed
configuration/browser/visual seams, and the existing complete real reference
journey with finalized evidence and cleanup on that profile. Use existing
BrowserDriver, FixtureManifest/VisualOracle, Journey and Evidence ownership;
do not add a general browser framework or activate another capability.

The required second profile remains a **visible Windows browser with an owned
Debian WSL deployment**, running the same workbook assertions and actual file
round trip. It is not a Linux GUI browser. Preserve requirements **3.5 and 3.6**
and every other acceptance criterion. The owner's headless-only automation
instruction remains binding: the visible journey is **MANUAL_VERIFY_REQUIRED**
pending a separate explicit owner request to run it. Historical headed startup
evidence does not prove this complete journey.

Keep **5.1 unchecked until both mandatory profiles are independently evidenced
and accepted**. A Linux-only result must name its scope and retain the headed
gap; it cannot produce full task or feature acceptance. **Stop before 5.2**.
Tasks 5.2, 6.1, 6.2 and 7, adopter delivery and dedicated/hosted browser CI are
not activated by this amendment. Local Linux evidence is not hosted evidence.

## Linux profile and evidence contract

1. Select a Linux headless profile explicitly through the typed profile identity.
   Bind it to the observed official app/build, pinned Playwright/Chromium,
   Linux/browser environment, graphics backend, locale, viewport and scale.
   Reject unknown or mismatching identities before mutation/comparison. Do not
   reuse the Windows profile by changing an OS label, silently choose a default,
   or fall back to another engine, OS or headed mode.
2. Keep the existing reviewed Windows visual profile, its baseline bytes and
   hashes immutable. Add distinct Linux profile metadata and baseline paths
   within the existing fixture owner. Shared manifest changes must preserve
   Windows entries and their acceptance semantics. Any necessary selector or
   geometry adjustment belongs to a named profile and existing typed owner.
3. Calibration records observed Linux control/cell/chart geometry and candidate
   crops; it does not establish correctness or acceptance. Independently review
   the candidate against the declared fixture cells, chart identity, source
   bindings and presentation. Freeze profile identity, baseline hashes, masks,
   geometry and thresholds after review and before acceptance runs. No
   acceptance run updates its own oracle or derives expected workbook values
   from observed output. Unreliable calibration remains blocked.
4. Reuse the same semantic assertions: fixture marker and typed cells, B3 numeric
   20 to 25, unchanged sentinels, live chart identity/source and changed plot,
   actual Save download, independent inspection of the persisted XLSX bytes,
   and fresh-context reopen of those exact bytes with the same visible checks.
   Record app/browser/deployment/page/document/artifact identities. No download
   receipt, dispatch acknowledgement, screenshot alone or headless MCP session
   substitutes for the promised effect.
5. Freeze final affected source, tests, configuration, fixture and profile inputs
   before collecting acceptance evidence; retain source revision/dirty-content
   hashes, selected Linux environment and served app identity. If a fix changes
   an affected input, collect matching-source evidence again. Retain failed and
   recovered attempts separately, required checkpoint screenshots and finalized,
   independently decodable video, diagnostics, actual bytes and exact reopen.
6. Retain the approved lifecycle contract unchanged: exact owned resources,
   acquisition settlement, bounded cleanup, identified public SDK closure and
   immutable SDK observation limitation, separately observed non-forced native
   subprocess/container shutdown, failure precedence and unrelated-resource
   preservation. Missing prerequisites or mandatory checks remain blocked,
   unresolved or unexecuted, never accepted through profile selection.

## Design and task integration

Amend only current execution/profile notes in Design and task 5.1 plus its
implementation notes. Retain task numbering, requirement mappings, dependencies,
component boundaries and the remaining task graph. Clarify that the original
headed recipe default describes the later adopter interface, not permission to
launch it now. Current automated invocations select headless explicitly.

Replace task 5.1's former stop-before-start bullet with the owner-authorized
Linux-only slice, an independent consistency-review prerequisite and the
separate visible-profile manual gate. Retain its complete-journey and validation
bullets, adding explicit reviewed Linux selection, immutable Windows baselines,
calibration-before-acceptance and final source-bound evidence. Its completion
requires both actual profiles; an unavailable profile keeps the task unchecked.

This supersedes only the earlier amendments' **stop before 5.1** for the bounded
Linux slice. Their historical owner decisions and review records remain intact.
Their other limits and the current resource-specific lifecycle contract remain
binding. Requirements are unchanged; no new requirement identifiers or tasks
are introduced. Original review hashes remain historical. Record new UTF-8/LF
normalized snapshot hashes separately in `spec.json`; do not relabel old hashes
as reviews of the amended files or imply a pending review passed.

## Budgets and delivery limits

Accepted source after 4.2 is **3,168/3,400 LLOC**, with **232 LLOC** remaining.
This is the accepted baseline, not a new measurement or an allocation guarantee.
Browser-only aggregate 3,400, local **50 function / 300 module / McCabe 10**,
other capabilities' 1,500 defaults, ownership and mandatory engineering checks
remain unchanged. No waiver, relocation, hidden refactor savings, numeric
increase or weakened assertion is authorized. If measured work cannot fit,
retain the blocker and obtain a separately reviewed correction.

The planned guide remains
`docs/quickstarts/Quickstart_How_to_verify_GridCraft_in_a_browser.md`, owned by
documentation; the executable remains
`scripts/examples/verify_gridcraft_browser.py`, owned by browser verification.
Their creation, clean-checkout reproduction and delivery checks remain in 6.1;
this bounded slice does not publish an available adopter workflow.

## Review record

- Owner authorization: recorded above; accepted bounded Linux headless route.
- Independent proposal design/task consistency review: **PASS** on 2026-10-15 by
  `/root/review_linux_profile_plan`, before applying the Design/task delta.
  Review covered requirements 3.5/3.6, both mandatory profiles, explicit
  selection/oracle freeze, unchanged limits and lifecycle, task dependencies
  and stop before 5.2. This is proposal review, not implementation acceptance.
- Runtime, profile and task acceptance: **NOT ESTABLISHED** by this document.
