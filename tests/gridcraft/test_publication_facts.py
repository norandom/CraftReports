"""Publication facts survive destination changes and reject missing private truth."""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest
from craftreport_gridcraft.app_values import AppPublicationFact, BrowserTarget, SavedCandidate
from craftreport_gridcraft.codecs import publication_codec
from craftreport_gridcraft.facts import AppFacts, FactUnavailable, publication_digest

from craftreport.contracts.identity import ExpectedVersion, OperationKey, ResourceRef
from craftreport.contracts.outcomes import EffectDisposition, EvidenceRef, StageResult, StageState
from craftreport.runtime.values import RunPins


def publication(target: BrowserTarget, run: RunPins, data: bytes) -> AppPublicationFact:
    operation = OperationKey("gridcraft.export", "1")
    refs = tuple(
        ResourceRef(kind, "output") for kind in ("gridcraft_artifact", "gridcraft_destination")
    )
    candidate = SavedCandidate(
        target,
        run,
        "export",
        sha256(data).hexdigest(),
        len(data),
        EvidenceRef("capture", "capture", "op1", operation),
    )
    return AppPublicationFact(
        "op1",
        operation,
        "operator",
        target.deployment_id,
        "artifact1",
        "output",
        "stage1",
        target,
        run,
        candidate.bytes_digest,
        candidate.size,
        tuple(ExpectedVersion(ref, "absent") for ref in refs)
        + (ExpectedVersion(ResourceRef("gridcraft_document", target.identity.document_id), "1"),),
        (
            ExpectedVersion(refs[0], "artifact1"),
            ExpectedVersion(refs[1], candidate.bytes_digest),
            ExpectedVersion(ResourceRef("gridcraft_document", target.identity.document_id), "1"),
        ),
        tuple(
            StageResult(
                stage,
                StageState.PASSED,
                "verified",
                (candidate.capture_fact,) if stage == "prepared" else (),
            )
            for stage in (
                "prepared",
                "capture",
                "stage",
                "inspect",
                "reopen",
                "quality_evaluated",
                "publish",
            )
        ),
        EffectDisposition.APPLIED,
    )


def test_publication_reopen_and_immutable_history(
    tmp_path: Path, browser_target: BrowserTarget, run: RunPins
) -> None:
    data = b"actual frozen candidate"
    fact = publication(browser_target, run, data)
    staging = tmp_path / "staging"
    staging.mkdir()
    (staging / "stage1.xlsx").write_bytes(data)
    store = AppFacts(tmp_path)
    assert store.record_publication(fact) == fact
    assert publication_codec().decode(publication_codec().encode(fact)) == fact
    reopened = AppFacts(tmp_path)
    assert reopened.read_publication("op1") == fact
    assert reopened.read_publication_slot("output") == fact
    assert reopened.read_publication_bytes(fact) == data
    assert publication_digest(fact) != fact.bytes_digest
    with pytest.raises(ValueError, match="Immutable"):
        store.record_publication(replace(fact, subject="other"))
    next_fact = replace(
        fact,
        operation_id="op2",
        artifact_id="artifact2",
        observed_versions=(
            replace(fact.observed_versions[0], version="artifact2"),
            *fact.observed_versions[1:],
        ),
    )
    store.record_publication(next_fact)
    assert reopened.read_publication("op1") == fact
    assert reopened.read_publication_slot("output") == next_fact
    (staging / "stage1.xlsx").write_bytes(b"corrupt")
    with pytest.raises(FactUnavailable):
        reopened.read_publication_bytes(fact)
    (staging / "stage1.xlsx").unlink()
    with pytest.raises(FactUnavailable):
        reopened.read_publication_bytes(fact)


def test_publication_rejects_wrong_pins_and_subject(
    tmp_path: Path, browser_target: BrowserTarget, run: RunPins
) -> None:
    fact = publication(browser_target, run, b"bytes")
    with pytest.raises(ValueError):
        replace(fact, deployment_id="wrong")
    with pytest.raises(ValueError):
        replace(fact, observed_versions=())
    with pytest.raises(ValueError):
        replace(fact, destination_id="../escape")
    with pytest.raises(FactUnavailable):
        AppFacts(tmp_path).record_publication(fact)
    assert AppFacts(tmp_path).read_publication("op1") is None


def test_publication_corrupt_fact_and_slot_are_unavailable(
    tmp_path: Path, browser_target: BrowserTarget, run: RunPins
) -> None:
    data = b"frozen bytes"
    fact = publication(browser_target, run, data)
    staging = tmp_path / "staging"
    staging.mkdir()
    (staging / "stage1.xlsx").write_bytes(data)
    store = AppFacts(tmp_path)
    store.record_publication(fact)
    assert store.inspect_target_recovery(browser_target.identity.document_id).status == "missing"
    path = store.observations_dir / "publication-op1.json"
    original = path.read_bytes()
    path.write_bytes(b"{")
    with pytest.raises(FactUnavailable):
        AppFacts(tmp_path).read_publication("op1")
    path.write_bytes(original)
    path.unlink()
    with pytest.raises(FactUnavailable):
        AppFacts(tmp_path).read_publication_slot("output")
    assert store.read_publication("missing") is None


def test_publication_digest_binds_subject_operation_and_full_run(
    browser_target: BrowserTarget, run: RunPins
) -> None:
    fact = publication(browser_target, run, b"bytes")
    changed = replace(fact, subject="another principal")
    assert publication_digest(changed) != publication_digest(fact)
    with pytest.raises(ValueError):
        replace(fact, operation=OperationKey("another.operation", "1"))
    changed = replace(fact, run=replace(run, validation_scope="f" * 64))
    assert publication_digest(changed) != publication_digest(fact)


@pytest.mark.parametrize(
    "stage", ["prepared", "capture", "stage", "inspect", "reopen", "quality_evaluated", "publish"]
)
def test_applied_requires_each_real_stage(
    browser_target: BrowserTarget, run: RunPins, stage: str
) -> None:
    fact = publication(browser_target, run, b"bytes")
    failed = tuple(
        replace(item, state=StageState.FAILED) if item.stage == stage else item
        for item in fact.stages
    )
    with pytest.raises(ValueError):
        replace(fact, stages=failed)
    assert (
        replace(fact, stages=failed, effect=EffectDisposition.UNKNOWN).effect
        is EffectDisposition.UNKNOWN
    )
    with pytest.raises(ValueError):
        replace(fact, stages=tuple(item for item in fact.stages if item.stage != stage))


def test_publication_scope_rejects_unrelated_and_wrong_completion(
    browser_target: BrowserTarget, run: RunPins
) -> None:
    fact = publication(browser_target, run, b"bytes")
    with pytest.raises(ValueError):
        replace(
            fact, preconditions=fact.preconditions[:2], observed_versions=fact.observed_versions[:2]
        )
    with pytest.raises(ValueError):
        replace(
            fact,
            observed_versions=(
                replace(fact.observed_versions[0], version="wrong"),
                *fact.observed_versions[1:],
            ),
        )


def test_applied_rejects_missing_prepared_dependency(
    browser_target: BrowserTarget, run: RunPins
) -> None:
    fact = publication(browser_target, run, b"bytes")
    with pytest.raises(ValueError, match="dependency"):
        replace(fact, stages=tuple(replace(stage, evidence=()) for stage in fact.stages))
