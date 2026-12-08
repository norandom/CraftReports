"""Immutable app external-effect facts, fsync durability, digest readback and recovery."""

import json
import os
import re
from collections.abc import Callable, Mapping, Sequence
from hashlib import sha256
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

from craftreport.application.ports import CommandContext, Facade
from craftreport.contracts import (
    Availability,
    ExpectedVersion,
    JsonObject,
    OperationKey,
    ReceiptState,
    ResourceRef,
    ResultReadback,
    StageState,
)
from craftreport.policies.values import CheckId, CheckScope, QualityEvaluation
from craftreport.reporting.ports import PreparationResult, ReportFailure
from craftreport.reporting.prepared import PreparedReport
from craftreport.runtime.values import RunPins
from craftreport_gridcraft.codecs import (
    intent_codec,
    mapping_pins_match,
    observation_fact_codec,
    pointer_codec,
    prepared_content_matches,
    publication_codec,
)
from craftreport_gridcraft.values import (
    AppIntentFact,
    AppIssue,
    AppObservationFact,
    AppPublicationFact,
    CurrentObservationPointer,
    TargetRecovery,
)

_TOKEN = re.compile(r"(?:[A-Za-z0-9_-]{1,64}|(?:publication-)?[0-9a-f]{32}[:_][0-9a-f-]{36})")


class FactUnavailable(RuntimeError):
    """Raised when a retained fact or index is torn, corrupt, or unreadable."""


def _unfreeze(value: object) -> object:
    if isinstance(value, Mapping):
        mapping = cast(Mapping[object, object], value)
        return {str(k): _unfreeze(v) for k, v in mapping.items()}
    if isinstance(value, (list, tuple)):
        seq = cast(Sequence[object], value)
        return [_unfreeze(v) for v in seq]
    return value


def _validate_token(value: str) -> None:
    if not _TOKEN.fullmatch(value):
        raise ValueError(f"Invalid identifier token: {value!r}")


def _safe_path(directory: Path, filename: str) -> Path:
    _validate_token(filename.removesuffix(".json"))
    target = (directory / filename.replace(":", "_")).resolve()
    if not target.is_relative_to(directory.resolve()):
        raise ValueError("Path traversal rejected")
    return target


