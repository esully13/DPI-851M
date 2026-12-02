"""Summarize policies.csv (Data Center Policy Database export) and keep
local policies with status Passed or Signed/Enacted.
Run from the Midterm folder: python3 site/scripts/prep_policies.py"""
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
df = pd.read_csv(ROOT / "policies.csv")

# Manual corrections, approved 2026-12-02 after site/scripts/check_policy_locations.py.
# Keyed by policy id; reapplied on every run so the weekly refresh keeps them.
# A correction is skipped if the source value has changed since (i.e. fixed upstream).
CORRECTIONS = {
    72439: {"state": "South Carolina"},  # Laurens County is in SC; source is the Laurens County Advertiser
    72570: {"locality": "Dubuque County"},
    72669: {"locality": "North Mankato, Nicollet County"},
    72772: {"locality": "Washington, Montgomery County"},
    72848: {"locality": "Royalton, Windsor County"},
    72630: {"source_info": "https://www.bigrapidsnews.com/news/article/new-ordinance-bans-data-centers-big-rapids-21225421.php"},
    # Missing sources, looked up 2026-12-02
    72606: {"source_info": "https://www.newsfromthestates.com/node/437086",
            "status": "Passed"},  # Peru, ME: Nov 3, 2026 vote passed 578-182
    72610: {"source_info": "https://www.newsfromthestates.com/node/437086"},  # Wells, ME
    72611: {"source_info": "https://www.newsfromthestates.com/node/437086"},  # Wiscasset, ME
    72688: {"source_info": "https://wrnjradio.com/developer-files-lawsuit-challenging-andover-township-data-center-ordinance/"},
    72758: {"locality": "Muhlenberg Township, Pickaway County",
            "source_info": "https://baxtel.com/news/muhlenberg-ohio-imposes-one-year-moratorium-on-new-data-center-projects"},
    72860: {"source_info": "https://pecva.org/wp-content/uploads/fauquier-data-center-policy-december-14-2023.pdf"},
}
ORIGINAL = {  # value each correction expects to replace
    72439: {"state": "Alabama"}, 72570: {"locality": "Dubeque County"},
    72669: {"locality": "North Mankato, Nicolett County"}, 72772: {"locality": "Washington, Mongtomery County"},
    72848: {"locality": "Royalton, Winsdor County"},
    72758: {"locality": "Muhlenburg, Pickaway County"},
}
df = df.set_index("id")
applied = 0
for pid, fields in CORRECTIONS.items():
    if pid not in df.index:
        print(f"Correction skipped: id {pid} no longer in policies.csv"); continue
    for col, new in fields.items():
        old = df.at[pid, col]
        expected = ORIGINAL.get(pid, {}).get(col)
        if expected is not None:
            ok = old == expected                      # still the known bad value
        elif col == "source_info":
            ok = pd.isna(old) or not str(old).startswith("http")   # still missing/broken
        else:
            ok = pd.isna(old)                         # still blank
        if not ok:
            print(f"Correction skipped: id {pid} {col} is now {old!r} (fixed upstream?)"); continue
        df.at[pid, col] = new; applied += 1
df = df.reset_index()
print(f"Applied {applied} manual corrections")
for c in ["last_action_date", "last_updated"]:
    df[c] = pd.to_datetime(df[c], errors="coerce")

# Standardize policy types. key_mechanism can hold several types separated by
# commas or slashes; synonyms are merged so each policy counts once per type.
TYPE_SYNONYMS = {
    "data center moratorium": "Moratorium",
    "moratorium": "Moratorium",
    "data center ban": "Ban",
    "ban": "Ban",
}

def standardize_types(value):
    if pd.isna(value) or not str(value).strip():
        return ""
    out = []
    for part in str(value).replace("/", ",").split(","):
        part = part.strip()
        if not part:
            continue
        name = TYPE_SYNONYMS.get(part.lower(), part)
        if name not in out:
            out.append(name)
    return "; ".join(out)

df["policy_types"] = df["key_mechanism"].map(standardize_types)

def summary(d, label):
    print(f"\n===== {label}: {len(d)} policies =====")
    print("\nBy level:\n" + d.level_of_government.value_counts(dropna=False).to_string())
    print("\nBy status:\n" + d.status.value_counts(dropna=False).to_string())
    print("\nBy status x level:\n" + pd.crosstab(d.status.fillna("(blank)"), d.level_of_government).to_string())
    types = d.policy_types.replace("", "(blank)").str.split("; ").explode()
    print("\nBy type (standardized policy_types; a policy can count in several types):\n"
          + types.value_counts().to_string())
    for c in ["last_action_date", "last_updated"]:
        print(f"\n{c}: {d[c].min():%Y-%m-%d} to {d[c].max():%Y-%m-%d} (missing {d[c].isna().sum()})")

summary(df, "All policies")
keep = df[(df.level_of_government == "Local") & df.status.isin(["Passed", "Signed/Enacted"])]
summary(keep, "Local, Passed or Signed/Enacted")
out = ROOT / "site" / "data" / "policies_local_enacted.csv"
keep.to_csv(out, index=False)
print(f"\nWrote {len(keep)} rows to {out.relative_to(ROOT)}")
