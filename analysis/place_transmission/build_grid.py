"""Build the grid page's map data and figures from the raw inputs.

    .venv/bin/python -m analysis.place_transmission.build_grid

Steps, in order:
  1. check data/external/ inputs against INPUTS.sha256 (see INPUTS.md);
  2. queue entity totals for AZ, NV, NM and UT (entity_queue_totals.py);
  3. simplify HIFLD retail service territories to the Southwest (simplify_retail.py);
  4. color each by the balancing authority HIFLD lists for it (CNTRL_AREA), joined to
     the provider table below, into out/data.json (the map);
  5. compute the page's headline figures into out/figures.json.

out/ is committed, so site/build.py never needs the 80 MB of inputs.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import pandas as pd

from analysis.place_transmission.entity_queue_totals import STATES, entity_totals, load_queue
from analysis.place_transmission.simplify_retail import simplify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EXTERNAL = ROOT / "data" / "external"
QUEUE = EXTERNAL / "lbnl_queued_up_2026" / "lbnl_ix_queue_data_file_thru2025.xlsx"
RETAIL = EXTERNAL / "hifld_retail_territories_2025" / "electric-retail-service-territories-geojson.geojson"
STATE_OUTLINES = HERE / "sw_states.geojson"  # us-atlas 3.0.1 states-10m (Census), 13 states around the Southwest
OUT = HERE / "out"

COMPLETION_COHORT = (2000, 2020)  # LBNL's completion-rate cohort: requests submitted 2000-2020

# Providers by HIFLD balancing authority ID (the provider a territory's CNTRL_AREA code maps to). Planning regions: WestConnect enrolled owners
# per its March 26, 2026 interregional meeting; NorthernGrid enrolled parties per state
# regulators' March 25, 2026 letter; WAPA Rocky Mountain joined SPP's RTO April 1, 2026.
# Markets: EDAM launched May 1, 2026; Markets+ begins in 2027 (announced plans).
# baaja: how new FPA §225 (§2103 of S.5653 and of S.Amdt. 6883, compared Nov 26, 2026)
# would treat the provider:
#   region = already in a planning region; covered = federal, newly under FERC planning
#   rules (§225(b)(2), same in both texts); exempt = State or political subdivision, or
#   part of one, exempt unless it opts in (§225(a)(3); SRP, LADWP and IID under either text).
#   The Senate-passed text also exempts any cooperative with Rural Electrification Act
#   financing; Tri-State (TSGT, shown with PNM) might qualify. Not checked, so it stays "region".
# entities: the LBNL queue `entity` values placed in this territory.
PROVIDERS = {
    "803":   dict(short="APS", name="Arizona Public Service", plan="westconnect", market="marketsplus", marketNote="Markets+ (SPP), planned for 2027", baaja="region", entities=["APS"]),
    "24211": dict(short="TEP", name="Tucson Electric Power", plan="westconnect", market="marketsplus", marketNote="Markets+ (SPP), planned for 2027", baaja="region", entities=["TEP"]),
    "15473": dict(short="PNM", name="Public Service Co. of New Mexico", plan="westconnect", market="edam", marketNote="EDAM (CAISO), joining 2027", baaja="region", entities=["PNM", "TSGT"]),
    "5701":  dict(short="EPE", name="El Paso Electric", plan="westconnect", market="none", marketNote="No day-ahead market commitment found", baaja="region", entities=["EPE"]),
    "15466": dict(short="PSCo", name="Public Service Co. of Colorado (Xcel)", plan="westconnect", market="none", marketNote="Not analyzed", baaja="region", entities=None, context=True),
    "13407": dict(short="NV Energy", name="NV Energy", plan="northerngrid", market="edam", marketNote="EDAM (CAISO), joining 2028", baaja="region", entities=["NVE"]),
    "14379": dict(short="PacifiCorp", name="PacifiCorp", plan="northerngrid", market="edam", marketNote="EDAM (CAISO), live since May 1, 2026", baaja="region", entities=["PacifiCorp"]),
    "14378": dict(short="PacifiCorp West", name="PacifiCorp (Pacific Power)", plan="northerngrid", market="edam", marketNote="EDAM (CAISO), live since May 1, 2026", baaja="region", entities=None, context=True),
    "9191":  dict(short="Idaho Power", name="Idaho Power", plan="northerngrid", market="none", marketNote="Evaluating EDAM", baaja="region", entities=["IP"], context=True),
    "2775":  dict(short="CAISO", name="California ISO", plan="operator", market="edam", marketNote="Runs EDAM", baaja="region", entities=["CAISO"]),
    "59504": dict(short="SPP", name="Southwest Power Pool", plan="operator", market="spprto", marketNote="Full RTO market", baaja="region", entities=["SPP"]),
    "28503": dict(short="WAPA Rocky Mtn", name="WAPA Rocky Mountain Region", plan="operator", market="spprto", marketNote="Joined SPP RTO April 1, 2026", baaja="region", entities=None, context=True, note="Planning moved into SPP with its April 2026 RTO entry."),
    "25471": dict(short="WAPA DSW", name="WAPA Desert Southwest Region", plan="federal", market="none", marketNote="No day-ahead market commitment found", baaja="covered", entities=["WAPA-DSW", "WAPA-MPP"]),
    "16572": dict(short="SRP", name="Salt River Project", plan="exempt", market="marketsplus", marketNote="Announced plans to join Markets+ (2024)", baaja="exempt", entities=["SRP", "SRP_ANPP", "SRP_PV-PC"]),
    "11208": dict(short="LADWP", name="Los Angeles Dept. of Water and Power", plan="exempt", market="edam", marketNote="EDAM (CAISO), joining 2027", baaja="exempt", entities=["LADWP"]),
    "9216":  dict(short="IID", name="Imperial Irrigation District", plan="exempt", market="edam", marketNote="EDAM (CAISO), joining 2028", baaja="exempt", entities=None, context=True),
}
UNMAPPED = {"Navajo-Crystal": "N-C"}  # queue entities with no territory on the map
# HIFLD CNTRL_AREA code -> provider. A multi-value code ("WALC, WACM") takes its first value
# (simplify_retail.py). PACE and PACW are both PacifiCorp. Codes not listed (BPAT, ERCO, BANC,
# TIDC, MISO, NOT AVAILABLE) draw as context.
CODE = {"AZPS": 803, "SRP": 16572, "TEPC": 24211, "WALC": 25471, "PNM": 15473, "EPE": 5701, "NEVP": 13407,
        "PACE": 14379, "PACW": 14379, "LDWP": 11208, "CISO": 2775, "SWPP": 59504, "WACM": 28503, "PSCO": 15466,
        "IPCO": 9191, "IID": 9216}
REGION_LABELS = {
    "westconnect": "WestConnect", "northerngrid": "NorthernGrid", "operator": "CAISO and SPP (grid operators)",
    "federal": "No region: federal", "exempt": "No region: state or city utility",
}


# ---------------------------------------------------------------- helpers

def verify_inputs() -> dict[str, str]:
    sums = {}
    for line in (HERE / "INPUTS.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        path = EXTERNAL / name
        if not path.exists():
            sys.exit(f"{path}: missing (see analysis/place_transmission/INPUTS.md)")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            sys.exit(f"{name}: checksum mismatch with INPUTS.sha256 (a failed download is the usual cause)")
        sums[name] = digest
    return sums


def round1(x: float) -> float:
    """Half-up to 0.1, as the draft map's JavaScript (Math.round) did."""
    return math.floor(x * 10 + 0.5) / 10


