"""Build the public Almanac Grid site from frozen inputs (no database).

The site is organized by gate: where Southwest clean energy projects get stuck. Every page shares one
layout (site/templates/base.html):

    dist/index.html               front door: where projects get stuck, gate by gate
    dist/permit/index.html        gate 1, land permit: how long BLM takes (§1402 is one measure)
    dist/queue/index.html         gate 2, grid connection: the interconnection queue
    dist/transmission/index.html  gate 3, transmission: who plans new lines (the map)
    dist/wind/index.html          gate 4, military radar review: wind, tracked nationally
    dist/stuck/index.html         projects stuck between gates: grid-ready, waiting on BLM
    dist/solar/, dist/grid/       redirects from the old pages (their figures.json and data files stay)

The solar page reads snapshots/<date>/ (see "Public page" in README.md): every
file is checked against SHA256SUMS, then the figures are computed from
s1402_blm.json and the project / agency_action CSVs. Every number a page shows
is in a figures.json beside its page, in overview/ for the front door.
The root figures.json is the solar figures again, byte for byte as before v2;
permit/figures.json (and the old solar/figures.json) is the same plus a case study under "esmeralda_7".

Run:
    python site/build.py                        # newest snapshot
    python site/build.py --snapshot snapshots/2026-11-19 --linkedin https://...
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

ROOT = Path(__file__).resolve().parent.parent
SITE = Path(__file__).resolve().parent
TEMPLATES = SITE / "templates"
# (page key, nav label, path from the site root)
GRID_OUT = ROOT / "analysis" / "place_transmission" / "out"  # written by analysis.place_transmission.build_grid
NAV = [("overview", "Overview", ""), ("permit", "1 Land permit", "permit/"), ("queue", "2 Grid connection", "queue/"),
       ("transmission", "3 Transmission", "transmission/"), ("wind", "4 Radar review: wind", "wind/"),
       ("stuck", "Stuck projects", "stuck/")]
# The pre-BAAJA baseline page is built by its own function; link it once it exists.
if (SITE / "templates" / "baseline.html").exists():
    NAV.append(("baseline", "Baseline (Nov 17, 2026)", "baseline/"))
# Old pages: where each old section anchor now lives. The old URLs become redirect stubs.
MOVED = {
    "solar": ("permit/", {}),
    "grid": ("transmission/", {"baaja-gate2": "queue/#baaja", "baaja": "queue/#baaja"}),
}
STUCK_FILE = ROOT / "analysis" / "stuck" / "grid_ready_confirmed.csv"  # from the match-confirmation pass, Dec 8, 2026
BENCH_FILE = ROOT / "analysis" / "queue_benchmark" / "out" / "benchmark.json"  # analysis/queue_benchmark/build_benchmark.py
WIND_DIR = ROOT / "analysis" / "wind"  # gate 4: dod_reports.csv and plaintiff_projects.csv typed in from court filings; out/ from build_wind.py
GLOSSARY_FILE = SITE / "glossary.yml"  # plain definitions; each page links a term's first use to it
FIRST_YEAR = 2016
TIMING_LAST_FILING_YEAR = 2023  # every filing through 2023 has had > 34 months

# Same groups, in the same order, as analysis/s1402_blm.py GROUPS.
GROUPS = [
    ("solar", "Solar", lambda p, a: p == "solar"),
    ("onshore_wind", "Onshore wind", lambda p, a: p == "onshore_wind"),
    ("geothermal", "Geothermal leases", lambda p, a: p == "geothermal"),
    ("transmission (EA/EIS)", "Electric transmission, EA/EIS reviews", lambda p, a: p == "electric_transmission" and a["is_major"] == "t"),
    ("oil/gas pipeline (EA/EIS)", "Oil and gas pipelines, EA/EIS reviews", lambda p, a: p == "oil_gas_pipeline" and a["is_major"] == "t"),
    ("transmission (all)", "All power-line rights-of-way", lambda p, a: p == "electric_transmission"),
]
GROUP_NOTES = {
    "onshore_wind": "1 to 5 filings a year: too few to read as a trend.",
    "geothermal": "Lease decisions, which come before (and are not) a power plant's permits.",
    "transmission (all)": "BLM records can't separate transmission from distribution lines; most of these are small lines.",
}


# ---------------------------------------------------------------- snapshot

def verify(snapshot: Path) -> dict[str, str]:
    sums = {}
    for line in (snapshot / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        actual = hashlib.sha256((snapshot / name).read_bytes()).hexdigest()
        if actual != digest:
            sys.exit(f"{snapshot.name}/{name}: checksum mismatch; the files have changed since SHA256SUMS was written")
        sums[name] = digest
    return sums


def to_date(value: str) -> date | None:
    return date.fromisoformat(value) if value else None


def load_rows(snapshot: Path, as_of: date) -> dict[str, dict]:
    """BLM agency_action rows per group, with analysis/s1402_blm.py's date filter."""
    types = {}
    with open(snapshot / "project.csv", newline="") as f:
        for p in csv.DictReader(f):
            types[p["id"]] = p["project_type"]
    groups = {key: {"rows": [], "dropped": 0} for key, _, _ in GROUPS}
    with open(snapshot / "agency_action.csv", newline="") as f:
        for a in csv.DictReader(f):
            if a["agency"] != "BLM":
                continue
            ptype = types[a["project_id"]]
            filed, decided = to_date(a["filed_date"]), to_date(a["decision_date"])
            row = {"filed": filed, "decided": decided, "outcome": a["outcome"], "tier": a["review_tier"]}
            bad = decided and (decided > as_of or (filed and decided < filed))
            for key, _, match in GROUPS:
                if match(ptype, a):
                    if bad:
                        groups[key]["dropped"] += 1
                    else:
                        groups[key]["rows"].append(row)
    return groups


# ---------------------------------------------------------------- figures

def share(n: int, d: int) -> float | None:
    return round(100 * n / d, 1) if d else None


def timing(rows: list[dict], as_of: date) -> dict:
    """Filings 2016 through TIMING_LAST_FILING_YEAR: how long they took."""
    cohort = [r for r in rows if r["filed"] and FIRST_YEAR <= r["filed"].year <= TIMING_LAST_FILING_YEAR]
    done = [r for r in cohort if r["outcome"] != "pending" and r["decided"]]
    days = [(r["decided"] - r["filed"]).days for r in done]
    within = lambda limit: sum(1 for d in days if d <= limit)  # noqa: E731
    pending = sum(1 for r in cohort if r["outcome"] == "pending")
    quart = statistics.quantiles(days, n=4) if len(days) >= 4 else None
    return {
        "filed": len(cohort),
        "within_12_months_pct": share(within(365), len(cohort)),
        "within_24_months_pct": share(within(730), len(cohort)),
        "pending_pct": share(pending, len(cohort)),
        "pending": pending,
        "decided": len(done),
        "median_months_to_decision": round(statistics.median(days) / 30.44, 1) if days else None,
        "quartile_months": [round(q / 30.44, 1) for q in (quart[0], quart[2])] if quart else None,
    }


def outcomes(by_year: dict) -> dict:
    """How decisions dated 2016 onward ended (from the §1402 table)."""
    tot = {k: sum(y[k] for y in by_year.values()) for k in ("approved", "denied", "withdrawn", "outcome_unclear")}
    n = sum(tot.values())
    return {"decisions": n, **{k: v for k, v in tot.items()}, **{f"{k}_pct": share(v, n) for k, v in tot.items()}}


def baseline_series(by_year: dict) -> dict[int, float | None]:
    """The introduced text's lookback: the previous 5 year ends, pooled, once all 5 exist."""
    out = {}
    for year in by_year:
        prev = [by_year[y] for y in range(year - 5, year) if y in by_year]
        if len(prev) == 5:
            out[year] = share(sum(p["overdue_at_year_end"] for p in prev), sum(p["open_at_year_end"] for p in prev))
    return out


