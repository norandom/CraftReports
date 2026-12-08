"""Composed app resources, execution guard with outer sorted locks, and evidence routing."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import cast

from craftreport.application.ports import (
    EvidenceReader,
    ExecutionGuard,
    GuardAcquisitionError,
    GuardLease,
    ResourceEffects,
    ResourceReader,
)
from craftreport.application.service_values import (
    GuardCurrent,
    GuardLost,
    Missing,
    ResourceEffect,
    ResourceSnapshot,
    ServiceUnavailable,
    VersionConflict,
)
from craftreport.contracts.identity import ExpectedVersion, OperationKey, ResourceRef
from craftreport.contracts.outcomes import (
    Availability,
    EffectDisposition,
    EvidenceRef,
    EvidenceStatus,
    StageState,
)
from craftreport.contracts.values import JsonObject, freeze_object
from craftreport_gridcraft.facts import AppFacts, FactUnavailable, publication_digest
from craftreport_gridcraft.values import AppObservationFact, AppPublicationFact, AppSettings

APP_RESOURCE_KINDS = frozenset(
    {"gridcraft_document", "gridcraft_artifact", "gridcraft_destination"}
)
APP_EVIDENCE_SCOPES = frozenset(
    {"gridcraft", "browser_observation", "gridcraft_fact", "app_observation", "app-observation"}
)


class AppResourceReader(ResourceReader):
    """Route gridcraft_document and gridcraft_artifact to local durable facts; delegate others."""

    def __init__(
        self, upstream: ResourceReader, facts: AppFacts, settings: AppSettings | None = None
    ) -> None:
        self._upstream = upstream
        self._facts = facts
        self.settings = settings

    async def read(self, resource: ResourceRef) -> ResourceSnapshot | Missing | ServiceUnavailable:
        if resource.kind not in APP_RESOURCE_KINDS:
            return await self._upstream.read(resource)
        if resource.kind == "gridcraft_document":
            return self._read_document(resource)
        if self.settings is None:
            return (
                Missing()
                if resource.kind == "gridcraft_artifact"
                else ServiceUnavailable("settings")
            )
        if resource.identity not in self.settings.destination_ids:
            return ServiceUnavailable("destination_authority")
        if resource.kind == "gridcraft_destination":
            return self._read_destination(resource)
        try:
            fact = self._facts.read_publication_slot(resource.identity)
            if fact is None:
                return Missing()
            if (
                fact.subject != self.settings.principal_id
                or fact.deployment_id != self.settings.deployment_id
                or fact.effect is not EffectDisposition.APPLIED
            ):
                return ServiceUnavailable("publication_authority")
            self._facts.read_publication_bytes(fact)
            return ResourceSnapshot(
                ExpectedVersion(resource, fact.artifact_id),
                freeze_object(
                    {
                        "artifact_id": fact.artifact_id,
                        "bytes_digest": fact.bytes_digest,
                        "operation_id": fact.operation_id,
                        "fact_digest": publication_digest(fact),
                    }
                ),
            )
        except (FactUnavailable, OSError, ValueError):
            return ServiceUnavailable("publication_fact")

    def _read_destination(
        self, resource: ResourceRef
    ) -> ResourceSnapshot | Missing | ServiceUnavailable:
        assert self.settings is not None
        root = Path(self.settings.artifact_root).resolve()
        name = resource.identity
        if not name.endswith(".xlsx"):
            name += ".xlsx"
        try:
            destination = (root / name).resolve()
            if not destination.is_relative_to(root):
                return ServiceUnavailable("destination_containment")
            with destination.open("rb") as stream:
                content = stream.read(self.settings.max_compressed_bytes + 1)
            if len(content) > self.settings.max_compressed_bytes:
                return ServiceUnavailable("destination_size")
        except FileNotFoundError:
            return Missing()
        except OSError:
            return ServiceUnavailable("destination_read")
        digest = sha256(content).hexdigest()
        return ResourceSnapshot(
            ExpectedVersion(resource, digest),
            freeze_object({"bytes_digest": digest, "size": len(content)}),
        )

    def _read_document(
        self, resource: ResourceRef
    ) -> ResourceSnapshot | Missing | ServiceUnavailable:
        try:
            pointer = self._facts.read_current_index(resource.identity)
            obs = self._facts.read_observation(pointer.operation_id) if pointer else None
        except FactUnavailable:
            return ServiceUnavailable("gridcraft_facts")
        if pointer is None or obs is None:
            return Missing()
        content = {
            "document_id": pointer.document_id,
            "operation_id": pointer.operation_id,
            "revision": pointer.revision,
            "outcome": pointer.outcome,
            "fact_digest": pointer.fact_digest,
            "content_digest": pointer.content_digest,
        }
        return ResourceSnapshot(
            ExpectedVersion(resource, str(pointer.revision)),
            freeze_object(content),
        )


async def _check_pins(
    resources: ResourceReader,
    all_pins: tuple[ExpectedVersion, ...],
    app_pins: tuple[ExpectedVersion, ...],
) -> GuardCurrent | VersionConflict | ServiceUnavailable:
    for pin in app_pins:
        current = await resources.read(pin.resource)
        if isinstance(current, ServiceUnavailable):
            return current
        if isinstance(current, Missing):
            if pin.version != "absent":
                return VersionConflict(all_pins, (ExpectedVersion(pin.resource, "missing"),))
        elif pin.version != current.version.version:
            return VersionConflict(all_pins, (current.version,))
    return GuardCurrent()


class AppGuardLease(GuardLease):
    """Outer app version lease wrapping delegated upstream lease."""

    def __init__(
        self,
        app_pins: tuple[ExpectedVersion, ...],
        upstream_lease: GuardLease,
        resources: ResourceReader,
    ) -> None:
        self._app_pins = app_pins
        self._upstream_lease = upstream_lease
        self._resources = resources

    @property
    def authoritative_versions(self) -> tuple[ExpectedVersion, ...]:
        return self._app_pins + self._upstream_lease.authoritative_versions

    async def assert_current(
        self,
    ) -> GuardCurrent | GuardLost | VersionConflict | ServiceUnavailable:
        check = await self._upstream_lease.assert_current()
        if not isinstance(check, GuardCurrent):
            return check
        return await _check_pins(self._resources, self.authoritative_versions, self._app_pins)


class AppExecutionGuard(ExecutionGuard):
    """Complete-set outer sorted locking with reverse release and upstream delegation."""

    def __init__(
        self,
        upstream: ExecutionGuard,
        resources: ResourceReader,
        timeout_seconds: float = 2.0,
    ) -> None:
        self._upstream = upstream
        self._resources = resources
        self._timeout = timeout_seconds
        self._locks: dict[tuple[str, str], asyncio.Lock] = {}

    def _get_lock(self, resource: ResourceRef) -> asyncio.Lock:
        return self._locks.setdefault((resource.kind, resource.identity), asyncio.Lock())

    async def _acquire_app_locks(self, app_pins: tuple[ExpectedVersion, ...]) -> list[asyncio.Lock]:
        acquired: list[asyncio.Lock] = []
        try:
            async with asyncio.timeout(self._timeout):
                for pin in app_pins:
                    lock = self._get_lock(pin.resource)
                    await lock.acquire()
                    acquired.append(lock)
        except BaseException as err:
            for lock in reversed(acquired):
                lock.release()
            if isinstance(err, TimeoutError):
                raise GuardAcquisitionError(ServiceUnavailable("guard_timeout")) from err
            raise
        return acquired

    @asynccontextmanager
    async def acquire(
        self, preconditions: tuple[ExpectedVersion, ...]
    ) -> AsyncGenerator[GuardLease]:
        sorted_pins = tuple(
            sorted(preconditions, key=lambda p: (p.resource.kind, p.resource.identity))
        )
        app_pins = tuple(p for p in sorted_pins if p.resource.kind in APP_RESOURCE_KINDS)
        upstream_pins = tuple(p for p in preconditions if p.resource.kind not in APP_RESOURCE_KINDS)

        acquired = await self._acquire_app_locks(sorted_pins)
        try:
            check = await _check_pins(self._resources, preconditions, app_pins)
            if not isinstance(check, GuardCurrent):
                raise GuardAcquisitionError(check)
            async with self._upstream.acquire(upstream_pins) as upstream_lease:
                yield AppGuardLease(app_pins, upstream_lease, self._resources)
        finally:
            for lock in reversed(acquired):
                lock.release()


class AppEvidenceReader(EvidenceReader):
    """Route app evidence namespace to verified local facts; delegate upstream.

    App references bind to the resource reader's configured principal and deployment; a
    reader without settings, or a fact without an owning principal, is UNAVAILABLE.
    """

    def __init__(
        self,
        upstream: EvidenceReader,
        facts: AppFacts,
        resources: AppResourceReader,
    ) -> None:
        self._upstream = upstream
        self._facts = facts
        self._resources = resources

    async def inspect(self, refs: tuple[EvidenceRef, ...]) -> tuple[EvidenceStatus, ...]:
        # A dependency inspected with the verified publication citing it is bound by that
        # publication's preconditions; otherwise it needs the configured slot lookup.
        cited: dict[EvidenceRef, tuple[ExpectedVersion, ...]] = {}
        published = {
            ref: await self._inspect_publication(ref, cited)
            for ref in refs
            if ref.scope == "artifact_publication"
        }
        results: list[EvidenceStatus] = []
        for ref in refs:
            if ref in published:
                results.append(published[ref])
            elif ref.scope in APP_EVIDENCE_SCOPES:
                results.append(self._inspect_app_ref(ref, cited.get(ref)))
            else:
                up_statuses = await self._upstream.inspect((ref,))
                results.append(up_statuses[0])
        return tuple(results)

    async def _inspect_publication(
        self, ref: EvidenceRef, cited: dict[EvidenceRef, tuple[ExpectedVersion, ...]]
    ) -> EvidenceStatus:
        unavailable = EvidenceStatus(ref, Availability.UNAVAILABLE, StageState.PENDING)
        settings = self._resources.settings
        try:
            fact = self._facts.read_publication(ref.operation_id)
            if fact is None:
                return EvidenceStatus(ref, Availability.MISSING, StageState.PENDING)
            if settings is None or (fact.subject, fact.deployment_id) != (
                settings.principal_id,
                settings.deployment_id,
            ):
                return unavailable
            expected = EvidenceRef(
                fact.artifact_id,
                "artifact_publication",
                fact.operation_id,
                fact.operation,
                fact.observed_versions,
                publication_digest(fact),
            )
            if (
                ref != expected
                or fact.operation != OperationKey("gridcraft.export", "1")
                or fact.destination_id not in settings.destination_ids
                or fact.effect is not EffectDisposition.APPLIED
            ):
                return unavailable
            self._facts.read_publication_bytes(fact)
            dependencies = fact.dependencies
            if (
                not dependencies
                or not any(stage.stage == "publish" for stage in fact.stages)
                or any(
                    stage.state is not StageState.PASSED or not stage.evidence
                    for stage in fact.stages
                )
            ):
                return unavailable
            if any(
                e.scope not in APP_EVIDENCE_SCOPES or not self._valid_dep(fact, e)
                for e in dependencies
            ):
                return unavailable
            if any(
                self._inspect_app_ref(dep, fact.preconditions).verification is not StageState.PASSED
                for dep in dependencies
            ):
                return unavailable
        except (FactUnavailable, OSError, ValueError):
            return unavailable
        cited.update(dict.fromkeys(dependencies, fact.preconditions))
        return EvidenceStatus(ref, Availability.AVAILABLE, StageState.PASSED)

    def _valid_dep(self, fact: AppPublicationFact, dep: EvidenceRef) -> bool:
        if dep.scope not in APP_EVIDENCE_SCOPES:
            return False
        df = self._facts.read_observation(dep.operation_id)
        return bool(
            df is not None
            and df.outcome == "complete"
            and dep.resource_versions == fact.preconditions
            and dep.identity in (dep.operation_id, f"evidence-{dep.operation_id}")
            and df.subject in (fact.subject, dep.operation.name)
            and df.principal_id == fact.subject
            and (df.deployment_id, df.target, df.run) == (fact.deployment_id, fact.target, fact.run)
        )

    def _inspect_app_ref(
        self, ref: EvidenceRef, pins: tuple[ExpectedVersion, ...] | None = None
    ) -> EvidenceStatus:
        unavailable = EvidenceStatus(ref, Availability.UNAVAILABLE, StageState.PENDING)
        settings = self._resources.settings
        try:
            fact = self._facts.read_observation(ref.operation_id)
            if fact is None:
                return EvidenceStatus(ref, Availability.MISSING, StageState.PENDING)
            bound = settings is not None and (
                ref.resource_versions == pins
                if pins is not None
                else self._retained(ref, fact, settings)
            )
        except (FactUnavailable, OSError, ValueError):
            return unavailable
        if (
            settings is None
            or not bound
            or ref.identity not in (ref.operation_id, f"evidence-{ref.operation_id}")
            or (fact.deployment_id, fact.principal_id)
            != (settings.deployment_id, settings.principal_id)
            or fact.subject not in (settings.principal_id, ref.operation.name)
        ):
            return unavailable
        digests = (
            fact.content_digest,
            fact.observation.after_fingerprint if fact.observation is not None else None,
        )
        ok = (
            fact.outcome == "complete"
            and ref.content_digest in digests
            and ref.operation.contract_version == "1"
            and ref.operation.name.startswith("gridcraft.")
            and bool(ref.resource_versions)
        )
        return EvidenceStatus(
            ref, Availability.AVAILABLE, StageState.PASSED if ok else StageState.FAILED
        )

    def _retained(self, ref: EvidenceRef, fact: AppObservationFact, settings: AppSettings) -> bool:
        """Only a reference the app retained, with its complete pin set, may be inspected."""
        retained = fact.observation.evidence if fact.observation is not None else ()
        if any(replace(item, content_digest=ref.content_digest) == ref for item in retained):
            return True
        # Bounded to this dependency's cited-by index (superseded publications included); a
        # corrupt entry rejects the reference (FactUnavailable), a missing one finds nothing.
        return any(
            ref in pub.dependencies
            and (pub.subject, pub.deployment_id) == (settings.principal_id, settings.deployment_id)
            and pub.destination_id in settings.destination_ids
            and self._valid_dep(pub, ref)
            for pub in self._facts.citing_publications(ref.operation_id)
        )


class AppResourceEffects(ResourceEffects):
    """Fail closed on generic app modifications; delegate upstream."""

    def __init__(self, upstream: ResourceEffects) -> None:
        self._upstream = upstream

    async def apply(
        self, resource: ResourceRef, change: JsonObject, guard: GuardLease
    ) -> ResourceEffect | GuardLost | VersionConflict | ServiceUnavailable:
        if resource.kind in APP_RESOURCE_KINDS:
            return GuardLost()
        upstream_lease = getattr(guard, "_upstream_lease", guard)
        return await self._upstream.apply(resource, change, cast(GuardLease, upstream_lease))


@dataclass(frozen=True, slots=True)
class AppProviders:
    resources: AppResourceReader
    guard: AppExecutionGuard
    evidence: AppEvidenceReader
    effects: AppResourceEffects


def compose_app_providers(
    *,
    upstream_resources: ResourceReader,
    upstream_guard: ExecutionGuard,
    upstream_evidence: EvidenceReader,
    upstream_effects: ResourceEffects,
    facts: AppFacts,
    settings: AppSettings,
) -> AppProviders:
    resources = AppResourceReader(upstream_resources, facts, settings)
    guard = AppExecutionGuard(upstream_guard, resources)
    evidence = AppEvidenceReader(upstream_evidence, facts, resources)
    effects = AppResourceEffects(upstream_effects)
    return AppProviders(
        resources=resources,
        guard=guard,
        evidence=evidence,
        effects=effects,
    )
