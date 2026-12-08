"""Strict app issue boundary; upstream prepared/policy codecs stay authoritative."""

import json
from dataclasses import asdict, dataclass
from importlib.resources import files
from typing import Literal, cast

from pydantic import TypeAdapter

from craftreport.adapters.binding_codecs import (
    BindingResultCodec,
    RunWire,
)
from craftreport.adapters.binding_codecs import (
    parameter_digest as parameter_digest,
)
from craftreport.adapters.report_codecs import (
    prepared_identifier,
)
from craftreport.adapters.report_codecs import (
    validation_scope_identifier as validation_scope_identifier,
)
from craftreport.adapters.validation import PydanticCodec, StrictWireModel, construct, model_shape
from craftreport.contracts import OperationLimits
from craftreport.contracts.values import JsonObject, freeze_object
from craftreport.data.values import SnapshotRef
from craftreport.policies.values import QualityEvaluation
from craftreport.reporting.prepared import PreparedReport
from craftreport.runtime.values import BindingSpec, RunPins
from craftreport_gridcraft.app_values import (
    AppPublicationFact,
    AppSettings,
    ArtifactRef,
    BrowserTarget,
    SavedCandidate,
    TargetObservation,
)
from craftreport_gridcraft.values import (
    DECLARATION,
    PROFILE,
    AppInspectRequest,
    AppIntentFact,
    AppIssue,
    ApplyRequest,
    AppObservationFact,
    CurrentObservationPointer,
    DiscoverRequest,
    ExportRequest,
    OpenReportRequest,
    OwnedLayout,
    TargetRecovery,
    VerifyRequest,
)

_LIMITS = OperationLimits(max_input_bytes=65536, max_output_bytes=262144)


class IssueWire(StrictWireModel):
    code: Literal["unsupported", "untested", "limit", "conflict", "unavailable"]
    location: tuple[str | int, ...]
    stage: Literal[
        "admit",
        "bootstrap",
        "observe",
        "mutate",
        "capture",
        "stage",
        "inspect",
        "reopen",
        "publish",
    ]
    effect: Literal["none", "partial", "unknown"]


def issue_codec() -> PydanticCodec[AppIssue, IssueWire]:
    return PydanticCodec(
        IssueWire,
        lambda w: AppIssue(w.code, w.location, w.stage, w.effect),
        lambda v: {"code": v.code, "location": v.location, "stage": v.stage, "effect": v.effect},
        json_mode=True,
        limits=_LIMITS,
    )


def mapping_pins_match(prepared: PreparedReport, quality: QualityEvaluation, run: RunPins) -> bool:
    return (
        run.resolved_parameters == prepared.resolved_parameters
        and run.parameter_digest == parameter_digest(prepared.resolved_parameters)
        and run.validation_scope == validation_scope_identifier(prepared.release_policy)
        and all(f.scope.validation_scope_digest == run.validation_scope for f in quality.findings)
    )


def prepared_content_matches(prepared: PreparedReport) -> bool:
    return prepared_identifier(prepared) == prepared.content_digest


class SettingsWire(model_shape(AppSettings, {})):
    pass


class TargetWire(model_shape(BrowserTarget, {})):
    pass


class ObservationWire(model_shape(TargetObservation, {"run": RunWire})):
    pass


class CandidateWire(model_shape(SavedCandidate, {"run": RunWire})):
    pass


class ArtifactWire(model_shape(ArtifactRef, {"candidate": CandidateWire})):
    pass


class LayoutWire(model_shape(OwnedLayout, {"run": RunWire})):
    pass


class IntentWire(model_shape(AppIntentFact, {"run": RunWire})):
    pass


class ObservationFactWire(
    model_shape(
        AppObservationFact,
        {
            "run": RunWire,
            "observation": ObservationWire | None,
            "candidate": CandidateWire | None,
        },
    )
):
    pass


class PointerWire(model_shape(CurrentObservationPointer, {"run": RunWire})):
    pass


