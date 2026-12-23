"""Offline #258 contract controls. No package installation, network or child process."""
import hashlib
import json
import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from scripts import qualify_released_consumers as runner
from scripts.released_consumer_compatibility import (
    CandidateWheelIdentity,
    CandidateWheelError,
    CompatibilityFixtureError,
    ConsumerFixture,
    inspect_candidate_wheel,
    inspect_consumer_wheel,
    load_compatibility_fixture,
)
from scripts.released_consumer_installed_probe import _verify_payload, _writer_surface
from tests.test_released_consumer_compatibility import V5, _write_candidate_wheel
from tests.test_released_consumer_qualification import _write_consumer_wheel

_CORE = "pds_core-0.6.8-py3-none-any.whl"
_DIGEST = "1" * 64


@pytest.mark.parametrize("field", ["sha256", "console_script", "repository"])
def test_fixture_pin(tmp_path: Path, field: str) -> None:
    data = json.loads(V5.read_text(encoding="utf-8"))
    row = data["consumers"][0]
    if field == "sha256":
        row["release"]["sha256"] = "0" * 64
    elif field == "repository":
        row["repository"] = "Paper-Data-Suite/pds-other"
        row["release"]["download_url"] = row["release"]["download_url"].replace(
            "/pds-concord/", "/pds-other/",
        )
    else:
        row[field] = "different"
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(CompatibilityFixtureError, match="reviewed v5"):
        load_compatibility_fixture(path)


def test_old_surface_cannot_claim_new_version(tmp_path: Path) -> None:
    wheel = _write_candidate_wheel(tmp_path, version="0.6.8")
    with pytest.raises(CandidateWheelError, match="enrollment"):
        inspect_candidate_wheel(wheel, expected_version="0.6.8")


@pytest.mark.parametrize("case", ["target", "duplicate", "owner", "header", "alias"])
def test_wheel_identity(tmp_path: Path, case: str) -> None:
    consumer = load_compatibility_fixture(V5).by_component_id()["portia"]
    wheel = _write_consumer_wheel(
        tmp_path, consumer, operations_target=consumer.providers.module_operations,
    )
    assert inspect_consumer_wheel(wheel, consumer, exact_console=True).console_script_target == "portia.cli:main"
    with zipfile.ZipFile(wheel) as source:
        members = {name: source.read(name) for name in source.namelist()}
    metadata, entries = members.keys()
    if case == "target":
        members[entries] = members[entries].replace(b"portia.cli:main", b"other.cli:main")
    elif case == "duplicate":
        members[entries] = members[entries].replace(
            b"[console_scripts]", b"[console_scripts]\nportia = other.cli:main",
        )
    elif case == "owner":
        members["other.dist-info/entry_points.txt"] = members.pop(entries)
    elif case == "header":
        members[metadata] = b"Version: 0.2.0\n" + members[metadata]
    else:
        members[metadata.lower()] = members[metadata]
    with zipfile.ZipFile(wheel, "w") as output:
        for name, content in members.items():
            output.writestr(name, content)
    with pytest.raises(CandidateWheelError):
        inspect_consumer_wheel(wheel, consumer, exact_console=True)


@pytest.mark.parametrize("case", ["wheel", "installed", "extra", "missing"])
def test_payload_binding(tmp_path: Path, case: str) -> None:
    site = (tmp_path / "site").resolve()
    package = site / "example"
    package.mkdir(parents=True)
    init = package / "__init__.py"
    init.write_bytes(b"# fictional\n")
    wheel = tmp_path / "example.whl"
    with zipfile.ZipFile(wheel, "w") as output:
        output.writestr("example/__init__.py", init.read_bytes())
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    assert _verify_payload(wheel, digest, "example", site) == init
    if case == "wheel":
        wheel.write_bytes(b"changed")
    elif case == "installed":
        init.write_bytes(b"# substituted\n")
    elif case == "missing":
        init.unlink()
    else:
        (package / "unexpected.py").write_bytes(b"# extra\n")
    with pytest.raises((RuntimeError, FileNotFoundError)):
        _verify_payload(wheel, digest, "example", site)


