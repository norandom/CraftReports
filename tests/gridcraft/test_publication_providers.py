"""Configured output observations are actual bounded file reads under the app guard."""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Any, cast

import pytest
from craftreport_gridcraft.app_values import AppSettings, BrowserTarget, TargetObservation
from craftreport_gridcraft.browser import BrowserDriver
from craftreport_gridcraft.facts import AppFacts, FactUnavailable, publication_digest
from craftreport_gridcraft.operations import AppOperations
from craftreport_gridcraft.providers import AppEvidenceReader, AppExecutionGuard, AppResourceReader
from craftreport_gridcraft.values import (
    AppIntentFact,
    AppObservationFact,
    AppPublicationFact,
    MappingPlan,
    OwnedLayout,
)
from craftreport_gridcraft.workbook import validate_mapping
from test_app_providers import DummyUpstreamGuard, DummyUpstreamLease, DummyUpstreamResources
from test_app_staged_artifact import VerifierFakePage
from test_publication_facts import publication

from craftreport.application.ports import CommandContext, CommandServices, GuardLease, ReadServices
from craftreport.application.service_values import (
    Missing,
    ResourceSnapshot,
    ServiceUnavailable,
    VersionConflict,
)
from craftreport.contracts import Principal
from craftreport.contracts.identity import ExpectedVersion, OperationKey, ResourceRef
from craftreport.contracts.outcomes import (
    Availability,
    EvidenceRef,
    EvidenceStatus,
    StageState,
)
from craftreport.policies.values import QualityEvaluation
from craftreport.reporting.prepared import PreparedReport
from craftreport.runtime.values import RunPins


@pytest.fixture
def settings(browser_target: BrowserTarget, tmp_path: Path) -> AppSettings:
    return AppSettings(
        browser_target.origin,
        browser_target.deployment_id,
        browser_target.context_id,
        "principal-1",
        str(tmp_path / "output"),
        ("dest-1",),
        browser_target.archive_digest,
        browser_target.javascript_digest,
        browser_target.wasm_digest,
        browser_target.profile_pin,
    )


@pytest.mark.anyio
async def test_actual_destination_and_generic_delegation(
    tmp_path: Path, settings: AppSettings
) -> None:
    upstream = DummyUpstreamResources({})
    reader = AppResourceReader(upstream, AppFacts(tmp_path / "facts"), settings)
    ref = ResourceRef("gridcraft_destination", "dest-1")
    assert isinstance(await reader.read(ref), Missing)
    dest = Path(settings.artifact_root) / "dest-1.xlsx"
    dest.parent.mkdir()
    dest.write_bytes(b"actual bytes")
    snapshot = await reader.read(ref)
    assert isinstance(snapshot, ResourceSnapshot)
    assert snapshot.version == ExpectedVersion(ref, sha256(b"actual bytes").hexdigest())
    for kind in ("destination", "artifact"):
        generic = ResourceRef(kind, "dest-1")
        await reader.read(generic)
        assert generic in upstream.reads
    assert ref not in upstream.reads
    dest.unlink()
    assert isinstance(await reader.read(ref), Missing)


@pytest.mark.anyio
async def test_destination_authority_size_and_change(tmp_path: Path, settings: AppSettings) -> None:
    facts = AppFacts(tmp_path / "facts")
    reader = AppResourceReader(DummyUpstreamResources({}), facts, settings)
    ref = ResourceRef("gridcraft_destination", "dest-1")
    assert isinstance(await reader.read(ResourceRef(ref.kind, "unknown")), ServiceUnavailable)
    guard = AppExecutionGuard(DummyUpstreamGuard(), reader)
    dest = Path(settings.artifact_root) / "dest-1.xlsx"
    dest.parent.mkdir()
    async with guard.acquire((ExpectedVersion(ref, "absent"),)) as lease:
        dest.write_bytes(b"competitor")
        assert isinstance(await lease.assert_current(), VersionConflict)
    dest.write_bytes(b"x" * (settings.max_compressed_bytes + 1))
    assert isinstance(await reader.read(ref), ServiceUnavailable)
    escaped = replace(settings, destination_ids=("../escape",))
    assert isinstance(
        await AppResourceReader(DummyUpstreamResources({}), facts, escaped).read(
            ResourceRef(ref.kind, "../escape")
        ),
        ServiceUnavailable,
    )