def _run(value: StrictWireModel) -> RunPins:
    run = cast(RunWire, getattr(value, "run"))
    result = BindingResultCodec().decode(cast(JsonObject, run.model_dump(mode="json")))
    if type(result) is not RunPins:
        raise ValueError("Exact runtime run required")
    return result


def _candidate(value: CandidateWire) -> SavedCandidate:
    return construct(SavedCandidate, value, {"run": _run(value)})


def _candidate_object(value: SavedCandidate) -> JsonObject:
    return {**cast(JsonObject, asdict(value)), "run": BindingResultCodec().encode(value.run)}


def _observation_object(value: TargetObservation) -> JsonObject:
    result = cast(JsonObject, TypeAdapter(TargetObservation).dump_python(value, mode="json"))
    return {**result, "run": BindingResultCodec().encode(value.run)}


def settings_codec() -> PydanticCodec[AppSettings, SettingsWire]:
    return PydanticCodec(
        SettingsWire,
        lambda v: construct(AppSettings, v, {}),
        lambda v: cast(JsonObject, asdict(v)),
        json_mode=True,
        limits=_LIMITS,
    ).for_input()


def target_codec() -> PydanticCodec[BrowserTarget, TargetWire]:
    return PydanticCodec(
        TargetWire,
        lambda v: construct(BrowserTarget, v, {}),
        lambda v: cast(JsonObject, asdict(v)),
        json_mode=True,
        limits=_LIMITS,
    )


def observation_codec() -> PydanticCodec[TargetObservation, ObservationWire]:
    return PydanticCodec(
        ObservationWire,
        lambda v: construct(TargetObservation, v, {"run": _run(v)}),
        _observation_object,
        json_mode=True,
        limits=_LIMITS,
    )


def candidate_codec() -> PydanticCodec[SavedCandidate, CandidateWire]:
    return PydanticCodec(
        CandidateWire, _candidate, _candidate_object, json_mode=True, limits=_LIMITS
    )


def artifact_codec() -> PydanticCodec[ArtifactRef, ArtifactWire]:
    return PydanticCodec(
        ArtifactWire,
        lambda v: construct(
            ArtifactRef, v, {"candidate": _candidate(cast(CandidateWire, getattr(v, "candidate")))}
        ),
        lambda v: {**cast(JsonObject, asdict(v)), "candidate": _candidate_object(v.candidate)},
        json_mode=True,
        limits=_LIMITS,
    )


def layout_codec() -> PydanticCodec[OwnedLayout, LayoutWire]:
    return PydanticCodec(
        LayoutWire,
        lambda v: construct(OwnedLayout, v, {"run": _run(v)}),
        lambda v: {**cast(JsonObject, asdict(v)), "run": BindingResultCodec().encode(v.run)},
        json_mode=True,
        limits=_LIMITS,
    )


def _intent_object(value: AppIntentFact) -> JsonObject:
    result = cast(JsonObject, TypeAdapter(AppIntentFact).dump_python(value, mode="json"))
    return {**result, "run": BindingResultCodec().encode(value.run)}


def intent_codec() -> PydanticCodec[AppIntentFact, IntentWire]:
    return PydanticCodec(
        IntentWire,
        lambda v: construct(AppIntentFact, v, {"run": _run(v)}),
        _intent_object,
        json_mode=True,
        limits=_LIMITS,
    )


def _observation_fact(value: ObservationFactWire) -> AppObservationFact:
    obs = None
    obs_wire = cast(ObservationWire | None, getattr(value, "observation", None))
    if obs_wire is not None:
        obs = construct(TargetObservation, obs_wire, {"run": _run(obs_wire)})
    cand = None
    cand_wire = cast(CandidateWire | None, getattr(value, "candidate", None))
    if cand_wire is not None:
        cand = _candidate(cand_wire)
    return construct(
        AppObservationFact,
        value,
        {"run": _run(value), "observation": obs, "candidate": cand},
    )


