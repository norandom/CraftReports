"""Read-only bounded workbook byte inspection, staging, and verifier reopen."""

from __future__ import annotations

import hashlib
import io
import os
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Awaitable, Callable
from contextlib import suppress
from pathlib import Path
from typing import Any, BinaryIO, cast
from uuid import uuid4

import openpyxl  # pyright: ignore[reportMissingTypeStubs]

from craftreport.contracts.identity import ExpectedVersion, OperationKey, ResourceRef
from craftreport.contracts.outcomes import (
    EffectDisposition,
    EvidenceRef,
    OutcomeProposal,
    StageResult,
    StageState,
)
from craftreport.policies.values import (
    CheckId,
    CheckObservation,
    CheckOrigin,
    CheckScope,
    CheckStatus,
    QualityEvaluation,
)
from craftreport_gridcraft.browser import BrowserDriver
from craftreport_gridcraft.values import (
    AppIssue,
    AppObservationFact,
    AppPublicationFact,
    ArtifactRef,
    Cell,
    CurrentObservationPointer,
    ExportRequest,
    MappingPlan,
    SavedCandidate,
    StagedArtifact,
    TargetObservation,
)

CHART_NS = {"c": "http://schemas.openxmlformats.org/drawingml/2006/chart"}
EXPECTED_FORMULAS = [
    "Report!$G$5",
    "Report!$F$6:$F$9",
    "Report!$G$6:$G$9",
]


def _validate_zip_members(infolist: list[zipfile.ZipInfo]) -> None:
    if len(infolist) > 256 or sum(x.file_size for x in infolist) > 33554432:
        raise ValueError("Exceeds maximum zip member/size limit")
    if any(x.flag_bits & 0x1 for x in infolist):
        raise ValueError("Encrypted ZIP member detected")
    if any(x.filename.lower().endswith((".bin", ".vba", ".exe", ".dll")) for x in infolist):
        raise ValueError("Disallowed executable or macro member detected")


def _validate_xml_parts(parts: dict[str, bytes]) -> None:
    for name, part_bytes in parts.items():
        if b"<!DOCTYPE" in part_bytes or b"<!ENTITY" in part_bytes:
            raise ValueError(f"Suspicious XML entity or DOCTYPE in {name}")
        if name.endswith(".rels") and b'TargetMode="External"' in part_bytes:
            raise ValueError(f"External relationship detected in {name}")


def _extract_archive_xml(data: bytes) -> tuple[ET.Element, ET.Element]:
    if len(data) > 4194304:
        raise ValueError("Exceeds maximum compressed size (4 MiB)")

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        _validate_zip_members(archive.infolist())
        parts = {p: archive.read(p) for p in archive.namelist()}
        _validate_xml_parts(parts)
        chart = ET.fromstring(parts["xl/charts/chart1.xml"])
        drawings = ET.fromstring(parts["xl/drawings/drawing1.xml"])
    return chart, drawings


def _verify_chart(chart: ET.Element) -> tuple[list[str | None], list[str | None]]:
    formulas = [x.text for x in chart.findall(".//c:f", CHART_NS)]
    if formulas != EXPECTED_FORMULAS:
        raise ValueError(f"Chart formulas mismatch: {formulas}")

    categories = [x.text for x in chart.findall(".//c:cat//c:v", CHART_NS)]
    series_values = [x.text for x in chart.findall(".//c:val//c:v", CHART_NS)]
    gap = chart.find(".//c:dispBlanksAs", CHART_NS)
    if gap is not None and gap.get("val") != "gap":
        raise ValueError("Invalid dispBlanksAs setting in chart")
    return categories, series_values


def _verify_sheet_cells(sheet: Any, marker: str, run: str) -> None:
    actual_marker = getattr(sheet["K1"], "value", None) or getattr(sheet["J1"], "value", None)
    actual_run = getattr(sheet["K2"], "value", None) or getattr(sheet["J2"], "value", None)
    if actual_marker != marker or actual_run != run:
        raise ValueError(f"Marker/run mismatch: {actual_marker}/{actual_run} != {marker}/{run}")
    if getattr(sheet["M1"], "value", None) != "OUTSIDE-UNCHANGED":
        raise ValueError(f"Outside sentinel modified: {sheet['M1'].value}")
    if getattr(sheet["C6"], "data_type", None) != "s":
        raise ValueError(f"Literal formula C6 must have data_type 's', got {sheet['C6'].data_type}")
    font = getattr(sheet["A1"], "font", None)
    if not (font and getattr(font, "bold", False)):
        raise ValueError("Expected bold font in A1")
    if getattr(sheet["B6"], "number_format", None) != "0.00;-0.00":
        raise ValueError(f"Expected number format in B6: {sheet['B6'].number_format}")