def jsnum(v):
    """Integral floats as ints, so the JSON reads like the original JavaScript output."""
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, dict):
        return {k: jsnum(x) for k, x in v.items()}
    if isinstance(v, list):
        return [jsnum(x) for x in v]
    return v


def planar_area(ring) -> float:
    return sum(ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1] for i in range(len(ring) - 1)) / 2


def rewind(ring, exterior: bool):
    """d3 wants exteriors clockwise (negative planar area) and holes counter-clockwise."""
    a = planar_area(ring)
    return ring[::-1] if (a > 0 if exterior else a < 0) else ring


def combine(ent: dict, keys: list[str]) -> dict:
    o = {"gw": 0.0, "ia": 0.0, "solar": 0.0, "n": 0, "states": {}}
    for k in keys:
        x = ent[k]
        for q in ("gw", "ia", "solar"):
            o[q] += x[q]
        o["n"] += int(x["n"])
        for s, v in x["states"].items():
            o["states"][s] = o["states"].get(s, 0) + v
    for q in ("gw", "ia", "solar"):
        o[q] = round1(o[q])
    o["states"] = {s: round1(v) for s, v in o["states"].items()}
    return o


# ---------------------------------------------------------------- map data

def map_data(ent: dict, territories: dict) -> dict:
    """{states, areas, providers, unmapped}: each area is one utility's service territory."""
    states = json.loads(STATE_OUTLINES.read_text())["features"]
    areas = []
    for f in territories["features"]:
        p = f["properties"]
        coords = [[rewind(r, i == 0) for i, r in enumerate(poly)] for poly in f["geometry"]["coordinates"]]
        areas.append({"type": "Feature", "properties": {"ba": CODE.get(p["ca"]), "ca": p["ca"], "util": p["name"], "utype": p["type"]},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords}})
    areas.sort(key=lambda f: -sum(abs(planar_area(poly[0])) for poly in f["geometry"]["coordinates"]))
    providers = {}
    for pid in sorted(PROVIDERS, key=int):  # JavaScript orders integer keys numerically
        meta = PROVIDERS[pid]
        prov = {"id": int(pid), **{k: v for k, v in meta.items() if k not in ("entities", "context", "note")}}
        prov["q"] = combine(ent, meta["entities"]) if meta["entities"] else None
        for k in ("context", "note"):
            if k in meta:
                prov[k] = meta[k]
        providers[pid] = prov
    unmapped = {label: ent[key]["gw"] for label, key in UNMAPPED.items()}
    return jsnum({"states": states, "areas": areas, "providers": providers, "unmapped": unmapped})