def _observation_fact_object(value: AppObservationFact) -> JsonObject:
    result = cast(JsonObject, TypeAdapter(AppObservationFact).dump_python(value, mode="json"))
    return {
        **result,
        "run": BindingResultCodec().encode(value.run),
        "observation": _observation_object(value.observation) if value.observation else None,
        "candidate": _candidate_object(value.candidate) if value.candidate else None,
    }


@dataclass(frozen=True, slots=True)
class ObservationFactCodec:
    """Strict fact codec; a fact without an owning principal encodes without that key.

    Facts stored before ``principal_id`` existed therefore still read back byte-identically
    (and decode with ``principal_id=None``); a stored explicit null is non-canonical.
    """

    inner: PydanticCodec[AppObservationFact, ObservationFactWire]

    def decode(self, value: JsonObject) -> AppObservationFact:
        return self.inner.decode(value)

    def encode(self, value: AppObservationFact) -> JsonObject:
        out = self.inner.encode(value)
        absent = value.principal_id is None
        return freeze_object({k: v for k, v in out.items() if k != "principal_id" or not absent})

    def schema(self) -> JsonObject:
        return self.inner.schema()


def observation_fact_codec() -> ObservationFactCodec:
    return ObservationFactCodec(
        PydanticCodec(
            ObservationFactWire,
            _observation_fact,
            _observation_fact_object,
            json_mode=True,
            limits=_LIMITS,
        )
    )


def _pointer_object(value: CurrentObservationPointer) -> JsonObject:
    result = cast(
        JsonObject, TypeAdapter(CurrentObservationPointer).dump_python(value, mode="json")
    )
    return {**result, "run": BindingResultCodec().encode(value.run)}


def pointer_codec() -> PydanticCodec[CurrentObservationPointer, PointerWire]:
    return PydanticCodec(
        PointerWire,
        lambda v: construct(CurrentObservationPointer, v, {"run": _run(v)}),
        _pointer_object,
        json_mode=True,
        limits=_LIMITS,
    )


def support_descriptor() -> JsonObject:
    """Installed release/profile disclosure; no runtime operation is activated here."""
    resource = cast(
        JsonObject,
        json.loads(
            files("craftreport_gridcraft")
            .joinpath("resources/support.json")
            .read_text(encoding="utf-8")
        ),
    )
    return freeze_object(
        {
            **resource,
            "profile_pin": cast(JsonObject, asdict(PROFILE.pin)),
            "declaration": cast(JsonObject, json.loads(DECLARATION)),
        }
    )


class EmptyWire(StrictWireModel):
    pass


class OpenReportWire(model_shape(OpenReportRequest, {"run": RunWire, "target": TargetWire})):
    pass


class ApplyWire(model_shape(ApplyRequest, {"run": RunWire})):
    pass


class VerifyWire(model_shape(VerifyRequest, {"run": RunWire})):
    pass


class ExportWire(model_shape(ExportRequest, {"run": RunWire})):
    pass


class InspectWire(model_shape(AppInspectRequest, {})):
    pass


class RecoveryWire(
    model_shape(
        TargetRecovery,
        {
            "current_pointer": PointerWire | None,
            "orphaned_intents": list[IntentWire],
            "latest_observation": ObservationFactWire | None,
        },
    )
):
    pass


def open_report_codec() -> PydanticCodec[OpenReportRequest, OpenReportWire]:
    return PydanticCodec(
        OpenReportWire,
        lambda v: construct(
            OpenReportRequest,
            v,
            {
                "run": _run(v),
                "target": construct(BrowserTarget, cast(TargetWire, getattr(v, "target")), {}),
            },
        ),
        lambda v: {
            "run": BindingResultCodec().encode(v.run),
            "target": cast(JsonObject, asdict(v.target)),
        },
        json_mode=True,
        limits=_LIMITS,
    )


def _versioned_run_codec[T: (ApplyRequest, VerifyRequest), W: StrictWireModel](
    wire_cls: type[W], req_cls: type[T]
) -> PydanticCodec[T, W]:
    return PydanticCodec(
        wire_cls,
        lambda v: construct(req_cls, v, {"run": _run(v)}),
        lambda v: {
            "run": BindingResultCodec().encode(v.run),
            "expected_version": v.expected_version,
        },
        json_mode=True,
        limits=_LIMITS,
    )


