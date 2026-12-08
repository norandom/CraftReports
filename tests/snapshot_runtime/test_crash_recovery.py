"""Killed installed hosts, stopped-host retention and fail-closed storage (task 6.1).

Every journey runs the installed wheel in its own process against a real SQLite file.
Crash journeys end that process with SIGKILL (taskkill /F on Windows) while it is parked
at one persistence cutpoint, then read the retained file directly with sqlite3 before an
ordinary host reopens it. No provider, facade or transport is replaced.
"""

import asyncio
import json
import os
import signal
import sqlite3
import stat
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import closing
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

import httpx
import pytest

from craftreport.adapters.binding_codecs import BindingResultCodec, control_codec
from craftreport.adapters.canonical import canonical_bytes
from craftreport.runtime.values import BindingState, ControlRequest
from tests.kernel.fixture_packaging import ROOT, InstalledFixture, build_fixture
from tests.snapshot_runtime.installed_client import (
    SnapshotProcess,
    attempt_host,
    installed_purge,
)
from tests.snapshot_runtime.test_binding_installed import (
    bind_request,
    inspect_request,
    installed_spec,
)
from tests.snapshot_runtime.test_installed import command

pytest_plugins = ["tests.snapshot_runtime.test_wire"]

type Action = Literal["start", "pause", "resume", "stop"]

DEPLOYMENT = "installed-snapshot"
# Publication receipt state, snapshot rows and result rows retained at each cutpoint.
AFTER_CRASH: dict[str, tuple[str | None, int, int]] = {
    "before_admission": (None, 0, 0),
    "after_admission": ("accepted", 0, 0),
    "after_effect": ("pending", 1, 0),
    "after_result": ("pending", 1, 1),
    "after_receipt": ("complete", 1, 1),
}


@pytest.fixture(scope="module")
def run_directory() -> Path:
    directory = ROOT / "artifacts/snapshot-runtime/task-6.1/installed" / uuid4().hex
    directory.mkdir(parents=True)
    sources = (
        "test_crash_recovery.py",
        "crash_host.py",
        "purge_host.py",
        "installed_host.py",
        "installed_client.py",
    )
    hashes = {
        name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() for name in sources
    }
    (directory / "test-source-hashes.json").write_text(json.dumps(hashes, indent=2))
    return directory


@pytest.fixture(scope="module")
def installed(run_directory: Path) -> InstalledFixture:
    directory = run_directory / "fixture"
    directory.mkdir()
    return build_fixture(directory)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def rows(database: Path) -> dict[str, Any]:
    """Read the retained file with plain sqlite3, independently of every provider."""
    with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)) as connection:
        commands: dict[str, Any] = {}
        for op, name, key, revision, payload, check in connection.execute(
            "SELECT operation_id, operation_name, caller_key, revision, receipt_bytes,"
            " receipt_digest FROM commands WHERE record_kind = 'command'"
        ):
            assert sha256(payload).hexdigest() == check
            receipt = json.loads(payload)
            commands[op] = {
                "operation": name,
                "retry_key": key,
                "revision": revision,
                "state": receipt["state"],
                "result_ref": receipt["result_ref"],
                "receipt_sha256": check,
            }
        observations = {
            f"{op}#{revision}": {"state": json.loads(payload)["state"], "sha256": check}
            for op, revision, payload, check in connection.execute(
                "SELECT operation_id, revision, receipt_bytes, receipt_digest FROM observations"
            )
        }
        snapshots = [
            {
                "feed_id": feed,
                "producer_version": version,
                "operation_id": op,
                "content_digest": content,
                "snapshot_digest": declared,
                "snapshot_sha256": sha256(stored).hexdigest(),
                "producer_sha256": sha256(producer).hexdigest(),
            }
            for feed, version, op, content, declared, stored, producer in connection.execute(
                "SELECT feed_id, producer_version, operation_id, content_digest, snapshot_digest,"
                " snapshot_bytes, producer_bytes FROM snapshots ORDER BY producer_version"
            )
        ]
        results = {
            identity: {"operation_id": op, "sha256": sha256(stored).hexdigest(), "digest": check}
            for identity, op, stored, check in connection.execute(
                "SELECT identity, operation_id, result_bytes, result_digest FROM results"
            )
        }
        evidence = {
            identity: {"operation_id": op, "scope": json.loads(reference)["scope"]}
            for identity, op, reference in connection.execute(
                "SELECT identity, operation_id, reference_bytes FROM evidence"
            )
        }
        feeds = [list(row) for row in connection.execute("SELECT * FROM feeds")]
        bindings = {
            binding: {
                "generation": generation,
                "revision": revision,
                "operation_id": op,
                "sha256": check,
                **{
                    key: json.loads(state)[key]
                    for key in ("intent", "recovery_required", "pause_pending")
                },
            }
            for binding, generation, revision, op, state, check in connection.execute(
                "SELECT binding_id, generation, revision, operation_id, binding_bytes,"
                " binding_digest FROM bindings"
            )
        }
        deployment = list(
            connection.execute(
                "SELECT schema_version, identity, epoch, retention_profile FROM deployment"
            ).fetchone()
        )
    return {
        "deployment": deployment,
        "commands": commands,
        "observations": observations,
        "snapshots": snapshots,
        "results": results,
        "evidence": evidence,
        "feeds": feeds,
        "bindings": bindings,
    }


