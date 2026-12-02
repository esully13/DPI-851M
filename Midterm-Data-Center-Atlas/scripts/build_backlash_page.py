"""Build the Backlash Next Door page (site/backlash.html).
Inputs : site/data/restriction_distance.csv (build_restriction_distance.py), site/data/policy_counties.csv,
         site/data/operating_sites.csv, site/data/state_counts.csv (build_state_counts.py),
         site/data/proposal_timing_summary.csv (analyze_proposal_timing.py), Data_Centers_Database.xlsx,
         site/data/state_regression.csv and state_regression_fitted.csv (build_state_regression.py),
         site/data/ref/county_centroids.csv, site/data/ref/us_counties_2020.csv, templates/backlash.html
Output : site/backlash.html
Run from the Midterm folder: python3 site/scripts/build_backlash_page.py"""
import json
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SITE, DATA = ROOT / "site", ROOT / "site" / "data"
def file_date(p):   # "data refreshed" = when the source file was last saved into the Midterm folder
    return date.fromtimestamp(p.stat().st_mtime).strftime("%b %-d, %Y")
SOURCE_DATES = {"fractracker_refreshed": file_date(ROOT / "Data_Centers_Database.xlsx"),
                "policy_refreshed": file_date(ROOT / "policies.csv")}
SCATTER_DW = {"ops": "cZMDe", "props": "YBLAM"}   # Datawrapper versions of the two scatter plots
RADIUS = 25.0

def rnd(x):          # round half up, the same way the page's JavaScript (Math.round) does
    return int(np.floor(float(x) + 0.5))

def nice(x):
    t = pd.to_datetime(x, errors="coerce")
    return "" if pd.isna(t) else t.strftime("%b %-d, %Y")

