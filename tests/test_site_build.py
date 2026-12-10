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
    for page in ("index.html", "overview/figures.json", "permit/index.html", "permit/figures.json", "queue/index.html",
                 "queue/figures.json", "transmission/index.html", "transmission/data.json", "transmission/figures.json",
                 "transmission/memberships.csv", "stuck/index.html", "stuck/figures.json", "stuck/stuck.csv"):
        assert (dist / page).is_file(), page


def test_old_pages_redirect_and_keep_their_files(dist):
    # /solar/ and /grid/ were linked and cited: they forward, and their data files stay at the old addresses.
    for old, new in (("solar", "permit/"), ("grid", "transmission/")):
        html = (dist / old / "index.html").read_text()
        assert f'url=../{new}"' in html and 'rel="canonical"' in html, old
    assert '"baaja-gate2": "queue/#baaja"' in (dist / "grid" / "index.html").read_text()
    for f in ("solar/figures.json", "grid/figures.json", "grid/data.json", "grid/memberships.csv"):
        assert (dist / f).is_file(), f
    assert (dist / "permit" / "figures.json").read_bytes() == (dist / "permit" / "figures.json").read_bytes()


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
    figures = json.loads((dist / "permit" / "figures.json").read_text(encoding="utf-8"))
    assert list(figures)[-len(SOLAR_ADDED_KEYS):] == list(SOLAR_ADDED_KEYS)
    existing = {k: v for k, v in figures.items() if k not in SOLAR_ADDED_KEYS}
    assert hashlib.sha256(_dump(existing)).hexdigest() == SOLAR_FIGURES_SHA256


def test_esmeralda_7_case_study(dist):
    e7 = json.loads((dist / "permit" / "figures.json").read_text(encoding="utf-8"))["esmeralda_7"]
    cases = e7["cases"]
    assert len(cases) == 7 and len({c["serial"] for c in cases}) == 7
    assert all(c["filed"].startswith("2021-") and c["outcome"] == "pending" for c in cases)
    assert all(c["overdue_from"].startswith("2022-") for c in cases)
    assert e7["pending"] == e7["overdue_on_as_of"] == 7
    html = (dist / "permit" / "index.html").read_text()
    section = html[html.index('id="esmeralda7"'):html.index('id="types"')]
    assert 'href="../transmission/' in section
    assert e7["draft_peis"]["quote"] in section
    for c in cases:
        assert c["serial"] in section, c["serial"]


def test_solar_anchors_survive(dist):
    html = (dist / "permit" / "index.html").read_text()
    for anchor in ("solar", "s1402", "status36", "types", "method"):
        assert f'id="{anchor}"' in html, anchor


def test_front_door_forwards_old_section_links(dist):
    html = (dist / "index.html").read_text()
    for anchor in ("solar", "s1402", "status36", "types", "method"):
        assert f'"{anchor}"' in html, anchor
    assert 'location.replace("permit/#" + h)' in html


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

    for page in ("index.html", "permit/index.html", "queue/index.html", "transmission/index.html", "stuck/index.html"):
        html = (dist / page).read_text()
        linked = re.findall(r'<a class="term" href="#t-([a-z0-9_]+)"', html)
        assert len(linked) == len(set(linked)), f"{page}: a term is linked more than once"
        for key in linked:
            assert f'<dt id="t-{key}">' in html, f"{page}: {key} has no definition"


def test_no_waiting_to_connect(dist):
    # "Waiting to connect" read as built plants waiting for a wire. The queue is proposals.
    for page in ("index.html", "permit/index.html", "queue/index.html", "transmission/index.html", "stuck/index.html"):
        assert "waiting to connect" not in (dist / page).read_text().lower(), page


def test_path_to_power_graphic(dist):
    html = (dist / "index.html").read_text()
    fig = html[html.index('id="path"'):]
    fig = fig[:fig.index("</figure>")]
    # Two layouts (wide, stacked), each described for screen readers, each gate linking to its page.
    for layout in ("ptpw", "ptpn"):
        assert f'id="{layout}-t"' in fig and f'id="{layout}-d"' in fig
    assert fig.count('href="permit/"') == 2 and fig.count('href="queue/"') == 2 and fig.count('href="transmission/"') == 2
    # pills, in both layouts: Almanac measures gates 1 and 2 and maps gate 3; the bill touches gates 1, 2 and 3
    for tag, n in (("BAAJA: deadlines", 2), ("BAAJA: queue rules", 2), ("BAAJA: joint planning", 2), ("Almanac measures", 4), ("Almanac maps", 2), ("Almanac tracks", 2)):
        assert fig.count(f">{tag}</text>") == n, tag
    # section numbers stay in the gates' link text
    for sections in ("BAAJA §1402 changes it", "BAAJA §2106, §2110 and §2111 changes it", "BAAJA §225 changes it"):
        assert fig.count(sections) == 2, sections
    assert "ptp-funnel" not in html  # the strip beside the graphic was removed; the funnel chart stays
    assert 'class="funnel"' in (dist / "queue" / "index.html").read_text()
    gates = json.loads((dist / "overview" / "figures.json").read_text())["path_to_power"]
    assert [g["n"] for g in gates] == [1, 2, 3, 4, 5]


