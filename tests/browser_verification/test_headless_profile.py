"""One headless profile: identity fields reject, the OS string is recorded but not compared."""

import platform
from pathlib import Path
from types import SimpleNamespace
from typing import cast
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

FOREIGN_OS = "Linux-6.18.33.2-other-kernel-x86_64-with-glibc2.99"
# Decision 1 identity: every field except the recorded operating-system string.
IDENTITY = {
    "browser_version": "157.0.0.0",
    "browser_revision": "1249",
    "graphics_arguments": ("--use-gl=desktop",),
    "graphics_renderer": "other-renderer",
    "viewport": (1280, 720),
    "device_scale": 2,
    "locale": "de-DE",
    "headed": True,
}


def frozen_runtime(profile: visual_profile.VisualProfile) -> browser.RuntimeProfile:
    return browser.RuntimeProfile.model_validate(
        profile.runtime.model_dump()
        | {"executable": "unit-chromium", "visible": False, "window_handle": None}
    )


def test_single_profile_selects_the_reviewed_headless_baseline() -> None:
    profile = visual_profile.VisualProfile.selected("chromium-download-fallback")
    assert profile.root.name == "linux-headless" and not profile.runtime.headed
    for unknown in ("chromium-download-fallback-linux", "unknown"):
        with pytest.raises(ValueError, match="unknown-visual-profile"):
            visual_profile.VisualProfile.selected(unknown)


def test_startup_gate_does_not_depend_on_the_operating_system() -> None:
    assert browser.profile_supported(*WARNING_PROFILE, browser.VIEWPORT)
    assert "system" not in browser.profile_supported.__code__.co_varnames


def test_single_profile_is_typed_in_config_and_result(tmp_path: Path) -> None:
    config = RunConfig.model_validate(
        {"deployment": {"mode": "owned-linux"}, "output_root": tmp_path, "headed": False}
    )
    assert config.profile_id == "chromium-download-fallback"
    for unknown in ("chromium-download-fallback-linux", "unknown"):
        with pytest.raises(ValidationError):
            RunConfig.model_validate(config.model_dump() | {"profile_id": unknown})
    result = RunResult.model_validate(
        {
            "run_id": uuid4(),
            "source_revision": "unit-test",
            "dependency_identities": ("playwright==1.64.0",),
            "app_sha256": WARNING_PROFILE[0],
            "profile_id": config.profile_id,
            "findings": (),
            "cleanup": (),
            "verdict": "BLOCKED",
        }
    )
    assert RunResult.model_validate_json(result.model_dump_json()) == result
    for unknown in ("chromium-download-fallback-linux", "unknown"):
        with pytest.raises(ValidationError):
            RunResult.model_validate(result.model_dump() | {"profile_id": unknown})


@pytest.mark.parametrize("field", ["os", "build", *IDENTITY])
def test_every_identity_field_rejects_and_os_alone_does_not(field: str) -> None:
    profile = visual_profile.VisualProfile.selected("chromium-download-fallback")
    runtime = frozen_runtime(profile)
    profile.require_runtime(profile.build_sha256, runtime)
    if field == "os":
        foreign = runtime.model_copy(update={"os": FOREIGN_OS})
        profile.require_runtime(profile.build_sha256, foreign)
        assert foreign.os == FOREIGN_OS != profile.runtime.os
        return
    build = "0" * 64 if field == "build" else profile.build_sha256
    if field != "build":
        runtime = runtime.model_copy(update={field: IDENTITY[field]})
    with pytest.raises(ValueError, match="visual-profile-mismatch"):
        profile.require_runtime(build, runtime)


@pytest.mark.parametrize("case", ["headless", "renderer", "headed"])
def test_startup_requires_the_single_profile_for_unattended_runs(tmp_path: Path, case: str) -> None:
    profile = visual_profile.VisualProfile.selected("chromium-download-fallback")
    config = RunConfig.model_validate(
        {"deployment": {"mode": "owned-linux"}, "output_root": tmp_path, "headed": case == "headed"}
    )
    state = cast(
        browser.BrowserState,
        SimpleNamespace(
            browser=SimpleNamespace(version=profile.runtime.browser_version),
            driver=SimpleNamespace(chromium=SimpleNamespace(executable_path="unit-chromium")),
        ),
    )
    renderer = "other-renderer" if case == "renderer" else profile.runtime.graphics_renderer
    if case == "renderer":
        with pytest.raises(ValueError, match="visual-profile-mismatch"):
            browser.observed_profile(config, state, profile.build_sha256, renderer, None)
        return
    runtime = browser.observed_profile(config, state, profile.build_sha256, renderer, None)
    # This host's OS string differs from the frozen one; it is recorded, not compared.
    assert runtime.os == platform.platform() and runtime.headed == (case == "headed")


@pytest.mark.parametrize(
    "fault",
    ["valid", "os", "renderer", "headed", "build", "manifest", "review", "crop", "chart"],
)
def test_packet_requires_single_runtime_and_frozen_oracle(tmp_path: Path, fault: str) -> None:
    inputs = inputs_for(tmp_path)
    profile = visual_profile.VisualProfile.selected(inputs.config.profile_id)
    paths = [profile.root / "manifest.json", profile.root / "review.json"]
    paths += [profile.root / crop.file for crop in profile.crops.values()]
    if fault in ("manifest", "review", "crop"):
        paths.pop({"manifest": 0, "review": 1, "crop": 2}[fault])
    updates: dict[str, dict[str, object]] = {
        "os": {"os": FOREIGN_OS},
        "renderer": {"graphics_renderer": "wrong-profile"},
        "headed": {"headed": True},
    }
    runtime = frozen_runtime(profile).model_copy(update=updates.get(fault, {}))
    ready = browser.ReadyPage(
        run_id=inputs.config.run_id,
        context_id=uuid4(),
        page_id=uuid4(),
        origin=inputs.deployment.origin,
        build_sha256="b" * 64 if fault == "build" else profile.build_sha256,
        loaded=assets(),
        profile=runtime,
        picker=PickerState(present=True, configurable=True, removed=True, absent=True),
        screenshot="unit-ready.png",
    )
    inputs = inputs.model_copy(
        update={"source_content": tuple(packet.hash_content(path) for path in paths)}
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
    if fault in ("valid", "os"):
        packet_provenance.verify_profiles(inputs, result)
    else:
        with pytest.raises(ValueError, match="profile"):
            packet_provenance.verify_profiles(inputs, result)