@pytest.mark.parametrize("case", [
    "control", "empty", "partial", "duplicate", "provider", "digest", "stages", "failure", "old",
])
def test_receipt_requires_every_contract(case: str) -> None:
    fixture = load_compatibility_fixture(V5)
    rows: list[dict[str, object]] = []
    for consumer in fixture.consumers:
        digest = consumer.release.sha256
        assert digest is not None
        probe = runner._expected_probe(consumer, "0.6.8", _DIGEST, digest)
        rows.append(runner._qualification_result(
            consumer, status="pass", artifact_sha256=digest,
            completed_probes=list(consumer.qualification_probes), installed_probe=probe,
            failure_stage=None, failure_message=None,
        ))
    if case == "empty":
        rows.clear()
    elif case == "partial":
        rows.pop()
    elif case == "duplicate":
        rows[-1] = rows[0]
    elif case == "provider":
        cast(dict[str, object], rows[0]["installed_probe"])["providers"] = {}
    elif case == "digest":
        cast(dict[str, object], rows[0]["installed_probe"])["core_sha256"] = "2" * 64
    elif case == "stages":
        rows[0]["completed_probes"] = ["pip_check"]
    elif case == "failure":
        rows[0]["failure"] = {"stage": "cli_version"}
    elif case == "old":
        cast(dict[str, object], rows[0]["installed_probe"])["reviewed_roster"] = "absent"
    result = json.loads(runner.qualification_evidence(
        candidate_filename=_CORE, candidate_sha256=_DIGEST, candidate_version="0.6.8",
        consumers=rows, fixture=fixture,
    ))
    assert result["overall_status"] == ("pass" if case == "control" else "fail")
    assert result["consumers"] == rows


@pytest.mark.parametrize("case", ["empty", "other", "suffix", "help", "valid", "wrong-app"])
def test_cli_receipt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    consumer = load_compatibility_fixture(V5).by_component_id()["portia"]
    executable = runner._venv_console_script(tmp_path, "portia")
    executable.parent.mkdir()
    executable.touch()
    replies = {"empty": "", "other": "Portia 0.3.0", "suffix": "Portia 0.2.0rc1",
               "help": "", "valid": "Portia 0.2.0\n", "wrong-app": "pds 0.2.0"}

    def command(*args: object, **kwargs: object) -> runner.CommandResult:
        return runner.CommandResult(replies[case], "")

    monkeypatch.setattr(runner, "_run_command", command)

    def check() -> None:
        runner._run_cli_probe(
            tmp_path, consumer, cwd=tmp_path, env={},
            argument="--help" if case == "help" else "--version",
        )

    if case == "valid":
        check()
    else:
        with pytest.raises(runner.QualificationError):
            check()


@pytest.mark.parametrize("case", ["missing", "wrong", "existing"])
def test_admission_before_install(tmp_path: Path, case: str) -> None:
    wheel = tmp_path / _CORE
    wheel.write_bytes(b"synthetic")
    evidence = tmp_path / "receipt.json"
    if case == "existing":
        evidence.write_bytes(b"retained")
    with pytest.raises(runner.QualificationError, match={
        "missing": "approved Core", "wrong": "digest differs", "existing": "existing",
    }[case]):
        runner._run_qualification(
            core_wheel=wheel, fixture_path=V5, evidence_path=evidence, repository_root=tmp_path,
            work_root=tmp_path, approved_sha256=None if case == "missing" else _DIGEST,
            wheelhouse=tmp_path,
        )
    if case == "existing":
        assert evidence.read_bytes() == b"retained"
    else:
        assert not evidence.exists()


@pytest.mark.parametrize("case", ["control", "default", "old", "boolean"])
def test_writer_surface(case: str) -> None:
    def plan(a: object, b: object, c: object, d: object) -> None:
        pass

    def commit(review: object, a: object, b: object, c: object, d: object, *, confirmed: bool) -> None:
        pass

    def implicit(*args: object, confirmed: bool = True) -> None:
        pass

    review = SimpleNamespace(would_write=property(), row_order_changed=property(),
                             columns_changed=property())
    if case == "old":
        del review.columns_changed
    module = SimpleNamespace(
        REVIEWED_ROSTER_VERSION=True if case == "boolean" else 1, RosterReview=review,
        plan_reviewed_roster=plan, commit_reviewed_roster=implicit if case == "default" else commit,
    )
    if case == "control":
        assert _writer_surface(module) == "v1_order_review"
    else:
        with pytest.raises(RuntimeError):
            _writer_surface(module)


def test_reject_empty_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    consumer = load_compatibility_fixture(V5).by_component_id()["portia"]

    def command(command: list[str], **kwargs: object) -> runner.CommandResult:
        assert command[1:3] == ["-I", "-B"]
        return runner.CommandResult("{}", "")

    monkeypatch.setattr(runner, "_run_command", command)
    with pytest.raises(runner.QualificationError, match="probe identity"):
        runner._run_installed_probe(
            tmp_path / "fictional", consumer, cwd=tmp_path, env={}, repository_root=tmp_path,
            candidate_core_version="0.6.8", candidate_wheel=tmp_path / _CORE,
            candidate_sha256=_DIGEST,
            artifact=runner.AuthenticatedConsumerArtifact(tmp_path / "test.whl", "2" * 64, "2" * 64),
        )


