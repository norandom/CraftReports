"""Tests for gridcraft.export operation, multi-stage pipeline, and publication (Task 12)."""

from __future__ import annotations

import asyncio
import hashlib
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import pytest
from craftreport_gridcraft.app_values import (
    AppSettings,
    BrowserTarget,
    TargetObservation,
)
from craftreport_gridcraft.browser import BrowserDriver
from craftreport_gridcraft.facts import AppFacts
from craftreport_gridcraft.operations import AppOperations
from craftreport_gridcraft.values import (
    AppInspectRequest,
    AppIssue,
    AppObservationFact,
    ArtifactRef,
    CurrentObservationPointer,
    DiscoverRequest,
    ExportRequest,
    MappingPlan,
    OwnedLayout,
)
from craftreport_gridcraft.workbook import bootstrap, validate_mapping
from test_app_operations import DummyFacade, DummyLease, _make_receipt  # pyright: ignore[reportPrivateUsage]
from test_app_staged_artifact import VerifierFakePage

from craftreport.adapters.report_codecs import (
    prepared_codec,
    quality_codec,
)
from craftreport.application.ports import (
    CommandContext,
    CommandServices,
    GuardLease,
    ReadContext,
    ReadServices,
)
from craftreport.application.service_values import (
    Missing,
)
from craftreport.contracts import (
    Availability,
    EffectDisposition,
    EvidenceStatus,
    ExpectedVersion,
    JsonObject,
    OperationKey,
    Principal,
    ResourceRef,
    ResultReadback,
    StageState,
)
from craftreport.policies.values import (
    CheckId,
    CheckObservation,
    CheckStatus,
    QualityEvaluation,
)
from craftreport.reporting.ports import PreparationResult, ReportFailure
from craftreport.reporting.prepared import PreparedReport
from craftreport.runtime.values import RunPins


@pytest.fixture
def principal() -> Principal:
    return Principal("deployment-1", "user-1", frozenset({"inspect", "change"}))


@pytest.fixture
def cmd_context(principal: Principal) -> CommandContext:
    class DummyEv:
        async def inspect(self, refs: Any) -> Any:
            return tuple(
                EvidenceStatus(ref, Availability.AVAILABLE, StageState.PASSED) for ref in refs
            )

    class DummyRes:
        async def read(self, r: Any) -> Any:
            return Missing()

    class DummyCap:
        async def check(self, req: Any, res: Any) -> Any:
            return None

    class DummyEff:
        async def apply(self, res: Any, chg: Any, g: Any) -> Any:
            return None

    reads = ReadServices(cast(Any, DummyEv()), cast(Any, DummyCap()), cast(Any, DummyRes()))
    services = CommandServices(reads, cast(Any, DummyEff()))
    return CommandContext("op-exp-1", principal, cast(GuardLease, DummyLease()), services)


@pytest.fixture
def read_context(principal: Principal) -> ReadContext:
    reads = ReadServices(cast(Any, None), cast(Any, None), cast(Any, None))
    return ReadContext("op-read-1", principal, reads)


@pytest.fixture
def settings(browser_target: BrowserTarget, tmp_path: Path) -> AppSettings:
    return AppSettings(
        origin=browser_target.origin,
        deployment_id=browser_target.deployment_id,
        context_id=browser_target.context_id,
        principal_id="principal-1",
        artifact_root=str((tmp_path / "artifacts").resolve()),
        destination_ids=("dest-1", "dest-2"),
        archive_digest=browser_target.archive_digest,
        javascript_digest=browser_target.javascript_digest,
        wasm_digest=browser_target.wasm_digest,
        profile_pin=browser_target.profile_pin,
    )


@pytest.fixture
def facts(tmp_path: Path) -> AppFacts:
    return AppFacts(tmp_path / "facts")


@pytest.fixture
def decode_prep(prepared: PreparedReport, quality: QualityEvaluation) -> Any:
    def _decoder(val: JsonObject) -> PreparationResult | ReportFailure:
        return PreparationResult(prepared, quality)

    return _decoder


def _prep_facade(run: RunPins, prepared: PreparedReport, quality: QualityEvaluation) -> DummyFacade:
    receipt = _make_receipt(
        run.prepared_operation_id,
        OperationKey("reports.prepare", "1"),
        run.prepared_result_ref,
        run.prepared_digest,
        run.pack.identity,
        run.pack.version,
        run.snapshot.feed_id,
        str(run.snapshot.producer_version),
        run.snapshot.content_digest,
    )
    val: JsonObject = {
        "prepared": prepared_codec().encode(prepared),
        "quality": quality_codec().encode(quality),
    }
    return DummyFacade(receipt=receipt, readback=ResultReadback(receipt, val))


def _seed_observation(
    facts: AppFacts,
    target: BrowserTarget,
    run: RunPins,
    quality: QualityEvaluation,
    revision: int = 1,
    failed: bool = False,
) -> tuple[CurrentObservationPointer, AppObservationFact]:
    source = quality.findings[0]
    scope = replace(
        source.scope,
        target=ExpectedVersion(ResourceRef("app_document", target.identity.document_id), "1"),
    )
    findings = (
        CheckObservation(
            CheckId.LAYOUT_FIT,
            scope,
            CheckStatus.PASSED,
            source.evidence,
            source.origin,
            "layout_fit_verified",
        ),
        CheckObservation(
            CheckId.TARGET_CONSISTENCY,
            scope,
            CheckStatus.FAILED if failed else CheckStatus.PASSED,
            source.evidence,
            source.origin,
            source.reason_code,
        ),
    )
    target_obs = TargetObservation(
        target,
        run,
        revision,
        "a" * 64,
        "b" * 64,
        "c" * 64,
        findings,
        source.evidence,
    )
    obs_fact = facts.record_observation(
        AppObservationFact(
            "obs-op-1",
            "gridcraft.apply",
            target.deployment_id,
            target,
            run,
            revision,
            "complete",
            observation=target_obs,
            principal_id="principal-1",
        )
    )
    ptr = facts.update_current_index(
        CurrentObservationPointer(
            target.identity.document_id,
            "obs-op-1",
            target,
            run,
            revision,
            "complete",
            obs_fact.content_digest,
        )
    )
    return ptr, obs_fact