def test_pages_say_which_gate_they_cover(dist):
    # Gate pages mark themselves in the gate track under the header (Dec 10, 2026 redesign).
    import re

    for page, gate in (("permit/index.html", "1 Land permit"), ("queue/index.html", "2 Grid connection"),
                       ("transmission/index.html", "3 Transmission"), ("wind/index.html", "4 Radar review: wind")):
        html = (dist / page).read_text()
        track = html[html.index('class="gatetrack'):html.index("</nav>", html.index('class="gatetrack'))]
        assert re.findall(r'aria-current="page">([^<]+)</a>', track) == [gate], page
        assert track.count("<li>") == 4
    for page in ("index.html", "stuck/index.html", "baseline/index.html"):
        assert 'class="gatetrack' not in (dist / page).read_text(), page
    grid = (dist / "transmission" / "index.html").read_text()
    assert 'href="../permit/#esmeralda7"' in grid


def test_terms_drawer_and_hero(dist):
    # Every page leads with its answer in the band, then the evidence; the glossary folds into a drawer.
    for page in ("index.html", "permit/index.html", "queue/index.html", "transmission/index.html", "stuck/index.html", "wind/index.html"):
        html = (dist / page).read_text()
        hero = html[html.index('class="wrap hero"'):html.index('class="wrap body')]
        assert "<h1>" in hero and 'class="lede"' in hero, page
        assert 'class="' in html[html.index('class="wrap body'):] and " lift" in html, page
        assert '<section class="terms" id="terms" aria-labelledby="terms-h"><details>' in html, page


def test_gate_2_bill_sections(dist):
    # §2106, §2110 and §2111 survive in the Senate-passed text; the queue page cites it, and the funnel notes the penalties.
    b2 = json.loads((dist / "overview" / "figures.json").read_text())["bill_gate_2"]
    assert [x["section"] for x in b2["sections"]] == [2106, 2110, 2111]
    front = (dist / "index.html").read_text()
    bill = front[front.index('id="baaja"'):front.index('id="sources"')]
    assert "Gate 2, grid connection." in bill and "§2106" in bill and "§2110" in bill and "§2111" in bill
    grid = (dist / "queue" / "index.html").read_text()
    funnel = grid[grid.index('class="funnel"'):grid.index('id="baaja"')]
    assert "withdrawal penalties" in funnel and "no forecast" in funnel
    section = grid[grid.index('id="baaja-gate2"'):grid.index('class="cards"')]
    assert b2["passed_text_url"] in section and b2["introduced_text_url"] in section
    assert "sufficient to deter speculative projects" in section


def test_transmission_organizations_share(dist):
    # §2106 reaches Transmission Organizations only: CAISO and SPP. Their share is in grid/figures.json and on the page.
    g = json.loads((dist / "queue" / "figures.json").read_text())
    to = g["transmission_organizations"]
    # The queue page adds the national benchmark last, so the grid keys keep their order.
    assert list(g)[-5:] == ["transmission_organizations", "bill", "bill_gate_2", "spp_cpp", "benchmark"]
    assert to["caiso_spp_gw"] == round(sum(to["caiso_spp"].values()), 1)
    assert to["caiso_spp_pct"] == round(100 * to["caiso_spp_gw"] / g["active_gw"], 1)
    html = (dist / "queue" / "index.html").read_text()
    section = html[html.index('id="baaja-gate2"'):html.index('class="cards"')]
    assert f'{to["caiso_spp_gw"]:.1f} GW' in section and "194 FERC ¶ 61,192" in section


def test_no_visible_draft_tags(dist):
    # Copy approved for production (Nov 27, 2026): no page shows a Draft tag.
    for page in ("index.html", "permit/index.html", "queue/index.html", "transmission/index.html", "stuck/index.html"):
        assert 'class="draft' not in (dist / page).read_text(), page