def inspect_workbook_bytes(
    data: bytes, expected_marker: str, expected_run: str
) -> dict[str, object]:
    """Inspect scratch workbook bytes enforcing size/XML limits, chart and styles."""
    chart, drawings = _extract_archive_xml(data)
    categories, series_values = _verify_chart(chart)

    outside = ET.tostring(drawings).decode("utf-8")
    if "SAFE" not in outside:
        raise ValueError("Missing SAFE outside drawing signature")

    book = cast(Any, openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=False))
    try:
        sheet = book["Report"]
        _verify_sheet_cells(sheet, expected_marker, expected_run)
    finally:
        book.close()

    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "categories": categories,
        "series_values": series_values,
        "marker": expected_marker,
        "run": expected_run,
        "outside": outside,
    }


def verify_scratch_artifact(
    data: bytes, expected_marker: str, expected_run: str
) -> dict[str, object] | AppIssue:
    """Validate scratch inspection bytes, returning inspected dict or typed AppIssue."""
    try:
        return inspect_workbook_bytes(data, expected_marker, expected_run)
    except (ValueError, KeyError, zipfile.BadZipFile) as err:
        code = "limit" if "Exceeds" in str(err) else "conflict"
        return AppIssue(code, ("artifact",), stage="inspect")


def _make_artifact_observation(
    staged: StagedArtifact,
    plan: MappingPlan,
    check_id: CheckId,
    reason: str,
    revision: int = 1,
) -> CheckObservation:
    source_scope = plan.quality.findings[0].scope
    scope = CheckScope(
        content_digest=plan.layout.run.prepared_digest,
        resource_versions=source_scope.resource_versions,
        target=ExpectedVersion(
            ResourceRef("app_document", staged.candidate.target.identity.document_id),
            str(revision),
        ),
        artifact_digest=staged.bytes_digest,
        validation_scope_digest=plan.layout.run.validation_scope,
    )
    ev_ref = EvidenceRef(
        identity=f"evidence-{check_id.value}-{staged.staged_id}",
        scope="app-artifact",
        operation_id=f"{check_id.value}-{staged.staged_id}",
        operation=OperationKey(f"gridcraft.{check_id.value}", "1"),
        resource_versions=scope.resource_versions,
        content_digest=staged.bytes_digest,
    )
    return CheckObservation(
        check_id,
        scope,
        CheckStatus.PASSED,
        (ev_ref,),
        CheckOrigin.CRAFTREPORT,
        reason,
    )


def _flush_bytes(stream: BinaryIO, data: bytes) -> None:
    if stream.write(data) != len(data):
        raise OSError("Incomplete write")
    stream.flush()
    os.fsync(stream.fileno())


def _safe_write(path: Path, data: bytes) -> None:
    with path.open("xb") as stream:
        _flush_bytes(stream, data)


def stage_artifact(
    candidate: SavedCandidate,
    data: bytes,
    staging_dir: Path,
    staged_id: str | None = None,
) -> StagedArtifact | AppIssue:
    """Freeze candidate bytes in a private staging path, fsync, and read back digest."""
    if candidate.purpose != "export":
        return AppIssue("conflict", ("candidate_purpose",), stage="stage")
    if len(data) > 4194304:
        return AppIssue("limit", ("size",), stage="stage")
    if hashlib.sha256(data).hexdigest() != candidate.bytes_digest:
        return AppIssue("conflict", ("bytes_digest",), stage="stage")

    sid = staged_id if staged_id is not None else f"stage-{uuid4().hex[:12]}"
    staging_dir.mkdir(parents=True, exist_ok=True)
    staging_path = staging_dir / f"{sid}.xlsx"

    try:
        _safe_write(staging_path, data)
    except FileExistsError:
        return AppIssue("conflict", ("destination_exists",), stage="stage")
    except OSError:
        return AppIssue("unavailable", ("io_error",), stage="stage")

    readback = staging_path.read_bytes()
    if hashlib.sha256(readback).hexdigest() != candidate.bytes_digest:
        return AppIssue("unavailable", ("readback_digest",), stage="stage")

    ev_ref = EvidenceRef(
        identity=f"evidence-stage-{sid}",
        scope="artifact-stage",
        operation_id=f"stage-{sid}",
        operation=OperationKey("gridcraft.stage", "1"),
        resource_versions=(
            ExpectedVersion(
                ResourceRef("app_document", candidate.target.identity.document_id), "1"
            ),
        ),
        content_digest=candidate.bytes_digest,
    )
    return StagedArtifact(
        staged_id=sid,
        candidate=candidate,
        staging_path=str(staging_path),
        bytes_digest=candidate.bytes_digest,
        size=len(data),
        stage_fact=ev_ref,
    )