def baseline_10_series(by_year: dict) -> dict[int, dict]:
    """The lookback in the Senate-passed text (S.Amdt. 6883 §1402, "the 10 most recent calendar years"): the previous 10 year ends, pooled.

    The data starts in FIRST_YEAR, so each year uses whichever of its previous 10 year ends
    exist (only the last year has all 10). Shown for the same years as the 5-year baseline.
    """
    out = {}
    for year in baseline_series(by_year):
        prev = [y for y in range(year - 10, year) if y in by_year and y >= FIRST_YEAR]
        out[year] = {
            "pct": share(sum(by_year[y]["overdue_at_year_end"] for y in prev), sum(by_year[y]["open_at_year_end"] for y in prev)),
            "first": min(prev),
            "last": max(prev),
            "years": len(prev),
        }
    return out


def compute(snapshot: Path) -> dict:
    s1402 = json.loads((snapshot / "s1402_blm.json").read_text())
    as_of = date.fromisoformat(s1402["as_of"])
    groups = load_rows(snapshot, as_of)
    out = {"as_of": s1402["as_of"], "snapshot": snapshot.name, "groups": []}
    for key, label, _ in GROUPS:
        t = s1402["types"][key]
        by_year = {int(y): v for y, v in t["by_year"].items()}
        cohorts = {int(y): v for y, v in t["filing_cohorts"].items()}
        rows = groups[key]["rows"]
        last_cohort = max(cohorts)
        cutoff = date(as_of.year - 1, as_of.month, as_of.day)
        out["groups"].append({
            "key": key,
            "label": label,
            "note": GROUP_NOTES.get(key),
            "cases": len(rows),
            "dropped_impossible_dates": groups[key]["dropped"],
            "without_filing_date": sum(1 for r in rows if not r["filed"]),
            "with_review_tier": sum(1 for r in rows if r["tier"]),
            "cohorts": [
                {"year": y, "filed": c["filed"], "within": c["decided_within_12_months"],
                 "pct": share(c["decided_within_12_months"], c["filed"])}
                for y, c in sorted(cohorts.items())
            ],
            # filings in the last cohort year that haven't yet had 12 months
            "last_cohort_short": sum(1 for r in rows if r["filed"] and r["filed"].year == last_cohort and r["filed"] > cutoff),
            "overdue": [
                {"year": y, "open": v["open_at_year_end"], "overdue": v["overdue_at_year_end"],
                 "pct": share(v["overdue_at_year_end"], v["open_at_year_end"])}
                for y, v in sorted(by_year.items())
            ],
            "baseline": baseline_series(by_year),
            "baseline_10": baseline_10_series(by_year),
            "timing": timing(rows, as_of),
            "outcomes": outcomes(by_year),
        })
    return out


STATUS_AGE_MONTHS = 36
STATUS_PERIODS = [("2016–19", 2016, 2019), ("2020–22", 2020, 2022), ("2023", 2023, 2023)]
STATUS_OUTCOMES = ["approved", "denied", "withdrawn", "outcome_unclear", "pending"]