# ---------------------------------------------------------------- figures

def completion(df: pd.DataFrame, mask) -> dict:
    first, last = COMPLETION_COHORT
    c = df[(df.q_year >= first) & (df.q_year <= last) & mask]
    requested = c.mw.sum()
    built = c[c.q_status == "operational"].mw.sum()
    return {"requested_gw": round(requested / 1000, 1), "operational_gw": round(built / 1000, 1),
            "requests": int(len(c)), "pct": round(100 * built / requested, 1)}


def figures(df: pd.DataFrame, ent: dict, data: dict, sums: dict) -> dict:
    """Headline totals sum the per-entity figures (each rounded to 0.1 GW), so they match the
    map and table to the decimal; the unrounded sums are kept beside them as *_exact."""
    sw = df.state.isin(STATES)
    active = df[(df.q_status == "active") & sw]
    total = lambda q: round1(sum(v[q] for v in ent.values()))  # noqa: E731
    with_q = [p for p in data["providers"].values() if p["q"]]
    regions = []
    for key, label in REGION_LABELS.items():
        members = sorted((p for p in with_q if p["plan"] == key), key=lambda p: -p["q"]["gw"])
        regions.append({"key": key, "label": label, "gw": round1(sum(p["q"]["gw"] for p in members)),
                        "providers": [{"short": p["short"], "gw": p["q"]["gw"]} for p in members]})
    unplaced = round1(sum(data["unmapped"].values()))
    map_total = round1(sum(r["gw"] for r in regions) + unplaced)
    # Planning regions with queue: WestConnect, NorthernGrid, and each grid operator (CAISO, SPP) plans its own.
    planning_regions = sorted({p["plan"] if p["plan"] != "operator" else p["short"] for p in with_q if p["plan"] in ("westconnect", "northerngrid", "operator")})
    first, last = COMPLETION_COHORT
    out = {
        "source": {
            "queue": "Lawrence Berkeley National Laboratory and GridTracker, Queued Up: 2026 Edition, project-level data through 2025 (CC BY 4.0)",
            "queue_url": "https://eta-publications.lbl.gov/publications/queued-2026-edition-characteristics",
            "territories": "HIFLD Open, Electric Retail Service Territories, archived on DataLumos",
            "territories_url": "https://www.datalumos.org/datalumos/project/239091",
            "input_sha256": sums,
        },
        "queue_as_of": "2025-12-31",
        "states": STATES,
        "active_gw": total("gw"),
        "active_gw_exact": round(active.mw.sum() / 1000, 1),
        "active_requests": int(len(active)),
        "ia_executed_gw": total("ia"),
        "ia_executed_gw_exact": round(active[active.IA_phase_clean == "IA Executed"].mw.sum() / 1000, 1),
        "ia_executed_pct": round(100 * total("ia") / total("gw"), 1),
        "active_solar_gw": total("solar"),
        "operational_gw_all_years": round(df[sw & (df.q_status == "operational")].mw.sum() / 1000, 1),
        "map_total_gw": map_total,
        "regions": regions,
        "unplaced_gw": unplaced,
        "unplaced": data["unmapped"],
        "in_a_region_gw": round1(sum(r["gw"] for r in regions if r["key"] in ("westconnect", "northerngrid", "operator"))),
        "outside_any_region_gw": round1(sum(r["gw"] for r in regions if r["key"] in ("federal", "exempt"))),
        "territories_with_queue": len(with_q),
        "territories_on_map": sum(1 for p in with_q if not p.get("context")),
        "planning_regions_with_queue": planning_regions,
        "completion": {
            "cohort": [first, last],
            "measure": "share of requested capacity (MW) that was operational by the end of 2025",
            "southwest": completion(df, sw),
            "ercot": completion(df, df.region == "ERCOT"),
            "us": completion(df, df.region.notna()),
        },
    }
    return jsnum(out)


