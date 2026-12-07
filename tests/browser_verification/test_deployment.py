"""Identity/ownership faults are separate from retained real deployment smoke evidence."""

import hashlib
import json
import socket
import subprocess
from pathlib import Path, PurePath, PurePosixPath, PureWindowsPath
from typing import Literal, TextIO, cast
from uuid import uuid4

import httpx
import pytest

from scripts.browser_verification import deployment as d
from scripts.browser_verification import process
from scripts.browser_verification.config import ExternalDeployment, OwnedDeployment, RunConfig
from scripts.browser_verification.contracts import (
    CleanupFinding,
    ContentIdentity,
    Rejected,
    Succeeded,
)
from scripts.browser_verification.journey import ResourceRegistry
from scripts.browser_verification.release import BundleIdentity
from tests.browser_verification.test_release import selected

Owned = Literal["owned-wsl", "owned-linux"]


@pytest.fixture
def bundle(tmp_path: Path) -> BundleIdentity:
    root = tmp_path / "bundle"
    (root / "nested").mkdir(parents=True)
    files: list[ContentIdentity] = []
    for name in ("index.html", "app.js", "app.wasm"):
        data = ("synthetic " + name).encode()
        (root / "nested" / name).write_bytes(data)
        files.append(
            ContentIdentity(path="nested/" + name, sha256=hashlib.sha256(data).hexdigest())
        )
    return BundleIdentity(
        release=selected(tmp_path, b"synthetic archive"),
        archive=tmp_path / "archive.zip",
        root=root,
        files=tuple(files),
    )


def client(bundle: BundleIdentity, wrong: bool = False) -> httpx.Client:
    return httpx.Client(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                content=b"wrong"
                if wrong
                else (bundle.root / "nested" / request.url.path.lstrip("/")).read_bytes(),
            )
        )
    )


