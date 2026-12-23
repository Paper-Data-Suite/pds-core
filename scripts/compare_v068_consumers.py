"""Run the pinned v5 rows against the authenticated stable control or candidate."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import released_consumer_compatibility as matrix  # noqa: E402
from scripts import qualify_released_consumers as q  # noqa: E402


def run(wheel: Path, digest: str, house: Path, results: Path) -> None:
    fixture = matrix.load_compatibility_fixture(ROOT / "tests/fixtures/released_consumers/v5/manifest.json")
    version = "0.6.7" if digest == q.CONTROL_DIGEST else "0.6.8"
    if matrix.inspect_candidate_wheel(wheel, expected_version=version).sha256 != digest:
        raise ValueError("Unexpected Core wheel")
    q._check_offline_inputs(wheel, house)
    for row in fixture.consumers:
        staged = house / row.release.wheel
        if matrix.inspect_consumer_wheel(staged, row, exact_console=True).sha256 != row.release.sha256:
            raise ValueError(row.component_id)
    results.mkdir()
    passed = 0
    for row in fixture.consumers:
        result = q.qualify_consumer(row, candidate_wheel=wheel, candidate_core_version=version,
                                    candidate_sha256=digest, wheelhouse=house, work_root=results,
                                    repository_root=ROOT)
        with (results / (row.component_id + ".json")).open("x", encoding="utf8") as out:
            json.dump(result, out, indent=2)
        ok = (q._complete_v5_result(row, result, digest) if version == "0.6.8"
              else result.get("status") == "pass" and result.get("installed_probe") ==
              q._expected_probe(row, version, digest, row.release.sha256 or ""))
        print(version, row.component_id, ok, result.get("failure"), flush=True)
        passed += int(ok)
    if passed != 7:
        raise RuntimeError(f"{passed}/7 complete")


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
