"""Build the grid page's map data and figures from the raw inputs.

    .venv/bin/python -m analysis.place_transmission.build_grid

Steps, in order:
  1. check data/external/ inputs against INPUTS.sha256 (see INPUTS.md);
  2. queue entity totals for AZ, CO, NM, NV and UT (entity_queue_totals.py), and for
     the earlier four states without CO, kept as a separate series;
  3. simplify HIFLD retail service territories to the Southwest (simplify_retail.py);
  4. color each by the balancing authority HIFLD lists for it (CNTRL_AREA), joined to
     the provider table below, into out/data.json (the map);
  5. compute the page's headline figures into out/figures.json.

out/ is committed, so site/build.py never needs the 80 MB of inputs.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import pandas as pd

from analysis.place_transmission.entity_queue_totals import entity_totals, load_queue
from analysis.place_transmission.simplify_retail import simplify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EXTERNAL = ROOT / "data" / "external"
QUEUE = EXTERNAL / "lbnl_queued_up_2026" / "lbnl_ix_queue_data_file_thru2025.xlsx"
RETAIL = EXTERNAL / "hifld_retail_territories_2025" / "electric-retail-service-territories-geojson.geojson"
MEMBERSHIPS = HERE / "memberships.csv"
STATE_OUTLINES = HERE / "sw_states.geojson"  # us-atlas 3.0.1 states-10m (Census), 13 states around the Southwest
OUT = HERE / "out"

STATES = ["AZ", "CO", "NM", "NV", "UT"]  # the grid page's states since Colorado was added (Nov 26, 2026)
STATES_4 = ["AZ", "NM", "NV", "UT"]  # the earlier four-state scope, kept as a labeled series
COMPLETION_COHORT = (2000, 2020)  # LBNL's completion-rate cohort: requests submitted 2000-2020

# Provider identity: who each is and which LBNL queue entities sit with it. Their planning
# region, market and §225 status come from memberships.csv (one sourced, dated row per field):
#   plan: westconnect | northerngrid | operator (CAISO or SPP plans it) | federal | exempt
#   market: edam | marketsplus | spprto | none, with market_note as the tooltip text
#   s225 (published as `baaja`): how new FPA §225 (§2103 of S.5653 and S.Amdt. 6883) treats it:
#     region = already in a planning region; covered = federal, newly under FERC planning rules;
#     exempt = State or political subdivision, or part of one, exempt unless it opts in;
#     exempt_in_region = exempt the same way but already in a planning region (SPP RTO members).
# Keys are HIFLD balancing authority IDs; the Colorado providers that share a balancing
# authority (Tri-State, Colorado Springs, Platte River, Black Hills) use their own internal keys.
# entities: the LBNL queue `entity` values placed with this provider (all states).
PROVIDERS = {
    "803":   dict(short="APS", name="Arizona Public Service", entities=["APS"]),
    "24211": dict(short="TEP", name="Tucson Electric Power", entities=["TEP"]),
    "15473": dict(short="PNM", name="Public Service Co. of New Mexico", entities=["PNM"]),
    "5701":  dict(short="EPE", name="El Paso Electric", entities=["EPE"]),
    "15466": dict(short="PSCo", name="Public Service Co. of Colorado (Xcel)", entities=["PSCo"]),
    "56146": dict(short="Black Hills", name="Black Hills Colorado Electric", entities=["BHCT"]),
    "13407": dict(short="NV Energy", name="NV Energy", entities=["NVE"]),
    "14379": dict(short="PacifiCorp", name="PacifiCorp", entities=["PacifiCorp"]),
    "14378": dict(short="PacifiCorp West", name="PacifiCorp (Pacific Power)", entities=None, context=True),
    "9191":  dict(short="Idaho Power", name="Idaho Power", entities=["IP"], context=True),
    "2775":  dict(short="CAISO", name="California ISO", entities=["CAISO"]),
    "59504": dict(short="SPP", name="Southwest Power Pool", entities=["SPP"]),
    "28503": dict(short="WAPA Rocky Mtn", name="WAPA Rocky Mountain Region", entities=None, note="Planning moved into SPP with its April 2026 RTO entry. No queue entity of its own in these states."),
    "30151": dict(short="Tri-State", name="Tri-State Generation and Transmission", entities=["TSGT"]),
    "3989":  dict(short="Colo. Springs", name="Colorado Springs Utilities", entities=["CSU"]),
    "15143": dict(short="Platte River", name="Platte River Power Authority", entities=["PRPA"]),
    "25471": dict(short="WAPA DSW", name="WAPA Desert Southwest Region", entities=["WAPA-DSW", "WAPA-MPP"]),
    "16572": dict(short="SRP", name="Salt River Project", entities=["SRP", "SRP_ANPP", "SRP_PV-PC"]),
    "11208": dict(short="LADWP", name="Los Angeles Dept. of Water and Power", entities=["LADWP"]),
    "9216":  dict(short="IID", name="Imperial Irrigation District", entities=None, context=True),
}
UNMAPPED = {"Navajo-Crystal": "N-C"}  # queue entities with no territory on the map
# HIFLD CNTRL_AREA code -> provider. A multi-value code ("WALC, WACM") takes its first value
# (simplify_retail.py). PACE and PACW are both PacifiCorp. Codes not listed (BPAT, ERCO, BANC,
# TIDC, MISO, NOT AVAILABLE) draw as context.
CODE = {"AZPS": 803, "SRP": 16572, "TEPC": 24211, "WALC": 25471, "PNM": 15473, "EPE": 5701, "NEVP": 13407,
        "PACE": 14379, "PACW": 14379, "LDWP": 11208, "CISO": 2775, "SWPP": 59504, "WACM": 28503, "PSCO": 15466,
        "IPCO": 9191, "IID": 9216}
# In Colorado the balancing authority codes put SPP RTO members and non-members together
# (Platte River's owner cities sit in PSCO; Tri-State's and Colorado Springs' areas in WACM).
# There each territory follows its EIA planning area (HIFLD PLAN_AREA) instead, where it names
# one of these providers. Black Hills Colorado Electric has its own queue entity, so its
# territory (planning area PSCo) is assigned by name.
CO_PLAN_AREA = {"TRI-STATE G & T ASSN., INC.": 30151, "PLATTE RIVER POWER AUTHORITY": 15143, "COLORADO SPRINGS UTILITIES": 3989}
BY_NAME = {"BLACK HILLS COLORADO ELECTRIC, LLC": 56146}
REGION_LABELS = {
    "westconnect": "WestConnect", "northerngrid": "NorthernGrid", "operator": "CAISO and SPP (grid operators)",
    "federal": "No region: federal", "exempt": "No region: state or city utility",
}


def provider_for(p: dict) -> int | None:
    if p["name"] in BY_NAME:
        return BY_NAME[p["name"]]
    if p.get("state") == "CO" and p.get("plan_area") in CO_PLAN_AREA:
        return CO_PLAN_AREA[p["plan_area"]]
    return CODE.get(p["ca"])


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

FIELDS = {"plan": "plan", "market": "market", "market_note": "marketNote", "s225": "baaja"}


def load_memberships() -> tuple[dict, str]:
    """memberships.csv -> {provider short name: {plan, market, marketNote, baaja}}, latest check date."""
    rows = list(csv.DictReader(MEMBERSHIPS.open(newline="", encoding="utf-8")))
    out: dict[str, dict] = {}
    for r in rows:
        if r["field"] not in FIELDS:
            sys.exit(f"memberships.csv: unknown field {r['field']!r}")
        if not (r["source_url"].startswith("http") and r["date_checked"]):
            sys.exit(f"memberships.csv: {r['provider']} {r['field']} needs a source URL and a check date")
        out.setdefault(r["provider"], {})[FIELDS[r["field"]]] = r["value"]
    shorts = {m["short"] for m in PROVIDERS.values()}
    for short in shorts:
        missing = set(FIELDS.values()) - set(out.get(short, {}))
        if missing:
            sys.exit(f"memberships.csv: {short} has no {', '.join(sorted(missing))}")
    if set(out) - shorts:
        sys.exit(f"memberships.csv: unknown providers {sorted(set(out) - shorts)}")
    return out, max(r["date_checked"] for r in rows)


def provider_table(ent: dict) -> dict:
    members, _ = load_memberships()
    providers = {}
    for pid in sorted(PROVIDERS, key=int):  # JavaScript orders integer keys numerically
        meta = PROVIDERS[pid]
        m = members[meta["short"]]
        prov = {"id": int(pid), "short": meta["short"], "name": meta["name"],
                **{k: m[k] for k in ("plan", "market", "marketNote", "baaja")}}
        present = [e for e in (meta["entities"] or []) if e in ent]
        prov["q"] = combine(ent, present) if present else None
        for k in ("context", "note"):
            if k in meta:
                prov[k] = meta[k]
        providers[pid] = prov
    return providers


def map_data(ent: dict, territories: dict) -> dict:
    """{states, areas, providers, unmapped}: each area is one utility's service territory."""
    states = json.loads(STATE_OUTLINES.read_text())["features"]
    for f in states:
        f["properties"]["focus"] = f["properties"]["abbr"] in STATES
    areas = []
    for f in territories["features"]:
        p = f["properties"]
        coords = [[rewind(r, i == 0) for i, r in enumerate(poly)] for poly in f["geometry"]["coordinates"]]
        areas.append({"type": "Feature", "properties": {"ba": provider_for(p), "ca": p["ca"], "util": p["name"], "utype": p["type"]},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords}})
    areas.sort(key=lambda f: -sum(abs(planar_area(poly[0])) for poly in f["geometry"]["coordinates"]))
    unmapped = {label: ent[key]["gw"] for label, key in UNMAPPED.items()}
    return jsnum({"states": states, "areas": areas, "providers": provider_table(ent), "unmapped": unmapped})


