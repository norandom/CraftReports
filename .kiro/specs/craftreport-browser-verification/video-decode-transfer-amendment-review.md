# Independent video decode transfer amendment review

Date: 2026-12-07. Mode: independent fresh-context adversarial review, read-only.
Subject: `video-decode-transfer-amendment.md` (unreviewed, unapproved proposal,
173 lines).

## Verdict

**REJECT: six Important findings. Repair them and have the text re-reviewed
before the owner approves it.** There is no Critical finding. The diagnosis
holds: the payload goes through `page.evaluate` as a data URL, the cap is
100 MiB, base64 adds a third, the sizes match, and the threshold is about
78 MB. The general remedy is sound: a same-origin loopback page plus byte
ranges. The proposal is rejected for these reasons:

- It understates what the failure did.
- It calls the server "run-owned" but gives it no ownership or evidence path
  that the approved lifecycle text accepts.
- The thread-based close contract cannot be implemented as written.
- Its file-change rule contradicts its own task text.
- Its done criterion depends on an unstable full journey that it calls
  independent.
- It claims a cross-spec note that does not exist.

## Scope reviewed

I read the proposal against these sources:

- `AGENTS.md` and `.kiro/steering/testing.md`.
- This spec's `requirements.md` (5.3, 7.1, 7.3), `design.md` (296-306,
  455-523, 562-602), `tasks.md` (group 4, 5.1, notes 560-590) and `spec.json`
  (both newest records).
- `deployment-lifetime-chart-bound-amendment-review.md`, for its format.
- Source: `scripts/browser_verification/evidence.py:260-324`,
  `browser.py:128-167,393-430` and `lifecycle.py` (all of it).
- Tests: `tests/browser_verification/test_packet_runtime.py:100-250`,
  `tests/gridcraft/test_browser.py:370-434` and
  `tests/gridcraft/test_export_journey.py` (`close_child`, `CLEANUP_BOUND`, the
  final assertion).
- Retained run `artifacts/gridcraft/task-12/browser-export/44746535-*/`
  (`readiness.json`, `journey.json`, recording sizes), `pytest-run3.log`, the
  `diagnostics/` folder, and the recordings of run `47bcd267-*`.
- The gridcraft spec folder, its `tasks.md` working-tree diff, and
  `.kiro/handover.md`.
- `git status` and `git diff --stat` on the affected files.

I ran `scripts/check_quality.py` once (static, with filtered output). I ran no
test, browser, Docker or WSL command. I created only this file.

## Verified by reading or read-only command

- **The proposal is not applied anywhere.** `design.md:519-523` has no added
  sentence. `tasks.md` has no 4.5, and the 5.1 `_Depends_` is
  `2.5, 4.1, 4.2, 4.3, 4.4` (`:384`). The newest `spec.json` record is
  `deployment_lifetime_chart_bound_amendment`, with 23/16/7 (`:245-247`).
- **The task counts are right.** `tasks.md` has 16 checked tasks (1.1-1.4,
  2.1-2.5, 3.1-3.4, 4.0-4.2) and 7 unchecked (4.3, 4.4, 5.1, 5.2, 6.1, 6.2, 7).
  Adding 4.5 gives 24/16/8, as the proposal states.
- **The Design quote is verbatim** (modulo wrapping) at `design.md:519-523`.
  The inserted sentence fits there.
- **The mechanism is as described.** `evidence.py:287` reads the whole file.
  `:299-313` passes `"data:video/webm;base64," + b64encode(body)` as the
  `page.evaluate` argument. `:298` uses `set_content`, so the page is the
  initial about:blank page.
- **The figures are right.** The recording sizes are exactly 114,221,574,
  92,320,954 and 24,171,177 bytes. Base64 gives about 152.3, 123.1 and 32.2 MB.
  The limit is 104,857,600 × 3/4 = 78,643,200 bytes, so "about 78 MB" is
  correct in decimal MB (75 MiB). Of 168 recordings under
  `artifacts/browser-verification/`, the largest is 25,318,544 bytes, so "well
  below" is supported.
