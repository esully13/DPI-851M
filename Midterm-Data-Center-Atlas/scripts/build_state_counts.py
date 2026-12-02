"""State counts of operating sites, proposals and local restrictions, with Spearman rank correlations.
- Operating sites: FracTracker status Operating.
- Proposals: every FracTracker project that is not simply Operating (Proposed, Pre-proposal,
  Approved/Permitted/Under construction, Cancelled, Suspended, Expanding) - the same definition as the timing analysis.
- Restrictions: local policies with status Passed or Signed/Enacted (Data Center Policy Database).
All 50 states + DC are included, with zeros. Rank correlations use the raw counts; the log-scale charts plot count + 1
so states with zero can appear, and the trend line is a least-squares fit of log10(y + 1) on log10(x + 1).
Output: site/data/state_counts.csv (also the data for the two Datawrapper scatter plots)
Run from the Midterm folder: python3 site/scripts/build_state_counts.py"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
ref = pd.read_csv(DATA / "ref" / "us_counties_2020.csv", dtype=str)[["postal", "state"]].drop_duplicates()
ref = ref[ref.postal.isin("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())]

ft = pd.read_excel(ROOT / "Data_Centers_Database.xlsx", sheet_name="FracTracker Data Centers")
ft["state"] = ft["state"].astype(str).str.strip().str.upper()
st = ft["status"].astype(str).str.strip()
ops = ft[st == "Operating"].groupby("state").size()
props = ft[st != "Operating"].groupby("state").size()
pol = pd.read_csv(DATA / "policies_local_enacted.csv")
name2post = dict(zip(ref.state, ref.postal)); name2post["Lousiana"] = "LA"
res = pol["state"].map(name2post).value_counts()

t = pd.DataFrame({"State": ref.set_index("postal")["state"]})
t["Postal"] = t.index
t["Operating sites"] = ops.reindex(t.index).fillna(0).astype(int)
t["Proposals"] = props.reindex(t.index).fillna(0).astype(int)
t["Local restrictions"] = res.reindex(t.index).fillna(0).astype(int)
for c in ["Operating sites", "Proposals", "Local restrictions"]:
    t[c + " (+1)"] = t[c] + 1
t = t.sort_values("State")

def spearman(x, y):
    rx, ry = x.rank(), y.rank()
    return float(np.corrcoef(rx, ry)[0, 1])
def perm_p(x, y, n=20000, seed=1):
    rng = np.random.default_rng(seed); r0 = abs(spearman(x, y)); ry = y.rank().to_numpy(); rx = x.rank().to_numpy()
    hits = sum(abs(np.corrcoef(rx, rng.permutation(ry))[0, 1]) >= r0 for _ in range(n))
    return (hits + 1) / (n + 1)
def fit(x, y):
    b, a = np.polyfit(np.log10(x + 1), np.log10(y + 1), 1)
    return a, b

out = []
for xc in ["Operating sites", "Proposals"]:
    rho = spearman(t[xc], t["Local restrictions"]); p = perm_p(t[xc], t["Local restrictions"])
    a, b = fit(t[xc], t["Local restrictions"])
    out.append((xc, rho, p, a, b))
t.drop(columns="Postal").to_csv(DATA / "state_counts.csv", index=False)
missing = sorted(set(ft["state"]) - set(t.index) - {"NAN"})
print(f"{len(t)} places (50 states + DC); FracTracker states not matched: {missing}")
print(t[["Operating sites", "Proposals", "Local restrictions"]].sum().to_dict())
for xc, rho, p, a, b in out:
    print(f"{xc} vs Local restrictions: Spearman rho = {rho:.2f} (permutation p = {p:.4f}); "
          f"log-log trend: log10(restrictions+1) = {a:.2f} + {b:.2f} x log10({xc.lower()}+1)")
print(t.sort_values("Local restrictions", ascending=False)[["State", "Operating sites", "Proposals", "Local restrictions"]].head(12).to_string(index=False))