def _make_pages(
    target: BrowserTarget, run: RunPins, data: bytes, plan: MappingPlan
) -> tuple[VerifierFakePage, VerifierFakePage]:
    cand_dict = {"name": "report.xlsx", "bytes": list(data)}
    cells = {
        "J1": target.document_marker,
        "J2": run.run_id,
        "K1": target.document_marker,
        "K2": run.run_id,
        "M1": "OUTSIDE-UNCHANGED",
        **{c.address: str(c.value or "") for c in plan.cells},
    }
    live = VerifierFakePage(
        cells, lane={"armed": True, "count": 1, "failed": False, "candidate": cand_dict}, plan=plan
    )
    verifier = VerifierFakePage(cells, plan=plan)
    setattr(verifier, "url", "about:blank")
    return live, verifier


_EXPORT_UNTESTED_REASON = "real released-browser export route not yet evidenced"


def assert_export_untested(discovered: Any) -> None:
    """Interim task 12.4 regression: export is withheld from supported until the journey exists."""
    statuses = cast(dict[str, str], discovered["operations"])
    assert statuses == {
        "gridcraft.discover": "supported",
        "gridcraft.open_report": "supported",
        "gridcraft.apply": "supported",
        "gridcraft.verify": "supported",
        "gridcraft.inspect": "supported",
        "gridcraft.export": "untested",
    }
    reasons = cast(dict[str, str], discovered["operation_reasons"])
    assert set(reasons) == {"gridcraft.export"}
    assert _EXPORT_UNTESTED_REASON in reasons["gridcraft.export"].lower()


def test_discover_export_untested_until_route_evidenced(
    settings: AppSettings, facts: AppFacts, read_context: ReadContext
) -> None:
    ops = AppOperations(
        settings, cast(Any, None), facts, cast(Any, DummyFacade()), lambda _: cast(Any, None)
    )
    discovered = asyncio.run(ops.discover(DiscoverRequest(), read_context))
    assert_export_untested(discovered)


def test_export_admission_destination_unauthorized(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
) -> None:
    _seed_observation(facts, browser_target, run, quality)
    facade = _prep_facade(run, prepared, quality)
    ops = AppOperations(settings, cast(Any, None), facts, cast(Any, facade), decode_prep)
    req = ExportRequest(run, 1, destination_id="unauthorized-dest")
    proposal = asyncio.run(ops.export(req, cmd_context))
    assert isinstance(proposal.result, AppIssue)
    assert proposal.result.code == "unsupported"
    assert proposal.result.location == ("destination", "unauthorized-dest")
    assert proposal.effect is EffectDisposition.NONE


def test_export_admission_revision_conflict(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
) -> None:
    _seed_observation(facts, browser_target, run, quality, revision=1)
    facade = _prep_facade(run, prepared, quality)
    ops = AppOperations(settings, cast(Any, None), facts, cast(Any, facade), decode_prep)
    req = ExportRequest(run, 2, destination_id="dest-1")
    proposal = asyncio.run(ops.export(req, cmd_context))
    assert isinstance(proposal.result, AppIssue)
    assert proposal.result.code == "conflict"
    assert proposal.result.location == ("revision",)


def test_export_admission_release_blocked_on_failing_observation(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
) -> None:
    _seed_observation(facts, browser_target, run, quality, failed=True)
    facade = _prep_facade(run, prepared, quality)
    ops = AppOperations(settings, cast(Any, None), facts, cast(Any, facade), decode_prep)
    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="validated")
    proposal = asyncio.run(ops.export(req, cmd_context))
    assert isinstance(proposal.result, AppIssue)
    assert proposal.result.code == "conflict"
    assert proposal.result.location == ("quality", "release_blocked")
    assert proposal.stages[0].stage == "quality_evaluated"
    assert proposal.stages[0].state is StageState.FAILED


def _make_data_and_pages(
    target: BrowserTarget, run: RunPins, prepared: PreparedReport, quality: QualityEvaluation
) -> tuple[bytes, VerifierFakePage, VerifierFakePage]:
    layout = OwnedLayout(target, run)
    plan = validate_mapping(prepared, quality, layout)
    assert isinstance(plan, MappingPlan)
    data = bootstrap(plan, target.document_marker)
    assert isinstance(data, bytes)
    live, verifier = _make_pages(target, run, data, plan)
    return data, live, verifier


def test_validated_export_does_not_publish_unverified_draft(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
) -> None:
    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    facade = _prep_facade(run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings, driver, facts, cast(Any, facade), decode_prep, page=live, verifier_page=verifier
    )

    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="validated")
    proposal = asyncio.run(ops.export(req, cmd_context))

    assert proposal.effect is EffectDisposition.NONE
    assert isinstance(proposal.result, AppIssue)
    assert proposal.result.location == ("quality", "release_blocked")
    assert not proposal.evidence

    dest_file = Path(settings.artifact_root) / "dest-1.xlsx"
    assert not dest_file.exists()


def test_validated_export_publishes_designated_bytes_when_policy_permits(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    cmd_context: CommandContext,
) -> None:
    import io

    import openpyxl  # pyright: ignore[reportMissingTypeStubs]

    from craftreport.adapters.report_codecs import (
        prepared_identifier,
        validation_scope_identifier,
    )
    from craftreport.policies.values import ReleasePolicy

    pol = ReleasePolicy(tuple(CheckId)[:7], prepared.release_policy.scope_label)
    v_scope = validation_scope_identifier(pol)
    prep_prelim = replace(prepared, release_policy=pol)
    p_digest = prepared_identifier(prep_prelim)
    prep2 = replace(prep_prelim, content_digest=p_digest)
    qual2 = replace(
        quality,
        findings=tuple(
            replace(
                f,
                scope=replace(f.scope, content_digest=p_digest, validation_scope_digest=v_scope),
            )
            for f in quality.findings
        ),
    )
    run2 = replace(run, prepared_digest=p_digest, validation_scope=v_scope)

    _seed_observation(facts, browser_target, run2, qual2)
    _, live, verifier = _make_data_and_pages(browser_target, run2, prep2, qual2)
    facade = _prep_facade(run2, prep2, qual2)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings,
        driver,
        facts,
        cast(Any, facade),
        lambda _: PreparationResult(prep2, qual2),
        page=live,
        verifier_page=verifier,
    )

    req = ExportRequest(run2, 1, destination_id="dest-1", requested_designation="validated")
    proposal = asyncio.run(ops.export(req, cmd_context))
    assert proposal.effect is EffectDisposition.APPLIED
    assert isinstance(proposal.result, ArtifactRef)
    dest_file = Path(settings.artifact_root) / "dest-1.xlsx"
    assert dest_file.is_file()
    wb = cast(Any, openpyxl.load_workbook(io.BytesIO(dest_file.read_bytes()), read_only=True))
    try:
        sh = wb["Report"]
        assert sh["A1"].value == "VALIDATED"
        assert sh["K10"].value == "VALIDATED"
        assert "artifact_consistency: passed" in str(sh["A3"].value)
        assert "artifact_reopen: passed" in str(sh["A3"].value)
    finally:
        wb.close()


