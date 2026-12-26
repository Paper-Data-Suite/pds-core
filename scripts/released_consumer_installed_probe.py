"""Standalone installed-wheel probe for one exact released Core consumer."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import importlib.util
import inspect
import json
import re
import sys
import sysconfig
import zipfile
from pathlib import Path
from typing import Final, cast

_PROVIDER_KINDS: Final[tuple[tuple[str, str], ...]] = (
    ("routing_module", "routing_target"),
    ("publication_producer", "publication_target"),
    ("module_operations", "module_operations_target"),
)


def _canonical_distribution_name(value: str) -> str:
    return re.sub(r"[-_.]+", "-", value).lower()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def _outside_checkout(module_file: str | None, forbidden_root: Path, label: str) -> None:
    _require(module_file is not None, f"{label} package has no __file__.")
    assert module_file is not None
    path = Path(module_file).resolve()
    _require(
        not path.is_relative_to(forbidden_root),
        f"{label} resolved from the Core source checkout.",
    )


def _provider_probe(
    *,
    component_id: str,
    distribution: str,
    kind: str,
    expected_target: str | None,
) -> str:
    from pds_core.provider_diagnostics import (
        ProviderKind,
        diagnose_core_providers,
        inspect_core_provider_entry_points,
    )

    provider_kind = cast(ProviderKind, kind)
    metadata_rows = inspect_core_provider_entry_points(provider_kind=provider_kind)
    diagnostic_rows = diagnose_core_providers(provider_kind=provider_kind)
    if expected_target is None:
        _require(
            metadata_rows == (),
            f"unexpected installed {kind} provider metadata.",
        )
        _require(
            diagnostic_rows == (),
            f"unexpected installed {kind} provider diagnostics.",
        )
        return "absent"

    _require(len(metadata_rows) == 1, f"expected exactly one {kind} provider.")
    metadata = metadata_rows[0]
    _require(
        metadata.entry_point_name == component_id,
        f"{kind} entry-point identity mismatch.",
    )
    _require(
        metadata.entry_point_target == expected_target,
        f"{kind} entry-point target mismatch.",
    )
    _require(
        metadata.distribution_name is not None
        and _canonical_distribution_name(metadata.distribution_name)
        == _canonical_distribution_name(distribution),
        f"{kind} provider distribution mismatch.",
    )
    _require(len(diagnostic_rows) == 1, f"expected one {kind} diagnostic result.")
    diagnostic = diagnostic_rows[0]
    _require(diagnostic.code == "provider.valid", f"{kind} provider is not valid.")
    _require(diagnostic.stage == "valid", f"{kind} provider did not reach valid stage.")
    _require(
        diagnostic.validated_profile is not None,
        f"{kind} provider has no validated profile.",
    )
    return "valid"


def _verify_payload(wheel: Path, digest: str, package: str, site: Path) -> Path:
    """Compare actual installed bytes with the authenticated pure Python wheel."""
    with wheel.open("rb") as stream:
        _require(hashlib.file_digest(stream, "sha256").hexdigest() == digest,
                 "Wheel identity changed.")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            expected: set[str] = set()
            for item in archive.infolist():
                name = item.filename
                if item.is_dir():
                    continue
                if name.startswith(package + "/"):
                    expected.add(name)
                elif not name.endswith((".dist-info/METADATA", ".dist-info/entry_points.txt")):
                    continue
                path = site / name
                _require(path.resolve(strict=True).is_relative_to(site), "Installed file escaped site.")
                _require(path.read_bytes() == archive.read(item), "Installed payload differs from wheel.")
    actual = {
        path.relative_to(site).as_posix() for path in (site / package).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }
    _require(package + "/__init__.py" in expected and actual == expected,
             "Installed package inventory differs from wheel.")
    return site / package / "__init__.py"


def _writer_surface(module: object) -> str:
    """Report the opt-in writer separately from legacy enrollment support."""
    version = getattr(module, "REVIEWED_ROSTER_VERSION", None)
    _require(type(version) is int and version == 1, "Unsupported reviewed roster version.")
    review = getattr(module, "RosterReview", None)
    _require(all(isinstance(getattr(review, key, None), property) for key in (
        "would_write", "row_order_changed", "columns_changed",
    )), "Missing reviewed order indicators.")
    plan = inspect.signature(getattr(module, "plan_reviewed_roster"))
    commit = inspect.signature(getattr(module, "commit_reviewed_roster"))
    plan.bind(None, None, None, None)
    commit.bind(None, None, None, None, None, confirmed=True)
    confirmation = commit.parameters["confirmed"]
    _require(confirmation.kind == inspect.Parameter.KEYWORD_ONLY
             and confirmation.default is inspect.Parameter.empty,
             "Writer requires explicit keyword-only confirmation.")
    return "v1_order_review"


def run_probe(args: argparse.Namespace) -> dict[str, object]:
    """Run installed public-contract checks and return path-free evidence."""
    identities: dict[str, str] = {}
    control = (args.core_version == "0.6.7" and args.core_sha256 ==
               "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd")
    if args.core_version in {"0.6.8", "0.6.9"} or control:
        _require(sys.prefix != sys.base_prefix and bool(sys.flags.isolated),
                 "Expected isolated installed interpreter.")
        site = Path(sysconfig.get_path("purelib")).resolve(strict=True)
        _require(site.is_relative_to(Path(sys.prefix).resolve()), "Unexpected installation site.")
        core_init = _verify_payload(args.core_wheel, args.core_sha256, "pds_core", site)
        consumer_init = _verify_payload(
            args.consumer_wheel, args.consumer_sha256, args.import_name, site,
        )
        for name, expected in (("pds_core", core_init), (args.import_name, consumer_init)):
            spec = importlib.util.find_spec(name)
            _require(spec is not None and spec.origin is not None
                     and Path(spec.origin).resolve() == expected, "Unexpected package origin.")
        identities = {"core_sha256": args.core_sha256, "consumer_sha256": args.consumer_sha256}
    import pds_core

    forbidden_root = args.forbidden_root.resolve()
    _require(
        importlib.metadata.version("pds-core") == args.core_version,
        "installed Core distribution version mismatch.",
    )
    _require(
        pds_core.__version__ == args.core_version,
        "installed pds_core.__version__ mismatch.",
    )
    _outside_checkout(pds_core.__file__, forbidden_root, "pds_core")
    if control:
        for module in ("enrollment_history", "reviewed_roster"):
            _require(importlib.util.find_spec("pds_core." + module) is None, "Unexpected control API.")
        identities.update(enrollment="absent", reviewed_roster="absent")
    elif identities:
        from pds_core import enrollment_history
        for operation in ("query_enrollment_membership", "plan_enrollment_import",
                          "commit_enrollment_import", "plan_enrollment_edit",
                          "commit_enrollment_edit", "plan_enrollment_recovery",
                          "cleanup_enrollment_recovery", "commit_enrollment_baseline",
                          "plan_enrollment_baseline", "commit_enrollment_rebaseline"):
            _require(callable(getattr(enrollment_history, operation, None)),
                     "Missing enrollment service.")
        identities["enrollment"] = "available"
        identities["reviewed_roster"] = "absent"
        if importlib.util.find_spec("pds_core.reviewed_roster") is not None:
            identities["reviewed_roster"] = _writer_surface(
                importlib.import_module("pds_core.reviewed_roster")
            )

    consumer_module = importlib.import_module(args.import_name)
    _require(
        importlib.metadata.version(args.distribution) == args.version,
        "installed consumer distribution version mismatch.",
    )
    _outside_checkout(
        getattr(consumer_module, "__file__", None),
        forbidden_root,
        args.component_id,
    )

    provider_results: dict[str, str] = {}
    for kind, attribute in _PROVIDER_KINDS:
        provider_results[kind] = _provider_probe(
            component_id=args.component_id,
            distribution=args.distribution,
            kind=kind,
            expected_target=getattr(args, attribute),
        )

    return {
        **identities,
        "component_id": args.component_id,
        "consumer_version": args.version,
        "core_version": args.core_version,
        "consumer_import": "pass",
        "core_import": "pass",
        "providers": provider_results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--core-version", required=True)
    parser.add_argument("--core-wheel", type=Path)
    parser.add_argument("--consumer-wheel", type=Path)
    parser.add_argument("--core-sha256")
    parser.add_argument("--consumer-sha256")
    parser.add_argument("--component-id", required=True)
    parser.add_argument("--distribution", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--import-name", required=True)
    parser.add_argument("--forbidden-root", type=Path, required=True)
    parser.add_argument("--routing-target")
    parser.add_argument("--publication-target")
    parser.add_argument("--module-operations-target")
    args = parser.parse_args()
    try:
        result = run_probe(args)
    except Exception as error:
        parser.exit(1, f"installed released-consumer probe failed: {error}\n")
    print(
        json.dumps(
            result,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
