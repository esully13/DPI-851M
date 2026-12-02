"""Local actions passed per year, by type, in wide format for a Datawrapper line chart.
Each policy counts once, under its strongest action (Ban > Moratorium > Zoning & siting rules > Other local rule),
in the year of its last recorded action date (the database's best available "date passed").
Input : site/data/policies_local_enacted.csv, site/data/policy_counties.csv
Output: site/data/actions_by_year.csv
Run from the Midterm folder: python3 site/scripts/build_actions_by_year.py"""
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "site" / "data"
pol = pd.read_csv(DATA / "policies_local_enacted.csv")
cat = pd.read_csv(DATA / "policy_counties.csv").drop_duplicates("policy_id").set_index("policy_id").category
TYPE = {"Ban": "Ban", "Moratorium in effect": "Moratorium", "Moratorium expired": "Moratorium",
        "Zoning & siting rules only": "Zoning & siting rules", "Other local rule": "Other local rule"}
pol["type"] = pol.id.map(cat).map(TYPE)
pol["year"] = pd.to_datetime(pol.last_action_date, errors="coerce").dt.year
missing = pol.year.isna().sum()
t = pol.dropna(subset=["year"]).pivot_table(index="year", columns="type", values="id", aggfunc="count", fill_value=0)
years = range(int(t.index.min()), int(t.index.max()) + 1)
cols = ["Ban", "Moratorium", "Zoning & siting rules", "Other local rule"]
t = t.reindex(index=years, columns=cols, fill_value=0)
t["Total"] = t.sum(axis=1)
t.index = t.index.astype(int).astype(str)          # years as text so Datawrapper reads them as dates, not numbers
t.index.name = "Year"
t.to_csv(DATA / "actions_by_year.csv")
print(t.to_string())
print(f"\n{int(t.Total.sum())} policies counted; {missing} without an action date left out")