def test_external_observation(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = tmp_path / "build.json"
    manifest.write_text(bundle.model_dump_json(), encoding="utf-8")
    config = RunConfig(
        deployment=ExternalDeployment(origin="http://localhost:8871", build_manifest=manifest),
        output_root=tmp_path,
    )
    state = d.DeploymentState(ResourceRegistry(config.run_id))

    def forbidden(*args: object, **kwargs: object) -> str:
        pytest.fail("external deployment must never invoke docker")

    monkeypatch.setattr(d, "run", forbidden)
    with client(bundle) as connection:
        result = d.prepare(config, bundle, state, client=connection)
    assert isinstance(result, Succeeded)
    assert result.payload.project is None
    assert isinstance(state.registry, ResourceRegistry)
    assert not state.registry.tokens
    assert d.close(state, 3).status == "graceful"


@pytest.mark.parametrize("fault", ["manifest", "build", "unreachable"])
def test_external_rejection(tmp_path: Path, bundle: BundleIdentity, fault: str) -> None:
    manifest = tmp_path / "build.json"
    value = bundle.model_dump(mode="json")
    if fault == "manifest":
        value["release"]["sha256"] = "0" * 64
    manifest.write_text(json.dumps(value), encoding="utf-8")
    config = RunConfig(
        deployment=ExternalDeployment(origin="http://localhost:9000", build_manifest=manifest),
        output_root=tmp_path,
    )
    state = d.DeploymentState(ResourceRegistry(config.run_id))
    with client(bundle, wrong=fault == "build") as connection:
        if fault == "unreachable":
            config = config.model_copy(
                update={"bounds": config.bounds.model_copy(update={"readiness": 0.01})}
            )
            connection.close()
            connection = httpx.Client(
                transport=httpx.MockTransport(lambda request: httpx.Response(503))
            )
        result = d.prepare(config, bundle, state, client=connection)
        connection.close()
    assert isinstance(result, Rejected)
    assert isinstance(state.registry, ResourceRegistry)
    assert not state.registry.tokens


class Runtime:
    def __init__(self, config: RunConfig, bundle: BundleIdentity) -> None:
        self.config = config
        self.root = bundle.root / "nested"
        self.present = False
        self.network = False
        self.foreign = False
        self.port = "9000"
        self.calls: list[list[str]] = []
        self.id = "a" * 64
        self.network_id = "b" * 64
        self.started = "2026-12-07T14:52:51.549806638Z"
        self.stalled = False
        self.interrupt = False
        self.early = False
        self.early_on_running = False
        self.hang = False
        self.code = 0
        self.deferred = False
        self.registered_first = False
        self.stdin: object = None

    def up(self, argv: list[str], deadline: float | None = None) -> str:
        self.calls.append(argv)
        self.present = True
        self.network = True
        return ""

    def run(self, mode: d.Mode, argv: list[str], deadline: float) -> str:
        self.calls.append(argv)
        labels = {
            d.LABEL: "foreign" if self.foreign else str(self.config.run_id),
            "com.docker.compose.project": d.project_name(self.config.run_id),
        }
        if argv[0] == "ps" and "status=running" in argv:
            if self.interrupt:
                raise KeyboardInterrupt
            self.early = self.early or self.early_on_running
            return self.id if self.present and not self.stalled else ""
        if argv[0] == "ps":
            return self.id if self.present else ""
        if argv[:2] == ["network", "ls"]:
            return self.network_id if self.network else ""
        if argv[:2] == ["network", "inspect"]:
            return json.dumps([{"Id": self.network_id, "Labels": labels}])
        if argv[:2] == ["network", "rm"]:
            self.network = False
        if argv[0] == "inspect":
            return json.dumps(
                [
                    {
                        "Id": self.id,
                        "Config": {"Labels": labels},
                        "Mounts": [
                            {
                                "Destination": "/usr/share/nginx/html",
                                "Source": d.linux_path(self.root, mode),
                                "RW": False,
                            }
                        ],
                        "State": {
                            "ExitCode": 0,
                            "OOMKilled": False,
                            "Running": False,
                            "StartedAt": self.started,
                        },
                        "NetworkSettings": {
                            "Ports": {"80/tcp": [{"HostPort": self.port, "HostIp": "127.0.0.1"}]}
                        },
                    }
                ]
            )
        if argv[0] == "rm":
            self.present = False
        return ""


class Client:
    """Controlled attached Compose client: it exits by itself once its container is gone."""

    def __init__(self, runtime: Runtime, argv: list[str], stdout: TextIO) -> None:
        self.runtime = runtime
        self.args = argv
        self.pid = 4242
        self.returncode: int | None = None
        self.seen = runtime.present
        stdout.write("x" * 70000 + "compose-tail")
        stdout.flush()

    def poll(self) -> int | None:
        self.seen = self.seen or self.runtime.present
        gone = self.runtime.early or (self.seen and not self.runtime.present)
        if self.returncode is None and gone and not self.runtime.hang:
            self.returncode = self.runtime.code
        return self.returncode

    def wait(self, timeout: float | None = None) -> int:
        self.runtime.calls.append(["client-wait"])
        if (code := self.poll()) is None:
            raise subprocess.TimeoutExpired(self.args, timeout or 0)
        return code

    def terminate(self) -> None:
        self.runtime.calls.append(["terminate"])
        self.returncode = 1


def setup(
    tmp_path: Path,
    bundle: BundleIdentity,
    monkeypatch: pytest.MonkeyPatch,
    mode: Owned | None = None,
) -> tuple[RunConfig, d.DeploymentState, Runtime]:
    native: Owned = "owned-wsl" if tmp_path.drive else "owned-linux"
    if mode not in (None, native):
        # The other platform's path form; linux_path itself is covered separately below.
        def translated(path: PurePath, selected: d.Mode) -> str:
            return "/" + "/".join(path.parts[1:])

        monkeypatch.setattr(d, "linux_path", translated)
    config = RunConfig(
        deployment=OwnedDeployment(mode=mode or native, port=9000), output_root=tmp_path
    )
    registry = ResourceRegistry(config.run_id)
    state = d.DeploymentState(registry)
    runtime = Runtime(config, bundle)

    def port_available(port: int | None) -> int:
        return 9000

    def launch(argv: list[str], *, stdout: TextIO, **options: object) -> Client:
        runtime.stdin = options.get("stdin")
        token = registry.tokens[-1]
        runtime.registered_first = (
            token.kind == "process"
            and "compose-client" in token.identity
            and token.acquisition == "partial"
        )
        if not runtime.deferred:
            runtime.up(argv)
        return Client(runtime, argv, stdout)

    def settle(child: Client, deadline: float) -> bool:
        child.terminate()
        return True

    monkeypatch.setattr(d, "available", port_available)
    monkeypatch.setattr(d, "run", runtime.run)
    monkeypatch.setattr(d, "execute", runtime.up)
    monkeypatch.setattr(process.subprocess, "Popen", launch)
    monkeypatch.setattr(process, "settle", settle)
    return config, state, runtime


def clients(state: d.DeploymentState) -> list[CleanupFinding]:
    assert isinstance(state.registry, ResourceRegistry)
    return [item for item in state.registry.findings if "compose-client" in item.identity]


def continuity(config: RunConfig) -> dict[str, object]:
    path = config.run_directory / "deployment-continuity.json"
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


@pytest.mark.parametrize("mode", ["owned-wsl", "owned-linux"])
def test_owned_and_exact_cleanup(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch, mode: Owned
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch, mode)
    with client(bundle) as connection:
        result = d.prepare(config, bundle, state, client=connection)
    assert isinstance(result, Succeeded)
    assert result.payload.bind_address == "127.0.0.1"
    assert result.payload.origin == "http://localhost:9000"
    assert isinstance(state.registry, ResourceRegistry)
    assert state.registry.tokens[0].acquisition == "acquired"
    prefix = (
        ["wsl.exe", "-d", "Debian", "--", "env"]
        if config.deployment.mode == "owned-wsl"
        else ["env"]
    )
    startup = next(argv for argv in runtime.calls if "compose" in argv)
    assert startup[: len(prefix)] == prefix
    assert startup[len(prefix) + 3] == "docker"
    # Owned WSL keeps its run-owned Compose client attached; native Linux stays detached.
    assert startup[startup.index("up") :] == (["up"] if mode == "owned-wsl" else ["up", "-d"])
    cleanup = d.close(state, 5)
    assert cleanup.status == "graceful" and cleanup.accepted
    assert not cleanup.unexpected_disconnect
    assert cleanup.container_ids == (runtime.id,) and cleanup.network_ids == (runtime.network_id,)
    assert not runtime.present and not runtime.network
    assert ["rm", runtime.id] in runtime.calls
    assert not any("down" in argv or "8871" in argv for argv in runtime.calls)
    assert state.registry.findings and all(item.accepted for item in state.registry.findings)
    if mode == "owned-linux":
        assert not clients(state) and not (config.run_directory / "compose.log").exists()
        return
    assert runtime.registered_first and runtime.stdin == subprocess.DEVNULL
    (attached,) = clients(state)
    assert attached.resource_kind == "process" and attached.native_pid == 4242
    assert attached.status == "graceful" and attached.exit_status == 0
    assert attached.mechanism == "observed-exit" and not attached.requested_force
    events = [argv[:2] for argv in runtime.calls]
    assert events.index(["stop", "--time"]) < events.index(["rm", runtime.id])
    assert events.index(["network", "rm"]) < events.index(["client-wait"])
    assert ["terminate"] not in runtime.calls
    record = continuity(config)
    assert record["container_id"] == runtime.id
    assert record["started_at_acquisition"] == record["started_at_closure"] == runtime.started
    assert record["client_launched"] and record["client_exited"]
    assert record["client_exit_status"] == 0
    assert record["client_exited_during_lease"] is False
    assert record["unexpected_disconnect"] is False
    log = (config.run_directory / "compose.log").read_bytes()
    assert len(log) == 65536 and log.endswith(b"compose-tail")


@pytest.mark.parametrize("mode", ["owned-wsl", "owned-linux"])
@pytest.mark.parametrize("fault", ["project", "port", "build", "labels", "up-timeout", "mount"])
def test_owned_rejections_retain_partial_ownership(
    tmp_path: Path,
    bundle: BundleIdentity,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
    mode: Owned,
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch, mode)
    if fault == "project":
        runtime.present = True
    if fault == "port":
        runtime.port = "9001"
    if fault == "labels":
        runtime.foreign = True
    if fault == "mount":
        (bundle.root / "nested/index.html").write_bytes(b"corrupt")
    if fault == "up-timeout" and mode == "owned-wsl":
        # The attached client created its container, which is never observed running.
        runtime.stalled = True
        config = config.model_copy(
            update={"bounds": config.bounds.model_copy(update={"readiness": 0.5})}
        )
    elif fault == "up-timeout":

        def timeout(argv: list[str], deadline: float) -> str:
            runtime.up(argv)
            raise subprocess.TimeoutExpired(argv, 1)

        monkeypatch.setattr(d, "execute", timeout)
    with client(bundle, wrong=fault == "build") as connection:
        result = d.prepare(config, bundle, state, client=connection)
    assert isinstance(result, Rejected)
    assert isinstance(state.registry, ResourceRegistry)
    if fault in ("project", "mount"):
        assert state.lease is None and not state.registry.tokens
    else:
        assert state.lease is not None and state.registry.tokens
        assert d.close(state, 5).status == (
            "failed" if fault in ("labels", "up-timeout") else "graceful"
        )
        if fault == "labels":
            assert runtime.present
            assert not any(argv[0] in ("rm", "stop") for argv in runtime.calls)


def test_cleanup_survivor_is_failure(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch)
    with client(bundle) as connection:
        assert isinstance(d.prepare(config, bundle, state, client=connection), Succeeded)
    original = runtime.run

    def survivor(mode: d.Mode, argv: list[str], deadline: float) -> str:
        return "" if argv[0] == "rm" else original(mode, argv, deadline)

    monkeypatch.setattr(d, "run", survivor)
    result = d.close(state, 5)
    assert result.status == "failed" and runtime.id in result.survivors


def test_missing_owned_container_without_observed_exit_cannot_pass(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch)
    with client(bundle) as connection:
        assert isinstance(d.prepare(config, bundle, state, client=connection), Succeeded)
    runtime.present = False
    result = d.close(state, 5)
    assert result.status == "failed" and result.exit_status is None
    assert result.container_ids == (runtime.id,)
    assert result.network_ids == (runtime.network_id,)
    assert not result.accepted


def test_available_port_conflict() -> None:
    with socket.socket() as listener:
        listener.bind(("0.0.0.0", 0))
        with pytest.raises(OSError):
            d.available(listener.getsockname()[1])


def test_linux_path_and_probe_preserved() -> None:
    assert (
        d.linux_path(PureWindowsPath("D:/Source/GridDash"), "owned-wsl") == "/mnt/d/Source/GridDash"
    )
    assert d.command("owned-wsl") == ["wsl.exe", "-d", "Debian", "--", "docker"]
    assert d.command("owned-linux") == ["docker"]
    assert d.linux_path(PurePosixPath("/opt/gridcraft"), "owned-linux") == "/opt/gridcraft"
    assert d.project_name(uuid4()) != d.project_name(uuid4())
    with pytest.raises(ValueError):
        OwnedDeployment(mode="owned-wsl", port=8871)


def test_recorded_container_label_change_is_not_lost(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch)
    with client(bundle) as connection:
        assert isinstance(d.prepare(config, bundle, state, client=connection), Succeeded)
    runtime.foreign = True
    original = runtime.run

    def changed(mode: d.Mode, argv: list[str], deadline: float) -> str:
        return "" if argv[0] == "ps" and "--filter" in argv else original(mode, argv, deadline)

    monkeypatch.setattr(d, "run", changed)
    result = d.close(state, 5)
    assert result.status == "failed" and runtime.id in result.survivors
    assert runtime.present


def test_forced_stop_cannot_pass(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch)
    with client(bundle) as connection:
        assert isinstance(d.prepare(config, bundle, state, client=connection), Succeeded)
    original = runtime.run

    def forced(mode: d.Mode, argv: list[str], deadline: float) -> str:
        value = original(mode, argv, deadline)
        if argv[0] == "inspect":
            data = json.loads(value)
            data[0]["State"]["ExitCode"] = 137
            return json.dumps(data)
        return value

    monkeypatch.setattr(d, "run", forced)
    assert d.close(state, 5).status == "forced"
    assert isinstance(state.registry, ResourceRegistry)
    assert state.registry.tokens[0].close_state == "forced"


@pytest.mark.parametrize("mode", ["owned-wsl", "owned-linux"])
def test_delayed_creation_after_startup_timeout_keeps_cleanup_unresolved(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch, mode: Owned
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch, mode)

    def delayed(argv: list[str], deadline: float) -> str:
        # Model the daemon completing its request after the CLI timed out.
        raise subprocess.TimeoutExpired(argv, 1)

    monkeypatch.setattr(d, "execute", delayed)
    if mode == "owned-wsl":
        # The attached client has created nothing when the readiness bound expires.
        runtime.deferred = True
        config = config.model_copy(
            update={"bounds": config.bounds.model_copy(update={"readiness": 0.5})}
        )
    with client(bundle) as connection:
        assert isinstance(d.prepare(config, bundle, state, client=connection), Rejected)
    assert not runtime.present and not runtime.network
    cleanup = d.close(state, 5)
    # The empty snapshot is not proof that the daemon cannot create resources later.
    runtime.present = True
    runtime.network = True
    assert cleanup.status == "failed"
    assert d.project_name(config.run_id) in cleanup.survivors
    assert isinstance(state.registry, ResourceRegistry)
    pending = state.registry.pending_cleanup
    if mode == "owned-wsl":
        # The still-attached client is closed only by a recorded, unaccepted force.
        (attached,) = clients(state)
        assert attached.status == "timed-out" and attached.requested_force
        assert ["terminate"] in runtime.calls and pending[0].identity == attached.identity
        pending = pending[1:]
    assert pending[0].identity == d.project_name(config.run_id)
    assert pending[0].acquisition == "partial"
    assert runtime.present and runtime.network


@pytest.mark.parametrize("exit_point", ["before-running", "before-validation"])
def test_attached_client_early_exit_is_failed_start(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch, exit_point: str
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch, "owned-wsl")
    if exit_point == "before-running":
        runtime.stalled = runtime.early = True
        runtime.code = 1
    else:
        runtime.early_on_running = True
    with client(bundle) as connection:
        result = d.prepare(config, bundle, state, client=connection)
    assert isinstance(result, Rejected)
    assert result.finding.observed[0].startswith("compose client exited before")
    assert isinstance(state.registry, ResourceRegistry) and not state.acquired
    assert state.registry.tokens[0].acquisition == "partial"
    closed = d.close(state, 5)
    # Containers and networks the client already created are closed by exact identity.
    assert ["rm", runtime.id] in runtime.calls and not runtime.present and not runtime.network
    assert closed.unexpected_disconnect and not closed.accepted
    assert closed.acquisition_state == "partial"
    (attached,) = clients(state)
    assert attached.exit_status == runtime.code and ["terminate"] not in runtime.calls
    assert continuity(config)["client_exited_during_lease"] is True


def test_interrupted_start_closes_created_containers(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch, "owned-wsl")
    runtime.interrupt = True
    with client(bundle) as connection, pytest.raises(KeyboardInterrupt):
        d.prepare(config, bundle, state, client=connection)
    assert state.startup_uncertain and not state.acquired and runtime.present
    closed = d.close(state, 5)
    assert ["rm", runtime.id] in runtime.calls and not runtime.present and not runtime.network
    # Interrupted before the service was observed running: unconfirmed, never accepted.
    assert closed.status == "failed" and d.project_name(config.run_id) in closed.survivors
    assert not closed.accepted
    (attached,) = clients(state)
    assert attached.status == "graceful" and attached.exit_status == 0


@pytest.mark.parametrize("fault", ["timeout", "nonzero", "signal"])
def test_attached_client_exit_failure_is_not_accepted(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch, "owned-wsl")
    with client(bundle) as connection:
        assert isinstance(d.prepare(config, bundle, state, client=connection), Succeeded)
    runtime.hang = fault == "timeout"
    runtime.code = {"timeout": 0, "nonzero": 3, "signal": -15}[fault]
    closed = d.close(state, 5)
    assert closed.status == "graceful" and not runtime.present and not runtime.network
    (attached,) = clients(state)
    assert not attached.accepted
    if fault == "timeout":
        assert attached.status == "timed-out" and attached.requested_force
        assert ["terminate"] in runtime.calls
    else:
        assert attached.status == "failed" and attached.exit_status == runtime.code
        assert not attached.requested_force and ["terminate"] not in runtime.calls
        assert attached.observed_force == (fault == "signal")


def test_failed_continuity_read_still_closes_by_exact_identity(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch, "owned-wsl")
    with client(bundle) as connection:
        assert isinstance(d.prepare(config, bundle, state, client=connection), Succeeded)
    original = runtime.run
    failures: list[list[str]] = []

    def unreadable(mode: d.Mode, argv: list[str], deadline: float) -> str:
        # Only the first read, which is the continuity read before anything is stopped, fails.
        if argv == ["ps", "-aq", "--no-trunc"] and not failures:
            failures.append(argv)
            raise subprocess.CalledProcessError(1, argv)
        return original(mode, argv, deadline)

    monkeypatch.setattr(d, "run", unreadable)
    closed = d.close(state, 5)
    assert failures
    assert ["rm", runtime.id] in runtime.calls and not runtime.present and not runtime.network
    assert closed.container_ids == (runtime.id,) and not closed.survivors
    assert closed.unexpected_disconnect and not closed.accepted
    (attached,) = clients(state)
    assert attached.accepted and attached.exit_status == 0
    assert ["terminate"] not in runtime.calls
    record = continuity(config)
    assert record["started_at_closure"] is None and record["unexpected_disconnect"] is True


@pytest.mark.parametrize("change", ["restarted", "missing", "client-exited"])
def test_continuity_change_is_unexpected_disconnect(
    tmp_path: Path, bundle: BundleIdentity, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    config, state, runtime = setup(tmp_path, bundle, monkeypatch, "owned-wsl")
    with client(bundle) as connection:
        assert isinstance(d.prepare(config, bundle, state, client=connection), Succeeded)
    if change == "restarted":
        runtime.started = "2026-12-07T14:55:02.000000001Z"
    runtime.present = change != "missing"
    runtime.early = change == "client-exited"
    closed = d.close(state, 5)
    assert closed.unexpected_disconnect and not closed.accepted
    record = continuity(config)
    assert record["unexpected_disconnect"] is True
    assert record["started_at_acquisition"] == "2026-12-07T14:52:51.549806638Z"
    if change == "restarted":
        assert record["started_at_closure"] == runtime.started
    if change == "missing":
        assert record["started_at_closure"] is None
    assert record["client_exited_during_lease"] is (change != "restarted")
    if change != "missing":
        # Only continuity differs: the final container state alone would be clean.
        assert closed.status == "graceful" and not closed.survivors
