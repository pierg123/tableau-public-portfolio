# Tableau Public portfolio

Source material for demo dashboards on Tableau Public: seven interactive pieces on public data (four inspiration pieces on health, gaming, climbing and economics, and a policy set of three on federal AI use, the New Jersey labor market and New Jersey state purchasing), the prep scripts that shape each dataset, generated Tableau workbooks, image assets, and notes on rebuilding every chart in Tableau.

## The policy set

Built for applications to policy and government data roles. Each one has a prep script, tidy CSVs under `data/public/<slug>/`, a web version, a generated workbook under `tableau/`, and a build spec under `build-notes/<slug>.md` with a checklist for the first open in Tableau.

| | Dashboard | Data | Techniques |
|---|---|---|---|
| ![](assets/previews/public-data/federal-ai_thumb.png) | **Where Washington Uses AI** `dashboards/public-data/federal-ai.html` | OMB Federal AI Use Case Inventory, 2,133 use cases (2024) and 3,611 (2025), 41 agencies | Agencies ranked as stacked bars by rights and safety impact with click-to-filter, topic and life-cycle bars, a governance scorecard with answer-scope buttons, 2024 vs 2025 dumbbells, a searchable case table |
| ![](assets/previews/public-data/nj-work_thumb.png) | **New Jersey at Work** `dashboards/public-data/nj-work.html` | NJ Department of Labor LAUS and CES, 21 counties monthly since 2010, 563 municipalities, 10 supersectors since 1990 | County tile grid with a sparkline in every tile, state vs Morris County line with a gap for the missing month, municipal strip plot, diverging bars since 2019, industry small multiples |
| ![](assets/previews/public-data/nj-spend_thumb.png) | **Who New Jersey Pays** `dashboards/public-data/nj-spend.html` | NJ YourMoney agency purchasing, FY2004 to FY2025, about 654k vendor-year rows (FY2026 partial, left out) | Stacked area by agency with a share toggle, sector treemap, top-vendor bump chart, vendor concentration lollipops, agency by sector heat grid, vendor search |

## The four examples

| | Dashboard | Data | Techniques |
|---|---|---|---|
| ![](assets/previews/public-data/health_thumb.png) | **The County Line** `dashboards/public-data/health.html` | County Health Rankings 2025, 3,068 counties | Tile grid map with a sparkline in every state tile, strip plot of every county by state, log-income bubble scatter, within-state range bars, click-to-select state |
| ![](assets/previews/public-data/steam_thumb.png) | **The Steam Flood** `dashboards/public-data/steam.html` | Steam Games Dataset, 148k games 2006–2026 | Streamgraph of releases by genre, circle-packed constellation of the 120 most-owned games, radial month × year heatmap, price × rating heat grid with playtime rings, long-tail 100% area |
| ![](assets/previews/public-data/climb_thumb.png) | **Vertical America** `dashboards/public-data/climb.html` | OpenBeta ratings, 1.9M ratings on 100k routes | Back-to-back grade pyramid, diverging tile map (sport vs trad), ridgeline of stars by grade, chord diagram of climbers crossing state lines, Bayesian-weighted classics dot plot |
| ![](assets/previews/public-data/econ_thumb.png) | **The Long Game** `dashboards/public-data/econ.html` | World Bank GDP + population 1960–2025, 212 economies | Animated bar chart race with play/scrub, growth stripes heat strip, continent-share streamgraph, China ÷ US ratio, Gapminder bubbles with a year slider |

Every dashboard ends with a "How to build these in Tableau" panel: calculated fields, scaffold joins, table calcs and the Pages-shelf tricks for the animated ones.

## Layout

```
dashboards/public-data/      the seven dashboards + the JSON each one reads
dashboards/decimation-cup-3/ earlier set built on a community tournament workbook (chord, sankey, hex map...)
prep/                        fetch_public.sh (downloads the big sources), prep_*.py (source -> JSON), build_twb*.py (JSON -> .twb/.twbx), twb.py (the workbook writer), export_hyper.py (twbx -> csv)
tableau/                     generated .twb and .twbx for every dashboard, with their CSVs under tableau/Data/
data/public/                 small sources committed (GDP, population, country codes, the three policy datasets) + READMEs with links and licenses
assets/backgrounds/          growth stripes poster, US tile map template, dark dashboard background
assets/shapes/               Tableau custom shapes: genre icons, climbing type icons, hexagon, win-rate rings
assets/state_tile_positions.csv, assets/nj_county_tile_positions.csv, assets/hex_positions.csv   lookup tables for tile and hex maps
build-notes/                 design tokens, Tableau preference palette, shared recipes, and a build spec per policy dashboard
DATASETS.md                  catalog of more public datasets, health to video games
```

Open any dashboard through a local web server (they fetch their JSON):

```
cd dashboards/public-data && python3 -m http.server 8000
```

## Rebuilding the data

```
pip install pandas matplotlib openpyxl
./prep/fetch_public.sh        # about 630 MB of downloads, then writes the four JSON files
python3 prep/prep_federal_ai.py   # policy set: each script downloads its own small sources
python3 prep/prep_nj_work.py
python3 prep/prep_nj_spend.py
python3 prep/build_twb.py                # workbooks for the four examples
python3 prep/build_twb_federal_ai.py     # and one script per policy dashboard
python3 prep/build_twb_nj_work.py
python3 prep/build_twb_nj_spend.py
```

The generated workbooks have not been opened in Tableau yet (Tableau was not installed where they were built). Each build spec in `build-notes/` lists what to check at first open. One known risk in the earlier set: `health()` and `climb()` write tile rows as negative numbers without a sort, so those tile maps may open upside down; sort the row field descending if they do.

## Data notes

- Health: life expectancy is NCHS 2020–2022; the premature-death trend in the tiles comes from the CHR trends file, where this measure's value sits in the CI columns (used as their midpoint). Two expected columns (air pollution, rural) are absent from the 2025 analytic file.
- Steam: playtests, demos, soundtracks and server tools are removed; 2026 includes announced titles and is treated as partial. Owner counts are SteamSpy range midpoints.
- Climbing: the ratings dump covers 41 states; boulders are mostly in a separate file, so the route pyramid is sport and trad only. User IDs are hashed, which is what makes the cross-state chord possible.
- Economics: current US dollars, not inflation-adjusted. Aggregates (regions, income groups) are dropped by requiring a region from the country-codes lookup.
- Federal AI: 2024 and 2025 are not like for like. 2024 flags rights- or safety-impacting cases; 2025 uses a single high-impact flag and moved common commercial tools to a separate file. Most governance questions are blank because OMB only required them of live cases without an extension; the scorecard has buttons for that. See `data/public/federal-ai/README.md`.
- NJ labor: monthly county rates are not seasonally adjusted; October 2025 has no estimate (federal shutdown) and lines break there; Walpack is dropped (labor force 0). Latest month November 2026.
- NJ purchasing: "purchasing" includes committed and set-aside money, not only payments. The multi-year file on data.nj.gov holds only 18 to 22% of FY2024 and FY2025, so the page is built on the year-by-year file; `data/public/nj-spend/year_status.csv` keeps the comparison. Vendor names are cut at 30 characters in the source and partly repaired. The vendor count falls from about 20,700 (FY2004) to 1,569 (FY2025) while dollars hold up, with no explanation from the State; sectors are 31 broad ones through FY2015 and about 250 finer ones from FY2019, so sector trends are not shown.
