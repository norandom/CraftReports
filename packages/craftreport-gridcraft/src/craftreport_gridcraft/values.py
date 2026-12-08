"""App-owned immutable candidate values, without pending runtime substitutes."""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256
from typing import Literal

from craftreport.contracts.outcomes import EvidenceRef
from craftreport.contracts.pins import VersionPin
from craftreport.contracts.values import require_immutable
from craftreport.policies.values import QualityEvaluation
from craftreport.reporting.prepared import PreparedReport
from craftreport.runtime.values import RunPins
from craftreport.themes.values import SemanticRole
from craftreport_gridcraft.app_values import (
    AppPublicationFact as AppPublicationFact,
)
from craftreport_gridcraft.app_values import (
    AppSettings as AppSettings,
)
from craftreport_gridcraft.app_values import (
    ArtifactRef as ArtifactRef,
)
from craftreport_gridcraft.app_values import (
    BrowserTarget as BrowserTarget,
)
from craftreport_gridcraft.app_values import (
    SavedCandidate as SavedCandidate,
)
from craftreport_gridcraft.app_values import (
    StagedArtifact as StagedArtifact,
)
from craftreport_gridcraft.app_values import (
    TargetObservation as TargetObservation,
)
from craftreport_gridcraft.app_values import (
    count,
    digest,
    evidence,
    matched,
    text,
)


def _compute_digest(obj: object, *parts: object) -> None:
    current = getattr(obj, "content_digest", "")
    if not current:
        computed = sha256(":".join(str(p or "") for p in parts).encode("utf-8")).hexdigest()
        object.__setattr__(obj, "content_digest", computed)
    else:
        digest(current)


def _fact_base_check(obj: object, target: BrowserTarget, run: RunPins, rev: int, *ids: str) -> None:
    require_immutable(obj)
    for i in ids:
        text(i)
    matched(target, run)
    count(rev, 2**63 - 1)


def _obs_cand_digests(
    obs: TargetObservation | None, cand: SavedCandidate | None
) -> tuple[str, str]:
    if (obs and type(obs) is not TargetObservation) or (cand and type(cand) is not SavedCandidate):
        raise ValueError("Invalid target observation or candidate")
    return (obs.after_fingerprint if obs else "", cand.bytes_digest if cand else "")


@dataclass(frozen=True, slots=True)
class DiscoverRequest:
    def __post_init__(self) -> None:
        require_immutable(self)


@dataclass(frozen=True, slots=True)
class OpenReportRequest:
    run: RunPins
    target: BrowserTarget

    def __post_init__(self) -> None:
        require_immutable(self)
        matched(self.target, self.run)


@dataclass(frozen=True, slots=True)
class _VersionedRequest:
    run: RunPins
    expected_version: int

    def __post_init__(self) -> None:
        require_immutable(self)
        count(self.expected_version, 2**63 - 1)


@dataclass(frozen=True, slots=True)
class ApplyRequest(_VersionedRequest):
    pass


@dataclass(frozen=True, slots=True)
class VerifyRequest(_VersionedRequest):
    pass


@dataclass(frozen=True, slots=True)
class ExportRequest(_VersionedRequest):
    destination_id: str
    overwrite: bool = False
    expected_digest: str | None = None
    requested_designation: Literal["draft", "validated"] = "validated"

    def __post_init__(self) -> None:
        _VersionedRequest.__post_init__(self)
        text(self.destination_id)
        if type(self.overwrite) is not bool or self.requested_designation not in (
            "draft",
            "validated",
        ):
            raise ValueError("Invalid export parameters")
        if self.expected_digest is not None:
            digest(self.expected_digest)


@dataclass(frozen=True, slots=True)
class AppInspectRequest:
    document_id: str

    def __post_init__(self) -> None:
        require_immutable(self)
        text(self.document_id)


