# Datawrapper charts

| Chart | ID | Data file | Built by |
|---|---|---|---|
| Symbol map: operating data centers ([published](https://datawrapper.dwcdn.net/go3es/), Dec 2, 2026) | go3es | site/data/operating_dw.csv | site/scripts/build_operating_dw_csv.py |
| Line chart: local actions per year, by type ([published](https://datawrapper.dwcdn.net/PDIZH/), first published Dec 2, 2026) | PDIZH | site/data/actions_by_year.csv | site/scripts/build_actions_by_year.py |
| County map: strongest local action ([published](https://datawrapper.dwcdn.net/AZ9ZK/), first published Dec 2, 2026) | AZ9ZK | site/data/county_map.csv | site/scripts/build_county_map.py |

County map settings: basemap "USA » Counties (2018)" (us-counties-2018), key column `fips` (text, 5 digits) matched to FIPS-Code, color column `action`.
Style modeled on mappingdatacenters.com: dark mode (embed with ?dark=true), legend below.
Colors (dark-mode-invert off): Ban #ff4d5e · Moratorium in effect #4a9ff0 · Moratorium expired #40709f · Zoning & siting rules only #e9b52a · Other local rule #8a8f8c.
Intro stat line (update weekly): counties · local policies · states · moratoria still in effect.
Weekly update: rerun prep_policies.py, then build_county_map.py, re-upload county_map.csv to AZ9ZK (keep the fips column as text),
update the map's stat line and "Last updated" note, republish; then run build_restrictions_page.py.

## Local restrictions page (site/restrictions.html)
Built by site/scripts/build_restrictions_page.py from templates/restrictions.html.
The page draws its own county map (D3 + us-atlas counties, loaded from cdn.jsdelivr.net, so it needs an internet connection)
so the map can follow the filters: policy-type buttons and "Hide moratoria that have expired" recolor the map and update the
stat row, side panel and state table. Clicking (or pressing Enter on) a shaded county lists its policies in the side panel.
The published Datawrapper map AZ9ZK is linked under the map ("Open the Datawrapper version of this map") and is the shareable
version of the unfiltered map; keep it in sync on each weekly update.

## Line chart PDIZH (local actions per year)
Modeled on datawrapper.de/_/NBhpu: thick Total line with end dot, thinner type lines, direct labels at the right, no legend,
tooltips on hover, colors Ban #c8102e · Moratorium #1f6fc5 · Zoning & siting #e0a800 · Other #8a8f8c · Total #1d2421
(dark-mode-invert on, so Total shows white in dark mode). Saved copies: site/charts/actions_by_year.png (static) and
extras/actions_by_year.html (standalone embed, not part of the site).
Weekly update: rerun build_actions_by_year.py, re-upload the CSV to PDIZH, update the intro percentages and the notes dates, republish.

## Charts below the map (Dec 2, 2026)
build_restrictions_page.py writes two versions of the page:
- site/restrictions.html embeds the live charts: Datawrapper PDIZH (?dark=true) and Flourish treemap 31127218
  (Flourish background set to #141917, text #e7ebe7, republished Dec 2, 2026). Use this one for GitHub Pages.
- preview/index.html uses linked images (charts/linegraph.png, charts/treemap.png) instead, for the claude.ai preview link,
  which blocks third-party iframes. Publish that folder with charts/ and data/counties-albers-10m.json beside it.

## Symbol map go3es (Operating Data Centers page)
FracTracker sites with status Operating, all location-confidence levels (536). Basemap "USA » States" (us-states), lat/lon columns,
size by size_value (Unknown 1, Small 2, Medium 4, Large 7, Hyperscale 14, Mega 30; max size 18), color by pushback
(Community pushback #ff9a2e, None reported #6c9fd6, opacity 0.8; same colors as the page map), zoomable. Datawrapper can't dash individual outlines, so
approximate locations are named in the tooltip; the page's own map (site/operating.html) draws the dashed outlines.