def add_months(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(year, month, day)
        except ValueError:
            continue
    raise ValueError(d)


def solar_status_at_36(snapshot: Path, as_of: date) -> dict:
    """Every BLM solar application, as it stood 36 months after filing.

    Unlike the other figures, this keeps records whose decision is dated before
    the filing date: a decision on or before the 36-month mark counts, whatever
    its date. Only applications at least 36 months old on as_of qualify.
    """
    solar_projects = set()
    with open(snapshot / "project.csv", newline="") as f:
        for p in csv.DictReader(f):
            if p["project_type"] == "solar":
                solar_projects.add(p["id"])
    rows = []
    with open(snapshot / "agency_action.csv", newline="") as f:
        for a in csv.DictReader(f):
            if a["agency"] == "BLM" and a["project_id"] in solar_projects:
                rows.append({"serial": a["docket_number"], "filed": to_date(a["filed_date"]),
                             "decided": to_date(a["decision_date"]), "outcome": a["outcome"]})
    periods = []
    for label, first, last in STATUS_PERIODS:
        filed = [r for r in rows if r["filed"] and first <= r["filed"].year <= last]
        old_enough = [r for r in filed if add_months(r["filed"], STATUS_AGE_MONTHS) <= as_of]
        counts = dict.fromkeys(STATUS_OUTCOMES, 0)
        for r in old_enough:
            mark = add_months(r["filed"], STATUS_AGE_MONTHS)
            decided = r["outcome"] != "pending" and r["decided"] and r["decided"] <= mark
            counts[r["outcome"] if decided else "pending"] += 1
        n = len(old_enough)
        periods.append({
            "label": label, "first": first, "last": last,
            "applications": n, "filed_in_period": len(filed), "too_young": len(filed) - n,
            **counts, **{f"{k}_pct": share(v, n) for k, v in counts.items()},
        })
    cutoff = add_months(as_of, -STATUS_AGE_MONTHS)
    return {
        "age_months": STATUS_AGE_MONTHS,
        "filed_on_or_before": cutoff.isoformat(),
        "periods": periods,
        "decided_before_filing": sorted(r["serial"] for r in rows if r["filed"] and r["decided"] and r["decided"] < r["filed"]),
        "later_filings_not_shown": sum(1 for r in rows if r["filed"] and r["filed"] > cutoff),
        "without_filing_date": sum(1 for r in rows if not r["filed"]),
    }


def pooled(cohorts: list[dict], first: int, last: int) -> dict:
    sel = [c for c in cohorts if first <= c["year"] <= last]
    within, filed = sum(c["within"] for c in sel), sum(c["filed"] for c in sel)
    return {"first": first, "last": last, "within": within, "filed": filed, "pct": share(within, filed)}


# ---------------------------------------------------------------- case study: Esmeralda 7 (draft)
# Research and sources: docs/place-featured-leads.md. Only documented facts (BLM, Federal Register,
# NV Energy, MLRS) go here; press-only claims stay in the doc.

# (case serial, legacy serial, project name in BLM's Nov 6, 2023 release). Filing date, status, review
# tier and applicant come from the snapshot, not from here.
ESMERALDA_7_CASES = [
    ("NVNV105848463", "NVN-100222", "Lone Mountain Solar"),
    ("NVNV105848465", "NVN-100223", "Smoky Valley Solar"),
    ("NVNV105851658", "NVN-100358", "Nivloc Solar"),
    ("NVNV105851657", "NVN-100357", "Gold Dust Solar"),
    ("NVNV105851682", "NVN-100361", "Esmeralda Energy Center"),
    ("NVNV105852204", "NVN-100397", "Red Ridge 1"),
    ("NVNV105852205", "NVN-100398", "Red Ridge 2"),
]
ESMERALDA_7_RECORD = [
    # (date, event, source)
    ("2021-08-30", "BLM says the seven projects \"would be located in the vicinity of the Esmeralda Substation and the proposed "
     "525-kilovolt GreenLink West transmission line\"", "BLM news release, Aug 30, 2021"),
    ("2021-12-14", "BLM notifies each applicant of processing time", "MLRS case actions"),
    ("2022-07-27", "Two-year segregation of the project lands takes effect", "BLM news release, Jul 26, 2022"),
    ("2023-11-13", "Notice of intent for a resource management plan amendment and programmatic EIS", "Federal Register 2023-24884"),
    ("2024-07-26", "Draft programmatic EIS published", "Federal Register 2024-16280"),
    ("2024-09-09", "Greenlink West record of decision signed", "Federal Register 2024-20864"),
    ("2025-10-09", "BLM, \"in agreement with the project developers, cancelled the EIS process\"",
     "BLM ePlanning project page, DOI-BLM-NV-B000-2022-0002-RMP-EIS"),
    ("2026-03-04", "NV Energy gives Greenlink West an in-service date of May 2027", "NV Energy 2026 annual progress report to WECC"),
]
ESMERALDA_7_SOURCES = {
    "blm_2021_release": "https://www.blm.gov/press-release/blm-host-virtual-public-meetings-proposed-solar-projects-near-esmeralda-substation",
    "blm_2023_release": "https://www.blm.gov/press-release/blm-seeks-public-comment-proposed-esmeralda-7-solar-projects-nevada",
    "eplanning": "https://eplanning.blm.gov/eplanning-ui/project/2020804/510",
    "nv_energy_2026_progress_report": "https://www.wecc.org/sites/default/files/documents/progress_report/2026/NVE%202026%20APR.pdf",
}
ESMERALDA_7_PEIS = {
    "document": "BLM, Esmeralda 7 Solar Project draft programmatic EIS, July 2024 (DOI-BLM-NV-B000-2022-0002-RMP-EIS)",
    "alternative_dismissed": "Substation Capacity",
    "quote": "The BLM has no discretion over power purchase agreements and cannot assume which projects will be able to "
             "tie into the substation for the Greenlink West transmission line.",
}


def esmeralda_7(snapshot: Path, as_of: date) -> dict:
    """The seven Esmeralda 7 filings as the snapshot records them, on the solar page's §1402 measure."""
    serials = {s for s, _, _ in ESMERALDA_7_CASES}
    applicants = {}
    with open(snapshot / "project.csv", newline="") as f:
        for p in csv.DictReader(f):
            applicants[p["id"]] = p["applicant"]
    found = {}
    with open(snapshot / "agency_action.csv", newline="") as f:
        for a in csv.DictReader(f):
            if a["agency"] == "BLM" and a["docket_number"] in serials:
                found[a["docket_number"]] = a | {"applicant": applicants[a["project_id"]]}
    missing = serials - found.keys()
    if missing:
        sys.exit(f"Esmeralda 7: cases not in {snapshot.name}: {sorted(missing)}")
    cases = []
    for serial, legacy, name in ESMERALDA_7_CASES:
        a = found[serial]
        filed = date.fromisoformat(a["filed_date"])
        # Same deadline as analysis/s1402_blm.py: 1 year, or 2 for an EIS, then more than 60 days past it.
        years = 2 if a["review_tier"] == "eis" else 1
        overdue_from = add_months(filed, 12 * years) + timedelta(days=61)
        cases.append({
            "serial": serial, "legacy_serial": legacy, "project": name, "applicant": a["applicant"],
            "filed": filed.isoformat(), "outcome": a["outcome"], "review_tier": a["review_tier"] or None,
            "overdue_from": overdue_from.isoformat(),
            "overdue_from_if_eis": (add_months(filed, 24) + timedelta(days=61)).isoformat(),
            "source_url": a["source_url"],
        })
    return {
        "as_of": as_of.isoformat(),
        "status": "draft",
        "cases": cases,
        "filed_first": min(c["filed"] for c in cases),
        "filed_last": max(c["filed"] for c in cases),
        "pending": sum(1 for c in cases if c["outcome"] == "pending"),
        "with_review_tier": sum(1 for c in cases if c["review_tier"]),
        "overdue_years": sorted({c["overdue_from"][:4] for c in cases}),
        "overdue_years_if_eis": sorted({c["overdue_from_if_eis"][:4] for c in cases}),
        "overdue_on_as_of": sum(1 for c in cases if c["outcome"] == "pending" and date.fromisoformat(c["overdue_from"]) <= as_of),
        "record": [{"date": d, "event": e, "source": s} for d, e, s in ESMERALDA_7_RECORD],
        "draft_peis": ESMERALDA_7_PEIS,
        "sources": ESMERALDA_7_SOURCES,
        "research": "docs/place-featured-leads.md",
    }


# ---------------------------------------------------------------- stuck between gates

STUCK_PUBLIC = ("cse_nr", "public_project_name", "applicant", "developer_parent", "county", "state", "blm_acres", "utility",
                "queue_id", "queue_mw", "ia_status", "filed", "months_pending_at_snapshot", "blm_status_now", "basis",
                "evidence_url", "blm_source_url")


def load_benchmark(path: Path = BENCH_FILE) -> dict:
    """The national queue benchmark and storage figures. The queue page's copy names the regions that build the
    smallest share of what they queue, so stop if the data no longer says so."""
    b = json.loads(path.read_text(encoding="utf-8"))
    lowest = [r["key"] for r in sorted(b["regions"], key=lambda r: r["built_pct"])[:3]]
    if sorted(lowest) != sorted(["southwest", "CAISO", "West"]):
        sys.exit(f"{path.name}: the three lowest built shares are now {lowest}; update the copy in queue.html")
    b["by_key"] = {r["key"]: r for r in b["regions"]} | {"us": b["us"]}
    return b


def stuck_figures(path: Path = STUCK_FILE, bench: dict | None = None) -> dict:
    """Long-pending BLM solar cases checked against interconnection queues. Only confirmed matches are named;
    plausible and ruled-out cases are counted. A plausible match rests on county, utility and size alone."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by = {k: [r for r in rows if r["match_status"] == k] for k in ("confirmed", "plausible", "rejected")}
    if len(rows) != sum(len(v) for v in by.values()):
        sys.exit(f"{path.name}: a row has a match_status other than confirmed, plausible or rejected")
    confirmed = sorted(by["confirmed"], key=lambda r: -int(r["months_pending_at_snapshot"]))
    months = [int(r["months_pending_at_snapshot"]) for r in confirmed]
    def states(rs):
        out = {}
        for r in rs:
            out[r["state"]] = out.get(r["state"], 0) + 1
        return dict(sorted(out.items(), key=lambda kv: -kv[1]))
    # Ruled out because BLM already decided (or finished its review of) the case: Elisabeth, Mosey, Purple Sage.
    decided = [r for r in by["rejected"] if any(w in r["blm_status_now"] for w in ("DECIDED", "APPROVED", "Final EIS"))]
    # Battery MW of each confirmed project's queue request, from Berkeley Lab's queue data (benchmark.json).
    batteries = (bench or load_benchmark())["stuck_batteries"]
    missing = [r["queue_id"] for r in confirmed if r["queue_id"] not in batteries]
    if missing:
        sys.exit(f"benchmark.json has no battery figures for {missing}; rerun analysis/queue_benchmark/build_benchmark.py")
    battery_mw = sum(batteries[r["queue_id"]]["battery_mw"] for r in confirmed)
    return {
        "as_of": "2026-11-17",
        "checked": "2026-12-08",
        "screen": "BLM solar right-of-way applications pending more than 36 months at the snapshot date, matched to "
                  "active interconnection requests with an executed or pending agreement (Berkeley Lab, Queued Up: 2026 "
                  "Edition), then checked one by one against public queue reports, state filings and developer records",
        "screened": len(rows),
        "confirmed_n": len(by["confirmed"]),
        "plausible_n": len(by["plausible"]),
        "rejected_n": len(by["rejected"]),
        "rejected_already_decided_n": len(decided),
        "confirmed_mw": round(sum(float(r["queue_mw"]) for r in confirmed)),
        "confirmed_gw": round(sum(float(r["queue_mw"]) for r in confirmed) / 1000, 1),
        "confirmed_battery_mw": round(battery_mw),
        "confirmed_battery_gw": round(battery_mw / 1000, 1),
        "confirmed_with_battery_n": sum(batteries[r["queue_id"]]["battery_mw"] > 0 for r in confirmed),
        "confirmed_months_min": min(months),
        "confirmed_months_max": max(months),
        "confirmed_states": states(confirmed),
        "plausible_states": states(by["plausible"]),
        "confirmed": [{k: r[k] for k in STUCK_PUBLIC}
                      | {"ia_executed": re.search(r"IA executed (\d{4}-\d{2}-\d{2})", r["ia_status"]).group(1),
                         "developer": (r["developer_parent"] or r["applicant"]).split(";")[0].split(" (")[0],
                         "battery_mw": batteries[r["queue_id"]]["battery_mw"]}
                      for r in confirmed],
        "note": "Calypso: BLM has two cases, Calypso I and II; only one holds queue request 1636 (Calypso Solar 2's request "
                "2256 is withdrawn). The row is listed under Calypso I.",
        "method": "docs/place-grid-ready-pending.md",
    }


# ---------------------------------------------------------------- gate 4: wind and the military radar review

WIND_CASE = {
    "name": "Renewable Northwest v. Hegseth",
    "court": "U.S. District Court for the District of Oregon",
    "docket": "3:26-cv-01092",
    "filed": "2026-05-31",
    "injunction": "2026-08-06",
    "docket_url": "https://www.courtlistener.com/docket/73419573/renewable-northwest-v-peter-b-hegseth/",
    "complaint": "First Amended Complaint (ECF 36), filed 2026-06-22",
    "complaint_url": "https://www.courthousenews.com/wp-content/uploads/2026/08/wind-energy-hegseth-amended-complaint.pdf",
    "complaint_affected": "at least 125 utility-scale wind energy projects across 25 states (para. 18)",
    "staff": 8,  # Second Marks Declaration (ECF 160-1) para. t: decisions rest with 8 federal civilian employees
    "avg_days_to_agreement": 491,  # ibid. para. r: 2012-2025 average, OE/AAA notification to executed mitigation agreement
    "agreements_since_2012": 185,  # ibid. para. r
    "agreements_per_year_typical": 13,
    "agreements_per_year_recent": 30,
    "staff_source": "Second Declaration of Dale R. Marks (ECF 160-1), paras. r and t, filed 2026-11-03",
    "news": [
        {"title": "Pentagon moves forward on 33 wind farm agreements it had held up", "publisher": "Reuters, via WTBX", "date": "2026-12-07",
         "url": "https://wtbx.com/2026/12/07/pentagon-moves-forward-on-33-wind-farm-agreements-it-had-held-up/"},
        {"title": "Around 400 onshore wind projects await DoD action, official says in court", "publisher": "Utility Dive", "date": "2026-11-12",
         "url": "https://www.utilitydive.com/news/around-400-onshore-wind-projects-await-dod-action-official-says-in-court/874521/"},
    ],
}
# The five review stages the court's injunction (ECF 125 at 35-36) asks DoD to report on, in the order a project moves.
DOD_STAGES = [
    ("cat5_preliminary_review", 5, "Preliminary review", "DoD screens the project and either clears it (a Finding of No Impact) or issues a notice of presumed risk."),
    ("cat4_presumed_risk_awaiting_mrt", 4, "Risk found, waiting for talks", "A notice of presumed risk was issued; the first meeting with the military's mitigation team has not happened."),
    ("cat3_mrt_in_progress", 3, "Mitigation talks under way", "The developer and the mitigation team are negotiating. The rules give 90 days unless the developer agrees to an extension."),
    ("cat2_awaiting_draft_ma", 2, "Talks done, waiting for a draft agreement", "No rule says when DoD must send the draft."),
    ("cat1_awaiting_countersignature", 1, "Developer signed, waiting for DoD's signature", "No rule says when DoD must sign."),
]
DOD_STAGE_PLAIN = {"awaiting_countersignature": "Signed by the developer, waiting for DoD's signature",
                   "awaiting_draft": "Talks done, waiting for DoD's draft agreement",
                   "mrt_frozen": "Mitigation talks frozen"}
WIND_MATCH_PLAIN = {"named": "Named in the grid operator's queue", "state_filing": "Tied by a state siting filing",
                    "possible": "Possible match by county and size, not confirmed", "not_found": "No match found",
                    "not_checked": "Not checked: the complaint gives no location"}


def _num(v: str) -> int | None:
    return int(v) if v.strip() else None


def wind_figures(fig: dict) -> dict:
    """Gate 4 and the national wind picture. DoD's review counts come from its court filings (approximate, as filed);
    the named projects from the plaintiffs' complaint; queue figures from analysis/wind/out (Berkeley Lab)."""
    verify(WIND_DIR / "out")
    queue = json.loads((WIND_DIR / "out" / "queue_wind.json").read_text())
    with open(WIND_DIR / "dod_reports.csv", newline="", encoding="utf-8") as f:
        reports = list(csv.DictReader(f))
    with open(WIND_DIR / "plaintiff_projects.csv", newline="", encoding="utf-8") as f:
        projects = list(csv.DictReader(f))
    for r in projects:
        if r["dod_stage_at_complaint"] not in DOD_STAGE_PLAIN or r["queue_match"] not in WIND_MATCH_PLAIN:
            sys.exit(f"plaintiff_projects.csv: {r['project']} has an unknown stage or match value")
    before, after = reports[0], reports[-1]
    stages = []
    for key, n, label, note in DOD_STAGES:
        stages.append({"key": key, "category": n, "label": label, "note": note,
                       "before": _num(before[key]), "after": _num(after[key])})
    signed = [r for r in projects if r["dod_stage_at_complaint"] == "awaiting_countersignature"]
    waiting = [r for r in projects if r["dod_stage_at_complaint"] != "awaiting_countersignature"]
    mw = lambda rs: round(sum(float(r["mw"]) for r in rs if r["mw"]))  # noqa: E731
    tied = [r for r in projects if r["queue_match"] in ("named", "state_filing")]
    public = []
    for r in sorted(projects, key=lambda r: (r["dod_stage_at_complaint"] == "awaiting_countersignature", -float(r["mw"] or 0))):
        row = {k: r[k] for k in ("project", "plaintiff", "state", "location", "mw", "complaint_para", "dod_stage_at_complaint", "queue_match")}
        row["dod_stage"] = DOD_STAGE_PLAIN[r["dod_stage_at_complaint"]]
        row["queue"] = WIND_MATCH_PLAIN[r["queue_match"]]
        if r["queue_match"] in ("named", "state_filing"):  # only tied matches carry a queue id; possible ones are counted
            row |= {k: r[k] for k in ("queue_id", "queue_region", "queue_mw", "ia_status", "match_basis", "evidence_url")}
        public.append(row)
    blm = next(g for g in fig["groups"] if g["key"] == "onshore_wind")
    return {
        "case": WIND_CASE,
        "reports": reports,
        "before_date": before["report_date"],
        "after_date": after["report_date"],
        "stages": stages,
        "total_before": _num(before["total_in_review"]),
        "total_after": _num(after["total_in_review"]),
        "cleared_no_impact_latest": _num(after["cat5_cleared_no_impact_in_period"]),
        "countersigned_latest": _num(before["cat1_awaiting_countersignature"]),
        "past_deadline_latest": _num(after["cat3_past_deadline"]) + _num(after["cat4_past_deadline"]),
        "named": {
            "n": len(projects), "mw_stated": mw(projects), "with_mw": sum(1 for r in projects if r["mw"]),
            "signed_n": len(signed), "signed_mw": mw(signed),
            "waiting_n": len(waiting), "waiting_mw": mw(waiting),
            "waiting_names": [r["project"] for r in sorted(waiting, key=lambda r: -float(r["mw"] or 0))],
            "tied_n": len(tied),
            "possible_n": sum(1 for r in projects if r["queue_match"] == "possible"),
            "not_found_n": sum(1 for r in projects if r["queue_match"] == "not_found"),
            "not_checked_n": sum(1 for r in projects if r["queue_match"] == "not_checked"),
            "grid_ready_waiting": [r["project"] for r in waiting if r["queue_match"] in ("named", "state_filing") and r["ia_status"] == "IA Executed"],
            "projects": public,
            "checked": "2026-12-08",
        },
        "queue": queue,
        "blm": {"as_of": fig["as_of"], "cases": blm["cases"], "overdue_2026": blm["overdue"][-1], "baseline_10_2026": blm["baseline_10"][2026],
                "median_months_to_decision": blm["timing"]["median_months_to_decision"], "note": blm["note"],
                "source": "permit/figures.json, groups[key=onshore_wind]"},
    }


# ---------------------------------------------------------------- front door

BILL = {
    "name": "Bipartisan American Affordability and Jobs Act of 2026 (BAAJA)",
    "vehicle": "H.R. 2347",
    "senate_amendment": "S.Amdt. 6883",
    "introduced_as": "S. 5653",
    "transmission_sections": "§2101 (FERC siting, amending Federal Power Act §216) and §2103 (planning and cost allocation, new FPA §225)",
    "passed_senate": "2026-11-19",
    "senate_vote": "62–33",
    "latest_action": "2026-11-24: message on Senate action sent to the House",
    "status": "Law",
    "signed": "2026-12-03",
    "enacted_text": "H.R. 2347, Enrolled Bill (ENR)",
    "enacted_text_url": "https://www.govinfo.gov/content/pkg/BILLS-119hr2347enr/html/BILLS-119hr2347enr.htm",
    "enacted_checked": "2026-12-07",
    # §1402 as enacted (checked against the enrolled text Dec 7, 2026): first dates a claim can be filed.
    "s1402_first_claims": "2027-06-01",
    "s1402_first_claims_eis": "2027-09-09",
    "s1402_lookback_years": 10,
    "status_checked": "2026-12-07",
    "status_url": "https://www.congress.gov/bill/119th-congress/house-bill/2347/all-actions",
    "amendment_text_url": "https://www.congress.gov/amendment/119th-congress/senate-amendment/6883/text",
    "introduced_text_url": "https://www.congress.gov/bill/119th-congress/senate-bill/5653/text",
}
# Gate 2 (grid connection): the interconnection sections, compared between S. 5653 as introduced and the text
# the Senate passed. congress.gov's S.Amdt. 6883 text page shows only SA 6884, so the passed text was read in the
# engrossed Senate amendment to H.R. 2347 (EAS, Nov 19, 2026) on govinfo. Checked 2026-11-27. All three survive.
BILL_GATE_2 = {
    "checked": "2026-11-27",
    "passed_text": "H.R. 2347, Engrossed Amendment Senate (EAS), November 19, 2026",
    "passed_text_url": "https://www.govinfo.gov/content/pkg/BILLS-119hr2347eas/html/BILLS-119hr2347eas.htm",
    "introduced_text_url": "https://www.govinfo.gov/content/pkg/BILLS-119s5653is/html/BILLS-119s5653is.htm",
    "sections": [
        {"section": 2106, "title": "Consolidated planning process", "fpa_section_passed": 228, "fpa_section_introduced": 318,
         "applies_to_passed": "each Transmission Organization (FPA §3(29): RTOs, ISOs and other FERC-approved transmission organizations)",
         "applies_to_introduced": "each transmission planning region (as defined in §225(a))",
         "rule_due_months": 18, "filing_due_years": 2, "cycle_years": 2,
         "provisions": ["planned interconnection locations for generation and storage, each with an upfront, fixed, "
                        "subregional, per-megawatt fee",
                        "a study process with a single decision point",
                        "meaningful and nonrefundable financial security",
                        "withdrawal penalties, after total interconnection costs are given to the customer, "
                        "sufficient to deter speculative projects"],
         "quote": "withdrawal penalties after the determination of total costs of interconnection and any limitations "
                  "from contingencies are provided to the customer that are sufficient to deter speculative projects",
         "savings": "FERC may find current processes, or comparable ones, compliant (§228(d))",
         "changed": "introduced applied to planning regions as new FPA §318; passed applies to Transmission Organizations as "
                    "new FPA §228, adds storage and transmission-service requests, fee is subregional (was zonal cost), "
                    "penalties apply after total costs are provided, adds a savings provision"},
        {"section": 2110, "title": "Expediting generator interconnection queues", "rulemaking_due_years": 1, "repeat_years": 4,
         "applies_to_passed": "public utility transmission providers, via FERC's pro forma Large Generator Interconnection Procedures",
         "provisions": ["share and use computing technologies, including artificial intelligence, machine learning and "
                        "automation, to expedite interconnection study results"],
         "changed": "repeat rulemaking: introduced 'reopen', passed 'initiate and finalize', at least every 4 years"},
        {"section": 2111, "title": "Grid data access", "fpa_section_passed": 233, "fpa_section_introduced": 232,
         "data_request_days": 15, "rule_due_years": 1,
         "applies_to_passed": "transmission providers (public utilities, RTOs, ISOs, others with an open access tariff, or "
                              "an entity legally responsible for a covered study), excluding exempt transmitting utilities "
                              "that do not opt in",
         "provisions": ["keep the grid data needed for interconnection studies",
                        "may request it from any owner, user or operator of the bulk-power system, who must provide it "
                        "within 15 days"],
         "changed": "new FPA §233 (was §232); covered studies also include planning studies under §§224-229 and 232; "
                    "penalties under §316A"},
    ],
}
# SPP already runs a consolidated process: FERC accepted it before the bill. Order cited from NEPOOL counsel's
# memo (Mar 25, 2026) and SPP's release (Mar 16, 2026); FERC's eLibrary copy needs a browser session.
SPP_CPP = {
    "name": "SPP Consolidated Planning Process",
    "what": "merges SPP's regional transmission planning with its generator interconnection studies",
    "accepted": "2026-03-13",
    "effective": "2026-03-01",
    "citation": "Southwest Power Pool, Inc., 194 FERC ¶ 61,192 (2026)",
    "docket": "ER26-414",
    "spp_release_url": "https://spp.org/news-list/ferc-approves-spp-s-groundbreaking-transmission-planning-proposal/",
    "order_url": "https://elibrary.ferc.gov/eLibrary/filedownload?fileid=2C7F37C2-F6F0-C962-88BE-9CE9B7A00000",
    "citation_source": "https://www.iso-ne.com/static-assets/documents/100033/nepool_counsel_memo_ferc_order_accepting_spp_consolidated_planning_proposal.pdf",
    "rto_west_requests": "not confirmed: SPP's 2024 filings (ER24-2184/2185) said it would work to move expansion members' "
                         "requests into its process from the April 1, 2026 effective date, possibly processing East and "
                         "West separately; no SPP document found that says what happened",
}
GRID_BILL = {
    "section": "§2103: new Federal Power Act §225 (planning), in S. 5653 as introduced and in S.Amdt. 6883 as passed by the Senate",
    "checked": "2026-11-26",
    "introduced_text_url": BILL["introduced_text_url"],
    "amendment_text_url": BILL["amendment_text_url"],
    "s225_b_2_changed": False,
    "s225_a_3_changed": "S.Amdt. 6883 adds cooperatives with Rural Electrification Act financing (any size) and agencies, "
                        "instrumentalities and wholly owned corporations of exempt entities",
    "exempt_mwh_threshold": 4000000,
    "s225_g_2": "an exempt transmitting utility that owns, controls or operates facilities described in (g)(1) must provide "
                "transmission service over them under FPA §211A; identical in both texts. (g)(1) differs: introduced, facilities "
                "'constructed or modified as a result of this section'; passed, facilities 'selected in a regional or joint "
                "interregional transmission plan for the purposes of cost allocation'",
    "tri_state_rea_financing": {
        "finding": "not confirmed: no Rural Utilities Service loans listed; signed USDA New ERA award commitment letters, "
                   "disbursement not assured",
        "source": "https://www.sec.gov/Archives/edgar/data/1637880/000163788026000052/tris-20260930.htm",
        "filing": "Form 10-Q for the quarter ended 2026-09-30, filed 2026-11-06",
        "classification": "not exempt (s225 = region); planned by SPP either way",
    },
}
OUTSIDE = {
    "ifp": {
        "title": "How the Permitting Deal Works", "publisher": "Institute for Progress", "date": "2026-10-12",
        "url": "https://ifp.org/how-the-permitting-deal-works/",
    },
    "cgep": {
        "title": "What the Bipartisan American Affordability and Jobs Act Means for the U.S. Energy System",
        "publisher": "Columbia University Center on Global Energy Policy", "date": "2026-10-27",
        "url": "https://www.energypolicy.columbia.edu/publications/what-the-bipartisan-american-affordability-and-jobs-act-means-for-the-u-s-energy-system/",
        # CGEP's own words: "Some estimates suggest that, by 2035, transmission and interconnection reforms
        # similar to those in the bill could enable ..." relative to a business-as-usual scenario.
        "estimate": {"year": 2035, "wind_solar_storage_gw": 100, "interregional_transmission_gw": 38,
                     "baseline": "business-as-usual scenario", "kind": "modeled estimates cited by CGEP, not a forecast of the bill"},
    },
}


def _headline(g: dict, from_grid: str) -> dict:
    c = g["completion"]
    return {
        "states": g["states"],
        "active_gw": {"value": g["active_gw"], "source": from_grid},
        "active_requests": {"value": g["active_requests"], "source": from_grid},
        "ia_executed_gw": {"value": g["ia_executed_gw"], "source": from_grid},
        "ia_executed_pct": {"value": g["ia_executed_pct"], "source": from_grid},
        "completion_cohort": c["cohort"],
        "completion_pct": {
            "southwest": {"value": c["southwest"]["pct"], "source": from_grid},
            "ercot": {"value": c["ercot"]["pct"], "source": from_grid},
            "us": {"value": c["us"]["pct"], "source": from_grid},
        },
    }


def overview_figures(grid: dict, solar_lead: dict | None = None, stuck: dict | None = None) -> dict:
    """Every number on the front door, each with where it comes from. The page shows the five
    states; the earlier four-state figures stay citable under four_state."""
    from_grid = "grid/figures.json (Lawrence Berkeley National Laboratory and GridTracker, Queued Up: 2026 Edition, data through 2025)"
    return {
        "queue_as_of": grid["queue_as_of"],
        "queue_source": {"name": grid["source"]["queue"], "url": grid["source"]["queue_url"], "license": "CC BY 4.0"},
        **_headline(grid, from_grid),
        "four_state": {"label": grid["four_state"]["label"], **_headline(grid["four_state"], from_grid + ", four_state")},
        "bill": BILL,
        "outside_sources": OUTSIDE,
        **({"gate_1": {"overdue_2026": solar_lead["overdue_2026"], "overdue_after_deadline_days": 60, "source": "permit/figures.json, solar_lead.overdue_2026"}}
           if solar_lead else {}),
        "gate_3": {"exempt_gw": grid["regions"][4]["gw"], "exempt_providers": [p["short"] for p in grid["regions"][4]["providers"]],
                   "outside_any_region_gw": grid["outside_any_region_gw"], "source": from_grid},
        **({"stuck": {k: v for k, v in stuck.items() if k not in ("confirmed", "screen", "note", "method")},
            "stuck_names": [r["public_project_name"].split(" (")[0] for r in stuck["confirmed"]]} if stuck else {}),
    }


# ---------------------------------------------------------------- chart HTML

def fmt_pct(v: float | None, digits: int = 0) -> str:
    return "—" if v is None else f"{v:.{digits}f}%"


def column_chart(points: list[dict], label: str, *, height: int = 240, show_n: bool = True,
                 sparse_x: bool = False, mark_last: bool = False) -> Markup:
    """Single-series columns on a 0-100% scale, laid out in CSS so text stays legible at any width."""
    ticks = [0, 25, 50, 75, 100] if height >= 200 else [0, 50, 100]
    grid = "".join(f'<div class="grid" style="bottom:{t}%"><span>{t}%</span></div>' for t in ticks)
    cols, xs = [], []
    for i, p in enumerate(points):
        last = mark_last and i == len(points) - 1
        tip = f"Filed {p['year']}: {fmt_pct(p['pct'], 1)} decided within 12 months ({p['within']} of {p['filed']})"
        if last:
            tip += ". Some of these filings have not yet had 12 months."
        bar = f'<div class="bar" style="height:{p["pct"] or 0}%"></div>' if p["pct"] else '<div class="bar zero"></div>'
        cols.append(f'<div class="col" tabindex="0" role="img" aria-label="{escape(tip)}" data-tip="{escape(tip)}">{bar}</div>')
        show = not sparse_x or i in (0, len(points) - 1)
        star = "*" if last else ""
        year = f'<span class="yl">{p["year"]}{star}</span><span class="ys">\u2019{p["year"] % 100:02d}{star}</span>' if show else ""
        n = f'<span class="n"><span class="np">n=</span>{p["filed"]}</span>' if show_n else ""
        xs.append(f'<div class="x">{year}{n}</div>')
    return Markup(
        f'<div class="cchart" style="--plot-h:{height}px" aria-label="{escape(label)}">'
        f'<div class="plot">{grid}<div class="cols">{"".join(cols)}</div></div>'
        f'<div class="xaxis">{"".join(xs)}</div></div>'
    )


def line_chart(group: dict) -> Markup:
    """Overdue share of the open queue at year end, with the 5- and 10-year pooled baselines."""
    pts = group["overdue"]
    years = [p["year"] for p in pts]
    xpos = lambda y: 100 * (years.index(y) + 0.5) / len(years)  # noqa: E731
    obs = [(xpos(p["year"]), p["pct"]) for p in pts if p["pct"] is not None]
    base = [(xpos(y), v) for y, v in group["baseline"].items() if v is not None]
    base10 = [(xpos(y), b["pct"]) for y, b in group["baseline_10"].items() if b["pct"] is not None]
    poly = lambda pp: " ".join(f"{x:.2f},{100 - v:.2f}" for x, v in pp)  # noqa: E731
    grid = "".join(f'<div class="grid" style="bottom:{t}%"><span>{t}%</span></div>' for t in (0, 25, 50, 75, 100))
    svg = (
        '<svg class="lines" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'
        f'<polyline class="s3" points="{poly(base10)}"/><polyline class="s2" points="{poly(base)}"/>'
        f'<polyline class="s1" points="{poly(obs)}"/></svg>'
    )
    dots = []
    for p in pts:
        y = p["year"]
        b = group["baseline"].get(y)
        b10 = group["baseline_10"].get(y)
        when = "Nov 17" if y == years[-1] else "year end"
        tip = f"{y} ({when}): {fmt_pct(p['pct'], 1)} of {p['open']} open applications overdue"
        if b is not None:
            tip += f"; 5-year baseline {fmt_pct(b, 1)} (pooled {y - 5}–{y - 1})"
        if b10 is not None:
            tip += f"; 10-year baseline {fmt_pct(b10['pct'], 1)} (pooled {b10['first']}–{b10['last']}, {b10['years']} years)"
        dots.append(f'<div class="hit" style="left:{xpos(y):.2f}%" tabindex="0" role="img" aria-label="{escape(tip)}" data-tip="{escape(tip)}"></div>')
        dots.append(f'<span class="dot s1" style="left:{xpos(y):.2f}%;bottom:{p["pct"]}%"></span>')
        if b is not None:
            dots.append(f'<span class="dot s2" style="left:{xpos(y):.2f}%;bottom:{b}%"></span>')
        if b10 is not None and b10["pct"] is not None:
            dots.append(f'<span class="dot s3" style="left:{xpos(y):.2f}%;bottom:{b10["pct"]}%"></span>')
    last, lb, lb10 = pts[-1], group["baseline"][years[-1]], group["baseline_10"][years[-1]]["pct"]
    # The two baselines end about a point apart: label the upper one above its dot, the lower one below.
    (hi, hi_name), (lo, lo_name) = sorted([(lb, "5-yr"), (lb10, "10-yr")], reverse=True)
    x_end = f"{xpos(years[-1]):.2f}%"
    labels = (
        f'<span class="endlabel" style="left:{x_end};bottom:{last["pct"]}%">{fmt_pct(last["pct"])}</span>'
        f'<span class="endlabel base" style="left:{x_end};bottom:{hi}%">{hi_name} {fmt_pct(hi)}</span>'
        f'<span class="endlabel base below" style="left:{x_end};bottom:{lo}%">{lo_name} {fmt_pct(lo)}</span>'
    )
    xs = "".join(f'<div class="x">{y}{"*" if y == years[-1] else ""}</div>' for y in years)
    return Markup(
        f'<div class="lchart" style="--plot-h:240px"><div class="plot">{grid}{svg}{"".join(dots)}{labels}</div>'
        f'<div class="xaxis">{xs}</div></div>'
    )


# ---------------------------------------------------------------- the path to power

# The spine every page hangs on: the gates a proposed power plant has to clear. They run in parallel, and a
# project can fail at any of them. Drawn by templates/path.html; listed in overview/figures.json. Draft copy.
PATH_GATES = [
    {"n": 1, "name": "Land permit", "measured": "measures", "bill": "BAAJA: deadlines", "bill_sections": "BAAJA §1402", "href": "permit/", "page": "Land permit",
     "wide": "Permission to use the site. BLM decides on federal land.",
     "sub": ["Permission to use the site.", "BLM decides on federal land."]},
    {"n": 2, "name": "Grid connection", "measured": "measures", "bill": "BAAJA: queue rules", "bill_sections": "BAAJA §2106, §2110 and §2111", "href": "queue/", "page": "Grid connection",
     "wide": "The utility or grid operator studies it and signs an agreement.",
     "sub": ["The utility or grid operator studies", "the project and signs an agreement."]},
    {"n": 3, "name": "Transmission", "measured": "maps", "bill": "BAAJA: joint planning", "bill_sections": "BAAJA §225", "href": "transmission/", "page": "Transmission",
     "wide": "When the grid is full, new transmission lines are needed.",
     "sub": ["When the grid is full, new", "transmission lines are needed."]},
    {"n": 4, "name": "Radar review", "measured": "tracks", "bill": "", "bill_sections": "", "href": "wind/", "page": "Radar review: wind",
     "wide": "Tall turbines: the military checks radar, then the FAA rules.",
     "sub": ["Wind turbines: the military checks", "radar, then the FAA rules."]},
    {"n": 5, "name": "Buyer and financing", "measured": "", "bill": "", "bill_sections": "", "href": "", "page": "",
     "wide": "A utility or other customer signs to buy the power. Not measured.",
     "sub": ["A utility or other customer signs", "to buy the power. Not measured."]},
]
for _g in PATH_GATES:
    _g["tag"] = f"Almanac {_g['measured']}" if _g["measured"] else ""


# ---------------------------------------------------------------- glossary

def load_glossary(path: Path = GLOSSARY_FILE) -> dict[str, dict]:
    terms = yaml.safe_load(path.read_text(encoding="utf-8"))
    for key, t in terms.items():
        if not t.get("term") or not t.get("def"):
            sys.exit(f"glossary.yml: {key} needs a term and a def")
    return terms


class Terms:
    """One per page render. term(key, text) links the first use of a term to its entry in the page's
    "Terms on this page" list (the page script turns that link into an in-place popup); later uses are
    plain text. section() renders the list of the terms the page used, in the order it used them."""

    def __init__(self, glossary: dict[str, dict]):
        self.glossary, self.used = glossary, []

    def term(self, key: str, text: str | None = None) -> Markup:
        if key not in self.glossary:
            raise KeyError(f"glossary.yml has no term {key!r}")
        text = text or self.glossary[key]["term"]
        if key in self.used:
            return escape(text)
        self.used.append(key)
        return Markup(f'<a class="term" href="#t-{key}" data-term="{key}">{escape(text)}</a>')

    def section(self) -> Markup:
        if not self.used:
            return Markup("")
        items = []
        for key in self.used:
            t = self.glossary[key]
            src = f' <a class="src" href="{escape(t["source"])}">Source</a>' if t.get("source") else ""
            items.append(f'<dt id="t-{key}">{escape(t["term"])}</dt><dd>{escape(t["def"])}{src}</dd>')
        return Markup(
            '<section class="terms" id="terms" aria-labelledby="terms-h"><details><summary><h2 id="terms-h">Terms on this page</h2>'
            f'<span class="n">{len(items)} defined</span></summary><dl>{"".join(items)}</dl></details></section>'
        )


# ---------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--snapshot", type=Path, help="Snapshot directory (default: newest in snapshots/).")
    parser.add_argument("--out", type=Path, default=SITE / "dist")
    parser.add_argument("--linkedin", default="", help="Byline link. Left empty, the byline links nowhere and is flagged.")
    parser.add_argument("--site-url", default="", help="Public URL, for the canonical link. Optional.")
    args = parser.parse_args(argv)

    snapshot = args.snapshot or max((ROOT / "snapshots").iterdir())
    sums = verify(snapshot)
    fig = compute(snapshot)
    solar = fig["groups"][0]
    fig["solar_lead"] = {
        "early": pooled(solar["cohorts"], 2016, 2020),
        "late": pooled(solar["cohorts"], 2021, 2025),
        "overdue_2025": solar["overdue"][-2] | {"baseline": solar["baseline"][2025], "baseline_10": solar["baseline_10"][2025]},
        "overdue_2026": solar["overdue"][-1] | {"baseline": solar["baseline"][2026], "baseline_10": solar["baseline_10"][2026]},
    }
    fig["solar_status_36_months"] = solar_status_at_36(snapshot, date.fromisoformat(fig["as_of"]))

    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]))
    env.filters["pct"] = fmt_pct
    env.globals["GATES"] = PATH_GATES
    env.filters["num"] = lambda v: f"{v:,}"
    env.filters["isodate"] = lambda v: date.fromisoformat(v).strftime("%B %-d, %Y")
    as_of = date.fromisoformat(fig["as_of"])
    common = {"linkedin": args.linkedin, "site_url": args.site_url, "nav": NAV}
    glossary = load_glossary()

    def write_json(path: Path, figures: dict) -> None:
        # UTF-8, not \u escapes: the file is deployed as-is, and escapes don't survive every upload path.
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(figures, separators=(",", ":"), default=str, ensure_ascii=False), encoding="utf-8")

    def write_page(page: str, template: str, figures: dict | None, **ctx) -> Path:
        path = dict((k, p) for k, _, p in NAV)[page]
        out = args.out / path
        out.mkdir(parents=True, exist_ok=True)
        root = "../" * path.count("/")
        terms = Terms(glossary)
        html = env.get_template(template).render(page=page, path=path, root=root, term=terms.term,
                                                 terms_section=terms.section, **common, **ctx)
        (out / "index.html").write_text(html, encoding="utf-8")
        if figures is not None:
            write_json(out / "figures.json", figures)
        return out / "index.html"

    if args.out.resolve() == (SITE / "dist").resolve() and args.out.exists():
        shutil.rmtree(args.out)  # no stale files from an earlier layout get uploaded
    # The solar page's figures.json adds the draft case study under its own key, last, so every existing key
    # keeps its bytes; the root /figures.json leaves it out and stays byte-identical to the pre-v2 file.
    e7 = esmeralda_7(snapshot, as_of)
    permit_figures = fig | {"esmeralda_7": e7}
    write_page(
        "permit", "permit.html", permit_figures,
        f=fig,
        e7=e7,
        solar=solar,
        lead=fig["solar_lead"],
        s36=fig["solar_status_36_months"],
        as_of=as_of,
        sums=sums,
        bill=BILL,
        lead_chart=column_chart(solar["cohorts"], "Solar: share decided within 12 months, by filing year", mark_last=True),
        overdue_chart=line_chart(solar),
        multiples=[(g, column_chart(g["cohorts"], g["label"], height=130, show_n=False, sparse_x=True, mark_last=True)) for g in fig["groups"]],
    )
    verify(GRID_OUT)
    grid = json.loads((GRID_OUT / "figures.json").read_text())
    grid_page = grid | {"bill": GRID_BILL, "bill_gate_2": BILL_GATE_2, "spp_cpp": SPP_CPP}
    write_page("transmission", "transmission.html", grid_page, g=grid, b=GRID_BILL, bill=BILL)
    shutil.copyfile(GRID_OUT / "data.json", args.out / "transmission" / "data.json")
    shutil.copyfile(GRID_OUT.parent / "memberships.csv", args.out / "transmission" / "memberships.csv")
    over = overview_figures(grid)  # the queue figures, shared by the queue page and the front door
    bench = load_benchmark()
    queue_page = grid_page | {"benchmark": {k: v for k, v in bench.items() if k != "by_key"}}
    write_page("queue", "queue.html", queue_page, g=grid, o=over, b2=BILL_GATE_2, cpp=SPP_CPP, bill=BILL, nb=bench)
    stuck = stuck_figures(bench=bench)
    write_page("stuck", "stuck.html", stuck, s=stuck, bill=BILL)
    with open(args.out / "stuck" / "stuck.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(stuck["confirmed"][0]))
        w.writeheader()
        w.writerows(stuck["confirmed"])
    wind = wind_figures(fig)
    write_page("wind", "wind.html", wind, w=wind, bill=BILL)
    with open(args.out / "wind" / "named_projects.csv", "w", newline="", encoding="utf-8") as f:
        cols = list(dict.fromkeys(k for r in wind["named"]["projects"] for k in r))
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(wind["named"]["projects"])
    # The front door's definitions carry numbers (the gigawatt comparison), so its figures.json lists them too.
    over = overview_figures(grid, fig["solar_lead"], stuck) | {
        "bill_gate_2": BILL_GATE_2,
        # Plain-language restatements of figures above: 8.3% built is about 1 in 12.
        "plain": {"built_one_in": round(100 / grid["completion"]["southwest"]["pct"]),
                  "built_one_in_from": "completion_pct.southwest"},
        "gate_4": {k: wind[k] for k in ("before_date", "after_date", "total_before", "total_after", "cleared_no_impact_latest",
                                        "countersigned_latest", "past_deadline_latest")}
                  | {"released_latest": wind["countersigned_latest"] + wind["cleared_no_impact_latest"], "review_deadline_days": 90,
                     "named_waiting_n": wind["named"]["waiting_n"], "named_waiting_mw": wind["named"]["waiting_mw"],
                     "named_waiting_gw": round(wind["named"]["waiting_mw"] / 1000, 1),
                     "wind_active_gw": wind["queue"]["active_gw"], "source": "wind/figures.json"},
        # The national picture the front door leads with (queue/figures.json, benchmark).
        "national": {
            "queue_as_of": bench["queue_as_of"], "cohort": bench["cohort"],
            "active_gw": bench["us"]["active_gw"], "active_requests": bench["us"]["active_requests"],
            "built_pct": bench["us"]["built_pct"], "ia_executed_pct": bench["us"]["ia_executed_pct"],
            "median_years_waiting": bench["us"]["median_years_waiting"],
            "built_one_in": round(100 / bench["us"]["built_pct"]),
            "built_highest": {k: next(r for r in bench["regions"] if r["key"] == bench["built_rank"]["highest"])[k] for k in ("label", "built_pct")},
            "built_lowest": {k: next(r for r in bench["regions"] if r["key"] == bench["built_rank"]["lowest"])[k] for k in ("label", "built_pct")},
            "source": "queue/figures.json, benchmark",
        },
        "wind_finding": {"grid_ready_waiting": wind["named"]["grid_ready_waiting"],
                         "projects": [{k: r[k] for k in ("project", "state", "mw", "queue_region", "queue_id", "ia_status")}
                                      for r in wind["named"]["projects"] if r["project"] in wind["named"]["grid_ready_waiting"]],
                         "ia_signed": "2025-06", "ia_signed_source": "North Dakota PSC case 26-0086, siting application",
                         "source": "wind/figures.json, named"},
        "path_to_power": [{k: g[k] for k in ("n", "name", "wide", "measured", "bill", "bill_sections", "page")} for g in PATH_GATES],
        "glossary": glossary,
    }
    # The front door's figures live in overview/, so /figures.json can stay the solar figures it always was.
    write_page("overview", "index.html", None, o=over, bill=BILL, b2=BILL_GATE_2, ext=OUTSIDE)
    write_json(args.out / "overview" / "figures.json", over)
    write_json(args.out / "figures.json", fig)  # byte-identical to the pre-v2 deployed /figures.json
    # Old pages: redirect stubs, plus the files people may have cited, at their old addresses.
    for old, (new, anchors) in MOVED.items():
        out = args.out / old
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(env.get_template("moved.html").render(new=new, anchors=anchors), encoding="utf-8")
    write_json(args.out / "solar" / "figures.json", permit_figures)
    write_json(args.out / "grid" / "figures.json", grid_page)
    for name in ("data.json", "memberships.csv"):
        shutil.copyfile(args.out / "transmission" / name, args.out / "grid" / name)
    print(f"Built {args.out} (index, permit/, queue/, transmission/, wind/, stuck/; solar/ and grid/ redirect); solar from {snapshot} (data as of {fig['as_of']})")
    print(f"  2025 solar filings without a full 12 months yet: {solar['last_cohort_short']} of {solar['cohorts'][-1]['filed']}")
    for p in fig["solar_status_36_months"]["periods"]:
        print(f"  36-month status, filed {p['label']}: {p['applications']} of {p['filed_in_period']} old enough")
    # The pre-BAAJA baseline (dist/baseline/): self-contained in site/baseline_page.py.
    # Loaded by path: a bare "import baseline" would find the baseline/ data directory first.
    import importlib.util
    spec = importlib.util.spec_from_file_location("baseline_page", SITE / "baseline_page.py")
    baseline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(baseline)
    baseline.build(args.out, snapshot, fig, fig["solar_status_36_months"], env, common, Terms(glossary))
    print("  baseline/: pre-BAAJA baseline, data as of 2026-11-17")
    if not args.linkedin:
        print("  No --linkedin given: the byline has no link yet.")


if __name__ == "__main__":
    main()
