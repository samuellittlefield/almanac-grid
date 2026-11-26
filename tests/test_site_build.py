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
    for page in ("index.html", "overview/figures.json", "grid/index.html", "grid/data.json", "grid/figures.json", "solar/index.html"):
        assert (dist / page).is_file(), page


def test_solar_figures_are_byte_identical(dist):
    # /figures.json keeps its pre-v2 URL and bytes; the solar page also links its own copy.
    for path in ("figures.json", "solar/figures.json"):
        assert hashlib.sha256((dist / path).read_bytes()).hexdigest() == SOLAR_FIGURES_SHA256, path


def test_solar_anchors_survive(dist):
    html = (dist / "solar" / "index.html").read_text()
    for anchor in ("solar", "s1402", "status36", "types", "method"):
        assert f'id="{anchor}"' in html, anchor


def test_front_door_forwards_old_section_links(dist):
    html = (dist / "index.html").read_text()
    for anchor in ("solar", "s1402", "status36", "types", "method"):
        assert f'"{anchor}"' in html, anchor
    assert 'href="solar/"' in html


def _numbers_in(obj) -> set[str]:
    """Every number in a figures.json, as the page might print it."""
    import json as _json
    import re

    found: set[str] = set()
    text = _json.dumps(obj, ensure_ascii=False)
    for m in re.findall(r"\d+(?:\.\d+)?", text):
        v = float(m)
        found |= {m, f"{v:g}", str(round(v)), f"{v:,.0f}", f"{v:.1f}"}
    return found


def test_front_door_numbers_are_in_its_figures_json(dist):
    import json
    import re

    html = (dist / "index.html").read_text()
    main = html[html.index("<main"):html.index("</main>")]
    text = re.sub(r"<[^>]+>", " ", main)
    text = re.sub(r"\bhref=\S+", " ", text)
    known = _numbers_in(json.loads((dist / "overview" / "figures.json").read_text()))
    known |= {"1402"}  # the section name in the moved-page note, not a figure
    on_page = set(re.findall(r"\d[\d,]*(?:\.\d+)?", text))
    missing = sorted(n for n in on_page if n.replace(",", "") not in known and n not in known)
    assert not missing, f"numbers on the front door not in overview/figures.json: {missing}"