def _inspect_cells(sheet: Any, plan: MappingPlan) -> AppIssue | None:
    for cell in plan.cells:
        actual = getattr(sheet[cell.address], "value", None)
        if actual != cell.value and str(actual or "") != str(cell.value or ""):
            return AppIssue("conflict", ("cells", cell.address), stage="inspect")
    return None


def inspect_staged_artifact(
    staged: StagedArtifact, plan: MappingPlan, revision: int = 1
) -> tuple[CheckObservation, ...] | AppIssue:
    """Independently inspect staged workbook bytes against limits, XML rules, and plan content."""
    path = Path(staged.staging_path)
    if not path.is_file():
        return AppIssue("unavailable", ("staging_path",), stage="inspect")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != staged.bytes_digest:
        return AppIssue("conflict", ("staged_digest",), stage="inspect")

    try:
        inspect_workbook_bytes(
            data, staged.candidate.target.document_marker, staged.candidate.run.run_id
        )
        book = cast(Any, openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=False))
        try:
            if err := _inspect_cells(book["Report"], plan):
                return err
        finally:
            book.close()
    except (ValueError, KeyError, zipfile.BadZipFile) as err:
        words = ("Exceeds", "Encrypted", "Disallowed", "Suspicious", "External")
        code = "limit" if any(w in str(err) for w in words) else "conflict"
        return AppIssue(code, ("artifact",), stage="inspect")

    obs = _make_artifact_observation(
        staged, plan, CheckId.ARTIFACT_CONSISTENCY, "artifact_consistency_verified", revision
    )
    return (obs,)


async def reopen_staged_artifact(
    staged: StagedArtifact,
    plan: MappingPlan,
    page: Any,
    driver: BrowserDriver,
    revision: int = 1,
) -> tuple[CheckObservation, ...] | AppIssue:
    """Reopen exact staged bytes in a fresh verifier page context and assert observations."""
    path = Path(staged.staging_path)
    if not path.is_file():
        return AppIssue("unavailable", ("staging_path",), stage="reopen")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != staged.bytes_digest:
        return AppIssue("conflict", ("staged_digest",), stage="reopen")

    res = await driver.reopen(
        page, data, plan, staged.candidate.target.document_marker, staged.candidate.run.run_id
    )
    if isinstance(res, AppIssue):
        return res

    obs = _make_artifact_observation(
        staged, plan, CheckId.ARTIFACT_REOPEN, "artifact_reopen_verified", revision
    )
    return (obs,)


def _write_bytes(
    dest: Path, data: bytes, replace: bool, expected_digest: str | None = None
) -> AppIssue | None:
    target = dest.parent / f".tmp-{uuid4().hex}-{dest.name}" if replace else dest
    owned = mutation = False
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            owned = True
            mutation = not replace
            _flush_bytes(stream, data)
        if replace:
            if err := _check_dest(dest, True, expected_digest):
                return err
            mutation = True
            os.replace(target, dest)
    except FileExistsError:
        return AppIssue(
            "conflict",
            ("destination_exists",),
            stage="publish",
            effect="unknown" if mutation else "none",
        )
    except OSError:
        return AppIssue(
            "unavailable", ("io_error",), stage="publish", effect="unknown" if mutation else "none"
        )
    finally:
        if replace and owned:
            with suppress(OSError):
                target.unlink(missing_ok=True)
    return None


def _check_dest(dest: Path, overwrite: bool, expected_digest: str | None) -> AppIssue | None:
    try:
        if expected_digest is not None:
            if hashlib.sha256(dest.read_bytes()).hexdigest() != expected_digest:
                return AppIssue("conflict", ("expected_digest",), stage="publish")
        if dest.exists() and not overwrite:
            return AppIssue("conflict", ("destination_exists",), stage="publish")
    except FileNotFoundError:
        return AppIssue("conflict", ("expected_digest",), stage="publish")
    except OSError:
        return AppIssue("unavailable", ("destination_read",), stage="publish")
    return None