def apply_codec() -> PydanticCodec[ApplyRequest, ApplyWire]:
    return _versioned_run_codec(ApplyWire, ApplyRequest)


def verify_codec() -> PydanticCodec[VerifyRequest, VerifyWire]:
    return _versioned_run_codec(VerifyWire, VerifyRequest)


def export_request_codec() -> PydanticCodec[ExportRequest, ExportWire]:
    return PydanticCodec(
        ExportWire,
        lambda v: construct(ExportRequest, v, {"run": _run(v)}),
        lambda v: {
            "run": BindingResultCodec().encode(v.run),
            "expected_version": v.expected_version,
            "destination_id": v.destination_id,
            "overwrite": v.overwrite,
            "expected_digest": v.expected_digest,
            "requested_designation": v.requested_designation,
        },
        json_mode=True,
        limits=_LIMITS,
    )


def inspect_request_codec() -> PydanticCodec[AppInspectRequest, InspectWire]:
    return PydanticCodec(
        InspectWire,
        lambda v: construct(AppInspectRequest, v, {}),
        lambda v: cast(JsonObject, asdict(v)),
        json_mode=True,
        limits=_LIMITS,
    )


def discover_request_codec() -> PydanticCodec[DiscoverRequest, EmptyWire]:
    return PydanticCodec(
        EmptyWire,
        lambda _v: DiscoverRequest(),
        lambda _v: {},
        json_mode=True,
        limits=_LIMITS,
    )


def _recovery(value: RecoveryWire) -> TargetRecovery:
    ptr_wire = cast(PointerWire | None, getattr(value, "current_pointer", None))
    ptr = (
        construct(CurrentObservationPointer, ptr_wire, {"run": _run(ptr_wire)})
        if ptr_wire
        else None
    )
    intents = tuple(
        construct(AppIntentFact, i, {"run": _run(i)})
        for i in cast(list[IntentWire], getattr(value, "orphaned_intents", []))
    )
    obs_wire = cast(ObservationFactWire | None, getattr(value, "latest_observation", None))
    obs = _observation_fact(obs_wire) if obs_wire else None
    return construct(
        TargetRecovery,
        value,
        {
            "current_pointer": ptr,
            "orphaned_intents": intents,
            "latest_observation": obs,
        },
    )


def _recovery_object(value: TargetRecovery) -> JsonObject:
    return {
        "document_id": value.document_id,
        "status": value.status,
        "current_pointer": (
            _pointer_object(value.current_pointer) if value.current_pointer else None
        ),
        "orphaned_intents": [_intent_object(i) for i in value.orphaned_intents],
        "latest_observation": (
            _observation_fact_object(value.latest_observation) if value.latest_observation else None
        ),
        "recovery_required": value.recovery_required,
    }


def recovery_codec() -> PydanticCodec[TargetRecovery, RecoveryWire]:
    return PydanticCodec(
        RecoveryWire,
        _recovery,
        _recovery_object,
        json_mode=True,
        limits=_LIMITS,
    )


def prepare_payload(binding: BindingSpec, snapshot: SnapshotRef) -> JsonObject:
    return freeze_object(
        {
            "schema_version": "1",
            "binding": cast(JsonObject, asdict(binding)),
            "snapshot": cast(JsonObject, asdict(snapshot)),
        }
    )


class PublicationWire(model_shape(AppPublicationFact, {"run": RunWire})):
    pass


def publication_codec() -> PydanticCodec[AppPublicationFact, PublicationWire]:
    return PydanticCodec(
        PublicationWire,
        lambda v: construct(AppPublicationFact, v, {"run": _run(v)}),
        lambda v: {
            **cast(JsonObject, TypeAdapter(AppPublicationFact).dump_python(v, mode="json")),
            "run": BindingResultCodec().encode(v.run),
        },
        json_mode=True,
        limits=_LIMITS,
    )
