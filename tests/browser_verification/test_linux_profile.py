"""Explicit profile selection must never borrow another OS oracle."""

from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from scripts.browser_verification import browser, journey, packet, packet_provenance, visual_profile
from scripts.browser_verification.config import RunConfig
from scripts.browser_verification.contracts import ActionReceipt, RunResult, Succeeded
from scripts.browser_verification.evidence import WARNING_PROFILE, PickerState

from .test_browser import assets
from .test_contracts import target
from .test_packet import inputs_for


@pytest.mark.parametrize(
    ("selected", "system", "supported"),
    [
        ("chromium-download-fallback-linux", "Linux", True),
        ("chromium-download-fallback-linux", "Windows", False),
        ("chromium-download-fallback", "Linux", False),
        ("unknown", "Windows", False),
    ],
)
def test_startup_uses_explicit_os_profile(selected: str, system: str, supported: bool) -> None:
    assert (
        browser.profile_supported(*WARNING_PROFILE, system, browser.VIEWPORT, selected) is supported
    )


def test_linux_profile_is_typed_and_headless(tmp_path: Path) -> None:
    config = RunConfig.model_validate(
        {
            "deployment": {"mode": "owned-linux"},
            "output_root": tmp_path,
            "headed": False,
            "profile_id": "chromium-download-fallback-linux",
        }
    )
    assert config.profile_id == "chromium-download-fallback-linux"
    with pytest.raises(ValidationError):
        RunConfig.model_validate(config.model_dump() | {"headed": True})
    with pytest.raises(ValidationError):
        RunConfig.model_validate(config.model_dump() | {"profile_id": "unknown"})


def test_linux_result_retains_explicit_profile() -> None:
    result = RunResult.model_validate(
        {
            "run_id": uuid4(),
            "source_revision": "unit-test",
            "dependency_identities": ("playwright==1.64.0",),
            "app_sha256": WARNING_PROFILE[0],
            "profile_id": "chromium-download-fallback-linux",
            "findings": (),
            "cleanup": (),
            "verdict": "BLOCKED",
        }
    )
    assert RunResult.model_validate_json(result.model_dump_json()) == result
    with pytest.raises(ValidationError):
        RunResult.model_validate(result.model_dump() | {"profile_id": "unknown"})


@pytest.mark.parametrize(
    "fault", ["valid", "selected", "os", "renderer", "manifest", "review", "crop", "chart"]
)
def test_packet_requires_selected_runtime_and_frozen_oracle(tmp_path: Path, fault: str) -> None:
    inputs = inputs_for(tmp_path)
    profile = visual_profile.VisualProfile.selected(inputs.config.profile_id)
    paths = [profile.root / "manifest.json", profile.root / "review.json"]
    paths += [profile.root / crop.file for crop in profile.crops.values()]
    if fault in ("manifest", "review", "crop"):
        paths.pop({"manifest": 0, "review": 1, "crop": 2}[fault])
    runtime = browser.RuntimeProfile.model_validate(
        profile.runtime.model_dump()
        | {"executable": "unit-chromium", "visible": False, "window_handle": None}
    )
    if fault in ("os", "renderer"):
        runtime = runtime.model_copy(
            update={"os" if fault == "os" else "graphics_renderer": "wrong-profile"}
        )
    ready = browser.ReadyPage(
        run_id=inputs.config.run_id,
        context_id=uuid4(),
        page_id=uuid4(),
        origin=inputs.deployment.origin,
        build_sha256=profile.build_sha256,
        loaded=assets(),
        profile=runtime,
        picker=PickerState(present=True, configurable=True, removed=True, absent=True),
        screenshot="unit-ready.png",
    )
    selected = inputs.config.model_dump() | {
        "profile_id": "chromium-download-fallback-linux"
        if fault == "selected"
        else inputs.config.profile_id
    }
    inputs = inputs.model_copy(
        update={
            "config": RunConfig.model_validate(selected),
            "source_content": tuple(packet.hash_content(path) for path in paths),
        }
    )
    result = journey.RoundTripResult(readiness=(Succeeded(payload=ready),))
    if fault == "chart":
        chart = visual_profile.ChartObservation(
            target=target(),
            phase="before",
            profile_id="wrong-profile",
            category="unit-category",
            category_nonce="unit-nonce",
            captures=(),
            cells_before=(),
            cells=(),
            copy_receipt=ActionReceipt(
                target=target(), action="copy", dispatch_id=uuid4(), start=1, deadline=2
            ),
        )
        result = result.model_copy(update={"charts": (chart,)})
    if fault == "valid":
        packet_provenance.verify_profiles(inputs, result)
    else:
        with pytest.raises(ValueError, match="profile"):
            packet_provenance.verify_profiles(inputs, result)
