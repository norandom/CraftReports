"""Real owned deployment held idle: served assets must outlive the start command."""

import json
import os
import platform
import subprocess
import time
from datetime import datetime
from pathlib import Path

import httpx
import pytest

from scripts.browser_verification import deployment, journey, release
from scripts.browser_verification.config import Bounds, OwnedDeployment, RunConfig
from scripts.browser_verification.contracts import CleanupFinding, Succeeded

from .release_pin import PIN

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]
HOLD = 125.0


def distribution_state() -> str:
    listing = subprocess.run(
        ["wsl.exe", "-l", "-v"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=dict(os.environ, WSL_UTF8="1"),
        timeout=30,
        check=True,
    ).stdout
    rows = (line.replace("*", " ").split() for line in listing.splitlines())
    return next(row[1] for row in rows if row and row[0] == "Debian")


def assert_owned_cleanup(registry: journey.ResourceRegistry, mode: str) -> None:
    """Accepted deployment and processes; owned WSL has exactly one attached client among them."""
    deployments = [item for item in registry.findings if item.resource_kind == "deployment"]
    assert len(deployments) == 1 and deployments[0].accepted, deployments
    processes = [item for item in registry.findings if item.resource_kind == "process"]
    assert processes and all(item.accepted for item in processes), processes
    attached = [item for item in processes if "compose-client" in item.identity]
    assert len(attached) == (1 if mode == "owned-wsl" else 0), attached


def verified(lease: deployment.DeploymentLease, label: str, record: dict[str, object]) -> None:
    started = time.monotonic()
    try:
        with httpx.Client() as client:
            deployment.verify(lease.origin, lease.assets, started + 30, client)
        record[label] = {"at": datetime.now().astimezone().isoformat(), "result": "verified"}
    except (httpx.HTTPError, ValueError) as error:
        record[label] = {"at": datetime.now().astimezone().isoformat(), "result": repr(error)}
        raise


def test_owned_deployment_survives_idle_lease() -> None:
    root = Path(
        os.environ.get(
            "CRAFTREPORT_BROWSER_EVIDENCE",
            str(ROOT / "artifacts/browser-verification/task-4.3/hold"),
        )
    ).resolve()
    wsl = platform.system() == "Windows"
    config = RunConfig(
        deployment=OwnedDeployment(mode="owned-wsl" if wsl else "owned-linux"),
        output_root=root,
        headed=False,
        bounds=Bounds(action=10, cleanup=60),
        **PIN,
    )
    selected = release.resolve_release(config)
    assert isinstance(selected, Succeeded), selected
    cache = os.environ.get(
        "CRAFTREPORT_BROWSER_CACHE", str(ROOT / "artifacts/browser-verification/cache")
    )
    bundle = release.acquire(selected.payload, Path(cache).resolve())
    assert isinstance(bundle, Succeeded), bundle
    registry = journey.ResourceRegistry(config.run_id)
    state = deployment.DeploymentState(registry)
    record: dict[str, object] = {"run_id": str(config.run_id), "hold_seconds": HOLD}
    config.run_directory.mkdir(parents=True, exist_ok=True)
    closed: CleanupFinding | None = None
    try:
        if wsl:
            # Any other open WSL session keeps the distribution alive and voids the scenario.
            record["debian_before"] = distribution_state()
            assert record["debian_before"] == "Stopped", "precondition: Debian must be Stopped"
        prepared = deployment.prepare(config, bundle.payload, state)
        assert isinstance(prepared, Succeeded), prepared
        verified(prepared.payload, "first_verification", record)
        idle = time.monotonic()
        time.sleep(HOLD)
        record["idle_seconds"] = time.monotonic() - idle
        if wsl:
            record["debian_after_hold"] = distribution_state()
        verified(prepared.payload, "second_verification", record)
    finally:
        if state.lease:
            closed = deployment.close(state, config.bounds.cleanup)
            (config.run_directory / "deployment-cleanup.json").write_text(
                closed.model_dump_json(indent=2), encoding="utf-8"
            )
            record["deployment_accepted"] = closed.accepted
        record["process_findings"] = [
            {"identity": item.identity, "status": item.status, "accepted": item.accepted}
            for item in registry.findings
            if item.resource_kind == "process"
        ]
        (config.run_directory / "hold.json").write_text(
            json.dumps(record, indent=2), encoding="utf-8"
        )
    assert closed is not None and closed.accepted, closed
    assert closed.status == "graceful" and not closed.survivors
    assert_owned_cleanup(registry, config.deployment.mode)
    assert isinstance(record["idle_seconds"], float) and record["idle_seconds"] >= 120
    if wsl:
        continuity = json.loads(
            (config.run_directory / "deployment-continuity.json").read_text(encoding="utf-8")
        )
        assert continuity["started_at_acquisition"] == continuity["started_at_closure"]
        assert continuity["started_at_acquisition"] and not continuity["unexpected_disconnect"]
