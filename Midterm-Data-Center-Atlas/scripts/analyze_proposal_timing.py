"""Did local restrictions follow FracTracker-logged proposals nearby, more than chance would predict?
For each local restriction passed since 2024-07-01, ask: before the restriction's date, had FracTracker logged
(date_created) a proposed data center within 25 miles? Compare with random U.S. towns given the same dates.

Definitions
- Restrictions: local policies, status Passed or Signed/Enacted, dated by last recorded action, on or after 2024-07-01.
  Located at the center of each county they cover (the policy data has no coordinates); qualifies if any of its counties does.
- Proposals: every FracTracker site that is not simply Operating (Proposed, Pre-proposal, Approved/Permitted/Under
  construction, Cancelled, Suspended, Expanding), i.e. every project FracTracker logged as planned. "Strict" variant:
  Proposed, Pre-proposal and Approved/Permitted/Under construction only.
- Logged = FracTracker's date_created. Gap = months from the earliest such log within 25 miles to the restriction.
- Comparison: 2,000 draws; each restriction is swapped for a random U.S. town (GeoNames populated places, mostly 500+ people;
  uniform and population-weighted) or a random county center, keeping the restriction's date.
Inputs : Data_Centers_Database.xlsx, site/data/restriction_distance.csv, site/data/policy_counties.csv,
         site/data/ref/county_centroids.csv, site/data/ref/us_towns.csv (GeoNames, CC BY 4.0)
Output : printed results and site/data/proposal_timing_summary.csv
Run from the Midterm folder: python3 site/scripts/analyze_proposal_timing.py"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
START, RADIUS, DRAWS, SEED = "2024-07-01", 25.0, 2000, 7

ft = pd.read_excel(ROOT / "Data_Centers_Database.xlsx", sheet_name="FracTracker Data Centers")
ft["logged"] = pd.to_datetime(ft["date_created"], errors="coerce")
ft = ft.dropna(subset=["lat", "long", "logged"])
ALL = ft[ft["status"].astype(str).str.strip() != "Operating"]
STRICT = ft[ft["status"].isin(["Proposed", "Pre-proposal", "Approved/Permitted/Under construction"])]

rd = pd.read_csv(DATA / "restriction_distance.csv", dtype={"county_fips": str})
rd["date"] = pd.to_datetime(rd["last_action_date"], errors="coerce")
rd = rd[rd["date"] >= START].copy()
pc = pd.read_csv(DATA / "policy_counties.csv", dtype={"fips": str})
cent = pd.read_csv(DATA / "ref" / "county_centroids.csv", dtype={"fips": str}).set_index("fips")
towns = pd.read_csv(DATA / "ref" / "us_towns.csv")

def earliest_log(lat, lon, props):
    """Earliest date_created among proposals within RADIUS miles of each point (NaT if none)."""
    lat, lon = np.radians(np.asarray(lat, float))[:, None], np.radians(np.asarray(lon, float))[:, None]
    plat, plon = np.radians(props["lat"].to_numpy(float))[None, :], np.radians(props["long"].to_numpy(float))[None, :]
    logs = props["logged"].to_numpy("datetime64[ns]")
    out = np.full(lat.shape[0], np.datetime64("NaT", "ns"), dtype="datetime64[ns]")
    for i in range(0, lat.shape[0], 2000):
        a = (np.sin((plat - lat[i:i+2000]) / 2) ** 2 +
             np.cos(lat[i:i+2000]) * np.cos(plat) * np.sin((plon - lon[i:i+2000]) / 2) ** 2)
        near = 2 * 3958.8 * np.arcsin(np.sqrt(a)) <= RADIUS
        masked = np.where(near, logs[None, :], np.datetime64("NaT", "ns"))
        out[i:i+2000] = pd.DataFrame(masked).min(axis=1).to_numpy("datetime64[ns]")
    return out

def months(a, b):
    return (pd.to_datetime(b) - pd.to_datetime(a)).dt.days / 30.44

rows = []
rng = np.random.default_rng(SEED)
dates = rd["date"].to_numpy("datetime64[ns]")
for label, props in [("All proposals", ALL), ("Strict proposals", STRICT)]:
    # real restrictions: earliest qualifying log across the counties each policy covers
    cf = sorted(set(pc["fips"]) & set(cent.index))
    c_log = pd.Series(earliest_log(cent.loc[cf, "lat"], cent.loc[cf, "lon"], props), index=cf)
    real_log = [c_log.reindex(pc.loc[pc.policy_id == pid, "fips"]).dropna().min() for pid in rd["policy_id"]]
    real_log = pd.to_datetime(pd.Series(real_log, index=rd.index))
    hit = real_log.notna() & (real_log < rd["date"])
    gaps = months(real_log[hit], rd.loc[hit, "date"])
    rows.append({"proposals": label, "group": "Real restrictions", "n": len(rd), "share_pct": round(100 * hit.mean(), 1),
                 "ci_low": None, "ci_high": None, "median_gap_months": round(float(gaps.median()), 1) if len(gaps) else None,
                 "p_value": None})
    # random comparisons
    t_log = earliest_log(towns["lat"], towns["lon"], props)
    all_c = cent.index.to_numpy()
    k_log = earliest_log(cent["lat"], cent["lon"], props)
    w = towns["population"].to_numpy(float); w = w / w.sum()
    for name, pool, weights in [("Random towns (uniform)", t_log, None), ("Random towns (population-weighted)", t_log, w),
                                ("Random county centers", k_log, None)]:
        shares, gap_meds = [], []
        for _ in range(DRAWS):
            pick = pool[rng.choice(len(pool), size=len(dates), p=weights)]
            ok = ~np.isnat(pick) & (pick < dates)
            shares.append(ok.mean())
            if ok.any():
                gap_meds.append(np.median((dates[ok] - pick[ok]).astype("timedelta64[D]").astype(float) / 30.44))
        shares = np.array(shares)
        rows.append({"proposals": label, "group": name, "n": len(dates), "share_pct": round(100 * shares.mean(), 1),
                     "ci_low": round(100 * np.percentile(shares, 2.5), 1), "ci_high": round(100 * np.percentile(shares, 97.5), 1),
                     "median_gap_months": round(float(np.median(gap_meds)), 1),
                     "p_value": round(float((shares >= hit.mean()).mean()), 4)})
out = pd.DataFrame(rows)
out.to_csv(DATA / "proposal_timing_summary.csv", index=False)
pd.set_option("display.width", 200)
print(f"Restrictions since {START}: {len(rd)} | proposals logged: all {len(ALL)}, strict {len(STRICT)} | radius {RADIUS} mi | draws {DRAWS}")
print(out.to_string(index=False))
