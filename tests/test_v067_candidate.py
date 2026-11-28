"""Versioned Core #244 candidate identity and immutable consumer fixture."""

from __future__ import annotations

from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import Version

from scripts.released_consumer_compatibility import load_compatibility_fixture

ROOT = Path(__file__).resolve().parents[1]


def test_v067_candidate_fixture_is_exact_and_admitted() -> None:
    fixture = load_compatibility_fixture(
        ROOT / "tests/fixtures/released_consumers/v4/manifest.json"
    )
    assert fixture.candidate_core_version == "0.6.7"
    assert {item.component_id: item.version for item in fixture.consumers} == {
        "scoreform": "0.13.0",
        "quillan": "0.10.6",
        "concord": "0.3.4",
        "meridian": "0.4.3",
        "vitrine": "0.4.0",
        "paper_data_suite": "0.1.0",
    }
    for item in fixture.consumers:
        assert Version("0.6.7") in Requirement(item.core_requirement).specifier
        assert item.release.sha256_source == "github-release-asset-digest"


def test_v067_candidate_release_tooling_and_pending_status() -> None:
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    release = (ROOT / "docs/releases/v0.6.7.md").read_text(encoding="utf-8")
    for script in (
        "verify_v067_release_artifacts.py",
        "verify_v067_installed_acceptance.py",
    ):
        assert script in workflow
        assert (ROOT / "scripts" / script).is_file()
    assert (ROOT / "scripts/write_v067_release_checksums.py").is_file()
    assert "tests/fixtures/released_consumers/v4/manifest.json" in workflow
    assert "Candidate; merge, tag, GitHub Release" in release
    assert "Do not install this unpublished" in release
