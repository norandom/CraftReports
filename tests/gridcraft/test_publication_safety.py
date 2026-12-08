"""Publication races and uncertain filesystem effects remain truthful."""

import hashlib
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from craftreport_gridcraft import artifacts
from craftreport_gridcraft.values import AppIssue, StagedArtifact


def staged(tmp_path: Path) -> StagedArtifact:
    path = tmp_path / "stage.xlsx"
    path.write_bytes(b"verified bytes")
    return cast(
        StagedArtifact,
        SimpleNamespace(
            staging_path=str(path), bytes_digest=hashlib.sha256(path.read_bytes()).hexdigest()
        ),
    )


def test_create_race_preserves_other_writer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    candidate = staged(tmp_path)
    destination = tmp_path / "output.xlsx"
    original = artifacts._check_dest  # pyright: ignore[reportPrivateUsage]

    def raced(dest: Path, overwrite: bool, expected: str | None) -> AppIssue | None:
        result = original(dest, overwrite, expected)
        dest.write_bytes(b"other writer")
        return result

    monkeypatch.setattr(artifacts, "_check_dest", raced)
    result = artifacts.publish_artifact(candidate, destination)
    assert isinstance(result, AppIssue) and result.effect == "none"
    assert destination.read_bytes() == b"other writer"


@pytest.mark.parametrize("existing", [None, b"changed"])
def test_expected_digest_requires_existing_matching_bytes(
    tmp_path: Path, existing: bytes | None
) -> None:
    candidate = staged(tmp_path)
    destination = tmp_path / "output.xlsx"
    if existing is not None:
        destination.write_bytes(existing)
    result = artifacts.publish_artifact(
        candidate, destination, overwrite=True, expected_digest="old"
    )
    assert isinstance(result, AppIssue) and result.code == "conflict"
    assert destination.exists() == (existing is not None)


@pytest.mark.parametrize("overwrite", [False, True])
def test_fsync_failure_reports_effect_and_cleans_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, overwrite: bool
) -> None:
    candidate = staged(tmp_path)
    destination = tmp_path / "output.xlsx"
    if overwrite:
        destination.write_bytes(b"original")

    def fail(fd: int) -> None:
        raise OSError("fsync failed")

    monkeypatch.setattr(artifacts.os, "fsync", fail)
    result = artifacts.publish_artifact(candidate, destination, overwrite=overwrite)
    assert isinstance(result, AppIssue)
    assert result.effect == ("none" if overwrite else "unknown")
    assert not list(tmp_path.glob(".tmp-*"))
    if overwrite:
        assert destination.read_bytes() == b"original"


@pytest.mark.parametrize("fault", ["empty", "partial", "short", "flush"])
def test_partial_write_is_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    candidate = staged(tmp_path)
    destination = tmp_path / "output.xlsx"
    original = Path.open

    class BrokenWriter:
        def __init__(self, stream: Any) -> None:
            self.stream = stream

        def __enter__(self) -> "BrokenWriter":
            return self

        def __exit__(self, *args: Any) -> None:
            self.stream.close()

        def write(self, data: bytes) -> int:
            count = 0 if fault == "empty" else 3
            if fault == "flush":
                count = len(data)
            self.stream.write(data[:count])
            self.stream.flush()
            if fault in ("short", "flush"):
                return count
            raise OSError("partial write")

        def flush(self) -> None:
            raise OSError("flush failed")

    def faulty_open(path: Path, *args: Any, **kwargs: Any) -> Any:
        stream: Any = cast(Any, original)(path, *args, **kwargs)
        return BrokenWriter(stream) if path == destination and args == ("xb",) else stream

    monkeypatch.setattr(Path, "open", faulty_open)
    result = artifacts.publish_artifact(candidate, destination)
    assert isinstance(result, AppIssue) and result.effect == "unknown"
    expected = b"" if fault == "empty" else b"ver"
    assert destination.read_bytes() == (b"verified bytes" if fault == "flush" else expected)


@pytest.mark.parametrize("after_replace", [False, True])
def test_replace_failure_is_unknown_and_cleans_owned_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, after_replace: bool
) -> None:
    candidate = staged(tmp_path)
    destination = tmp_path / "output.xlsx"
    destination.write_bytes(b"original")
    original = artifacts.os.replace

    def fail(source: Path, dest: Path) -> None:
        if after_replace:
            original(source, dest)
        raise OSError("replace acknowledgement lost")

    monkeypatch.setattr(artifacts.os, "replace", fail)
    result = artifacts.publish_artifact(candidate, destination, overwrite=True)
    assert isinstance(result, AppIssue) and result.effect == "unknown"
    assert destination.read_bytes() == (b"verified bytes" if after_replace else b"original")
    assert not list(tmp_path.glob(".tmp-*"))


@pytest.mark.parametrize("corrupt", [False, True])
def test_readback_failure_retains_possible_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, corrupt: bool
) -> None:
    candidate = staged(tmp_path)
    destination = tmp_path / "output.xlsx"
    original = Path.read_bytes

    def fail(path: Path) -> bytes:
        if path == destination:
            if corrupt:
                return b"corrupt"
            raise OSError("readback failed")
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", fail)
    result = artifacts.publish_artifact(candidate, destination)
    assert isinstance(result, AppIssue) and result.effect == "unknown"
    assert original(destination) == b"verified bytes"


@pytest.mark.parametrize("remove", [False, True])
def test_expected_destination_rechecked_after_temp_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, remove: bool
) -> None:
    candidate = staged(tmp_path)
    destination = tmp_path / "output.xlsx"
    destination.write_bytes(b"original")
    expected = hashlib.sha256(b"original").hexdigest()
    original = artifacts.os.fsync

    def raced(fd: int) -> None:
        original(fd)
        if remove:
            destination.unlink()
        else:
            destination.write_bytes(b"other writer")

    monkeypatch.setattr(artifacts.os, "fsync", raced)
    result = artifacts.publish_artifact(
        candidate, destination, overwrite=True, expected_digest=expected
    )
    assert isinstance(result, AppIssue) and result.effect == "none"
    assert result.code == "conflict"
    assert not list(tmp_path.glob(".tmp-*"))
    assert not destination.exists() if remove else destination.read_bytes() == b"other writer"


def test_temporary_collision_does_not_remove_unowned_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    candidate = staged(tmp_path)
    destination = tmp_path / "output.xlsx"
    occupied = tmp_path / ".tmp-fixed-output.xlsx"
    occupied.write_bytes(b"unowned")
    monkeypatch.setattr(artifacts, "uuid4", lambda: SimpleNamespace(hex="fixed"))
    result = artifacts.publish_artifact(candidate, destination, overwrite=True)
    assert isinstance(result, AppIssue) and result.effect == "none"
    assert occupied.read_bytes() == b"unowned"
    assert not destination.exists()
