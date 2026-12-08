"""App operations: discover, open_report, apply, verify, inspect, and export."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

from craftreport.application.ports import CommandContext, Facade, ReadContext
from craftreport.application.registry import (
    BoundOperation,
    Codec,
    CommandBehavior,
    OperationBinding,
    QueryBehavior,
)
from craftreport.application.service_values import DiagnosticPolicy, GuardCurrent, ResourceSnapshot
from craftreport.contracts import (
    Availability,
    EffectDisposition,
    EvidencePolicy,
    EvidenceRef,
    ExpectedVersion,
    JsonObject,
    OperationDescriptor,
    OperationKey,
    OperationKind,
    OperationLimits,
    OutcomeProposal,
    RecoveryDisposition,
    ResourceRef,
    StageResult,
    StageState,
)
from craftreport.contracts.values import freeze_object
from craftreport.policies.evaluate import evaluate
from craftreport.policies.values import (
    CheckId,
    CheckObservation,
    CheckScope,
    CheckStatus,
    QualityEvaluation,
)
from craftreport.reporting.ports import PreparationResult, ReportFailure
from craftreport.runtime.values import RunPins
from craftreport_gridcraft.artifacts import (
    Designated,
    Staged,
    build_publication_fact,
    capture_stage_and_verify,
    publish_artifact,
    stage_designated,
    verify_scratch_artifact,
)
from craftreport_gridcraft.artifacts import issue_proposal as _issue_proposal
from craftreport_gridcraft.browser import BrowserDriver
from craftreport_gridcraft.codecs import (
    apply_codec,
    artifact_codec,
    discover_request_codec,
    export_request_codec,
    inspect_request_codec,
    issue_codec,
    observation_fact_codec,
    open_report_codec,
    recovery_codec,
    support_descriptor,
    verify_codec,
)
from craftreport_gridcraft.facts import (
    AppFacts,
    publication_digest,
)
from craftreport_gridcraft.facts import (
    verify_preparation_scope as verify_preparation_scope,
)
from craftreport_gridcraft.values import (
    PROFILE,
    AppInspectRequest,
    AppIntentFact,
    AppIssue,
    ApplyRequest,
    AppObservationFact,
    AppSettings,
    ArtifactRef,
    BrowserTarget,
    CurrentObservationPointer,
    DiscoverRequest,
    ExportRequest,
    MappingPlan,
    OpenReportRequest,
    OwnedLayout,
    SavedCandidate,
    StagedArtifact,
    TargetObservation,
    TargetRecovery,
    VerifyRequest,
)
from craftreport_gridcraft.workbook import validate_mapping

_LIMITS = OperationLimits(max_input_bytes=65536, max_output_bytes=262144)


def _now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True, slots=True)
class AppResultCodec[T]:
    success: Codec[T]
    issue: Codec[AppIssue]

    def decode(self, value: JsonObject) -> T | AppIssue:
        return (
            self.issue.decode(value)
            if "code" in value and "stage" in value
            else self.success.decode(value)
        )

    def encode(self, value: T | AppIssue) -> JsonObject:
        return (
            self.issue.encode(value) if isinstance(value, AppIssue) else self.success.encode(value)
        )

    def schema(self) -> JsonObject:
        return self.success.schema()


class SimpleJsonCodec:
    limits = _LIMITS

    def decode(self, value: JsonObject) -> JsonObject:
        return value

    encode = decode

    def schema(self) -> JsonObject:
        return {}


def app_codecs() -> tuple[Any, ...]:
    obs_res = AppResultCodec(observation_fact_codec(), issue_codec())
    art_res = AppResultCodec(artifact_codec(), issue_codec())
    return (
        discover_request_codec(),
        SimpleJsonCodec(),
        open_report_codec(),
        obs_res,
        apply_codec(),
        obs_res,
        verify_codec(),
        obs_res,
        inspect_request_codec(),
        AppResultCodec(recovery_codec(), issue_codec()),
        export_request_codec(),
        art_res,
    )


_RETRY_STAGES = (
    "bootstrap",
    "observe",
    "mutate",
    "verify",
    "admit",
    "capture",
    "stage",
    "inspect",
    "reopen",
)
_CORRECT_SPECS = (
    ("bootstrap", "conflict"),
    ("bootstrap", "untested"),
    ("observe", "conflict"),
    ("mutate", "conflict"),
    ("verify", "conflict"),
    ("prepared", "conflict"),
    ("admit", "conflict"),
    ("admit", "untested"),
    ("admit", "unsupported"),
    ("admit", "limit"),
    ("capture", "conflict"),
    ("stage", "conflict"),
    ("stage", "limit"),
    ("inspect", "conflict"),
    ("inspect", "limit"),
    ("reopen", "conflict"),
    ("quality_evaluated", "conflict"),
    ("publish", "conflict"),
)
_LOCATIONS = (
    (),
    ("run",),
    ("target",),
    ("document_marker",),
    ("cells",),
    ("outside",),
    ("save_lane",),
    ("preparation",),
    ("destination",),
    ("destination_exists",),
    ("expected_digest",),
    ("staged_digest",),
    ("readback_digest",),
    ("quality",),
    ("quality", "release_blocked"),
    ("quality", "draft_ineligible"),
    ("revision",),
    ("browser",),
    ("verifier",),
    ("export_acceptance_pending",),
    ("observation",),
    ("guard",),
)


def app_diagnostic_policy() -> DiagnosticPolicy:
    return DiagnosticPolicy(
        frozenset(
            {(s, "unavailable", RecoveryDisposition.RETRY) for s in _RETRY_STAGES}
            | {(s, c, RecoveryDisposition.CORRECT_REQUEST) for s, c in _CORRECT_SPECS}
            | {("publish", "unavailable", RecoveryDisposition.INSPECT)}
        ),
        frozenset(_LOCATIONS),
    )


async def _read_versions(
    context: CommandContext, defaults: tuple[ExpectedVersion, ...]
) -> tuple[ExpectedVersion, ...]:
    out: list[ExpectedVersion] = []
    for p in defaults:
        s = await context.services.reads.resources.read(p.resource)
        out.append(s.version if isinstance(s, ResourceSnapshot) else p)
    return tuple(out)


async def _completion_versions(
    context: CommandContext, doc_ref: ResourceRef, rev: int = 1
) -> tuple[ExpectedVersion, ...]:
    base = context.guard.authoritative_versions or (ExpectedVersion(doc_ref, str(rev)),)
    defaults = tuple(
        ExpectedVersion(doc_ref, str(rev)) if p.resource == doc_ref else p for p in base
    )
    return await _read_versions(context, defaults)


def _check_export_req(
    settings: AppSettings, req: ExportRequest, ptr: CurrentObservationPointer
) -> AppIssue | None:
    if req.destination_id not in settings.destination_ids:
        return AppIssue("unsupported", ("destination", req.destination_id), stage="admit")
    bad = (ptr.revision, ptr.outcome, ptr.run, ptr.target.identity) != (
        req.expected_version,
        "complete",
        req.run,
        req.run.target,
    )
    return AppIssue("conflict", ("revision",), stage="admit") if bad else None


def _prep_obs(quality: QualityEvaluation) -> tuple[CheckObservation, ...]:
    return tuple(
        CheckObservation(f.check_id, f.scope, f.status, f.evidence, f.origin, f.reason_code)
        for f in quality.findings
        if f.check_id in (CheckId.DEFINITION, CheckId.BINDINGS, CheckId.SEMANTIC_RESOLUTION)
    )


class AppOperations:
    def __init__(
        self,
        settings: AppSettings,
        driver: BrowserDriver,
        facts: AppFacts,
        facade: Facade,
        decode_preparation: Callable[[JsonObject], PreparationResult | ReportFailure],
        page: Any | None = None,
        verifier_page: Any | None = None,
    ) -> None:
        self._settings = settings
        self._driver = driver
        self._facts = facts
        self._facade = facade
        self._decode_prep = decode_preparation
        self._page = page
        self._verifier_page = verifier_page

    def set_page(self, page: Any | None, verifier_page: Any | None = None) -> None:
        self._page = page
        if verifier_page is not None:
            self._verifier_page = verifier_page

    def set_facade(self, facade: Facade) -> None:
        self._facade = facade

    async def discover(self, request: DiscoverRequest, context: ReadContext) -> JsonObject:
        ops = ("discover", "open_report", "apply", "verify", "inspect")
        # Task 12.4 interim: export stays admitted but is withheld from "supported" until
        # the real released-browser export journey has passed independent review.
        return freeze_object(
            {
                "schema_version": "1",
                "deployment_id": self._settings.deployment_id,
                "context_id": self._settings.context_id,
                "origin": self._settings.origin,
                "profile_pin": cast(JsonObject, asdict(PROFILE.pin)),
                "support": support_descriptor(),
                "operations": {
                    **{f"gridcraft.{op}": "supported" for op in ops},
                    "gridcraft.export": "untested",
                },
                "operation_reasons": {
                    "gridcraft.export": "Real released-browser export route not yet evidenced"
                    " for the pinned build; invocation remains admitted."
                },
            }
        )

    async def inspect(self, request: AppInspectRequest, context: ReadContext) -> TargetRecovery:
        return self._facts.inspect_target_recovery(request.document_id)

    async def _record_success(
        self,
        ctx: CommandContext,
        op: str,
        stage: str,
        detail: str,
        target: BrowserTarget,
        run: RunPins,
        rev: int,
        obs: TargetObservation | None = None,
        cand: SavedCandidate | None = None,
    ) -> OutcomeProposal[AppObservationFact | AppIssue]:
        now_ts = _now()
        ver = await _completion_versions(
            ctx, ResourceRef("gridcraft_document", target.identity.document_id), rev
        )
        if obs is not None and obs.evidence:
            o_ev = replace(
                obs.evidence[0],
                identity=f"evidence-{ctx.operation_id}",
                scope="app_observation",
                operation_id=ctx.operation_id,
                operation=OperationKey(op, "1"),
                resource_versions=ver,
            )
            obs = replace(
                obs,
                findings=tuple(replace(f, evidence=(o_ev,)) for f in obs.findings),
                evidence=(o_ev,),
            )
        fact = self._facts.record_observation(
            AppObservationFact(
                ctx.operation_id,
                op,
                self._settings.deployment_id,
                target,
                run,
                rev,
                "complete",
                obs,
                cand,
                created_at=now_ts,
                principal_id=self._settings.principal_id,
            )
        )
        self._facts.update_current_index(
            CurrentObservationPointer(
                target.identity.document_id,
                ctx.operation_id,
                target,
                run,
                rev,
                "complete",
                fact.content_digest,
                now_ts,
            )
        )
        ev = EvidenceRef(
            f"evidence-{ctx.operation_id}",
            "app_observation",
            ctx.operation_id,
            OperationKey(op, "1"),
            ver,
            fact.content_digest,
        )
        return OutcomeProposal(
            fact,
            EffectDisposition.APPLIED,
            (StageResult(stage, StageState.PASSED, detail, (ev,)),),
            (ev,),
        )

    async def _prep_and_plan(
        self, ctx: CommandContext, run: RunPins, target: BrowserTarget
    ) -> tuple[MappingPlan, OwnedLayout] | AppIssue:
        if isinstance(
            chk := await verify_preparation_scope(ctx, run, self._facade, self._decode_prep),
            AppIssue,
        ):
            return chk
        layout = OwnedLayout(target, run)
        return (
            plan
            if isinstance(plan := validate_mapping(chk[0], chk[1], layout), AppIssue)
            else (plan, layout)
        )

    async def open_report(
        self, request: OpenReportRequest, context: CommandContext
    ) -> OutcomeProposal[AppObservationFact | AppIssue]:
        if self._facts.read_current_index(request.target.identity.document_id) is not None:
            return OutcomeProposal(
                AppIssue("conflict", ("document",), "bootstrap"), EffectDisposition.NONE, (), ()
            )
        if isinstance(
            res := await self._prep_and_plan(context, request.run, request.target), AppIssue
        ):
            return OutcomeProposal(res, EffectDisposition.NONE, (), ())
        plan, _ = res
        self._facts.record_intent(
            AppIntentFact(
                context.operation_id,
                "gridcraft.open_report",
                self._settings.deployment_id,
                request.target,
                request.run,
                1,
                "apply",
                _now(),
            )
        )
        if self._page is None:
            return OutcomeProposal(
                AppIssue("unavailable", ("browser",), "bootstrap"), EffectDisposition.NONE, (), ()
            )
        if isinstance(
            target_res := await self._driver.open_report(
                plan, self._page, request.target.document_marker
            ),
            AppIssue,
        ):
            return OutcomeProposal(target_res, EffectDisposition.NONE, (), ())
        if isinstance(
            obs := await self._driver.observe(
                request.target, request.run, plan, self._page, revision=1
            ),
            AppIssue,
        ):
            return OutcomeProposal(obs, EffectDisposition.NONE, (), ())
        if any(f.status is not CheckStatus.PASSED for f in obs.findings):
            # A bootstrapped document that differs from the pinned plan is a failed bootstrap.
            stage = StageResult("bootstrap", StageState.FAILED, "target_consistency_mismatch", ())
            issue = AppIssue("conflict", ("cells",), "bootstrap")
            return OutcomeProposal(issue, EffectDisposition.NONE, (stage,), ())
        return await self._record_success(
            context,
            "gridcraft.open_report",
            "bootstrap",
            "bootstrapped",
            request.target,
            request.run,
            1,
            obs=obs,
        )

    def _handle_apply_issue(
        self, context: CommandContext, ptr: CurrentObservationPointer, run: RunPins, res: AppIssue
    ) -> OutcomeProposal[AppObservationFact | AppIssue]:
        if res.effect == "none":
            return OutcomeProposal(res, EffectDisposition.NONE, (), ())
        eff = EffectDisposition.PARTIAL if res.effect == "partial" else EffectDisposition.UNKNOWN
        self._facts.retain_effect(
            AppObservationFact(
                context.operation_id,
                "gridcraft.apply",
                self._settings.deployment_id,
                ptr.target,
                run,
                ptr.revision,
                "partial" if res.effect == "partial" else "ambiguous",
                reason_code=res.code,
                created_at=_now(),
                principal_id=self._settings.principal_id,
            )
        )
        return OutcomeProposal(
            res, eff, (StageResult("apply", StageState.FAILED, res.code, ()),), ()
        )

    async def apply(
        self, request: ApplyRequest, context: CommandContext
    ) -> OutcomeProposal[AppObservationFact | AppIssue]:
        ptr = self._facts.read_current_index(request.run.target.document_id)
        if ptr is None or ptr.revision != request.expected_version or ptr.outcome != "complete":
            return OutcomeProposal(
                AppIssue("conflict", ("revision",), "mutate"), EffectDisposition.NONE, (), ()
            )
        if isinstance(res := await self._prep_and_plan(context, request.run, ptr.target), AppIssue):
            return OutcomeProposal(res, EffectDisposition.NONE, (), ())
        plan, _ = res
        if (
            prev := self._facts.read_observation(ptr.operation_id)
        ) is None or prev.observation is None:
            return OutcomeProposal(
                AppIssue("unavailable", ("before",), "mutate"), EffectDisposition.NONE, (), ()
            )
        self._facts.record_intent(
            AppIntentFact(
                context.operation_id,
                "gridcraft.apply",
                self._settings.deployment_id,
                ptr.target,
                request.run,
                request.expected_version + 1,
                "apply",
                _now(),
            )
        )
        if self._page is None:
            return OutcomeProposal(
                AppIssue("unavailable", ("browser",), "mutate"), EffectDisposition.NONE, (), ()
            )
        if isinstance(
            applied_res := await self._driver.apply(
                plan, request.run, prev.observation, self._page
            ),
            AppIssue,
        ):
            return self._handle_apply_issue(context, ptr, request.run, applied_res)
        return await self._record_success(
            context,
            "gridcraft.apply",
            "apply",
            "applied",
            ptr.target,
            request.run,
            request.expected_version + 1,
            obs=applied_res,
        )

    def _unverified(
        self,
        ctx: CommandContext,
        ptr: CurrentObservationPointer,
        run: RunPins,
        obs: TargetObservation,
    ) -> OutcomeProposal[AppObservationFact | AppIssue]:
        # The live document differs from the pinned run: retain the scoped failed finding. A
        # complete pointer becomes failed; a retained partial/ambiguous outcome stays current.
        fact = AppObservationFact(
            ctx.operation_id,
            "gridcraft.verify",
            self._settings.deployment_id,
            ptr.target,
            run,
            obs.revision,
            "failed",
            obs,
            reason_code="target_consistency_mismatch",
            created_at=_now(),
            principal_id=self._settings.principal_id,
        )
        keep = ptr.outcome != "complete"
        (self._facts.record_observation if keep else self._facts.retain_effect)(fact)
        stage = StageResult("verify", StageState.FAILED, "target_consistency_mismatch", ())
        issue = AppIssue("conflict", ("cells",), "inspect")
        return OutcomeProposal(issue, EffectDisposition.NONE, (stage,), ())

    async def verify(
        self, request: VerifyRequest, context: CommandContext
    ) -> OutcomeProposal[AppObservationFact | AppIssue]:
        ptr = self._facts.read_current_index(request.run.target.document_id)
        if ptr is None or ptr.revision != request.expected_version:
            return OutcomeProposal(
                AppIssue("conflict", ("revision",), "inspect"), EffectDisposition.NONE, (), ()
            )
        if isinstance(res := await self._prep_and_plan(context, request.run, ptr.target), AppIssue):
            return OutcomeProposal(res, EffectDisposition.NONE, (), ())
        plan, _ = res
        self._facts.record_intent(
            AppIntentFact(
                context.operation_id,
                "gridcraft.verify",
                self._settings.deployment_id,
                ptr.target,
                request.run,
                request.expected_version,
                "inspect",
                _now(),
            )
        )
        if self._page is None:
            return OutcomeProposal(
                AppIssue("unavailable", ("browser",), "inspect"), EffectDisposition.NONE, (), ()
            )
        if isinstance(
            obs := await self._driver.observe(
                ptr.target, request.run, plan, self._page, revision=request.expected_version
            ),
            AppIssue,
        ):
            return OutcomeProposal(obs, EffectDisposition.NONE, (), ())
        if any(f.status is not CheckStatus.PASSED for f in obs.findings):
            return self._unverified(context, ptr, request.run, obs)
        if isinstance(
            cand_res := await self._driver.capture_inspection_save(
                self._page,
                ptr.target,
                request.run,
                self._facts.tmp_dir,
                f"scratch-{context.operation_id}",
            ),
            AppIssue,
        ):
            return OutcomeProposal(cand_res, EffectDisposition.NONE, (), ())
        candidate, data = cand_res
        if isinstance(
            inspected := verify_scratch_artifact(
                data, ptr.target.document_marker, request.run.run_id
            ),
            AppIssue,
        ):
            return OutcomeProposal(inspected, EffectDisposition.NONE, (), ())
        return await self._record_success(
            context,
            "gridcraft.verify",
            "verify",
            "verified",
            ptr.target,
            request.run,
            request.expected_version,
            obs=obs,
            cand=candidate,
        )

    def _admit_export(
        self,
        request: ExportRequest,
        ptr: CurrentObservationPointer,
        plan: MappingPlan,
        prev: AppObservationFact | None,
    ) -> tuple[CheckObservation, QualityEvaluation] | AppIssue:
        if err := _check_export_req(self._settings, request, ptr):
            return err
        if prev is None or prev.observation is None:
            return AppIssue("unavailable", ("observation",), stage="admit")
        obs = prev.observation
        expected = (request.run, ptr.target, request.expected_version)
        scope = CheckScope(
            request.run.prepared_digest,
            plan.quality.findings[0].scope.resource_versions,
            ExpectedVersion(ResourceRef("app_document", ptr.document_id), str(ptr.revision)),
            None,
            request.run.validation_scope,
        )
        if (
            (prev.run, prev.target, prev.revision) != expected
            or (obs.run, obs.target, obs.revision) != expected
            or (prev.operation_id, prev.content_digest, prev.outcome)
            != (ptr.operation_id, ptr.fact_digest, "complete")
            or any(f.scope != scope for f in obs.findings)
        ):
            return AppIssue("conflict", ("observation",), stage="admit")
        tgt_obs = next((f for f in obs.findings if f.check_id is CheckId.TARGET_CONSISTENCY), None)
        if tgt_obs is None:
            return AppIssue("conflict", ("observation",), stage="admit")
        provisional = evaluate(
            tgt_obs.scope,
            plan.prepared.release_policy,
            (*_prep_obs(plan.quality), *obs.findings),
            preparation_scope=plan.quality.findings[0].scope,
        )
        if request.requested_designation == "validated" and (
            not provisional.draft_eligible
            or any(f.status is not CheckStatus.PASSED for f in obs.findings)
        ):
            return AppIssue("conflict", ("quality", "release_blocked"), stage="admit")
        return (tgt_obs, provisional)

    def _eval_quality(
        self,
        request: ExportRequest,
        target_findings: tuple[CheckObservation, ...],
        obs_artifact: tuple[CheckObservation, ...],
        plan: MappingPlan,
    ) -> QualityEvaluation | AppIssue:
        final_eval = evaluate(
            obs_artifact[-1].scope,
            plan.prepared.release_policy,
            (*_prep_obs(plan.quality), *target_findings, *obs_artifact),
            preparation_scope=plan.quality.findings[0].scope,
        )
        if (
            request.requested_designation == "validated"
            and not final_eval.validated_release_eligible
        ):
            return AppIssue("conflict", ("quality", "release_blocked"), stage="inspect")
        if request.requested_designation == "draft" and not final_eval.draft_eligible:
            return AppIssue("conflict", ("quality", "draft_ineligible"), stage="inspect")
        return final_eval

    def _final_quality_check(
        self,
        request: ExportRequest,
        target_findings: tuple[CheckObservation, ...],
        obs_artifact: tuple[CheckObservation, ...],
        plan: MappingPlan,
    ) -> AppIssue | None:
        res = self._eval_quality(request, target_findings, obs_artifact, plan)
        return res if isinstance(res, AppIssue) else None

    async def _publish_destination(
        self, request: ExportRequest, staged: StagedArtifact, context: CommandContext
    ) -> AppIssue | None:
        root = Path(self._settings.artifact_root).resolve()
        dest_path = (root / f"{request.destination_id.removesuffix('.xlsx')}.xlsx").resolve()
        if not dest_path.is_relative_to(root):
            return AppIssue("conflict", ("destination_containment",), stage="publish")
        if not isinstance(await context.guard.assert_current(), GuardCurrent):
            return AppIssue("conflict", ("guard",), stage="publish")
        res = publish_artifact(
            staged,
            dest_path,
            overwrite=request.overwrite,
            expected_digest=request.expected_digest,
        )
        return res if isinstance(res, AppIssue) else None

    async def _resolve_plan(
        self, context: CommandContext, run: RunPins, ptr: CurrentObservationPointer | None
    ) -> tuple[MappingPlan, AppObservationFact] | AppIssue:
        if ptr is None:
            return AppIssue("conflict", ("revision",), stage="admit")
        if isinstance(prep := await self._prep_and_plan(context, run, ptr.target), AppIssue):
            return prep
        prev = self._facts.read_observation(ptr.operation_id)
        if prev is None or prev.observation is None:
            return AppIssue("unavailable", ("observation",), stage="admit")
        refs = tuple(
            dict.fromkeys(
                (
                    *prev.observation.evidence,
                    *(ref for finding in prev.observation.findings for ref in finding.evidence),
                )
            )
        )
        statuses = await context.services.reads.evidence.inspect(refs)
        if (
            not refs
            or tuple(s.reference for s in statuses) != refs
            or any(
                s.availability is not Availability.AVAILABLE
                or s.verification is not StageState.PASSED
                for s in statuses
            )
        ):
            return AppIssue("unavailable", ("observation",), stage="admit")
        return (prep[0], prev)

    async def _capture_and_stage(
        self, ptr: CurrentObservationPointer, plan: MappingPlan, sid: str
    ) -> Staged | AppIssue:
        return await capture_stage_and_verify(
            self._driver,
            self._page,
            self._verifier_page,
            ptr,
            plan,
            self._facts.root / "staging",
            sid,
        )

    def _export_effect(
        self,
        op_id: str,
        issue: AppIssue,
        obs: TargetObservation,
        prior: tuple[StageResult, ...],
    ) -> Designated:
        # The live document may differ from obs (its last applied observation): retain that,
        # point the document at it and report the effect after any earlier failed stages.
        fact = self._facts.retain_effect(
            AppObservationFact(
                op_id,
                "gridcraft.export",
                self._settings.deployment_id,
                obs.target,
                obs.run,
                obs.revision,
                "ambiguous" if issue.effect == "unknown" else "partial",
                obs,
                reason_code=issue.code,
                created_at=_now(),
                principal_id=self._settings.principal_id,
            )
        )
        eff = EffectDisposition.PARTIAL if fact.outcome == "partial" else EffectDisposition.UNKNOWN
        return _issue_proposal(issue, issue.stage, eff, prior)

    async def _finish_export(
        self,
        context: CommandContext,
        request: ExportRequest,
        ptr: CurrentObservationPointer,
        staged: StagedArtifact,
        prev: AppObservationFact,
        pub_err: AppIssue | None,
    ) -> OutcomeProposal[ArtifactRef | AppIssue]:
        if pub_err is not None:
            if pub_err.effect == "none":
                return _issue_proposal(pub_err, pub_err.stage, EffectDisposition.NONE)
            eff = (
                EffectDisposition.PARTIAL
                if pub_err.effect == "partial"
                else EffectDisposition.UNKNOWN
            )
            det = str(pub_err.location[1]) if len(pub_err.location) > 1 else pub_err.code
            fact = self._facts.record_publication(
                build_publication_fact(
                    context.operation_id,
                    self._settings.principal_id,
                    request,
                    ptr,
                    staged,
                    prev,
                    context.guard.authoritative_versions,
                    eff,
                    det,
                )
            )
            return OutcomeProposal(pub_err, eff, fact.stages, ())
        fact = self._facts.record_publication(
            build_publication_fact(
                context.operation_id,
                self._settings.principal_id,
                request,
                ptr,
                staged,
                prev,
                context.guard.authoritative_versions,
                EffectDisposition.APPLIED,
            )
        )
        obs_ver = await _read_versions(context, fact.observed_versions)
        ref = EvidenceRef(
            fact.artifact_id,
            "artifact_publication",
            context.operation_id,
            OperationKey("gridcraft.export", "1"),
            obs_ver,
            publication_digest(fact),
        )
        stages = (*fact.stages[:-1], StageResult("publish", StageState.PASSED, "published", (ref,)))
        art = ArtifactRef(fact.artifact_id, request.destination_id, staged.candidate, (ref,))
        return OutcomeProposal(art, EffectDisposition.APPLIED, stages, (ref,))

    async def export(
        self, request: ExportRequest, context: CommandContext
    ) -> OutcomeProposal[ArtifactRef | AppIssue]:
        ptr = self._facts.read_current_index(request.run.target.document_id)
        if isinstance(res := await self._resolve_plan(context, request.run, ptr), AppIssue):
            return OutcomeProposal(res, EffectDisposition.NONE, (), ())
        plan, prev = res
        cur = cast(CurrentObservationPointer, ptr)
        if isinstance(admit := self._admit_export(request, cur, plan, prev), AppIssue):
            return (
                _issue_proposal(admit, "quality_evaluated")
                if admit.location[:1] == ("quality",)
                else OutcomeProposal(admit, EffectDisposition.NONE, (), ())
            )
        live_ctx, ver = getattr(self._page, "context", None), self._verifier_page
        valid_urls = ("about:blank", self._settings.origin, f"{self._settings.origin}/")
        if (
            self._page is None
            or ver is None
            or ver is self._page
            or live_ctx is None
            or getattr(ver, "context", None) in (None, live_ctx)
            or getattr(ver, "url", None) not in valid_urls
        ):
            return _issue_proposal(AppIssue("unavailable", ("verifier",), stage="admit"), "admit")
        if request.requested_designation == "validated" and (
            set(admit[1].blocking_checks) - {CheckId.ARTIFACT_CONSISTENCY, CheckId.ARTIFACT_REOPEN}
        ):
            return _issue_proposal(
                AppIssue("conflict", ("quality", "release_blocked"), stage="admit"),
                "quality_evaluated",
            )
        self._facts.record_intent(
            AppIntentFact(
                context.operation_id,
                self._settings.principal_id,
                self._settings.deployment_id,
                cur.target,
                request.run,
                cur.revision,
                "export",
                _now(),
            )
        )
        op_id = context.operation_id
        staged = await stage_designated(
            self._driver,
            self._page,
            request,
            cur,
            plan,
            f"{op_id.replace(':', '_')[-24:]}-{uuid4().hex[:8]}",
            self._capture_and_stage,
            self._eval_quality,
            lambda issue, obs, prior: self._export_effect(op_id, issue, obs, prior),
        )
        if isinstance(staged, OutcomeProposal):
            return staged
        pub_err = await self._publish_destination(request, staged, context)
        return await self._finish_export(context, request, cur, staged, prev, pub_err)


def app_descriptors(codecs: Any = None) -> tuple[OperationDescriptor, ...]:
    c = codecs or app_codecs()
    packs = ("report_pack_source", "report_pack_artifact_scope")
    cmd_srv = ("journal", "guard", "resources", "effects", "evidence", "results")
    base_res = (*packs, "snapshot", "gridcraft_document")
    specs = (
        ("gridcraft.discover", OperationKind.QUERY, False, (), ("resources",), ()),
        ("gridcraft.open_report", OperationKind.COMMAND, True, base_res, cmd_srv, ("bootstrap",)),
        ("gridcraft.apply", OperationKind.COMMAND, True, ("run", *base_res), cmd_srv, ("apply",)),
        ("gridcraft.verify", OperationKind.COMMAND, True, base_res, cmd_srv, ("verify",)),
        (
            "gridcraft.inspect",
            OperationKind.QUERY,
            False,
            ("gridcraft_document",),
            ("resources",),
            (),
        ),
        (
            "gridcraft.export",
            OperationKind.COMMAND,
            True,
            ("run", *base_res, "gridcraft_artifact", "gridcraft_destination"),
            cmd_srv,
            ("publish",),
        ),
    )
    return tuple(
        OperationDescriptor(
            OperationKey(k, "1"),
            kind,
            c[i * 2].schema(),
            c[i * 2 + 1].schema(),
            mut,
            False,
            r,
            (),
            srv,
            _LIMITS,
            EvidencePolicy(ev),
        )
        for i, (k, kind, mut, r, srv, ev) in enumerate(specs)
    )


def _pack_res(run: RunPins, doc_id: str, *extra: ResourceRef) -> tuple[ResourceRef, ...]:
    p = f"{run.pack.identity}@{run.pack.version}"
    return (
        *extra,
        ResourceRef("report_pack_source", p),
        ResourceRef("report_pack_artifact_scope", p),
        ResourceRef("snapshot", f"{run.snapshot.feed_id}:{run.snapshot.producer_version}"),
        ResourceRef("gridcraft_document", doc_id),
    )


def _bind(
    desc: OperationDescriptor, req: Any, res: Any, fn: Any, mapper: Any, policy: DiagnosticPolicy
) -> BoundOperation:
    beh = QueryBehavior(fn) if desc.kind is OperationKind.QUERY else CommandBehavior(fn)
    return OperationBinding(desc, req, res, beh, mapper, policy).bind()


def app_operations(handlers: AppOperations, codecs: Any = None) -> tuple[BoundOperation, ...]:
    c = codecs or app_codecs()
    descs = app_descriptors(c)
    policy = app_diagnostic_policy()
    mappers: tuple[Callable[[Any], tuple[ResourceRef, ...]], ...] = (
        lambda _r: (),
        lambda r: _pack_res(r.run, r.target.identity.document_id),
        lambda r: _pack_res(r.run, r.run.target.document_id, ResourceRef("run", r.run.run_id)),
        lambda r: _pack_res(r.run, r.run.target.document_id),
        lambda r: (ResourceRef("gridcraft_document", r.document_id),),
        lambda r: (
            *_pack_res(r.run, r.run.target.document_id, ResourceRef("run", r.run.run_id)),
            ResourceRef("gridcraft_artifact", r.destination_id),
            ResourceRef("gridcraft_destination", r.destination_id),
        ),
    )
    fns = (
        handlers.discover,
        handlers.open_report,
        handlers.apply,
        handlers.verify,
        handlers.inspect,
        handlers.export,
    )
    return tuple(
        _bind(d, c[i * 2], c[i * 2 + 1], fn, m, policy)
        for i, (d, fn, m) in enumerate(zip(descs, fns, mappers, strict=True))
    )