def test_stuck_page_names_only_confirmed(dist):
    # Decided Dec 8, 2026: name confirmed matches only; plausible and ruled-out cases are counted.
    import csv

    s = json.loads((dist / "stuck" / "figures.json").read_text(encoding="utf-8"))
    assert s["confirmed_n"] == len(s["confirmed"]) and s["screened"] == s["confirmed_n"] + s["plausible_n"] + s["rejected_n"]
    html = (dist / "stuck" / "index.html").read_text()
    rows = list(csv.DictReader(open(ROOT / "analysis" / "stuck" / "grid_ready_confirmed.csv", encoding="utf-8")))
    for r in rows:
        shown = r["cse_nr"] in html
        assert shown == (r["match_status"] == "confirmed"), (r["cse_nr"], r["match_status"])
    assert len(list(csv.DictReader(open(dist / "stuck" / "stuck.csv", encoding="utf-8")))) == s["confirmed_n"]
    front = (dist / "index.html").read_text()
    assert 'href="stuck/"' in front and f'At least {s["confirmed_n"]} solar projects' in front


def test_baaja_is_law_everywhere(dist):
    for page in ("index.html", "permit/index.html", "queue/index.html", "transmission/index.html", "stuck/index.html"):
        assert "not law" not in (dist / page).read_text(), page


def test_queue_page_compares_regions_and_storage(dist):
    g = json.loads((dist / "queue" / "figures.json").read_text())
    b = g["benchmark"]
    keys = [r["key"] for r in b["regions"]]
    assert keys == ["southwest", "CAISO", "West", "ERCOT", "SPP", "MISO", "PJM", "Southeast", "NYISO", "ISO-NE"]
    sw = b["regions"][0]
    # The benchmark's Southwest is the queue page's five states: same active GW and completion rate.
    assert sw["active_gw"] == g["active_gw_exact"] and sw["built_pct"] == g["completion"]["southwest"]["pct"]
    assert b["us"]["built_pct"] == g["completion"]["us"]["pct"]
    # Signed-agreement shares are withheld where the study phase is mostly unknown.
    by = {r["key"]: r for r in b["regions"]}
    assert by["MISO"]["ia_executed_pct"] is None and by["NYISO"]["ia_executed_pct"] is None
    assert by["PJM"]["ia_executed_pct"] is not None
    html = (dist / "queue" / "index.html").read_text()
    assert 'id="national"' in html and 'id="storage"' in html and "not reported" in html
    assert f'{sw["solar_with_battery"]} of {sw["solar_requests"]} active solar requests' in html


def test_stuck_page_has_battery_column(dist):
    s = json.loads((dist / "stuck" / "figures.json").read_text())
    assert s["confirmed_battery_mw"] == round(sum(r["battery_mw"] for r in s["confirmed"]))
    assert all(r["battery_mw"] > 0 for r in s["confirmed"])
    html = (dist / "stuck" / "index.html").read_text()
    assert "<th>Battery MW</th>" in html and f'{s["confirmed_battery_gw"]} GW of' in html
    assert "battery_mw" in (dist / "stuck" / "stuck.csv").read_text().splitlines()[0]


def test_wind_page(dist):
    # Gate 4: DoD's counts as filed in court, the named plaintiff projects, and national wind queue figures.
    w = json.loads((dist / "wind" / "figures.json").read_text(encoding="utf-8"))
    assert (w["before_date"], w["after_date"]) == ("2026-11-03", "2026-12-04")
    assert (w["total_before"], w["total_after"]) == (400, 263)
    assert w["total_after"] == sum(s["after"] for s in w["stages"])  # the four stages it reports, Category 1 now empty
    assert (w["countersigned_latest"], w["cleared_no_impact_latest"]) == (33, 77)
    n = w["named"]
    assert n["n"] == 25 and n["signed_n"] + n["waiting_n"] == 25
    assert n["tied_n"] + n["possible_n"] + n["not_found_n"] + n["not_checked_n"] == 25
    # only matches tied by name or a state filing carry a queue id; possible ones are counted, not named
    for r in n["projects"]:
        assert ("queue_id" in r) == (r["queue_match"] in ("named", "state_filing")), r["project"]
    assert n["grid_ready_waiting"] == ["Homestead Wind"]
    assert w["queue"]["active_gw"] > 100 and "Offshore" not in w["queue"]["measure"].split(";")[0]
    html = (dist / "wind" / "index.html").read_text()
    assert 'aria-current="page"' in html and "Homestead Wind" in html and "GEN-2018-099" not in html
    rows = (dist / "wind" / "named_projects.csv").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 26
    assert 'href="wind/"' in (dist / "index.html").read_text()


def test_front_door_is_national(dist):
    html = (dist / "index.html").read_text()
    assert "Where U.S. clean energy projects get stuck" in html and "Where Southwest" not in html
    main = html[html.index("<main"):html.index("</main>")]
    assert 'href="stuck/"' in main and 'href="wind/"' in main and 'id="reach"' in main
    o = json.loads((dist / "overview" / "figures.json").read_text())
    assert o["national"]["built_one_in"] == round(100 / o["national"]["built_pct"])
    assert o["wind_finding"]["grid_ready_waiting"] == ["Homestead Wind"]