def test_draft_export_publishes_verified_draft_and_retains_publication_evidence(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
) -> None:
    import io

    import openpyxl  # pyright: ignore[reportMissingTypeStubs]

    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    facade = _prep_facade(run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings, driver, facts, cast(Any, facade), decode_prep, page=live, verifier_page=verifier
    )

    req = ExportRequest(run, 1, destination_id="dest-2", requested_designation="draft")
    proposal = asyncio.run(ops.export(req, cmd_context))
    assert proposal.effect is EffectDisposition.APPLIED
    assert isinstance(proposal.result, ArtifactRef)
    assert len(proposal.evidence) == 1
    assert proposal.evidence[0].scope == "artifact_publication"
    dest_file = Path(settings.artifact_root) / "dest-2.xlsx"
    assert dest_file.is_file()
    wb = cast(Any, openpyxl.load_workbook(io.BytesIO(dest_file.read_bytes()), read_only=True))
    try:
        sh = wb["Report"]
        assert sh["A1"].value == "DRAFT"
        assert sh["K10"].value == "DRAFT"
        assert "artifact_consistency: passed" in str(sh["A3"].value)
        assert "artifact_reopen: passed" in str(sh["A3"].value)
    finally:
        wb.close()
    pub_fact = facts.read_publication(cmd_context.operation_id)
    assert pub_fact is not None and pub_fact.effect is EffectDisposition.APPLIED


def test_export_destination_collision_without_overwrite(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
) -> None:
    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    facade = _prep_facade(run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings, driver, facts, cast(Any, facade), decode_prep, page=live, verifier_page=verifier
    )

    dest_file = Path(settings.artifact_root) / "dest-1.xlsx"
    dest_file.parent.mkdir(parents=True, exist_ok=True)
    dest_file.write_bytes(b"existing-file")

    req = ExportRequest(
        run, 1, destination_id="dest-1", overwrite=False, requested_designation="draft"
    )
    proposal = asyncio.run(ops.export(req, cmd_context))
    assert isinstance(proposal.result, AppIssue)
    assert proposal.result.code == "conflict"
    assert proposal.result.location == ("destination_exists",)
    assert proposal.effect is EffectDisposition.NONE
    assert dest_file.read_bytes() == b"existing-file"


def test_export_overwrite_expected_digest(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
) -> None:
    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    facade = _prep_facade(run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings, driver, facts, cast(Any, facade), decode_prep, page=live, verifier_page=verifier
    )

    dest_file = Path(settings.artifact_root) / "dest-1.xlsx"
    dest_file.parent.mkdir(parents=True, exist_ok=True)
    existing_bytes = b"existing-payload-bytes"
    dest_file.write_bytes(existing_bytes)
    correct_digest = hashlib.sha256(existing_bytes).hexdigest()

    req_bad = ExportRequest(
        run,
        1,
        destination_id="dest-1",
        overwrite=True,
        expected_digest="0" * 64,
        requested_designation="draft",
    )
    res_bad = asyncio.run(ops.export(req_bad, cmd_context))
    assert isinstance(res_bad.result, AppIssue)
    assert res_bad.result.location == ("expected_digest",)
    assert dest_file.read_bytes() == existing_bytes

    cmd_context_2 = replace(cmd_context, operation_id="op-exp-2")
    req_ok = ExportRequest(
        run,
        1,
        destination_id="dest-1",
        overwrite=True,
        expected_digest=correct_digest,
        requested_designation="draft",
    )
    res_ok = asyncio.run(ops.export(req_ok, cmd_context_2))
    assert res_ok.effect is EffectDisposition.APPLIED
    assert isinstance(res_ok.result, ArtifactRef)
    assert (
        hashlib.sha256(dest_file.read_bytes()).hexdigest() == res_ok.result.candidate.bytes_digest
    )


