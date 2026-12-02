import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
RESULTS = ROOT / "results"
UNIVERSE = ROOT / "data" / "universe"


NOT_IN_REPO = {
    "data/derived": "built by `make build` from the raw API cache in data/raw/, which is local only and not in the repo "
                    "(Polymarket's terms); this test needs the raw data",
}


def _need(p: Path):
    if not p.exists():
        rel = p.relative_to(ROOT).as_posix()
        why = next((v for k, v in NOT_IN_REPO.items() if rel.startswith(k)), "run make analyze")
        pytest.skip(f"skipped: {rel} is missing; {why}")
    return p


@pytest.fixture(scope="session")
def contracts():
    return json.loads(_need(DERIVED / "contracts.json").read_text())


@pytest.fixture(scope="session")
def races():
    return json.loads(_need(DERIVED / "races.json").read_text())


@pytest.fixture(scope="session")
def summary():
    return json.loads(_need(RESULTS / "summary.json").read_text())
