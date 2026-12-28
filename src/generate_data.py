"""Generate synthetic cabin crew data for a fictional airline.

Patterns and data-quality faults are planted on purpose so the analysis
has something to find. None of this describes a real airline.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

START, END = date(2024, 1, 1), date(2026, 11, 30)

# (base, fleet): (rostered crew per day, flights per day, crew required per flight)
OPERATIONS = {
    ("SYD", "B737"): (110, 22, 4), ("SYD", "A330"): (80, 7, 9), ("SYD", "B787"): (60, 4, 9),
    ("MEL", "B737"): (90, 18, 4), ("MEL", "A330"): (50, 5, 9), ("MEL", "B787"): (40, 3, 9),
    ("BNE", "B737"): (70, 14, 4), ("BNE", "A330"): (30, 3, 9),
    ("PER", "B737"): (40, 8, 4), ("PER", "A330"): (30, 3, 9),
}
BASE_NAMES = {"SYD": "Sydney", "MEL": "Melbourne", "BNE": "Brisbane", "PER": "Perth"}
COURSES = ["Emergency Procedures", "First Aid", "Aviation Security", "Dangerous Goods"]


def binomial(rng, n, p):
    return sum(rng.random() < p for _ in range(n))


def dirty_base(rng, code):
    """Occasionally record a base the way a messy source system would."""
    if rng.random() < 0.02:
        return rng.choice([code.lower(), f" {code} ", BASE_NAMES[code]])
    return code


def write(path, header, rows):
    with path.open("w", newline="") as f:
        out = csv.writer(f)
        out.writerow(header)
        out.writerows(rows)


def generate(out_dir, seed=42):
    rng = random.Random(seed)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    roster, flights = [], []

    day = START
    while day <= END:
        winter = day.month in (6, 7, 8)
        for (base, fleet), (crew, n_flights, required) in OPERATIONS.items():
            sick_p = 0.045
            if winter:
                sick_p += 0.012
            if day.weekday() in (4, 6):  # Friday, Sunday
                sick_p += 0.008
            if base == "MEL" and winter and day.year == 2026:
                sick_p += 0.030
            standby = round(crew * 0.065)
            if fleet == "A330" and day.year == 2026:
                standby = round(crew * 0.045)  # standby cover trimmed

            sick = binomial(rng, crew, sick_p)
            used = min(sick, standby)
            uncovered = sick - used
            duty_hours = round(crew * rng.uniform(8.0, 9.2), 1)
            overtime = round(crew * rng.uniform(0.10, 0.22) + used * 1.5 + uncovered * 8, 1)
            roster.append([day.isoformat(), dirty_base(rng, base), fleet, crew, sick,
                           standby, used, duty_hours, overtime])

            short_p = min(0.6, 0.01 + uncovered * 0.09)
            for n in range(n_flights):
                short = 1 if rng.random() < short_p else 0
                delay, reason = 0, ""
                if short and rng.random() < 0.55:
                    delay, reason = rng.randint(10, 75), "Crew"
                elif rng.random() < 0.17:
                    delay = rng.randint(5, 90)
                    reason = rng.choice(["Weather", "Engineering", "Air Traffic", "Ground Ops"])
                flight_id = f"{day:%Y%m%d}-{base}-{fleet}-{n:02d}"
                flights.append([flight_id, day.isoformat(), dirty_base(rng, base), fleet,
                                required, required - short, delay, reason])
        day += timedelta(days=1)

    # Planted faults: duplicate loads, missing delay values, impossible overtime.
    flights += rng.sample(flights, 250)
    for row in rng.sample(flights, 120):
        row[6] = ""
    for row in rng.sample(roster, 15):
        row[8] = -row[8]

    training, crew_no = [], 0
    for (base, fleet), (crew, _, _) in OPERATIONS.items():
        for _ in range(crew * 2):
            crew_no += 1
            for course in COURSES:
                expiry = END + timedelta(days=rng.randint(1, 730))
                if course == "Emergency Procedures" and rng.random() < 0.22:
                    expiry = date(2027, 2, 1) + timedelta(days=rng.randint(0, 58))
                training.append([f"C{crew_no:05d}", base, fleet, course, expiry.isoformat()])

    write(out_dir / "roster_daily.csv",
          ["duty_date", "base", "fleet", "rostered_crew", "sick_calls", "standby_available",
           "standby_used", "duty_hours", "overtime_hours"], roster)
    write(out_dir / "flights.csv",
          ["flight_id", "flight_date", "base", "fleet", "required_crew", "actual_crew",
           "delay_min", "delay_reason"], flights)
    write(out_dir / "training.csv",
          ["crew_id", "base", "fleet", "course", "expiry_date"], training)
