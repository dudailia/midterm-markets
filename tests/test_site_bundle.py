"""Trace test, schema test and synthetic gate for the site bundle."""

import copy
import json

import jsonschema
import pytest

from conftest import RESULTS, ROOT
from mm import site_data

SITE = RESULTS / "site"


def _load(name):
    p = SITE / name
    if not p.exists():
        pytest.skip("site bundle not built; run make site-data")
    return json.loads(p.read_text())


@pytest.fixture(scope="module")
def bundle():
    return _load("midterm-markets.json")


@pytest.fixture(scope="module")
def series():
    return _load("midterm-markets-series.json")


@pytest.fixture(scope="module")
def trace():
    return _load("trace.json")


def _get(obj, path):
    for k in path:
        obj = obj[k]
    return obj


def _numeric_leaves(obj, path=()):
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return
    if isinstance(obj, (int, float)):
        yield list(path)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _numeric_leaves(v, path + (k,))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _numeric_leaves(v, path + (i,))


# ---- trace ----

def test_every_bundle_number_traces_to_summary(bundle, series, trace, summary):
    tmap = {json.dumps(b): s for b, s in trace}
    docs = [(bundle, []), (series, ["__series__"])]
    n = 0
    for doc, prefix in docs:
        for leaf in _numeric_leaves(doc):
            key = json.dumps(prefix + leaf)
            assert key in tmap, f"untraced number at {prefix + leaf}"
            assert _get(doc, leaf) == _get(summary, tmap[key]), f"{prefix + leaf} != summary {tmap[key]}"
            n += 1
    assert n == len(trace), "trace map lists paths that are not numbers in the bundle"


def test_bundle_commit_is_a_real_commit(bundle, series):
    import subprocess

    out = subprocess.run(["git", "cat-file", "-t", bundle["meta"]["research_commit"]], cwd=ROOT, capture_output=True, text=True)
    assert out.stdout.strip() == "commit"
    assert series["meta"]["research_commit"] == bundle["meta"]["research_commit"]


def test_headline_matches_bundle_rows(bundle):
    """The site recomputes these from rows; they must agree with the headline."""
    races = [r for r in bundle["races"] if r["favorite_won_t0"] is not None]
    assert bundle["headline"]["accuracy_all"]["n"] == len(races)
    con = [r for r in races if r["contested_t0"]]
    assert bundle["headline"]["accuracy_contested"]["n"] == len(con)
    assert bundle["headline"]["accuracy_contested"]["value"] == pytest.approx(sum(r["favorite_won_t0"] for r in con) / len(con))
    assert len(bundle["contracts"]) == bundle["meta"]["counts"]["contracts"]
    bins_n = sum(b["n"] for b in bundle["calibration"]["t0"]["all"])
    assert bins_n == len([c for c in bundle["contracts"] if c["p"]["t0"] is not None])


# ---- schema ----

def test_bundle_validates_against_schema(bundle):
    schema = json.loads((ROOT / "schema" / "midterm-markets.schema.json").read_text())
    jsonschema.validate(bundle, schema)


def test_series_validates_and_fits(series):
    schema = json.loads((ROOT / "schema" / "midterm-markets-series.schema.json").read_text())
    jsonschema.validate(series, schema)
    assert (SITE / "midterm-markets-series.json").stat().st_size < 4 * 1024 * 1024


def test_no_party_field_anywhere(bundle, series):
    def keys(o):
        if isinstance(o, dict):
            for k, v in o.items():
                yield k
                yield from keys(v)
        elif isinstance(o, list):
            for v in o:
                yield from keys(v)

    for doc in (bundle, series):
        assert not [k for k in keys(doc) if "party" in str(k).lower()]


def test_site_copy_is_identical(bundle):
    import os
    from pathlib import Path

    d = Path(os.environ.get("SITE_DATA_DIR", Path.home() / "iliaduda-site" / "public" / "data"))
    if not (d / "midterm-markets.json").exists():
        pytest.skip(f"skipped: site copy not checked; {d} is not present (the author's site repo; set SITE_DATA_DIR to check another copy)")
    assert json.loads((d / "midterm-markets.json").read_text()) == bundle


# ---- synthetic gate ----

def _ok_rows():
    return [{"contract_id": "polymarket:1", "source": "polymarket-api", "synthetic": False}]


def test_gate_passes_real_rows():
    site_data.check_inputs({"meta": {"synthetic": False}}, _ok_rows())


@pytest.mark.parametrize("mutate", [
    lambda s, r: r[0].update(synthetic=True),
    lambda s, r: r[0].pop("synthetic"),
    lambda s, r: r[0].update(source="tests/fixtures/midterm-markets/bundle.json"),
    lambda s, r: r[0].update(source=""),
    lambda s, r: s["meta"].update(synthetic=True),
])
def test_gate_refuses_synthetic_or_fixture_input(mutate):
    s, r = {"meta": {"synthetic": False}}, _ok_rows()
    mutate(s, r)
    with pytest.raises(site_data.SyntheticInputError):
        site_data.check_inputs(s, r)


def test_gate_runs_on_real_inputs(contracts, summary):
    site_data.check_inputs(summary, contracts)


def test_site_data_main_refuses_fixture_rows(tmp_path, monkeypatch, contracts, summary):
    """End to end: main() must not write anything when one input row is from a fixture."""
    bad = copy.deepcopy(contracts)
    bad[0]["source"] = "tests/fixtures/x.json"
    monkeypatch.setattr(site_data, "DERIVED", tmp_path)
    (tmp_path / "contracts.json").write_text(json.dumps(bad))
    monkeypatch.setenv("SITE_DATA_DIR", str(tmp_path / "out"))
    with pytest.raises(site_data.SyntheticInputError):
        site_data.main()
    assert not (tmp_path / "out").exists()


def test_race_fields_reproduce_safe_share_and_contested(bundle):
    races = [r for r in bundle["races"] if r["favorite_p_t0"] is not None]
    assert len(races) == bundle["headline"]["share_safe"]["n"]
    safe = sum(r["favorite_p_t0"] >= 0.90 for r in races)
    assert safe / len(races) == pytest.approx(bundle["headline"]["share_safe"]["value"])
    for r in races:
        assert r["contested_t0"] == (r["favorite_p_t0"] < 0.85)
        if r["favorite_won_t0"]:
            assert r["winner_p"]["t0"] == r["favorite_p_t0"]


def test_post_hoc_is_labelled_in_the_bundle(bundle):
    assert bundle["post_hoc"]["label"] == "post-hoc, not part of the pre-registered analysis"
    assert bundle["post_hoc"]["h2_per_race"]["verdict_unchanged"] is True