class RejectEvidence:
    def __init__(self) -> None:
        self.reads: list[EvidenceRef] = []

    async def inspect(self, refs: tuple[EvidenceRef, ...]) -> tuple[EvidenceStatus, ...]:
        self.reads.extend(refs)
        return tuple(EvidenceStatus(ref, Availability.MISSING, StageState.PENDING) for ref in refs)


@pytest.mark.anyio
async def test_exact_publication_fact_and_private_bytes(
    tmp_path: Path, settings: AppSettings, browser_target: BrowserTarget, run: RunPins
) -> None:
    data = b"private verified bytes"
    fact = publication(browser_target, run, data)
    settings = replace(settings, principal_id=fact.subject, destination_ids=(fact.destination_id,))
    facts = AppFacts(tmp_path / "facts")
    (facts.root / "staging").mkdir()
    private = facts.root / "staging" / "stage1.xlsx"
    private.write_bytes(data)
    observation = AppObservationFact(
        "capture1",
        fact.subject,
        fact.deployment_id,
        browser_target,
        run,
        1,
        "complete",
        None,
        None,
        (),
        None,
        principal_id=fact.subject,
    )
    facts.record_observation(observation)
    dependency = EvidenceRef(
        "capture1",
        "gridcraft_fact",
        "capture1",
        fact.operation,
        fact.preconditions,
        observation.content_digest,
    )
    fact = replace(
        fact, stages=tuple(replace(stage, evidence=(dependency,)) for stage in fact.stages)
    )
    facts.record_publication(fact)
    upstream = RejectEvidence()
    resources = AppResourceReader(DummyUpstreamResources({}), facts, settings)
    reader = AppEvidenceReader(upstream, facts, resources)
    ref = EvidenceRef(
        fact.artifact_id,
        "artifact_publication",
        fact.operation_id,
        fact.operation,
        fact.observed_versions,
        publication_digest(fact),
    )
    assert (await reader.inspect((ref,)))[0].availability is Availability.AVAILABLE
    slot = await resources.read(ResourceRef("gridcraft_artifact", fact.destination_id))
    assert isinstance(slot, ResourceSnapshot)
    assert slot.version.version == fact.artifact_id
    for invalid in (
        replace(ref, content_digest=fact.bytes_digest),
        replace(ref, identity="fabricated"),
        replace(ref, operation=OperationKey("gridcraft.apply", "1")),
        replace(ref, resource_versions=()),
        replace(ref, operation_id="absent"),
    ):
        assert (await reader.inspect((invalid,)))[0].availability is not Availability.AVAILABLE
    wrong = AppEvidenceReader(
        upstream,
        facts,
        AppResourceReader(
            DummyUpstreamResources({}), facts, replace(settings, principal_id="intruder")
        ),
    )
    assert (await wrong.inspect((ref,)))[0].availability is Availability.UNAVAILABLE
    observation_path = facts.observations_dir / "capture1.json"
    retained = observation_path.read_bytes()
    observation_path.unlink()
    assert (await reader.inspect((ref,)))[0].availability is Availability.UNAVAILABLE
    observation_path.write_bytes(retained)
    with pytest.raises(ValueError, match="Prepared publication dependency required"):
        replace(
            fact,
            operation_id="empty",
            stages=tuple(replace(stage, evidence=()) for stage in fact.stages),
        )
    private.write_bytes(b"corruption")
    assert (await reader.inspect((ref,)))[0].availability is Availability.UNAVAILABLE
    assert isinstance(
        await resources.read(ResourceRef("gridcraft_artifact", "output")), ServiceUnavailable
    )
    assert upstream.reads == []
    foreign = replace(ref, identity="gridcraft:foreign", scope="foreign")
    await reader.inspect((foreign,))
    assert upstream.reads == [foreign]


