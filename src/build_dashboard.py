"""Write a self-contained HTML dashboard from the KPI views."""
import json
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "dashboard" / "template.html"


def rows(db, sql):
    cur = db.execute(sql)
    names = [c[0] for c in cur.description]
    return [dict(zip(names, r)) for r in cur]


def dashboard_data(db):
    return {
        "asAt": db.execute("SELECT MAX(duty_date) FROM fact_roster").fetchone()[0],
        "roster": rows(db, "SELECT * FROM v_roster_monthly ORDER BY 1, 2, 3"),
        "flights": rows(db, "SELECT * FROM v_flight_monthly ORDER BY 1, 2, 3"),
        "exceptions": rows(db, "SELECT * FROM v_exceptions ORDER BY uncovered_positions DESC"),
        "training": rows(db, "SELECT * FROM v_training_due ORDER BY 1, 2, 3, 4"),
    }


def build(db, out_path):
    data = json.dumps(dashboard_data(db), separators=(",", ":")).replace("<", "\\u003c")
    Path(out_path).write_text(TEMPLATE.read_text().replace("__DATA__", data))
