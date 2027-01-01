# Build spec: Where Washington Uses AI

Rebuild of `dashboards/public-data/federal-ai.html` in Tableau. `tableau/federal-ai.twbx` is a generated first draft of the same thing (`prep/build_twb_federal_ai.py`) that has never been opened in Tableau; use it as a start or build from the CSV with this page.

## Data model

Main source: `data/public/federal-ai/use_cases.csv`, 2,133 rows, one per 2024 use case. No joins. The generated workbook uses four smaller extracts of it in `tableau/Data/federal-ai/`: `use_cases.csv` (all cases), `impacting_cases.csv` (the 351 flagged ones), `scorecard.csv` (351 cases × 6 questions, long) and `years.csv` (2024 and 2025, top 20 agencies).

| Field | Type | Role | Notes |
|---|---|---|---|
| `case_id` | integer | dimension | row number, the key |
| `agency_abbr`, `agency`, `bureau`, `use_case`, `purpose` | string | dimension | |
| `topic`, `stage`, `impact`, `developed_by`, `pii` | string | dimension | cleaned categories |
| `topic_reported`, `stage_reported`, `impact_reported` | string | dimension | as the agency wrote it; hide or keep for tooltips |
| `impact_assessment`, `independent_evaluation`, `real_world_testing`, `monitoring`, `opt_out`, `ato` | string | dimension | Yes / No / Partial, planned or other / Not applicable / Not answered |
| `extension`, `risk_scope` | string | dimension | who had to answer the risk questions |
| `is_impacting` | integer | dimension | 1 or 0 |
| `date_initiated`, `date_implemented` | date | dimension | 44% and 71% blank; not used in the views |

## Calculated fields

```
Use Cases         COUNT([case_id])
Flagged Cases     SUM([is_impacting])
Flagged Share     SUM([is_impacting]) / COUNT([case_id])
In Operation      SUM(IF [stage] = "Operation and Maintenance" THEN 1 ELSE 0 END) / COUNT([case_id])
Share Yes         SUM(IF [answer] = "Yes" THEN 1 ELSE 0 END) / COUNT([case_id])        (scorecard source)
Search Hit        CONTAINS(LOWER([use_case] + " " + [bureau] + " " + [topic]), LOWER([Search]))   (string parameter Search)
```

Set `is_impacting` to Dimension for filters; `SUM([is_impacting])` still works. In the generated extracts every row also carries `cases = 1`, so `SUM([cases])` is the count.

## Sheets

| Sheet | Columns | Rows | Mark | Color | Sort and filter |
|---|---|---|---|---|---|
| Agencies | Use Cases | `agency_abbr` | Bar | `impact` | agencies by Use Cases, descending |
| Topics | Use Cases | `topic` | Bar | `impact` | descending, then drag Other and Not stated to the end |
| Stages | Use Cases | `stage` | Bar | `impact` | manual: Initiated, Acquisition and/or Development, Implementation and Assessment, Operation and Maintenance, Retired, Other or not stated |
| Scorecard | `question`, Use Cases | `answer` | Bar, labels on | `answer` | manual: Yes, Partial, No, Not answered; filter `risk_scope` as a single-value list |
| Built by | Use Cases | `developed_by` | Bar | `impact` | manual: In-house, Contractor, Both, Not stated |
| Personal information | Use Cases | `pii` | Bar | `impact` | manual: Yes, No, Not stated |
| 2024 vs 2025 | `use_cases` | `agency_abbr` | Circle | `year` | by `agency_rank`; add a dual-axis Line with `year` on Path for the connector |
| Case table | none | `agency_abbr`, `bureau`, `use_case`, `topic`, `stage` | Text (`impact`) | `impact` | `is_impacting = 1`, Search Hit = True |

For `impact`, set the manual sort on the field itself (Default Properties > Sort): Rights-impacting, Safety-impacting, Both, Not determined, Neither. That order puts the flagged cases on the baseline in every bar; in the alphabetical default they float. Pivoting the six question columns of `use_cases.csv` in the data source pane multiplies every row by six, so do it in a second connection to the same file (or use `scorecard.csv`).

## Dashboard

Fixed 1600 × 1500, background `#0c0e22`. Zones in percent (x, y, width, height):

| Zone | x | y | w | h |
|---|---|---|---|---|
| Title and source line | 1 | 1 | 98 | 7 |
| Agencies | 1 | 9 | 36 | 44 |
| Topics / Stages | 38 | 9 / 35 | 31 | 25 / 18 |
| 2024 vs 2025 | 70 | 9 | 29 | 44 |
| Scorecard | 1 | 54 | 68 | 20 |
| Built by / Personal information | 70 | 54 / 64 | 29 | 10 |
| Case table | 1 | 75 | 98 | 24 |

Action: Dashboard > Actions > Filter, source Agencies, targets every sheet except 2024 vs 2025, run on Select, clearing shows all values, on the field `agency_abbr`. Show one impact legend at the top and hide the rest. KPI tiles are four text sheets: Use Cases, `COUNTD([agency_abbr])`, Flagged Share, In Operation (2,133, 41, 16.5%, 41.8%).

## Palette

Surface `#0c0e22`, panel `#14172f`, lines `#2c3157`, text `#eef0fb` and `#a9afd0`, accent lime `#c3ee52` (text) and `#86ae1c` (marks). The three flagged colors and the Yes / No pair pass the palette validator on the panel color; the grays are meant to recede. Put this in `Preferences.tps`:

```xml
<?xml version='1.0'?>
<workbook>
  <preferences>
    <color-palette name="Federal AI Impact" type="regular">
      <color>#3d8fe0</color><color>#cb8418</color><color>#dc4f93</color><color>#7c83ad</color><color>#4a5287</color>
    </color-palette>
    <color-palette name="Federal AI Answers" type="regular">
      <color>#86ae1c</color><color>#a9afd0</color><color>#c9453a</color><color>#4a5287</color>
    </color-palette>
  </preferences>
</workbook>
```

## Checklist for the first open

- [ ] The workbook opens, and the four text connections find `Data/federal-ai/*.csv` (the `.twbx` carries them; for the `.twb`, keep the `Data` folder beside it)
- [ ] `Agencies` shows 41 agencies and 2,133 cases in total, HHS first with 271
- [ ] Flagged cases add up to 351: Rights-impacting 131, Safety-impacting 25, Both 195
- [ ] Stages: 399, 404, 287, 892, 142 and 9, in life-cycle order
- [ ] Scorecard: six questions of 351 each; impact assessment Yes 35, ATO Yes 72 and No 115
- [ ] With `risk_scope` = Answers required, 39 cases remain and impact assessment Yes is 33
- [ ] `impact` is sorted by hand and the colors match the legend, including Not determined
- [ ] The agency action filters every sheet, across the data sources too
- [ ] The case table shows 351 rows with readable column widths, and long names wrap
- [ ] Text is light on the dark background in headers, axes, tooltips and the table
- [ ] The title zone names the source, the as-of dates and the license
- [ ] 2025 is described as "high-impact", never as rights- or safety-impacting
