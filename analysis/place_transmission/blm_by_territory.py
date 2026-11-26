"""BLM solar right-of-way filings by grid territory (internal; Ticket 6 of the grid-depth epic).

    .venv/bin/python -m analysis.place_transmission.blm_by_territory

Filings: every BLM solar row in the frozen snapshot (snapshots/2026-11-19), as on the solar page.
Location: the snapshot records only the state, so each filing is placed by its case polygon from
BLM's right-of-way case layer (data/place/2026-11-24/blm_cases, fetched for Place spike 2; it
covers CA, NV, AZ, NM and UT). The polygon is overlaid on HIFLD retail service territories and
the filing goes to the provider with the largest overlap (providers as on the grid page,
including the Colorado planning-area rule). A filing straddles when a second provider holds at
least STRADDLE of the overlap. Where territories overlap, the smaller one wins, as on the map,
whose draw order puts smaller territories on top. A polygon touching no territory (much BLM land has no retail
utility) goes to the nearest one within NEAREST_KM. The rest are left unplaced.

Writes analysis/place_transmission/out/blm_by_territory.csv (one row per filing) and prints
markdown tables; the write-up is docs/place-blm-by-territory.md.
"""

from __future__ import annotations

import csv
from datetime import date, timedelta
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from analysis.place_transmission.build_grid import HERE, PROVIDERS, RETAIL, ROOT, STATES, load_memberships, provider_for

SNAPSHOT = ROOT / "snapshots" / "2026-11-19"
CASES = ROOT / "data" / "place" / "2026-11-24" / "blm_cases" / "blm_solar_row_cases.geojson"
AREA_CRS = 5070  # CONUS Albers equal area
STRADDLE = 0.10
NEAREST_KM = 25
AS_OF = date(2026, 11, 17)  # the snapshot's data date
REGION_LABEL = {"westconnect": "WestConnect", "northerngrid": "NorthernGrid", "operator": "CAISO or SPP plans it",
                "federal": "No region: federal", "exempt": "No region: state or city", "other": "Outside the grid page's providers",
                "unplaced": "Not placed"}


def load_filings() -> pd.DataFrame:
    projects = {r["id"]: r for r in csv.DictReader(open(SNAPSHOT / "project.csv", newline=""))}
    rows = []
    for a in csv.DictReader(open(SNAPSHOT / "agency_action.csv", newline="")):
        p = projects[a["project_id"]]
        if a["agency"] != "BLM" or p["project_type"] != "solar":
            continue
        rows.append({"cse_nr": a["docket_number"], "name": p["name"], "applicant": p["applicant"], "state": p["region"],
                     "filed": pd.to_datetime(a["filed_date"] or None), "decided": pd.to_datetime(a["decision_date"] or None),
                     "outcome": a["outcome"], "tier": a["review_tier"], "url": a["source_url"]})
    return pd.DataFrame(rows)


def load_territories() -> gpd.GeoDataFrame:
    t = gpd.read_file(RETAIL, bbox=(-125, 28, -100, 46))
    t["provider"] = [provider_for({"name": n, "state": s, "plan_area": pa, "ca": (ca or "NOT AVAILABLE").split(",")[0].strip()})
                     for n, s, pa, ca in zip(t.NAME, t.STATE, t.PLAN_AREA, t.CNTRL_AREA)]
    t["provider"] = [str(int(p)) if pd.notna(p) else "other:" + (ca or "NOT AVAILABLE").split(",")[0].strip()
                     for p, ca in zip(t.provider.astype(object), t.CNTRL_AREA)]
    t = t[t.geometry.notna()].to_crs(AREA_CRS)
    t["geometry"] = shapely.make_valid(t.geometry.values)
    return t[["NAME", "provider", "geometry"]]


def place(filings: pd.DataFrame, terr: gpd.GeoDataFrame) -> pd.DataFrame:
    cases = gpd.read_file(CASES)
    cases = cases[cases.geometry.notna()].to_crs(AREA_CRS)
    cases["geometry"] = shapely.make_valid(cases.geometry.values)
    cases = cases.dissolve(by="CSE_NR")
    tree = shapely.STRtree(terr.geometry.values)
    out = []
    for cse in filings.cse_nr:
        rec = {"provider": None, "method": "no_case_polygon", "share": None, "second": None, "second_share": None, "utility": None}
        if cse in cases.index:
            geom = cases.at[cse, "geometry"]
            hits = tree.query(geom, predicate="intersects")
            if len(hits):
                # What the map shows: smaller territories draw on top, so each territory only gets
                # the part of the case not already covered by a smaller one. (HIFLD's WAPA "service
                # territory" is one large polygon under many utilities.)
                hits = hits[shapely.area(terr.geometry.values[hits]).argsort()]
                covered, areas = None, []
                for g in shapely.intersection(terr.geometry.values[hits], geom):
                    part = g if covered is None else shapely.difference(g, covered)
                    areas.append(shapely.area(part))
                    covered = g if covered is None else shapely.union(covered, g)
                areas = pd.Series(areas).values
                by = pd.Series(areas, index=terr.provider.values[hits]).groupby(level=0).sum().sort_values(ascending=False)
                tot = by.sum()
                if tot > 0:
                    best_util = terr.NAME.values[hits[int(areas.argmax())]]
                    rec.update(provider=by.index[0], share=round(by.iloc[0] / tot, 3), utility=best_util,
                               method="polygon_overlap")
                    if len(by) > 1 and by.iloc[1] / tot >= STRADDLE:
                        rec.update(method="polygon_straddles", second=by.index[1], second_share=round(by.iloc[1] / tot, 3))
            if rec["provider"] is None:
                near = tree.query_nearest(geom, max_distance=NEAREST_KM * 1000, return_distance=True)
                if len(near[0]):
                    i, d = near[0][0], near[1][0]
                    rec.update(provider=terr.provider.values[i], utility=terr.NAME.values[i], method=f"nearest_{d / 1000:.0f}km")
                else:
                    rec["method"] = "polygon_no_territory_nearby"
        out.append(rec)
    return pd.concat([filings.reset_index(drop=True), pd.DataFrame(out)], axis=1)


