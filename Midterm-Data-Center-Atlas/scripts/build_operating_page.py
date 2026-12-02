"""Build the Operating Data Centers page (site/operating.html).
Input : site/data/operating_sites.csv (from prep_fractracker.py), templates/operating.html
Output: site/operating.html, site/data/operating_by_state.csv
Run from the Midterm folder: python3 site/scripts/build_operating_page.py
Refresh dates are read from the source files' save dates."""
import json
from datetime import date
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SITE, DATA = ROOT / "site", ROOT / "site" / "data"
def file_date(p):   # "data refreshed" = when the source file was last saved into the Midterm folder
    from datetime import date as _d
    return _d.fromtimestamp(p.stat().st_mtime).strftime("%b %-d, %Y")
SOURCE_DATES = {"fractracker_refreshed": file_date(ROOT / "Data_Centers_Database.xlsx"), "policy_refreshed": file_date(ROOT / "policies.csv")}
DATAWRAPPER_ID = "go3es"   # Datawrapper symbol map of the same sites (linked under the map; data: site/data/operating_dw.csv)

s = pd.read_csv(DATA / "operating_sites.csv", keep_default_na=False)
s["lat"] = pd.to_numeric(s["lat"], errors="coerce")
s["long"] = pd.to_numeric(s["long"], errors="coerce")
s = s.dropna(subset=["lat", "long"])
s["pushback"] = s["pushback"].astype(str).str.lower().eq("true")

def mw_value(v):
    """Reported megawatts as a number: a single figure as is, a range ("615-1100") at its midpoint; blank if none."""
    import re
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", str(v))]
    if not nums:
        return None
    return round(sum(nums[:2]) / len(nums[:2]), 1)

def mw_single(v):
    """A single reported MW figure ("195", "1,200"); ranges such as "615-1100" and blanks return None."""
    import re
    t = str(v).strip()
    if not t or t.lower() == "nan" or re.search(r"\d\s*[-–]\s*\d", t):
        return None
    nums = re.findall(r"\d[\d,]*\.?\d*", t)
    return float(nums[0].replace(",", "")) if len(nums) == 1 else None

def nice(d):
    d = pd.to_datetime(d, errors="coerce")
    return "" if pd.isna(d) else d.strftime("%b %-d, %Y")

NAMES = dict(pd.read_csv(DATA / "ref" / "us_counties_2020.csv", dtype=str)[["postal", "state"]].drop_duplicates().values) \
    if "postal" in pd.read_csv(DATA / "ref" / "us_counties_2020.csv", nrows=1).columns else {}
s["state_name"] = s["state"].map(NAMES).fillna(s["state"])

sites = []
for r in s.itertuples():
    sites.append({
        "id": int(r.row), "name": r.facility_name, "op": r.operator_name, "tenant": r.tenant,
        "place": ", ".join(x for x in [r.city, r.state] if x), "county": r.county, "state": r.state_name,
        "lat": round(r.lat, 5), "lon": round(r.long, 5), "size": r.sizerank, "mw": str(r.mw) if str(r.mw) not in ("", "nan") else "", "mwv": mw_value(r.mw), "mws": mw_single(r.mw),
        "conf": r.location_confidence, "push": bool(r.pushback), "resist": r.resistance_status,
        "advocacy": r.advocacy_information,
        "links": [u for u in [r.community_group_website_1, r.community_group_website_2, r.petition_url] if u.startswith("http")],
        "power": r.power_source, "cooling": r.cooling_source, "purpose": r.purpose, "other": r.other_info,
        "sources": [u for u in r.sources.split() if u.startswith("http")],
        "updated": nice(r.date_updated),
    })

st = (s.groupby("state").agg(sites=("row", "size"),
                             big=("sizerank", lambda x: x.str.startswith(("Hyperscale", "Mega")).sum()),
                             push=("pushback", "sum"),
                             approx=("location_confidence", lambda x: (x != "High").sum()))
        .reset_index().sort_values(["sites", "state"], ascending=[False, True]))
st.to_csv(DATA / "operating_by_state.csv", index=False)

latest = nice(s["date_updated"].max())
html = (ROOT / "templates" / "operating.html").read_text()
dw_link = (f'<a href="https://datawrapper.dwcdn.net/{DATAWRAPPER_ID}/" target="_blank" rel="noopener">'
           f'Open the Datawrapper version of this map ↗</a>') if DATAWRAPPER_ID else ""
html = (html.replace("__SITES_JSON__", json.dumps(sites, separators=(",", ":")))
            .replace("__DW_LINK__", dw_link)
            .replace("__LAST_UPDATED_ISO__", date.today().isoformat())
            .replace("__LAST_UPDATED__", date.today().strftime("%b %-d, %Y"))
            .replace("__FT_REFRESHED__", SOURCE_DATES["fractracker_refreshed"])
            .replace("__FT_LATEST__", latest)
            .replace("__POLICY_REFRESHED__", SOURCE_DATES["policy_refreshed"])
            .replace("__POLICY_LATEST__", pd.to_datetime(pd.read_csv(DATA / "policies_local_enacted.csv")["last_action_date"], errors="coerce").max().strftime("%b %-d, %Y")))
(SITE / "operating.html").write_text(html)
print(f"Wrote site/operating.html: {len(sites)} sites, {s.state.nunique()} states, most recent record {latest}")