DECLARATION = json.dumps(
    {
        "release": "0.7.0",
        "archive": "ad10af2baf9c7ed4ccbd81e32b37698f5075cdf4f26b726fee7fc7938a3a8d27",
        "javascript": "cd4d0aa76dfb703870a6b5dbf63c88217221ebb7aac5c491f51c0e1b2d8fcbd9",
        "wasm": "d1f2cfa583aea14443f0f68ee55403c18296cae237d1cfa7a2fdc3d886d4eb74",
        "browser": "Chromium 156.0.8078.4; Windows headless SwiftShader; 1600x1100",
        "shape": [4, 3, 4, 1],
        "owned": "Report!A1:L40",
        "chart": "A18:H38",
        "numbers": [0, 9999],
        "category_serialized_utf8_bytes": 16,
        "literal_serialized_utf8_bytes": 32,
        "excluded_unicode_categories": ["Cc", "Cf", "Cs", "Zl", "Zp"],
        "summary_serialized_utf8_bytes": 1024,
        "theme": (
            "public/gridcraft-fixed-theme@1.0.0:"
            "f8c0a8b07dae4377cc31f62de1bf9d76e027a239a73535fa6762e4e57ed5d980"
        ),
        "table": (
            "report_table; category/Category/text/row_label; "
            "value/Value/int64/output; literal/Literal/text/note"
        ),
        "chart_source": (
            "report_line; series/Series/series_value/int64/nullable/output; "
            "Report!$G$5; Report!$F$6:$F$9; Report!$G$6:$G$9; gap=1"
        ),
    },
    sort_keys=True,
    separators=(",", ":"),
)


@dataclass(frozen=True, slots=True)
class Profile:
    pin: VersionPin
    operation_status: Literal["untested"] = "untested"

    def __post_init__(self) -> None:
        if type(self.pin) is not VersionPin or self.operation_status != "untested":
            raise ValueError("Profile support requires accepted real-effect evidence")


PROFILE = Profile(
    VersionPin("gridcraft/browser-fixed", "1.0.0", sha256(DECLARATION.encode()).hexdigest())
)


def profile_matches(target: BrowserTarget) -> bool:
    declaration: dict[str, object] = json.loads(DECLARATION)
    return target.profile_pin == PROFILE.pin and (
        target.archive_digest,
        target.javascript_digest,
        target.wasm_digest,
    ) == (declaration["archive"], declaration["javascript"], declaration["wasm"])


@dataclass(frozen=True, slots=True)
class OwnedLayout:
    target: BrowserTarget
    run: RunPins

    @property
    def profile(self) -> Profile:
        return Profile(self.target.profile_pin)

    @property
    def document_marker(self) -> str:
        return self.target.document_marker

    @property
    def prepared_digest(self) -> str:
        return self.run.prepared_digest

    def __post_init__(self) -> None:
        _fact_base_check(
            self,
            self.target,
            self.run,
            self.target.navigation_generation,
            self.target.deployment_id,
            self.target.context_id,
            self.target.page_id,
            self.document_marker,
        )
        VersionPin("prepared", "1", self.prepared_digest)


@dataclass(frozen=True, slots=True)
class Cell:
    address: str
    value: str | int | None
    role: SemanticRole


@dataclass(frozen=True, slots=True)
class MappingPlan:
    prepared: PreparedReport
    quality: QualityEvaluation
    layout: OwnedLayout
    cells: tuple[Cell, ...]


_ISSUE_CODES = ("unsupported", "untested", "limit", "conflict", "unavailable")
_ISSUE_STAGES = (
    "admit",
    "bootstrap",
    "observe",
    "mutate",
    "capture",
    "stage",
    "inspect",
    "reopen",
    "publish",
)
_ISSUE_EFFECTS = ("none", "partial", "unknown")


@dataclass(frozen=True, slots=True)
class AppIssue:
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
    ] = "admit"
    effect: Literal["none", "partial", "unknown"] = "none"

    def __post_init__(self) -> None:
        require_immutable(self)
        if (
            self.code not in _ISSUE_CODES
            or self.stage not in _ISSUE_STAGES
            or self.effect not in _ISSUE_EFFECTS
        ):
            raise ValueError("Invalid app issue")
        if type(self.location) is not tuple or any(
            type(part) not in (str, int) for part in self.location
        ):
            raise ValueError("Immutable typed issue location required")


