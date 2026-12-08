# Task 4.5 independent review (fresh context, adversarial)

Date: 2026-12-07. Base: `main` at 85e3fd6. Reviewed: uncommitted
`scripts/browser_verification/evidence.py`, new
`tests/browser_verification/test_video_transfer.py` and
`tests/browser_verification/test_video_transfer_runtime.py`, evidence under
`artifacts/browser-verification/task-4.5/`. Contract: task 4.5 text in `tasks.md`
and `video-decode-transfer-amendment.md` (Contract 1-5). Windows 11, Python
3.12.10 (Proactor loop), Playwright 1.64.0, headless Chromium 156.0.8078.4.
No repository file was modified; probes and mutations ran from a scratch
directory against in-memory copies.

## Verdict: ACCEPT-WITH-FINDINGS (Minor and FYI only)

## Mechanical results

| Check | Result |
| --- | --- |
| `pytest tests/browser_verification -q -m "not integration"` | exit 0, 370 passed, 2 skipped |
| `pytest tests/browser_verification/test_video_transfer_runtime.py -m integration` | exit 0, 1 passed, 4.5 s (summary redirected to scratch) |
| `scripts/check.py --fast` | exit 0, 2312 passed, 2 skipped, first run (no flake) |
| `scripts/check_quality.py` | exit 0, no violations/waivers; browser-verification 3,415/3,900; `evidence.py` 294/300 |
| Ruff check and format (3 files) | exit 0 |
| Pyright (3 files) | exit 0, 0 errors |
| Placeholder / `noqa` / `type: ignore` in the 3 repo files | none |
| `git diff HEAD -- evidence.py` | +132/-17, all task 4.5 (helper, `byte_range`, `decode_video` transfer); no 5.1 content |
| Committability: HEAD export + only the 3 files | exit 0, 350 passed, 2 skipped (34/34 in the new unit module) |
| Retained-recording validation, rerun from a scratch copy of the script | exit 0; 3/3 decoded, frame present, `sdk-closed` accepted, sizes and SHA-256 equal the retained inputs file |

## Contract conformance

Verified by running (repo tests, 31 real-socket probe requests, mutations):
loopback-only `AF_INET` ephemeral listener; fresh 32-hex prefix; exactly two
paths (traversal, encoded, double-slash, query, fragment, absolute-URI all
404); wrong, missing, `localhost`, IPv6 and trailing-dot Host 404; 405 with
`Allow` for other methods; 200 with `Accept-Ranges`; 206 for closed, open-ended
and suffix ranges with correct `Content-Range`/`Content-Length`; 416 with
`bytes */size` for unsatisfiable, multi-range, malformed and 6,000-digit
ranges; HEAD without body; early client close and abort leave no handler
exception and no asyncio warning; 64 KiB request limit resets oversized
requests; close with 64 stalled clients (slow-loris, silent, non-reading)
took 0.016 s, all handlers done, all transports closing, listener gone,
port refuses, second close harmless, no task or ResourceWarning left;
evaluate argument is the same-origin URL under 1 KiB at 101 MiB; helper closed
before the context close on success, failed decode and cancellation; context
close runs when the helper verdict is failed; precedence context-close >
decode > server-close with the earlier error on `__context__`; truncated
recording rejected before any helper or context exists.

