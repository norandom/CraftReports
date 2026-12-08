# Independent review: S1, item 12.1, type_cell fix, first export-journey slice

Reviewer: fresh-context adversarial reviewer (kiro-review), 2026-12-07. Read-only; the only
file written is this one. No integration test, real browser, Docker or WSL command was run.
Tree: `main` at 51f297f plus the uncommitted working tree. The 31 dirty-file hashes recorded
by journey run 3 (`44746535…/journey.json`) equal the current files, so run 3 evidence was
produced from the source reviewed here.

## Verdict

**ACCEPT-WITH-FINDINGS** for the reviewed work (S1 repair, item 12.1 configuration and
evidence, the `type_cell` driver fix, the journey slice as feasibility work). The journey
slice accepts nothing: its only run on the final source (run 3) **failed** (exit 1). Task 12
remains unaccepted and export remains `untested`.

## Mechanical results

| Command | Result |
|---|---|
| `uv.exe run --frozen python -m pytest tests/gridcraft -q -m "not integration"` | 227 passed, 5 deselected; exit 0 |
| `uv.exe run --frozen python scripts/check.py --fast` | exit 0: Ruff lint pass; format 304 files; Pyright strict 0/0/0; budgets `violations: []`; breadth `errors: []`; import boundaries `errors: []`; focused 2258 passed, 2 skipped |
| `uv.exe run --frozen python scripts/check_quality.py` | exit 0; `violations: []`; gridcraft 2,400 / 2,600 |
| `ruff check` / `ruff format --check` (gridcraft package and tests) | exit 0 / exit 0 |
| Mutation (outside repo): pre-fix `type_cell` against `DeferredSelectAllPage` | old: `{'C8': 'plain', 'B8': '30.00'}` FAIL; new: PASS |

Module LLOC: operations 290/300, artifacts 296, app_values 293, values 280, providers 242,
browser 241, facts 224, codecs 194, workbook 136, interactions 74. Aggregate headroom is 200.
No function-size or McCabe violations. No placeholder markers in the changed test files.

## Item checks

**S1** (`operations.py:455-459`). A non-passed finding after bootstrap now returns a FAILED
`bootstrap` stage, a `conflict/cells` issue, no pointer and no fact. `observe` always yields
findings (`browser.py:316-320`), so there is no empty-findings bypass. The regression test
(`test_app_export.py:987-1038`) is real: before the fix the path went straight to
`_record_success` (complete pointer, APPLIED), which fails the test's `AppIssue` and pointer
assertions. Run 3 also shows the check passing a correct document on the real app
(`bootstrap passed verified`). For the reported effect, see finding M2.

**Item 12.1.** `RELEASE_TAG = "v0.7.0"` is gridcraft-local (`test_browser.py:39-43`) and
passed by all three tests. Nothing imports `tests/browser_verification/release_pin.py`. The
slice made no change under `scripts/browser_verification` or `tests/browser_verification`:
those files carry a 13:10 restore timestamp and their hashes are unchanged from run 1 to now.
All three `release-pin.json` files record:
- configured tag `v0.7.0`, source `…/releases/tags/v0.7.0`
- asset 640817944 `gridcraft-web-0.7.0.zip`, 7,113,559 B
- archive digest and file digest `ad10af2b…8a27`
- upstream latest `v0.20.0`

Recomputed `CleanupFinding.accepted` is True for all 29/33/33 findings, and `decoded_frame`
is True. The historical folders `task-2`, `task-3`, `task-4/profile-browser` and `c1fe5561`
have no file newer than 2026-12-06. Measured against the Done text of tasks.md 12.1 the item
is met, but the pass is inferred (M6). Task 2.5 is `[x]`.

**Driver fix** (`interactions.py:92-93`). The change is minimal: `press` becomes `key`, which
waits one frame after Ctrl+A in the formula bar. This is the accepted task-4 route
(`test_feasibility.py:201-203`). Probe `39e4c5b7` supports it: with the wait, w1–w4 landed
(w2's merged-cell tabs and w4's `31.00` are display encodings, not misses). w5, the production
sequence without the wait, did not land in the same run. Fake-page suites for tasks 7–11 stay
green; the only effect on them is one more `evaluate`.