# ---------------------------------------------------------------- figures

def completion(df: pd.DataFrame, mask) -> dict:
    first, last = COMPLETION_COHORT
    c = df[(df.q_year >= first) & (df.q_year <= last) & mask]
    requested = c.mw.sum()
    built = c[c.q_status == "operational"].mw.sum()
    return {"requested_gw": round(requested / 1000, 1), "operational_gw": round(built / 1000, 1),
            "requests": int(len(c)), "pct": round(100 * built / requested, 1)}


def series(df: pd.DataFrame, ent: dict, providers: dict, unmapped: dict, states: list[str]) -> dict:
    """Headline figures for one set of states. Totals sum the per-entity figures (each rounded
    to 0.1 GW), so they match the map and table to the decimal; unrounded sums are *_exact."""
    in_states = df.state.isin(states)
    active = df[(df.q_status == "active") & in_states]
    total = lambda q: round1(sum(v[q] for v in ent.values()))  # noqa: E731
    with_q = [p for p in providers.values() if p["q"]]
    regions = []
    for key, label in REGION_LABELS.items():
        members = sorted((p for p in with_q if p["plan"] == key), key=lambda p: -p["q"]["gw"])
        regions.append({"key": key, "label": label, "gw": round1(sum(p["q"]["gw"] for p in members)),
                        "providers": [{"short": p["short"], "gw": p["q"]["gw"]} for p in members]})
    unplaced = round1(sum(unmapped.values()))
    # Planning regions with queue: WestConnect, NorthernGrid, and each grid operator (CAISO, SPP) plans its own.
    operators = {"30151": "SPP", "3989": "SPP", "15143": "SPP", "28503": "SPP"}
    planning_regions = sorted({p["plan"] if p["plan"] != "operator" else operators.get(str(p["id"]), p["short"])
                               for p in with_q if p["plan"] in ("westconnect", "northerngrid", "operator")})
    first, last = COMPLETION_COHORT
    return {
        "states": states,
        "active_gw": total("gw"),
        "active_gw_exact": round(active.mw.sum() / 1000, 1),
        "active_requests": int(len(active)),
        "ia_executed_gw": total("ia"),
        "ia_executed_gw_exact": round(active[active.IA_phase_clean == "IA Executed"].mw.sum() / 1000, 1),
        "ia_executed_pct": round(100 * total("ia") / total("gw"), 1),
        "active_solar_gw": total("solar"),
        "active_gw_by_state": {s: round(active[active.state == s].mw.sum() / 1000, 1) for s in states},
        "operational_gw_all_years": round(df[in_states & (df.q_status == "operational")].mw.sum() / 1000, 1),
        "map_total_gw": round1(sum(r["gw"] for r in regions) + unplaced),
        "regions": regions,
        "unplaced_gw": unplaced,
        "unplaced": unmapped,
        "in_a_region_gw": round1(sum(r["gw"] for r in regions if r["key"] in ("westconnect", "northerngrid", "operator"))),
        "outside_any_region_gw": round1(sum(r["gw"] for r in regions if r["key"] in ("federal", "exempt"))),
        "providers_with_queue": len(with_q),
        "planning_regions_with_queue": planning_regions,
        "completion": {
            "cohort": [first, last],
            "measure": "share of requested capacity (MW) that was operational by the end of 2025",
            "southwest": completion(df, in_states),
            "ercot": completion(df, df.region == "ERCOT"),
            "us": completion(df, df.region.notna()),
        },
    }