@pytest.mark.anyio
async def test_orphaned_intent_and_unpinned_dependency_rejected(
    tmp_path: Path, settings: AppSettings, browser_target: BrowserTarget, run: RunPins
) -> None:
    data = b"private verified bytes"
    base_fact = publication(browser_target, run, data)
    settings = replace(
        settings, principal_id=base_fact.subject, destination_ids=(base_fact.destination_id,)
    )
    facts = AppFacts(tmp_path / "facts")
    (facts.root / "staging").mkdir()
    (facts.root / "staging" / "stage1.xlsx").write_bytes(data)
    intent = facts.record_intent(
        AppIntentFact(
            "orphan-intent-1",
            base_fact.subject,
            base_fact.deployment_id,
            browser_target,
            run,
            1,
            "apply",
            "2026-01-01T00:00:00Z",
        )
    )
    reader = AppEvidenceReader(
        RejectEvidence(), facts, AppResourceReader(DummyUpstreamResources({}), facts, settings)
    )
    intent_ref = EvidenceRef(
        "orphan-intent-1",
        "app_observation",
        "orphan-intent-1",
        OperationKey("gridcraft.apply", "1"),
        base_fact.preconditions,
        intent.content_digest,
    )
    assert (await reader.inspect((intent_ref,)))[0].availability is Availability.MISSING
    obs = facts.record_observation(
        AppObservationFact(
            "capture1",
            base_fact.subject,
            base_fact.deployment_id,
            browser_target,
            run,
            1,
            "complete",
        )
    )
    unpinned_dep = EvidenceRef(
        "capture1",
        "app_observation",
        "capture1",
        base_fact.operation,
        base_fact.preconditions[:1],
        obs.content_digest,
    )
    bad_fact = replace(
        base_fact,
        operation_id="op-bad-dep",
        stages=tuple(replace(stage, evidence=(unpinned_dep,)) for stage in base_fact.stages),
    )
    facts.record_publication(bad_fact)
    bad_ref = EvidenceRef(
        bad_fact.artifact_id,
        "artifact_publication",
        bad_fact.operation_id,
        bad_fact.operation,
        bad_fact.observed_versions,
        publication_digest(bad_fact),
    )
    assert (await reader.inspect((bad_ref,)))[0].availability is Availability.UNAVAILABLE


async def genuine_observation(
    facts: AppFacts,
    settings: AppSettings,
    target: BrowserTarget,
    run: RunPins,
    prepared: PreparedReport,
    quality: QualityEvaluation,
    operation_id: str = "op-genuine-1",
) -> tuple[AppObservationFact, EvidenceRef]:
    """Record an observation through the production success path; return its evidence ref."""
    plan = validate_mapping(prepared, quality, OwnedLayout(target, run))
    assert isinstance(plan, MappingPlan)
    cells = {
        **{cell: target.document_marker for cell in ("J1", "K1")},
        **{cell: run.run_id for cell in ("J2", "K2")},
        "M1": "OUTSIDE-UNCHANGED",
        **{c.address: str(c.value or "") for c in plan.cells},
    }
    page = VerifierFakePage(cells, plan=plan)
    observed = await BrowserDriver(settings).observe(target, run, plan, cast(Any, page), 1)
    assert isinstance(observed, TargetObservation)
    doc = ResourceRef("gridcraft_document", target.identity.document_id)
    pins = (ExpectedVersion(ResourceRef("run", run.run_id), "1"), ExpectedVersion(doc, "1"))
    resources = AppResourceReader(DummyUpstreamResources({}), facts, settings)
    context = CommandContext(
        operation_id,
        Principal(settings.deployment_id, settings.principal_id, frozenset({"change"})),
        cast(GuardLease, DummyUpstreamLease(pins)),
        CommandServices(ReadServices(cast(Any, None), cast(Any, None), resources), cast(Any, None)),
    )
    ops = AppOperations(
        settings, cast(Any, None), facts, cast(Any, None), lambda _: cast(Any, None)
    )
    proposal = await cast(Any, ops)._record_success(
        context, "gridcraft.apply", "apply", "applied", target, run, 1, obs=observed
    )
    assert isinstance(proposal.result, AppObservationFact) and len(proposal.evidence) == 1
    return proposal.result, cast(EvidenceRef, proposal.evidence[0])


