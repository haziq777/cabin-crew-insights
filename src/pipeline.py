"""One command: generate, load, clean, check, export and summarise."""
import csv
import sqlite3
from pathlib import Path

from build_dashboard import build
from generate_data import generate

ROOT = Path(__file__).resolve().parent.parent
MODEL_TABLES = ["dim_date", "dim_base", "dim_fleet", "fact_roster", "fact_flight", "fact_training"]


def load_raw(db, raw_dir):
    for path in sorted(raw_dir.glob("*.csv")):
        with path.open(newline="") as f:
            rows = csv.reader(f)
            cols = next(rows)
            table = f"raw_{path.stem}"
            db.execute(f"CREATE TABLE {table} ({', '.join(c + ' TEXT' for c in cols)})")
            db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(cols))})", rows)


def scalar(db, sql):
    return db.execute(sql).fetchone()[0]


def export(db, query, path):
    cur = db.execute(query)
    with path.open("w", newline="") as f:
        out = csv.writer(f)
        out.writerow([c[0] for c in cur.description])
        out.writerows(cur)


def data_quality(db):
    known = "UPPER(TRIM(base)) IN (SELECT raw FROM base_map)"
    checks = {
        "Duplicate flight rows removed":
            scalar(db, "SELECT COUNT(*) FROM raw_flights") - scalar(db, "SELECT COUNT(*) FROM fact_flight"),
        "Non-standard base values fixed":
            scalar(db, "SELECT (SELECT COUNT(*) FROM raw_flights WHERE base NOT IN ('SYD','MEL','BNE','PER'))"
                       " + (SELECT COUNT(*) FROM raw_roster_daily WHERE base NOT IN ('SYD','MEL','BNE','PER'))"),
        "Negative overtime values corrected":
            scalar(db, "SELECT COUNT(*) FROM raw_roster_daily WHERE CAST(overtime_hours AS REAL) < 0"),
        "Flights with unknown delay (left out of on-time rate)":
            scalar(db, "SELECT COUNT(*) FROM fact_flight WHERE delay_min IS NULL"),
        "Rows rejected for unrecognised base":
            scalar(db, f"SELECT (SELECT COUNT(*) FROM raw_flights WHERE NOT {known})"
                       f" + (SELECT COUNT(*) FROM raw_roster_daily WHERE NOT {known})"),
    }
    lines = ["# Data quality report", "", "| Check | Rows |", "|---|---|"]
    lines += [f"| {name} | {count:,} |" for name, count in checks.items()]
    return "\n".join(lines) + "\n"


def insights(db):
    """Headline numbers, comparing Jun-Aug 2026 with Jun-Aug 2025 and year to date."""
    def table(title, header, query):
        rows = db.execute(query).fetchall()
        out = [f"## {title}", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        out += ["| " + " | ".join(str(v) for v in r) + " |" for r in rows]
        return "\n".join(out) + "\n"

    ytd = "STRFTIME('%m', {0}) <= '11' AND STRFTIME('%Y', {0}) IN ('2025','2026')"
    return "\n".join([
        "# KPI summary (use to reconcile the Power BI report)\n",
        table("Winter sick rate by base (%)", ["Base", "Winter 2025", "Winter 2026"], """
            SELECT base_code,
              ROUND(100.0*SUM(CASE WHEN duty_date LIKE '2025%' THEN sick_calls END)
                         /SUM(CASE WHEN duty_date LIKE '2025%' THEN rostered_crew END), 2),
              ROUND(100.0*SUM(CASE WHEN duty_date LIKE '2026%' THEN sick_calls END)
                         /SUM(CASE WHEN duty_date LIKE '2026%' THEN rostered_crew END), 2)
            FROM fact_roster WHERE STRFTIME('%m', duty_date) IN ('06','07','08')
            GROUP BY 1 ORDER BY 3 DESC"""),
        table("Jan-Nov by fleet", ["Fleet", "Year", "Overtime %", "Uncovered positions", "Sick %", "Standby % of rostered"], f"""
            SELECT fleet_code, STRFTIME('%Y', duty_date),
              ROUND(100.0*SUM(overtime_hours)/SUM(duty_hours), 2), SUM(sick_calls - standby_used),
              ROUND(100.0*SUM(sick_calls)/SUM(rostered_crew), 2),
              ROUND(100.0*SUM(standby_available)/SUM(rostered_crew), 2)
            FROM fact_roster WHERE {ytd.format('duty_date')}
            GROUP BY 1, 2 ORDER BY 1, 2"""),
        table("A330 uncovered positions without Melbourne's winter, Jan-Nov", ["Year", "Positions"], f"""
            SELECT STRFTIME('%Y', duty_date), SUM(sick_calls - standby_used) FROM fact_roster
            WHERE fleet_code = 'A330' AND {ytd.format('duty_date')}
              AND NOT (base_code = 'MEL' AND STRFTIME('%m', duty_date) IN ('06','07','08'))
            GROUP BY 1"""),
        table("Short-crewed flights and delay (all years)",
              ["Crew complement", "Flights", "Delayed over 15 min %"], """
            SELECT CASE WHEN actual_crew < required_crew THEN 'Short' ELSE 'Full' END, COUNT(*),
              ROUND(100.0*AVG(delay_min > 15), 1)
            FROM fact_flight WHERE delay_min IS NOT NULL GROUP BY 1 ORDER BY 1"""),
        table("Crew delay minutes, Jan-Nov", ["Year", "Minutes"], f"""
            SELECT STRFTIME('%Y', flight_date), SUM(delay_min) FROM fact_flight
            WHERE delay_reason = 'Crew' AND {ytd.format('flight_date')} GROUP BY 1"""),
        table("Training expiring in the next 90 days", ["Course", "Month", "Crew"], """
            SELECT course, expiry_month, SUM(crew_due) FROM v_training_due
            GROUP BY 1, 2 ORDER BY 1, 2"""),
    ])


def run(data_dir=ROOT / "data", out_dir=ROOT / "output"):
    data_dir, out_dir = Path(data_dir), Path(out_dir)
    generate(data_dir)
    (out_dir / "model").mkdir(parents=True, exist_ok=True)
    db_path = out_dir / "crew.db"
    db_path.unlink(missing_ok=True)
    db = sqlite3.connect(db_path)
    load_raw(db, data_dir)
    for script in sorted((ROOT / "sql").glob("*.sql")):
        db.executescript(script.read_text())
    for table in MODEL_TABLES:
        export(db, f"SELECT * FROM {table}", out_dir / "model" / f"{table}.csv")
    # Exception list consumed by the VBA macro and the Power Automate flow.
    export(db, "SELECT * FROM v_exceptions ORDER BY uncovered_positions DESC", out_dir / "exceptions.csv")
    (out_dir / "dq_report.md").write_text(data_quality(db))
    (out_dir / "kpi_summary.md").write_text(insights(db))
    build(db, out_dir / "dashboard.html")
    db.commit()
    return db


if __name__ == "__main__":
    run().close()
    print("Done. See output/")
