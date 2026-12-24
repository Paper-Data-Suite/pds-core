"""Exercise the real launcher layout with a recording child-process boundary."""
import importlib.util
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import pytest

from scripts import surface_v068 as launcher
from scripts.released_consumer_installed_probe import _outside_checkout


def test_forbidden_origin(tmp_path: Path) -> None:
    payload = tmp_path / "payload"
    payload.mkdir()
    shadow = payload / "shadow.py"
    shadow.write_text("value = 1", encoding="utf8")
    spec = importlib.util.spec_from_file_location("shadow", shadow)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with pytest.raises(RuntimeError, match="source checkout"):
        _outside_checkout(module.__file__, payload, "shadow")
    _outside_checkout(str(tmp_path / "control/envs/concord/Lib/site-packages/core.py"),
                      payload, "installed")


@pytest.mark.parametrize("missing", [
    None, "scripts/native_v068.py", "scripts/callers_v068.py",
    "tests/test_v068_installed_boundaries.py", "tests/test_issue261_independent.py",
])
def test_sibling_layout(tmp_path: Path, missing: str | None, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = tmp_path / "payload"
    results = tmp_path / "results"
    results.mkdir()
    inventory = {}
    for name in launcher.REQUIRED:
        if name == missing:
            continue
        member = payload / name
        member.parent.mkdir(exist_ok=True, parents=True)
        member.write_bytes(b"test")
        inventory[name] = launcher.digest(member)
    monkeypatch.setattr(launcher, "CONTROL", inventory[launcher.WHEEL])
    release = payload / "release.json"
    release.write_text(json.dumps({"sha256": launcher.CONTROL, "platform": launcher.TARGET}))
    inventory["release.json"] = launcher.digest(release)
    (payload / "inventory.json").write_text(json.dumps(inventory))
    (payload / "__main__.py").touch()
    (results / "installed.xml").write_text("<suite>" + "<testcase/>"*160 + "</suite>")
    with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
        if missing:
            with pytest.raises(ValueError, match="Incomplete"):
                launcher.qualify(tmp_path, results, {})
            run.assert_not_called()
            return
        launcher.qualify(tmp_path, results, {})
        commands = [call.args[0] for call in run.call_args_list]
        assert all(call.kwargs["cwd"] == payload for call in run.call_args_list)
        assert [Path(cmd[-1]) for cmd in commands if "scripts/compare_v068_consumers.py" in cmd] == [
            tmp_path / "control", tmp_path / "candidate",
        ]
        assert all(not Path(cmd[0]).is_relative_to(payload) for cmd in commands)
        for cmd in commands[-2:]:
            assert Path(cmd[-1]) == tmp_path / "control/envs/concord/Scripts/python.exe"