def test_post_write_failure_retains_unknown_publication_fact(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    facade = _prep_facade(run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings, driver, facts, cast(Any, facade), decode_prep, page=live, verifier_page=verifier
    )

    from craftreport_gridcraft import operations

    def _mock_publish(*_args: Any, **_kwargs: Any) -> AppIssue:
        return AppIssue("unavailable", ("readback_digest",), stage="publish", effect="unknown")

    monkeypatch.setattr(operations, "publish_artifact", _mock_publish)

    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")
    proposal = asyncio.run(ops.export(req, cmd_context))
    assert isinstance(proposal.result, AppIssue)
    assert proposal.result.location == ("readback_digest",)
    assert proposal.effect is EffectDisposition.UNKNOWN
    pub_fact = facts.read_publication(cmd_context.operation_id)
    assert pub_fact is not None and pub_fact.effect is EffectDisposition.UNKNOWN


def _inject_live_faults(
    monkeypatch: pytest.MonkeyPatch,
    driver: BrowserDriver,
    live: VerifierFakePage,
    *,
    fault_call: int | None,
    lost_ack: bool = False,
    stage_fault: AppIssue | BaseException | None = None,
) -> list[int]:
    """Fault the live document on apply call ``fault_call`` (1 = designation, 2 = revert).

    A lost acknowledgement lets the typed input land on the page and then fails; otherwise an
    external edit to the live sentinel makes that apply fail before it types anything.
    ``stage_fault`` is returned or raised by the second (final designated) verifier reopen.
    """
    applies: list[int] = []
    reopens: list[int] = []
    orig_apply, orig_reopen, orig_insert = driver.apply, driver.reopen, live.insert_text

    async def _lost_ack(text: str) -> None:
        before = dict(live.cells)
        await orig_insert(text)
        if live.cells != before:
            raise ConnectionError("input applied but its acknowledgement was lost")

    async def _apply(*args: Any, **kwargs: Any) -> Any:
        applies.append(1)
        if len(applies) == fault_call and lost_ack:
            monkeypatch.setattr(live, "insert_text", _lost_ack)
        elif len(applies) == fault_call:
            live.cells["M1"] = "EXTERNAL-EDIT"
        return await orig_apply(*args, **kwargs)

    async def _reopen(*args: Any, **kwargs: Any) -> Any:
        reopens.append(1)
        if len(reopens) == 2 and isinstance(stage_fault, BaseException):
            raise stage_fault
        if len(reopens) == 2 and stage_fault is not None:
            return stage_fault
        return await orig_reopen(*args, **kwargs)

    monkeypatch.setattr(driver, "apply", _apply)
    monkeypatch.setattr(driver, "reopen", _reopen)
    return applies


_STAGING_FAILED = AppIssue("conflict", ("cells", "A1"), stage="reopen")


@pytest.mark.parametrize(
    ("fault_call", "lost_ack", "stage_fault", "effect", "outcome", "stages", "revision"),
    [
        (2, False, None, EffectDisposition.PARTIAL, "partial", ["mutate"], 2),
        (2, False, _STAGING_FAILED, EffectDisposition.PARTIAL, "partial", ["reopen", "mutate"], 2),
        (2, True, None, EffectDisposition.UNKNOWN, "ambiguous", ["mutate"], 2),
        (1, True, None, EffectDisposition.UNKNOWN, "ambiguous", ["mutate"], 1),
    ],
    ids=[
        "revert_external_edit",
        "staging_and_revert_failed",
        "revert_lost_ack",
        "designation_lost_ack",
    ],
)
def test_failed_designation_or_revert_reports_retained_effect(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    read_context: ReadContext,
    monkeypatch: pytest.MonkeyPatch,
    fault_call: int,
    lost_ack: bool,
    stage_fault: AppIssue | None,
    effect: EffectDisposition,
    outcome: str,
    stages: list[str],
    revision: int,
) -> None:
    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings,
        driver,
        facts,
        cast(Any, _prep_facade(run, prepared, quality)),
        decode_prep,
        page=live,
        verifier_page=verifier,
    )
    original = dict(live.cells)
    applies = _inject_live_faults(
        monkeypatch, driver, live, fault_call=fault_call, lost_ack=lost_ack, stage_fault=stage_fault
    )
    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")
    proposal = asyncio.run(ops.export(req, cmd_context))

    assert len(applies) == fault_call
    assert live.cells != original
    assert isinstance(proposal.result, AppIssue)
    assert proposal.effect is effect
    assert [s.stage for s in proposal.stages] == stages
    assert all(s.state is StageState.FAILED for s in proposal.stages)
    retained = facts.read_observation(cmd_context.operation_id)
    assert retained is not None and retained.outcome == outcome
    assert (retained.subject, retained.principal_id) == ("gridcraft.export", settings.principal_id)
    assert retained.observation is not None and retained.revision == revision
    assert retained.observation.revision == revision
    doc_id = browser_target.identity.document_id
    pointer = facts.read_current_index(doc_id)
    assert pointer is not None
    assert (pointer.operation_id, pointer.outcome, pointer.revision, pointer.fact_digest) == (
        cmd_context.operation_id,
        outcome,
        revision,
        retained.content_digest,
    )
    recovery = asyncio.run(ops.inspect(AppInspectRequest(doc_id), read_context))
    assert (recovery.status, recovery.recovery_required) == (outcome, True)
    assert recovery.latest_observation == retained

    for expected in (1, 2):
        ctx = replace(cmd_context, operation_id=f"op-exp-after-{expected}")
        later = asyncio.run(ops.export(replace(req, expected_version=expected), ctx))
        assert isinstance(later.result, AppIssue)
        assert later.effect is EffectDisposition.NONE
        assert facts.read_publication(ctx.operation_id) is None
    assert len(applies) == fault_call
    assert facts.read_publication(cmd_context.operation_id) is None
    assert not (Path(settings.artifact_root) / "dest-1.xlsx").exists()


@pytest.mark.parametrize("raised", [RuntimeError("verifier crashed"), asyncio.CancelledError()])
@pytest.mark.parametrize("revert_fails", [False, True])
def test_designation_is_reverted_when_staging_raises_or_is_cancelled(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    monkeypatch: pytest.MonkeyPatch,
    raised: BaseException,
    revert_fails: bool,
) -> None:
    ptr, _ = _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings,
        driver,
        facts,
        cast(Any, _prep_facade(run, prepared, quality)),
        decode_prep,
        page=live,
        verifier_page=verifier,
    )
    original = dict(live.cells)
    applies = _inject_live_faults(
        monkeypatch, driver, live, fault_call=2 if revert_fails else None, stage_fault=raised
    )
    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")
    with pytest.raises(type(raised)):
        asyncio.run(ops.export(req, cmd_context))

    assert len(applies) == 2
    retained = facts.read_observation(cmd_context.operation_id)
    pointer = facts.read_current_index(browser_target.identity.document_id)
    if revert_fails:
        assert retained is not None and retained.outcome == "partial"
        assert pointer is not None and pointer.outcome == "partial"
        assert pointer.operation_id == cmd_context.operation_id
    else:
        # The revert succeeded: nothing to retain, and the designation summary is restored.
        assert retained is None and pointer == ptr
        assert live.cells["A3"] == original["A3"]
    assert facts.read_publication(cmd_context.operation_id) is None


def test_failed_ordinary_apply_points_document_at_retained_effect(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    read_context: ReadContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from craftreport_gridcraft.values import ApplyRequest

    _, live, _verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    plan = validate_mapping(prepared, quality, OwnedLayout(browser_target, run))
    assert isinstance(plan, MappingPlan)
    driver = BrowserDriver(settings)
    stale = next(c.address for c in plan.cells if isinstance(c.value, str) and c.value)
    live.cells[stale] = "STALE"
    observed = asyncio.run(driver.observe(browser_target, run, plan, cast(Any, live), 1))
    assert isinstance(observed, TargetObservation)
    prev = facts.record_observation(
        AppObservationFact(
            "obs-op-1",
            "gridcraft.apply",
            browser_target.deployment_id,
            browser_target,
            run,
            1,
            "complete",
            observed,
            principal_id=settings.principal_id,
        )
    )
    doc_id = browser_target.identity.document_id
    facts.update_current_index(
        CurrentObservationPointer(
            doc_id, prev.operation_id, browser_target, run, 1, "complete", prev.content_digest
        )
    )
    ops = AppOperations(
        settings,
        driver,
        facts,
        cast(Any, _prep_facade(run, prepared, quality)),
        decode_prep,
        page=live,
    )
    _inject_live_faults(monkeypatch, driver, live, fault_call=1, lost_ack=True)
    proposal = asyncio.run(ops.apply(ApplyRequest(run, 1), cmd_context))

    assert live.cells[stale] != "STALE"
    assert proposal.effect is EffectDisposition.UNKNOWN
    pointer = facts.read_current_index(doc_id)
    assert pointer is not None
    assert (pointer.operation_id, pointer.outcome) == (cmd_context.operation_id, "ambiguous")
    recovery = asyncio.run(ops.inspect(AppInspectRequest(doc_id), read_context))
    assert (recovery.status, recovery.recovery_required) == ("ambiguous", True)


def _export_ops(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
) -> tuple[AppOperations, BrowserDriver, VerifierFakePage]:
    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings,
        driver,
        facts,
        cast(Any, _prep_facade(run, prepared, quality)),
        decode_prep,
        page=live,
        verifier_page=verifier,
    )
    return ops, driver, live


