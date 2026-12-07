# Decode long review videos without the browser control channel

Status: **owner-directed draft on 2026-12-07; first independent review REJECT
(six Important findings), re-review PASS-WITH-FINDINGS (Minor and FYI only;
`video-decode-transfer-amendment-review.md`); the minor repairs were applied
afterwards and not re-reviewed; owner approved this text on 2026-12-07**. Its Design and task deltas were applied to `design.md` and `tasks.md` on
2026-12-07 and it is recorded as `video_decode_transfer_amendment` in
`spec.json`. Approval authorizes task 4.5 as specified and stops after it. No
source or test was changed by the approval or its application.

## Trigger and evidence

On 2026-12-07 the first real released-browser export journey of
`craftreport-gridcraft-web-reports` (run `44746535…`, retained in the
git-ignored `artifacts/gridcraft/task-12/browser-export/`) completed every
journey step. It then failed its video and cleanup checks:

- For the two large recordings, the decode context's close finding is `failed`
  with `unexpected_disconnect: true`, and the browser and driver findings are
  also flagged `unexpected_disconnect` (run `readiness.json`). By the
  `readiness.json` timestamps the verifier decode ran about 111 s before
  failing; `journey.json` records 121.406 s for the surrounding step.
- Both affected browser contexts therefore end with `unfinished` video, so the
  run cannot be accepted (`browser.py:425-427` turns any decode failure into
  that state).

The decoder is this spec's `decode_video`
(`scripts/browser_verification/evidence.py:283-324`). It reads the whole
recording and passes it to the decode page as one `data:video/webm;base64,…`
argument of `page.evaluate` (`evidence.py:287`, `:299-313`). That argument
travels as one message over the Playwright–Chromium control channel, whose
messages are capped at 104,857,600 bytes; base64 adds one third, so any
recording above about 78.6 MB cannot pass this route.

Reproduction, retained in
`artifacts/gridcraft/task-12/browser-export/diagnostics/`
(`video-decode-repro-2026-12-07.json`, the script as
`video-decode-repro-2026-12-07.py.txt`, and the inputs' sizes and SHA-256 in
`video-decode-repro-2026-12-07-inputs.txt`): the unchanged `decode_video`,
headless Chromium 156.0.8078.4, a 120 s deadline per decode, the three
recordings of run `44746535…`:

| Recording | Bytes | Base64 size | Result |
| --- | --- | --- | --- |
| reopen context | 24,171,177 | about 32 MB | decoded, frame present, 2.8 s |
| verifier context | 92,320,954 | about 123 MB | `page.evaluate` fails with `TargetClosedError`; context close then fails (`video-context-close-failed`) |
| live context | 114,221,574 | about 152 MB | same |

The implementer's report of the channel's capacity message
(`Too large read data is pending: capacity=104857600`) was not retained; the
reproduction above shows the closed connection, not that message. Recordings
of this spec's own journeys have stayed below the threshold (largest retained
25.3 MB), which is why the limit was not met before. The recordings of gridcraft
run `47bcd267…` (121.0 MB and 89.7 MB) are also above it; whether that run's
cleanup hang had the same cause is not established.

Requirement 5.3 and the Design rule that required videos are "decodable by the
same pinned browser's video element in a separate unrecorded verification
context" are correct and stay unchanged. Only the way the bytes reach that
video element changes.

## Authorized scope and stop

Authorize only a change inside `decode_video` (task 4.5): the recording reaches
the decode page from a call-scoped loopback HTTP helper on the event loop,
instead of a control-channel message. Do not add a new resource kind, a new
evidence field, a new dependency, an external decoding tool, a change to
recording settings, or any line to `contracts.py` (300/300) or `browser.py`. Do
not change what counts as a decodable video or which videos are required.

**Stop after task 4.5.** Task 4.5 is independent of tasks 4.3 and 4.4: it may
be done before, between or after them. The approved order "4.3 before 4.4" and
the approved stop after 4.4 of `deployment-lifetime-chart-bound-amendment.md`
are unchanged; approval of this amendment adds its own `spec.json` record with
authorized task 4.5 and a stop after it.

## Proposed requirement delta

None. Requirement identifiers and wording are unchanged.