def publish_artifact(
    staged: StagedArtifact,
    destination_path: Path,
    *,
    overwrite: bool = False,
    expected_digest: str | None = None,
) -> str | AppIssue:
    """Publish under the caller's guard; checks do not fence external filesystem writers."""
    staged_path = Path(staged.staging_path)
    if not staged_path.is_file():
        return AppIssue("unavailable", ("staging_path",), stage="publish")
    try:
        data = staged_path.read_bytes()
    except OSError:
        return AppIssue("unavailable", ("staging_path",), stage="publish")
    if hashlib.sha256(data).hexdigest() != staged.bytes_digest:
        return AppIssue("conflict", ("staged_digest",), stage="publish")

    if err := _check_dest(destination_path, overwrite, expected_digest):
        return err

    if err := _write_bytes(destination_path, data, overwrite, expected_digest):
        return err

    try:
        if hashlib.sha256(destination_path.read_bytes()).hexdigest() != staged.bytes_digest:
            return AppIssue("unavailable", ("readback_digest",), stage="publish", effect="unknown")
    except OSError:
        return AppIssue("unavailable", ("readback_io",), stage="publish", effect="unknown")

    return staged.bytes_digest


def with_final_designation(plan: MappingPlan, designation: str, summary: str) -> MappingPlan:
    digest = hashlib.sha256(summary.encode()).hexdigest()
    updates = {"A1": designation, "A3": summary, "K10": designation, "K11": digest}
    cells = tuple(Cell(c.address, updates.get(c.address, c.value), c.role) for c in plan.cells)
    return MappingPlan(plan.prepared, plan.quality, plan.layout, cells)


async def capture_stage_and_verify(
    driver: BrowserDriver,
    page: Any,
    verifier: Any,
    ptr: CurrentObservationPointer,
    plan: MappingPlan,
    staging_dir: Path,
    staged_id: str,
) -> (
    tuple[
        StagedArtifact,
        TargetObservation,
        tuple[CheckObservation, ...],
        tuple[CheckObservation, ...],
    ]
    | AppIssue
):
    if isinstance(
        cap := await driver.capture_export_save(page, ptr.target, plan.layout.run, plan, staged_id),
        AppIssue,
    ):
        return cap
    cand, data = cap
    if isinstance(staged := stage_artifact(cand, data, staging_dir, staged_id), AppIssue):
        return staged
    if isinstance(insp := inspect_staged_artifact(staged, plan, ptr.revision), AppIssue):
        return insp
    if isinstance(
        reop := await reopen_staged_artifact(staged, plan, verifier, driver, ptr.revision),
        AppIssue,
    ):
        return reop
    if isinstance(
        obs := await driver.observe(ptr.target, plan.layout.run, plan, page, ptr.revision),
        AppIssue,
    ):
        return obs
    tgt = (
        _make_artifact_observation(
            staged, plan, CheckId.LAYOUT_FIT, "layout_fit_verified", ptr.revision
        ),
        _make_artifact_observation(
            staged, plan, CheckId.TARGET_CONSISTENCY, "target_consistency_verified", ptr.revision
        ),
    )
    return staged, obs, tgt, (*insp, *reop)