def retained(directory: Path, name: str, database: Path) -> dict[str, Any]:
    found = rows(database)
    (directory / f"rows-{name}.json").write_text(json.dumps(found, indent=2))
    return found


def publications(found: dict[str, Any]) -> dict[str, Any]:
    return {
        op: value
        for op, value in found["commands"].items()
        if value["operation"] == "snapshot.publish"
    }


class InFlight:
    """One ordinary REST publication whose acknowledgement may never arrive."""

    def __init__(self, host: SnapshotProcess, body: dict[str, Any]) -> None:
        self.outcome: list[object] = []
        self.host = host
        self.thread = threading.Thread(target=self._send, args=(body,), daemon=True)
        self.thread.start()

    def _send(self, body: dict[str, Any]) -> None:
        token = self.host.control["credentials"]["alice"]
        try:
            with httpx.Client(
                base_url=self.host.endpoint,
                trust_env=False,
                timeout=30,
                headers={"Authorization": "Bearer " + token},
            ) as client:
                self.outcome.append(client.post("/v1/invoke", json=body).json())
        except httpx.HTTPError as error:
            self.outcome.append(type(error).__name__)

    def join(self) -> object:
        self.thread.join(timeout=30)
        assert not self.thread.is_alive() and len(self.outcome) == 1
        return self.outcome[0]


def invoke(host: SnapshotProcess, request: dict[str, Any]) -> dict[str, Any]:
    return host.rest("POST", "/v1/invoke", request)


def inspect(host: SnapshotProcess, operation_id: str) -> dict[str, Any]:
    return host.rest("GET", f"/v1/operations/{operation_id}")


def result(host: SnapshotProcess, operation_id: str) -> dict[str, Any]:
    return host.rest("GET", f"/v1/operations/{operation_id}/result")


def reconcile(host: SnapshotProcess, operation_id: str, key: str) -> dict[str, Any]:
    receipt = invoke(
        host,
        {
            "operation": "runtime.reconcile",
            "contract_version": "1",
            "payload": {
                "operation_id": operation_id,
                "binding_id": None,
                "expected_generation": "0",
                "run_id": None,
                "observation": None,
            },
            "correlation_id": key,
            "retry_key": key,
            "expected_versions": [],
        },
    )
    assert receipt["state"] == "complete", receipt
    readback = result(host, receipt["operation_id"])
    assert readback["receipt"] == receipt
    assert receipt["operation_id"] != operation_id
    return readback["value"]


def read_request(reference: dict[str, Any], key: str) -> dict[str, Any]:
    return {
        "operation": "snapshot.read",
        "contract_version": "1",
        "payload": reference,
        "correlation_id": key,
    }


