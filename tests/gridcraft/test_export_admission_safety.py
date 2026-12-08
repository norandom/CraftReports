"""Fail-closed export admission; these are unit checks, not route acceptance."""

# ruff: noqa: F811 -- pytest imports fixtures for reuse across test modules

from __future__ import annotations

import asyncio
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, cast

import pytest
from craftreport_gridcraft.operations import (
    AppOperations,
    _check_export_req,  # pyright: ignore[reportPrivateUsage]
    app_descriptors,
    app_diagnostic_policy,
)
from craftreport_gridcraft.values import (
    AppIssue,
    DiscoverRequest,
    ExportRequest,
    MappingPlan,
    OwnedLayout,
)
from craftreport_gridcraft.workbook import validate_mapping
from test_app_export import (
    _seed_observation,  # pyright: ignore[reportPrivateUsage]
)
from test_app_export import (
    assert_export_untested as assert_export_untested,
)
from test_app_export import (
    cmd_context as cmd_context,
)
from test_app_export import (
    facts as facts,
)
from test_app_export import (
    principal as principal,
)
from test_app_export import (
    read_context as read_context,
)
from test_app_export import (
    settings as settings,
)

from craftreport.application.service_values import GuardCurrent, GuardLost
from craftreport.contracts import RecoveryDisposition
from craftreport.policies.values import (
    CheckId,
    CheckObservation,
    CheckOrigin,
    CheckStatus,
    ReleasePolicy,
)


@pytest.fixture
def admission(
    settings: Any, facts: Any, browser_target: Any, run: Any, prepared: Any, quality: Any
) -> Any:
    ptr, prev = _seed_observation(facts, browser_target, run, quality)
    plan = validate_mapping(prepared, quality, OwnedLayout(browser_target, run))
    assert isinstance(plan, MappingPlan)
    ops = AppOperations(
        settings, cast(Any, None), facts, cast(Any, None), lambda _: cast(Any, None)
    )
    return SimpleNamespace(
        ops=ops, ptr=ptr, prev=prev, plan=plan, request=ExportRequest(run, 1, "dest-1")
    )


def test_discovery_withholds_export_support_while_admitting(
    admission: Any, read_context: Any
) -> None:
    result = asyncio.run(admission.ops.discover(DiscoverRequest(), read_context))
    assert_export_untested(result)
    admitted = admission.ops._admit_export(
        admission.request, admission.ptr, admission.plan, admission.prev
    )
    assert not isinstance(admitted, AppIssue)
    assert "gridcraft.export" in {d.key.name for d in app_descriptors()}


def test_pointer_requires_full_run_pins(admission: Any, settings: Any) -> None:
    changed = replace(admission.request.run, prepared_operation_id="other-preparation")
    issue = _check_export_req(settings, replace(admission.request, run=changed), admission.ptr)
    assert isinstance(issue, AppIssue)


@pytest.mark.parametrize("change", ["run", "revision", "outcome", "digest", "observation_revision"])
def test_retained_observation_must_match_pointer(admission: Any, change: str) -> None:
    prev = admission.prev
    if change == "run":
        prev = replace(
            prev,
            run=replace(prev.run, prepared_operation_id="other-preparation"),
            content_digest="",
        )
    elif change == "observation_revision":
        prev = replace(prev, observation=replace(prev.observation, revision=2), content_digest="")
    elif change == "digest":
        prev = replace(prev, created_at="different", content_digest="")
    else:
        prev = replace(
            prev, **{change: 2 if change == "revision" else "ambiguous"}, content_digest=""
        )
    issue = admission.ops._admit_export(admission.request, admission.ptr, admission.plan, prev)
    assert isinstance(issue, AppIssue)


@pytest.mark.parametrize("check", [CheckId.METRIC_METHODOLOGY, CheckId.COMPLIANCE_STATEMENT])
@pytest.mark.parametrize("origin", [CheckOrigin.CRAFTREPORT, CheckOrigin.EXTERNAL])
def test_required_assurance_cannot_be_waived(
    admission: Any, check: CheckId, origin: CheckOrigin
) -> None:
    source = admission.prev.observation.findings[0]
    scope = replace(source.scope, artifact_digest="d" * 64)
    artifact = CheckObservation(
        check, scope, CheckStatus.PASSED, source.evidence, origin, "claimed"
    )
    plan = replace(
        admission.plan,
        prepared=replace(
            admission.plan.prepared, release_policy=ReleasePolicy((check,), "required")
        ),
    )
    issue = admission.ops._final_quality_check(
        replace(admission.request, requested_designation="validated"), (), (artifact,), plan
    )
    assert isinstance(issue, AppIssue)


