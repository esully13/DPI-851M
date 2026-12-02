"""Prepare FracTracker operating data centers for the Operating Data Centers page.
Input : Data_Centers_Database.xlsx (tab "FracTracker Data Centers"), in the Midterm folder.
        Refresh it by downloading Google Sheet 1JJ6kcVo-NjlAYtznwHOki2DVl4WWV6lhy-eXhFCdKKU as .xlsx.
Output: site/data/operating_sites.csv  (status Operating, all location-confidence levels)
Run from the Midterm folder: python3 site/scripts/prep_fractracker.py"""
import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Data_Centers_Database.xlsx"
OUT = ROOT / "site" / "data" / "operating_sites.csv"

df = pd.read_excel(SRC, sheet_name="FracTracker Data Centers")
df["row"] = range(2, len(df) + 2)                     # spreadsheet row, as a stable id
op = df[df["status"].astype(str).str.strip() == "Operating"].copy()

def clean(s):
    return "" if pd.isna(s) else re.sub(r"\s+", " ", str(s)).strip()

op["location_confidence"] = op["location_confidence"].map(clean).str.capitalize().replace("", "Unknown")
op["sizerank"] = op["sizerank"].map(clean).replace("", "Unknown")
op["pushback"] = op["community_pushback"].map(clean).str.capitalize().eq("Yes")
src_cols = [c for c in df.columns if c.startswith("info_source_")]
op["sources"] = op[src_cols].apply(lambda r: " ".join(clean(x) for x in r if clean(x).startswith("http")), axis=1)
for c in ["date_created", "date_updated"]:
    op[c] = pd.to_datetime(op[c], errors="coerce").dt.strftime("%Y-%m-%d")

keep = ["row", "facility_name", "operator_name", "tenant", "address", "city", "county", "state", "lat", "long",
        "sizerank", "mw", "location_confidence", "pushback", "resistance_status", "advocacy_information",
        "community_group_website_1", "community_group_website_2", "petition_url", "purpose", "power_source",
        "cooling_source", "other_info", "information_source", "sources", "date_created", "date_updated"]
out = op[keep].copy()
for c in keep:
    if out[c].dtype == object:
        out[c] = out[c].map(clean)
out.to_csv(OUT, index=False)

print(f"{len(out)} operating sites in {out.state.nunique()} states -> {OUT.relative_to(ROOT)}")
print("Size class:", out.sizerank.value_counts().to_dict())
print("Community pushback Yes:", int(out.pushback.sum()))
print("Location confidence:", out.location_confidence.value_counts().to_dict())
print("Most recent record (date_updated):", out.date_updated.max())
