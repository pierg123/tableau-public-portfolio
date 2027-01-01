# Public datasets for portfolio pieces

Ranked from "means something" to "just fun", with the shape of a dashboard each one supports. Licenses are as stated on each site at the time of writing; check before publishing.

## Tier 1: health and public policy

| Dataset | What it is | Format / size | License | Dashboard idea |
|---|---|---|---|---|
| [County Health Rankings 2025](https://www.countyhealthrankings.org/health-data/methodology-and-sources/data-documentation) | Every US county: premature death, obesity, uninsured rate, income, air quality, plus a 2010-2025 trends file. CHR&R also keeps the files on GitHub as part of an open source project. | CSV, a few MB; data dictionary XLSX | Open, attribution | County choropleth with a Morris County / Somerset County spotlight, outcomes vs factors scatter, trend small multiples |
| [CDC PLACES](https://www.cdc.gov/places/tools/explore-data-portal/index.html) | Model-based estimates of 40 chronic disease measures at county, place, ZIP (ZCTA) and census tract level. Exposes an OData feed Tableau can connect to directly. | CSV / OData | Public domain | ZIP-level hex map of NJ, measure comparisons, "pick a measure" parameter |
| [CDC U.S. Chronic Disease Indicators](https://data.cdc.gov/d/hksd-2xuw) | 100+ indicators by state and year, with confidence intervals. Direct CSV: `https://data.cdc.gov/api/views/hksd-2xuw/rows.csv?accessType=DOWNLOAD` | CSV, ~100 MB | Public domain | State ranking bump chart over years, confidence interval bands |
| [NJ-SHO crash data (CHOP)](https://njsho.chop.edu/data/download-data) | New Jersey crash, licensing and injury data behind the NJ-SHO dashboards, with documentation per view | ZIP of CSVs + PDF docs | Research use, attribution | Local, concrete, and the kind of thing an NJ employer recognizes |
| [NJSHAD](https://www-doh.nj.gov/doh-shad/) | NJ Dept of Health indicator reports and dataset queries (births, deaths, hospitalizations, BRFSS). Export to Excel from any query. | XLSX exports | Reproducible without permission, cite the site | County comparison of NJ health indicators |
| [CDC WONDER](https://wonder.cdc.gov/) | Query system for mortality, natality, cancer and more, by county and year | TXT/CSV exports | Public domain | Long-run trend stories |

## Used in the policy set

| Dataset | What it is | Format / size | License | Dashboard |
|---|---|---|---|---|
| [OMB Federal AI Use Case Inventory, 2024](https://github.com/ombegov/2024-Federal-AI-Use-Case-Inventory) and [2025](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory) | Every AI use case federal agencies reported under OMB M-24-10 (2024: rights- and safety-impacting flags, governance questions) and M-25-21 (2025: a single high-impact flag) | CSV, 1.5 MB and 0.5 MB, fetched by `prep/prep_federal_ai.py` | US federal work, public domain (no license file in the repositories) | Where Washington Uses AI |
| [NJ Department of Labor, Labor Market Information](https://www.nj.gov/labor/labormarketinformation/employment-wages/unemployment-rates-labor-force-estimates/index.shtml) | County and municipal labor force estimates (LAUS) and statewide nonfarm jobs by industry (CES), as formatted Excel files | XLSX, a few MB, fetched by `prep/prep_nj_work.py` | State public data, cite NJDOL | New Jersey at Work |
| [NJ YourMoney Agency Purchasing](https://data.nj.gov/d/ubnu-tqu7) (year-by-year) and the [multi-year file](https://data.nj.gov/d/qvvf-qhtv) | Vendor-level purchasing by department and commodity sector, FY2004 to FY2025. The multi-year file is incomplete after FY2017, so the dashboard uses the year-by-year file | Socrata CSV API, about 200k rows, fetched by `prep/prep_nj_spend.py` | NJ open data, no license stated on the page | Who New Jersey Pays |

Tried and not usable from a script: NCSL's AI legislation pages (403 to non-browser requests), the BLS public API without a registration key (daily cap), download.bls.gov (403).

## Tier 2: business and operations (closest to BI work)

| Dataset | What it is | Format / size | License | Dashboard idea |
|---|---|---|---|---|
| [DataCo Smart Supply Chain](https://data.mendeley.com/datasets/8gx2fvg2k6/3) | 180k order lines: customer, product, shipping mode, scheduled vs real delivery days, late-delivery risk, plus a clickstream log | CSV, ~90 MB | CC BY 4.0 | Supply chain control tower: on-time delivery, late-risk by region, margin by category. Reads like the Dimora work without using Dimora data |
| [Olist Brazilian E-Commerce](https://api.openml.org/d/46106) (Kaggle original) | 100k orders across 9 relational tables: orders, items, payments, reviews, sellers, geolocation | CSV, ~120 MB | CC BY-NC-SA 4.0 | Star-schema modelling demo, seller scorecards, delivery SLA |
| [Steam Games Dataset (FronkonGames)](https://huggingface.co/datasets/FronkonGames/steam-games-dataset) | 85k+ Steam titles with price, owners estimate, genres, release date, review counts | CSV/JSON/Parquet | CC BY 4.0 | Market sizing, genre treemaps, price vs reviews |
| [Steam Launch Lever Panel 2026](https://datahub.io/steam-launch-lever-panel-2026/steam-launch-lever-panel-2026) | 10k 2026 launches with week-1 revenue proxies and launch "levers" (demo, early access, price band) | CSV, 1.2 MB | CC BY 4.0 | Small, clean, recent: good for a quick "what moves week-1 revenue" piece |
| [Video Game Sales 1971-2024](https://data.mendeley.com/datasets/bh3dkzy74y/1) | 64k titles with regional sales, critic score, genre, console | CSV | CC BY 4.0 (Mendeley default, confirm on the page) | Console generation timelines, publisher market share |
| [NJ Legislative datasets (LegiScan)](https://legiscan.com/NJ/datasets) | Every NJ bill, sponsor and vote per session | CSV/JSON | CC BY 4.0 | Policy-side piece that connects to the public policy degree |

## Tier 3: Age of Empires 2 (fun, and already have one workbook)

| Dataset | What it is | Format / size | License | Dashboard idea |
|---|---|---|---|---|
| Decimation Cup 3 (this repo) | 253 games, 34 players, 45 civs, 15 maps from a community cup | CSV in `data/decimation-cup-3` | Own data | The four examples in `dashboards/` |
| [aoe2-guide open data](https://aoe2-guide.vercel.app/data) | Ranked ladder matches for the current patch: `matches.parquet` (one row per match) and `players.parquet` (one row per player per match) plus a pre-aggregated JSON of civ win/pick rates, matchup matrix and per-map stats, refreshed daily from the official community API | Parquet / JSON | "Match statistics are facts, free to use"; civ names and icons belong to Microsoft | Civ meta by ELO bracket, map pick rates, rating change distributions. Tableau reads Parquet natively since 2023.3 |
| [AoE2 object-centric event logs (Zenodo)](https://zenodo.org/records/13365584) | 100,000 matches as OCEL 2.0 event logs from an RWTH Aachen / Würzburg research project; a 10-match sample for exploring | JSON, 3.8 GB (sample a few MB) | CC BY 4.0 | Process-mining style build-order flows; heavy, use the sample |
| [Liquipedia AoE2](https://liquipedia.net/ageofempires/) | Tournament results, brackets and player pages for the pro scene | Scrape / MediaWiki API | CC BY-SA 3.0 | Pro tournament history timeline, prize pool growth |
| Nomad League (own community) | Tournament records from the Discord league | Own sheets | Own data | Same template as Decimation Cup 3 |

## Tier 4: other crowd-pleasers worth a look

- [data.gov](https://catalog.data.gov/) catalog search, filtered to CSV, for anything federal.
- [NJ Office of GIS open data](https://www.nj.gov/njgin/) for NJ shapefiles (county, municipality, school district) to pair with any NJ table above.
- [Redistricting Data Hub, New Jersey](https://redistrictingdatahub.org/?p=104) for precinct-level election results and ACS demographics in CSV and SHP.
