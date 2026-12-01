import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
RESULTS = ROOT / "results"
UNIVERSE = ROOT / "data" / "universe"


def _need(p: Path):
    if not p.exists():
        pytest.skip(f"{p.relative_to(ROOT)} not built; run make build / make analyze")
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