def main() -> None:
    sums = verify_inputs()
    df = load_queue(QUEUE)
    ent = entity_totals(df)
    data = map_data(ent, simplify(RETAIL)[0])
    fig = figures(df, ent, data, sums)
    if abs(fig["map_total_gw"] - fig["active_gw"]) > 0.05:
        sys.exit(f"map total {fig['map_total_gw']} GW does not match the active queue {fig['active_gw']} GW")
    OUT.mkdir(exist_ok=True)
    (OUT / "data.json").write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    (OUT / "figures.json").write_text(json.dumps(fig, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "entity_queue_totals.json").write_text(json.dumps(ent, indent=1) + "\n", encoding="utf-8")
    # site/build.py checks these before it publishes them
    (OUT / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256((OUT / n).read_bytes()).hexdigest()}  {n}\n" for n in ("data.json", "figures.json")))
    print(f"Wrote {OUT}/data.json, figures.json, entity_queue_totals.json")
    print(f"  active {fig['active_gw']} GW, {fig['active_requests']} requests, IA executed {fig['ia_executed_gw']} GW")
    for r in fig["regions"]:
        print(f"  {r['label']:36} {r['gw']:6.1f}")
    print(f"  {'No territory on map':36} {fig['unplaced_gw']:6.1f}")
    c = fig["completion"]
    print(f"  completion {first_last(c)}: SW {c['southwest']['pct']}%, ERCOT {c['ercot']['pct']}%, US {c['us']['pct']}%")


def first_last(c: dict) -> str:
    return f"{c['cohort'][0]}–{c['cohort'][1]}"


if __name__ == "__main__":
    main()
