"""Real released-browser draft export journey through the composed facade (task 12, slice 1).

Feasibility only. The public gridcraft operations of the real composed facade drive the
tag-pinned official v0.7.0 page. Nothing here accepts task 12 or changes discovery status.
Upstream snapshot/pack providers and the preparation receipt are owner-accepted doubles.
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import platform
import statistics
import subprocess
import time
from collections.abc import Awaitable, Callable, Generator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

import httpx
import openpyxl
import pytest
import test_browser as host
from craftreport_gridcraft import browser as gc_browser
from craftreport_gridcraft.app_values import AppSettings, BrowserTarget
from craftreport_gridcraft.artifacts import with_final_designation
from craftreport_gridcraft.capability import implementation_digest
from craftreport_gridcraft.codecs import export_request_codec, open_report_codec
from craftreport_gridcraft.facts import AppFacts
from craftreport_gridcraft.operations import AppOperations
from craftreport_gridcraft.values import (
    PROFILE,
    AppIssue,
    ExportRequest,
    MappingPlan,
    OpenReportRequest,
    OwnedLayout,
)
from craftreport_gridcraft.workbook import validate_mapping
from fastapi import FastAPI
from playwright.async_api import Page
from test_app_export import (
    _build_composed_execution,  # pyright: ignore[reportPrivateUsage]
    _prep_facade,  # pyright: ignore[reportPrivateUsage]
    assert_export_untested,
)

from craftreport.adapters.canonical import canonical_bytes
from craftreport.adapters.transport_wire import TransportWireAdapter
from craftreport.contracts import ExpectedVersion, JsonObject
from craftreport.interfaces.http import rest_router
from craftreport.interfaces.principal import AuthenticatedIdentity, PrincipalBoundary
from craftreport.policies.values import QualityEvaluation
from craftreport.reporting.ports import PreparationResult, ReportFailure
from craftreport.reporting.prepared import PreparedReport
from craftreport.runtime.values import RunPins, TargetIdentity
from scripts.browser_verification import browser, deployment
from scripts.browser_verification.config import Bounds, OwnedDeployment, RunConfig

EVIDENCE = host.ROOT / "artifacts/gridcraft/task-12/browser-export"
DESTINATION = "dest-1"
# Parent shell holding only the released iframe and the PRODUCTION receiver script.
JOURNEY_PARENT = (
    '<!doctype html><html lang="en"><meta charset="utf-8">\n'
    '<title>Export journey shell</title><link rel="icon" href="data:,">\n'
    "<style>html,body,iframe{margin:0;width:100%;height:100%;border:0}</style>\n"
    '<iframe id="app" title="Released GridCraft"></iframe><script>'
    + gc_browser.RECEIVER_SCRIPT
    + "app.src='/app/index.html?host=parent';\n</script></html>"
)
# Real-time bounds, about 2x the measurement on this host: run 997eb54a measured 1.58 s mean per
# production cell read (311 reads); run 47bcd267 measured open_report 89.8 s and a complete draft
# export 780.7 s through the facade, and a whole probe of about 1,330 s.
OPEN_BOUND = 180.0
EXPORT_BOUND = 1600.0
OBSERVER_TIMEOUT = 2700.0
# Owned cleanup (context close with video flush, decoded-frame check). The 30 s default timed out
# for the 15-20 minute recordings of run 47bcd267; measured again from the cleanup findings.
CLEANUP_BOUND = 240.0
POLL_SECONDS = 2.0
WATCHED = ("open_report", "observe", "apply", "capture_export_save", "reopen")


class Timeline:
    """Per-stage elapsed times, driver calls and every production cell read."""

    def __init__(self) -> None:
        self.origin = time.monotonic()
        self.stages: list[dict[str, object]] = []
        self.calls: list[dict[str, object]] = []
        self.reads: list[dict[str, object]] = []
        self.types: list[dict[str, object]] = []
        self.pages: dict[int, str] = {}

    def now(self) -> float:
        return round(time.monotonic() - self.origin, 3)

    @contextmanager
    def stage(self, name: str) -> Generator[None]:
        start = self.now()
        entry: dict[str, object] = {"stage": name, "started": start, "outcome": "failed"}
        self.stages.append(entry)
        try:
            yield
            entry["outcome"] = "passed"
        finally:
            entry["seconds"] = round(self.now() - start, 3)

    def calibration(self) -> dict[str, object]:
        def summary(items: list[dict[str, object]]) -> dict[str, object]:
            secs = sorted(cast(float, x["seconds"]) for x in items)
            if not secs:
                return {"count": 0}
            return {
                "count": len(secs),
                "total": round(sum(secs), 3),
                "mean": round(statistics.fmean(secs), 3),
                "median": round(statistics.median(secs), 3),
                "p95": secs[min(len(secs) - 1, int(len(secs) * 0.95))],
                "max": secs[-1],
                "errors": sum(1 for x in items if "error" in x),
            }

        by_page = {p: [r for r in self.reads if r["page"] == p] for p in set(self.pages.values())}
        return {
            "reads": summary(self.reads),
            "reads_by_page": {p: summary(r) for p, r in by_page.items()},
            "stages": self.stages,
        }


def _timed_call(
    timeline: Timeline, name: str, call: Callable[..., Awaitable[Any]]
) -> Callable[..., Awaitable[Any]]:
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = timeline.now()
        entry: dict[str, object] = {"call": name, "started": start}
        try:
            result = await call(*args, **kwargs)
            entry["result"] = repr(result)[:400] if isinstance(result, AppIssue) else "ok"
            return result
        except BaseException as error:
            entry["error"] = f"{type(error).__name__}: {error}"[:400]
            raise
        finally:
            entry["seconds"] = round(timeline.now() - start, 3)
            timeline.calls.append(entry)

    return wrapper


def _timed_read(
    timeline: Timeline, call: Callable[[Page, str, float], Awaitable[tuple[str, str]]]
) -> Callable[[Page, str, float], Awaitable[tuple[str, str]]]:
    async def read(page: Page, address: str, timeout: float = 5.0) -> tuple[str, str]:
        start = timeline.now()
        entry: dict[str, object] = {
            "page": timeline.pages.get(id(page), "unknown"),
            "address": address,
            "started": start,
        }
        try:
            reference, value = await call(page, address, timeout)
            entry["value"] = value
            return reference, value
        except BaseException as error:
            entry["error"] = f"{type(error).__name__}: {error}"[:400]
            raise
        finally:
            entry["seconds"] = round(timeline.now() - start, 3)
            timeline.reads.append(entry)

    return read


def _timed_type(
    timeline: Timeline, call: Callable[[Page, str, str | int], Awaitable[None]]
) -> Callable[[Page, str, str | int], Awaitable[None]]:
    async def type_cell(page: Page, address: str, value: str | int) -> None:
        start = timeline.now()
        entry: dict[str, object] = {
            "page": timeline.pages.get(id(page), "unknown"),
            "address": address,
            "typed": value,
            "started": start,
        }
        try:
            await call(page, address, value)
        except BaseException as error:
            entry["error"] = f"{type(error).__name__}: {error}"[:400]
            raise
        finally:
            entry["seconds"] = round(timeline.now() - start, 3)
            timeline.types.append(entry)

    return type_cell


def instrument(monkeypatch: pytest.MonkeyPatch, driver: object, timeline: Timeline) -> None:
    """Pass-through timing only: results, facts and control flow are unchanged."""
    monkeypatch.setattr(gc_browser, "read_cell", _timed_read(timeline, gc_browser.read_cell))
    monkeypatch.setattr(gc_browser, "type_cell", _timed_type(timeline, gc_browser.type_cell))
    for name in WATCHED:
        monkeypatch.setattr(driver, name, _timed_call(timeline, name, getattr(driver, name)))


class Rest:
    """Ordinary REST caller of the composed facade with a token-free transcript."""

    def __init__(self, client: httpx.AsyncClient, timeline: Timeline) -> None:
        self.client = client
        self.timeline = timeline
        self.transcript: list[dict[str, object]] = []

    async def call(self, method: str, path: str, body: JsonObject | None = None) -> Any:
        start = self.timeline.now()
        response = await self.client.request(method, path, json=body)
        value: Any = response.json()
        last = self.transcript[-1] if self.transcript else None
        if last and body is None and (last["path"], last["response"]) == (path, value):
            last["repeated"] = cast(int, last.get("repeated", 0)) + 1
        else:
            self.transcript.append(
                {
                    "at": start,
                    "method": method,
                    "path": path,
                    "request": body,
                    "status": response.status_code,
                    "response": value,
                }
            )
        assert response.status_code in (200, 202), (path, value)
        return value

    async def settle(self, receipt: Any, bound: float, label: str) -> Any:
        deadline = time.monotonic() + bound
        current = receipt
        while current["state"] in ("accepted", "pending"):
            assert time.monotonic() < deadline, f"{label} still {current['state']} after {bound} s"
            await asyncio.sleep(POLL_SECONDS)
            current = await self.call("GET", f"/v1/operations/{receipt['operation_id']}")
        return current


def envelope(
    operation: str, payload: Any, correlation: str, versions: tuple[ExpectedVersion, ...]
) -> JsonObject:
    return {
        "operation": operation,
        "contract_version": "1",
        "payload": payload,
        "correlation_id": correlation,
        "retry_key": None if not versions else "retry-" + correlation,
        "expected_versions": [
            {
                "resource": {"kind": p.resource.kind, "identity": p.resource.identity},
                "version": p.version,
            }
            for p in versions
        ],
    }


def _run(argv: list[str]) -> str:
    done = subprocess.run(argv, capture_output=True, text=True, timeout=60, cwd=host.ROOT)
    return (done.stdout + done.stderr).strip()


def host_state() -> dict[str, object]:
    cpu = "(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average"
    return {
        "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "windows_cpu_load_percent": _run(["powershell.exe", "-NoProfile", "-Command", cpu]),
        "wsl_loadavg": _run(["wsl.exe", "-d", "Debian", "--", "cat", "/proc/loadavg"]),
        "docker_ps": _run(
            ["wsl.exe", "-d", "Debian", "--", "docker", "ps", "--format", "{{.Names}} {{.Status}}"]
        ).splitlines(),
    }


def source_identity() -> dict[str, object]:
    scopes = (
        "packages/craftreport-gridcraft",
        "tests/gridcraft",
        "scripts/browser_verification",
        "src/craftreport",
        "deploy/gridcraft-report",
    )
    status = _run(["git", "status", "--porcelain=v1", "--untracked-files=all", "--", *scopes])
    dirty: dict[str, str] = {}
    for line in status.splitlines():
        path = line[3:].split(" -> ")[-1].strip().strip('"')
        if (host.ROOT / path).is_file():
            dirty[path] = hashlib.sha256((host.ROOT / path).read_bytes()).hexdigest()
    return {
        "git_head": _run(["git", "rev-parse", "HEAD"]),
        "dirty_files_sha256": dirty,
        "gridcraft_implementation_digest": implementation_digest(),
        "journey_test_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "receiver_script_sha256": hashlib.sha256(gc_browser.RECEIVER_SCRIPT.encode()).hexdigest(),
        "parent_shell_sha256": hashlib.sha256(JOURNEY_PARENT.encode()).hexdigest(),
    }


def byte_check(data: bytes, plan: MappingPlan) -> tuple[MappingPlan, dict[str, object]]:
    """Independent openpyxl read of published bytes against the pinned run's owned cells."""
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=False)
    try:
        sheet = book["Report"]
        found = {c.address: getattr(sheet[c.address], "value", None) for c in plan.cells}
        outside = getattr(sheet["M1"], "value", None)
    finally:
        book.close()
    summary = str(found["A3"])
    final = with_final_designation(plan, "DRAFT", summary)
    mismatches = {
        c.address: {"expected": c.value, "found": found[c.address]}
        for c in final.cells
        if not (
            found[c.address] == c.value
            or (type(c.value) is int and found[c.address] == float(c.value))
            or (c.value is None and found[c.address] in (None, ""))
        )
    }
    report: dict[str, object] = {
        "designation": found["A1"],
        "summary_sha256": hashlib.sha256(summary.encode()).hexdigest(),
        "outside": outside,
        "mismatches": mismatches,
    }
    assert found["A1"] == "DRAFT" and outside == "OUTSIDE-UNCHANGED", report
    assert not mismatches, report
    return final, report