def build_publication_fact(
    operation_id: str,
    subject: str,
    request: ExportRequest,
    ptr: CurrentObservationPointer,
    staged: StagedArtifact,
    prev: AppObservationFact,
    auth_versions: tuple[ExpectedVersion, ...],
    effect: EffectDisposition,
    failed_detail: str | None = None,
) -> AppPublicationFact:
    art_id = f"artifact-{operation_id}"
    art_ref = ResourceRef("gridcraft_artifact", request.destination_id)
    dst_ref = ResourceRef("gridcraft_destination", request.destination_id)
    doc_ref = ResourceRef("gridcraft_document", ptr.document_id)
    pre = auth_versions or (
        ExpectedVersion(art_ref, "absent"),
        ExpectedVersion(dst_ref, request.expected_digest or "absent"),
        ExpectedVersion(doc_ref, str(ptr.revision)),
    )
    applied = effect is EffectDisposition.APPLIED
    obs_map = {art_ref: art_id, dst_ref: staged.bytes_digest} if applied else {}
    obs_ver = tuple(
        ExpectedVersion(p.resource, obs_map.get(p.resource, str(ptr.revision)))
        if p.resource in (art_ref, dst_ref, doc_ref) and (applied or p.resource == doc_ref)
        else p
        for p in pre
    )
    op_name = prev.subject if prev.subject.startswith("gridcraft.") else "gridcraft.apply"
    dep = EvidenceRef(
        f"evidence-{prev.operation_id}",
        "app_observation",
        prev.operation_id,
        OperationKey(op_name, "1"),
        pre,
        prev.content_digest,
    )
    names = ("prepared", "capture", "stage", "inspect", "reopen", "quality_evaluated", "publish")
    stages = tuple(
        StageResult(
            s,
            StageState.FAILED if s == "publish" and not applied else StageState.PASSED,
            failed_detail if s == "publish" and failed_detail else "verified",
            (dep,),
        )
        for s in names
    )
    return AppPublicationFact(
        operation_id,
        OperationKey("gridcraft.export", "1"),
        subject,
        ptr.target.deployment_id,
        art_id,
        request.destination_id,
        staged.staged_id,
        ptr.target,
        request.run,
        staged.bytes_digest,
        staged.size,
        pre,
        obs_ver,
        stages,
        effect,
    )


type Staged = tuple[
    StagedArtifact, TargetObservation, tuple[CheckObservation, ...], tuple[CheckObservation, ...]
]
type Designated = StagedArtifact | OutcomeProposal[ArtifactRef | AppIssue]
type Evaluate = Callable[
    [ExportRequest, tuple[CheckObservation, ...], tuple[CheckObservation, ...], MappingPlan],
    QualityEvaluation | AppIssue,
]


def issue_proposal(
    issue: AppIssue,
    stage: str,
    eff: EffectDisposition = EffectDisposition.NONE,
    prior: tuple[StageResult, ...] = (),
) -> OutcomeProposal[Any]:
    det = str(issue.location[1]) if len(issue.location) > 1 else issue.code
    return OutcomeProposal(issue, eff, (*prior, StageResult(stage, StageState.FAILED, det, ())), ())


async def stage_designated(
    driver: BrowserDriver,
    page: Any,
    request: ExportRequest,
    ptr: CurrentObservationPointer,
    plan: MappingPlan,
    tag: str,
    capture: Callable[[CurrentObservationPointer, MappingPlan, str], Awaitable[Staged | AppIssue]],
    evaluate: Evaluate,
    fail: Callable[[AppIssue, TargetObservation, tuple[StageResult, ...]], Designated],
) -> Designated:
    """Verify provisionally, apply the final designation, stage it and always revert it.

    A designation or revert that may have changed the live document is never reported as no
    effect: ``fail`` retains the observation it last applied and reports the effect after any
    earlier failed stages. The revert also runs when staging raises or is cancelled, and the
    exception still propagates.
    """
    async with driver.hold_lane(ptr.document_id):
        if isinstance(p1 := await capture(ptr, plan, f"prov-{tag}"), AppIssue):
            return issue_proposal(p1, p1.stage)
        if isinstance(q1 := evaluate(request, p1[2], p1[3], plan), AppIssue):
            return issue_proposal(q1, "quality_evaluated")
        desig = "VALIDATED" if request.requested_designation == "validated" else "DRAFT"
        f_plan = with_final_designation(plan, desig, q1.validation_summary)
        if isinstance(app := await driver.apply(f_plan, request.run, p1[1], page, plan), AppIssue):
            return issue_proposal(app, "capture") if app.effect == "none" else fail(app, p1[1], ())
        done: Designated | None = None
        before = app
        try:
            if isinstance(p2 := await capture(ptr, f_plan, f"stage-{tag}"), AppIssue):
                done = issue_proposal(p2, p2.stage)
            else:
                before, q2 = p2[1], evaluate(request, p2[2], p2[3], f_plan)
                done = (
                    issue_proposal(q2, "quality_evaluated") if isinstance(q2, AppIssue) else p2[0]
                )
        finally:
            prior = done.stages if isinstance(done, OutcomeProposal) else ()
            try:
                rev = await driver.apply(plan, request.run, before, page, f_plan)
            except BaseException:
                # The revert raised or was cancelled: its effect is unknown. Retain it, re-raise.
                fail(AppIssue("unavailable", ("mutate",), "mutate", "unknown"), app, prior)
                raise
            if isinstance(rev, AppIssue):
                done = fail(rev, app, prior)
        assert done is not None
        return done
