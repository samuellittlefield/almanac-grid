"""Wind, tracked nationally: queue figures for the /wind/ page.

    python -m analysis.wind.build_wind            # needs data/external/ (see place_transmission/INPUTS.md)

Reads Berkeley Lab's Queued Up workbook (checked against place_transmission/INPUTS.sha256) and writes
out/queue_wind.json plus out/SHA256SUMS. out/ is committed, so site/build.py never needs the 15 MB input.

Onshore wind only: a request counts the MW of its parts typed "Wind" (type_1 to type_3), so a wind plus
battery hybrid counts its wind MW, and "Offshore Wind" parts are left out. The completion rate is LBNL's
cohort measure, as on the queue page: of the wind MW requested 2000 to 2020, the share now operational.

The court-filing counts (dod_reports.csv) and the named projects (plaintiff_projects.csv) are typed in
by hand from public documents and read directly by site/build.py.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
QUEUE = ROOT / "data" / "external" / "lbnl_queued_up_2026" / "lbnl_ix_queue_data_file_thru2025.xlsx"
INPUTS = ROOT / "analysis" / "place_transmission" / "INPUTS.sha256"
OUT = HERE / "out"
SHEET = "03. Complete Queue Data"
COHORT = (2000, 2020)
REGION_ORDER = ["MISO", "ERCOT", "SPP", "West", "PJM", "CAISO", "NYISO", "Southeast", "ISO-NE"]
REGION_LABELS = {"West": "West (outside CAISO)", "Southeast": "Southeast (outside an RTO)"}


def check_input() -> str:
    want = next(line.split()[0] for line in INPUTS.read_text().splitlines() if line.endswith(QUEUE.name))
    got = hashlib.sha256(QUEUE.read_bytes()).hexdigest()
    if got != want:
        sys.exit(f"{QUEUE.name}: checksum mismatch with {INPUTS.name}")
    return got


def load() -> pd.DataFrame:
    df = pd.read_excel(QUEUE, sheet_name=SHEET, header=1)
    for c in ("mw_1", "mw_2", "mw_3"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

    def part(row, kind):
        return sum(m for t, m in ((row.type_1, row.mw_1), (row.type_2, row.mw_2), (row.type_3, row.mw_3)) if t == kind)

    df["wind_mw"] = df.apply(lambda r: part(r, "Wind"), axis=1)
    df["solar_mw"] = df.apply(lambda r: part(r, "Solar"), axis=1)
    df["all_mw"] = df.mw_1 + df.mw_2 + df.mw_3
    return df


def gw(mw: float) -> float:
    return round(mw / 1000, 1)


def completion(df: pd.DataFrame, col: str) -> dict:
    first, last = COHORT
    c = df[(df.q_year >= first) & (df.q_year <= last) & (df[col] > 0)]
    built = c[c.q_status == "operational"][col].sum()
    return {"requested_gw": gw(c[col].sum()), "operational_gw": gw(built), "requests": int(len(c)),
            "pct": round(100 * built / c[col].sum(), 1)}


def figures(df: pd.DataFrame, digest: str) -> dict:
    active = df[(df.q_status == "active") & (df.wind_mw > 0)]
    ia = active[active.IA_phase_clean == "IA Executed"]
    regions = []
    for key in REGION_ORDER:
        a, i = active[active.region == key], ia[ia.region == key]
        regions.append({"key": key, "label": REGION_LABELS.get(key, key), "requests": int(len(a)),
                        "gw": gw(a.wind_mw.sum()), "ia_executed_gw": gw(i.wind_mw.sum()),
                        "names_public": bool(len(a)) and bool(a.project_name.notna().mean() > 0.9)})
    states = active.groupby("state").wind_mw.sum().sort_values(ascending=False)
    return {
        "source": "Lawrence Berkeley National Laboratory and GridTracker, Queued Up: 2026 Edition (data through 2025), CC BY 4.0",
        "source_url": "https://eta-publications.lbl.gov/publications/queued-2026-edition-characteristics",
        "input_sha256": digest,
        "as_of": "2025-12-31",
        "measure": "onshore wind MW of each request (parts typed Wind); offshore wind left out",
        "active_requests": int(len(active)),
        "active_gw": gw(active.wind_mw.sum()),
        "ia_executed_requests": int(len(ia)),
        "ia_executed_gw": gw(ia.wind_mw.sum()),
        "regions": regions,
        "top_states": [{"state": s, "gw": gw(v)} for s, v in states.head(10).items()],
        "completion_cohort": list(COHORT),
        "completion": {"wind": completion(df, "wind_mw"), "solar": completion(df, "solar_mw"), "all": completion(df, "all_mw")},
    }


def main() -> None:
    digest = check_input()
    fig = figures(load(), digest)
    OUT.mkdir(exist_ok=True)
    path = OUT / "queue_wind.json"
    path.write_text(json.dumps(fig, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "SHA256SUMS").write_text(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n")
    print(f"Wind: {fig['active_gw']} GW active in {fig['active_requests']} requests; IA executed {fig['ia_executed_gw']} GW; "
          f"built {fig['completion']['wind']['pct']}% of {COHORT[0]}-{COHORT[1]} wind MW")


if __name__ == "__main__":
    main()