## Contract

1. `decode_video` keeps its signature, its checks (`complete_webm`, SHA-256,
   duration, width, height, decoded frame), its registered decode context, its
   close rule and its existing failure precedence: a failed close of the decode
   context still raises `video-context-close-failed`.
2. **Bytes served.** The helper serves the bytes `decode_video` has already read
   and hashed (`evidence.py:287`), as `memoryview` slices of that one object,
   with no second full copy. It never re-reads the file, so what is decoded is
   exactly what is hashed.
3. **Helper.** Inside the call, an `asyncio.start_server` listener on
   `127.0.0.1`, ephemeral port, on the running event loop (no thread). Under a
   fresh prefix of 32 random hex characters it serves exactly two paths: a
   minimal decode page (`text/html`) and the recording (`video/webm`).
   - Methods `GET` and `HEAD` only; others answer 405. Any other path answers
     404. The `Host` header must be `127.0.0.1:<port>`; otherwise 404.
   - The recording supports single byte ranges including open-ended ones
     (`bytes=N-`): 206 with `Content-Range: bytes N-M/<size>`,
     `Content-Length` and `Accept-Ranges: bytes`; a full request answers 200
     with `Accept-Ranges: bytes`; an unsatisfiable or multi-range request
     answers 416 with `Content-Range: bytes */<size>`.
   - Data is written in chunks of at most 1 MiB with `drain`. A client that
     closes a connection early is normal and not a failure.
4. **Same origin.** The decode context navigates to the helper's page, so page
   and video share one origin and the canvas used for the decoded-frame check
   is not tainted. The `page.evaluate` call that starts the check carries only
   the recording's URL on that origin (under 1 KiB).
5. **Lifetime and closure.** The helper is a call-scoped helper, not a
   separately owned resource: it is created after the decode context is
   registered and is closed in a nested `finally` before the decode context's
   close begins. Closing stops the listener, aborts every open connection,
   cancels every connection handler and then always awaits all of them, also
   when the deadline has already passed; the deadline decides only whether the
   close is reported as failed, never whether handlers are left pending. The
   decode context's registered close always runs afterwards, also when closing
   the helper failed.
   - Precedence when several failures occur, highest first, each later error
     chained to the earlier one: a failed decode-context close raises
     `video-context-close-failed` (as today); otherwise a decode failure keeps
     its existing error; otherwise, after a successful decode, a helper close
     that exceeded the deadline raises `video-server-close-failed`. Because
     callers turn any of these into `unfinished` video (`browser.py:425-427`),
     none of them can be accepted.
   - The helper never binds a non-loopback address and is not reused across
     calls. The pinned browser launch and the decode context configure no
     proxy, so Chromium sends the loopback requests directly; adding a launch
     proxy later would require an explicit loopback bypass.

## Design delta (exact wording, applied only after approval)

The paragraph "Retain primary failure and cleanup failure separately. Verify
required videos are nonempty, hashable and decodable by the same pinned
browser's video element in a separate unrecorded verification context; record
metadata duration and an actual decoded frame. That context is owned and closed
under the same contract. Missing/undecodable video blocks verified acceptance."
gains one sentence after "…under the same contract.": `The recording bytes that
were hashed reach that video element from a call-scoped loopback HTTP helper on
the event loop that serves only the decode page and those bytes, with byte-range
support; it is not a separately owned resource, it cannot outlive the call, and
it is closed, with its connections aborted and its handlers cancelled and
always awaited, before the registered decode context is closed. Video bytes are never sent as a message over the
browser control channel.`

Component boundaries and all other contracts stay as approved.

## Task delta (exact text, applied only after approval)

Add to group 4, after 4.4:

```
- [ ] 4.5 Decode long review videos without the browser control channel
  - Apply video-decode-transfer-amendment.md. Inside decode_video, serve the
    already-hashed bytes and a decode page from a call-scoped loopback asyncio
    helper with byte-range support, navigate the decode context to it, and
    close the helper (connections aborted and awaited) before the registered
    decode context closes; keep every existing check, the close rule and the
    failure precedence.
  - Done when unit tests prove: the page.evaluate argument stays under 1 KiB
    whatever the recording size; the helper binds only 127.0.0.1, serves only
    its two paths, answers 200, 206 (including open-ended ranges), 404, 405 and
    416 as specified and treats an early client close as normal; it is closed
    with no open connection on success, on a failed decode and on
    cancellation, and the decode context close still runs when the helper close
    fails; the existing truncated-video rejection is unchanged.
  - Done also when a self-contained real headless test passes: it records a
    short video in its own context, builds from it a larger valid WebM above
    100 MiB by appending an EBML Void element as the last element of the
    Segment and rewriting the Segment size in a field of the same width,
    asserts that complete_webm accepts the padded file, and decodes both with a
    decoded frame, an accepted sdk-closed decode-context finding and no
    unexpected disconnect. If the pinned Chromium does not decode the padded
    file, stop and return to the owner with the evidence.
  - Validation: failing tests first; the real test with its evidence under
    artifacts/browser-verification/task-4.5/; a recorded decode of the three
    retained gridcraft run 44746535 recordings, also under
    artifacts/browser-verification/task-4.5/, giving for each the path, size,
    SHA-256, decoded frame and the decode-context cleanup finding (the files
    are git-ignored run evidence, not fixtures); canonical fast checks.
  - Commit as its own change, separate from uncommitted task 5.1 edits.
  - _Boundary: Evidence video verification_
  - _Depends: 4.2_
  - _Requirements: 5.3, 7.3_
```

Task 5.1: add `4.5` to its `_Depends_`. Accepted tasks keep their records.

Counts after approval: **24 executable tasks, 16 accepted, 8 pending**
(currently 23/16/7).

Files: `scripts/browser_verification/evidence.py`; one new focused unit test
module and one new integration-marked real test module under
`tests/browser_verification/`. No change to `browser.py`, `contracts.py`,
`test_packet_runtime.py` or the gridcraft package.

## Cross-spec effect

`craftreport-gridcraft-web-reports` task 12 requires finalized, decoded video
for its real export journey and reaches this spec's decoder through its harness.
Its journey cannot pass the video and cleanup checks before task 4.5 is
accepted. This dependency is recorded in that spec's implementation notes on
2026-12-07 (owner-directed record, no change to its requirements, design or
task text).

## Budgets and delivery limits

`evidence.py` is at 200/300 LLOC. Estimate, not an allocation: 40–70 LLOC,
possibly in a small helper inside `evidence.py`. Arithmetic with the other
approved but unimplemented work: 3,227 (with uncommitted task 5.1 work) +
60–105 (tasks 4.3, 4.4) + 40–70 = 3,327–3,402 of 3,400, before the remaining
task 5.1 work. **An overrun of the 3,400 aggregate before the spec completes is
likely, possibly already with these three tasks.** The aggregate, the local
**50 function / 300 module / McCabe 10** limits and every other limit remain
unchanged. No waiver, relocation, numeric budget increase or weakened assertion
is authorized. If task 4.5 cannot fit, stop and obtain a separately reviewed
budget correction first.

## Not established

- That byte-range serving from a loopback origin decodes these recordings in
  the pinned Chromium, and that a Void-padded WebM decodes there; the task's
  real test and validation prove or refute it. The padded file proves that the
  route does not depend on file size; decoding about 100 MB of real media rests
  on the validation with the retained 92 MB and 114 MB recordings.
- The exact channel message behind the closed connection.
- Whether the cleanup hang of gridcraft run `47bcd267…` had the same cause.

## Review record

- Owner direction: fix the decoder in browser verification through an
  amendment, 2026-12-07. Owner approval of this text: **GIVEN on 2026-12-07**.
- Independent proposal review, first pass: **REJECT**, six Important findings
  (`video-decode-transfer-amendment-review.md`). Re-review after repair pass 1:
  **PASS-WITH-FINDINGS**, Minor and FYI only. The seven Minor repairs (failure
  precedence, always awaiting cancelled handlers, Void appended last with
  same-width size, proxy wording, evidence attribution and retained script and
  input hashes, validation location, one buffer) were applied afterwards and
  not re-reviewed.
- Implementation, tests and acceptance: **NOT ESTABLISHED** by this document.