- **The budget figures are right.** `check_quality.py` reports browser
  verification at 3,227 LLOC, `evidence.py` at 200, `contracts.py` at 300, and
  no violations. The proposal's sum, 3,312-3,372, is correct.
- **The cross-spec use is real.** gridcraft `test_export_journey.py`
  `close_child` calls `browser.close` → `finalize_browser` →
  `decode_video` (`browser.py:420`).
- **The mapping and dependency fit.** Requirements 5.3 and 7.3 are the right
  ones. `_Depends: 4.2_` is right, because the decode context's cleanup
  contract comes from 4.2. Adding 4.5 to 5.1's dependencies follows the
  precedent set by 4.3/4.4.
- **The status is stated honestly** (`:3-8`, `:168-173`). The two exceptions
  are I1 (an unretained reproduction) and I6 (a claimed note that does not
  exist).

## Findings

### Important

**I1. The trigger is understated: the oversized message also broke cleanup.**

The proposal says the run "passed every journey step and failed only at the
final video check" (`:12-17`). The retained
`44746535-*/readiness.json` shows more than that:

- **Verifier and live browsers.** For both oversized recordings, the
  `decode-context` close is `failed` with `unexpected_disconnect: true`
  (`:287-302`, `:519-534`). The `browser` and `driver` findings of those two
  browsers also carry `unexpected_disconnect: true` (`:316-360`, `:548-592`).
- **Reopen browser (24 MB).** It is clean (`:403-476`).
- **Timing.** The verifier decode ran for about 111 s before it failed: the
  context close finished at 1914416.578 and the decode-context close started at
  1914527.593. `journey.json:90` records `close_seconds` 121.406.

