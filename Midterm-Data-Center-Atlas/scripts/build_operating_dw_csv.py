"""Data for the Datawrapper symbol map of operating sites (site/data/operating_dw.csv).
Columns: name, place, lat, lon, size_class, size_value (for symbol size), pushback, location, operator.
Run after prep_fractracker.py:  python3 site/scripts/build_operating_dw_csv.py"""
from pathlib import Path
import pandas as pd
DATA = Path(__file__).resolve().parents[2] / "site" / "data"
s = pd.read_csv(DATA / "operating_sites.csv", keep_default_na=False)
VAL = {"Unknown": 1, "Small (0-10 MW)": 2, "Medium (11-50 MW)": 4, "Large (51-99 MW)": 7,
       "Hyperscale (100-999 MW)": 14, "Mega campus (>1,000 MW)": 30}
out = pd.DataFrame({
    "name": s.facility_name,
    "place": (s.city + ", " + s.state).str.strip(", "),
    "lat": s.lat, "lon": s.long,
    "size_class": s.sizerank.str.replace(r" \(.*\)", "", regex=True).replace("Unknown", "Size unknown"),
    "size_value": s.sizerank.map(VAL).fillna(1),
    "pushback": s.pushback.astype(str).str.lower().map({"true": "Community pushback"}).fillna("None reported"),
    "location": s.location_confidence.map(lambda c: "Exact" if c == "High" else f"Approximate ({c})"),
    "operator": s.operator_name,
})
out = out.sort_values(["size_value", "pushback"], ascending=[False, True])
out.to_csv(DATA / "operating_dw.csv", index=False)
print(len(out), out.pushback.value_counts().to_dict(), out.location.value_counts().to_dict())
