# Who New Jersey Pays: build spec

Rebuild of `dashboards/public-data/nj-spend.html` in Tableau. A first workbook is in `tableau/nj-spend.twbx`, written by `prep/build_twb_nj_spend.py`; it has never been opened in Tableau.

## Source and years

YourMoney Agency Purchasing, [data.nj.gov/d/ubnu-tqu7](https://data.nj.gov/d/ubnu-tqu7), NJ Division of Purchase and Property, as of September 3, 2026. New Jersey fiscal years run July to June, so FY2025 is July 2024 to June 2025. **FY2025 is the latest complete year.** FY2026 holds 44% of FY2025, looks partial and is left out of the workbook.[^1]

[^1]: The State's multi-year file (`qvvf-qhtv`) looks easier to use but is incomplete from FY2018 on, down to 18% of FY2025. The evidence is in `data/public/nj-spend/year_status.csv`.

## Data model

Six unrelated CSVs under `tableau/Data/nj-spend/`, one data source each, no joins. All amounts are nominal dollars.

| Data source | File | Grain |
|---|---|---|
| Agency by year | `agency_year.csv` | fiscal year, agency group (8 + Other) |
| Sectors FY2025 | `sectors_latest.csv` | sector |
| Top vendors by year | `top_vendors.csv` | fiscal year, vendor (top 15, FY2016 to FY2025) |
| Vendor concentration FY2025 | `vendor_concentration.csv` | agency with $1M or more |
| Agency by sector FY2025 | `agency_sector.csv` | agency, sector (31 largest of 247) |
| Vendors FY2025 | `vendors_latest.csv` | vendor, agency, sector, $1,000 or more |

## Sheets

1. **Purchasing by agency / Agency share.** Area. Columns: `fiscal_year` (continuous dimension). Rows: `SUM([amount])`, or `SUM([share])` with the axis fixed 0 to 1. Color: `agency_group`, manual order Human Services first, Other last. To merge the two, make a string parameter `Scale` (Dollars, Share) and use `CASE [Scale] WHEN "Dollars" THEN SUM([amount]) ELSE SUM([share]) END`.
2. **Sector treemap.** Square. Size and Color: `SUM([amount])`. Label: `sector`, `SUM([amount])`. Rows and Columns empty. There are 247 sectors; label only the largest, or group those under $20M as All other. Copper ramp, start 0.
3. **Top vendors bump.** Line plus Circle on a dual axis, synchronized. Columns: `fiscal_year`. Rows: `AVG([rank])`, axis reversed, fixed 0.5 to 15.5. Detail: `vendor`. The workbook ships with `rank_down` (the rank times minus one) instead, because the writer cannot reverse an axis. From all vendors instead of the top 15: `RANK_UNIQUE(SUM([amount]))`, Compute Using = `vendor`, then filter that field to 15 or less. Color: `highlight`. Add a Highlight action on `vendor`, on hover. Label line ends only. Where a vendor leaves the top fifteen, Tableau may join the line across the gap; if the break matters, add rows with an empty rank and set Special Values to Hide (Break Lines).
4. **Vendor concentration.** Rows: `agency`, sorted by `SUM([top10_share])` descending. Columns: `SUM([top10_share])` twice, dual axis, synchronized: a thin Bar `#8a6a5c` and a Circle `#cf8058` with `SUM([total])` on Size. From row-level data:
   `Vendor total: { FIXED [agency], [vendor] : SUM([amount]) }`, then per vendor `RANK_UNIQUE(SUM([amount]))` along `vendor`, and `WINDOW_SUM(IF [Rank] <= 10 THEN SUM([amount]) END) / WINDOW_SUM(SUM([amount]))`.
5. **Agency by sector.** Square, sized to fill the cell. Columns: `agency` by `MAX([agency_total])` descending. Rows: `sector` by `MAX([sector_total])` descending. Color: `SUM([log_amount])`, or `LOG(SUM([amount]))`, copper ramp fixed 3 to 9 ($1K to $1B). Label: `SUM([millions])`, shown only when `SUM([millions]) >= 1`.
6. **Vendor lookup.** Text. Rows: `vendor`, `agency`, `sector`. Text: `SUM([amount])` as currency, no decimals. Sort `vendor` by amount. Show the `vendor` filter as Wildcard Match.

## Layout

Fixed 1600 x 1400, background `#1d2632`. Title left and four KPI texts right (10%); the two area sheets side by side (28%); treemap, concentration and bump (28%); heat grid and lookup (33%). Keep the line about the partial FY2026 in the header.

## Palette

Surface `#1d2632`, panel `#273241`, line `#3e4d61`, text `#f1f4f8` and `#b4c0cf`, accent copper `#cf8058`, highlight `#f0b08c`. The eight agency colors pass the palette validator on `#273241` in stack order (worst neighbors: color-blind distance 10.7, normal vision 15.4). Other is a neutral gray and stands outside that check. The copper ramp passes the validator's ordinal check (darkest step 2.01:1 on the panel).

```xml
<?xml version='1.0'?>
<workbook>
  <preferences>
    <color-palette name="NJ Spend Agencies" type="regular">
      <color>#cf8058</color><color>#9a86ee</color><color>#dd6688</color><color>#4a9be0</color><color>#86a83a</color><color>#3fa7c4</color><color>#b8982a</color><color>#3aa98a</color><color>#6f7f94</color>
    </color-palette>
    <color-palette name="NJ Spend Copper" type="ordered-sequential">
      <color>#7d5544</color><color>#a96f53</color><color>#d98d65</color><color>#f8d5b8</color>
    </color-palette>
  </preferences>
</workbook>
```

## Check on first open

- [ ] All six data sources connect from the `.twbx`; years are whole numbers, amounts are decimals
- [ ] Area sheets stack, the order is Human Services to Other, colors are mapped by name
- [ ] The area sheets end at FY2025
- [ ] Treemap draws as a treemap, not one square; labels fit
- [ ] Bump: one line per vendor, rank 1 on top, axis header hidden or relabeled, labels at line ends only, circles added
- [ ] Concentration: sorted, dots of sensible size, percent format, bar added for the stem
- [ ] Heat grid: squares fill the cells, sorts hold, agency headings turned
- [ ] Lookup: currency format, the Wildcard Match filter is shown
- [ ] Axis titles, number formats and tooltips read as words, not field names
- [ ] KPI texts are typed values: $3.24B, 1,569 vendors, Treasury $722M, Dell Marketing L.P. $183M
- [ ] Totals: FY2025 sums to $3,240,824,428; Treasury to $722,426,557; Dell Marketing L.P. to $182,556,361
- [ ] Add a phone layout
