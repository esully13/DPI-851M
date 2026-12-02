"""Build the county map data: one row per county with its strongest local action.
Strength order: Ban > Moratorium in effect > Moratorium expired > Zoning & siting rules only > Other local rule.
A moratorium is "expired" when its end_date_moratorium is before the run date;
moratoria with no end date are treated as in effect.
Input:  site/data/policies_local_enacted.csv (from prep_policies.py)
        site/data/ref/us_counties_2020.csv  (Census 2020 county list with FIPS)
Output: site/data/county_map.csv        (upload to the Datawrapper county map)
        site/data/policy_counties.csv   (one row per policy x county, for checking)
Run from the Midterm folder: python3 site/scripts/build_county_map.py"""
import re
from datetime import date
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
TODAY = pd.Timestamp(date.today())

pol = pd.read_csv(DATA / "policies_local_enacted.csv")
ref = pd.read_csv(DATA / "ref" / "us_counties_2020.csv", dtype={"fips": str})
ref["state"] = ref["state"].replace({"Rhode Island and Providence Plantations": "Rhode Island"})
ref = ref.drop_duplicates("fips")   # the reference list repeats some counties under alternate state names

STATE_FIX = {"Lousiana": "Louisiana"}   # typo in the source
pol["state"] = pol["state"].replace(STATE_FIX)

def norm(s):
    s = str(s).lower().replace(".", "").replace("'", "").replace("’", "")
    s = re.sub(r"\bsaint\b", "st", s)
    s = re.sub(r"\b(county|parish|borough|city and borough|municipality|counties)\b", "", s)
    return re.sub(r"\s+", " ", s).strip()

ref["key"] = ref.county.map(norm)
# Independent cities and consolidated city-counties are listed as "X city" in the Census file;
# keep a separate lookup so "Chesapeake" matches "Chesapeake city" but "Richmond County" does not.
lookup = {(r.state, r.key): r.fips for r in ref.itertuples()}

# Localities that name a city that is itself a county-equivalent, or a city with no county named.
CITY_COUNTY = {
    ("Alabama", "Cullman, City of Cullman"): ["01043"],      # Cullman County
    ("Alaska", "Anchorage"): ["02020"],
    ("Colorado", "Broomfield"): ["08014"],
    ("Colorado", "Denver"): ["08031"],
    ("Louisiana", "New Orleans"): ["22071"],                 # Orleans Parish
    ("Maryland", "Baltimore City"): ["24510"],
    ("Virginia", "Chesapeake"): ["51550"],
    ("Virginia", "Fredericksburg"): ["51630"],
    ("Virginia", "Harrisonburg"): ["51660"],
    ("Virginia", "Virginia Beach"): ["51810"],
    ("Georgia", "Athens-Clarke County"): ["13059"],          # consolidated with Clarke County
    ("Georgia", "Augusta-Richmond County"): ["13245"],       # consolidated with Richmond County
}

def counties_for(state, locality):
    loc = str(locality).strip()
    if (state, loc) in CITY_COUNTY:
        return CITY_COUNTY[(state, loc)], None
    parts = [p.strip() for p in loc.split(",")]
    # "Town, A, B Counties" -> A and B; "Town, X County" -> X; "X County" -> X
    if parts[-1].endswith("Counties"):
        names = parts[1:] if len(parts) > 2 else parts
        names = [n.replace("Counties", "") for n in names]
    else:
        names = [p for p in parts if re.search(r"\b(County|Parish|Borough)\b", p)] or [parts[-1]]
    out, miss = [], []
    for n in names:
        k = norm(n)
        f = lookup.get((state, k)) or lookup.get((state, k + " city"))
        (out.append(f) if f else miss.append(n))
    return out, (", ".join(miss) if miss else None)

def category(row):
    t = str(row.policy_types)
    if "Ban" in t:
        return "Ban"
    if "Moratorium" in t:
        end = pd.to_datetime(row.end_date_moratorium, errors="coerce")
        return "Moratorium expired" if pd.notna(end) and end < TODAY else "Moratorium in effect"
    if re.search(r"Zoning|Land Use|Setback", t):
        return "Zoning & siting rules only"
    return "Other local rule"

RANK = {"Ban": 1, "Moratorium in effect": 2, "Moratorium expired": 3,
        "Zoning & siting rules only": 4, "Other local rule": 5}

rows, unmatched = [], []
for r in pol.itertuples():
    fips, miss = counties_for(r.state, r.locality)
    if miss:
        unmatched.append((r.id, r.locality, r.state, miss))
    for f in fips:
        rows.append({"fips": f, "policy_id": r.id, "locality": r.locality, "state": r.state,
                     "name": r.name, "category": category(r), "status": r.status,
                     "end_date_moratorium": r.end_date_moratorium,
                     "last_action_date": r.last_action_date})
pc = pd.DataFrame(rows)
pc["rank"] = pc.category.map(RANK)
pc.to_csv(DATA / "policy_counties.csv", index=False)

def summarize(g):
    g = g.sort_values(["rank", "last_action_date"], ascending=[True, False])
    top = g.iloc[0]
    n_mor = g.category.str.startswith("Moratorium").sum()
    ends = pd.to_datetime(g.loc[g.category.str.startswith("Moratorium"), "end_date_moratorium"], errors="coerce").dropna()
    places = sorted(set(l.split(",")[0].strip() for l in g.locality))
    return pd.Series({
        "strongest_action": top.category,
        "policies": len(g),
        "moratoria": int(n_mor),
        "latest_moratorium_end": ends.max().strftime("%b %-d, %Y") if len(ends) else "",
        "places": "; ".join(places[:6]) + (f" and {len(places)-6} more" if len(places) > 6 else ""),
        "latest_action": pd.to_datetime(g.last_action_date, errors="coerce").max().strftime("%b %-d, %Y")
                         if pd.to_datetime(g.last_action_date, errors="coerce").notna().any() else "",
    })

cm = pc.groupby("fips")[[c for c in pc.columns if c != "fips"]].apply(summarize).reset_index()
cm = cm.merge(ref[["fips", "county", "state"]], on="fips", how="left")
cm["county_label"] = cm.county + ", " + cm.state
cm = cm[["fips", "county_label", "strongest_action", "policies", "moratoria",
         "latest_moratorium_end", "places", "latest_action"]].sort_values("fips")
cm.to_csv(DATA / "county_map.csv", index=False)

print(f"Run date {TODAY:%Y-%m-%d}: {len(pol)} policies -> {len(pc)} policy-county rows -> {len(cm)} counties")
print(cm.strongest_action.value_counts().to_string())
if unmatched:
    print("\nCould not place these localities in a county (not on the map):")
    for u in unmatched:
        print("  ", u)
