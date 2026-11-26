"""The static site builds from the frozen 2026-11-19 snapshot without changing the solar figures."""

import hashlib
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "snapshots" / "2026-11-19"
# sha256 of figures.json as deployed before the multi-page build (built from this snapshot)
SOLAR_FIGURES_SHA256 = "1f7f4d825e78f6b86d1c9f927b3dda6c91b1c8fb93014636037d23896ced8f58"

pytestmark = pytest.mark.skipif(not SNAPSHOT.exists(), reason="snapshot not present (snapshots/ is not in git)")


@pytest.fixture(scope="module")
def dist(tmp_path_factory):
    spec = importlib.util.spec_from_file_location("site_build", ROOT / "site" / "build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    out = tmp_path_factory.mktemp("dist")
    build.main(["--snapshot", str(SNAPSHOT), "--out", str(out)])
    return out


def test_builds_every_page(dist):
    for page in ("index.html", "grid/index.html", "grid/data.json", "grid/figures.json", "solar/index.html"):
        assert (dist / page).is_file(), page


def test_solar_figures_are_byte_identical(dist):
    assert hashlib.sha256((dist / "solar" / "figures.json").read_bytes()).hexdigest() == SOLAR_FIGURES_SHA256


def test_solar_anchors_survive(dist):
    html = (dist / "solar" / "index.html").read_text()
    for anchor in ("solar", "s1402", "status36", "types", "method"):
        assert f'id="{anchor}"' in html, anchor


def test_front_door_forwards_old_section_links(dist):
    html = (dist / "index.html").read_text()
    for anchor in ("solar", "s1402", "status36", "types", "method"):
        assert f'"{anchor}"' in html, anchor
    assert 'href="solar/"' in html