def _target_consistency(fact: AppObservationFact | None) -> CheckStatus | None:
    obs = fact.observation if fact is not None else None
    found = [f for f in obs.findings if f.check_id is CheckId.TARGET_CONSISTENCY] if obs else []
    return found[0].status if found else None


@pytest.mark.parametrize(
    ("fault_call", "lost_ack", "outcome", "revision"),
    [(2, False, "partial", 2), (1, True, "ambiguous", 1)],
    ids=["failed_revert", "designation_lost_ack"],
)
def test_verify_keeps_retained_effect_until_document_matches_pinned_plan(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    read_context: ReadContext,
    monkeypatch: pytest.MonkeyPatch,
    fault_call: int,
    lost_ack: bool,
    outcome: str,
    revision: int,
) -> None:
    from craftreport_gridcraft.values import VerifyRequest

    ops, driver, live = _export_ops(
        settings, browser_target, run, facts, quality, prepared, decode_prep
    )
    original = dict(live.cells)
    _inject_live_faults(monkeypatch, driver, live, fault_call=fault_call, lost_ack=lost_ack)
    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")
    asyncio.run(ops.export(req, cmd_context))
    doc_id = browser_target.identity.document_id
    effect_pointer = facts.read_current_index(doc_id)
    assert effect_pointer is not None and effect_pointer.outcome == outcome
    # The external sentinel edit is undone, but the designation is still live.
    live.cells["M1"] = original["M1"]
    assert live.cells["A3"] != original["A3"]

    ctx = replace(cmd_context, operation_id="op-verify-1")
    checked = asyncio.run(ops.verify(VerifyRequest(run, revision), ctx))
    assert isinstance(checked.result, AppIssue)
    assert checked.effect is EffectDisposition.NONE
    assert [(s.stage, s.state) for s in checked.stages] == [("verify", StageState.FAILED)]
    assert facts.read_current_index(doc_id) == effect_pointer
    recovery = asyncio.run(ops.inspect(AppInspectRequest(doc_id), read_context))
    assert (recovery.status, recovery.recovery_required) == (outcome, True)
    mismatch = facts.read_observation(ctx.operation_id)
    assert mismatch is not None and mismatch.outcome == "failed"
    assert _target_consistency(mismatch) is CheckStatus.FAILED

    # A genuine recovery restores the pinned document; only a matching observation clears it.
    live.cells.update(original)
    ctx = replace(cmd_context, operation_id="op-verify-2")
    restored = asyncio.run(ops.verify(VerifyRequest(run, revision), ctx))
    assert isinstance(restored.result, AppObservationFact)
    assert restored.effect is EffectDisposition.APPLIED
    assert _target_consistency(restored.result) is CheckStatus.PASSED
    pointer = facts.read_current_index(doc_id)
    assert pointer is not None
    assert (pointer.operation_id, pointer.outcome) == (ctx.operation_id, "complete")
    recovery = asyncio.run(ops.inspect(AppInspectRequest(doc_id), read_context))
    assert (recovery.status, recovery.recovery_required) == ("clean", False)


def test_verify_never_reports_a_differing_document_complete(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    read_context: ReadContext,
) -> None:
    from craftreport_gridcraft.values import VerifyRequest

    ops, _driver, live = _export_ops(
        settings, browser_target, run, facts, quality, prepared, decode_prep
    )
    doc_id = browser_target.identity.document_id
    first = replace(cmd_context, operation_id="op-verify-match")
    matched = asyncio.run(ops.verify(VerifyRequest(run, 1), first))
    assert isinstance(matched.result, AppObservationFact)
    assert _target_consistency(matched.result) is CheckStatus.PASSED
    complete = facts.read_current_index(doc_id)
    assert complete is not None and complete.outcome == "complete"

    owned = next(a for a, v in live.cells.items() if a not in ("J1", "J2", "K1", "K2", "M1") and v)
    live.cells[owned] = "EDITED-OUTSIDE-THE-RUN"
    ctx = replace(cmd_context, operation_id="op-verify-differs")
    checked = asyncio.run(ops.verify(VerifyRequest(run, 1), ctx))
    assert isinstance(checked.result, AppIssue)
    pointer = facts.read_current_index(doc_id)
    assert pointer is not None
    assert (pointer.operation_id, pointer.outcome) == (ctx.operation_id, "failed")
    recovery = asyncio.run(ops.inspect(AppInspectRequest(doc_id), read_context))
    assert (recovery.status, recovery.recovery_required) == ("failed", True)
    assert _target_consistency(facts.read_observation(ctx.operation_id)) is CheckStatus.FAILED


@pytest.mark.parametrize("differs", [True, False], ids=["differs_from_plan", "matches_plan"])
def test_open_report_never_records_a_differing_document_complete(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    monkeypatch: pytest.MonkeyPatch,
    differs: bool,
) -> None:
    """S1: a bootstrap whose observation differs from the pinned plan is a failed bootstrap."""
    from craftreport_gridcraft.values import OpenReportRequest

    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings,
        driver,
        facts,
        cast(Any, _prep_facade(run, prepared, quality)),
        decode_prep,
        page=live,
        verifier_page=verifier,
    )
    orig_open = driver.open_report

    async def _open(*args: Any, **kwargs: Any) -> Any:
        opened = await orig_open(*args, **kwargs)
        if differs:
            owned = next(
                a for a, v in live.cells.items() if a not in ("J1", "J2", "K1", "K2", "M1") and v
            )
            live.cells[owned] = "EDITED-OUTSIDE-THE-RUN"
        return opened

    monkeypatch.setattr(driver, "open_report", _open)
    res = asyncio.run(ops.open_report(OpenReportRequest(run, browser_target), cmd_context))
    pointer = facts.read_current_index(browser_target.identity.document_id)
    if not differs:
        assert isinstance(res.result, AppObservationFact)
        assert res.effect is EffectDisposition.APPLIED
        assert pointer is not None and pointer.outcome == "complete"
        return
    assert isinstance(res.result, AppIssue)
    assert (res.result.code, res.result.location) == ("conflict", ("cells",))
    assert res.effect is not EffectDisposition.APPLIED
    assert [(s.stage, s.state) for s in res.stages] == [("bootstrap", StageState.FAILED)]
    assert pointer is None or pointer.outcome != "complete"
    assert facts.read_observation(cmd_context.operation_id) is None