def _cited_publication(
    facts: AppFacts,
    target: BrowserTarget,
    run: RunPins,
    fact: AppObservationFact,
    subject: str,
    operation_id: str = "op1",
) -> tuple[AppPublicationFact, EvidenceRef, EvidenceRef]:
    """Retain a publication by subject citing fact exactly as export builds its dependency."""
    data = b"private verified bytes"
    base = replace(publication(target, run, data), subject=subject)
    if operation_id != base.operation_id:
        artifact = f"artifact-{operation_id}"
        base = replace(
            base,
            operation_id=operation_id,
            artifact_id=artifact,
            observed_versions=tuple(
                replace(p, version=artifact) if p.resource.kind == "gridcraft_artifact" else p
                for p in base.observed_versions
            ),
        )
    dependency = EvidenceRef(
        f"evidence-{fact.operation_id}",
        "app_observation",
        fact.operation_id,
        OperationKey(fact.subject, "1"),
        base.preconditions,
        fact.content_digest,
    )
    pub = replace(base, stages=tuple(replace(s, evidence=(dependency,)) for s in base.stages))
    (facts.root / "staging").mkdir(exist_ok=True)
    (facts.root / "staging" / f"{pub.staged_id}.xlsx").write_bytes(data)
    facts.record_publication(pub)
    pub_ref = EvidenceRef(
        pub.artifact_id,
        "artifact_publication",
        pub.operation_id,
        pub.operation,
        pub.observed_versions,
        publication_digest(pub),
    )
    return pub, dependency, pub_ref


def _reader(facts: AppFacts, settings: AppSettings | None) -> AppEvidenceReader:
    return AppEvidenceReader(
        RejectEvidence(), facts, AppResourceReader(DummyUpstreamResources({}), facts, settings)
    )


async def _status(reader: AppEvidenceReader, ref: EvidenceRef) -> tuple[Availability, StageState]:
    status = (await reader.inspect((ref,)))[0]
    assert status.reference == ref
    return status.availability, status.verification


_PASSED = (Availability.AVAILABLE, StageState.PASSED)
_REJECTED = (Availability.UNAVAILABLE, StageState.PENDING)


@pytest.mark.anyio
async def test_genuine_app_references_and_publication_chain_inspect_passed(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    prepared: PreparedReport,
    quality: QualityEvaluation,
) -> None:
    facts = AppFacts(tmp_path / "facts")
    fact, ref = await genuine_observation(facts, settings, browser_target, run, prepared, quality)
    pub, dependency, pub_ref = _cited_publication(
        facts, browser_target, run, fact, settings.principal_id
    )
    reader = _reader(facts, replace(settings, destination_ids=(pub.destination_id,)))
    assert fact.observation is not None
    retained = fact.observation.evidence[0]
    statuses = await reader.inspect((ref, retained, dependency, pub_ref))
    assert [s.reference for s in statuses] == [ref, retained, dependency, pub_ref]
    assert [(s.availability, s.verification) for s in statuses] == [_PASSED] * 4
    assert await _status(reader, replace(ref, content_digest="0" * 64)) == (
        Availability.AVAILABLE,
        StageState.FAILED,
    )


@pytest.mark.anyio
async def test_fabricated_app_reference_is_rejected(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    prepared: PreparedReport,
    quality: QualityEvaluation,
) -> None:
    facts = AppFacts(tmp_path / "facts")
    fact, ref = await genuine_observation(facts, settings, browser_target, run, prepared, quality)
    reader = _reader(facts, settings)
    assert await _status(reader, ref) == _PASSED
    fabricated = (
        EvidenceRef(
            "fabricated",
            "gridcraft",
            fact.operation_id,
            OperationKey(fact.subject, "1"),
            ref.resource_versions,
            fact.content_digest,
        ),
        replace(ref, identity="fabricated"),
        replace(ref, identity=fact.operation_id),
        replace(ref, scope="gridcraft_fact"),
        replace(ref, operation=OperationKey("gridcraft.verify", "1")),
    )
    for candidate in fabricated:
        assert await _status(reader, candidate) == _REJECTED, candidate


