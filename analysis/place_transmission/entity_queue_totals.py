"""Active queue in AZ, NV, NM and UT by queue entity, from LBNL's Queued Up workbook.

    python entity_queue_totals.py <lbnl_ix_queue_data_file_thru2025.xlsx> <out.json>

Capacity is each project's listed mw_1 + mw_2 + mw_3 (generation and storage);
LBNL's imputed hybrid storage is not added. GW are rounded to 0.1 per entity.
"""
import json
import sys

import pandas as pd

SHEET = "03. Complete Queue Data"
STATES = ["AZ", "NV", "NM", "UT"]


def load_queue(path) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name=SHEET, header=1)
    for c in ["mw_1", "mw_2", "mw_3"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    df["mw"] = df.mw_1 + df.mw_2 + df.mw_3
    return df


def entity_totals(df: pd.DataFrame, states: list[str] = STATES) -> dict:
    a = df[(df.q_status == "active") & (df.state.isin(states))].copy()

    def solar(r):
        return sum(m for t, m in [(r.type_1, r.mw_1), (r.type_2, r.mw_2), (r.type_3, r.mw_3)] if t == "Solar")

    a["solar"] = a.apply(solar, axis=1)
    a["ia"] = a.mw.where(a.IA_phase_clean == "IA Executed", 0)
    g = a.groupby("entity").agg(gw=("mw", "sum"), ia=("ia", "sum"), solar=("solar", "sum"), n=("mw", "size"))
    g[["gw", "ia", "solar"]] = (g[["gw", "ia", "solar"]] / 1000).round(1)
    byst = a.pivot_table(index="entity", columns="state", values="mw", aggfunc="sum").fillna(0).div(1000).round(1)
    return {e: {**{k: float(v) for k, v in g.loc[e].to_dict().items()},
                "states": {k: float(v) for k, v in byst.loc[e].to_dict().items() if v > 0}}
            for e in g.index}


if __name__ == "__main__":
    out = entity_totals(load_queue(sys.argv[1]))
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    for e, v in sorted(out.items(), key=lambda kv: -kv[1]["gw"]):
        print(f"{e:12} {v['gw']:6.1f} {v['ia']:5.1f} {v['solar']:5.1f} {int(v['n']):4}")
