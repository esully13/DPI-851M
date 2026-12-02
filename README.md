Use this repository to store completed and in progress projects for class. 

## Assignment 3: DDF Funders Network Diagram

An interactive network of the funders that have co-funded programs with the Doris Duke Foundation, filterable by DDF program and grant program, with a year-by-year timeline.

- **View the diagram:** https://esully13.github.io/DPI-851M/Assignment-3/DDF-Funders-Network-Diagram.html
- **Source file:** [Assignment-3/DDF-Funders-Network-Diagram.html](Assignment-3/DDF-Funders-Network-Diagram.html)

## Midterm: Data Center Atlas

A four-page interactive website about U.S. data centers and the local pushback against them, built from FracTracker Alliance's Open U.S. Data Centers Tracker and the Data Center Policy Database (Bridges et al., 2026, https://doi.org/10.17613/PVSTG-4A775).

- **Operating Data Centers:** a zoomable map of the 536 operating data centers FracTracker lists, with community pushback highlighted, a details panel for each site and a table by state.
- **Local Restrictions:** a county map of local bans, moratoria and zoning rules, with filters, a county side panel and a state table, plus an interactive Datawrapper line chart and Flourish treemap.
- **Backlash Next Door:** animated maps of where and when restrictions passed relative to data centers and proposals, a quarterly chart, state scatter plots, a regression forest plot, takeaways and methods.
- **How Claude Made This:** how the site was built with Claude, Anthropic's AI assistant: who did what, the tools used, and the major prompts in order with what each produced.

**Open the site (use this link to view or submit it):** https://esully13.github.io/DPI-851M/Midterm-Data-Center-Atlas/

That link opens the first page; the menu at the top of every page moves between all four pages. Direct links to each page:

- https://esully13.github.io/DPI-851M/Midterm-Data-Center-Atlas/operating.html
- https://esully13.github.io/DPI-851M/Midterm-Data-Center-Atlas/restrictions.html
- https://esully13.github.io/DPI-851M/Midterm-Data-Center-Atlas/backlash.html
- https://esully13.github.io/DPI-851M/Midterm-Data-Center-Atlas/process.html

Use the `github.io` links above, not the file links in this repository: opening an `.html` file from the GitHub file list shows its code, not the working page, and opening a downloaded copy straight from your computer can stop the maps from loading. The site needs an internet connection, since its maps and charts load d3, Datawrapper and Flourish.

**What's in the folder:** [Midterm-Data-Center-Atlas/](Midterm-Data-Center-Atlas/) holds the four pages (`operating.html`, `restrictions.html`, `backlash.html`, `process.html`), `index.html` (sends visitors to the first page), the data the pages use (`data/`), static chart images (`charts/`), notes on the Datawrapper charts (`datawrapper_charts.md`) and the Python scripts that clean the data and build the pages (`scripts/`). The scripts are included for transparency; they run from the original project folder, which also holds the raw source files, with `python3 site/scripts/build_site.py`.
