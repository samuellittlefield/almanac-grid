"""National queue benchmark and the storage figures, from Berkeley Lab's queue data.

    python -m analysis.queue_benchmark.build_benchmark [path/to/lbnl_ix_queue_data_file_thru2025.xlsx]

Reads the same Queued Up: 2026 Edition file as analysis/place_transmission/build_grid.py (checked
against analysis/place_transmission/INPUTS.sha256) and writes out/benchmark.json, which is
committed so site/build.py never needs the 15 MB input. Three parts:

  regions    the Southwest (the queue page's five states) beside each of Berkeley Lab's nine
             regions and the US: active capacity by type, signed agreements, share built, age;
  storage    how many active solar requests include a battery, by region;
  stuck      battery MW of the confirmed stuck projects' queue requests (by queue id).

Comparability rules, so no cell says more than the data does:
  - a signed-agreement share is shown only where Berkeley Lab gives a study phase for at least
    80% of the active capacity (MISO and NYISO fall short and show as not reported);
  - storage GW counts the battery MW listed on each request; many hybrids outside CAISO, the
    non-ISO West and ERCOT list no separate battery MW, so it undercounts there. The share of
    solar requests with a battery uses Berkeley Lab's type label and does not depend on it.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from analysis.place_transmission.entity_queue_totals import load_queue

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
QUEUE_REL = "lbnl_queued_up_2026/lbnl_ix_queue_data_file_thru2025.xlsx"
QUEUE = ROOT / "data" / "external" / QUEUE_REL
SUMS = ROOT / "analysis" / "place_transmission" / "INPUTS.sha256"
STUCK = ROOT / "analysis" / "stuck" / "grid_ready_confirmed.csv"
OUT = HERE / "out"

AS_OF = pd.Timestamp("2025-12-31")
COHORT = (2000, 2020)  # Berkeley Lab's completion-rate cohort, as on the queue page
STATES = ["AZ", "CO", "NM", "NV", "UT"]  # the queue page's Southwest
IA_COVERAGE_MIN = 0.80
# Berkeley Lab's regions, in display order, with plain labels. "West" is the West outside CAISO
# (it holds most of the Southwest); "Southeast" is the Southeast outside any RTO.
REGIONS = [
    ("CAISO", "CAISO", "most of California"),
    ("West", "West, other", "the West outside CAISO"),
    ("ERCOT", "ERCOT", "most of Texas"),
    ("SPP", "SPP", "the central plains"),
    ("MISO", "MISO", "the Midwest and part of the South"),
    ("PJM", "PJM", "the Mid-Atlantic and Ohio Valley"),
    ("Southeast", "Southeast", "the Southeast outside a grid operator"),
    ("NYISO", "NYISO", "New York"),
    ("ISO-NE", "ISO-NE", "New England"),
]
TYPE_GROUP = {"Solar": "solar", "Wind": "wind", "Offshore Wind": "wind", "Battery": "storage", "Other Storage": "storage",
              "Gas": "gas"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_input(path: Path) -> str:
    want = {line.split()[1]: line.split()[0] for line in SUMS.read_text().splitlines() if line.strip()}
    got = sha256(path)
    if want.get(QUEUE_REL) != got:
        sys.exit(f"{path}: checksum {got} is not the one in {SUMS.name}")
    return got


def parts(df: pd.DataFrame) -> pd.DataFrame:
    """MW by technology group for each request, summing its up-to-three listed parts."""
    out = pd.DataFrame(0.0, index=df.index, columns=["solar", "wind", "storage", "gas", "other"])
    for i in (1, 2, 3):
        t, mw = df[f"type_{i}"], df[f"mw_{i}"]
        grp = t.map(TYPE_GROUP).where(t.notna(), None)
        for g in out.columns:
            mask = (grp == g) if g != "other" else (t.notna() & grp.isna())
            out[g] += mw.where(mask, 0)
    return out


def gw(x: float) -> float:
    return round(float(x) / 1000, 1)


def stats(df: pd.DataFrame, mask) -> dict:
    d = df[mask]
    a = d[d.q_status == "active"]
    c = d[(d.q_year >= COHORT[0]) & (d.q_year <= COHORT[1])]
    p = parts(a)
    known = a[a.IA_phase_clean.notna()].mw.sum() / a.mw.sum()
    ia = a[a.IA_phase_clean == "IA Executed"].mw.sum()
    age = ((AS_OF - a.q_date).dt.days / 365.25).dropna()
    solar = a.type_clean.str.contains("Solar", na=False)
    hybrid = solar & a.type_clean.str.contains("Battery", na=False)
    signed = a.IA_phase_clean == "IA Executed"
    return {
        "active_gw": gw(a.mw.sum()),
        "active_requests": int(len(a)),
        "by_type_gw": {k: gw(p[k].sum()) for k in p.columns},
        "ia_phase_known_pct": round(100 * known, 1),
        "ia_executed_pct": round(100 * ia / a.mw.sum(), 1) if known >= IA_COVERAGE_MIN else None,
        "built_pct": round(100 * c[c.q_status == "operational"].mw.sum() / c.mw.sum(), 1),
        "withdrawn_pct": round(100 * c[c.q_status == "withdrawn"].mw.sum() / c.mw.sum(), 1),
        "cohort_requested_gw": gw(c.mw.sum()),
        "median_years_waiting": round(float(age.median()), 1),
        "solar_requests": int(solar.sum()),
        "solar_with_battery": int(hybrid.sum()),
        "solar_with_battery_pct": round(100 * hybrid.sum() / solar.sum()) if solar.sum() else None,
        "solar_signed": int((solar & signed).sum()),
        "solar_signed_with_battery": int((hybrid & signed).sum()),
        "standalone_storage_gw": gw(a[a.type_clean == "Battery"].mw.sum()),
    }


def stuck_batteries(df: pd.DataFrame) -> dict:
    import csv
    with open(STUCK, newline="", encoding="utf-8") as f:
        ids = [r["queue_id"] for r in csv.DictReader(f) if r["match_status"] == "confirmed"]
    out = {}
    for qid in ids:
        q, entity = qid.split("@")
        r = df[(df.entity == entity) & (df.q_id.astype(str) == q)]
        if len(r) != 1:
            sys.exit(f"{qid}: {len(r)} rows in the queue data, expected 1")
        r = r.iloc[0]
        p = parts(r.to_frame().T.astype({f"mw_{i}": float for i in (1, 2, 3)})).iloc[0]
        out[qid] = {"type": r.type_clean, "solar_mw": round(float(p.solar), 1), "battery_mw": round(float(p.storage), 1),
                    "queue_name": r.project_name}
    return out


def build(path: Path) -> dict:
    digest = check_input(path)
    df = load_queue(path)
    regions = [{"key": "southwest", "label": "Southwest", "covers": "Arizona, Colorado, Nevada, New Mexico and Utah",
                **stats(df, df.state.isin(STATES))}]
    regions += [{"key": k, "label": label, "covers": covers, **stats(df, df.region == k)} for k, label, covers in REGIONS]
    us = {"key": "us", "label": "United States", "covers": "all regions", **stats(df, df.region.notna())}
    rank = sorted(regions[1:], key=lambda r: r["built_pct"])
    stuck = stuck_batteries(df)
    return {
        "source": {"queue": "Lawrence Berkeley National Laboratory and GridTracker, Queued Up: 2026 Edition, "
                            "project-level data through 2025 (CC BY 4.0)",
                   "queue_url": "https://eta-publications.lbl.gov/publications/queued-2026-edition-characteristics",
                   "input_sha256": {QUEUE_REL: digest}},
        "queue_as_of": "2025-12-31",
        "cohort": list(COHORT),
        "ia_coverage_min_pct": round(100 * IA_COVERAGE_MIN),
        "regions": regions,
        "us": us,
        "built_rank": {"lowest": rank[0]["key"], "highest": rank[-1]["key"],
                       "southwest_below": [r["key"] for r in rank if r["built_pct"] > regions[0]["built_pct"]]},
        "stuck_batteries": stuck,
        "stuck_battery_mw": round(sum(v["battery_mw"] for v in stuck.values())),
        "stuck_solar_mw": round(sum(v["solar_mw"] for v in stuck.values())),
    }


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else QUEUE
    out = build(path)
    OUT.mkdir(exist_ok=True)
    (OUT / "benchmark.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{'region':14} {'act GW':>7} {'sol':>6} {'wind':>6} {'stor':>6} {'IA%':>5} {'built%':>6} {'wd%':>5} {'age':>4} {'sol+bat':>8}")
    for r in out["regions"] + [out["us"]]:
        t = r["by_type_gw"]
        print(f"{r['label']:14} {r['active_gw']:7} {t['solar']:6} {t['wind']:6} {t['storage']:6} {str(r['ia_executed_pct']):>5} "
              f"{r['built_pct']:6} {r['withdrawn_pct']:5} {r['median_years_waiting']:4} {r['solar_with_battery']:>4}/{r['solar_requests']}")
    print(f"stuck: {out['stuck_solar_mw']} MW solar, {out['stuck_battery_mw']} MW battery: {out['stuck_batteries']}")


if __name__ == "__main__":
    main()