def test_revert_that_raises_retains_unknown_effect(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    read_context: ReadContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ops, driver, _live = _export_ops(
        settings, browser_target, run, facts, quality, prepared, decode_prep
    )
    applies: list[int] = []
    orig_apply = driver.apply

    async def _apply(*args: Any, **kwargs: Any) -> Any:
        applies.append(1)
        if len(applies) == 2:
            raise ConnectionError("page connection lost during the revert")
        return await orig_apply(*args, **kwargs)

    monkeypatch.setattr(driver, "apply", _apply)
    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")
    with pytest.raises(ConnectionError):
        asyncio.run(ops.export(req, cmd_context))
    _assert_unknown_effect_retained(ops, facts, browser_target, cmd_context, read_context)


def test_cancellation_during_the_revert_retains_unknown_effect(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
    read_context: ReadContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ops, driver, _live = _export_ops(
        settings, browser_target, run, facts, quality, prepared, decode_prep
    )
    applies: list[int] = []
    reopens: list[int] = []
    orig_apply, orig_reopen = driver.apply, driver.reopen

    async def _run() -> None:
        staging, reverting = asyncio.Event(), asyncio.Event()

        async def _reopen(*args: Any, **kwargs: Any) -> Any:
            reopens.append(1)
            if len(reopens) == 2:
                staging.set()
                await asyncio.sleep(3600)
            return await orig_reopen(*args, **kwargs)

        async def _apply(*args: Any, **kwargs: Any) -> Any:
            applies.append(1)
            if len(applies) == 2:
                reverting.set()
                await asyncio.sleep(3600)
            return await orig_apply(*args, **kwargs)

        monkeypatch.setattr(driver, "reopen", _reopen)
        monkeypatch.setattr(driver, "apply", _apply)
        req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")
        task = asyncio.create_task(ops.export(req, cmd_context))
        await staging.wait()
        task.cancel()  # cancelled while staging the designated document
        await reverting.wait()
        task.cancel()  # cancelled again while the revert itself is awaiting
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(_run())
    assert len(applies) == 2
    _assert_unknown_effect_retained(ops, facts, browser_target, cmd_context, read_context)


def _assert_unknown_effect_retained(
    ops: AppOperations,
    facts: AppFacts,
    browser_target: BrowserTarget,
    cmd_context: CommandContext,
    read_context: ReadContext,
) -> None:
    retained = facts.read_observation(cmd_context.operation_id)
    assert retained is not None and retained.outcome == "ambiguous"
    assert retained.observation is not None and retained.revision == 2
    doc_id = browser_target.identity.document_id
    pointer = facts.read_current_index(doc_id)
    assert pointer is not None
    assert (pointer.operation_id, pointer.outcome) == (cmd_context.operation_id, "ambiguous")
    recovery = asyncio.run(ops.inspect(AppInspectRequest(doc_id), read_context))
    assert (recovery.status, recovery.recovery_required) == ("ambiguous", True)
    assert facts.read_publication(cmd_context.operation_id) is None


def _build_composed_execution(
    tmp_path: Path,
    settings: AppSettings,
    run: RunPins,
    facts: AppFacts,
    ops: AppOperations,
) -> tuple[Any, Any, Any, Principal, tuple[ExpectedVersion, ...]]:
    from craftreport_gridcraft.operations import app_operations
    from craftreport_gridcraft.providers import compose_app_providers
    from test_app_providers import (
        DummyUpstreamEffects,
        DummyUpstreamEvidence,
        DummyUpstreamGuard,
        DummyUpstreamResources,
    )

    from craftreport.adapters.canonical import CanonicalFingerprint
    from craftreport.adapters.storage.database import Database
    from craftreport.adapters.storage.journal import DurableJournal
    from craftreport.adapters.storage.results import DurableResults
    from craftreport.adapters.validation import DecodedInvocationLimits
    from craftreport.application import ports
    from craftreport.application.admission import CommandAdmission
    from craftreport.application.dispatch import Inspection, QueryDispatcher
    from craftreport.application.execution import Execution
    from craftreport.application.guards import InvocationGuards
    from craftreport.application.registry import ImmutableOperationRegistry
    from craftreport.application.service_values import ResourceSnapshot
    from craftreport.contracts import CapabilityVersion, Catalog

    pack_id = f"{run.pack.identity}@{run.pack.version}"
    snap_id = f"{run.snapshot.feed_id}:{run.snapshot.producer_version}"
    up_pins = {
        ResourceRef("run", run.run_id): "1",
        ResourceRef("report_pack_source", pack_id): "1",
        ResourceRef("report_pack_artifact_scope", pack_id): "1",
        ResourceRef("snapshot", snap_id): run.snapshot.content_digest,
    }
    up_snaps: dict[ResourceRef, Any] = {
        k: ResourceSnapshot(ExpectedVersion(k, v), {}) for k, v in up_pins.items()
    }
    providers = compose_app_providers(
        upstream_resources=DummyUpstreamResources(up_snaps),
        upstream_guard=DummyUpstreamGuard(),
        upstream_evidence=DummyUpstreamEvidence(),
        upstream_effects=DummyUpstreamEffects(),
        facts=facts,
        settings=settings,
    )
    db = Database(tmp_path / "composed.sqlite3", settings.deployment_id)
    journal, results = DurableJournal(db), DurableResults(db)
    registry = ImmutableOperationRegistry(app_operations(ops))

    class _Allow:
        async def authorize(self, _p: Any, _a: Any) -> Any:
            return ports.AccessAllowed()

    class _Cap:
        async def check(self, _r: Any, _res: Any) -> Any:
            return ports.CapabilitiesSupported(
                (CapabilityVersion("gridcraft.web_reports", "1.0.0"),)
            )

    class _Health:
        async def check(self, _s: Any) -> Any:
            return None

    class _Handoffs:
        def __init__(self) -> None:
            self._items: dict[str, Any] = {}

        async def record(self, h: Any) -> None:
            self._items[h.reference] = h

        async def inspect(self, _p: Any, _o: Any, r: Any) -> Any:
            return self._items.get(r, ports.Missing())

    allow = _Allow()
    reads = ReadServices(providers.evidence, cast(Any, _Cap()), providers.resources)
    guards = InvocationGuards(
        registry,
        cast(Any, allow),
        cast(Any, _Cap()),
        cast(Any, _Health()),
        DecodedInvocationLimits(),
    )
    # Query receipts are read back against the durable journal's deployment identity.
    catalog = Catalog(registry.describe(), (), db.deployment.epoch, db.deployment.retention_profile)
    exec_facade = Execution(
        CommandAdmission(guards, journal, providers.guard, CanonicalFingerprint()),
        QueryDispatcher(guards, journal, reads, results, catalog),
        Inspection(catalog, cast(Any, allow), journal, results, providers.evidence),
        CommandServices(reads, providers.effects),
        cast(Any, _Handoffs()),
    )
    preconditions = (
        *(ExpectedVersion(k, v) for k, v in up_pins.items()),
        ExpectedVersion(ResourceRef("gridcraft_document", run.target.document_id), "1"),
        ExpectedVersion(ResourceRef("gridcraft_artifact", "dest-1"), "absent"),
        ExpectedVersion(ResourceRef("gridcraft_destination", "dest-1"), "absent"),
    )
    user = Principal(
        settings.deployment_id, settings.principal_id, frozenset({"inspect", "change"})
    )
    return exec_facade, providers, allow, user, preconditions


def test_composed_registry_and_providers_verify_export_publication(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
) -> None:
    import json

    import httpx
    import httpx2
    from craftreport_gridcraft.codecs import export_request_codec
    from fastapi import FastAPI
    from mcp import Client
    from mcp.client.streamable_http import streamable_http_client

    from craftreport.adapters.canonical import canonical_bytes
    from craftreport.adapters.transport_wire import TransportWireAdapter
    from craftreport.interfaces.http import rest_router
    from craftreport.interfaces.mcp import mcp_server
    from craftreport.interfaces.principal import AuthenticatedIdentity, PrincipalBoundary

    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    ops = AppOperations(
        settings,
        BrowserDriver(settings),
        facts,
        cast(Any, _prep_facade(run, prepared, quality)),
        decode_prep,
        page=live,
        verifier_page=verifier,
    )
    exec_facade, _prov, allow, user, preconditions = _build_composed_execution(
        tmp_path, settings, run, facts, ops
    )
    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")
    payload = json.loads(canonical_bytes(export_request_codec().encode(req)))
    boundary, creds = PrincipalBoundary.conformance(
        "127.0.0.1",
        settings.deployment_id,
        (AuthenticatedIdentity(user.subject, user.permitted_scopes),),
        allow,
    )
    wire = TransportWireAdapter()
    app = FastAPI()
    app.include_router(rest_router(exec_facade, boundary, lambda: True, "epoch-1", wire))
    server = mcp_server(exec_facade, boundary, wire)
    mcp_app = server.streamable_http_app(json_response=True, stateless_http=True)

    async def _run() -> None:
        env = {
            "operation": "gridcraft.export",
            "contract_version": "1",
            "payload": payload,
            "correlation_id": "corr-exp-1",
            "retry_key": "retry-exp-1",
            "expected_versions": [
                {
                    "resource": {"kind": p.resource.kind, "identity": p.resource.identity},
                    "version": p.version,
                }
                for p in preconditions
            ],
        }
        headers = {"Authorization": f"Bearer {creds[0].token}"}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test", headers=headers
        ) as client:
            # The composed host uses the kernel's default execution response
            # window. The multi-stage export pipeline (document bootstrap and
            # verifier reopen) exceeds it, so an ordinary caller receives the
            # accepted/pending receipt (202) and follows the designed
            # inspect/poll pattern until the command reaches a terminal state.
            resp = await client.post("/v1/invoke", json=env)
            assert resp.status_code in (200, 202), resp.text
            receipt = resp.json()
            assert receipt["state"] in ("pending", "complete")
            operation_id = receipt["operation_id"]
            completed = receipt
            for _ in range(120):
                if completed["state"] == "complete":
                    break
                await asyncio.sleep(0.25)
                poll = await client.get(f"/v1/operations/{operation_id}")
                assert poll.status_code in (200, 202), poll.text
                completed = poll.json()
            assert completed["state"] == "complete", completed
            assert completed["operation_id"] == operation_id
            assert [s["stage"] for s in completed["stages"]] == [
                "prepared",
                "capture",
                "stage",
                "inspect",
                "reopen",
                "quality_evaluated",
                "publish",
            ]
            assert len(completed["evidence"][0]["resource_versions"]) == 7
            retry_resp = await client.post("/v1/invoke", json=env)
            assert retry_resp.status_code == 200 and retry_resp.json() == completed
            res_resp = await client.get(f"/v1/operations/{operation_id}/result")
            assert res_resp.status_code == 200
            assert res_resp.json()["value"]["destination_id"] == "dest-1"
        async with (
            server.session_manager.run(),
            httpx2.AsyncClient(
                transport=httpx2.ASGITransport(app=mcp_app), headers=headers
            ) as http,
            Client(streamable_http_client("http://127.0.0.1:8000/mcp", http_client=http)) as mcp_c,
        ):
            mcp_res = await mcp_c.call_tool("craftreport.result.v1", {"operation_id": operation_id})
            assert not mcp_res.is_error and mcp_res.structured_content is not None
            assert mcp_res.structured_content["value"]["destination_id"] == "dest-1"

    asyncio.run(_run())


def test_composed_rest_and_mcp_discovery_withhold_export_support(
    tmp_path: Path,
    settings: AppSettings,
    run: RunPins,
    facts: AppFacts,
    decode_prep: Any,
) -> None:
    import httpx
    import httpx2
    from fastapi import FastAPI
    from mcp import Client
    from mcp.client.streamable_http import streamable_http_client

    from craftreport.adapters.transport_wire import TransportWireAdapter
    from craftreport.interfaces.http import rest_router
    from craftreport.interfaces.mcp import mcp_server
    from craftreport.interfaces.principal import AuthenticatedIdentity, PrincipalBoundary

    ops = AppOperations(
        settings, BrowserDriver(settings), facts, cast(Any, DummyFacade()), decode_prep
    )
    exec_facade, _prov, allow, user, _pre = _build_composed_execution(
        tmp_path, settings, run, facts, ops
    )
    boundary, creds = PrincipalBoundary.conformance(
        "127.0.0.1",
        settings.deployment_id,
        (AuthenticatedIdentity(user.subject, user.permitted_scopes),),
        allow,
    )
    wire = TransportWireAdapter()
    app = FastAPI()
    app.include_router(rest_router(exec_facade, boundary, lambda: True, "epoch-1", wire))
    server = mcp_server(exec_facade, boundary, wire)
    mcp_app = server.streamable_http_app(json_response=True, stateless_http=True)
    headers = {"Authorization": f"Bearer {creds[0].token}"}

    def _envelope(correlation: str) -> JsonObject:
        return {
            "operation": "gridcraft.discover",
            "contract_version": "1",
            "payload": {},
            "correlation_id": correlation,
            "retry_key": None,
            "expected_versions": [],
        }

    async def _run() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test", headers=headers
        ) as client:
            catalog = (await client.get("/v1/catalog")).json()
            assert "gridcraft.export" in {op["key"]["name"] for op in catalog["operations"]}
            receipt = await client.post("/v1/invoke", json=_envelope("corr-discover-rest"))
            assert receipt.status_code == 200, receipt.text
            assert receipt.json()["state"] == "complete"
            rest = await client.get(f"/v1/operations/{receipt.json()['operation_id']}/result")
            assert rest.status_code == 200, rest.text
            assert_export_untested(rest.json()["value"])
        async with (
            server.session_manager.run(),
            httpx2.AsyncClient(
                transport=httpx2.ASGITransport(app=mcp_app), headers=headers
            ) as http,
            Client(streamable_http_client("http://127.0.0.1:8000/mcp", http_client=http)) as mcp_c,
        ):
            tools = {tool.name for tool in (await mcp_c.list_tools()).tools}
            assert {"gridcraft.discover.v1", "gridcraft.export.v1"} <= tools
            invoked = await mcp_c.call_tool(
                "gridcraft.discover.v1", dict(_envelope("corr-discover-mcp"))
            )
            assert not invoked.is_error and invoked.structured_content is not None
            assert invoked.structured_content["state"] == "complete"
            read = await mcp_c.call_tool(
                "craftreport.result.v1",
                {"operation_id": invoked.structured_content["operation_id"]},
            )
            assert not read.is_error and read.structured_content is not None
            assert_export_untested(read.structured_content["value"])

    asyncio.run(_run())


