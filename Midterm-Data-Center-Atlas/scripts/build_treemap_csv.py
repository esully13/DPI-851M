"""Local actions by restriction type and state, for a Flourish treemap (Hierarchy template, treemap layout).
Structure matches public.flourish.studio/visualisation/31003026: one row per type x state, with
  Restriction type | State | Local policies
In Flourish: Nest by = Restriction type, then State; Size by = Local policies; Color by = Restriction type
(custom palette: Moratorium #1f6fc5, Zoning & siting rules #f0b400, Ban #c8102e, Other local rule #8a8f8c).
Each policy counts once, under its strongest action (moratoria in effect and expired are combined).
Input : site/data/policies_local_enacted.csv, site/data/policy_counties.csv
Output: site/data/actions_by_state_type.csv
Run from the Midterm folder: python3 site/scripts/build_treemap_csv.py"""
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "site" / "data"
pol = pd.read_csv(DATA / "policies_local_enacted.csv")
pol["state"] = pol["state"].replace({"Lousiana": "Louisiana"})
cat = pd.read_csv(DATA / "policy_counties.csv").drop_duplicates("policy_id").set_index("policy_id").category
TYPE = {"Ban": "Ban", "Moratorium in effect": "Moratorium", "Moratorium expired": "Moratorium",
        "Zoning & siting rules only": "Zoning & siting rules", "Other local rule": "Other local rule"}
pol["Restriction type"] = pol.id.map(cat).map(TYPE)
order = ["Moratorium", "Zoning & siting rules", "Ban", "Other local rule"]
t = (pol.groupby(["Restriction type", "state"]).size().rename("Local policies").reset_index()
        .rename(columns={"state": "State"}))
t["_o"] = t["Restriction type"].map(order.index)
t = t.sort_values(["_o", "Local policies", "State"], ascending=[True, False, True]).drop(columns="_o")
t.to_csv(DATA / "actions_by_state_type.csv", index=False)
print(f"{len(t)} rows, {t.State.nunique()} states, {t['Local policies'].sum()} policies")
print(t.groupby("Restriction type", sort=False)["Local policies"].agg(["sum", "size"]).to_string())