def figures(df: pd.DataFrame, ent: dict, data: dict, sums: dict) -> dict:
    ent4 = entity_totals(df, STATES_4)
    four = series(df, ent4, provider_table(ent4), data["unmapped"], STATES_4)
    out = {
        "source": {
            "queue": "Lawrence Berkeley National Laboratory and GridTracker, Queued Up: 2026 Edition, project-level data through 2025 (CC BY 4.0)",
            "queue_url": "https://eta-publications.lbl.gov/publications/queued-2026-edition-characteristics",
            "territories": "HIFLD Open, Electric Retail Service Territories, archived on DataLumos",
            "territories_url": "https://www.datalumos.org/datalumos/project/239091",
            "input_sha256": sums,
        },
        "queue_as_of": "2025-12-31",
        "memberships_checked": load_memberships()[1],
        **series(df, ent, data["providers"], data["unmapped"], STATES),
        "four_state": {
            "label": "Arizona, Nevada, New Mexico and Utah only: the grid page's scope before Colorado was added on Nov 26, 2026. "
                     "Classifications are current, so Tri-State's 0.5 GW in New Mexico counts with SPP, not WestConnect.",
            **four,
        },
    }
    out["transmission_organizations"] = transmission_organizations(data["providers"], out["active_gw"])
    return jsnum(out)


