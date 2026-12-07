"""Real headless decode of a recorded and a Void-padded WebM above 100 MiB."""

from __future__ import annotations

import asyncio
import hashlib
import importlib.metadata
import json
import os
import platform
import time
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.async_api import Browser, async_playwright

from scripts.browser_verification import journey
from scripts.browser_verification.evidence import complete_webm, decode_video
from scripts.browser_verification.lifecycle import SDKResources

pytestmark = pytest.mark.integration

SEGMENT = bytes.fromhex("18538067")
PADDED_SIZE = 101 * (1 << 20)  # Above 100 MiB, beyond the 104,857,600-byte channel cap.


def void_padded(source: bytes, target: int) -> tuple[bytes, dict[str, int]]:
    """Append an EBML Void (0xEC) as the Segment's last element; same-width size rewrite."""
    offset = source.find(SEGMENT, 0, 4096) + 4
    assert offset >= 4, "recorded WebM has no Segment in its first 4096 bytes"
    width = 9 - source[offset].bit_length()
    unknown = (1 << 7 * width) - 1
    size = int.from_bytes(source[offset : offset + width], "big") & unknown
    assert size != unknown, "STOP: the recorded Segment size is unknown"
    assert offset + width + size == len(source), "recorded Segment does not end the file"
    void = target - len(source) - 5  # One ID byte and a 4-byte size vint (limit 2**28 - 2).
    assert 0 < void < (1 << 28) - 1
    grown = size + 5 + void
    assert grown < unknown, f"STOP: a {width}-byte Segment size field cannot hold {grown}"
    padded = b"".join(
        (
            source[:offset],
            (grown | 1 << 7 * width).to_bytes(width, "big"),
            source[offset + width :],
            b"\xec" + (void | 1 << 28).to_bytes(4, "big"),
            bytes(void),
        )
    )
    detail = {"segment_offset": offset, "size_width": width, "segment_size": size}
    return padded, detail | {"padded_segment_size": grown, "void_payload": void}


async def record(browser: Browser, root: Path) -> Path:
    context = await browser.new_context(
        viewport={"width": 320, "height": 240},
        record_video_dir=str(root / "recording"),
        record_video_size={"width": 320, "height": 240},
    )
    try:
        page = await context.new_page()
        await page.set_content(
            "<body style='margin:0;background:#2a6'><h1 id=t style='color:#fff'>0</h1></body>"
        )
        for tick in range(15):
            await page.evaluate("n => { document.getElementById('t').textContent = n; }", tick)
            await page.wait_for_timeout(100)
        video = page.video
        assert video is not None
    finally:
        await context.close()
    return Path(await video.path())


def test_real_headless_decode_of_recorded_and_void_padded_webm(tmp_path: Path) -> None:
    root = Path(
        os.environ.get(
            "CRAFTREPORT_VIDEO_TRANSFER_EVIDENCE",
            "artifacts/browser-verification/task-4.5/real-test",
        )
    ).resolve() / str(uuid4())
    root.mkdir(parents=True)

    async def exercise() -> None:
        registry = journey.ResourceRegistry(uuid4())
        owner = SDKResources(registry)
        summary: dict[str, object] = {"playwright": importlib.metadata.version("playwright")}
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            try:
                summary["chromium"] = browser.version
                recorded = await record(browser, tmp_path)
                padded_bytes, detail = void_padded(recorded.read_bytes(), PADDED_SIZE)
                complete_webm(padded_bytes)  # The unchanged rule accepts the padded file.
                padded = tmp_path / "void-padded.webm"
                padded.write_bytes(padded_bytes)
                del padded_bytes
                summary["padding"] = detail
                summary["videos"] = results = [
                    await decoded(browser, p, owner) for p in (recorded, padded)
                ]
                for key in ("duration", "width", "height"):  # Same media; only padding differs.
                    assert results[0][key] == results[1][key], key
                truncated = tmp_path / "void-padded-truncated.webm"
                truncated.write_bytes(padded.read_bytes()[:-100])
                with pytest.raises(ValueError, match="unfinished-or-truncated-webm"):
                    await decode_video(browser, truncated, owner)
                assert browser.is_connected() and not owner.unexpected_disconnect
            finally:
                await browser.close()
        videos = summary["videos"]
        assert isinstance(videos, list) and len(videos) == 2
        summary |= {"python": platform.python_version(), "platform": platform.platform()}
        summary["cleanup"] = [f.model_dump(mode="json") for f in registry.findings]
        (root / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        assert len(registry.findings) == 2 and all(f.accepted for f in registry.findings)

    asyncio.run(exercise())


async def decoded(browser: Browser, path: Path, owner: SDKResources) -> dict[str, object]:
    started = time.monotonic()
    video = await decode_video(browser, path, owner)
    seconds = time.monotonic() - started
    finding = owner.registry.findings[-1]
    assert video.decoded_frame and video.size == path.stat().st_size > 0
    assert video.content.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert finding.resource_kind == "decode-context" and finding.status == "sdk-closed"
    assert finding.accepted and not finding.unexpected_disconnect
    return {
        "path": str(path),
        "size": video.size,
        "sha256": video.content.sha256,
        "decode_seconds": round(seconds, 3),
        "duration": video.duration,
        "width": video.width,
        "height": video.height,
        "decoded_frame": video.decoded_frame,
        "decode_context_finding": finding.model_dump(mode="json"),
    }
