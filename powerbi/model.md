# Power BI model (design only)

**Not built or tested in Power BI.** This is the design for when a Windows machine is available.

## Load
Import the six files in `output/model/`. Set date columns to Date type, and leave blank `delay_min` as null.

## Relationships (all one-to-many, single direction)

| From (one) | To (many) |
|---|---|
| `dim_date[date]` | `fact_roster[duty_date]` |
| `dim_date[date]` | `fact_flight[flight_date]` |
| `dim_base[base_code]` | `fact_roster`, `fact_flight`, `fact_training` |
| `dim_fleet[fleet_code]` | `fact_roster`, `fact_flight`, `fact_training` |

`fact_training` has no link to `dim_date`, because expiry dates fall after the calendar ends.
Mark `dim_date` as the date table.

## Pages
1. **Overview:** sick rate, overtime, on-time and uncovered cards, with monthly trends.
2. **Coverage:** uncovered positions and standby utilisation by base and fleet.
3. **Training:** matrix of course by expiry month.

## Check before trusting it
Compare the report with `output/kpi_summary.md`.