Verified by reading: signature, checks, registered decode context and close
rule unchanged; helper constructed after `owner.acquire`; bytes are
`memoryview` slices of the one hashed object, no re-read (the only transient
copy is the Proactor transport's per-chunk buffer, at most 1 MiB); `secrets`
CSPRNG; no thread; no launch or context proxy in `scripts/browser_verification`;
`browser.py:412-427` turns every one of the three errors, and a timeout, into
`unfinished`; `test_packet_runtime.py` and the gridcraft harness use the
unchanged signature.

Deviations judged acceptable: suffix ranges answered 206 (RFC 9110, contract
silent); 404 before 405 (reveals nothing about the prefix); `Connection: close`
without keep-alive; implicit `__context__` chaining satisfies "chained" and is
asserted by tests. The claim that `video-server-close-failed` cannot stand
alone in a real run is correct in effect: the helper and context close share
one deadline, a late helper close makes the context close unaccepted
(`test_expired_deadline_still_awaits_handlers_and_closes_context`), and either
error yields `unfinished`.

`start_serving=False` is a real fix: with eager start, a start cancelled at the
fourth loop step leaves one serving listener that `close()` cannot reach
(probe: real code 0 leaked, mutated 1 leaked).

## Mutation results (27 in-memory mutations of `evidence.py`, unit module only)

Killed (23): wrong slice, wrong start, no abort (hang), no listener close,
bind 0.0.0.0, data URL again, no Host check, POST allowed, verdict always
true, helper never closed, early close not tolerated, chunk above 1 MiB, no
drain, fixed prefix, 16-hex prefix, no server-close raise, no Accept-Ranges,
416 without Content-Range, HEAD with body, multi-range as first range, extra
path, no navigation, context closed before helper.

Survived (4): see findings 1-3.

## Findings

1. **Minor - cancelled-start test does not prove its fix.**
   `tests/browser_verification/test_video_transfer.py:256-276` passes with
   `start_serving=False` removed (`evidence.py:317-319`); when the listener
   leaks, `server.server` is `None` and the assertion at lines 271-273 is
   vacuous. The test also postdates the RED log (33 tests there, 34 now).
   Repair: record the `asyncio.Server` objects created during the loop (wrap
   `asyncio.start_server` with `monkeypatch`, or scan `gc.get_objects()`) and
   assert none `is_serving()` after `close()`.
2. **Minor - "always awaits handlers" is proven only through timing.**
   Removing `await asyncio.gather(...)` (`evidence.py:386`) passes all 34
   tests, because `wait_closed()` yields long enough for the cancelled tasks
   to finish. Repair: in
   `test_close_aborts_connections_and_always_awaits_handlers`, use a subclass
   whose `serve` needs several loop turns to finish after cancellation
   (`finally: await asyncio.sleep(0)` repeated, shielded) and keep
   `assert_closed`.
3. **Minor - Contract item 2 (same object, no second copy, no re-read) has no
   test.** `VideoServer(path.read_bytes())` and
   `memoryview(bytes(bytearray(body)))` both pass. Repair: in one `decode_video`
   test, spy `Path.read_bytes` for exactly one call and assert
   `recorded[0].body.obj` is that returned object.
4. **FYI - headroom.** `evidence.py` 294/300, `browser.py` 295/300,
   `contracts.py` 300/300: any further evidence work needs a split or a
   reviewed budget change first. Density is acceptable; `byte_range` and
   `respond` are compact but each has one job and passes McCabe 10. The
   `list[asyncio.Task[None]]()` constructor idiom is unusual but typed.
5. **FYI - duplicate `Host` headers: the last one wins** (probe: wrong then
   right Host is served). Browsers cannot send two; the rebinding protection
   holds.
6. **FYI - a handler error other than the three caught types is kept on its
   task and discarded by `gather(return_exceptions=True)`.** It cannot fail or
   hang a decode; the decode itself then fails in the page if bytes are missing.
7. **FYI - `decode_video` itself puts no deadline on `goto`/`evaluate`** (as
   before the change); `browser.py:416` supplies `asyncio.timeout_at`. A
   stalled client cannot delay `close()`.
8. **FYI - temp usage.** Each unit run writes a 101 MiB file and each
   integration run about 210 MiB under pytest's temp root (pytest keeps three
   runs). Nothing large lands in the repository.
9. **FYI - not established here:** Linux/selector-loop behaviour of the helper
   (the unit module will run there under task 5.1); Chromium behaviour under a
   system PAC proxy (Chromium's implicit loopback bypass is assumed).

## Evidence split

- By running: all rows of the mechanical table, the probe results, the 27
  mutations, the start-leak probe, the retained-recording rerun.
- By reading: unchanged signature/checks/close rule, creation order, memory
  behaviour, `browser.py` outcome mapping, RED log content, retained JSON
  against the inputs file, boundary (only `evidence.py` for 4.5).
- Inferred: Linux loop behaviour, proxy bypass, that the 0.2-0.3 s decodes of
  the 92 MB and 114 MB recordings read only the ranges Chromium asked for.

Summary: the implementation meets the amendment contract and task 4.5's "Done
when" items on Windows; three test-strength gaps remain and none blocks
acceptance.
