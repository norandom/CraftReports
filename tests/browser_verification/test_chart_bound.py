"""Chart acquisition has its own bound; checkpoints and receipts keep the action bound."""

import asyncio
import json
import time
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from PIL import Image
from playwright.async_api import Page

from scripts.browser_verification import chart_interactions, interactions
from scripts.browser_verification.browser import BrowserState, ReadyPage
from scripts.browser_verification.config import Bounds, OwnedDeployment, RunConfig
from scripts.browser_verification.contracts import (
    ActionReceipt,
    Outcome,
    Rejected,
    Succeeded,
    TargetIdentity,
)
from scripts.browser_verification.fixture import FixtureExpectation
from scripts.browser_verification.visual_profile import ChartObservation, VisualProfile

from .test_contracts import target
from .test_roundtrip_runtime import FIXTURE

EXPECTED = FixtureExpectation.read(FIXTURE / "expected.json")
HANG = 3600.0


class FakePage:
    async def screenshot(self, path: str | None = None, **_: object) -> bytes:
        if path:
            Image.new("RGB", (4, 4), "white").save(path)
        return b""


def ignore(*_: object) -> bool:
    return True


def double(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    bounds: Bounds,
    cell_delay: float = 0.0,
    click_delay: float = 0.0,
    hang: str = "",
) -> tuple[interactions.BrowserDriver, TargetIdentity]:
    """A real BrowserDriver whose page, cells and pointer are controlled doubles."""
    config = RunConfig(
        deployment=OwnedDeployment(mode="owned-wsl"), output_root=tmp_path, bounds=bounds
    )
    config.run_directory.mkdir(parents=True)
    selected = target().model_copy(update={"fixture_marker": EXPECTED.marker.value})
    driver = object.__new__(interactions.BrowserDriver)
    driver.config, driver.expected, driver.target = config, EXPECTED, selected
    driver.page = cast(Page, FakePage())
    driver.ready = cast(
        ReadyPage, SimpleNamespace(build_sha256=selected.build_sha256, profile=None)
    )
    driver.state = cast(BrowserState, SimpleNamespace(diagnostics=SimpleNamespace(stage="")))
    driver.stopped = driver.edit_attempted = False
    driver.reopened_artifact, driver.document_title = None, "title"
    driver.observations, driver.readbacks = [], []
    driver.receipts = [
        ActionReceipt(
            target=selected,
            action="open",
            dispatch_id=uuid4(),
            start=1.0,
            deadline=2.0,
            status="observed",
            observation_refs=("open.png",),
        )
    ]

    async def cell(_: TargetIdentity, address: str) -> interactions.CellObservation:
        await asyncio.sleep(cell_delay)
        observation = interactions.CellObservation(
            reference=address,
            value=interactions.displayed(EXPECTED.before[address]),
            reference_nonce="reference",
            value_nonce="value",
            screenshot="cell.png",
            observed_at=time.monotonic(),
        )
        driver.readbacks.append(observation)
        return observation

    async def click(_: Page, x: int, y: int) -> None:
        await asyncio.sleep(HANG if hang == f"click-{x},{y}" else click_delay)

    async def copy(_: Page) -> tuple[str, str]:
        await asyncio.sleep(HANG if hang == "copy" else 0)
        return "Q1", "nonce"

    monkeypatch.setattr(driver, "cell", cell)
    monkeypatch.setattr(driver, "guard", ignore)
    monkeypatch.setattr(chart_interactions, "matches", ignore)
    monkeypatch.setattr(chart_interactions, "click", click)
    monkeypatch.setattr(chart_interactions, "copy_text", copy)
    monkeypatch.setattr(chart_interactions, "frame", AsyncMock())
    monkeypatch.setattr(chart_interactions, "key", AsyncMock())
    return driver, selected


def chart(
    driver: interactions.BrowserDriver, selected: TargetIdentity
) -> tuple[Outcome[ChartObservation], float]:
    profile = SimpleNamespace(
        require_runtime=ignore,
        fixture_sha256=selected.artifact_sha256,
        crops=defaultdict(lambda: SimpleNamespace(box=(0, 0, 2, 2))),
        profile_id="test-profile",
    )
    start = time.monotonic()
    outcome = asyncio.run(
        chart_interactions.observe_chart(driver, selected, "before", cast(VisualProfile, profile))
    )
    return outcome, time.monotonic() - start