def crash(
    installed: InstalledFixture,
    database: Path,
    directory: Path,
    cutpoint: str,
    prepare: Callable[[SnapshotProcess], dict[str, Any]],
    arm: Callable[[SnapshotProcess, dict[str, Any]], dict[str, Any]] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Prove a second host is refused, park a real host at the cutpoint, then kill it.

    The kill follows the parked report within milliseconds, well inside the kernel's
    five-second response bound, so the in-flight caller never receives a receipt.
    ``arm`` runs after the idle-file probe, for setup with periodic scheduler writes.
    """
    host = SnapshotProcess(installed, database, directory / "crashed", cutpoint=cutpoint)
    try:
        epoch: str = host.catalog["deployment_epoch"]
        request = prepare(host)
        before = digest(database)
        second = attempt_host(installed, database)
        (directory / "second-host.json").write_text(
            json.dumps(
                {"exit_code": second.returncode, "stdout": second.stdout, "stderr": second.stderr},
                indent=2,
            )
        )
        assert second.returncode != 0 and '"port"' not in second.stdout, second
        assert "StorageUnavailable" in second.stderr
        assert digest(database) == before
        request = request if arm is None else arm(host, request)
        sent = InFlight(host, request)
        assert host.held()["cutpoint"] == cutpoint
    finally:
        code = host.kill()
    assert code != 0 and (os.name == "nt" or code == -signal.SIGKILL)
    acknowledgement = sent.join()
    host.record({"unacknowledged_command": acknowledgement})
    assert isinstance(acknowledgement, str), acknowledgement
    assert not database.with_name(database.name + "-journal").exists()
    return epoch, request


def changed(request: dict[str, Any]) -> dict[str, Any]:
    """The same retry identity carrying different content (requirement 2.3)."""
    altered = deepcopy(request)
    altered["payload"]["datasets"][0]["label"] = "Changed after crash"
    return altered


def assert_retry_conflict(host: SnapshotProcess, request: dict[str, Any]) -> None:
    refused = invoke(host, changed(request))
    assert refused["diagnostic"]["code"] == "retry_conflict", refused


def race(host: SnapshotProcess, payload: dict[str, Any], feed_version: str) -> dict[str, Any]:
    """Two different producer-version-4 publications race (requirement 2.6)."""
    first: dict[str, Any] = {**deepcopy(payload), "producer_version": "4"}
    second = deepcopy(first)
    second["datasets"][0]["label"] = "Competing"
    start = threading.Barrier(2)
    outcomes: dict[str, dict[str, Any]] = {}

    def send(key: str, content: dict[str, Any]) -> None:
        start.wait(timeout=10)
        outcomes[key] = invoke(host, command(content, key, feed_version))

    threads = [
        threading.Thread(target=send, args=("race-a", first)),
        threading.Thread(target=send, args=("race-b", second)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    statuses = {
        key: result(host, value["operation_id"])["value"]["status"]
        if value.get("state") == "complete"
        else value["diagnostic"]["code"]
        for key, value in outcomes.items()
    }
    assert sorted(statuses.values()) == ["accepted", "version_conflict"], statuses
    (winner,) = (key for key, status in statuses.items() if status == "accepted")
    return outcomes[winner]


async def race_agrees(host: SnapshotProcess, winner: dict[str, Any]) -> None:
    """REST and MCP expose the same winning snapshot identity and content."""
    reference = result(host, winner["operation_id"])["value"]["requested"]
    rest = result(host, invoke(host, read_request(reference, "race-rest"))["operation_id"])
    receipt = await host.mcp("snapshot.read.v1", read_request(reference, "race-mcp"))
    mcp = await host.mcp("craftreport.result.v1", {"operation_id": receipt["operation_id"]})
    assert rest["value"] == mcp["value"]
    assert rest["value"]["content_digest"] == reference["content_digest"]


def recover_absent(host: SnapshotProcess, request: dict[str, Any]) -> None:
    """Nothing was admitted: the retried identity executes once as a fresh publication."""
    receipt = invoke(host, request)
    assert receipt["state"] == "complete", receipt
    assert result(host, receipt["operation_id"])["value"]["status"] == "accepted"
    assert invoke(host, request) == inspect(host, receipt["operation_id"])


def recover_admitted(host: SnapshotProcess, request: dict[str, Any], original: str) -> None:
    """Admitted without an effect: startup ambiguity, no replay, reconciled known absence."""
    swept = inspect(host, original)
    assert swept["state"] == "ambiguous", swept
    assert ("effect_unknown", "reconcile") in {
        (d["code"], d["recovery"]) for d in swept["diagnostics"]
    }
    assert invoke(host, request) == swept
    assert_retry_conflict(host, request)
    outcome = reconcile(host, original, "reconcile-absent")
    assert outcome["status"] == "reconciled" and outcome["operation_state"] == "failed"
    reconciled = inspect(host, original)
    assert reconciled["state"] == "failed" and reconciled["revision"] == swept["revision"] + 1
    assert outcome["reconciliation_ref"]["identity"] in {
        ref["identity"] for ref in reconciled["evidence"]
    }
    assert invoke(host, request) == reconciled
    again = reconcile(host, original, "reconcile-again")
    assert again["status"] == "already_terminal" and again["reconciliation_ref"] is None
    # Recovery after the failed attempt keeps that failure's evidence as distinct prior
    # evidence and never rewrites the terminal receipt (requirement 5.6).
    assert again["prior_evidence"] == [outcome["reconciliation_ref"]]
    assert inspect(host, original) == reconciled
    assert_retry_conflict(host, request)


def recover_committed(
    host: SnapshotProcess,
    request: dict[str, Any],
    original: str,
    payload: dict[str, Any],
    crashed: dict[str, Any],
) -> None:
    """Effect committed before the receipt: one acceptance reconciled from stored bytes."""
    swept = inspect(host, original)
    assert swept["state"] == "ambiguous", swept
    assert ("effect_unknown", "reconcile") in {
        (d["code"], d["recovery"]) for d in swept["diagnostics"]
    }
    assert invoke(host, request) == swept
    assert_retry_conflict(host, request)
    outcome = reconcile(host, original, "reconcile-committed")
    assert outcome["status"] == "reconciled" and outcome["operation_state"] == "complete"
    # The committed effect's own evidence, retained before the kill, is reported as prior
    # evidence distinct from the new reconciliation reference (requirement 5.6).
    prior = {ref["identity"]: ref["scope"] for ref in outcome["prior_evidence"]}
    assert set(prior.values()) == {"publication_decided", "snapshot_persisted"}
    assert set(prior) <= set(crashed["evidence"])
    assert outcome["reconciliation_ref"]["identity"] not in prior
    reconciled = inspect(host, original)
    assert {ref["identity"] for ref in reconciled["evidence"]} >= {
        *prior,
        outcome["reconciliation_ref"]["identity"],
    }
    assert reconciled["state"] == "complete" and reconciled["revision"] == swept["revision"] + 1
    assert reconciled["result_availability"] == "available"
    published = result(host, original)
    assert published["receipt"] == reconciled
    assert published["value"]["status"] == "accepted"
    assert invoke(host, request) == reconciled
    duplicate = invoke(host, command(payload, "after-recovery", "1"))
    assert result(host, duplicate["operation_id"])["value"]["status"] == "existing"
    again = reconcile(host, original, "reconcile-again")
    assert again["status"] == "already_terminal" and again["reconciliation_ref"] is None
    assert_retry_conflict(host, request)


def recover_complete(host: SnapshotProcess, request: dict[str, Any], original: str) -> None:
    """Receipt recorded but never acknowledged: retry returns it, nothing is reconciled."""
    retained_receipt = inspect(host, original)
    assert retained_receipt["state"] == "complete"
    assert invoke(host, request) == retained_receipt
    assert_retry_conflict(host, request)
    assert result(host, original)["value"]["status"] == "accepted"
    outcome = reconcile(host, original, "reconcile-terminal")
    assert outcome["status"] == "already_terminal" and outcome["reconciliation_ref"] is None
    assert inspect(host, original) == retained_receipt


async def interfaces_agree(host: SnapshotProcess, operation_id: str) -> None:
    identity = {"operation_id": operation_id}
    assert await host.mcp("craftreport.inspect.v1", identity) == inspect(host, operation_id)


def check_crashed_rows(found: dict[str, Any], cutpoint: str) -> str | None:
    state, snapshot_count, result_count = AFTER_CRASH[cutpoint]
    published = publications(found)
    assert len(found["snapshots"]) == snapshot_count
    if state is None:
        assert published == {} and found["results"] == {}
        return None
    ((original, value),) = published.items()
    assert value["retry_key"] == "cut-original" and value["state"] == state
    assert len([r for r in found["results"].values() if r["operation_id"] == original]) == (
        result_count
    )
    for snapshot in found["snapshots"]:
        assert snapshot["operation_id"] == original
        assert snapshot["snapshot_sha256"] == snapshot["snapshot_digest"]
        assert snapshot["producer_sha256"] == snapshot["content_digest"]
    return original


def check_recovered_rows(
    crashed: dict[str, Any], final: dict[str, Any], cutpoint: str, original: str | None
) -> None:
    # Append-only history: every observation and content row retained at the crash survives.
    for key, value in crashed["observations"].items():
        assert final["observations"][key] == value
    assert all(final["results"][key] == value for key, value in crashed["results"].items())
    assert all(final["evidence"][key] == value for key, value in crashed["evidence"].items())
    assert final["deployment"] == crashed["deployment"]
    published = publications(final)
    recovered = [s for s in final["snapshots"] if s["producer_version"] == 3]
    if original is None:
        assert len(recovered) == 1 and recovered[0]["operation_id"] in published
        return
    assert recovered == crashed["snapshots"]
    assert len(recovered) == (0 if cutpoint == "after_admission" else 1)
    # Known absence retains no result; a committed publication retains exactly one.
    assert len([r for r in final["results"].values() if r["operation_id"] == original]) == (
        0 if cutpoint == "after_admission" else 1
    )
    states = [
        final["observations"][key]["state"]
        for key in sorted(final["observations"], key=lambda k: int(k.split("#")[1]))
        if key.startswith(original + "#")
    ]
    reconciliations = [
        identity
        for identity, value in final["evidence"].items()
        if value["operation_id"] == original and value["scope"] == "reconciliation"
    ]
    if cutpoint == "after_receipt":
        assert final["commands"][original] == crashed["commands"][original]
        assert reconciliations == []
        return
    assert states[-2:] == ["ambiguous", "failed" if cutpoint == "after_admission" else "complete"]
    assert len(reconciliations) == 1 and reconciliations[0] not in crashed["evidence"]
    if cutpoint == "after_result":
        assert final["commands"][original]["result_ref"] in crashed["results"]


@pytest.mark.integration
@pytest.mark.parametrize("cutpoint", list(AFTER_CRASH))
def test_killed_host_cutpoint_reopens_to_one_acceptance_or_known_absence(
    installed: InstalledFixture, run_directory: Path, payload: dict[str, Any], cutpoint: str
) -> None:
    directory = run_directory / cutpoint
    directory.mkdir()
    database = directory / "retained.sqlite3"
    payload["producer_version"] = "3"
    request = command(payload, "cut-original", "absent")
    epoch, _ = crash(installed, database, directory, cutpoint, lambda _: request)
    crashed = retained(directory, "after-kill", database)
    original = check_crashed_rows(crashed, cutpoint)

    host = SnapshotProcess(installed, database, directory / "reopened")
    try:
        assert host.catalog["deployment_epoch"] == epoch
        if original is None:
            recover_absent(host, request)
        elif cutpoint == "after_admission":
            recover_admitted(host, request, original)
        elif cutpoint == "after_receipt":
            recover_complete(host, request, original)
        else:
            recover_committed(host, request, original, payload, crashed)
        if original is not None:
            asyncio.run(interfaces_agree(host, original))
        winner = race(host, payload, "absent" if cutpoint == "after_admission" else "1")
        asyncio.run(race_agrees(host, winner))
    finally:
        host.close()
    final = retained(directory, "after-recovery", database)
    check_recovered_rows(crashed, final, cutpoint, original)
    raced = [s for s in final["snapshots"] if s["producer_version"] == 4]
    assert [s["operation_id"] for s in raced] == [winner["operation_id"]]


def published(host: SnapshotProcess, request: dict[str, Any]) -> dict[str, Any]:
    receipt = invoke(host, request)
    assert receipt["state"] == "complete", receipt
    readback = result(host, receipt["operation_id"])
    assert readback["receipt"] == receipt
    return readback


def state_of(host: SnapshotProcess, request: dict[str, Any]) -> BindingState:
    state = BindingResultCodec().decode(published(host, request)["value"])
    assert isinstance(state, BindingState), state
    return state


def control_request(state: BindingState, action: Action, key: str) -> dict[str, Any]:
    request = ControlRequest(state.spec.binding_id, action, state.generation)
    return {
        "operation": "runtime.control",
        "contract_version": "1",
        "payload": json.loads(canonical_bytes(control_codec().encode(request))),
        "correlation_id": key,
        "retry_key": key,
        "expected_versions": [
            {
                "resource": {"kind": "binding", "identity": state.spec.binding_id},
                "version": str(state.revision),
            }
        ],
    }


def control(host: SnapshotProcess, binding_id: str, action: Action, key: str) -> BindingState:
    current = state_of(host, inspect_request(binding_id))
    return state_of(host, control_request(current, action, key))


def settled(host: SnapshotProcess, binding_id: str) -> BindingState:
    """Wait until a pause behind an in-flight preparation has resolved."""
    deadline = time.monotonic() + 20
    while (state := state_of(host, inspect_request(binding_id))).pause_pending:
        assert time.monotonic() < deadline, state
        time.sleep(0.2)
    return state


# (held cutpoint, held binding, held action, committed intent of the held binding)
CONTROLS: dict[str, tuple[str, str, Action, str]] = {
    "paused-before-save": ("after_admission", "paused-binding", "stop", "paused"),
    "paused-after-save": ("after_effect", "paused-binding", "stop", "stopped"),
    "running-before-save": ("after_admission", "binding", "pause", "running"),
}


def ticked(host: SnapshotProcess, binding_id: str) -> BindingState:
    """Wait for the running binding's periodic scheduler tick to finish.

    The tick (default ten-second interval) sets and clears a pending operation, so the
    retained file is quiet for most of an interval right after a completed tick.
    """
    first = state_of(host, inspect_request(binding_id))
    deadline = time.monotonic() + 40
    while (
        state := state_of(host, inspect_request(binding_id))
    ).revision == first.revision or state.pending_operation_id is not None:
        assert time.monotonic() < deadline, state
        time.sleep(0.1)
    return state


def lifecycle(host: SnapshotProcess, payload: dict[str, Any], case: str) -> dict[str, Any]:
    """Two bound bindings, one quiescent paused; ``armed`` starts the other.

    The running binding's scheduler changes its revision every interval, so it starts
    only after the idle-file probe, and the held control follows a completed tick.
    """
    published(host, command(payload, "publish", "absent"))
    running = installed_spec(payload["feed_id"])
    paused = replace(running, binding_id="paused-binding")
    for spec in (running, paused):
        state_of(host, bind_request(spec, 0, "absent", "bind-" + spec.binding_id))
    control(host, paused.binding_id, "start", "start-paused")
    assert control(host, paused.binding_id, "pause", "pause-paused").intent == "paused"
    settled(host, paused.binding_id)
    return {"case": case}


def armed(host: SnapshotProcess, prepared: dict[str, Any]) -> dict[str, Any]:
    """Start the running binding after the idle probe, then pin the held control
    right after a completed scheduler tick, inside the quiet part of its interval."""
    _, binding_id, action, _ = CONTROLS[prepared["case"]]
    assert control(host, "binding", "start", "start-running").intent == "running"
    current = ticked(host, "binding")
    if binding_id != "binding":
        current = state_of(host, inspect_request(binding_id))
    return control_request(current, action, "cut-control")


def crashed_control(found: dict[str, Any], case: str) -> str:
    cutpoint, binding_id, _, intent = CONTROLS[case]
    ((original, value),) = (
        (op, value)
        for op, value in found["commands"].items()
        if value["retry_key"] == "cut-control"
    )
    assert value["state"] == ("accepted" if cutpoint == "after_admission" else "pending")
    running, paused = found["bindings"]["binding"], found["bindings"]["paused-binding"]
    assert running["intent"] == "running" and not running["recovery_required"]
    assert paused["intent"] in ("paused", "stopped") and not paused["recovery_required"]
    # The held control either never committed or committed its intent before the kill,
    # and its operation is linked to the committed intent exactly when it committed.
    assert found["bindings"][binding_id]["intent"] == intent
    linked = [
        fact["scope"] for fact in found["evidence"].values() if fact["operation_id"] == original
    ]
    assert linked == ([] if cutpoint == "after_admission" else ["binding_persisted"])
    return original


@pytest.mark.integration
@pytest.mark.parametrize("case", list(CONTROLS))
def test_killed_host_reconciles_control_exactly_without_replaying_it(
    installed: InstalledFixture, run_directory: Path, payload: dict[str, Any], case: str
) -> None:
    cutpoint, binding_id, _, intent = CONTROLS[case]
    directory = run_directory / ("control-" + case)
    directory.mkdir()
    database = directory / "retained.sqlite3"
    _, request = crash(
        installed,
        database,
        directory,
        cutpoint,
        lambda host: lifecycle(host, payload, case),
        armed,
    )
    crashed = retained(directory, "after-kill", database)
    original = crashed_control(crashed, case)

    host = SnapshotProcess(installed, database, directory / "reopened")
    try:
        # Paused/stopped intent survives as committed; running intent survives
        # suspended until an authorized target revalidation.
        paused = state_of(host, inspect_request("paused-binding"))
        assert (paused.intent, paused.recovery_required) == (
            crashed["bindings"]["paused-binding"]["intent"],
            False,
        )
        running = state_of(host, inspect_request("binding"))
        assert (running.intent, running.recovery_required) == ("running", True)
        held = state_of(host, inspect_request(binding_id))
        swept = inspect(host, original)
        assert swept["state"] == "ambiguous", swept
        assert invoke(host, request) == swept
        outcome = reconcile(host, original, "reconcile-control")
        (directory / "reconcile-control.json").write_text(json.dumps(outcome, indent=2))
        # The linked intent change decides the control exactly: committed once, or
        # known absent when the host died before its save.
        committed = cutpoint == "after_effect"
        assert outcome["status"] == "reconciled", outcome
        assert outcome["operation_state"] == ("complete" if committed else "failed"), outcome
        terminal = inspect(host, original)
        assert terminal["state"] == outcome["operation_state"], terminal
        if committed:
            assert result(host, original)["value"]["intent"] == intent
        # A retry of the same request returns the terminal receipt and never re-executes.
        assert invoke(host, request) == terminal
        assert reconcile(host, original, "reconcile-again")["status"] == "already_terminal"
        assert state_of(host, inspect_request(binding_id)) == held
        revalidated = reconcile_binding(host, running)
        assert (revalidated.intent, revalidated.recovery_required) == ("running", False)
    finally:
        host.close()
    final = retained(directory, "after-recovery", database)
    for key, value in crashed["observations"].items():
        assert final["observations"][key] == value
    assert final["bindings"]["paused-binding"] == crashed["bindings"]["paused-binding"]
    assert final["bindings"]["binding"]["intent"] == "running"
    # Exactly one linked save for a committed control, none for an absent one.
    saves = [
        fact
        for fact in final["evidence"].values()
        if fact["operation_id"] == original and fact["scope"] == "binding_persisted"
    ]
    assert len(saves) == (1 if cutpoint == "after_effect" else 0)


def reconcile_binding(host: SnapshotProcess, state: BindingState) -> BindingState:
    receipt = invoke(
        host,
        {
            "operation": "runtime.reconcile",
            "contract_version": "1",
            "payload": {
                "operation_id": None,
                "binding_id": state.spec.binding_id,
                "expected_generation": str(state.generation),
                "run_id": None,
                "observation": None,
            },
            "correlation_id": "revalidate",
            "retry_key": "revalidate",
            "expected_versions": [
                {
                    "resource": {"kind": "binding", "identity": state.spec.binding_id},
                    "version": str(state.revision),
                }
            ],
        },
    )
    assert receipt["state"] == "complete", receipt
    assert result(host, receipt["operation_id"])["value"]["status"] == "reconciled"
    return state_of(host, inspect_request(state.spec.binding_id))


@pytest.mark.integration
def test_stopped_host_purge_tombstones_and_retained_retry_never_reexecutes(
    installed: InstalledFixture, run_directory: Path, payload: dict[str, Any]
) -> None:
    directory = run_directory / "purge"
    directory.mkdir()
    database = directory / "retained.sqlite3"
    payload["producer_version"] = "3"
    request = command(payload, "original", "absent")
    host = SnapshotProcess(installed, database, directory / "first")
    try:
        original = published(host, request)
        assert original["value"]["status"] == "accepted"
        reference = original["value"]["requested"]
        read = invoke(host, read_request(reference, "read"))
        content = result(host, read["operation_id"])["value"]
        assert content["content_digest"] == reference["content_digest"]
        catalog = host.catalog
        selection = {
            "snapshots": [[reference["feed_id"], 3, reference["content_digest"]]],
            "results": [[read["operation_id"], read["result_ref"]]],
        }
        before = digest(database)
        running = installed_purge(installed, database, DEPLOYMENT, selection)
        assert running == {"unavailable": "retention"}
        assert digest(database) == before
    finally:
        host.close()
    stopped = retained(directory, "stopped", database)
    report = installed_purge(installed, database, DEPLOYMENT, selection)
    assert report == {"deployment_epoch": catalog["deployment_epoch"], **selection}
    purged = retained(directory, "purged", database)
    assert purged["commands"] == stopped["commands"]
    assert purged["observations"] == stopped["observations"]
    assert purged["feeds"] == stopped["feeds"] and purged["deployment"] == stopped["deployment"]
    (before_row,), (after_row,) = stopped["snapshots"], purged["snapshots"]
    identity = ("feed_id", "producer_version", "operation_id", "content_digest")
    assert {k: after_row[k] for k in identity} == {k: before_row[k] for k in identity}
    assert after_row["snapshot_sha256"] != before_row["snapshot_sha256"]
    assert (
        purged["results"][read["result_ref"]]["sha256"]
        != (stopped["results"][read["result_ref"]]["sha256"])
    )

    host = SnapshotProcess(installed, database, directory / "reopened")
    try:
        assert host.catalog["deployment_epoch"] == catalog["deployment_epoch"]
        assert host.catalog["retention_profile"] == catalog["retention_profile"]
        # The retained retry identity is never executed again. Its receipt cites evidence
        # whose snapshot content was deliberately removed, so every read reports that
        # removal as known-missing evidence, never as unavailable storage.
        operation_id = original["receipt"]["operation_id"]
        for outcome in (
            invoke(host, request),
            inspect(host, operation_id),
            result(host, operation_id),
        ):
            assert outcome["diagnostic"]["code"] == "evidence_missing", outcome
        assert_retry_conflict(host, request)
        removed = invoke(host, read_request(reference, "read-after-purge"))
        assert result(host, removed["operation_id"])["value"]["kind"] == "missing"
        for outcome in (inspect(host, read["operation_id"]), result(host, read["operation_id"])):
            assert outcome["diagnostic"]["code"] == "result_missing", outcome
        again = published(host, command(payload, "after-purge", "1"))
        assert (again["value"]["status"], again["value"]["content_availability"]) == (
            "existing",
            "missing",
        )
        stale = published(host, command({**payload, "producer_version": "2"}, "stale", "1"))
        assert stale["value"]["status"] == "stale_version"
    finally:
        host.close()
    final = retained(directory, "reopened", database)
    assert final["snapshots"] == purged["snapshots"] and final["feeds"] == purged["feeds"]
    assert (
        final["commands"][original["receipt"]["operation_id"]]
        == (purged["commands"][original["receipt"]["operation_id"]])
    )
    (directory / "outcomes.json").write_text(
        json.dumps({"report": report, "again": again, "stale": stale}, indent=2)
    )


def stored(directory: Path) -> list[str]:
    return sorted(path.name for path in directory.iterdir() if path.name.startswith("retained"))


@pytest.fixture
def restored(request: pytest.FixtureRequest) -> Iterator[list[Path]]:
    paths: list[Path] = []
    yield paths
    for path in paths:
        path.chmod(stat.S_IRUSR | stat.S_IWUSR)


@pytest.mark.integration
@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permission denial")
def test_unavailable_and_unknown_storage_fail_closed_without_volatile_fallback(
    installed: InstalledFixture,
    run_directory: Path,
    payload: dict[str, Any],
    restored: list[Path],
) -> None:
    directory = run_directory / "fail-closed"
    directory.mkdir()
    database = directory / "retained.sqlite3"
    payload["producer_version"] = "3"
    host = SnapshotProcess(installed, database, directory / "running")
    try:
        original = published(host, command(payload, "original", "absent"))
        reference = original["value"]["requested"]
        files = stored(directory)
        before = digest(database)
        newer = command({**payload, "producer_version": "4"}, "during-outage", "1")
        restored.append(database)
        database.chmod(0)
        refused = invoke(host, newer)
        unread = invoke(host, read_request(reference, "read-during-outage"))
        uninspected = inspect(host, original["receipt"]["operation_id"])
        for outcome in (refused, unread, uninspected):
            assert outcome["diagnostic"]["code"] == "service_unavailable", outcome
        assert stored(directory) == files
        database.chmod(stat.S_IRUSR | stat.S_IWUSR)
        assert digest(database) == before
        assert invoke(host, read_request(reference, "read-after-outage"))["state"] == "complete"
        assert published(host, newer)["value"]["status"] == "accepted"
    finally:
        host.close()
    recovered = retained(directory, "after-outage", database)
    assert [s["producer_version"] for s in recovered["snapshots"]] == [3, 4]
    assert len(publications(recovered)) == 2


@pytest.mark.integration
def test_unknown_schema_fails_closed_for_host_and_purge(
    installed: InstalledFixture, run_directory: Path, payload: dict[str, Any]
) -> None:
    directory = run_directory / "unknown-schema"
    directory.mkdir()
    database = directory / "retained.sqlite3"
    payload["producer_version"] = "3"
    host = SnapshotProcess(installed, database, directory / "running")
    try:
        reference = published(host, command(payload, "original", "absent"))["value"]["requested"]
    finally:
        host.close()
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("UPDATE deployment SET schema_version = 99")
    files = stored(directory)
    unknown = digest(database)
    started = attempt_host(installed, database)
    (directory / "unknown-schema-host.json").write_text(
        json.dumps(
            {"exit_code": started.returncode, "stdout": started.stdout, "stderr": started.stderr},
            indent=2,
        )
    )
    assert started.returncode != 0 and '"port"' not in started.stdout, started
    assert "StorageUnavailable" in started.stderr
    selection = {
        "snapshots": [[reference["feed_id"], 3, reference["content_digest"]]],
        "results": [],
    }
    maintenance = installed_purge(installed, database, DEPLOYMENT, selection)
    assert maintenance == {"unavailable": "retention"}
    assert digest(database) == unknown
    assert stored(directory) == files
