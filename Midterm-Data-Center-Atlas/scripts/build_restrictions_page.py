"""Build the Local restrictions page (site/restrictions.html).
Inputs : site/data/policy_counties.csv, site/data/policies_local_enacted.csv, site/data/county_map.csv
         templates/restrictions.html (page template, kept outside site/ so it is not published)
Output : site/restrictions.html  (self-contained: data is inlined, map is the Datawrapper embed)
         site/data/state_table.csv
Run after prep_policies.py and build_county_map.py:  python3 site/scripts/build_restrictions_page.py
Dates for the "Last updated" line are set in SOURCE_DATES below; update them on each refresh."""
import json, re
from datetime import date
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SITE, DATA = ROOT / "site", ROOT / "site" / "data"

DATAWRAPPER_ID = "AZ9ZK"
# Live charts that the static images below the map link to
LINE_CHART_ID = "PDIZH"
LINE_CHART_URL = f"https://www.datawrapper.de/_/{LINE_CHART_ID}/"   # Datawrapper line chart (site/charts/linegraph.png)
TREEMAP_ID = "31127218"
TREEMAP_URL = f"https://public.flourish.studio/visualisation/{TREEMAP_ID}/"  # Flourish treemap (site/charts/treemap.png)
def file_date(p):   # "data refreshed" = when the source file was last saved into the Midterm folder
    from datetime import date as _d
    return _d.fromtimestamp(p.stat().st_mtime).strftime("%b %-d, %Y")
SOURCE_DATES = {   # refresh = when we pulled the data; latest = most recent record date in the data
    "policy_refreshed": file_date(ROOT / "policies.csv"),
    "fractracker_refreshed": file_date(ROOT / "Data_Centers_Database.xlsx"),
}

pol = pd.read_csv(DATA / "policies_local_enacted.csv")
pc = pd.read_csv(DATA / "policy_counties.csv", dtype={"fips": str})
cm = pd.read_csv(DATA / "county_map.csv", dtype={"fips": str})
pol["state"] = pol["state"].replace({"Lousiana": "Louisiana"})
pol["last_action_date"] = pd.to_datetime(pol["last_action_date"], errors="coerce")

def first_link(r):
    for c in ["source_info", "url", "url2", "url3"]:
        if c in r and pd.notna(r[c]):
            m = re.search(r"https?://\S+", str(r[c]))
            if m:
                return m.group(0).rstrip(").,;")
    return ""

def nice(d):
    d = pd.to_datetime(d, errors="coerce")
    return "" if pd.isna(d) else d.strftime("%b %-d, %Y")

pol_by_id = pol.set_index("id")
today = pd.Timestamp(date.today())
fips_by_policy = pc.groupby("policy_id").fips.apply(lambda s: sorted(set(s))).to_dict()
cat_by_policy = pc.drop_duplicates("policy_id").set_index("policy_id").category.to_dict()
policies = []
for pid, p in pol_by_id.sort_values("last_action_date", ascending=False).iterrows():
    if pid not in fips_by_policy:
        continue
    end = pd.to_datetime(p.end_date_moratorium, errors="coerce")
    policies.append({
        "place": str(p.locality).split(",")[0].strip(),
        "state": p.state,
        "category": cat_by_policy[pid],
        "types": str(p.policy_types).replace("; ", ", "),
        "name": str(p["name"]).replace("\n", " ").strip(),
        "status": p.status,
        "passed": nice(p.last_action_date),
        "ends": nice(end) if "Moratorium" in str(p.policy_types) else "",
        "active_mor": bool("Moratorium" in str(p.policy_types) and not (pd.notna(end) and end < today)),
        "link": first_link(p),
        "fips": fips_by_policy[pid],
    })
county_names = dict(zip(cm.fips, cm.county_label))

# State table: counts of policies (not counties) by category, plus counties affected
cat = pc.drop_duplicates("policy_id")[["policy_id", "category"]]
ps = pol.merge(cat, left_on="id", right_on="policy_id", how="left")
st = ps.groupby("state").agg(
    policies=("id", "size"),
    bans=("category", lambda s: (s == "Ban").sum()),
    mor_active=("category", lambda s: (s == "Moratorium in effect").sum()),
    mor_expired=("category", lambda s: (s == "Moratorium expired").sum()),
    zoning=("category", lambda s: (s == "Zoning & siting rules only").sum()),
    other=("category", lambda s: (s == "Other local rule").sum()),
    latest=("last_action_date", "max"),
).reset_index()
ccount = pc.drop_duplicates("fips").groupby("state").fips.size().rename("counties")
st = st.merge(ccount, left_on="state", right_index=True, how="left").fillna({"counties": 0})
st["counties"] = st.counties.astype(int)
st = st.sort_values(["policies", "state"], ascending=[False, True])
st["latest_label"] = st.latest.map(nice)
st[["state", "counties", "policies", "bans", "mor_active", "mor_expired", "zoning", "other", "latest"]].to_csv(DATA / "state_table.csv", index=False)

stats = {
    "counties": len(cm), "policies": len(pol), "states": pol.state.nunique(),
    # policies whose strongest action is a moratorium still in effect (same count as the map legend and state table;
    # a policy that is both a ban and a moratorium counts as a ban)
    "mor_active": int((pc.drop_duplicates("policy_id").category == "Moratorium in effect").sum()),
    "latest_policy": nice(pol.last_action_date.max()),
}
# most recent FracTracker record (same rule as the Operating page: latest date_updated among operating sites)
ft_latest = nice(pd.to_datetime(pd.read_csv(DATA / "operating_sites.csv")["date_updated"], errors="coerce").max())
print("Moratoria in effect:", stats["mor_active"])

