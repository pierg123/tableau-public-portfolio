# Build spec: New Jersey at Work

Rebuild of `dashboards/public-data/nj-work.html` in Tableau. `prep/build_twb_nj_work.py` writes a first version (`tableau/nj-work.twbx`); this page is the reference for finishing it or building it by hand.

## Data model

Six small CSVs in `tableau/Data/nj-work/`, each its own data source, no joins needed. To build from the tidy files in `data/public/nj-work/` instead, relate `county_monthly.csv` to `assets/nj_county_tile_positions.csv` on County.

| Source | Grain | Used by |
|---|---|---|
| `counties.csv` | county, latest month | County tiles, Labor force rank |
| `county_trend.csv` | county x month | Tile sparklines |
| `state_morris.csv` | area x month (New Jersey, Morris County) | State and Morris |
| `municipalities.csv` | municipality, latest year | Municipal strip |
| `industry_change.csv` | industry | Change since 2019 |
| `industry.csv` | industry x year | Jobs by industry |

`period` is year + (month - 1) / 12, a number that gives a continuous axis. By hand, `MAKEDATE([year], [month], 1)` is better: the axis and tooltips format themselves.

## Sheets

| Sheet | Columns | Rows | Mark | Color and labels | Sort |
|---|---|---|---|---|---|
| County tiles | `col` (discrete) | `row` (discrete) | Square | `SUM(rate)` on the NJ Work Rate ramp; label = `label` | Row 0 at the top |
| Tile sparklines | `col`, then `period` (continuous) | `row`, then `SUM(rate)` | Line | one light ink; county on Detail | same as tiles |
| State and Morris | `period` (continuous) | `SUM(rate)` | Line | `area`: New Jersey green, Morris amber | none |
| Labor force rank | `SUM(labor_force)` | `county` | Bar | `SUM(rate)` on the same ramp; label = rate | labor force, descending |
| Municipal strip | `SUM(rate)` | `county`, then `SUM(jitter)` | Circle, 80% opacity | `highlight`: Morris amber, other counties green; municipality on Detail | `AVG(county_rate)`, ascending |
| Change since 2019 | `SUM(change)` | `industry` | Bar | `direction`: Gain green, Loss violet; label = change | change, descending |
| Jobs by industry | `industry`, then `year` (continuous) | `SUM(jobs)` | Area | single green | `MIN(size_rank)`, ascending |

**Alternative to the tiles: a real map.** Give `county` the geographic role County and `state` the role State/Province, double-click `county`, set the mark to Map, and color by rate. It is more familiar; the tiles leave room for a sparkline and do not shrink Hudson or Union.

## Calculated fields

The CSVs already hold these results. Use the formulas when working from the tidy files.

- Latest month: `[Date] = {MAX([Date])}` (filter to True)
- Highlight: `IF [County] = [Selected County] THEN "Selected" ELSE "Other counties" END`, where `[Selected County]` is a string parameter, default Morris, set by a parameter action on the tiles
- Same month a year earlier: `{FIXED [Area]: SUM(IF [Date] = DATEADD('year', -1, {MAX([Date])}) THEN [Rate] END)}`
- Change since 2019: `{FIXED [Industry]: SUM(IF [Year] = {MAX([Year])} THEN [Jobs] END)} - {FIXED [Industry]: SUM(IF [Year] = 2019 THEN [Jobs] END)}`
- Direction: `IF [Change since 2019] >= 0 THEN "Gain" ELSE "Loss" END`
- Jitter: `RANDOM()` (or the supplied `jitter` column, which does not move on refresh)
- Five by two grid for the small multiples, computed along Industry: panel column `(INDEX() - 1) % 5`, panel row `INT((INDEX() - 1) / 5)`

## Dashboard layout

Fixed 1600 x 1400, background `#0d1c14`. Title and five KPI texts across the top. Left: tiles beside sparklines, then the municipal strip. Right: state line, labor force rank, change since 2019, jobs by industry. To get the sparkline inside each tile, float Tile sparklines over County tiles at the same position and size, with a transparent background. The KPI texts are typed values from the build script: replace them with sheets if the data will be refreshed.

## Palette

Surface `#0d1c14`, panel `#14281d`, line `#2b4a38`, text `#edf5ee`, secondary text `#a6bfae`. Checked on the panel color with the palette validator, all pairs: green `#1e8f6a`, amber `#d98324`, violet `#9a78d8` pass every check, and the five-step ramp passes the ordinal checks. Amber means the selected county and nothing else.

```xml
<?xml version='1.0'?>
<workbook>
  <preferences>
    <color-palette name="NJ Work" type="regular">
      <color>#1e8f6a</color><color>#d98324</color><color>#9a78d8</color>
    </color-palette>
    <color-palette name="NJ Work Rate" type="ordered-sequential">
      <color>#2c6446</color><color>#3d8258</color><color>#5aa572</color><color>#8ac78d</color><color>#c9ebb5</color>
    </color-palette>
  </preferences>
</workbook>
```

Fonts on the page are Bricolage Grotesque and Public Sans. In Tableau use Tableau Bold and Tableau Book.

## First-open checklist

- [ ] All six sources connect with no missing-file prompt (`.twbx` first; the `.twb` needs `Data/nj-work/` beside it).
- [ ] Sussex, Passaic and Bergen are in the top row and Cape May is at the bottom. If flipped, sort `row` ascending.
- [ ] Tile squares fill their cells (Size slider), and labels fit.
- [ ] Sparklines share one axis range. Hide the axes and headers. Set the line color to a light ink.
- [ ] October 2025 is a break in the lines, not a drop to zero: Format, Pane, Special Values, Marks, Hide (Break Lines).
- [ ] The rate ramp runs from dark (low) to light (high), from 2.6 to 7.0, on both tiles and bars.
- [ ] Morris is amber on the line and the strip. It has no highlight on the tiles or the ranked bars: add a border or annotation.
- [ ] Strip shows 563 dots, sorted from Hunterdon to Cape May. Hide the jitter axis. Add the county average as a per-cell reference line.
- [ ] Number formats: rate `0.0"%"` (the values are already percents), labor force and jobs in thousands, change with a plus sign.
- [ ] Industry names fit above the ten area panels.
- [ ] Spot values for November 2026: New Jersey 3.4, Morris 2.8, Hunterdon 2.6, Cape May 7.0. Jobs added 2019 to 2025: 178,400.