def miles(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 3958.8 * np.arcsin(np.sqrt(a))

ref = pd.read_csv(DATA / "ref" / "us_counties_2020.csv", dtype=str)[["postal", "state"]].drop_duplicates()
post = dict(zip(ref.state, ref.postal)); post["Lousiana"] = "LA"
cent = pd.read_csv(DATA / "ref" / "county_centroids.csv", dtype={"fips": str}).set_index("fips")
pc = pd.read_csv(DATA / "policy_counties.csv", dtype={"fips": str})
cat = pc.drop_duplicates("policy_id").set_index("policy_id").category
d = pd.read_csv(DATA / "restriction_distance.csv", dtype={"county_fips": str})
d["date"] = pd.to_datetime(d["last_action_date"], errors="coerce")
d["state"] = d["state"].replace({"Lousiana": "Louisiana"})

# proposals = every FracTracker project that is not simply Operating (same as the timing analysis)
ft = pd.read_excel(ROOT / "Data_Centers_Database.xlsx", sheet_name="FracTracker Data Centers")
ft["logged"] = pd.to_datetime(ft["date_created"], errors="coerce")
prop = ft[(ft["status"].astype(str).str.strip() != "Operating")].dropna(subset=["lat", "long", "logged"]).reset_index(drop=True)
P_lat, P_lon, P_log = prop["lat"].to_numpy(float), prop["long"].to_numpy(float), prop["logged"].to_numpy("datetime64[ns]")

recs = []
for r in d.itertuples():
    fl = [f for f in pc.loc[pc.policy_id == r.policy_id, "fips"].unique() if f in cent.index]
    link, after = None, False
    if pd.notna(r.date) and fl:
        best = None
        for f in fl:
            dist = miles(cent.at[f, "lat"], cent.at[f, "lon"], P_lat, P_lon)
            ok = (dist <= RADIUS) & (P_log < np.datetime64(r.date))
            if ok.any():
                i = int(np.argmin(np.where(ok, dist, np.inf)))
                if best is None or dist[i] < best[0]:
                    best = (dist[i], i)
        if best:
            link, after = best[1], True
    c = cent.loc[r.county_fips]
    recs.append({"id": int(r.policy_id), "place": str(r.locality).split(",")[0].strip(), "state": r.state,
                 "st": post.get(r.state, ""), "type": cat.get(r.policy_id, ""), "date": nice(r.date),
                 "t": r.date.strftime("%Y-%m-%d") if pd.notna(r.date) else "", "mi": float(r.miles_to_nearest_operating),
                 "band": r.band, "near": r.nearest_site, "nearPlace": r.nearest_site_place,
                 "lat": round(float(c.lat), 4), "lon": round(float(c.lon), 4), "p": link, "after": after})
props = [{"lat": round(float(a), 4), "lon": round(float(b), 4), "t": pd.Timestamp(t).strftime("%Y-%m-%d"), "n": str(n), "s": str(s)}
         for a, b, t, n, s in zip(prop["lat"], prop["long"], prop["logged"], prop["facility_name"], prop["status"])]
ops = pd.read_csv(DATA / "operating_sites.csv", keep_default_na=False)
sites = [{"lat": round(float(o.lat), 4), "lon": round(float(o.long), 4)} for o in ops.itertuples() if str(o.lat) not in ("", "nan")]

# quarterly counts by band (quarters before 2025 pooled)
dd = d.dropna(subset=["date"]).copy()
dd["period"] = np.where(dd["date"] < "2025-01-01", "<2025", dd["date"].dt.to_period("Q").astype(str))
order = ["<2025"] + [str(p) for p in pd.period_range("2025Q1", dd["date"].max().to_period("Q"), freq="Q")]
bands = ["Under 25 miles", "25–50 miles", "50–100 miles", "100+ miles"]
qc = dd.pivot_table(index="period", columns="band", values="policy_id", aggfunc="count", fill_value=0).reindex(index=order, columns=bands, fill_value=0)
quarters = [{"p": p, **{b: int(qc.at[p, b]) for b in bands}} for p in order]

# state scatter data and statistics
sc = pd.read_csv(DATA / "state_counts.csv")
sc["st"] = sc["State"].map(post)
def spearman(x, y):
    return float(np.corrcoef(pd.Series(x).rank(), pd.Series(y).rank())[0, 1])
def loglog(x, y):
    lx, ly = np.log10(np.asarray(x) + 1), np.log10(np.asarray(y) + 1)
    b, a = np.polyfit(lx, ly, 1)
    r2 = 1 - ((ly - (a + b * lx)) ** 2).sum() / ((ly - ly.mean()) ** 2).sum()
    return a, b, r2
scat = {}
for key, col in [("ops", "Operating sites"), ("props", "Proposals")]:
    a, b, r2 = loglog(sc[col], sc["Local restrictions"])
    scat[key] = {"rho": round(spearman(sc[col], sc["Local restrictions"]), 2), "a": a, "b": b, "r2": round(r2, 2), "dw": SCATTER_DW[key]}
states = [{"st": r.st, "name": r.State, "ops": int(r._2), "props": int(r.Proposals), "res": int(r._4)} for r in sc.itertuples()]

# negative binomial regression results (forest plot) and the states furthest from the fit
reg = pd.read_csv(DATA / "state_regression.csv")
regression = [{"model": r.model, "sample": r.sample, "n": int(r.n_states), "pred": r.predictor,
               "rr": float(r.rate_ratio_per_doubling), "lo": float(r.ci_low), "hi": float(r.ci_high),
               "pct": float(r.pct_change_per_doubling), "p": float(r.p_value)} for r in reg.itertuples()]
fitd = pd.read_csv(DATA / "state_regression_fitted.csv")
outliers = [{"name": r.State, "st": post.get(r.State, ""), "ops": int(r._2), "props": int(r.Proposals),
             "res": int(r._4), "exp": float(r.expected), "z": float(r.pearson_resid)} for r in fitd.head(8).itertuples()]
x2 = np.log2(1 + sc[["Operating sites", "Proposals"]])
regression_meta = {"r": round(float(np.corrcoef(x2.iloc[:, 0], x2.iloc[:, 1])[0, 1]), 2), "outliers": outliers}

tim = pd.read_csv(DATA / "proposal_timing_summary.csv")
tim = tim[tim.proposals == "All proposals"].set_index("group")
since = d[d["date"] >= "2024-07-01"]
stats = {"n": len(d), "median": rnd(float(d.miles_to_nearest_operating.median())),
         "under25": rnd(100 * (d.band == "Under 25 miles").mean()),
         "med_before": rnd(float(d.loc[d.date < "2026-01-01", "miles_to_nearest_operating"].median())),
         "med_2026": rnd(float(d.loc[d.date >= "2026-01-01", "miles_to_nearest_operating"].median())),
         "after_pct": rnd(100 * np.mean([r["after"] for r in recs if r["t"] >= "2024-07-01"])),   # same count the map shows
         "random_pct": rnd(float(tim.at["Random towns (uniform)", "share_pct"])),
         "random_lo": float(tim.at["Random towns (uniform)", "ci_low"]), "random_hi": float(tim.at["Random towns (uniform)", "ci_high"]),
         "pop_pct": rnd(float(tim.at["Random towns (population-weighted)", "share_pct"])),
         "county_pct": rnd(float(tim.at["Random county centers", "share_pct"])),
         "gap": float(tim.at["Real restrictions", "median_gap_months"]), "since_n": int(len(since)),
         "props_n": len(props), "undated": int(d["date"].isna().sum()), "latest": nice(d["date"].max())}
ft_latest = nice(pd.to_datetime(ops["date_updated"], errors="coerce").max())

html = (ROOT / "templates" / "backlash.html").read_text()
for k, v in {"__RESTRICTIONS_JSON__": json.dumps(recs, separators=(",", ":"), ensure_ascii=False),
             "__PROPOSALS_JSON__": json.dumps(props, separators=(",", ":"), ensure_ascii=False),
             "__SITES_JSON__": json.dumps(sites, separators=(",", ":")),
             "__QUARTERS_JSON__": json.dumps(quarters, separators=(",", ":"), ensure_ascii=False),
             "__STATES_JSON__": json.dumps(states, separators=(",", ":"), ensure_ascii=False),
             "__SCATTER_JSON__": json.dumps(scat),
             "__STATS_JSON__": json.dumps(stats),
             "__REGRESSION_JSON__": json.dumps(regression, ensure_ascii=False),
             "__REGMETA_JSON__": json.dumps(regression_meta, ensure_ascii=False),
             "__N__": str(len(recs)),
             "__LAST_UPDATED_ISO__": date.today().isoformat(), "__LAST_UPDATED__": date.today().strftime("%b %-d, %Y"),
             "__FT_REFRESHED__": SOURCE_DATES["fractracker_refreshed"], "__FT_LATEST__": ft_latest,
             "__POLICY_REFRESHED__": SOURCE_DATES["policy_refreshed"], "__POLICY_LATEST__": stats["latest"]}.items():
    html = html.replace(k, v)
(SITE / "backlash.html").write_text(html)
print(f"Wrote site/backlash.html: {len(recs)} restrictions ({sum(r['after'] for r in recs)} after a nearby proposal), "
      f"{len(props)} proposals, {len(sites)} operating sites; scatter {scat}")
leftover = sorted(set(__import__("re").findall(r"__[A-Z_]+__", html)))
if leftover:
    raise SystemExit(f"Unfilled placeholders in backlash.html: {leftover}")
