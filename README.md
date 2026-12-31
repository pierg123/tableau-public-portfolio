# Tableau Public portfolio

Source material for demo dashboards on Tableau Public: four interactive inspiration pieces on public data (health, gaming industry, rock climbing, economics), the prep scripts that shape each dataset, image assets for Tableau, and notes on rebuilding every chart in Tableau.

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
dashboards/public-data/      the four examples + the JSON each one reads
dashboards/decimation-cup-3/ earlier set built on a community tournament workbook (chord, sankey, hex map...)
prep/                        fetch_public.sh (downloads the big sources), prep_*.py (source -> JSON), export_hyper.py (twbx -> csv)
data/public/                 small sources committed (GDP, population, country codes) + README with links and licenses for the rest
assets/backgrounds/          growth stripes poster, US tile map template, dark dashboard background
assets/shapes/               Tableau custom shapes: genre icons, climbing type icons, hexagon, win-rate rings
assets/state_tile_positions.csv, assets/hex_positions.csv   lookup tables for tile and hex maps
build-notes/                 design tokens, Tableau preference palette, shared recipes
DATASETS.md                  catalog of more public datasets, health to video games
```

Open any dashboard through a local web server (they fetch their JSON):

```
cd dashboards/public-data && python3 -m http.server 8000
```

## Rebuilding the data

```
pip install pandas matplotlib
./prep/fetch_public.sh        # about 630 MB of downloads, then writes the four JSON files
```

## Data notes

- Health: life expectancy is NCHS 2020–2022; the premature-death trend in the tiles comes from the CHR trends file, where this measure's value sits in the CI columns (used as their midpoint). Two expected columns (air pollution, rural) are absent from the 2025 analytic file.
- Steam: playtests, demos, soundtracks and server tools are removed; 2026 includes announced titles and is treated as partial. Owner counts are SteamSpy range midpoints.
- Climbing: the ratings dump covers 41 states; boulders are mostly in a separate file, so the route pyramid is sport and trad only. User IDs are hashed, which is what makes the cross-state chord possible.
- Economics: current US dollars, not inflation-adjusted. Aggregates (regions, income groups) are dropped by requiring a region from the country-codes lookup.
