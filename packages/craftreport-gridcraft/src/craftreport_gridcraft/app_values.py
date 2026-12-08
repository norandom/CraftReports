"""Frozen configured browser, observation and app-byte identities; no live handles."""

from dataclasses import dataclass
from pathlib import PurePosixPath, PureWindowsPath
from typing import Literal
from urllib.parse import urlsplit

from craftreport.contracts.identity import (
    ExpectedVersion,
    OperationKey,
    ResourceRef,
    check_preconditions,
)
from craftreport.contracts.outcomes import EffectDisposition, EvidenceRef, StageResult, StageState
from craftreport.contracts.pins import VersionPin
from craftreport.contracts.values import require_immutable
from craftreport.policies.values import CheckId, CheckObservation
from craftreport.runtime.values import RunPins, TargetIdentity


def text(value: str) -> None:
    if type(value) is not str or not value.strip() or len(value.encode()) > 65536:
        raise ValueError("Expected bounded nonempty identity")


def texts(*values: str) -> None:
    for v in values:
        text(v)


def digest(value: str) -> None:
    VersionPin("digest", "1", value)


def digests(*values: str) -> None:
    for v in values:
        digest(v)


def count(value: int, maximum: int) -> None:
    if type(value) is not int or not 0 < value <= maximum:
        raise ValueError("Expected bounded positive integer")


def origin(value: str) -> None:
    text(value)
    parsed = urlsplit(value)
    if value != f"{parsed.scheme}://{parsed.netloc}":
        raise ValueError("Origin must be exact, without path/query/fragment")
    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Expected exact HTTP origin without credentials or path")
    if parsed.port is not None and not 0 < parsed.port <= 65535:
        raise ValueError("Invalid origin port")


@dataclass(frozen=True, slots=True)
class AppSettings:
    origin: str
    deployment_id: str
    context_id: str
    principal_id: str
    artifact_root: str
    destination_ids: tuple[str, ...]
    archive_digest: str
    javascript_digest: str
    wasm_digest: str
    profile_pin: VersionPin
    owns_context: bool = True
    action_seconds: int = 60
    operation_seconds: int = 180
    refresh_seconds: int = 10
    stale_seconds: int = 30
    max_compressed_bytes: int = 4194304
    max_uncompressed_bytes: int = 33554432
    max_zip_members: int = 256

    def __post_init__(self) -> None:
        require_immutable(self)
        origin(self.origin)
        texts(
            self.deployment_id,
            self.context_id,
            self.principal_id,
            self.artifact_root,
            *self.destination_ids,
        )
        if not (
            PurePosixPath(self.artifact_root).is_absolute()
            or PureWindowsPath(self.artifact_root).is_absolute()
        ):
            raise ValueError("Configured artifact root must be absolute")
        if (
            type(self.destination_ids) is not tuple
            or not self.destination_ids
            or len(set(self.destination_ids)) != len(self.destination_ids)
        ):
            raise ValueError("Explicit unique destination allowlist required")
        if type(self.owns_context) is not bool or type(self.profile_pin) is not VersionPin:
            raise ValueError("Invalid context ownership/profile")
        digests(self.archive_digest, self.javascript_digest, self.wasm_digest)
        for value, maximum in (
            (self.action_seconds, 60),
            (self.operation_seconds, 180),
            (self.refresh_seconds, 2**31 - 1),
            (self.stale_seconds, 2**31 - 1),
            (self.max_compressed_bytes, 4194304),
            (self.max_uncompressed_bytes, 33554432),
            (self.max_zip_members, 256),
        ):
            count(value, maximum)
        if self.action_seconds > self.operation_seconds:
            raise ValueError("Action deadline exceeds operation deadline")


@dataclass(frozen=True, slots=True)
class BrowserTarget:
    identity: TargetIdentity
    deployment_id: str
    context_id: str
    page_id: str
    navigation_generation: int
    origin: str
    archive_digest: str
    javascript_digest: str
    wasm_digest: str
    profile_pin: VersionPin
    document_marker: str

    def __post_init__(self) -> None:
        require_immutable(self)
        if (
            type(self.identity) is not TargetIdentity
            or self.identity.mode != "browser"
            or type(self.profile_pin) is not VersionPin
        ):
            raise ValueError("Exact browser target/profile required")
        texts(self.deployment_id, self.context_id, self.page_id, self.document_marker)
        origin(self.origin)
        count(self.navigation_generation, 2**63 - 1)
        digests(self.archive_digest, self.javascript_digest, self.wasm_digest)


def evidence(values: tuple[EvidenceRef, ...]) -> None:
    if type(values) is not tuple or not values or any(type(v) is not EvidenceRef for v in values):
        raise ValueError("Actual immutable evidence references required")


@dataclass(frozen=True, slots=True)
class TargetObservation:
    target: BrowserTarget
    run: RunPins
    revision: int
    before_fingerprint: str
    after_fingerprint: str
    outside_fingerprint: str
    findings: tuple[CheckObservation, ...]
    evidence: tuple[EvidenceRef, ...]

    def __post_init__(self) -> None:
        require_immutable(self)
        matched(self.target, self.run)
        count(self.revision, 2**63 - 1)
        digests(self.before_fingerprint, self.after_fingerprint, self.outside_fingerprint)
        evidence(self.evidence)
        if not self.findings or any(
            type(f) is not CheckObservation
            or f.check_id not in (CheckId.LAYOUT_FIT, CheckId.TARGET_CONSISTENCY)
            or f.scope.content_digest != self.run.prepared_digest
            or f.scope.validation_scope_digest != self.run.validation_scope
            or f.scope.target is None
            or f.scope.target.resource.kind != "app_document"
            or f.scope.target.resource.identity != self.target.identity.document_id
            or f.scope.artifact_digest is not None
            for f in self.findings
        ):
            raise ValueError("Exact run-scoped observations required")


