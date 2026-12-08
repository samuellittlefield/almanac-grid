"""The pre-BAAJA baseline page builds from frozen inputs and its figures don't drift."""

import hashlib
import importlib.util
import json
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "snapshots" / "2026-11-19"

pytestmark = pytest.mark.skipif(not SNAPSHOT.exists(), reason="snapshot not present (snapshots/ is not in git)")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    spec = importlib.util.spec_from_file_location("site_build_b", ROOT / "site" / "build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    out = tmp_path_factory.mktemp("dist")
    build.main(["--snapshot", str(SNAPSHOT), "--out", str(out)])
    return out / "baseline"


def test_files(built):
    for name in ("index.html", "figures.json", "baseline-2026-11-17.zip"):
        assert (built / name).is_file(), name


def test_section_ids(built):
    html = (built / "index.html").read_text()
    for anchor in ("permit", "interconnection", "transmission"):
        assert f'id="{anchor}"' in html, anchor


def test_key_figures(built):
    f = json.loads((built / "figures.json").read_text())
    assert f["baseline"]["date"] == "2026-11-17"
    solar = next(t for t in f["permit_blm"]["types"] if t["key"] == "solar")["s1402_overdue"]
    assert (solar["current"]["pct"], solar["baseline_10yr"]["pct"], solar["baseline_for_2027_claims"]["pct"]) == (91.5, 68.2, 71.8)
    assert solar["baseline_10yr"]["first"] == 2016 and solar["baseline_10yr"]["last"] == 2025
    gr = f["permit_blm"]["grid_ready_long_pending"]
    assert gr["applications"] == 133 and gr["status"][0]["applications"] == 34
    assert {c["name"] for c in gr["confirmed_by_name"]} == {"Lycan Solar", "Redonda", "Sunbaked Solar"}


def test_zip_matches_its_checksums(built):
    with zipfile.ZipFile(built / "baseline-2026-11-17.zip") as z:
        names = z.namelist()
        sums = dict(reversed(l.split("  ", 1)) for l in z.read("baseline-2026-11-17/SHA256SUMS").decode().splitlines())
        for name, digest in sums.items():
            assert hashlib.sha256(z.read(f"baseline-2026-11-17/{name}")).hexdigest() == digest, name
    assert "baseline-2026-11-17/MANIFEST.md" in names
