# NJ purchasing by agency, sector and vendor

Written by `prep/prep_nj_spend.py`; do not edit the CSVs by hand. The raw download (660,425 rows) is not committed.

- **Source:** YourMoney Agency Purchasing, NJ Division of Purchase and Property, on data.nj.gov: https://data.nj.gov/d/ubnu-tqu7
- **License:** the dataset page names no license. It is public State open data; credit the NJ Division of Purchase and Property and data.nj.gov, and check the portal's terms before reusing it commercially.
- **As of:** data last updated by the State on September 3, 2026; downloaded January 1, 2027.
- **Fiscal year:** New Jersey fiscal years run July to June. FY2025 is July 2024 to June 2025. Amounts are year to date, so the script keeps each year's last snapshot (June 30) and ignores the quarterly ones before it.
- **Latest complete year: FY2025** ($3.24B, above FY2024's $3.01B). Every `*_latest.csv` holds FY2025.
- **Partial year: FY2026.** Its June 30, 2026 snapshot holds $1.41B, 44% of FY2025. The rule in the script: a newest year under 60% of the year before is partial. It stays in the `*_year.csv` files and is left out of the charts.
- **What an amount is:** money spent, money owed under orders and contracts, and money set aside for purchases about to happen. Nominal dollars. It is not all State spending: purchases outside the central purchasing system are not in it.

## Files

| File | One row per | Columns |
|---|---|---|
| `agency_year.csv` | agency and fiscal year | agency, fiscal_year, amount |
| `sector_year.csv` | sector and fiscal year | sector, fiscal_year, amount |
| `year_status.csv` | fiscal year | through, amount, vendors, status, multi_year_file_amount, multi_year_file_share |
| `top_vendors_year.csv` | vendor and year, top 50 | fiscal_year, rank, vendor, vendor_label, amount |
| `agency_sector_latest.csv` | agency and sector, FY2025 | agency, sector, amount |
| `vendor_concentration.csv` | agency, FY2025 | total, top10_share, vendor_count, top_vendor, top_vendor_share |
| `vendors_latest.csv` | vendor, agency and sector, FY2025, $1,000 or more | vendor, vendor_label, agency, sector, amount |

## Notes

- Sectors are not comparable over time: 31 broad sectors through FY2015, a changeover from FY2016, and about 190 to 250 finer ones from FY2019 on. Do not draw a long sector trend.
- The number of vendors falls from about 20,700 in FY2004 to 1,569 in FY2025 while the dollars hold up. The source does not say why, so do not read it as fewer companies doing business with the State.
- Zero amounts are dropped; corrections can be negative and stay in the totals.
- Agency names are in title case, and "NJ Interdepartmental" is joined to Inter-Departmental Accounts. `vendor` is the source spelling with repeated spaces removed. `vendor_label` rejoins words the source splits after 30 characters ("C HILD HEALTH") by a word-frequency test, so a few splits remain. Other spellings of one company are not merged. Some old amounts sit under a company's later name.

**Footnote, the multi-year file.** The State also publishes [YourMoney Agency Purchasing Multi-Year](https://data.nj.gov/d/qvvf-qhtv), one column per fiscal year. It agrees with this source through FY2016, then falls behind: 99.5% of FY2017, 95% of FY2018, 69% of FY2019, 22% of FY2024 and 18% of FY2025 (file as updated November 21, 2025). Its page gives no reason. It is not used for any chart; `year_status.csv` keeps the comparison.
