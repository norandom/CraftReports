"""Call-scoped loopback transfer of the hashed review-video bytes to the decode page."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import logging
import re
import socket
import time
from pathlib import Path
from typing import Any, cast
from unittest.mock import AsyncMock
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import pytest
from playwright.async_api import Browser, BrowserContext, Error

from scripts.browser_verification import evidence, journey
from scripts.browser_verification.lifecycle import SDKResources

MIB = 1 << 20


def webm(size: int) -> bytes:
    """A finite WebM Segment of exactly ``size`` bytes that complete_webm accepts."""
    payload = (bytes(range(256)) * (size // 256 + 1))[: size - 12]
    return bytes.fromhex("18538067") + (len(payload) | 1 << 56).to_bytes(8, "big") + payload


async def request(method: str, url: str, headers: dict[str, str] | None = None) -> httpx.Response:
    async with httpx.AsyncClient(trust_env=False, verify=False) as client:
        return await client.request(method, url, headers=headers)


def raw_request(url: str, method: str = "GET", extra: str = "") -> bytes:
    parts = urlsplit(url)
    return f"{method} {parts.path} HTTP/1.1\r\nHost: {parts.netloc}\r\n{extra}\r\n".encode()


async def connect(url: str, data: bytes) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    reader, writer = await asyncio.open_connection("127.0.0.1", urlsplit(url).port)
    writer.write(data)
    await writer.drain()
    return reader, writer


async def handlers(server: evidence.VideoServer, count: int) -> None:
    async with asyncio.timeout(5):
        while len(server.handlers) < count:
            await asyncio.sleep(0.01)


async def ended(reader: asyncio.StreamReader) -> None:
    """The client observes the end of its connection instead of waiting forever."""
    async with asyncio.timeout(5):
        with contextlib.suppress(ConnectionError):
            while await reader.read(MIB):
                pass


def assert_closed(server: evidence.VideoServer) -> None:
    assert server.server is not None and not server.server.is_serving()
    assert server.server.sockets == ()
    assert all(task.done() for task in server.handlers)
    assert all(writer.transport.is_closing() for writer in server.writers)


def test_helper_binds_only_loopback_under_a_fresh_prefix() -> None:
    async def exercise() -> None:
        first, second = evidence.VideoServer(webm(64)), evidence.VideoServer(webm(64))
        urls = [await first.start(), await second.start()]
        for server, url in zip((first, second), urls, strict=True):
            assert re.fullmatch(r"http://127\.0\.0\.1:\d+/[0-9a-f]{32}/", url)
            assert server.server is not None and server.server.sockets
            for sock in server.server.sockets:
                assert sock.family == socket.AF_INET
                assert sock.getsockname()[0] == "127.0.0.1"
        assert urlsplit(urls[0]).path != urlsplit(urls[1]).path
        assert await first.close(time.monotonic() + 5) and await second.close(time.monotonic() + 5)
        assert_closed(first)
        with pytest.raises(OSError):
            await asyncio.open_connection("127.0.0.1", urlsplit(urls[0]).port)

    asyncio.run(exercise())


def test_helper_serves_only_its_page_and_recording() -> None:
    body = webm(3 * MIB + 7)

    async def exercise() -> None:
        server = evidence.VideoServer(body)
        url = await server.start()
        video = url + "video.webm"
        page = await request("GET", url)
        assert page.status_code == 200 and page.headers["content-type"].startswith("text/html")
        assert b"<video" in page.content
        full = await request("GET", video)
        assert full.status_code == 200 and full.content == body
        assert full.headers["content-type"] == "video/webm"
        assert full.headers["accept-ranges"] == "bytes"
        assert full.headers["content-length"] == str(len(body))
        root = "http://" + server.host
        for other in (
            root + "/",
            root + "/video.webm",
            url + "other",
            url + "video.webm?x=1",
            url[:-1],
            root + "/" + "0" * 32 + "/video.webm",
        ):
            assert (await request("GET", other)).status_code == 404, other
        for target in (url, video):
            for host in ("localhost:" + str(urlsplit(url).port), "127.0.0.1", "example.test"):
                assert (await request("GET", target, {"Host": host})).status_code == 404
        for method in ("POST", "PUT", "DELETE", "OPTIONS", "PATCH"):
            refused = await request(method, video)
            assert refused.status_code == 405 and refused.headers["allow"] == "GET, HEAD"
            assert refused.content == b""
        assert await server.close(time.monotonic() + 5)
        assert_closed(server)

    asyncio.run(exercise())


@pytest.mark.parametrize(
    ("header", "selected"),
    [
        ("bytes=10-19", (10, 19)),
        ("bytes=100-", (100, None)),
        ("bytes=0-", (0, None)),
        ("bytes=5-999999999999", (5, None)),
        ("bytes=-16", (-16, None)),
        ("bytes=-999999999999", (0, None)),
        ("bytes=SIZE-", None),
        ("bytes=20-10", None),
        ("bytes=0-1,4-5", None),
        ("bytes=-0", None),
        ("bytes=-", None),
        ("bytes=x-", None),
        ("items=0-1", None),
    ],
)
def test_recording_answers_single_ranges(
    header: str, selected: tuple[int, int | None] | None
) -> None:
    body = webm(2 * MIB + 3)
    size = len(body)

    async def exercise() -> None:
        server = evidence.VideoServer(body)
        video = await server.start() + "video.webm"
        response = await request("GET", video, {"Range": header.replace("SIZE", str(size))})
        if selected is None:
            assert response.status_code == 416
            assert response.headers["content-range"] == f"bytes */{size}"
            assert response.content == b""
        else:
            start = selected[0] % size
            end = size - 1 if selected[1] is None else selected[1]
            assert response.status_code == 206
            assert response.headers["content-range"] == f"bytes {start}-{end}/{size}"
            assert response.headers["content-length"] == str(end - start + 1)
            assert response.headers["accept-ranges"] == "bytes"
            assert response.headers["content-type"] == "video/webm"
            assert response.content == body[start : end + 1]
        assert await server.close(time.monotonic() + 5)

    asyncio.run(exercise())


@pytest.mark.parametrize(("extra", "status", "length"), [("", 200, 0), ("Range: bytes=4-", 206, 4)])
def test_head_sends_headers_without_body(extra: str, status: int, length: int) -> None:
    body = webm(MIB)

    async def exercise() -> None:
        server = evidence.VideoServer(body)
        video = await server.start() + "video.webm"
        reader, writer = await connect(
            video, raw_request(video, "HEAD", extra + "\r\n" * bool(extra))
        )
        async with asyncio.timeout(5):
            answer = await reader.read(-1)
        writer.close()
        head, _, rest = answer.partition(b"\r\n\r\n")
        assert head.startswith(f"HTTP/1.1 {status} ".encode())
        assert f"Content-Length: {len(body) - length}".encode() in head.split(b"\r\n")
        assert rest == b""
        assert await server.close(time.monotonic() + 5)

    asyncio.run(exercise())


@pytest.mark.parametrize("ending", ["close", "abort"])
def test_early_client_close_is_normal(ending: str, caplog: pytest.LogCaptureFixture) -> None:
    body = webm(16 * MIB)

    async def exercise() -> None:
        server = evidence.VideoServer(body)
        video = await server.start() + "video.webm"
        reader, writer = await connect(video, raw_request(video))
        await reader.readexactly(64 * 1024)
        if ending == "abort":
            writer.transport.abort()
        else:
            writer.close()
        await handlers(server, 1)
        async with asyncio.timeout(10):
            await asyncio.wait(server.handlers)
        assert not server.handlers[0].cancelled() and server.handlers[0].exception() is None
        assert (await request("GET", video, {"Range": "bytes=0-3"})).content == body[:4]
        assert await server.close(time.monotonic() + 5)
        assert_closed(server)

    with caplog.at_level(logging.DEBUG, logger="asyncio"):
        asyncio.run(exercise())
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


class Lingering(evidence.VideoServer):
    """Handlers that need many loop turns to finish after their cancellation."""

    def __init__(self, body: bytes) -> None:
        super().__init__(body)
        self.finished = 0

    async def serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await super().serve(reader, writer)
        finally:
            for _ in range(20):
                await asyncio.sleep(0)
            self.finished += 1


@pytest.mark.parametrize("expired", [False, True], ids=["in-time", "deadline-passed"])
def test_close_aborts_connections_and_always_awaits_handlers(expired: bool) -> None:
    body = webm(32 * MIB)

    async def exercise() -> None:
        server = Lingering(body)
        video = await server.start() + "video.webm"
        streaming, held = await connect(video, raw_request(video))
        await streaming.readexactly(64 * 1024)  # The handler is now blocked in drain.
        silent, quiet = await connect(video, b"")  # The handler is blocked reading a request.
        await handlers(server, 2)
        assert not any(task.done() for task in server.handlers)
        deadline = time.monotonic() + (-1 if expired else 5)
        assert await server.close(deadline) is not expired
        assert server.finished == len(server.handlers) == 2  # Awaited, not merely cancelled.
        assert_closed(server)
        assert all(task.cancelled() for task in server.handlers)
        await ended(streaming)
        await ended(silent)
        held.close()
        quiet.close()

    asyncio.run(exercise())


def test_close_before_start_is_harmless() -> None:
    async def exercise() -> None:
        server = evidence.VideoServer(webm(64))
        assert await server.close(time.monotonic() + 5)
        assert server.server is None and server.handlers == []

    asyncio.run(exercise())


def test_start_cancelled_at_any_step_leaves_no_listener(monkeypatch: pytest.MonkeyPatch) -> None:
    # Every listener is recorded where it is built, also one the helper never received.
    created: list[asyncio.Server] = []
    build = asyncio.Server.__init__

    def recording(self: asyncio.Server, *args: Any, **kwargs: Any) -> None:
        build(self, *args, **kwargs)
        created.append(self)

    monkeypatch.setattr(asyncio.Server, "__init__", recording)

    async def exercise() -> None:
        outcomes: set[str] = set()
        for steps in range(8):
            server = evidence.VideoServer(webm(64))
            before = len(created)
            starting = asyncio.ensure_future(server.start())
            for _ in range(steps):
                await asyncio.sleep(0)
            starting.cancel()
            await asyncio.wait([starting])
            built = len(created) > before
            outcomes.add(("cancelled" if starting.cancelled() else "started") + f"-{built}")
            assert await server.close(time.monotonic() + 5)
            for listener in created[before:]:
                assert not listener.is_serving() and listener.sockets == (), steps
        # Cancelled before and after the listener existed, and once started in full.
        assert {"cancelled-False", "cancelled-True", "started-True"} <= outcomes

    asyncio.run(exercise())


class FakePage:
    """Plays Chromium's part over real loopback HTTP; the helper itself is real."""

    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.pages: list[str] = []
        self.arguments: list[str] = []
        self.served = ""
        self.stalled: list[asyncio.StreamReader] = []
        self.held: list[asyncio.StreamWriter] = []
        self.entered = asyncio.Event()

    async def goto(self, url: str) -> None:
        response = await request("GET", url)
        assert response.status_code == 200 and b"<video muted>" in response.content
        self.pages.append(url)

    async def evaluate(self, script: str, argument: str) -> dict[str, object]:
        assert "drawImage" in script and "getImageData" in script
        self.arguments.append(argument)
        # Like Chromium, keep a range stream open whose remaining bytes are never read.
        reader, writer = await connect(argument, raw_request(argument, extra="Range: bytes=0-\r\n"))
        await reader.readexactly(64 * 1024)
        self.stalled.append(reader)
        self.held.append(writer)
        self.entered.set()
        if self.mode == "cancel":
            await asyncio.Event().wait()
        if self.mode == "fail":
            raise Error("video-decode-failed")
        digest = hashlib.sha256()
        async with httpx.AsyncClient(trust_env=False, verify=False) as client:
            async with client.stream("GET", argument) as response:
                async for chunk in response.aiter_bytes():
                    digest.update(chunk)
        self.served = digest.hexdigest()
        return {"duration": 1.5, "width": 4, "height": 4, "decoded_frame": True}