def deadline(filed: pd.Timestamp, tier: str) -> pd.Timestamp:
    return filed + (timedelta(days=730) if tier == "eis" else timedelta(days=365))


def stats(d: pd.DataFrame) -> dict:
    n = len(d)
    dated = d[d.filed.notna() & (d.filed.dt.year >= 2016) & (d.filed.dt.year <= 2024)]
    within = dated[(dated.outcome != "pending") & dated.decided.notna() & ((dated.decided - dated.filed).dt.days <= 365)]
    open_ = d[(d.outcome == "pending") & d.filed.notna()]
    asof = pd.Timestamp(AS_OF)
    overdue = open_[[asof > deadline(f, t) + timedelta(days=60) for f, t in zip(open_.filed, open_.tier)]]
    pct = lambda k: round(100 * (d.outcome == k).sum() / n, 0) if n else None  # noqa: E731
    return {"filings": n, "filed_2016_24": len(dated), "within_12": round(100 * len(within) / len(dated), 0) if len(dated) else None,
            "open": len(open_), "overdue": round(100 * len(overdue) / len(open_), 0) if len(open_) else None,
            "granted": pct("approved"), "rejected": pct("denied"), "withdrawn": pct("withdrawn"),
            "closed_no_reason": pct("outcome_unclear"), "pending": pct("pending")}


def table(rows) -> str:
    out = ["| Group | Filings | Filed 2016–24 | Decided ≤ 12 mo | Open now | Open & overdue (§1402 measure) | Granted | Rejected | Withdrawn | Closed, no reason | Pending |",
           "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    f = lambda v: "—" if v is None else f"{v:.0f}%"  # noqa: E731
    for name, s in rows:
        out.append(f"| {name} | {s['filings']} | {s['filed_2016_24']} | {f(s['within_12'])} | {s['open']} | {f(s['overdue'])} "
                   f"| {f(s['granted'])} | {f(s['rejected'])} | {f(s['withdrawn'])} | {f(s['closed_no_reason'])} | {f(s['pending'])} |")
    return "\n".join(out)


def main() -> None:
    members, _ = load_memberships()
    short = {pid: m["short"] for pid, m in PROVIDERS.items()}
    df = place(load_filings(), load_territories())
    df["provider_name"] = [short.get(p, p) if p else None for p in df.provider]
    df["region"] = [members[short[p]]["plan"] if p in short else ("other" if pd.notna(p) else "unplaced") for p in df.provider]
    df["in_five_states"] = df.state.isin(STATES)
    df["second_region"] = [members[short[p]]["plan"] if p in short else ("other" if p else None) for p in df.second]
    df["straddles_regions"] = df.second.notna() & (df.second_region != df.region)
    df.to_csv(HERE / "out" / "blm_by_territory.csv", index=False)

    five = df[df.in_five_states]
    print(f"# BLM solar filings by grid territory (snapshot {SNAPSHOT.name}, data as of {AS_OF})\n")
    print(f"All filings: {len(df)}. In {', '.join(STATES)}: {len(five)}.\n")
    print("## How filings were placed\n")
    print("| Method | All | Five states |\n|---|--:|--:|")
    meth = df.method.str.replace(r"nearest_\d+km", "nearest territory (≤ 25 km)", regex=True)
    for m, n in meth.value_counts().items():
        print(f"| {m} | {n} | {(meth[df.in_five_states] == m).sum()} |")
    st = five[five.second.notna()]
    print(f"\nFive-state filings straddling two providers (second ≥ {STRADDLE:.0%} of the overlap): {len(st)}; "
          f"of those, across two planning-region classes: {int(st.straddles_regions.sum())}.\n")
    print("\n## By planning region, five states\n")
    print(table([(REGION_LABEL[k], stats(five[five.region == k])) for k in REGION_LABEL if (five.region == k).any()]
                + [("**Five states, all**", stats(five))]))
    print("\n## By provider, five states (placed filings)\n")
    order = five[five.provider.notna()].provider_name.value_counts().index
    print(table([(p, stats(five[five.provider_name == p])) for p in order]))
    print("\n## By state, five states\n")
    print(table([(s, stats(five[five.state == s])) for s in STATES]))


if __name__ == "__main__":
    main()