def timeout_entry(outcome: Outcome[ChartObservation]) -> dict[str, object]:
    assert isinstance(outcome, Rejected), outcome
    assert outcome.finding.stage == "chart-before"
    assert outcome.finding.status == "unresolved"
    assert outcome.finding.requirements == ("3.4", "3.7", "6.6")
    assert len(outcome.finding.observed) == 3
    assert TargetIdentity.model_validate_json(outcome.finding.observed[1])
    return json.loads(outcome.finding.observed[2])


def test_chart_bound_not_action_bound_limits_a_long_acquisition(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bounds = Bounds(action=0.3, chart=5)
    driver, selected = double(tmp_path, monkeypatch, bounds, click_delay=0.15)
    outcome, elapsed = chart(driver, selected)
    assert isinstance(outcome, Succeeded), outcome
    assert bounds.action < elapsed < bounds.chart
    assert outcome.payload.copy_receipt.status == "observed"
    timing = json.loads(
        (driver.config.run_directory / "chart-before-timing.json").read_text(encoding="utf-8")
    )
    assert timing["phase"] == "before" and timing["chart_bound_seconds"] == 5
    # ChartProgress.record writes round(elapsed, 3); round is monotonic, so the recorded
    # stage time can never exceed the outer measurement rounded the same way.
    assert bounds.action < timing["elapsed_seconds"] <= round(elapsed, 3)
    assert (timing["readbacks"], timing["captures"]) == (26, 14)
    assert timing["seconds_per_cell"] == pytest.approx(timing["elapsed_seconds"] / 26, abs=1e-3)
    assert len(list(driver.config.run_directory.glob("chart-before-*.json"))) == 2


def test_exceeding_the_chart_bound_is_unresolved_and_keeps_completed_receipts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver, selected = double(
        tmp_path, monkeypatch, Bounds(action=5, chart=0.5), hang="click-200,400"
    )
    outcome, elapsed = chart(driver, selected)
    entry = timeout_entry(outcome)
    assert elapsed < 5
    assert entry["chart_bound_seconds"] == 0.5
    assert 0.5 <= cast(float, entry["elapsed_seconds"]) < 5
    assert (entry["readbacks"], entry["captures"]) == (15, 14)
    assert entry["pending_step"] == "click-200,400"
    assert [i.action for i in driver.receipts] == ["open", "copy"]
    assert [i.status for i in driver.receipts] == ["observed", "observed"]
    assert not (driver.config.run_directory / "chart-before-timing.json").exists()


def test_only_a_pending_receipt_becomes_unresolved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver, selected = double(tmp_path, monkeypatch, Bounds(action=5, chart=0.5), hang="copy")
    outcome, _ = chart(driver, selected)
    entry = timeout_entry(outcome)
    assert entry["pending_step"] == "category-copy"
    assert [i.status for i in driver.receipts] == ["observed", "unresolved"]
    assert driver.receipts[-1].action == "copy"
    assert driver.receipts[-1].deadline == driver.receipts[-1].start + 5


def test_a_checkpoint_observation_stays_limited_by_the_action_bound(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver, selected = double(tmp_path, monkeypatch, Bounds(action=0.3, chart=5), cell_delay=0.05)
    outcome, elapsed = chart(driver, selected)
    entry = timeout_entry(outcome)
    assert elapsed < 2
    assert entry["chart_bound_seconds"] == 5
    assert entry["pending_step"] == "fixture-before-readbacks"
    assert cast(int, entry["readbacks"]) < 11 and entry["captures"] == 2


def test_disconnected_edit_challenge_is_still_rejected_at_edit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver, selected = double(tmp_path, monkeypatch, Bounds(action=5, chart=5))
    suppressed = AsyncMock()
    monkeypatch.setattr(driver, "dispatch_edit", suppressed)
    monkeypatch.setattr(interactions, "title", AsyncMock(return_value="title"))
    edit = interactions.CellEdit(
        target=selected,
        address="B3",
        before=EXPECTED.edit.before,
        after=EXPECTED.edit.after,
        dispatch_id=uuid4(),
    )
    edited = asyncio.run(driver.edit(edit))
    assert isinstance(edited, Rejected), edited
    assert (edited.finding.stage, edited.finding.status) == ("edit", "failed")
    assert edited.finding.observed[0] == "observed-cell-value-mismatch"
    assert suppressed.await_count == 1
    assert [i.status for i in driver.receipts] == ["observed", "pending"]