class Run:
    def __init__(self, tmp_path: Path, size: int, mode: str, fail_close: bool = False) -> None:
        self.path = tmp_path / "recording.webm"
        self.path.write_bytes(webm(size))
        self.page = FakePage(mode)
        self.registry = journey.ResourceRegistry(uuid4())
        self.owner = SDKResources(self.registry)
        self.servers: list[evidence.VideoServer] = []
        self.events: list[str] = []
        self.context = AsyncMock(spec=BrowserContext)
        self.context.new_page.return_value = self.page
        self.fail_close = fail_close
        self.context.close.side_effect = self.close
        browser = AsyncMock(spec=Browser)
        browser.new_context.return_value = self.context
        self.browser = cast(Browser, browser)

    async def close(self) -> None:
        helper = self.servers[-1] if self.servers else None
        open_helper = helper is not None and (
            (helper.server is not None and helper.server.is_serving())
            or not all(task.done() for task in helper.handlers)
        )
        self.events.append("context-close-with-helper-" + ("open" if open_helper else "closed"))
        if self.fail_close:
            raise Error("context-close-failed")

    def decode(self, deadline: float | None = None) -> asyncio.Future[evidence.VideoEvidence]:
        return asyncio.ensure_future(
            evidence.decode_video(self.browser, self.path, self.owner, deadline)
        )

    def assert_settled(self, accepted: bool = True) -> None:
        assert self.events == ["context-close-with-helper-closed"]
        cast(AsyncMock, self.context.close).assert_awaited_once()
        (server,) = self.servers
        assert_closed(server)
        assert server.handlers
        (finding,) = self.registry.findings
        assert finding.resource_kind == "decode-context" and finding.accepted is accepted