html = (ROOT / "templates" / "restrictions.html").read_text()
# chart descriptions written from the data, so they stay right after each refresh
yr = pd.read_csv(DATA / "actions_by_year.csv").set_index("Year")
last, prev = int(yr.index.max()), int(yr.index.max()) - 1
early_max = int(yr.loc[yr.index < prev, "Total"].max())
LINE_ALT = (f"Line chart: local data center actions passed or enacted per year, {int(yr.index.min())} to {last}, by type. "
            f"The total stays at or under {early_max} a year through {prev - 1}, rises to {int(yr.at[prev, 'Total'])} in {prev} and "
            f"{int(yr.at[last, 'Total'])} in {last}, driven by moratoria ({int(yr.at[last, 'Moratorium'])} in {last}).")
bst = pd.read_csv(DATA / "actions_by_state_type.csv")
def leaders(kind, n):
    g = bst[bst["Restriction type"] == kind].sort_values("Local policies", ascending=False).head(n)
    names = [f"{r.State} ({int(r._3)})" for r in g.itertuples()]
    return names[0] if n == 1 else ", ".join(names[:-1]) + " and " + names[-1]
TREE_ALT = (f"Treemap of local data center restrictions by type and state. Moratoria are by far the largest group, led by "
            f"{leaders('Moratorium', 4)}; zoning and siting rules are led by {leaders('Zoning & siting rules', 2)}; "
            f"bans are led by {leaders('Ban', 1)}.")
print(LINE_ALT); print(TREE_ALT)

def charts_section(embed):
    """embed=True: live Datawrapper + Flourish embeds (for the site files / GitHub Pages).
    embed=False: linked static images (for hosts that block third-party iframes, e.g. the claude.ai preview)."""
    cap = lambda text, url, label: (f'<figcaption>{text} <a href="{url}" target="_blank" rel="noopener">'
                                    f'Open the {label} in a new tab ↗</a></figcaption>')
    if embed:
        line = (f'<div class="embed"><iframe title="Local data center moratoria took off in 2026" aria-label="Interactive line chart" '
                f'id="datawrapper-chart-{LINE_CHART_ID}" src="https://datawrapper.dwcdn.net/{LINE_CHART_ID}/?dark=true" '
                f'scrolling="no" height="560" data-external="1"></iframe></div>')
        tree = (f'<div class="embed"><div class="flourish-embed flourish-hierarchy" data-src="visualisation/{TREEMAP_ID}">'
                f'<script src="https://public.flourish.studio/resources/embed.js"></script>'
                f'<noscript><img src="https://public.flourish.studio/visualisation/{TREEMAP_ID}/thumbnail" width="100%" alt="{TREE_ALT}"></noscript>'
                f'</div></div>')
    else:
        line = (f'<a class="chartlink" href="{LINE_CHART_URL}" target="_blank" rel="noopener"><img src="charts/linegraph.png" '
                f'width="1400" height="970" alt="{LINE_ALT}"></a>')
        tree = (f'<a class="chartlink" href="{TREEMAP_URL}" target="_blank" rel="noopener"><img src="charts/treemap.png" '
                f'width="794" height="579" alt="{TREE_ALT}"></a>')
    return f"""  <section class="charts" aria-label="More charts">
    <figure>{line}
      {cap("Local actions per year, by type.", LINE_CHART_URL, "Datawrapper chart")}</figure>
    <figure>{tree}
      {cap("Local restrictions by type and state.", TREEMAP_URL, "Flourish chart")}</figure>
  </section>"""

RESIZE_JS = """<script>window.addEventListener("message",function(e){var h=e.data&&e.data["datawrapper-height"];if(h)for(var id in h){var f=document.getElementById("datawrapper-chart-"+id);if(f)f.style.height=h[id]+"px";}});</script>
</body>"""

base = (html.replace("__POLICIES_JSON__", json.dumps(policies, separators=(",", ":")))
            .replace("__COUNTY_NAMES_JSON__", json.dumps(county_names, separators=(",", ":")))
            .replace("__DW_ID__", DATAWRAPPER_ID)
            .replace("__LAST_UPDATED_ISO__", date.today().isoformat())
            .replace("__LAST_UPDATED__", date.today().strftime("%b %-d, %Y"))
            .replace("__POLICY_REFRESHED__", SOURCE_DATES["policy_refreshed"])
            .replace("__POLICY_LATEST__", stats["latest_policy"])
            .replace("__FT_REFRESHED__", SOURCE_DATES["fractracker_refreshed"])
            .replace("__FT_LATEST__", ft_latest))
(SITE / "restrictions.html").write_text(
    base.replace("__CHARTS_SECTION__", charts_section(True)).replace("</body>", RESIZE_JS, 1))
(ROOT / "preview").mkdir(exist_ok=True)   # image-only copy for hosts that block embeds; not part of the site
(ROOT / "preview" / "index.html").write_text(base.replace("__CHARTS_SECTION__", charts_section(False)))
print(f"Wrote site/restrictions.html: {len(policies)} policies, {len(county_names)} counties, {len(st)} states, {stats}")