**Journey slice.** It drives public operations over REST (`/v1/invoke`, `/v1/operations/…`)
against `rest_router` over an `Execution` that uses the kernel's admission, guards, journal,
results, dispatcher, inspection and `compose_app_providers`. Facts come from the real
operations; nothing is seeded. Discovery asserts `untested` (`test_export_journey.py:552`).
The third-context reopen runs in a new browser, context and page (`6b14100b…`, distinct from
live `62b4d2e0…` and verifier `95a0c8bd…`). It reopens the published destination bytes
against the final plan. The timing wrappers are pass-through: they return the same result and
re-raise. The bounds match the measurements:
- run 2: open 89.8 s, export 780.7 s
- run 3: open 92.4 s, export 804.8 s, probe 1,282 s

The run-3 traceback is at `:428`, which runs only after `journey_steps` returned normally. So
every journey assertion passed:
- seven stages `prepared…publish`
- the retry returned an identical receipt: the same operation and revision 3
- destination = publication = `stage-…xlsx` = `54e6e350…`, with `prov-…` different
- openpyxl check: DRAFT, OUTSIDE-UNCHANGED, `mismatches: {}`
- fresh reopen passed, with no fatal diagnostics in any of the three contexts

The identities in run 3 are consistent across files: git HEAD and dirty hashes,
implementation digest, release, deployment project, origin and assets, the
live/verifier/reopen context and page IDs, marker, `run-1`, prepared digest, operation IDs and
receipts, and the publication fact's target (same context, page, deployment, marker and
archive/JS/WASM digests).

## Findings

All findings are Minor or FYI for this slice. M1 and M3 must be resolved before task 12 can be
accepted.

**M1. The video root cause is not established by the retained evidence, and cleanup fails
too.** `finalize_browser` swallows decode exceptions (`scripts/browser_verification/browser.py:425-426`).
No reproduction note is retained. The run-3 verifier recording is absent (`verifier/…/videos/`
is empty, `video.json` = null), so "verifier 92 MB" and the "100 MiB DevTools pipe cap"
cannot be verified.

What the evidence does show:
- live webm 114,221,574 B: decode-context `failed`
- reopen 24,171,177 B: decoded
- 12.1 profile 39,575,528 B: decoded

A size threshold between about 40 MB and 114 MB is consistent with the pipe-cap explanation,
but it is not proven. Run 3 also has two `unfinished` contexts and two failed decode-contexts
in cleanup. Had the probe assertion not fired first, the harness's cleanup assertion
(`test_browser.py:432`) would also have failed. So "failed only at the final decoded-video
check" is accurate only in the sense that both failures share the same cause.

Repair: retain a standalone decode reproduction on the retained 114 MB file that records the
exception, and keep every context's webm.

Ownership: `decode_video` (`evidence.py:283-313`, base64 data URL passed to `evaluate`) and
`record_video_size` (`browser.py:159-160`) belong to craftreport-browser-verification.
Gridcraft cannot set the video size through `RunConfig`. The live context has to persist
through the whole journey: about 440 reads at about 1.5 s, roughly 16 minutes. Gridcraft can
only shave the verifier lifetime slightly.

Realistic options:
- (a) a browser-verification amendment that delivers the file to the decode page by
  route/HTTP or file URL, keeping `complete_webm` on the full file
- (b) a browser-verification recording-size or bitrate setting
- (c) an owner-approved recorded limitation

Gridcraft must not edit `scripts/browser_verification` on its own authority.

**M2. S1 reports `EffectDisposition.NONE` after the live document was replaced.** See
`operations.py:455-459`; the test pins "no fact retained" at `test_app_export.py:1038`.
`driver.open_report` has already opened the bootstrap document. NONE understates that effect
(Requirement 5.1 separates outcomes; Requirement 5.5 is about retaining an inspectable
effect). The path fails closed: there is no complete pointer, and a re-bootstrap with
`absent` replaces the whole document, so there is no unsafe replay. The same pattern predates
this slice at `:447` and `:454`.