@pytest.mark.parametrize(
    ("fault_call", "lost_ack", "state", "effect", "recovery"),
    [
        (2, False, "partial", "partial", "inspect"),
        (2, True, "ambiguous", "unknown", "reconcile"),
        (1, True, "ambiguous", "unknown", "reconcile"),
    ],
    ids=["revert_external_edit", "revert_lost_ack", "designation_lost_ack"],
)
def test_composed_designation_effect_advises_recovery_never_retry(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    monkeypatch: pytest.MonkeyPatch,
    fault_call: int,
    lost_ack: bool,
    state: str,
    effect: str,
    recovery: str,
) -> None:
    import json

    import httpx
    from craftreport_gridcraft.codecs import export_request_codec
    from fastapi import FastAPI

    from craftreport.adapters.canonical import canonical_bytes
    from craftreport.adapters.transport_wire import TransportWireAdapter
    from craftreport.interfaces.http import rest_router
    from craftreport.interfaces.principal import AuthenticatedIdentity, PrincipalBoundary

    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings,
        driver,
        facts,
        cast(Any, _prep_facade(run, prepared, quality)),
        decode_prep,
        page=live,
        verifier_page=verifier,
    )
    applies = _inject_live_faults(
        monkeypatch, driver, live, fault_call=fault_call, lost_ack=lost_ack
    )
    exec_facade, _prov, allow, user, preconditions = _build_composed_execution(
        tmp_path, settings, run, facts, ops
    )
    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")
    boundary, creds = PrincipalBoundary.conformance(
        "127.0.0.1",
        settings.deployment_id,
        (AuthenticatedIdentity(user.subject, user.permitted_scopes),),
        allow,
    )
    app = FastAPI()
    app.include_router(
        rest_router(exec_facade, boundary, lambda: True, "epoch-1", TransportWireAdapter())
    )
    env = {
        "operation": "gridcraft.export",
        "contract_version": "1",
        "payload": json.loads(canonical_bytes(export_request_codec().encode(req))),
        "correlation_id": f"corr-effect-{fault_call}",
        "retry_key": f"retry-effect-{fault_call}",
        "expected_versions": [
            {
                "resource": {"kind": p.resource.kind, "identity": p.resource.identity},
                "version": p.version,
            }
            for p in preconditions
        ],
    }

    async def _run() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
            headers={"Authorization": f"Bearer {creds[0].token}"},
        ) as client:
            resp = await client.post("/v1/invoke", json=env)
            assert resp.status_code in (200, 202), resp.text
            receipt = resp.json()
            for _ in range(120):
                if receipt["state"] not in ("accepted", "pending", "running"):
                    break
                await asyncio.sleep(0.25)
                receipt = (await client.get(f"/v1/operations/{receipt['operation_id']}")).json()
            assert receipt["state"] == state, receipt
            advice = {(d["stage"], d["code"], d["recovery"]) for d in receipt["diagnostics"]}
            assert ("effect", f"effect_{effect}", recovery) in advice
            assert all(item[2] != "retry" for item in advice), advice
            applied = len(applies)
            retry = await client.post("/v1/invoke", json=env)
            assert retry.status_code == 200 and retry.json() == receipt
            assert len(applies) == applied == fault_call

    asyncio.run(_run())


