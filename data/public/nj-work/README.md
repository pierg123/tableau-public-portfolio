# New Jersey at Work: source data

Source: New Jersey Department of Labor and Workforce Development, Labor Market Information, https://www.nj.gov/labor/labormarketinformation/ (public state data; cite NJDOL). Written by `prep/prep_nj_work.py`, which downloads the files again on every run.

**As of November 2026** (monthly file dated 30 December 2026, 2025 benchmark). Annual figures run through 2025.

| File here | Rows | Columns | Built from |
|---|---|---|---|
| `county_monthly.csv` | 21 counties x 202 months | county, year, month, labor_force, employed, unemployed, rate | `lfmth.xlsx`, both `lfmnth Historical data` files |
| `state_monthly.csv` | 202 months | year, month, and the same four measures | the New Jersey block of the same files |
| `county_annual.csv` | 21 counties + New Jersey, 1990 to 2025 | county, year, and the same four measures (counts from 2010 only) | `unemp_anavg.xlsx` for the rates, `All Muni Annual Averages` for the counts |
| `municipal_annual.csv` | 563 municipalities in 2025, from 2010 | municipality, county, year, rate, labor_force, employed, unemployed | `All Muni Annual Averages 2010-2025.xlsx` |
| `state_industry_annual.csv` | ten supersectors + total nonfarm, 1990 to 2025 | industry, year, jobs | `stateann.xlsx` |

## Source URLs

Base: `https://www.nj.gov/labor/labormarketinformation/assets/PDFs/employ/`

- `uirate/lfmth.xlsx`
- `uirate/lfmnth%20Historical%20data%202010-2019.xlsx`
- `uirate/lfmnth%20Historical%20data%202020-2025.xlsx`
- `uirate/All%20Muni%20Annual%20Averages%202010-2025.xlsx`
- `uirate/unemp_anavg.xlsx`
- `uirate/anavg.xlsx` (used only to cross-check the statewide annual rate)
- `ces/stateann.xlsx`

## Parsing notes

- Each sheet is laid out for printing: title rows, one header row, then a block per area (area name, labor force, employment, unemployment, rate). The script finds the header by content, and treats any label that is not one of the four measures as a new area.
- **Not seasonally adjusted.** Compare a month with the same month of another year. Shore counties rise every winter.
- **October 2025 does not exist.** The source prints `*`: there was no estimate because of the federal government shutdown. The row is absent here, and 2025 averages use eleven months.
- The current-year file has empty columns for months that have not been published, and more labels for 2027. They are skipped because they hold no values.
- Metropolitan areas and labor areas in the monthly files are dropped; only rows named `... County, NJ` and `New Jersey` are kept.
- Princeton borough and township end in 2012 and Princeton starts in 2013. Pine Valley ends in 2022, when it merged into Pine Hill. Lawrence township (Cumberland) has no 2011 value. Years in which a place has a labor force of zero are dropped (Walpack in most years from 2016, including 2025).
- Municipal rates are published rounded and so are the counts, so for places with a few dozen workers the rate cannot be reproduced exactly from the counts.
- A municipality is identified by name plus county. Names such as Washington township repeat across counties.
- Industry jobs are published in thousands and stored here as jobs. They count jobs located in New Jersey, while the labor force files count residents, so the two do not match. The ten supersectors add up to total nonfarm within 200 jobs (rounding).