def retain(out: Path, timeline: Timeline, journey: dict[str, object]) -> None:
    journey["calls"] = timeline.calls
    journey["typed_cells"] = timeline.types
    host.write_json(out / "calibration.json", timeline.calibration())
    host.write_json(out / "reads.json", timeline.reads)
    host.write_json(out / "journey.json", journey)


async def close_child(config: RunConfig, state: browser.BrowserState) -> dict[str, object]:
    started = time.monotonic()
    await browser.close(config, state)
    elapsed = round(time.monotonic() - started, 3)
    if state.diagnostics:
        state.diagnostics.write(config.run_directory / "diagnostics.json")
    video = state.video.model_dump(mode="json") if state.video else None
    host.write_json(config.run_directory / "video.json", video)
    decoded = bool(state.video and state.video.decoded_frame)
    return {"video": video, "decoded_frame": decoded, "close_seconds": elapsed}


def child_config(config: RunConfig, name: str) -> RunConfig:
    child = config.model_copy(update={"output_root": config.run_directory / name})
    child.run_directory.mkdir(parents=True)
    return child


@pytest.mark.integration
@pytest.mark.skipif(platform.system() != "Windows", reason="approved Windows headless profile")
def test_released_draft_export_journey(
    monkeypatch: pytest.MonkeyPatch,
    prepared: PreparedReport,
    quality: QualityEvaluation,
    run: RunPins,
) -> None:
    config = RunConfig(
        deployment=OwnedDeployment(mode="owned-wsl"),
        headed=False,
        output_root=EVIDENCE,
        trusted_release_sha256=host.ARCHIVE,
        trust_source="approved v0.7.0 Design",
        release_tag=host.RELEASE_TAG,
        bounds=Bounds(cleanup=CLEANUP_BOUND),
    )
    out = config.run_directory
    out.mkdir(parents=True)
    host.write_json(out / "host-state.json", host_state())
    timeline = Timeline()
    journey: dict[str, object] = {
        "scope": "task 12 slice 1 feasibility; draft only; accepts nothing",
        "doubles": "dummy upstream snapshot/pack providers and preparation receipt"
        " (owner-accepted)",
        "rest_client": "httpx ASGI transport against rest_router over the real composed Execution",
        "instrumentation": "pass-through timing wrappers on read_cell, type_cell and driver calls",
        "bounds": {
            "open": OPEN_BOUND,
            "export": EXPORT_BOUND,
            "observer": OBSERVER_TIMEOUT,
            **config.bounds.model_dump(mode="json"),
        },
    }
    original = host.observe_bridge
    marker = "task12-" + uuid4().hex

    async def probe(
        config: RunConfig, lease: deployment.DeploymentLease, state: browser.BrowserState
    ) -> dict[str, object]:
        report = await original(config, lease, state)
        assert state.page and state.diagnostics and lease.project
        live = state.page
        timeline.pages[id(live)] = "live"
        verifier_cfg, reopen_cfg = child_config(config, "verifier"), child_config(config, "reopen")
        verifier, fresh = browser.BrowserState(state.registry), browser.BrowserState(state.registry)
        try:
            await journey_steps(
                config, lease, state, live, verifier_cfg, verifier, reopen_cfg, fresh
            )
        finally:
            retain(out, timeline, journey)  # before owned cleanup, so a cleanup hang loses nothing
            closed: dict[str, object] = {}
            for name, cfg, st in (
                ("verifier", verifier_cfg, verifier),
                ("reopen", reopen_cfg, fresh),
            ):
                if st.driver is not None:
                    closed[name] = await close_child(cfg, st)
            journey["child_contexts"] = closed
        assert all(cast(dict[str, object], c)["decoded_frame"] for c in closed.values()), closed
        return report

    async def journey_steps(
        config: RunConfig,
        lease: deployment.DeploymentLease,
        state: browser.BrowserState,
        live: Page,
        verifier_cfg: RunConfig,
        verifier: browser.BrowserState,
        reopen_cfg: RunConfig,
        fresh: browser.BrowserState,
    ) -> None:
        with timeline.stage("verifier_context"):
            journey["verifier_bridge"] = await original(verifier_cfg, lease, verifier)
        assert verifier.page is not None and lease.project
        project: str = lease.project
        timeline.pages[id(verifier.page)] = "verifier"
        context_id = str(state.context_id)
        identity = TargetIdentity("gridcraft", "browser", context_id, marker)
        target = BrowserTarget(
            identity,
            project,
            context_id,
            str(state.page_id),
            1,
            lease.origin,
            lease.build_sha256,
            next(a.sha256 for a in lease.assets if a.path.endswith(".js")),
            next(a.sha256 for a in lease.assets if a.path.endswith(".wasm")),
            PROFILE.pin,
            marker,
        )
        pins = replace(run, target=identity)
        plan = validate_mapping(prepared, quality, OwnedLayout(target, pins))
        assert isinstance(plan, MappingPlan)
        settings = AppSettings(
            origin=lease.origin,
            deployment_id=project,
            context_id=context_id,
            principal_id="principal-journey",
            artifact_root=str((config.run_directory / "destination").resolve()),
            destination_ids=(DESTINATION,),
            archive_digest=target.archive_digest,
            javascript_digest=target.javascript_digest,
            wasm_digest=target.wasm_digest,
            profile_pin=PROFILE.pin,
        )
        (config.run_directory / "destination").mkdir()
        facts = AppFacts(config.run_directory / "facts")

        def decode(_: JsonObject) -> PreparationResult | ReportFailure:
            return PreparationResult(prepared, quality)

        driver = gc_browser.BrowserDriver(settings)
        instrument(monkeypatch, driver, timeline)
        ops = AppOperations(
            settings,
            driver,
            facts,
            cast(Any, _prep_facade(pins, prepared, quality)),
            decode,
            page=live,
            verifier_page=verifier.page,
        )
        kernel = config.run_directory / "kernel"
        kernel.mkdir()
        facade, _prov, allow, user, export_pins = _build_composed_execution(
            kernel, settings, pins, facts, ops
        )
        boundary, creds = PrincipalBoundary.conformance(
            "127.0.0.1",
            settings.deployment_id,
            (AuthenticatedIdentity(user.subject, user.permitted_scopes),),
            allow,
        )
        app = FastAPI()
        app.include_router(
            rest_router(facade, boundary, lambda: True, "epoch-1", TransportWireAdapter())
        )
        journey["identity"] = {
            **source_identity(),
            "deployment": {
                "project": lease.project,
                "origin": lease.origin,
                "build_sha256": lease.build_sha256,
                "assets": [a.model_dump(mode="json") for a in lease.assets],
            },
            "live": {"context_id": context_id, "page_id": str(state.page_id)},
            "verifier": {
                "context_id": str(verifier.context_id),
                "page_id": str(verifier.page_id),
            },
            "document_marker": marker,
            "run_id": pins.run_id,
            "prepared_digest": pins.prepared_digest,
            "profile_pin": PROFILE.pin.content_digest,
        }
        # open_report declares packs, snapshot and the (not yet bootstrapped) document.
        open_pins = tuple(
            ExpectedVersion(p.resource, "absent") if p.resource.kind == "gridcraft_document" else p
            for p in export_pins
            if p.resource.kind
            in (
                "report_pack_source",
                "report_pack_artifact_scope",
                "snapshot",
                "gridcraft_document",
            )
        )
        export_req = ExportRequest(
            pins, 1, destination_id=DESTINATION, requested_designation="draft"
        )
        headers = {"Authorization": f"Bearer {creds[0].token}"}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://journey", headers=headers
        ) as client:
            rest = Rest(client, timeline)
            try:
                with timeline.stage("discover"):
                    found = await rest.call(
                        "POST", "/v1/invoke", envelope("gridcraft.discover", {}, "discover", ())
                    )
                    value = await rest.call("GET", f"/v1/operations/{found['operation_id']}/result")
                    assert_export_untested(value["value"])
                with timeline.stage("open_report"):
                    payload = json.loads(
                        canonical_bytes(open_report_codec().encode(OpenReportRequest(pins, target)))
                    )
                    sent = await rest.call(
                        "POST",
                        "/v1/invoke",
                        envelope("gridcraft.open_report", payload, "open", open_pins),
                    )
                    opened = await rest.settle(sent, OPEN_BOUND, "open_report")
                    journey["open_receipt"] = opened
                    assert opened["state"] == "complete", opened
                    await rest.call("GET", f"/v1/operations/{opened['operation_id']}/result")
                await live.screenshot(path=str(config.run_directory / "opened.png"))
                with timeline.stage("export"):
                    payload = json.loads(canonical_bytes(export_request_codec().encode(export_req)))
                    request = envelope("gridcraft.export", payload, "export", export_pins)
                    sent = await rest.call("POST", "/v1/invoke", request)
                    exported = await rest.settle(sent, EXPORT_BOUND, "export")
                    journey["export_receipt"] = exported
                await live.screenshot(path=str(config.run_directory / "exported-live.png"))
                await verifier.page.screenshot(
                    path=str(verifier_cfg.run_directory / "exported-verifier.png")
                )
                assert exported["state"] == "complete", exported
                assert [s["stage"] for s in exported["stages"]] == [
                    "prepared",
                    "capture",
                    "stage",
                    "inspect",
                    "reopen",
                    "quality_evaluated",
                    "publish",
                ]
                with timeline.stage("retry_and_result"):
                    assert await rest.call("POST", "/v1/invoke", request) == exported
                    result = await rest.call(
                        "GET", f"/v1/operations/{exported['operation_id']}/result"
                    )
                    assert result["value"]["destination_id"] == DESTINATION
            finally:
                host.write_json(config.run_directory / "rest-transcript.json", rest.transcript)
        publication = facts.read_publication(exported["operation_id"])
        assert publication is not None
        dest = config.run_directory / "destination" / f"{DESTINATION}.xlsx"
        data = dest.read_bytes()
        staged = {
            p.relative_to(config.run_directory).as_posix(): hashlib.sha256(
                p.read_bytes()
            ).hexdigest()
            for p in sorted((config.run_directory / "facts" / "staging").rglob("*.xlsx"))
        }
        files = {
            "destination": dest.relative_to(config.run_directory).as_posix(),
            "destination_sha256": hashlib.sha256(data).hexdigest(),
            "publication_bytes_digest": publication.bytes_digest,
            "publication_artifact_id": publication.artifact_id,
            "staged": staged,
        }
        host.write_json(config.run_directory / "files.json", files)
        assert files["destination_sha256"] == publication.bytes_digest
        assert publication.bytes_digest in staged.values()
        final_plan, byte_report = byte_check(data, plan)
        host.write_json(config.run_directory / "destination-bytes.json", byte_report)
        with timeline.stage("fresh_context_reopen"):
            journey["reopen_bridge"] = await original(reopen_cfg, lease, fresh)
            assert fresh.page is not None and fresh.diagnostics is not None
            timeline.pages[id(fresh.page)] = "reopen"
            reopened = await gc_browser.BrowserDriver(settings).reopen(
                fresh.page, data, final_plan, marker, pins.run_id
            )
            await fresh.page.screenshot(path=str(reopen_cfg.run_directory / "reopened.png"))
            journey["fresh_reopen"] = {
                "opened_sha256": hashlib.sha256(data).hexdigest(),
                "context_id": str(fresh.context_id),
                "page_id": str(fresh.page_id),
                "result": repr(reopened),
            }
            assert not isinstance(reopened, AppIssue), reopened
            assert all(not d.fatal for d in fresh.diagnostics.events)
        for st in (state, verifier):
            assert st.diagnostics and all(not d.fatal for d in st.diagnostics.events)

    monkeypatch.setattr(host, "PARENT", JOURNEY_PARENT)
    monkeypatch.setattr(host, "observe_bridge", probe)
    try:
        asyncio.run(host.readiness(config, monkeypatch, observer_timeout=OBSERVER_TIMEOUT))
    finally:
        retain(out, timeline, journey)
