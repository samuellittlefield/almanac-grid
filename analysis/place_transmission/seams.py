"""Seams analysis (internal): do queue outcomes differ by planning region, or for providers outside one?

    .venv/bin/python -m analysis.place_transmission.seams > analysis/place_transmission/out/seams.md

For interconnection requests filed 2000-2020 in AZ, CO, NM, NV and UT (LBNL Queued Up 2026,
status as of the end of 2025): capacity-weighted shares operational, withdrawn, still active
and suspended, and median years from request to operation and to withdrawal, by planning
region and by provider, with ERCOT, CAISO's footprint and the US as comparators.

Providers are classified by their membership as of Nov 26, 2026 (memberships.csv), not as
of each request's filing. Writes markdown tables to stdout; the write-up is
docs/place-seams-analysis.md.
"""

from __future__ import annotations

import pandas as pd

from analysis.place_transmission.build_grid import (
    COMPLETION_COHORT, PROVIDERS, QUEUE, STATES, load_memberships, verify_inputs,
)
from analysis.place_transmission.entity_queue_totals import load_queue

REGION_ORDER = ["westconnect", "northerngrid", "operator", "federal", "exempt", "unplaced"]
REGION_LABEL = {"westconnect": "WestConnect", "northerngrid": "NorthernGrid", "operator": "CAISO or SPP plans it",
                "federal": "No region: federal", "exempt": "No region: state or city", "unplaced": "Not placed"}
MIN_N = 20  # below this many requests, rates are flagged as thin


def cohort(df: pd.DataFrame) -> pd.DataFrame:
    first, last = COMPLETION_COHORT
    return df[(df.q_year >= first) & (df.q_year <= last)].copy()


def summarize(c: pd.DataFrame) -> dict:
    mw = c.mw.sum()
    share = lambda s: round(100 * c.loc[c.q_status == s, "mw"].sum() / mw, 1) if mw else None  # noqa: E731
    op = c[(c.q_status == "operational") & c.on_date.notna()]
    wd = c[(c.q_status == "withdrawn") & c.wd_date.notna()]
    yrs = lambda d, col: ((d[col] - d.q_date).dt.days / 365.25)  # noqa: E731
    op_y, wd_y = yrs(op, "on_date"), yrs(wd, "wd_date")
    op_y, wd_y = op_y[op_y >= 0], wd_y[wd_y >= 0]
    return {
        "requests": len(c), "gw": round(mw / 1000, 1),
        "operational": share("operational"), "withdrawn": share("withdrawn"),
        "active": share("active"), "suspended": share("suspended"),
        "yrs_to_op": round(op_y.median(), 1) if len(op_y) else None, "n_op_dated": len(op_y),
        "n_op": int((c.q_status == "operational").sum()),
        "yrs_to_wd": round(wd_y.median(), 1) if len(wd_y) else None, "n_wd_dated": len(wd_y),
        "n_wd": int((c.q_status == "withdrawn").sum()),
    }


def table(rows: list[tuple[str, dict]]) -> str:
    head = ("| Group | Requests | GW requested | Operational | Withdrawn | Still active | Suspended "
            "| Median yrs to operation (dated / all operational) | Median yrs to withdrawal (dated / all withdrawn) |")
    out = [head, "|" + "---|" * 9]
    for name, s in rows:
        flag = " †" if s["requests"] < MIN_N else ""
        pct = lambda v: "—" if v is None else f"{v:.1f}%"  # noqa: E731
        yrs = lambda v, n, tot: f"{'—' if v is None else v} ({n} / {tot})"  # noqa: E731
        out.append(f"| {name}{flag} | {s['requests']:,} | {s['gw']:,.1f} | {pct(s['operational'])} | {pct(s['withdrawn'])} "
                   f"| {pct(s['active'])} | {pct(s['suspended'])} | {yrs(s['yrs_to_op'], s['n_op_dated'], s['n_op'])} "
                   f"| {yrs(s['yrs_to_wd'], s['n_wd_dated'], s['n_wd'])} |")
    return "\n".join(out)


def main() -> None:
    verify_inputs()
    df = cohort(load_queue(QUEUE))
    members, checked = load_memberships()
    entity_to = {e: m["short"] for m in PROVIDERS.values() for e in (m["entities"] or [])}
    sw = df[df.state.isin(STATES)].copy()
    sw["provider"] = sw.entity.map(entity_to).fillna("(not placed)")
    sw["plan"] = sw.provider.map(lambda p: members.get(p, {}).get("plan", "unplaced"))

    first, last = COMPLETION_COHORT
    print(f"# Seams tables: requests filed {first}–{last}, status at end of 2025\n")
    print(f"States: {', '.join(STATES)}. Memberships as checked {checked}. Shares are capacity-weighted. "
          f"† fewer than {MIN_N} requests.\n")
    print("## By planning region (current membership)\n")
    rows = [(REGION_LABEL[k], summarize(sw[sw.plan == k])) for k in REGION_ORDER if (sw.plan == k).any()]
    rows.append(("**Five states, all**", summarize(sw)))
    print(table(rows) + "\n")
    print("## Comparators\n")
    print(table([("ERCOT", summarize(df[df.region == "ERCOT"])), ("CAISO footprint (LBNL region)", summarize(df[df.region == "CAISO"])),
                 ("West, non-ISO (LBNL region)", summarize(df[df.region == "West"])), ("United States", summarize(df))]) + "\n")
    print("## By provider\n")
    order = sw.groupby("provider").mw.sum().sort_values(ascending=False).index
    prow = [(f"{p} ({REGION_LABEL[sw[sw.provider == p].plan.iloc[0]]})", summarize(sw[sw.provider == p])) for p in order]
    print(table(prow) + "\n")
    print("## By state\n")
    print(table([(s, summarize(sw[sw.state == s])) for s in STATES]) + "\n")
    print("## Requests by filing period, five states\n")
    per = [("2000–2009", sw[sw.q_year <= 2009]), ("2010–2015", sw[(sw.q_year >= 2010) & (sw.q_year <= 2015)]),
           ("2016–2020", sw[sw.q_year >= 2016])]
    print(table([(n, summarize(d)) for n, d in per]) + "\n")
    print("## Planning region × filing period (operational share)\n")
    print("| Region | 2000–2009 | 2010–2015 | 2016–2020 |\n|---|---|---|---|")
    for k in REGION_ORDER:
        r = sw[sw.plan == k]
        if r.empty:
            continue
        cells = [summarize(d[d.plan == k]) for _, d in per]
        print(f"| {REGION_LABEL[k]} | " + " | ".join(f"{c['operational']}% (n={c['requests']})" if c["requests"] else "—" for c in cells) + " |")


if __name__ == "__main__":
    main()