@pytest.mark.anyio
async def test_foreign_principal_app_reference_is_rejected(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    prepared: PreparedReport,
    quality: QualityEvaluation,
) -> None:
    facts = AppFacts(tmp_path / "facts")
    fact, ref = await genuine_observation(facts, settings, browser_target, run, prepared, quality)
    assert fact.principal_id == settings.principal_id and fact.observation is not None
    retained = fact.observation.evidence[0]
    pub, dependency, pub_ref = _cited_publication(
        facts, browser_target, run, fact, settings.principal_id
    )
    own = replace(settings, destination_ids=(pub.destination_id,))
    intruder = replace(own, principal_id="intruder")
    own_reader, intruder_reader = _reader(facts, own), _reader(facts, intruder)
    statuses = await own_reader.inspect((ref, retained, dependency, pub_ref))
    assert [(s.availability, s.verification) for s in statuses] == [_PASSED] * 4
    assert await _status(own_reader, dependency) == _PASSED
    # The same genuine references for a reader configured for another principal on the
    # same deployment: the observation and the citing publication belong to principal-1.
    statuses = await intruder_reader.inspect((ref, retained, dependency, pub_ref))
    assert [(s.availability, s.verification) for s in statuses] == [_REJECTED] * 4
    for candidate in (ref, retained, dependency):
        assert await _status(intruder_reader, candidate) == _REJECTED, candidate
    for reader in (_reader(facts, None), _reader(facts, replace(own, deployment_id="foreign"))):
        assert await _status(reader, ref) == _REJECTED


@pytest.mark.anyio
async def test_foreign_principal_publication_cannot_cite_another_principals_observation(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    prepared: PreparedReport,
    quality: QualityEvaluation,
) -> None:
    facts = AppFacts(tmp_path / "facts")
    fact, _ = await genuine_observation(facts, settings, browser_target, run, prepared, quality)
    pub, dependency, pub_ref = _cited_publication(facts, browser_target, run, fact, "intruder")
    intruder = _reader(
        facts, replace(settings, principal_id="intruder", destination_ids=("output",))
    )
    assert pub.subject == "intruder"
    statuses = await intruder.inspect((dependency, pub_ref))
    assert [(s.availability, s.verification) for s in statuses] == [_REJECTED] * 2
    assert await _status(intruder, dependency) == _REJECTED


@pytest.mark.anyio
async def test_stored_observation_without_principal_fails_closed_for_evidence_only(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    prepared: PreparedReport,
    quality: QualityEvaluation,
) -> None:
    import json

    fact, ref = await genuine_observation(
        AppFacts(tmp_path / "facts"), settings, browser_target, run, prepared, quality
    )
    legacy_facts = AppFacts(tmp_path / "legacy")
    legacy = legacy_facts.record_observation(replace(fact, principal_id=None))
    stored = legacy_facts.observations_dir / f"{fact.operation_id}.json"
    raw = json.loads(stored.read_text(encoding="utf-8"))
    assert "principal_id" not in raw and legacy.content_digest == fact.content_digest
    # Unrelated reads of a stored fact that predates the principal field still work.
    assert legacy_facts.read_observation(fact.operation_id) == legacy
    doc_id = browser_target.identity.document_id
    assert legacy_facts.inspect_target_recovery(doc_id).status == "index_stale"
    # Evidence inspection never treats it as the reader's principal.
    assert await _status(_reader(legacy_facts, settings), ref) == _REJECTED
    # A stored null is not the canonical form of either shape: it fails closed on read.
    stored.write_text(
        json.dumps({**raw, "principal_id": None}, sort_keys=True, separators=(",", ":")),
        encoding="utf-8",
    )
    with pytest.raises(FactUnavailable):
        legacy_facts.read_observation(fact.operation_id)
    assert await _status(_reader(legacy_facts, settings), ref) == _REJECTED


