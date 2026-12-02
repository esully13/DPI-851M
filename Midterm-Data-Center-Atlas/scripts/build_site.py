"""Rebuild the whole Data Center Atlas site in one go.
Run from the Midterm folder after refreshing policies.csv and Data_Centers_Database.xlsx:
    python3 site/scripts/build_site.py
Pages: site/operating.html (Operating Data Centers), site/restrictions.html (Local Restrictions) and
site/backlash.html (Backlash Next Door);
site/index.html sends visitors to Operating Data Centers. Datawrapper/Flourish charts are refreshed separately
(see site/datawrapper_charts.md)."""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STEPS = ["prep_fractracker.py", "build_operating_dw_csv.py", "build_operating_page.py",
         "prep_policies.py", "build_county_map.py", "build_actions_by_year.py", "build_treemap_csv.py",
         "build_restrictions_page.py", "build_restriction_distance.py", "build_state_counts.py",
         "build_state_regression.py", "build_backlash_page.py", "build_process_page.py"]
for step in STEPS:
    print(f"\n== {step}")
    r = subprocess.run([sys.executable, str(ROOT / "site" / "scripts" / step)], cwd=ROOT)
    if r.returncode:
        sys.exit(f"Stopped: {step} failed")

# check that every page links to every other page and that no internal link is broken
import re
pages = ["operating.html", "restrictions.html", "backlash.html", "process.html"]
for p in pages:
    html = (ROOT / "site" / p).read_text()
    links = set(re.findall(r'href="([a-z0-9_-]+\.html)(?:#[^"]*)?"', html))
    missing = [l for l in links if not (ROOT / "site" / l).exists()]
    others = [q for q in pages if q != p and q not in links]
    print(f"{p}: links to {sorted(links)}" + (f"  BROKEN: {missing}" if missing else "") + (f"  NOT LINKED: {others}" if others else ""))
print("\nSite rebuilt.")