def test_stale_target_scope_is_not_relabelled(admission: Any) -> None:
    source = admission.prev.observation.findings[0]
    artifact = replace(
        source,
        check_id=CheckId.ARTIFACT_REOPEN,
        scope=replace(source.scope, artifact_digest="d" * 64),
    )
    plan = replace(
        admission.plan,
        prepared=replace(
            admission.plan.prepared,
            release_policy=ReleasePolicy((CheckId.TARGET_CONSISTENCY,), "target"),
        ),
    )
    issue = admission.ops._final_quality_check(
        replace(admission.request, requested_designation="validated"),
        admission.prev.observation.findings,
        (artifact,),
        plan,
    )
    assert isinstance(issue, AppIssue)


@pytest.mark.parametrize("kind", ["missing", "same_page", "same_context", "used_page"])
def test_verifier_rejected_before_capture(
    admission: Any, cmd_context: Any, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    live = SimpleNamespace(context=object(), url="http://live")
    verifier = SimpleNamespace(context=object(), url="about:blank")
    if kind == "missing":
        verifier = None
    elif kind == "same_page":
        verifier = live
    elif kind == "same_context":
        verifier.context = live.context
    else:
        verifier.url = "http://previous-document"
    admission.ops.set_page(live, verifier)

    async def resolve(*_: Any) -> Any:
        return admission.plan, admission.prev

    async def capture(*_: Any) -> Any:
        pytest.fail("invalid verifier reached capture")

    monkeypatch.setattr(admission.ops, "_resolve_plan", resolve)
    monkeypatch.setattr(admission.ops, "_capture_and_stage", capture, raising=False)
    result = asyncio.run(admission.ops.export(admission.request, cmd_context))
    assert isinstance(result.result, AppIssue)
    assert result.result.location == ("verifier",)


def test_publication_unavailability_never_advises_blind_retry() -> None:
    policy = app_diagnostic_policy()
    assert ("publish", "unavailable", RecoveryDisposition.RETRY) not in policy.allowed


@pytest.mark.parametrize("current", [True, False])
def test_publication_helper_reasserts_guard(
    admission: Any, monkeypatch: pytest.MonkeyPatch, current: bool
) -> None:
    events: list[str] = []

    class Lease:
        async def assert_current(self) -> GuardCurrent | GuardLost:
            events.append("guard")
            return GuardCurrent() if current else GuardLost()

    def publish(*_: Any, **__: Any) -> None:
        events.append("publish")

    monkeypatch.setattr("craftreport_gridcraft.operations.publish_artifact", publish)
    issue = asyncio.run(
        admission.ops._publish_destination(
            admission.request, cast(Any, None), SimpleNamespace(guard=Lease())
        )
    )
    assert events == (["guard", "publish"] if current else ["guard"])
    assert (issue is None) == current


def test_rejected_export_has_no_save_or_publication(
    admission: Any, cmd_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    admission.ops.set_page(
        SimpleNamespace(context=object()), SimpleNamespace(context=object(), url="about:blank")
    )

    async def resolve(*_: Any) -> Any:
        return admission.plan, admission.prev

    async def forbidden(*_: Any) -> Any:
        pytest.fail("rejected export attempted an effect")

    monkeypatch.setattr(admission.ops, "_resolve_plan", resolve)
    monkeypatch.setattr(admission.ops, "_capture_and_stage", forbidden, raising=False)
    monkeypatch.setattr(admission.ops, "_publish_destination", forbidden)
    req = replace(admission.request, requested_designation="validated")
    result = asyncio.run(admission.ops.export(req, cmd_context))
    assert isinstance(result.result, AppIssue)
    assert result.result.location == ("quality", "release_blocked")
    assert not result.evidence


def test_missing_retained_evidence_blocks_export(
    admission: Any, cmd_context: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def prepare(*_: Any) -> Any:
        return admission.plan, admission.plan.layout

    async def missing(*_: Any) -> Any:
        return ()

    monkeypatch.setattr(cmd_context.services.reads.evidence, "inspect", missing)
    monkeypatch.setattr(admission.ops, "_prep_and_plan", prepare)
    result = asyncio.run(
        admission.ops._resolve_plan(cmd_context, admission.request.run, admission.ptr)
    )
    assert isinstance(result, AppIssue)
    assert result.location == ("observation",)
