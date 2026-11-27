"""The static site builds from the frozen 2026-11-19 snapshot without changing the solar figures."""

import hashlib
import importlib.util
import json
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


# Keys added to solar/figures.json after the deployed file. They come last, after every original key.
SOLAR_ADDED_KEYS = ("esmeralda_7",)


def _dump(figures: dict) -> bytes:
    # The same serialization as site/build.py's write_json.
    return json.dumps(figures, separators=(",", ":"), default=str, ensure_ascii=False).encode("utf-8")


def test_solar_figures_are_byte_identical(dist):
    # /figures.json keeps its pre-v2 URL and bytes, with no added keys.
    assert hashlib.sha256((dist / "figures.json").read_bytes()).hexdigest() == SOLAR_FIGURES_SHA256


def test_solar_page_figures_keep_existing_keys_byte_identical(dist):
    # solar/figures.json is the deployed file plus SOLAR_ADDED_KEYS: without them, the bytes are unchanged.
    figures = json.loads((dist / "solar" / "figures.json").read_text(encoding="utf-8"))
    assert list(figures)[-len(SOLAR_ADDED_KEYS):] == list(SOLAR_ADDED_KEYS)
    existing = {k: v for k, v in figures.items() if k not in SOLAR_ADDED_KEYS}
    assert hashlib.sha256(_dump(existing)).hexdigest() == SOLAR_FIGURES_SHA256


def test_esmeralda_7_case_study(dist):
    e7 = json.loads((dist / "solar" / "figures.json").read_text(encoding="utf-8"))["esmeralda_7"]
    cases = e7["cases"]
    assert len(cases) == 7 and len({c["serial"] for c in cases}) == 7
    assert all(c["filed"].startswith("2021-") and c["outcome"] == "pending" for c in cases)
    assert all(c["overdue_from"].startswith("2022-") for c in cases)
    assert e7["pending"] == e7["overdue_on_as_of"] == 7
    html = (dist / "solar" / "index.html").read_text()
    section = html[html.index('id="esmeralda7"'):html.index('id="types"')]
    assert 'href="../grid/' in section
    assert e7["draft_peis"]["quote"] in section
    for c in cases:
        assert c["serial"] in section, c["serial"]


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


def test_glossary_terms_link_to_their_definitions(dist):
    import re

    for page in ("index.html", "grid/index.html", "solar/index.html"):
        html = (dist / page).read_text()
        linked = re.findall(r'<a class="term" href="#t-([a-z0-9_]+)"', html)
        assert len(linked) == len(set(linked)), f"{page}: a term is linked more than once"
        for key in linked:
            assert f'<dt id="t-{key}">' in html, f"{page}: {key} has no definition"


def test_no_waiting_to_connect(dist):
    # "Waiting to connect" read as built plants waiting for a wire. The queue is proposals.
    for page in ("index.html", "grid/index.html", "solar/index.html"):
        assert "waiting to connect" not in (dist / page).read_text().lower(), page


def test_path_to_power_graphic(dist):
    html = (dist / "index.html").read_text()
    fig = html[html.index('id="path"'):]
    fig = fig[:fig.index("</figure>")]
    # Two layouts (wide, stacked), each described for screen readers, each gate linking to its page.
    for layout in ("ptpw", "ptpn"):
        assert f'id="{layout}-t"' in fig and f'id="{layout}-d"' in fig
    assert fig.count('href="solar/"') == 2 and fig.count('href="grid/"') == 2
    # pills, in both layouts: Almanac measures gates 1 and 2 and maps gate 3; the bill touches gates 1, 2 and 3
    for tag, n in (("BAAJA: deadlines", 2), ("BAAJA: queue rules", 2), ("BAAJA: joint planning", 2), ("Almanac measures", 4), ("Almanac maps", 2)):
        assert fig.count(f">{tag}</text>") == n, tag
    # section numbers stay in the gates' link text
    for sections in ("BAAJA §1402 would change it", "BAAJA §2106, §2110 and §2111 would change it", "BAAJA §225 would change it"):
        assert fig.count(sections) == 2, sections
    assert "ptp-funnel" not in html  # the strip beside the graphic was removed; the funnel chart stays
    assert 'class="funnel"' in html
    gates = json.loads((dist / "overview" / "figures.json").read_text())["path_to_power"]
    assert [g["n"] for g in gates] == [1, 2, 3, 4]


def test_pages_say_which_gate_they_cover(dist):
    import re

    for page, gates in (("grid/index.html", ["Grid connection", "New lines"]), ("solar/index.html", ["Land permit"])):
        html = (dist / page).read_text()
        aside = html[html.index('class="here"'):html.index("</aside>")]
        here = re.findall(r'<g class="mgate here">.*?\d\s+([A-Za-z ]+)</text>', aside, re.S)
        assert here == gates, (page, here)
        assert 'href="../#path"' in aside
    grid = (dist / "grid" / "index.html").read_text()
    assert 'href="../solar/#esmeralda7"' in grid


def test_gate_2_bill_sections(dist):
    # §2106, §2110 and §2111 survive in the Senate-passed text; both pages cite it, and the funnel notes the penalties.
    b2 = json.loads((dist / "overview" / "figures.json").read_text())["bill_gate_2"]
    assert [x["section"] for x in b2["sections"]] == [2106, 2110, 2111]
    front = (dist / "index.html").read_text()
    bill = front[front.index('id="baaja"'):front.index('id="start"')]
    assert "Gate 2, grid connection." in bill and "§2106" in bill and "§2110" in bill and "§2111" in bill
    funnel = front[front.index('id="funnel"'):front.index('id="baaja"')]
    assert "withdrawal penalties" in funnel and "no forecast" in funnel
    grid = (dist / "grid" / "index.html").read_text()
    section = grid[grid.index('id="baaja-gate2"'):grid.index('id="baaja-gate3"')]
    assert b2["passed_text_url"] in section and b2["introduced_text_url"] in section
    assert "sufficient to deter speculative projects" in section


def test_transmission_organizations_share(dist):
    # §2106 reaches Transmission Organizations only: CAISO and SPP. Their share is in grid/figures.json and on the page.
    g = json.loads((dist / "grid" / "figures.json").read_text())
    to = g["transmission_organizations"]
    assert list(g)[-4:] == ["transmission_organizations", "bill", "bill_gate_2", "spp_cpp"]
    assert to["caiso_spp_gw"] == round(sum(to["caiso_spp"].values()), 1)
    assert to["caiso_spp_pct"] == round(100 * to["caiso_spp_gw"] / g["active_gw"], 1)
    html = (dist / "grid" / "index.html").read_text()
    section = html[html.index('id="baaja-gate2"'):html.index('id="baaja-gate3"')]
    assert f'{to["caiso_spp_gw"]:.1f} GW' in section and "194 FERC ¶ 61,192" in section


def test_no_visible_draft_tags(dist):
    # Copy approved for production (Nov 27, 2026): no page shows a Draft tag.
    for page in ("index.html", "grid/index.html", "solar/index.html"):
        assert 'class="draft' not in (dist / page).read_text(), page
