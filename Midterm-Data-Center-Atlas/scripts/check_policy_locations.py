"""Check each local policy's state against (1) the county named in its
locality and (2) its source link(s). Writes a list of mismatches for review;
changes nothing in policies.csv.
Usage: python3 check_policy_locations.py <policies.csv> <out.csv>
Needs: pandas, addfips (county reference list, Census 2020)."""
import os, re, sys
import pandas as pd
import addfips

src, out = sys.argv[1], sys.argv[2]
ref = os.path.join(os.path.dirname(addfips.__file__), "data")
states = pd.read_csv(os.path.join(ref, "states.csv"))
counties = pd.read_csv(os.path.join(ref, "counties_2020.csv"))
fips2state = dict(zip(states.fips, states.name))
postal2state = {p.lower(): n for p, n in zip(states.postal, states.name)}
counties["state"] = counties.statefp.map(fips2state)

def norm(s):
    s = str(s).lower().replace(".", "").replace("'", "").replace("’", "")
    s = re.sub(r"\bsaint\b", "st", s)
    s = re.sub(r"\b(county|parish|borough|census area|municipality|city and borough)\b", "", s)
    return re.sub(r"\s+", " ", s).strip()

counties["key"] = counties.name.map(norm)
county_states = counties.groupby("key").state.apply(set).to_dict()

COUNTY_RE = re.compile(r"([A-Za-z.'’ -]+?)\s+(County|Parish|Borough)\b")
URL_RE = re.compile(r"https?://\S+")
state_slugs = sorted(((n.lower().replace(" ", "-"), n) for n in states.name),
                     key=lambda x: -len(x[0]))

def url_states(url):
    """States named in a URL: full state names in the path/host, and
    state .gov / .us hosts such as starke.in.gov or co.x.oh.us."""
    found = set()
    u = url.lower()
    host = re.sub(r"^https?://", "", u).split("/")[0]
    m = re.search(r"\.([a-z]{2})\.(gov|us)$", host) or re.search(r"\.state\.([a-z]{2})\.us$", host)
    if m and m.group(1) in postal2state:
        found.add(postal2state[m.group(1)])
    text = re.sub(r"[^a-z]+", "-", u)
    for slug, name in state_slugs:
        pat = r"(?<![a-z])" + re.escape(slug) + r"(?![a-z])"
        if re.search(pat, text):
            # ignore "washington" in county/township names and DC
            if name == "Washington" and re.search(r"washington-(county|township|dc|post|examiner)", text):
                continue
            found.add(name)
            text = re.sub(pat, "-", text)   # so "virginia" inside "west-virginia" isn't re-counted
    return found

def url_counties(url):
    text = re.sub(r"[^a-z]+", "-", url.lower())
    return {m.replace("-", " ") for m in re.findall(r"([a-z]+(?:-[a-z]+)?)-county", text)}

rows = []
df = pd.read_csv(src)
local = df[df.level_of_government == "Local"]
for _, r in local.iterrows():
    st = r.state
    issues = []
    # 1) county named in the locality
    m = COUNTY_RE.search(str(r.locality))
    if m:
        key = norm(m.group(1).split(",")[-1])
        homes = county_states.get(key, set())
        if not homes:
            issues.append(f"county '{m.group(0).strip()}' not found in any state")
        elif st not in homes:
            issues.append(f"county '{m.group(0).strip()}' is not in {st}; exists in {', '.join(sorted(homes))}")
    # 2) source links
    links = []
    for c in ["source_info", "url", "url2", "url3"]:
        if pd.notna(r.get(c)):
            links += URL_RE.findall(str(r[c]))
    for u in links:
        named = url_states(u)
        if named and st not in named:
            issues.append(f"link names {', '.join(sorted(named))}: {u}")
        for c in url_counties(u):
            key = norm(c)
            # two-word slug may include a leading word; try the last word too
            cands = [key, key.split()[-1]]
            homes = set().union(*(county_states.get(k, set()) for k in cands))
            if homes and st not in homes:
                issues.append(f"link names '{c.title()} County' (only in {', '.join(sorted(homes))}): {u}")
    if not links:
        issues.append("no source link")
    if issues:
        rows.append({"id": r.id, "locality": r.locality, "state": st, "status": r.status,
                     "kept": r.status in ("Passed", "Signed/Enacted"),
                     "issues": " | ".join(dict.fromkeys(issues))})

res = pd.DataFrame(rows)
res.to_csv(out, index=False)
print(f"Checked {len(local)} local policies; {len(res)} flagged -> {out}")
