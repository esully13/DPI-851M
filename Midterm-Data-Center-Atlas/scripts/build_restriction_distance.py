"""Distance from each local restriction to the nearest operating data center, in bands, by quarter.
Location of a restriction = the geographic center of its county (the policy data has no coordinates).
For a policy covering several counties, the county closest to an operating site is used.
Operating data centers = FracTracker sites with status Operating (all location-confidence levels).
Quarter = quarter of the policy's last recorded action date (the database's best "date passed").
Inputs : site/data/policies_local_enacted.csv, site/data/policy_counties.csv, site/data/operating_sites.csv,
         site/data/ref/county_centroids.csv (county centers from the Census county shapes in us-atlas)
Outputs: site/data/restriction_distance.csv  (one row per policy)
         site/data/restriction_distance_by_quarter.csv  (counts and shares per quarter, wide, for charts)
Run from the Midterm folder: python3 site/scripts/build_restriction_distance.py"""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "site" / "data"
pol = pd.read_csv(DATA / "policies_local_enacted.csv")
pc = pd.read_csv(DATA / "policy_counties.csv", dtype={"fips": str})
ops = pd.read_csv(DATA / "operating_sites.csv")
cent = pd.read_csv(DATA / "ref" / "county_centroids.csv", dtype={"fips": str}).set_index("fips")

R = 3958.8  # Earth radius, miles
def nearest_miles(lat, lon):
    la1, lo1 = np.radians(lat), np.radians(lon)
    la2, lo2 = np.radians(ops["lat"].to_numpy()), np.radians(ops["long"].to_numpy())
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    d = 2 * R * np.arcsin(np.sqrt(a))
    i = int(np.argmin(d))
    return d[i], ops.iloc[i]

BANDS = [(0, 25, "Under 25 miles"), (25, 50, "25–50 miles"), (50, 100, "50–100 miles"), (100, np.inf, "100+ miles")]
def band(m):
    return next(lbl for lo, hi, lbl in BANDS if lo <= m < hi)

rows, missing = [], []
for p in pol.itertuples():
    fl = pc.loc[pc.policy_id == p.id, "fips"].unique()
    best = None
    for f in fl:
        if f not in cent.index:
            continue
        m, site = nearest_miles(cent.at[f, "lat"], cent.at[f, "lon"])
        if best is None or m < best[0]:
            best = (m, site, f)
    if best is None:
        missing.append(p.id); continue
    m, site, f = best
    rows.append({"policy_id": p.id, "locality": p.locality, "state": p.state, "policy_types": p.policy_types,
                 "last_action_date": p.last_action_date, "county_fips": f, "miles_to_nearest_operating": round(m, 1),
                 "band": band(m), "nearest_site": site.facility_name, "nearest_site_place": f"{site.city}, {site.state}"})
d = pd.DataFrame(rows)
d["date"] = pd.to_datetime(d.last_action_date, errors="coerce")
undated = int(d.date.isna().sum())
d["quarter"] = d.date.dt.to_period("Q").astype(str).str.replace("Q", " Q", regex=False)
d.drop(columns="date").to_csv(DATA / "restriction_distance.csv", index=False)

labels = [b[2] for b in BANDS]
q = (d.dropna(subset=["last_action_date"]).loc[d.quarter != "NaT"]
       .pivot_table(index="quarter", columns="band", values="policy_id", aggfunc="count", fill_value=0)
       .reindex(columns=labels, fill_value=0))
q.index.name = "Quarter"
q["Total"] = q.sum(axis=1)
shares = q[labels].div(q["Total"], axis=0).mul(100).round(1).add_suffix(" (%)")
out = pd.concat([q, shares], axis=1)
out.to_csv(DATA / "restriction_distance_by_quarter.csv")

print(f"{len(d)} policies placed ({len(missing)} unplaced, {undated} undated left out of the quarterly table)")
print("Overall:", d.band.value_counts().reindex(labels).to_dict(), "median miles", round(d.miles_to_nearest_operating.median(), 1))
pd.set_option("display.width", 200)
print(out.to_string())

# Chart-ready version: quarters before 2025 pooled (too few per quarter), every quarter from 2025 on (empty ones kept).
dd = d[d.quarter != "NaT"].copy()
dd["period"] = np.where(dd.date < "2025-01-01", "2019–2024", dd.quarter)
allq = [str(p).replace("Q", " Q") for p in pd.period_range("2025Q1", dd.date.max().to_period("Q"), freq="Q")]
c = (dd.pivot_table(index="period", columns="band", values="policy_id", aggfunc="count", fill_value=0)
       .reindex(index=["2019–2024"] + allq, columns=labels, fill_value=0))
c.index.name = "Period"
c["Policies"] = c.sum(axis=1)
pct = c[labels].div(c["Policies"].where(c["Policies"] > 0), axis=0).mul(100).round(1)
pct["Policies"] = c["Policies"]
pct.to_csv(DATA / "restriction_distance_chart.csv")
print("\nChart data (shares %, n):\n" + pct.to_string())
