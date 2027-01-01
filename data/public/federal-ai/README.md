# Federal AI use case inventory

| | |
|---|---|
| Publisher | Office of Management and Budget (OMB), Executive Office of the President |
| 2024 source | https://raw.githubusercontent.com/ombegov/2024-Federal-AI-Use-Case-Inventory/main/data/2024_consolidated_ai_inventory_raw_v2.csv |
| 2025 source | https://raw.githubusercontent.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/main/Data/2025_individually_reported_AI_use_cases.csv |
| License | Work of the US federal government, public domain (17 U.S.C. 105). Neither repository carries a license file of its own. |
| As of | The repositories date their summaries January 23, 2025 (2024 inventory) and April 13, 2026 (2025 inventory). Downloaded January 1, 2027. |

Written by `prep/prep_federal_ai.py`, which downloads both files again. The row and flag counts match the totals in the two repositories' README files (2,133 cases with 351 rights- or safety-impacting, and 3,611 with 445 high-impact).

## `use_cases.csv`: 2024, 2,133 rows, one per use case

| Column | Survey question | Cleaning |
|---|---|---|
| `case_id` | none | row number in the source file, made here |
| `agency_abbr`, `agency`, `bureau` | Agency Abbreviation, Agency, Bureau | trimmed; blank bureau is "Not stated" |
| `use_case` | Use Case Name | line breaks removed |
| `topic`, `topic_reported` | Use Case Topic Area | Mission-Enabling variants merged; "AI used in Transportation Operations" is Transportation; two-topic answers go to the named topic; labels agencies made up (Deep Learning, NLP, Internal DOT Research Project...) are Other |
| `stage`, `stage_reported` | Stage of Development | Planned and Ideation are Initiated; In production and In mission are Operation and Maintenance; "Research or Administrative Action Complete" and blanks are "Other or not stated" |
| `impact`, `impact_reported` | Is the AI use case rights-impacting, safety-impacting, both, or neither? | case and line breaks; "too new to fully assess", "Case-by-case assessment" and blanks are "Not determined" |
| `developed_by` | Was the AI system involved in this use case developed (or is it to be developed) under contract(s) or in-house? | In-house, Contractor, Both, Not stated |
| `pii` | Does this AI use case involve personally identifiable information (PII) that is maintained by the agency? | Yes, No, Not stated (blank or N/A) |
| `extension` | Has your agency requested an extension to implement the minimum risk management practices for this AI use case? | Requested, Not requested, Not stated |
| `impact_assessment` | Has an AI impact assessment been conducted for this AI use case? | see below |
| `independent_evaluation` | Has an independent evaluation of the AI use case been conducted? | see below; "TRUE" is Yes |
| `real_world_testing` | Has the AI use case been tested in operational or real-world environments...? | see below; performance or impact evaluation is Yes, benchmark only is Partial |
| `monitoring` | Is there a process to monitor performance of the AI system's functionality...? | see below; manual, automated or full MLOps monitoring is Yes |
| `opt_out` | ...is there an established mechanism for individuals to opt-out from the AI functionality in favor of a human alternative? | see below |
| `ato` | Does this AI use case have an associated Authority to Operate (ATO) for an AI system? | see below |
| `date_initiated`, `date_implemented` | Date Initiated, Date Implemented | ISO dates; anything that is not a month/day/year date is blank |
| `purpose` | What is the intended purpose and expected benefits of the AI? | line breaks removed |
| `is_impacting` | made here | 1 for Rights-impacting, Safety-impacting or Both |
| `risk_scope` | made here | see below |

The six governance columns hold **Yes**, **No**, **Partial, planned or other** (in progress, benchmark test only, waived by the agency's chief AI officer, "Other"), **Not applicable** and **Not answered** (blank).

`risk_scope` says whether OMB's 2024 data dictionary required the risk questions for that case: they are asked of rights- or safety-impacting cases, in implementation or operation, whose agency did not request an extension. Values: Answers required; Extension requested; Extension question left blank; Not live (earlier stage or retired); Not rights- or safety-impacting. The ATO question has its own rule (not a common commercial product, from acquisition onward), and opt-out is asked of rights-impacting cases only.

## `use_cases_2025.csv`: 2025, 3,611 rows

`case_id`, `agency_abbr`, `agency`, `bureau`, `use_case`, `topic`, `stage`, `high_impact` (`is_high_impact` in the source, where 426 are blank), `is_high_impact` (1 or 0). Contact emails are left out.

The years are not like for like. In 2025 OMB replaced the rights- and safety-impacting question with one "high-impact" question, changed the topic and stage lists, and moved common commercial tools to a separate consolidated file that is not used here. Agencies report on themselves. Defense, intelligence and most research uses are outside both inventories.