Repair: report PARTIAL and retain a failed observation that does not become the current
pointer, and adjust the test. Alternatively, get an owner note accepting NONE for a
whole-document bootstrap.

**M3. The evidence understates the doubles.** `_build_composed_execution`
(`test_app_export.py:1196-1236`) stubs authorization (allow-all), the capability check,
health and handoffs. It is a test composition, not `src/craftreport/composition/app.py`.
`journey.json` names only the upstream providers and the preparation receipt
(`test_export_journey.py:391-393`) and calls the result the "real composed Execution".

Repair: list every stub in the evidence, and get an owner ruling on whether this composition
satisfies "real composed facade" for task 12. R4 (configured, not invoking, principal) is
related.

**M4. The A3 summary is checked against itself.** The byte check takes the expected A3 from
the bytes (`test_export_journey.py:320-321`), and the fresh reopen inherits that plan. Only the
A3↔K11 self-consistency is verified. Repair: take the expected summary from the retained
final quality evaluation (the `validation_summary` used at `artifacts.py:567`).

**M5. Published-equals-staged is not pinned to the save candidate.** The check
`publication.bytes_digest in staged.values()` (`:614`) does not name the staged file. Run 3
does show `stage-…` = published. Repair: assert against the staged identity from the facts.

**M6. Item 12.1 passes are inferred.** No pytest output was retained for the three 12.1
runs, and `readiness.json` is written before the final assertions. The evidence is
consistent with a pass (all cleanup accepted, video decoded, `failures.json` empty).
Repair: retain the pytest log or junit file per run. The Done text also says the task cites
the accepted task-2.5 resolver evidence; add that citation.

**FYI**
- The output roots of the three historical tests now point permanently at
  `task-12/item-12.1/…` (`test_browser.py:443`, `test_feasibility.py:379`,
  `test_profile_browser.py:255`).
- The name-box Ctrl+A steps (`interactions.py:57-58, 64-65, 84-85`) still have no frame wait,
  unlike the accepted route. Run 3 made 619 reads with 0 errors, so nothing was observed.
- `Bounds(cleanup=240)` is a public setting and weakens no assertion. With the default 30 s
  bound, run 2's context closes timed out (30.0 s, over the deadline). In run 3 the verifier's
  121 s close includes the failed decode, so the 240 s bound rests on a failure path. The
  run-2 "hang" is not in the retained evidence (no log).
- Concurrent edits landed during this review (15:36) in browser-verification
  `requirements/design/tasks/spec.json` and `.kiro/steering/roadmap.md` (task 4.3
  amendment). They are outside this slice; the reviewed code identity is unchanged.
- The tasks.md status note (13:45) still says S1 is "being repaired".

## Verified by running / by reading evidence / inferred

- **By running:** the unit suite, check.py, check_quality, Ruff, Pyright; the `type_cell`
  mutation; recomputed cleanup acceptance; identity and hash comparison with the tree; the
  REST transcripts.
- **By reading evidence:** 12.1 pins; the run-3 stages, receipts, retry, digests, byte check,
  reopen context and failure location; run 1–2 timings; probe w1–w5; video sizes.
- **Inferred:** that the 12.1 tests passed; that S1's test is RED without the fix (by
  reading); the cause of the video failure (pipe cap) and the verifier video size.

## Blockers to task 12 acceptance

1. A passing journey: the decoded video and accepted cleanup for all contexts (M1, which needs
   a browser-verification owner decision or amendment).
2. The remaining scope:
   - MCP parity
   - export while a newer publication arrives (run-2 apply)
   - the validated case
   - the `supported` flip (12.4), followed by a final run on the final source
3. An owner ruling on the stubbed composition (M3) and on R4/R5. S2/S3 notes; M2.
4. Attribution or exclusion of the uncommitted browser-verification task-5.1 edits the journey
   imports, and of `src/craftreport/composition/app.py`, `interfaces/http.py` and
   `docs/openapi.json`.
5. A final review of task 12 as one unit on the final source identity, with RED evidence.
