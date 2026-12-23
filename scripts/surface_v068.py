"""Self-contained native ARM64 qualification zipapp entry point."""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig
import tempfile
import traceback
import zipfile

SOURCE = "bfb0bd1309ff4eb07c42acbf075ce33e4b3e43a1"
CANDIDATE = "0fdf31acfac9e7942d4f87e0dc39bb0a7573e568169b7fff9bea0ff8731e86c3"
CONTROL = "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd"
SUBSET = "tests/test_issue261_history_absence.py tests/test_issue261_reviewed.py tests/test_issue261_adapters.py tests/test_issue257_evidence.py tests/test_issue257_compatibility.py tests/test_issue256_integrity_d1.py tests/test_v068_installed_boundaries.py".split()


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def native() -> None:
    if (sys.platform != "win32" or sys.version_info[:2] != (3, 14)
            or sys.implementation.name != "cpython" or sysconfig.get_platform() != "win-arm64"
            or not sys.flags.isolated or not __debug__ or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise RuntimeError("Use native Windows ARM64 CPython 3.14 with -I and the standard GIL")
    process, machine = ctypes.c_ushort(), ctypes.c_ushort()
    if not ctypes.windll.kernel32.IsWow64Process2(
        ctypes.c_void_p(-1), ctypes.byref(process), ctypes.byref(machine)
    ) or process.value != 0 or machine.value != 0xAA64:
        raise RuntimeError("Emulated or unverifiable interpreter")


def qualify(folder: Path, results: Path, report: dict[str, object]) -> None:
    house = folder / "wheels"
    wheel = folder / "pds_core-0.6.8-py3-none-any.whl"
    control = house / "pds_core-0.6.7-py3-none-any.whl"
    inventory = json.loads((folder / "inventory.json").read_text(encoding="utf8"))
    for relative, expected in inventory.items():
        if digest(folder / relative) != expected:
            raise ValueError(f"Bundle member changed: {relative}")
    if digest(wheel) != CANDIDATE or digest(control) != CONTROL:
        raise ValueError("Wrong Core artifact")
    report["verified"] = inventory
    profile = folder / "synthetic"
    profile.mkdir()
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith(("PYTHON", "PIP_", "GH_", "GITHUB_"))}
    for name in ("TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "XDG_CACHE_HOME"):
        env[name] = str(profile)
    env["PIP_CONFIG_FILE"] = os.devnull
    steps: list[str] = []
    report["passed"] = steps

    def run(label: str, python: Path, *args: str) -> None:
        print(label, flush=True)
        with (results / (label + ".log")).open("xb") as output:
            outcome = subprocess.run([str(python), "-I", "-B", *args], cwd=folder, env=env,
                                     stdout=output, stderr=subprocess.STDOUT, timeout=2700)
        if outcome.returncode:
            raise RuntimeError(f"{label} exited {outcome.returncode}. See {label}.log")
        steps.append(label)

    run("create", Path(sys.executable), "-m", "venv", "product")
    python = folder / "product/Scripts/python.exe"
    install = ("-m", "pip", "install", "--no-cache-dir", "--no-index",
               "--only-binary=:all:", "--find-links", str(house))
    run("wheel", python, *install, str(wheel))
    run("integrity", python, "-m", "pip", "check")
    run("standalone", python, "scripts/verify_v068_installed_acceptance.py")
    run("test-dependencies", python, *install, "pytest", "packaging")
    run("installed", python, "-m", "pytest", "-p", "no:cacheprovider", "--tb=short",
        "-q", "-rs", "--basetemp", str(folder / "cases"), *SUBSET)
    if b" skipped" in (results / "installed.log").read_bytes():
        raise RuntimeError("Mandatory installed checks skipped")
    for label, package, expected in (("control", control, CONTROL), ("candidate", wheel, CANDIDATE)):
        work = folder / label
        try:
            run(label, python, "scripts/compare_v068_consumers.py",
                str(package), expected, str(house), str(work))
        finally:
            report[label] = [json.loads(p.read_text(encoding="utf8")) for p in sorted(work.glob("*.json"))]
        for component in ("scoreform", "quillan"):
            app = work / "envs" / component / "Scripts/python.exe"
            if component == "scoreform":
                run(label + "-suite", app, *install, "paper-data-suite==0.2.0")
                run(label + "-suite-integrity", app, "-m", "pip", "check")
            run(label + "-" + component, app, "scripts/callers_v068.py", component)
    run("mixed", python, "-c",
        "import runpy,sys;sys.path.append('.');runpy.run_module('tests.test_v068_installed_boundaries',run_name='__main__')",
        str(folder / "control/envs/concord/Scripts/python.exe"))
    run("filesystem", python, "scripts/native_v068.py",
        str(folder / "control/envs/concord/Scripts/python.exe"))
    for relative, expected in inventory.items():
        if digest(folder / relative) != expected:
            raise ValueError(f"Changed during qualification: {relative}")


def main() -> int:
    results = Path(tempfile.mkdtemp(prefix="Core068-results-"))
    bundle = Path(sys.argv[0]).resolve()
    report: dict[str, object] = dict(source=SOURCE, sha256=CANDIDATE, status="FAIL",
                                    interpreter=sys.version, machine=platform.machine(),
                                    executable_sha256=digest(Path(sys.executable)), bundle=digest(bundle))
    try:
        native()
        with tempfile.TemporaryDirectory(prefix="c68-") as work:
            with zipfile.ZipFile(bundle) as archive:
                archive.extractall(work)
            qualify(Path(work), results, report)
        report["status"] = "PASS"
    except Exception:
        report["error"] = traceback.format_exc()
    finally:
        (results / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        summary = (f"Core 0.6.8 ARM64 {report['status']}\n{SOURCE}\n{CANDIDATE}\n"
                   f"Completed {report.get('passed', [])}\n{report.get('error', '')}")
        (results / "summary.txt").write_text(summary, encoding="utf8")
        print(summary, results, sep="\n")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