@pytest.fixture
def recorded(monkeypatch: pytest.MonkeyPatch) -> list[evidence.VideoServer]:
    created: list[evidence.VideoServer] = []

    class Recorded(evidence.VideoServer):
        def __init__(self, body: bytes) -> None:
            super().__init__(body)
            created.append(self)

    monkeypatch.setattr(evidence, "VideoServer", Recorded)
    return created


@pytest.mark.parametrize("size", [64 * 1024, 101 * MIB], ids=["small", "above-100-mib"])
def test_decode_argument_is_a_same_origin_url_whatever_the_size(
    size: int,
    tmp_path: Path,
    recorded: list[evidence.VideoServer],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reads: list[bytes] = []
    read = Path.read_bytes

    def spy(self: Path) -> bytes:
        reads.append(data := read(self))
        return data

    async def exercise() -> None:
        run = Run(tmp_path, size, "decode")
        run.servers = recorded
        with monkeypatch.context() as scoped:
            scoped.setattr(Path, "read_bytes", spy)
            video = await run.decode()
        # Contract 2: the one hashed object is served, never re-read or copied in full.
        assert len(reads) == 1 and recorded[0].body.obj is reads[0]
        (argument,) = run.page.arguments
        assert len(argument.encode("utf-8")) < 1024
        (page,) = run.page.pages
        assert argument == page + "video.webm"
        assert urlsplit(argument).netloc == urlsplit(page).netloc == recorded[0].host
        digest = hashlib.sha256(run.path.read_bytes()).hexdigest()
        assert video.content.sha256 == run.page.served == digest and video.size == size
        assert video.decoded_frame
        run.assert_settled()
        for reader in run.page.stalled:
            await ended(reader)

    asyncio.run(exercise())


def test_failed_decode_keeps_its_error_and_closes_helper_then_context(
    tmp_path: Path, recorded: list[evidence.VideoServer]
) -> None:
    async def exercise() -> None:
        run = Run(tmp_path, 16 * MIB, "fail")
        run.servers = recorded
        with pytest.raises(Error, match="video-decode-failed"):
            await run.decode()
        run.assert_settled()
        await ended(run.page.stalled[0])

    asyncio.run(exercise())


def test_cancelled_decode_closes_helper_then_context(
    tmp_path: Path, recorded: list[evidence.VideoServer]
) -> None:
    async def exercise() -> None:
        run = Run(tmp_path, 16 * MIB, "cancel")
        run.servers = recorded
        decoding = run.decode()
        await run.page.entered.wait()
        decoding.cancel()
        with pytest.raises(asyncio.CancelledError):
            await decoding
        run.assert_settled()
        await ended(run.page.stalled[0])

    asyncio.run(exercise())


def test_expired_deadline_still_awaits_handlers_and_closes_context(
    tmp_path: Path, recorded: list[evidence.VideoServer]
) -> None:
    async def exercise() -> None:
        run = Run(tmp_path, 16 * MIB, "decode")
        run.servers = recorded
        with pytest.raises(ValueError, match="video-context-close-failed") as raised:
            await run.decode(time.monotonic() - 1)
        assert str(raised.value.__context__) == "video-server-close-failed"
        run.assert_settled(accepted=False)

    asyncio.run(exercise())


@pytest.mark.parametrize(
    ("mode", "late_helper", "fail_close", "error", "earlier"),
    [
        ("decode", True, False, "video-server-close-failed", None),
        ("fail", True, False, "video-decode-failed", None),
        ("fail", False, True, "video-context-close-failed", "video-decode-failed"),
        ("decode", True, True, "video-context-close-failed", "video-server-close-failed"),
        ("fail", True, True, "video-context-close-failed", "video-decode-failed"),
    ],
)
def test_failure_precedence_and_context_close_after_helper_failure(
    mode: str,
    late_helper: bool,
    fail_close: bool,
    error: str,
    earlier: str | None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    recorded: list[evidence.VideoServer],
) -> None:
    class Late(evidence.VideoServer):  # Subclasses the fixture's recording helper at runtime.
        async def close(self, deadline: float) -> bool:
            # The real close runs in full; only its timing verdict is late.
            return await super().close(deadline) and not late_helper

    monkeypatch.setattr(evidence, "VideoServer", Late)

    async def exercise() -> None:
        run = Run(tmp_path, 16 * MIB, mode, fail_close)
        run.servers = recorded
        with pytest.raises((Error, ValueError)) as raised:
            await run.decode()
        assert str(raised.value) == error
        cause = raised.value.__context__
        assert (str(cause) if cause else None) == earlier
        run.assert_settled(accepted=not fail_close)

    asyncio.run(exercise())


def test_truncated_recording_is_rejected_before_any_transfer(
    tmp_path: Path, recorded: list[evidence.VideoServer]
) -> None:
    async def exercise() -> None:
        run = Run(tmp_path, MIB, "decode")
        run.path.write_bytes(run.path.read_bytes()[:-100])
        with pytest.raises(ValueError, match="unfinished-or-truncated-webm"):
            await run.decode()
        assert recorded == [] and run.registry.findings == ()
        cast(AsyncMock, run.browser.new_context).assert_not_called()

    asyncio.run(exercise())