@pytest.mark.anyio
async def test_superseded_publication_dependency_inspects_alone_through_citation_index(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    prepared: PreparedReport,
    quality: QualityEvaluation,
) -> None:
    facts = AppFacts(tmp_path / "facts")
    old_fact, _ = await genuine_observation(facts, settings, browser_target, run, prepared, quality)
    old_pub, old_dep, old_ref = _cited_publication(
        facts, browser_target, run, old_fact, settings.principal_id
    )
    new_fact, _ = await genuine_observation(
        facts, settings, browser_target, run, prepared, quality, "op-genuine-2"
    )
    new_pub, new_dep, _ = _cited_publication(
        facts, browser_target, run, new_fact, settings.principal_id, "op2"
    )
    # Another publication now holds the destination slot; the old one is superseded.
    assert facts.read_publication_slot(old_pub.destination_id) == new_pub
    own = _reader(facts, replace(settings, destination_ids=(old_pub.destination_id, "other")))
    for dependency in (old_dep, new_dep):
        assert await _status(own, dependency) == _PASSED, dependency
    statuses = await own.inspect((old_ref, old_dep))
    assert [(s.availability, s.verification) for s in statuses] == [_PASSED] * 2
    # Principal, deployment and destination binding still apply to the cited publication.
    for foreign in (
        replace(settings, principal_id="intruder", destination_ids=(old_pub.destination_id,)),
        replace(settings, deployment_id="foreign", destination_ids=(old_pub.destination_id,)),
        replace(settings, destination_ids=("other",)),
    ):
        assert await _status(_reader(facts, foreign), old_dep) == _REJECTED, foreign
    # An unrelated corrupt slot does not matter; the dependency's own citation entry does.
    (facts.indexes_dir / "publication-other.json").write_text("{corrupt", encoding="utf-8")
    assert await _status(own, old_dep) == _PASSED
    citations = facts.indexes_dir / "cited" / old_fact.operation_id
    entry = citations / f"{old_pub.operation_id}.json"
    retained = entry.read_bytes()
    entry.write_text("{corrupt", encoding="utf-8")
    assert await _status(own, old_dep) == _REJECTED
    entry.unlink()
    assert await _status(own, old_dep) == _REJECTED
    # Inspected with its publication, the dependency is bound by that publication instead.
    statuses = await own.inspect((old_ref, old_dep))
    assert [(s.availability, s.verification) for s in statuses] == [_PASSED] * 2
    entry.write_bytes(retained)
    assert await _status(own, old_dep) == _PASSED


@pytest.mark.anyio
async def test_wrong_pin_set_app_reference_is_rejected(
    tmp_path: Path,
    settings: AppSettings,
    browser_target: BrowserTarget,
    run: RunPins,
    prepared: PreparedReport,
    quality: QualityEvaluation,
) -> None:
    facts = AppFacts(tmp_path / "facts")
    fact, ref = await genuine_observation(facts, settings, browser_target, run, prepared, quality)
    pub, dependency, _ = _cited_publication(facts, browser_target, run, fact, settings.principal_id)
    reader = _reader(facts, replace(settings, destination_ids=(pub.destination_id,)))
    pins = ref.resource_versions
    assert len(pins) == 2
    wrong = (
        replace(ref, resource_versions=pins[:1]),
        replace(ref, resource_versions=(pins[0], ExpectedVersion(pins[1].resource, "2"))),
        replace(ref, resource_versions=(*pins, ExpectedVersion(ResourceRef("snapshot", "s"), "1"))),
        replace(dependency, resource_versions=pub.preconditions[:1]),
        replace(dependency, resource_versions=(*pub.preconditions, pins[0])),
    )
    for candidate in wrong:
        assert await _status(reader, candidate) == _REJECTED, candidate
    assert await _status(reader, dependency) == _PASSED
