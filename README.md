# Tableau Public portfolio

Source material for demo dashboards on Tableau Public: public datasets, prep scripts, four interactive inspiration pieces built on a real Age of Empires II tournament workbook, and notes on rebuilding each chart in Tableau.

## Layout

```
dashboards/      four self-contained HTML dashboards (D3) + dc3.json they read
  01-head-to-head-chord.html    chord diagram, sunburst, rivalry ladder
  02-civ-meta.html              tier list, beeswarm, bump chart, butterfly
  03-player-journey.html        sankey, barcode streak timeline, radar, small multiples
  04-maps-and-nations.html      hex cartogram, dumbbells, segmented bars, heat grid
data/decimation-cup-3/   CSV export of every table in the Decimation Cup 3 .twbx extract
prep/                    export_hyper.py (twbx -> csv), build_data.py (csv -> dc3.json)
assets/                  Tableau custom shapes, dashboard background, hex positions, previews
build-notes/             design tokens, Tableau preference palette, shared recipes
DATASETS.md              catalog of public datasets, health to video games
```

## The four examples

| | Dashboard | Techniques |
|---|---|---|
| ![](assets/previews/01-head-to-head-chord_thumb.png) | **Head to Head** | Directed chord diagram, zoomable sunburst, stacked rivalry ladder |
| ![](assets/previews/02-civ-meta_thumb.png) | **The Civ Meta** | Tier list with win-rate rings, force-laid beeswarm, bump chart across stages, butterfly with pick share, one slider driving every chart |
| ![](assets/previews/03-player-journey_thumb.png) | **The Road to the Final** | Sankey, barcode timeline with streak-scaled bars, radar on click, small multiples of form |
| ![](assets/previews/04-maps-and-nations_thumb.png) | **Maps and Nations** | Hex tile cartogram, dumbbell, Marimekko-style segmented bars, civ x map heat grid |

Open any file in `dashboards/` through a local web server (they fetch `dc3.json`):

```
cd dashboards && python3 -m http.server 8000
```

## Rebuilding the data

```
pip install tableauhyperapi pandas
python3 prep/export_hyper.py "Decimation Cup 3 Statistics.twbx" data/decimation-cup-3
python3 prep/build_data.py
```

## Data caveats

`players.csv` in this repo keeps Player, Country, Legion and ELO only; Discord handles from the original sheet are left out on purpose, and the original .twbx is not committed.

Player names are spelled several ways across the source sheets (fixed by an alias map in `prep/build_data.py`); 61 games have no civ recorded and 57 no map; `maps.csv` and `matches.csv` disagree on Copenhagen (9 vs 34). See `build-notes/README.md`.
