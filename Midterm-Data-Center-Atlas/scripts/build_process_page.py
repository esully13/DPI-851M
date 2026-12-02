"""Build the "How Claude made this" page (site/process.html) from templates/process.html.
Fills in the menu and the source dates (same rules as the other pages).
Run from the Midterm folder: python3 site/scripts/build_process_page.py"""
from datetime import date
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SITE, DATA = ROOT / "site", ROOT / "site" / "data"


def file_date(p):   # "data refreshed" = when the source file was last saved into the Midterm folder
    return date.fromtimestamp(p.stat().st_mtime).strftime("%b %-d, %Y")


def latest(path, col):
    return pd.to_datetime(pd.read_csv(path)[col], errors="coerce").max().strftime("%b %-d, %Y")


PAGES = [("operating.html", "Operating Data Centers"), ("restrictions.html", "Local Restrictions"),
         ("backlash.html", "Backlash Next Door"), ("process.html", "How Claude Made This")]
CURRENT = ' aria-current="page"'
nav = "<nav>" + "".join(f'<a href="{h}"{CURRENT if h == "process.html" else ""}>{t}</a>' for h, t in PAGES) + "</nav>"

html = (ROOT / "templates" / "process.html").read_text()
for k, v in {"__NAV__": nav,
             "__LAST_UPDATED_ISO__": date.today().isoformat(), "__LAST_UPDATED__": date.today().strftime("%b %-d, %Y"),
             "__FT_REFRESHED__": file_date(ROOT / "Data_Centers_Database.xlsx"),
             "__FT_LATEST__": latest(DATA / "operating_sites.csv", "date_updated"),
             "__POLICY_REFRESHED__": file_date(ROOT / "policies.csv"),
             "__POLICY_LATEST__": latest(DATA / "policies_local_enacted.csv", "last_action_date")}.items():
    html = html.replace(k, v)
(SITE / "process.html").write_text(html)
print("Wrote site/process.html")