def test_offline_arguments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[str] = []

    def command(command: list[str], **kwargs: object) -> runner.CommandResult:
        captured.extend(command)
        return runner.CommandResult("", "")

    monkeypatch.setattr(runner, "_run_command", command)
    runner._install_candidate_and_consumer(
        tmp_path / "fictional", candidate_wheel=tmp_path / _CORE,
        consumer_wheel=tmp_path / "test.whl", cwd=tmp_path, env={}, wheelhouse=tmp_path,
    )
    assert {"-I", "--no-index", "--no-cache-dir", "--only-binary=:all:"} <= set(captured)
    assert captured[captured.index("--find-links") + 1] == str(tmp_path)


@pytest.mark.parametrize("case", ["complete", "partial", "malformed", "preflight"])
def test_offline_orchestration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    """Exercise parent control flow with no executable, downloader or installer."""
    fixture = load_compatibility_fixture(V5)
    core = tmp_path / _CORE
    core.touch()
    evidence = tmp_path / "evidence.json"
    digests = {core: _DIGEST}
    seen: list[str] = []
    for row in fixture.consumers:
        assert row.release.sha256
        wheel = tmp_path / row.release.wheel
        wheel.touch()
        digests[wheel] = row.release.sha256

    def inspect_core(path: Path, *, expected_version: str) -> CandidateWheelIdentity:
        return CandidateWheelIdentity(
            path, path.name, "pds-core", expected_version, ">=3.11", _DIGEST, (), (),
        )

    def inspect_row(path: Path, row: ConsumerFixture, *, exact_console: bool) -> SimpleNamespace:
        assert exact_console and path.name == row.release.wheel
        return SimpleNamespace(sha256=digests[path])

    def simulate(row: ConsumerFixture, **kwargs: object) -> dict[str, object]:
        assert kwargs["candidate_sha256"] == _DIGEST and kwargs["wheelhouse"] == tmp_path
        seen.append(row.component_id)
        digest = row.release.sha256
        assert digest is not None
        if case == "partial" and len(seen) == 2:
            return {"status": "fail", "component_id": row.component_id}
        if case == "malformed":
            return {"status": "pass"}
        return runner._qualification_result(
            row, status="pass", artifact_sha256=digest, completed_probes=list(row.qualification_probes),
            installed_probe=runner._expected_probe(row, "0.6.8", _DIGEST, digest),
            failure_stage=None, failure_message=None,
        )

    monkeypatch.setattr(runner, "inspect_candidate_wheel", inspect_core)
    monkeypatch.setattr(runner, "inspect_consumer_wheel", inspect_row)
    monkeypatch.setattr(runner, "sha256_file", digests.__getitem__)
    monkeypatch.setattr(runner, "qualify_consumer", simulate)

    def run() -> int:
        return runner._run_qualification(
            core_wheel=core, fixture_path=V5, evidence_path=evidence, repository_root=tmp_path,
            work_root=tmp_path, approved_sha256=_DIGEST, wheelhouse=tmp_path,
        )

    if case == "preflight":
        digests[tmp_path / fixture.consumers[-1].release.wheel] = "0" * 64
        with pytest.raises(runner.QualificationError, match="Unverified staged"):
            run()
        assert not seen and not evidence.exists()
        return
    assert run() == (0 if case == "complete" else 1)
    result = json.loads(evidence.read_bytes())
    assert result["overall_status"] == ("pass" if case == "complete" else "fail")
    assert len(result["consumers"]) == len(seen) == {"partial": 2, "malformed": 1, "complete": 7}[case]


@pytest.mark.parametrize("location", ["core", "transitive", "clean", "invalid"])
def test_offline_requires_local_dependencies(tmp_path: Path, location: str) -> None:
    house = tmp_path / "wheels"
    house.mkdir()
    core = tmp_path / _CORE
    for name, path in (("core", core), ("transitive", house / "other.whl")):
        requires = "example>=1"
        if name == location:
            requires = "example @ https://example.invalid/example.whl"
        elif location == "invalid":
            requires = "invalid @"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("example.dist-info/METADATA", f"Requires-Dist: {requires}\n")
    if location == "clean":
        runner._check_offline_inputs(core, house)
    else:
        with pytest.raises(runner.QualificationError):
            runner._check_offline_inputs(core, house)