def transmission_organizations(providers: dict, active_gw: float) -> dict:
    """BAAJA §2106 (new FPA §228 in the Senate-passed text) reaches Transmission Organizations only: here CAISO
    and SPP. The queue is as of the end of 2025, before SPP's RTO expanded west (April 1, 2026), so the SPP RTO West
    members' own queues are a separate line: whether their requests now go through SPP's process is not confirmed.
    Provider totals are the rounded ones the page's headline adds up."""
    q = {p["short"]: p["q"]["gw"] for p in providers.values() if p.get("q")}
    own = {k: q[k] for k in ("CAISO", "SPP")}
    west = {p["short"]: p["q"]["gw"] for p in providers.values()
            if p.get("q") and p["market"] == "spprto" and p["short"] != "SPP"}
    own_gw, west_gw = round1(sum(own.values())), round1(sum(west.values()))
    return {
        "label": "Active queue held by CAISO and SPP, the Transmission Organizations (FPA §3(29)) that BAAJA §2106 would "
                 "reach, end of 2025; and, separately, by the utilities that joined SPP's RTO on April 1, 2026",
        "caiso_spp_gw": own_gw,
        "caiso_spp_pct": round(100 * own_gw / active_gw, 1),
        "caiso_spp": own,
        "spp_rto_west_members_gw": west_gw,
        "spp_rto_west_members_pct": round(100 * west_gw / active_gw, 1),
        "spp_rto_west_members": dict(sorted(west.items(), key=lambda kv: -kv[1])),
        "of_active_gw": active_gw,
        "note": "Queue data predate SPP's RTO West (April 1, 2026). Whether requests in RTO West members' areas now go "
                "through SPP's generator interconnection process was not confirmed from SPP's tariff or documents.",
    }


def main() -> None:
    sums = verify_inputs()
    df = load_queue(QUEUE)
    ent = entity_totals(df, STATES)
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
    print(f"  {'/'.join(STATES)}: active {fig['active_gw']} GW, {fig['active_requests']} requests, IA executed {fig['ia_executed_gw']} GW")
    f4 = fig["four_state"]
    print(f"  {'/'.join(STATES_4)}: active {f4['active_gw']} GW, {f4['active_requests']} requests, IA executed {f4['ia_executed_gw']} GW, built {f4['completion']['southwest']['pct']}%")
    for r in fig["regions"]:
        print(f"  {r['label']:36} {r['gw']:6.1f}")
    print(f"  {'No territory on map':36} {fig['unplaced_gw']:6.1f}")
    c = fig["completion"]
    print(f"  completion {first_last(c)}: SW {c['southwest']['pct']}%, ERCOT {c['ercot']['pct']}%, US {c['us']['pct']}%")


def first_last(c: dict) -> str:
    return f"{c['cohort'][0]}–{c['cohort'][1]}"


if __name__ == "__main__":
    main()
