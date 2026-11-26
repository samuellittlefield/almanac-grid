"""Headline figures on the grid page (Southwest queue at the end of 2025).

The first group reads the committed outputs in analysis/place_transmission/out/,
so it always runs. The last test rebuilds them from data/external/ (not in git)
and is skipped when those inputs are absent.
"""

import json
from pathlib import Path

import pytest

OUT = Path(__file__).resolve().parent.parent / "analysis" / "place_transmission" / "out"


@pytest.fixture(scope="module")
def fig():
    return json.loads((OUT / "figures.json").read_text())


@pytest.fixture(scope="module")
def data():
    return json.loads((OUT / "data.json").read_text())


def test_headline_totals(fig):
    assert fig["states"] == ["AZ", "NV", "NM", "UT"]
    assert fig["active_gw"] == 221.2
    assert fig["ia_executed_gw"] == 43.2
    assert fig["active_requests"] == 731


def test_region_split(fig):
    gw = {r["key"]: r["gw"] for r in fig["regions"]}
    assert gw == {"westconnect": 75.1, "northerngrid": 55.1, "operator": 50.0, "federal": 10.4, "exempt": 27.9}
    assert fig["unplaced_gw"] == 2.7
    assert round(sum(gw.values()) + fig["unplaced_gw"], 1) == fig["active_gw"]


def test_completion_rate(fig):
    c = fig["completion"]
    assert c["cohort"] == [2000, 2020]
    assert c["southwest"]["pct"] == 9.7
    assert round(c["ercot"]["pct"]) == 24
    assert round(c["us"]["pct"]) == 13


def test_map_data_matches_figures(data, fig):
    """The map and table (computed in the browser from data.json) show the same totals."""
    q = [p["q"] for p in data["providers"].values() if p["q"]]
    assert round(sum(x["gw"] for x in q) + sum(data["unmapped"].values()), 1) == fig["active_gw"]
    assert round(sum(x["ia"] for x in q), 1) == fig["ia_executed_gw"]
    assert sum(x["n"] for x in q) + 7 == fig["active_requests"]  # Navajo-Crystal's 7 requests are unplaced
    assert len(q) == fig["territories_with_queue"]


def test_rebuild_matches_committed_outputs(tmp_path, monkeypatch):
    bg = pytest.importorskip("analysis.place_transmission.build_grid")
    for line in (bg.HERE / "INPUTS.sha256").read_text().splitlines():
        if not (bg.EXTERNAL / line.split(maxsplit=1)[1]).exists():
            pytest.skip("data/external inputs not present")
    monkeypatch.setattr(bg, "OUT", tmp_path)
    bg.main()
    for name in ("data.json", "figures.json"):
        assert (tmp_path / name).read_bytes() == (OUT / name).read_bytes(), name


def test_map_areas_are_service_territories(data):
    """Utility service areas, each tied to a provider by its HIFLD balancing authority code."""
    areas = data["areas"]
    assert all(a["properties"]["util"] for a in areas)
    by_code = {a["properties"]["ca"]: a["properties"]["ba"] for a in areas}
    assert by_code["PACE"] == by_code["PACW"] == 14379
    assert by_code.get("BPAT") is None and by_code.get("ERCO") is None
    ntua = [a["properties"] for a in areas if "NAVAJO TRIBAL" in a["properties"]["util"]]
    assert ntua and all(p["ca"] == "PACE" for p in ntua)