The quoted DevTools error ("Too large read data is pending … not enough
capacity") is not retained anywhere. A grep of the repository finds it only in
this proposal, and `diagnostics/` holds only unrelated type-cell probes.

Repair:

1. State the cleanup consequence (a broken browser connection, failed
   decode-context close, unexpected disconnect).
2. Cite `readiness.json` as the retained corroboration.
3. Retain the reproduction output, or label the quote as unretained.
4. Add to the 4.5 validation: for each large recording, an accepted
   `sdk-closed` decode-context finding, with `unexpected_disconnect` false on
   its browser and driver.

**I2. The server is called "run-owned", but neither its ownership nor its
failure is retained.**

`:48` and the Design sentence (`:98`) call the server run-owned. `:49` and
`:78-83` keep it unregistered and make a close failure raise
`video-server-close-failed`. The approved text says otherwise:

- Requirement 7.1 says to "retain and settle its resource acquisitions".
- Requirement 7.3 says to retain a failure that "observes … surviving owned
  resource".
- `design.md:478-492` sets out the lifecycle contract.

`finalize_browser` swallows every exception from `decode_video` (`except
(Exception, asyncio.CancelledError): pass`, `browser.py:425-426`). So the new
code is retained nowhere. Only `final_video_state: unfinished` remains, and a
listener or handler thread that survives goes unrecorded. The proposal's "which
the existing callers already treat as a failed video check (`browser.py:416-423`)"
is true only of the verdict, not of retaining the failure.

Contract 4 also leaves two things unsaid:

- That the registered decode-context close (`evidence.py:321-324`) still runs
  when the server close raises. `design.md:488-489` requires "Attempt remaining
  independent cleanup after a failure".
- Which of the three codes wins: the primary failure, the server failure or the
  context failure (`design.md:519`).

Minimal compliant repair, with no `contracts.py` or `browser.py` change:

1. Define the server as a call-scoped helper of the owned decode context. It is
   not a lifecycle resource and cannot outlive the call.
2. Make that true by construction: run it on the running event loop
   (`asyncio.start_server`; Python is `>=3.12,<3.13` per `pyproject.toml:9`).
   Track connections, abort them, then cancel and await their handler tasks
   before returning.
3. Close it in a nested `finally` that always runs before the decode-context
   close, so the context close cannot be skipped.
4. State the precedence of the codes, and put this classification in the
   Design sentence.

If a thread design is kept instead, a surviving thread must be recorded. That
needs either a Diagnostic from `browser.py` or a new resource kind in the full
`contracts.py`. Either one needs a scope change.

**I3. The thread close contract cannot be implemented as written.**

`:78-80` require the server to be "closed and its thread joined within the
remaining deadline":

- **Blocking calls.** `HTTPServer.shutdown()` has no timeout, and
  `Thread.join(timeout)` blocks. Run on the loop, they stall Playwright's own
  I/O. Run off the loop, they cannot be cancelled.
- **Handler threads.** `ThreadingHTTPServer` handler threads are daemon threads
  that `server_close` does not join, so a connection still streaming survives
  "server closed and thread joined".
- **Expired deadline.** `decode_video` runs inside `asyncio.timeout_at(deadline)`
  (`browser.py:416`). On expiry the `finally` starts with no time left, so the
  contract forces `video-server-close-failed` even for a close that would take
  milliseconds. The existing context close behaves the same way, but here the
  thread may keep running.

Repair: adopt the I2 in-loop design and drop "thread joined". Otherwise
specify all three: no blocking call on the loop, every connection handler
closed, and the outcome at an expired deadline.

**I4. The file-change rule contradicts the task text, and the design can
remove it.**

- Contract 5 (`:84-86`) asserts "the file is not modified while served", which
  cannot be enforced, and detects only a size change.
- The task (`:120`) requires "a file that changes between hashing and serving
  fails", which is any change. A same-size modification cannot be detected
  without re-hashing the served bytes.
- Contract 6 keeps `path.read_bytes()` (`evidence.py:287`), so the bytes are
  already in memory. Serving slices of that same `body` makes the served bytes
  the hashed bytes by construction. That also avoids Windows file-handle
  questions.

Repair: serve the in-memory, hashed bytes. Then delete the detection clause of
contract 5, the "reading the file from disk in bounded chunks" wording of
contract 2, and the matching done criterion. If disk serving is kept instead,
define detection as re-hashing the served bytes and test a same-size change.

**I5. The done criterion depends on an unstable full journey that the text
calls independent.**

The "existing real small-video decode in test_packet_runtime.py" runs only at
the end of `test_current_headless_final_packet`
(`test_packet_runtime.py:106-125,128-143,247`). That test is a full owned-WSL
journey, and `tasks.md:574-578` records it failing intermittently at readiness
or chart observation. Tasks 4.3 and 4.4 exist to fix exactly that. The
proposal says 4.5 "is independent of tasks 4.3 and 4.4 and may be done before"
them (`:55-56`), so 4.5 could be blocked by unrelated failures. The file also
carries uncommitted 5.1 edits (`git diff --stat`: +18/−1), which conflicts with
"Commit as its own change".

Repair: add a self-contained real headless test to the new module. It records a
short video with the pinned Chromium, with no deployment, then decodes it
through the new route and repeats the truncated-file rejection. Make that test
the gate. Either drop the packet test from 4.5's done criterion, or make 4.5
depend on 4.4.

**I6. The claimed cross-spec note does not exist.**

`:147-148` say "That spec's own notes record the dependency". The gridcraft
spec folder never mentions the decoder, this amendment or task 4.5, in the
committed text or in the working-tree `tasks.md` diff (+31 lines).
`.kiro/handover.md` does not mention it either.

Repair: remove the claim, or say that the note still has to be written under
the gridcraft spec's own process.

### Minor

- **M1. Citations and wording.**
  - `decode_video` is `evidence.py:283-324`, not `283-319`.
  - The callers' handling of the failure is `browser.py:425-427`, not
    `416-423`.
  - "The files are outside the repository" (`:126`) is wrong. They are inside
    the working tree, under the git-ignored `artifacts/` (`.gitignore:12`).
- **M2. Validation identity and repeatability.**
  - Require the record to give, for each input: its path, size and SHA-256,
    plus the resulting VideoEvidence and the cleanup findings (see I1).
  - The inputs are ignored files that may be deleted. A single manual pass is
    not reusable regression coverage (`testing.md:59`), and the only repeatable
    guard for the size limit is the structural <1 KiB test.
  - Consider a reproducible above-threshold input, for example a self-recorded
    WebM padded with an EBML Void element inside a correctly sized Segment, so
    that `complete_webm` still accepts it. This is inferred and needs proof.
- **M3. HTTP details to make exact.**
  - Answer 416 for an unsatisfiable range.
  - A 206 needs `Content-Range`, `Accept-Ranges: bytes`, `Content-Length` and
    `Content-Type: video/webm`, and must handle open-ended `bytes=N-`.
  - Treat client aborts (`ConnectionAbortedError`/`ConnectionResetError` on
    Windows) as normal.
  - State the exact Host value accepted.
  - Contract 3 says the message carries "only the video path". The message also
    carries the function source; align it with the task's "argument".
- **M4. Stop and order rule, and the `spec.json` record.**
  - The approved record says `order: "4.3 before 4.4"` and `stop_after: "4.4"`
    (`spec.json:233-235`). This proposal says "stop after 4.5" and allows any
    order. State the combined rule.
  - State the `spec.json` record that approval adds: `authorized_tasks
    ["4.5"]`, 24/16/8, `stop_after`, the budget note and the hash-snapshot
    convention.
- **M5. The LLOC estimate looks low.** The proposal needs GET/HEAD, single-range
  parsing, 404/405/416, Host and prefix checks, start and close, and its tests.
  25-40 LLOC is likely low. McCabe 10 will force range parsing into its own
  function. The arithmetic itself is correct, and the stop rule covers an
  overrun.

### FYI

- **Run `47bcd267`.** Its live and verifier recordings (121,036,896 and
  89,653,248 bytes) also exceed the threshold. That fits the hypothesis but
  does not establish the cause of that hang.
- **Canvas taint.** The claim is correct (inferred from web platform rules).
  An http video without CORS on an about:blank page taints the canvas, so
  `getImageData` throws. A page on the server's own origin avoids that.
- **Proxy.** `browser.py:141-145` passes no proxy. Chromium bypasses loopback
  implicitly, and Playwright removes that bypass only when a proxy is passed
  (inferred). If a launch proxy is ever added, the loopback decode would break.
- **Firewall.** A listener bound only to 127.0.0.1 does not trigger a Windows
  Firewall prompt (inferred). The gridcraft harness `0.0.0.0` listener
  (`tests/gridcraft/test_browser.py:388-390`) is unrelated to this change.
- **Recording finalization.** The recording is finalized at context close,
  before decoding (`browser.py:408-421`). Python reads do not lock it, and
  serving from memory (I4) avoids open handles entirely.

## Verified by reading versus inferred

- **Verified by reading or command:** every figure, file:line, count, quote,
  run finding and timestamp cited above; the gridcraft spec's lack of a note;
  the LLOC values.
- **Inferred, not executed:** Chromium's media range behaviour; canvas
  tainting; proxy and firewall behaviour; `ThreadingHTTPServer` thread
  semantics; whether the `asyncio` server design or the Void-padding fixture
  works; that the 111 s hang and the disconnect were caused by the oversized
  message (the quoted error is unretained).

## What this review does not establish

- That loopback serving decodes the retained recordings in the pinned Chromium.
- The cause of the 111 s duration or of the `47bcd267` hang.
- That any repair fits the budget.

There is no owner approval, implementation or acceptance.

# Re-review after repair pass 1

Date: 2026-12-07. Mode: independent adversarial re-review, read-only, same
constraints as the first pass. Subject: the rewritten
`video-decode-transfer-amendment.md` (221 lines).

## Verdict

**PASS-WITH-FINDINGS.** All six Important findings are repaired. Seven Minor
findings remain, R1-R7 below, plus FYI notes. They should be fixed in the text
before the owner approves it. None of them needs another review pass unless the
fix changes the contract.

## Disposition of first-pass findings

- **I1 – repaired.** `:13-24` state the video and cleanup consequences and cite
  `readiness.json` and `journey.json`. `:45-47` label the capacity message
  unretained. `:34-43` cite the retained reproduction.
- **I2 – repaired.** `:103-115` and the Design sentence (`:127-133`) classify
  the server as a call-scoped helper that is not a separately owned resource.
  It is closed in a nested `finally` before the registered decode-context
  close, and that close always runs (`:108-109`). The precedence is stated.
- **I3 – repaired.** `:86-87` use `asyncio.start_server` on the running loop
  with no thread, and `:106-107` describe the closure. One edge case remains
  (R2).
- **I4 – repaired.** `:83-85` serve the already-hashed bytes from memory, and
  the file-change rule is gone.
- **I5 – repaired.** `:156-162` add a self-contained, real, integration-marked
  test with a stop-and-return fallback. `test_packet_runtime.py` is no longer
  relied on (`:179-182`).
- **I6 – repaired.** The gridcraft `tasks.md` working-tree note records the
  dependency on task 4.5 (`:365-368`).
- **M1-M5 – addressed.**
  - Citations `evidence.py:283-324` and `browser.py:425-427` are now correct.
  - The validation record contents are listed (`:164-167`).
  - The HTTP details are specified (`:90-98`).
  - The order and stop rule are stated (`:67-71`).
  - The estimate is now 40-70 LLOC with revised arithmetic.

## Verified by reading in this pass

- **The reproduction JSON matches the amendment's table.** It covers the three
  inputs, with sizes equal to the table and Chromium 156.0.8078.4.
  - 24 MB recording: `decoded`, frame present, 2.8 s.
  - 92 MB and 114 MB recordings: final `ValueError video-context-close-failed`,
    with a trace whose cause is `TargetClosedError` from `Page.evaluate`, after
    29.7 s and 50.3 s.
- **The cross-spec note exists** in the working tree only, uncommitted (the
  gridcraft `tasks.md` diff is +62 lines). It marks the amendment "proposed,
  not yet approved".
- **"None of them can be accepted" holds.** At `browser.py:425-427`, any
  exception from `decode_video` leaves `video_state` at `unfinished`.
- **The Design quote** still matches `design.md:519-523` verbatim. The inserted
  sentence is consistent with contract 5.
- **The proposal is not applied.** No "4.5 Decode" or "call-scoped" text exists
  in `requirements.md`, `design.md`, `tasks.md` or `spec.json`.
- **Counts and arithmetic are right.** 24/16/8 is still correct.
  3,227+60+40 = 3,327 and 3,227+105+70 = 3,402.
- **The proxy facts are as stated.** `browser.py:141-145` configures no launch
  proxy, and `decode_video` creates its context with `browser.new_context()` and
  no proxy.

## Remaining findings

### Minor

- **R1. The precedence is incomplete when two failures occur together.**
  `:110-113` say "a decode failure keeps its existing error" and, separately,
  that a failed context close raises `video-context-close-failed` "as today".
  - Today the context-close error replaces a decode error. The retained
    reproduction shows exactly this: `TargetClosedError` →
    `video-context-close-failed`.
  - The text does not say which error wins when both occur.

  Repair: state the full order. `video-context-close-failed` wins over
  everything, then the decode error, then `video-server-close-failed` (which is
  raised only after a successful decode). The earlier error stays chained as
  the cause.
- **R2. "It cannot outlive the call" is not guaranteed at an expired
  deadline.**
  - Contract 5 awaits handlers "within the call's remaining deadline"
    (`:106-107`).
  - `decode_video` runs inside `asyncio.timeout_at(deadline)`
    (`browser.py:416`). On expiry the `finally` starts with no time left, so
    the wait can return while the cancelled handler tasks are still pending, and
    they outlive the call. The Design sentence (`:130`) says they cannot.

  Repair: after `server.close()`, call `abort()` on each transport and cancel
  each handler, then always await the cancelled handlers. Cancellation
  completes within a loop iteration. The deadline should bound only whether the
  close is reported as failed. Alternatively, weaken the Design wording.
- **R3. The Void-padding position is unspecified.**
  - EBML Void (ID `0xEC`, a global element) is allowed among Segment children
    and is skipped by Matroska demuxers.
  - SeekHead and Cues positions are relative to the start of the Segment data.
    A Void inserted before existing children shifts every element they point to
    and makes the file inconsistent. That risks a spurious stop-and-return or a
    decode that passes without seeking.
  - `complete_webm` (`evidence.py:271-280`) accepts the padded file only if the
    Segment size is rewritten in the same vint width.

  Repair: append the Void as the last Segment child. Keep the existing size
  field width, and use a 4-byte Void size vint for 100 MiB (limit about 268 MB).
  Assert that `complete_webm` accepts the padded file before decoding it.
- **R4. The proxy sentence overclaims.** "Proxy settings do not apply to it"
  (`:117-118`) is not a property of the helper. A browser-level launch proxy
  would apply to the decode context.

  Repair: "the pinned launch and the decode context configure no proxy, and
  Chromium sends loopback requests directly; adding a launch proxy requires a
  loopback bypass."
- **R5. Two evidence attributions are loose.**
  - The 111 s figure (`:20-21`) comes from `readiness.json` timestamps
    (`:259`, `:299`). `journey.json:90` records 121.406 s for the whole close.
  - The reproduction script is not retained. The trace names
    `…\scratchpad\decode_repro.py`, a session scratchpad outside the evidence
    folder.
  - The reproduction JSON has no input SHA-256 and no decode deadline (120 s
    per the trace).

  Repair: cite both figures correctly. Copy the script next to the JSON, or
  state that it is not retained.
- **R6. The home of the validation record is ambiguous.** `:163-167` place the
  real test's evidence under `task-4.5/` but do not say where the recorded
  decode of the three retained recordings goes.

  Repair: put it under `artifacts/browser-verification/task-4.5/` too.
- **R7. The "one buffer" rule is implicit.** Contract 2 says "from memory" but
  does not forbid a second full copy. With about 120 MB inputs, a copy doubles
  the peak.

  Repair: add "served as slices (`memoryview`) of the hashed object, no second
  full copy". The 1 MiB chunks with `drain` keep the transport buffer bounded.

### FYI

- **Windows Proactor loop.** `asyncio.start_server`, `transport.abort()` and
  `drain` are supported on the Proactor loop, which Playwright's async API also
  needs for its driver subprocess, so one loop serves both. Expect
  `ConnectionResetError` or `ConnectionAbortedError` on `drain` after
  Chromium cancels a range request. Contract 3 already treats that as normal.
- **Lifecycle classification.** It is now consistent with the approved text.
  - Requirement 7.1 and `design.md:478-481` concern Playwright, subprocess and
    container acquisitions. An in-process, call-scoped listener with no thread,
    whose failure makes the required video `unfinished`, falls under 7.3's
    "fails to finalize required evidence".
  - The helper's specific error code is not retained by `browser.py`. This is
    the same as existing decode errors, and is acceptable with R2 repaired.
- **The padded file proves size independence, not decoding of 100 MiB of
  media.** Chromium need not fetch the Void bytes. The size limit itself is
  covered by the <1 KiB argument test and by the validation on the retained
  92 MB and 114 MB recordings. Stop-and-return is an adequate fallback.
- **Status lines are honest.** `:3-9` and `:214-221` claim no re-review,
  approval or run beyond the retained reproduction.

## Verified by reading versus inferred

- **Verified by reading or command:** every amendment line cited; the
  reproduction JSON contents; the gridcraft note and its working-tree state;
  `browser.py:416-427`, `:141-145`; `evidence.py:271-324`; the Design quote;
  that the proposal is not applied; the counts and arithmetic.
- **Inferred, not executed:**
  - Proactor support for the helper's operations.
  - Chromium and FFmpeg skipping Void and the effect of SeekHead/Cues offsets.
  - Cancellation completing within one loop iteration.
  - Chromium's implicit loopback proxy bypass.
  - That the padded file decodes.

## What this re-review does not establish

- That the helper decodes the retained or padded recordings.
- That task 4.5 fits the LLOC budget.
- The cause of run `47bcd267`'s hang.

There is no owner approval, implementation or acceptance.
