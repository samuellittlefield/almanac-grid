"""The pre-BAAJA baseline: one frozen, dated record of every gate, as of Nov 17, 2026.

BAAJA (H.R. 2347) was signed on Dec 3, 2026. The frozen snapshot's data date is Nov 17, 2026, and
Queued Up 2026 (queues through 2025) was the latest queue data on that date, so both predate the
law. This module turns them into dist/baseline/:

    index.html                    the page, one section per gate (#permit, #interconnection, #transmission)
    figures.json                  every number the page shows, keyed by gate
    baseline-2026-11-17.zip       figures.json, MANIFEST.md, SHA256SUMS and the input files

The inputs it reads are listed, with their SHA256, in baseline/2026-11-17/SHA256SUMS (tracked in git);
build() stops if any has changed. Each later refresh compares against these files, not against a rerun.

Called once from site/build.py main(); self-contained so the page can move without touching the others.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import statistics
import sys
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FREEZE = ROOT / "baseline" / "2026-11-17"
GRID_OUT = ROOT / "analysis" / "place_transmission" / "out"
BASELINE_DATE = "2026-11-17"
ENACTED = "2026-12-03"
ZIP_NAME = "baseline-2026-11-17.zip"
FIRST_YEAR = 2016
TIMING_LAST_FILING_YEAR = 2023  # every filing through 2023 has had more than 34 months

# Inputs, by the name they carry in SHA256SUMS and in the zip -> path in the repo. The snapshot CSVs are
# immutable and too big for git, so they stay in snapshots/ and are pinned by hash. The small derived files
# are copied into baseline/2026-11-17/ by --freeze (tracked in git), so later rebuilds of the grid outputs or
# the grid-ready matching don't change the baseline. {snapshot} is the snapshot directory build.py was given.
INPUTS = {
    "snapshot/project.csv": "{snapshot}/project.csv",
    "snapshot/agency_action.csv": "{snapshot}/agency_action.csv",
    "snapshot/s1402_blm.json": "baseline/2026-11-17/s1402_blm.json",
    "grid/figures.json": "baseline/2026-11-17/grid_figures.json",
    "grid/entity_queue_totals.json": "baseline/2026-11-17/entity_queue_totals.json",
    "grid/memberships.csv": "baseline/2026-11-17/memberships.csv",
    "grid/grid_ready_long_pending.csv": "baseline/2026-11-17/grid_ready_long_pending.csv",
    "grid/grid_ready_confirmed.csv": "baseline/2026-11-17/grid_ready_confirmed.csv",
}
# Where --freeze copies each frozen file from.
FREEZE_FROM = {
    "baseline/2026-11-17/s1402_blm.json": "{snapshot}/s1402_blm.json",
    "baseline/2026-11-17/grid_figures.json": "analysis/place_transmission/out/figures.json",
    "baseline/2026-11-17/entity_queue_totals.json": "analysis/place_transmission/out/entity_queue_totals.json",
    "baseline/2026-11-17/memberships.csv": "analysis/place_transmission/memberships.csv",
    "baseline/2026-11-17/grid_ready_long_pending.csv": "analysis/place_transmission/out/grid_ready_long_pending.csv",
    "baseline/2026-11-17/grid_ready_confirmed.csv": "analysis/stuck/grid_ready_confirmed.csv",
}

BILL = {
    "name": "BAAJA",
    "number": "H.R. 2347, 119th Congress",
    "signed": ENACTED,
    "text": "Enrolled bill (ENR), GovInfo BILLS-119hr2347enr",
    "text_url": "https://www.govinfo.gov/app/details/BILLS-119hr2347enr",
    "s1402_earliest_claims": {"no_ea_eis": "2027-06-01", "ea_eis": "2027-09-09"},
}

# ---------------------------------------------------------------- freeze


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_inputs(snapshot: Path) -> dict[str, Path]:
    return {name: ROOT / rel.format(snapshot=snapshot) for name, rel in INPUTS.items()}


def verify_freeze(paths: dict[str, Path]) -> dict[str, str]:
    """Check every input against baseline/2026-11-17/SHA256SUMS. A mismatch stops the build: the baseline
    is a record, so a changed input means a new, separately dated baseline, not a silent edit."""
    sums_file = FREEZE / "SHA256SUMS"
    if not sums_file.exists():
        sys.exit(f"{sums_file.relative_to(ROOT)} is missing; run python site/baseline_page.py --freeze once")
    want = dict(reversed(line.split(maxsplit=1)) for line in sums_file.read_text().splitlines() if line.strip())
    got = {}
    for name, path in paths.items():
        if name not in want:
            sys.exit(f"baseline: {name} is not in {sums_file.name}")
        actual = _sha(path)
        if actual != want[name]:
            sys.exit(f"baseline: {name} ({path}) has changed since the baseline was frozen")
        got[name] = actual
    return got


def write_freeze(snapshot: Path) -> None:
    """One-time: copy the small inputs into baseline/2026-11-17/ and write SHA256SUMS. Refuses to overwrite."""
    if (FREEZE / "SHA256SUMS").exists():
        sys.exit(f"{FREEZE} is already frozen; a new baseline gets a new dated directory")
    FREEZE.mkdir(parents=True, exist_ok=True)
    for dst, src in FREEZE_FROM.items():
        shutil.copyfile(ROOT / src.format(snapshot=snapshot), ROOT / dst)
    lines = [f"{_sha(p)}  {name}" for name, p in resolve_inputs(snapshot).items()]
    (FREEZE / "SHA256SUMS").write_text("\n".join(lines) + "\n")
    print(f"Wrote {FREEZE / 'SHA256SUMS'}")


# ---------------------------------------------------------------- helpers


def share(n: int, d: int) -> float | None:
    return round(100 * n / d, 1) if d else None


def to_date(v: str) -> date | None:
    return date.fromisoformat(v) if v else None


def pooled_overdue(overdue: list[dict], first: int, last: int) -> dict:
    sel = [p for p in overdue if first <= p["year"] <= last]
    o, n = sum(p["overdue"] for p in sel), sum(p["open"] for p in sel)
    return {"first": min(p["year"] for p in sel), "last": max(p["year"] for p in sel), "years": len(sel),
            "overdue": o, "open": n, "pct": share(o, n)}


# ---------------------------------------------------------------- gate 1: BLM


def permit_blm(fig: dict, s36: dict, grid_ready: dict) -> dict:
    as_of_year = int(fig["as_of"][:4])
    types = []
    for g in fig["groups"]:
        cur = next(p for p in g["overdue"] if p["year"] == as_of_year)
        note = g["note"]
        if cur["open"] < 10:
            note = f"Only {cur['open']} open on Nov 17: too few to compare with the baseline."
        types.append({
            "key": g["key"], "label": g["label"], "note": note,
            "timing": g["timing"] | {"filed_years": [FIRST_YEAR, TIMING_LAST_FILING_YEAR]},
            "s1402_overdue": {
                "current": {"year": as_of_year, "through": fig["as_of"], **{k: cur[k] for k in ("open", "overdue", "pct")}},
                # §1402(b)(3)(A) as enacted: "the 10 most recent calendar years". The data starts in 2016.
                "baseline_10yr": pooled_overdue(g["overdue"], as_of_year - 10, as_of_year - 1),
                # What a claim filed in mid-2027 is measured against: 2017-26, with 2026 as of Nov 17.
                "baseline_for_2027_claims": pooled_overdue(g["overdue"], as_of_year - 9, as_of_year),
            },
            "outcomes_2016_on": g["outcomes"],
        })
    return {
        "as_of": fig["as_of"],
        "source": "BLM Mineral and Land Records System (MLRS) case records, frozen snapshot " + fig["snapshot"],
        "types": types,
        "solar_status_36_months": s36,
        "grid_ready_long_pending": grid_ready,
    }


GRID_STATUS = [
    ("IA executed (county match)", "ia_executed", "Active request with an executed interconnection agreement"),
    ("active request (county match)", "active_no_ia", "Active request, no agreement yet"),
    ("only withdrawn/other", "withdrawn_only", "Only withdrawn or older requests nearby"),
    ("none plausible", "none", "No plausible queue request"),
]
CHECK_STATUS = [("confirmed", "Confirmed: named queue request with an executed agreement"),
                ("plausible", "Plausible, not confirmed"), ("rejected", "Ruled out")]
CHECKED = "2026-12-08"


def grid_ready(path: Path, confirmed_path: Path) -> dict:
    """The county-and-utility match of Nov 17 data (Dec 7), and the Dec 8 check of its 34 agreement matches."""
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    counts = Counter(r["grid_status"] for r in rows)
    unknown = set(counts) - {s for s, _, _ in GRID_STATUS}
    if unknown:
        sys.exit(f"grid_ready_long_pending.csv: unknown grid_status {sorted(unknown)}")
    n = len(rows)
    checked = list(csv.DictReader(open(confirmed_path, newline="", encoding="utf-8")))
    ia_cases = {r["cse_nr"] for r in rows if r["grid_status"] == "IA executed (county match)"}
    if not ia_cases <= {r["cse_nr"] for r in checked}:
        sys.exit("grid_ready_confirmed.csv does not cover every county-matched agreement case")
    added = [r["cse_nr"] for r in checked if r["cse_nr"] not in ia_cases]  # found by name, missed by the county match
    by = {k: [r for r in checked if r["match_status"] == k] for k, _ in CHECK_STATUS}
    if sum(map(len, by.values())) != len(checked):
        sys.exit("grid_ready_confirmed.csv: unknown match_status")
    return {
        "definition": "BLM solar right-of-way applications pending on Nov 17, 2026 and filed on or before Nov 17, 2023 "
                      "(36+ months), placed in a county, each matched one-to-one to the best interconnection request "
                      "in the same county and utility (Queued Up 2026, queues through 2025).",
        "applications": n,
        "county_match": [{"key": k, "label": label, "applications": counts[s], "pct": share(counts[s], n)}
                         for s, k, label in GRID_STATUS],
        "check": {
            "checked": CHECKED,
            "cases": len(checked), "added_by_name": added,
            "method": "Each of the county-matched agreement cases was checked against named queue records (CAISO's "
                      "public queue, utility filings, project databases) and BLM's own records.",
            "status": [{"key": k, "label": label, "applications": len(by[k]),
                        "queue_gw": round(sum(float(r["queue_mw"] or 0) for r in by[k]) / 1000, 1)} for k, label in CHECK_STATUS],
            "confirmed": [{"case": r["cse_nr"], "name": r["public_project_name"].split(" (")[0], "county": r["county"],
                           "state": r["state"], "filed": r["filed"], "queue_id": r["queue_id"], "queue_mw": float(r["queue_mw"]),
                           "months_pending": int(r["months_pending_at_snapshot"]), "evidence_url": r["evidence_url"].split(" |")[0]}
                          for r in by["confirmed"]],
        },
        "caveat": "Outside CAISO, Berkeley Lab redacts project names, so the county match finds plausible pairs only. "
                  "The confirmed list is a floor, not an estimate.",
    }


# ---------------------------------------------------------------- gate 1b: FERC certificates

FERC_TYPES = [("natural_gas_pipeline", "Natural gas pipelines"), ("lng_terminal", "LNG terminals")]


def permit_ferc(snapshot: Path, as_of: date) -> dict:
    types = {}
    with open(snapshot / "project.csv", newline="") as f:
        for p in csv.DictReader(f):
            types[p["id"]] = p["project_type"]
    rows = {k: [] for k, _ in FERC_TYPES}
    dropped = 0
    with open(snapshot / "agency_action.csv", newline="") as f:
        for a in csv.DictReader(f):
            t = types.get(a["project_id"])
            if a["agency"] != "FERC" or t not in rows or a["action_type"] != "certificate_application":
                continue
            filed, decided = to_date(a["filed_date"]), to_date(a["decision_date"])
            if decided and (decided > as_of or (filed and decided < filed)):
                dropped += 1
                continue
            rows[t].append({"filed": filed, "decided": decided, "outcome": a["outcome"]})
    out = []
    for key, label in FERC_TYPES:
        rs = rows[key]
        cohort = [r for r in rs if r["filed"] and FIRST_YEAR <= r["filed"].year <= TIMING_LAST_FILING_YEAR]
        done = [r for r in cohort if r["outcome"] != "pending" and r["decided"]]
        days = [(r["decided"] - r["filed"]).days for r in done]
        quart = statistics.quantiles(days, n=4) if len(days) >= 4 else None
        open_now = [r for r in rs if r["outcome"] == "pending" and r["filed"]]
        ages = sorted((as_of - r["filed"]).days for r in open_now)
        oc = Counter(r["outcome"] for r in cohort)
        out.append({
            "key": key, "label": label,
            "timing": {
                "filed_years": [FIRST_YEAR, TIMING_LAST_FILING_YEAR],
                "filed": len(cohort), "decided": len(done),
                "within_12_months_pct": share(sum(d <= 365 for d in days), len(cohort)),
                "within_24_months_pct": share(sum(d <= 730 for d in days), len(cohort)),
                "median_months_to_decision": round(statistics.median(days) / 30.44, 1) if days else None,
                "quartile_months": [round(q / 30.44, 1) for q in (quart[0], quart[2])] if quart else None,
                "outcomes": dict(sorted(oc.items())),
            },
            "open_on_as_of": {"applications": len(open_now),
                              "over_24_months": sum(a > 730 for a in ages),
                              "median_age_months": round(statistics.median(ages) / 30.44, 1) if ages else None},
        })
    return {
        "as_of": as_of.isoformat(),
        "source": "FERC eLibrary, certificate applications under CP dockets (nationwide), frozen snapshot " + snapshot.name,
        "scope_note": "Nationwide: FERC certificates are not Southwest-specific. Initial certificate applications only; "
                      "amendments are left out.",
        "dropped_impossible_dates": dropped,
        "types": out,
    }


# ---------------------------------------------------------------- gates 2 and 3: queue and planning


def interconnection(grid: dict, totals: dict) -> dict:
    providers = sorted(
        ({"entity": k, "active_gw": v["gw"], "ia_executed_gw": v["ia"], "solar_gw": v["solar"], "requests": int(v["n"]),
          "ia_executed_pct": share(v["ia"], v["gw"]), "states": v["states"]} for k, v in totals.items()),
        key=lambda p: -p["active_gw"])
    return {
        "as_of": grid["queue_as_of"],
        "note": "Queued Up 2026 (queues through Dec 31, 2025) was the latest queue data on Nov 17, 2026.",
        "source": grid["source"]["queue"], "source_url": grid["source"]["queue_url"], "license": "CC BY 4.0",
        "states": grid["states"],
        "active_gw": grid["active_gw"], "active_requests": grid["active_requests"],
        "active_solar_gw": grid["active_solar_gw"],
        "ia_executed_gw": grid["ia_executed_gw"], "ia_executed_pct": grid["ia_executed_pct"],
        "active_gw_by_state": grid["active_gw_by_state"],
        "operational_gw_all_years": grid["operational_gw_all_years"],
        "completion": grid["completion"],
        "providers": providers,
    }


# §225 as enacted (§225(a)(3)): exempt = a State or political subdivision; an electric cooperative that receives
# Rural Electrification Act financing, or sells under 4M MWh/yr; or an agency, instrumentality or wholly owned
# corporation of those. memberships.csv was classified on Nov 26 against the Senate-passed text, which had no
# RUS clause; ENACTED_OVERRIDES records the one change that clause may make here.
S225_CLASSES = [
    ("region", "Already in a planning region; covered"),
    ("covered", "Federal; newly covered by FERC planning rules"),
    ("exempt", "Exempt unless it opts in; outside any planning region"),
    ("exempt_in_region", "Exempt by definition; already plans through SPP"),
    ("unclear", "Unclear"),
]
ENACTED_OVERRIDES = {
    "Tri-State": ("exempt_in_region", "RUS-financed co-ops are exempt at any size under the enacted text. "
                  "Tri-State's RUS financing is not yet verified; if it has none, it stays covered."),
}


def transmission(grid: dict, memberships: Path) -> dict:
    status = {}
    for r in csv.DictReader(open(memberships, newline="", encoding="utf-8")):
        if r["field"] == "s225":
            status[r["provider"]] = r["value"]
    providers, unverified = [], []
    for region in grid["regions"]:
        for p in region["providers"]:
            s = status.get(p["short"])
            if s is None:
                sys.exit(f"memberships.csv: no s225 row for {p['short']}")
            note = None
            if p["short"] in ENACTED_OVERRIDES:
                s, note = ENACTED_OVERRIDES[p["short"]]
                unverified.append(p["short"])
            providers.append({"provider": p["short"], "planning_region": region["label"], "active_gw": p["gw"],
                              "s225": s, "note": note})
    for k, gw in grid["unplaced"].items():
        providers.append({"provider": k, "planning_region": "No territory on map", "active_gw": gw, "s225": "unclear", "note": None})
    classes = []
    for key, label in S225_CLASSES:
        members = [p for p in providers if p["s225"] == key]
        classes.append({"key": key, "label": label, "active_gw": round(sum(p["active_gw"] for p in members), 1),
                        "providers": [p["provider"] for p in members]})
    return {
        "as_of": grid["queue_as_of"], "memberships_checked": grid["memberships_checked"],
        "regions": [{"key": r["key"], "label": r["label"], "active_gw": r["gw"]} for r in grid["regions"]],
        "in_a_region_gw": grid["in_a_region_gw"], "outside_any_region_gw": grid["outside_any_region_gw"],
        "unplaced_gw": grid["unplaced_gw"],
        "s225_classes": classes, "providers": providers, "unverified": unverified,
        "s225_text": "§225(a)(3) as enacted: a State or political subdivision; an electric cooperative that receives "
                     "Rural Electrification Act financing, or sells under 4 million MWh a year; or an agency, "
                     "instrumentality or wholly owned corporation of those. ERCOT is excluded.",
    }


# ---------------------------------------------------------------- refresh

REFRESH = [
    {"gate": "permit_blm", "cadence": "Quarterly", "first_comparison": "2027-06-01",
     "why": "180 days after enactment: the earliest §1402 claims (no EA or EIS) can be filed."},
    {"gate": "permit_ferc", "cadence": "Quarterly", "first_comparison": "2027-06-01", "why": "Kept on BLM's schedule."},
    {"gate": "interconnection", "cadence": "Yearly", "first_comparison": "Queued Up 2027 edition (queues through 2026)",
     "why": "Berkeley Lab publishes once a year."},
    {"gate": "transmission", "cadence": "Yearly, and on any opt-in", "first_comparison": "Queued Up 2027 edition",
     "why": "Planning membership changes rarely; an exempt utility opting in is news on its own."},
]


# ---------------------------------------------------------------- build


def figures(snapshot: Path, fig: dict, s36: dict, sums: dict[str, str]) -> dict:
    paths = resolve_inputs(snapshot)
    grid = json.loads(paths["grid/figures.json"].read_text())
    totals = json.loads(paths["grid/entity_queue_totals.json"].read_text())
    as_of = date.fromisoformat(fig["as_of"])
    return {
        "baseline": {
            "title": "Pre-BAAJA baseline",
            "date": BASELINE_DATE,
            "meaning": "The data date of the frozen snapshot: 16 days before BAAJA was signed. Queue data runs "
                       "through Dec 31, 2025, the latest published on that date.",
            "bill": BILL,
            "inputs_sha256": sums,
            "cite": f"Almanac Grid, Pre-BAAJA baseline (data as of {as_of.strftime('%B %-d, %Y')}), "
                    "almanac.samuellittlefield.com/baseline/",
        },
        "permit_blm": permit_blm(fig, s36, grid_ready(paths["grid/grid_ready_long_pending.csv"],
                                                    paths["grid/grid_ready_confirmed.csv"])),
        "permit_ferc": permit_ferc(snapshot, as_of),
        "interconnection": interconnection(grid, totals),
        "transmission": transmission(grid, paths["grid/memberships.csv"]),
        "refresh": REFRESH,
    }


def manifest(f: dict, sums: dict[str, str], paths: dict[str, Path]) -> str:
    b = f["baseline"]
    lines = [
        f"# Almanac Grid: pre-BAAJA baseline, {b['date']}", "",
        b["meaning"], "",
        f"BAAJA ({b['bill']['number']}) was signed {b['bill']['signed']}. Text: {b['bill']['text_url']}", "",
        f"Cite as: {b['cite']}", "",
        "## Files", "",
        "| File | What it is | SHA256 |", "|---|---|---|",
        "| figures.json | Every number on the baseline page, keyed by gate | (see SHA256SUMS) |",
    ]
    what = {
        "snapshot/project.csv": "BLM and FERC projects, frozen snapshot (data as of 2026-11-17)",
        "snapshot/agency_action.csv": "BLM and FERC filings and decisions, same snapshot",
        "snapshot/s1402_blm.json": "BLM year-end open/overdue table by project type, same snapshot",
        "grid/figures.json": "Southwest queue and planning-region totals (Queued Up 2026, CC BY 4.0, LBNL and GridTracker)",
        "grid/entity_queue_totals.json": "Active queue by queue entity, same source",
        "grid/memberships.csv": "Planning region, market and §225 class of each provider, sourced and dated",
        "grid/grid_ready_long_pending.csv": "BLM solar applications pending 36+ months, matched to queue requests (Dec 7, 2026)",
        "grid/grid_ready_confirmed.csv": "Check of the 34 agreement matches against named records, with sources (Dec 8, 2026)",
    }
    for name in paths:
        lines.append(f"| {name} | {what[name]} | `{sums[name]}` |")
    lines += ["", "## Sources", "",
              "- BLM: Mineral and Land Records System (MLRS) case records.",
              "- FERC: eLibrary, CP-docket certificate applications.",
              f"- Queue: {f['interconnection']['source']} ({f['interconnection']['source_url']}).",
              "- Planning regions and §225 classes: see grid/memberships.csv for each source and check date.",
              "", "Every later refresh is compared with these files, not with a rerun.", ""]
    return "\n".join(lines)


def write_zip(path: Path, f: dict, sums: dict[str, str], paths: dict[str, Path], figures_bytes: bytes) -> None:
    """Deterministic zip (fixed timestamps, fixed order), so the same inputs give the same file."""
    members = [("figures.json", figures_bytes)]
    members += [(name, p.read_bytes()) for name, p in paths.items()]
    shas = [f"{hashlib.sha256(data).hexdigest()}  {name}" for name, data in members]
    members.insert(1, ("MANIFEST.md", manifest(f, sums, paths).encode()))
    members.insert(2, ("SHA256SUMS", ("\n".join(shas) + "\n").encode()))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members:
            info = zipfile.ZipInfo(f"{ZIP_NAME[:-4]}/{name}", date_time=(2026, 11, 17, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    path.write_bytes(buf.getvalue())


def build(out: Path, snapshot: Path, fig: dict, s36: dict, env, common: dict, terms) -> Path:
    """Write dist/baseline/. `terms` is a fresh build.Terms; `common` is build.py's shared template context."""
    paths = resolve_inputs(snapshot)
    sums = verify_freeze(paths)
    f = figures(snapshot, fig, s36, sums)
    page = out / "baseline"
    page.mkdir(parents=True, exist_ok=True)
    fbytes = json.dumps(f, separators=(",", ":"), default=str, ensure_ascii=False).encode("utf-8")
    (page / "figures.json").write_bytes(fbytes)
    write_zip(page / ZIP_NAME, f, sums, paths, fbytes)
    html = env.get_template("baseline.html").render(
        page="baseline", path="baseline/", root="../", term=terms.term, terms_section=terms.section,
        f=f, b=f["baseline"], blm=f["permit_blm"], ferc=f["permit_ferc"], ix=f["interconnection"],
        tx=f["transmission"], zip_name=ZIP_NAME, zip_sha=_sha(page / ZIP_NAME), **common)
    (page / "index.html").write_text(html, encoding="utf-8")
    return page / "index.html"


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Freeze the baseline inputs (writes baseline/2026-11-17/SHA256SUMS).")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--snapshot", type=Path, default=ROOT / "snapshots" / "2026-11-19")
    a = ap.parse_args()
    if not a.freeze:
        ap.error("nothing to do; the page is built by site/build.py")
    write_freeze(a.snapshot.resolve())