@dataclass(frozen=True, slots=True)
class AppIntentFact:
    operation_id: str
    subject: str
    deployment_id: str
    target: BrowserTarget
    run: RunPins
    revision: int
    purpose: Literal["apply", "export", "inspect"]
    created_at: str
    content_digest: str = ""

    def __post_init__(self) -> None:
        _fact_base_check(
            self,
            self.target,
            self.run,
            self.revision,
            self.operation_id,
            self.subject,
            self.deployment_id,
            self.created_at,
        )
        if self.purpose not in ("apply", "export", "inspect"):
            raise ValueError("Invalid app intent purpose")
        _compute_digest(
            self,
            self.operation_id,
            self.subject,
            self.deployment_id,
            self.target.identity.document_id,
            self.run.run_id,
            self.revision,
            self.purpose,
            self.created_at,
        )


@dataclass(frozen=True, slots=True)
class AppObservationFact:
    operation_id: str
    subject: str
    deployment_id: str
    target: BrowserTarget
    run: RunPins
    revision: int
    outcome: Literal["complete", "partial", "ambiguous", "failed"]
    observation: TargetObservation | None = None
    candidate: SavedCandidate | None = None
    evidence: tuple[EvidenceRef, ...] = ()
    reason_code: str | None = None
    created_at: str = ""
    content_digest: str = ""
    # Owning principal. None only for facts stored before it was recorded; such facts
    # never satisfy evidence inspection (see AppEvidenceReader).
    principal_id: str | None = None

    def __post_init__(self) -> None:
        _fact_base_check(
            self,
            self.target,
            self.run,
            self.revision,
            self.operation_id,
            self.subject,
            self.deployment_id,
        )
        if self.outcome not in ("complete", "partial", "ambiguous", "failed"):
            raise ValueError("Invalid app observation outcome")
        obs_d, cand_d = _obs_cand_digests(self.observation, self.candidate)
        if self.evidence:
            evidence(self.evidence)
        if self.reason_code:
            text(self.reason_code)
        if self.created_at:
            text(self.created_at)
        if self.principal_id is not None:
            text(self.principal_id)
        _compute_digest(
            self,
            self.operation_id,
            self.subject,
            self.deployment_id,
            self.target.identity.document_id,
            self.run.run_id,
            self.revision,
            self.outcome,
            obs_d,
            cand_d,
            self.reason_code,
            self.created_at,
            *(() if self.principal_id is None else (self.principal_id,)),
        )


@dataclass(frozen=True, slots=True)
class CurrentObservationPointer:
    document_id: str
    operation_id: str
    target: BrowserTarget
    run: RunPins
    revision: int
    outcome: Literal["complete", "partial", "ambiguous", "failed"]
    fact_digest: str
    updated_at: str = ""
    content_digest: str = ""

    def __post_init__(self) -> None:
        _fact_base_check(
            self,
            self.target,
            self.run,
            self.revision,
            self.document_id,
            self.operation_id,
        )
        if self.target.identity.document_id != self.document_id:
            raise ValueError("Target document_id mismatch")
        if self.outcome not in ("complete", "partial", "ambiguous", "failed"):
            raise ValueError("Invalid pointer outcome")
        digest(self.fact_digest)
        if self.updated_at:
            text(self.updated_at)
        _compute_digest(
            self,
            self.document_id,
            self.operation_id,
            self.run.run_id,
            self.revision,
            self.outcome,
            self.fact_digest,
            self.updated_at,
        )


_RECOVERY_STATUSES = (
    "clean",
    "orphan_intent",
    "ambiguous",
    "partial",
    "index_stale",
    "missing",
    "failed",
)


@dataclass(frozen=True, slots=True)
class TargetRecovery:
    document_id: str
    status: Literal[
        "clean", "orphan_intent", "ambiguous", "partial", "index_stale", "missing", "failed"
    ]
    current_pointer: CurrentObservationPointer | None
    orphaned_intents: tuple[AppIntentFact, ...]
    latest_observation: AppObservationFact | None
    recovery_required: bool

    def __post_init__(self) -> None:
        require_immutable(self)
        text(self.document_id)
        if self.status not in _RECOVERY_STATUSES or type(self.recovery_required) is not bool:
            raise ValueError("Invalid recovery parameters")
