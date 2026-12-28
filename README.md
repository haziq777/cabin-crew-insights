# Cabin Crew Performance & Insights

A portfolio project for an airline performance analyst role. It takes messy roster, flight and training data
through to a dashboard, an exception list and a leadership briefing.

**Southern Skies is a fictional airline. All data is synthetic**, with patterns and data faults planted on purpose.
The project is not affiliated with any airline.

**[View the live dashboard](https://haziq777.github.io/cabin-crew-insights/)**

## Run it
Needs Python 3 and nothing else.

```bash
python3 src/pipeline.py
open output/dashboard.html          # macOS
python3 -m unittest discover tests
```

Read [the briefing](docs/briefing.md) for the findings.

## How it maps to the role

| Requirement | Where | Status |
|---|---|---|
| SQL, database structure and data flows | `sql/`, `src/pipeline.py` | Runs, tested |
| Data quality | `sql/01_clean.sql`, `output/dq_report.md` | Runs, tested |
| Interactive dashboard | `dashboard/`, `src/build_dashboard.py` | HTML, runs |
| Power BI | `powerbi/` | Design and DAX only, **not built or tested** |
| Visual Basic and macros | `automation/RefreshExceptions.bas` | Written, **not tested** |
| Power Automate | `automation/power_automate_flow.md` | Design only, **not built** |
| AI-enabled reporting | `automation/commentary_prompt.md` | Prompt and review checklist |
| Recommendations to leaders | `docs/briefing.md` | One page |

## Flow

```
generate -> raw CSV -> SQLite (clean, star schema, KPI views) -> dashboard.html
                                                              -> model CSVs (Power BI)
                                                              -> exceptions.csv (Excel, email)
                                                              -> KPI and data quality reports
```

## Choices worth knowing
- A missing delay stays unknown and is left out of the on-time rate.
- Negative overtime is treated as a sign-entry error. In a real system, confirm that with the data owner.
- Rates are calculated from totals, not by averaging monthly rates.