def _canonical_write(dest: Path, tmp_dir: Path, data: bytes, expected_digest: str) -> None:
    tmp_path = tmp_dir / f"{uuid4().hex}.tmp"
    with open(tmp_path, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    tmp_path.replace(dest)
    actual_digest = sha256(dest.read_bytes()).hexdigest()
    if actual_digest != expected_digest:
        raise FactUnavailable(f"Digest mismatch after write: {actual_digest} != {expected_digest}")


def publication_digest(fact: AppPublicationFact) -> str:
    data = json.dumps(
        _unfreeze(publication_codec().encode(fact)), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return sha256(data).hexdigest()


class AppFacts:
    """Retain and verify immutable operation-linked facts under a private configured root."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).resolve()
        self.intents_dir, self.observations_dir, self.indexes_dir, self.tmp_dir = (
            self.root / d for d in ("intents", "observations", "indexes", "tmp")
        )
        for directory in (self.intents_dir, self.observations_dir, self.indexes_dir, self.tmp_dir):
            directory.mkdir(parents=True, exist_ok=True)

    def _read_item(self, directory: Path, ident: str, codec: Any, label: str) -> Any:
        dest = _safe_path(directory, f"{ident}.json")
        if not dest.is_file():
            return None
        try:
            content = dest.read_bytes()
            decoded = codec.decode(cast(JsonObject, json.loads(content.decode("utf-8"))))
            expected = json.dumps(
                _unfreeze(codec.encode(decoded)), sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            if sha256(content).hexdigest() != sha256(expected).hexdigest():
                raise FactUnavailable(f"Corrupt {label} fact: digest mismatch for {ident}")
            return decoded
        except (OSError, json.JSONDecodeError, UnicodeDecodeError, ValueError, KeyError) as error:
            raise FactUnavailable(f"Corrupt {label} fact for {ident}: {error}") from error

    def _write_item(
        self, directory: Path, ident: str, item: Any, codec: Any, label: str, immutable: bool = True
    ) -> Any:
        dest = _safe_path(directory, f"{ident}.json")
        data = json.dumps(
            _unfreeze(codec.encode(item)), sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        if immutable and dest.is_file():
            existing = self._read_item(directory, ident, codec, label)
            if existing == item:
                return existing
            raise ValueError(f"Immutable {label} cannot be altered")
        _canonical_write(dest, self.tmp_dir, data, sha256(data).hexdigest())
        verified = self._read_item(directory, ident, codec, label)
        if verified != item:
            raise FactUnavailable(f"Independent digest readback failed for {label}")
        return verified

    def record_intent(self, intent: AppIntentFact) -> AppIntentFact:
        return cast(
            AppIntentFact,
            self._write_item(
                self.intents_dir, intent.operation_id, intent, intent_codec(), "intent"
            ),
        )

    def read_intent(self, operation_id: str) -> AppIntentFact | None:
        return cast(
            AppIntentFact | None,
            self._read_item(self.intents_dir, operation_id, intent_codec(), "intent"),
        )

    def record_observation(self, fact: AppObservationFact) -> AppObservationFact:
        return cast(
            AppObservationFact,
            self._write_item(
                self.observations_dir,
                fact.operation_id,
                fact,
                observation_fact_codec(),
                "observation",
            ),
        )

    def read_observation(self, operation_id: str) -> AppObservationFact | None:
        return cast(
            AppObservationFact | None,
            self._read_item(
                self.observations_dir, operation_id, observation_fact_codec(), "observation"
            ),
        )

    def retain_effect(self, fact: AppObservationFact) -> AppObservationFact:
        """Retain a partial/ambiguous effect and point its document at it for recovery."""
        fact = self.record_observation(fact)
        self.update_current_index(
            CurrentObservationPointer(
                fact.target.identity.document_id,
                fact.operation_id,
                fact.target,
                fact.run,
                fact.revision,
                fact.outcome,
                fact.content_digest,
                fact.created_at,
            )
        )
        return fact

    def update_current_index(self, pointer: CurrentObservationPointer) -> CurrentObservationPointer:
        return cast(
            CurrentObservationPointer,
            self._write_item(
                self.indexes_dir, pointer.document_id, pointer, pointer_codec(), "index", False
            ),
        )

    def read_current_index(self, document_id: str) -> CurrentObservationPointer | None:
        return cast(
            CurrentObservationPointer | None,
            self._read_item(self.indexes_dir, document_id, pointer_codec(), "index"),
        )

    def find_orphaned_intents(self, document_id: str | None = None) -> tuple[AppIntentFact, ...]:
        orphans: list[AppIntentFact] = []
        for path in sorted(self.intents_dir.glob("*.json")):
            intent = self.read_intent(path.stem)
            if intent and (
                document_id is None or intent.target.identity.document_id == document_id
            ):
                stem = intent.operation_id.replace(":", "_")
                if not (
                    (self.observations_dir / f"{stem}.json").is_file()
                    or (self.observations_dir / f"publication-{stem}.json").is_file()
                ):
                    orphans.append(intent)
        return tuple(orphans)

    def inspect_target_recovery(self, document_id: str) -> TargetRecovery:
        pointer = self.read_current_index(document_id)
        orphans = self.find_orphaned_intents(document_id)
        latest_obs = self.read_observation(pointer.operation_id) if pointer else None
        if pointer is None:
            for path in self.observations_dir.glob("*.json"):
                if path.stem.startswith("publication-"):
                    continue
                obs = self.read_observation(path.stem)
                if obs and obs.target.identity.document_id == document_id:
                    return TargetRecovery(document_id, "index_stale", None, orphans, obs, True)
            if orphans:
                return TargetRecovery(document_id, "orphan_intent", None, orphans, None, True)
            return TargetRecovery(document_id, "missing", None, (), None, False)
        if orphans:
            return TargetRecovery(document_id, "orphan_intent", pointer, orphans, latest_obs, True)
        if pointer.outcome in ("ambiguous", "partial", "failed"):
            return TargetRecovery(document_id, pointer.outcome, pointer, (), latest_obs, True)
        return TargetRecovery(document_id, "clean", pointer, (), latest_obs, False)

    def record_publication(self, fact: AppPublicationFact) -> AppPublicationFact:
        self.read_publication_bytes(fact)
        self._write_item(
            self.observations_dir,
            "publication-" + fact.operation_id,
            fact,
            publication_codec(),
            "publication",
        )
        self._write_item(
            self.indexes_dir,
            "publication-" + fact.destination_id,
            fact,
            publication_codec(),
            "publication slot",
            False,
        )
        for dependency in dict.fromkeys(ref.operation_id for ref in fact.dependencies):
            directory = self._citations(dependency)
            directory.mkdir(parents=True, exist_ok=True)
            self._write_item(directory, fact.operation_id, fact, publication_codec(), "citation")
        return fact

    def _citations(self, dependency_id: str) -> Path:
        _validate_token(dependency_id)
        return self.indexes_dir / "cited" / dependency_id.replace(":", "_")

    def citing_publications(self, dependency_id: str) -> tuple[AppPublicationFact, ...]:
        """Publications citing one dependency operation; bounded to its own cited-by index.

        A corrupt entry, or one without its matching immutable publication, raises.
        """
        directory = self._citations(dependency_id)
        cited: list[AppPublicationFact] = []
        for path in sorted(directory.glob("*.json")):
            fact = cast(
                AppPublicationFact,
                self._read_item(directory, path.stem, publication_codec(), "citation"),
            )
            if self.read_publication(fact.operation_id) != fact:
                raise FactUnavailable("Citation has no matching immutable publication")
            cited.append(fact)
        return tuple(cited)

    def read_publication(self, operation_id: str) -> AppPublicationFact | None:
        return cast(
            AppPublicationFact | None,
            self._read_item(
                self.observations_dir,
                "publication-" + operation_id,
                publication_codec(),
                "publication",
            ),
        )

    def read_publication_slot(self, destination_id: str) -> AppPublicationFact | None:
        fact = cast(
            AppPublicationFact | None,
            self._read_item(
                self.indexes_dir,
                "publication-" + destination_id,
                publication_codec(),
                "publication slot",
            ),
        )
        if fact is not None and self.read_publication(fact.operation_id) != fact:
            raise FactUnavailable("Publication slot has no matching immutable fact")
        return fact

    def read_publication_bytes(self, fact: AppPublicationFact) -> bytes:
        _validate_token(fact.staged_id)
        directory = self.root / "staging"
        path = (directory / f"{fact.staged_id}.xlsx").resolve()
        if not path.is_relative_to(directory.resolve()):
            raise FactUnavailable("Private staging identity escaped its root")
        try:
            with path.open("rb") as stream:
                data = stream.read(fact.size + 1)
        except OSError as error:
            raise FactUnavailable("Retained publication bytes unavailable") from error
        if len(data) != fact.size or sha256(data).hexdigest() != fact.bytes_digest:
            raise FactUnavailable("Retained publication bytes corrupt")
        return data


def _prep_matches(prep: PreparedReport, qual: QualityEvaluation, run: RunPins) -> bool:
    return (
        prepared_content_matches(prep)
        and mapping_pins_match(prep, qual, run)
        and (
            prep.snapshot,
            prep.definition,
            prep.template,
            prep.theme,
            prep.pack.version_pin,
            prep.content_digest,
        )
        == (run.snapshot, run.definition, run.template, run.theme, run.pack, run.prepared_digest)
    )


async def _verify_prep_receipt(facade: Facade, principal: Any, run: RunPins) -> Any | AppIssue:
    r = await facade.inspect(principal, run.prepared_operation_id)
    if (
        not r
        or getattr(r, "state", None) is not ReceiptState.COMPLETE
        or getattr(r, "operation", None) != OperationKey("reports.prepare", "1")
        or getattr(r, "result_ref", None) != run.prepared_result_ref
        or getattr(r, "result_availability", None) is not Availability.AVAILABLE
    ):
        return AppIssue("conflict", ("preparation", "receipt"), stage="admit")
    return r


def _valid_orig(
    stage: Any, expected: set[ResourceRef], run: RunPins
) -> tuple[ExpectedVersion, ...] | None:
    orig = stage.evidence[0].resource_versions
    if any(e.resource_versions != orig for e in stage.evidence):
        return None
    if len(orig) != 3 or {v.resource for v in orig} != expected:
        return None
    snap = next((v for v in orig if v.resource.kind == "snapshot"), None)
    return orig if snap and snap.version == run.snapshot.content_digest else None


def _verify_receipt_resources_and_stage(
    receipt: Any, expected: tuple[ResourceRef, ...], run: RunPins
) -> tuple[ExpectedVersion, ...] | AppIssue:
    exp_set = set(expected)
    if len(receipt.resources) != 3 or set(receipt.resources) != exp_set:
        return AppIssue("conflict", ("preparation", "resources"), stage="admit")
    stage = next(
        (
            s
            for s in receipt.stages
            if s.stage == "prepared" and s.state is StageState.PASSED and s.evidence
        ),
        None,
    )
    if not stage:
        return AppIssue("conflict", ("preparation", "stage"), stage="admit")
    if not (orig := _valid_orig(stage, exp_set, run)):
        return AppIssue("conflict", ("preparation", "source_pins"), stage="admit")
    return orig


async def _verify_evidence_and_scope(
    context: CommandContext,
    receipt: Any,
    qual: QualityEvaluation,
    prep: PreparedReport,
    run: RunPins,
    orig: tuple[ExpectedVersion, ...],
) -> CheckScope | AppIssue:
    statuses = await context.services.reads.evidence.inspect(receipt.evidence)
    if any(
        s.availability is not Availability.AVAILABLE or s.verification is not StageState.PASSED
        for s in statuses
    ):
        return AppIssue("unavailable", ("preparation", "evidence"), stage="admit")
    scope = CheckScope(prep.content_digest, orig, None, None, run.validation_scope)
    tgt = {CheckId.DEFINITION, CheckId.BINDINGS, CheckId.SEMANTIC_RESOLUTION}
    if any(f.check_id in tgt and f.scope != scope for f in qual.findings):
        return AppIssue("conflict", ("preparation", "finding_scope"), stage="admit")
    return scope


async def verify_preparation_scope(
    context: CommandContext,
    run: RunPins,
    facade: Facade,
    decode_result: Callable[[JsonObject], PreparationResult | ReportFailure],
) -> tuple[PreparedReport, QualityEvaluation, CheckScope] | AppIssue:
    if isinstance(receipt := await _verify_prep_receipt(facade, context.principal, run), AppIssue):
        return receipt
    if not isinstance(
        res := await facade.read_result(context.principal, run.prepared_operation_id),
        ResultReadback,
    ):
        return AppIssue("unavailable", ("preparation", "result"), stage="admit")
    decoded = decode_result(res.value)
    if not isinstance(decoded, PreparationResult) or not _prep_matches(
        decoded.prepared, decoded.quality, run
    ):
        return AppIssue("conflict", ("preparation", "pins"), stage="admit")
    prep, qual = decoded.prepared, decoded.quality
    p = f"{run.pack.identity}@{run.pack.version}"
    expected = (
        ResourceRef("report_pack_source", p),
        ResourceRef("report_pack_artifact_scope", p),
        ResourceRef("snapshot", f"{run.snapshot.feed_id}:{run.snapshot.producer_version}"),
    )
    if isinstance(orig := _verify_receipt_resources_and_stage(receipt, expected, run), AppIssue):
        return orig
    if isinstance(
        scope := await _verify_evidence_and_scope(context, receipt, qual, prep, run, orig),
        AppIssue,
    ):
        return scope
    return prep, qual, scope