def matched(target: BrowserTarget, run: RunPins) -> None:
    if (
        type(target) is not BrowserTarget
        or type(run) is not RunPins
        or target.identity != run.target
    ):
        raise ValueError("Target differs from pinned run")


@dataclass(frozen=True, slots=True)
class SavedCandidate:
    target: BrowserTarget
    run: RunPins
    purpose: Literal["inspection", "export"]
    bytes_digest: str
    size: int
    capture_fact: EvidenceRef

    def __post_init__(self) -> None:
        require_immutable(self)
        matched(self.target, self.run)
        digest(self.bytes_digest)
        count(self.size, 4194304)
        if (
            self.purpose not in ("inspection", "export")
            or type(self.capture_fact) is not EvidenceRef
        ):
            raise ValueError("Invalid app capture fact")


@dataclass(frozen=True, slots=True)
class StagedArtifact:
    staged_id: str
    candidate: SavedCandidate
    staging_path: str
    bytes_digest: str
    size: int
    stage_fact: EvidenceRef

    def __post_init__(self) -> None:
        require_immutable(self)
        texts(self.staged_id, self.staging_path)
        digest(self.bytes_digest)
        count(self.size, 4194304)
        if type(self.candidate) is not SavedCandidate or self.candidate.purpose != "export":
            raise ValueError("Only exported candidates can identify staged artifacts")
        if self.bytes_digest != self.candidate.bytes_digest or self.size != self.candidate.size:
            raise ValueError("Staged artifact must match candidate digest and size")
        if type(self.stage_fact) is not EvidenceRef or self.stage_fact.scope != "artifact-stage":
            raise ValueError("Invalid staged artifact evidence")


@dataclass(frozen=True, slots=True)
class ArtifactRef:
    artifact_id: str
    destination_id: str
    candidate: SavedCandidate
    evidence: tuple[EvidenceRef, ...]

    def __post_init__(self) -> None:
        require_immutable(self)
        texts(self.artifact_id, self.destination_id)
        if type(self.candidate) is not SavedCandidate or self.candidate.purpose != "export":
            raise ValueError("Only exported candidates can identify published artifacts")
        evidence(self.evidence)


@dataclass(frozen=True, slots=True)
class AppPublicationFact:
    operation_id: str
    operation: OperationKey
    subject: str
    deployment_id: str
    artifact_id: str
    destination_id: str
    staged_id: str
    target: BrowserTarget
    run: RunPins
    bytes_digest: str
    size: int
    preconditions: tuple[ExpectedVersion, ...]
    observed_versions: tuple[ExpectedVersion, ...]
    stages: tuple[StageResult, ...]
    effect: EffectDisposition

    def __post_init__(self) -> None:
        require_immutable(self)
        matched(self.target, self.run)
        texts(self.operation_id, self.subject, self.deployment_id)
        for value in (self.artifact_id, self.destination_id, self.staged_id):
            text(value)
            if "/" in value or "\\" in value or value in (".", ".."):
                raise ValueError("Opaque artifact identity required")
        digest(self.bytes_digest)
        count(self.size, 4194304)
        if self.deployment_id != self.target.deployment_id:
            raise ValueError("Publication deployment differs from target")
        if type(self.operation) is not OperationKey or type(self.effect) is not EffectDisposition:
            raise ValueError("Typed operation and actual disposition required")
        check_preconditions(self.preconditions)
        check_preconditions(self.observed_versions)
        before = {p.resource for p in self.preconditions}
        after = {p.resource for p in self.observed_versions}
        if not before or before != after:
            raise ValueError("Complete original and observed resource sets required")
        if not self.stages or any(type(s) is not StageResult for s in self.stages):
            raise ValueError("Actual stage outcomes required")
        _publication_scope(self)

    @property
    def dependencies(self) -> tuple[EvidenceRef, ...]:
        return tuple(ref for stage in self.stages for ref in stage.evidence)


def _publication_scope(fact: AppPublicationFact) -> None:
    versions = {pin.resource: pin.version for pin in fact.observed_versions}
    artifact = ResourceRef("gridcraft_artifact", fact.destination_id)
    destination = ResourceRef("gridcraft_destination", fact.destination_id)
    document = ResourceRef("gridcraft_document", fact.target.identity.document_id)
    if not {artifact, destination, document} <= versions.keys():
        raise ValueError("Exact document, artifact slot and destination pins required")
    if fact.operation != OperationKey("gridcraft.export", "1"):
        raise ValueError("Actual export operation key required")
    stages = {stage.stage: stage.state for stage in fact.stages}
    if len(stages) != len(fact.stages):
        raise ValueError("Duplicate publication stages")
    if fact.effect is EffectDisposition.APPLIED:
        required = {
            "prepared",
            "capture",
            "stage",
            "inspect",
            "reopen",
            "quality_evaluated",
            "publish",
        }
        if not required <= stages.keys() or any(
            s is not StageState.PASSED for s in stages.values()
        ):
            raise ValueError("Applied publication requires passed stages")
        if not next(stage for stage in fact.stages if stage.stage == "prepared").evidence:
            raise ValueError("Prepared publication dependency required")
        if versions[artifact] != fact.artifact_id or versions[destination] != fact.bytes_digest:
            raise ValueError("Applied publication versions differ from observed bytes/identity")