def test_export_holds_document_lane_across_designation_and_revert(
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    facts: AppFacts,
    quality: QualityEvaluation,
    prepared: PreparedReport,
    decode_prep: Any,
    cmd_context: CommandContext,
) -> None:
    _seed_observation(facts, browser_target, run, quality)
    _, live, verifier = _make_data_and_pages(browser_target, run, prepared, quality)
    driver = BrowserDriver(settings)
    ops = AppOperations(
        settings,
        driver,
        facts,
        cast(Any, _prep_facade(run, prepared, quality)),
        decode_prep,
        page=live,
        verifier_page=verifier,
    )
    req = ExportRequest(run, 1, destination_id="dest-1", requested_designation="draft")

    async def _run() -> None:
        observed_a1: list[str] = []
        orig_reopen = driver.reopen

        async def _hook_reopen(*args: Any, **kwargs: Any) -> Any:
            async def _competing_observer() -> None:
                async with driver._lane(run.target.document_id):  # pyright: ignore[reportPrivateUsage]
                    observed_a1.append(live.cells.get("A1", ""))

            task = asyncio.create_task(_competing_observer())
            await asyncio.sleep(0.01)
            assert observed_a1 == []
            res = await orig_reopen(*args, **kwargs)
            return res, task

        reopen_tasks: list[asyncio.Task[None]] = []

        async def _wrapped_reopen(*args: Any, **kwargs: Any) -> Any:
            res, task = await _hook_reopen(*args, **kwargs)
            reopen_tasks.append(task)
            return res

        driver.reopen = _wrapped_reopen  # type: ignore[method-assign]
        proposal = await ops.export(req, cmd_context)
        for t in reopen_tasks:
            await t
        assert isinstance(proposal.result, ArtifactRef)
        assert observed_a1 and all(v == "DRAFT" for v in observed_a1)

    asyncio.run(_run())
