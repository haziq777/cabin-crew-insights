-- Raw tables arrive as text. Standardise, type and de-duplicate them.
CREATE TABLE base_map (raw TEXT PRIMARY KEY, base_code TEXT NOT NULL, base_name TEXT NOT NULL);
INSERT INTO base_map VALUES
  ('SYD','SYD','Sydney'), ('SYDNEY','SYD','Sydney'),
  ('MEL','MEL','Melbourne'), ('MELBOURNE','MEL','Melbourne'),
  ('BNE','BNE','Brisbane'), ('BRISBANE','BNE','Brisbane'),
  ('PER','PER','Perth'), ('PERTH','PER','Perth');

CREATE TABLE dim_base AS SELECT DISTINCT base_code, base_name FROM base_map;
CREATE TABLE dim_fleet AS SELECT DISTINCT TRIM(fleet) AS fleet_code FROM raw_roster_daily;

CREATE TABLE fact_roster AS
SELECT duty_date,
       m.base_code,
       TRIM(fleet) AS fleet_code,
       CAST(rostered_crew AS INTEGER) AS rostered_crew,
       CAST(sick_calls AS INTEGER) AS sick_calls,
       CAST(standby_available AS INTEGER) AS standby_available,
       CAST(standby_used AS INTEGER) AS standby_used,
       CAST(duty_hours AS REAL) AS duty_hours,
       ABS(CAST(overtime_hours AS REAL)) AS overtime_hours  -- assumes a sign-entry error
FROM raw_roster_daily r
JOIN base_map m ON m.raw = UPPER(TRIM(r.base));

-- A missing delay stays NULL (unknown), not zero.
CREATE TABLE fact_flight AS
SELECT DISTINCT
       flight_id,
       flight_date,
       m.base_code,
       TRIM(fleet) AS fleet_code,
       CAST(required_crew AS INTEGER) AS required_crew,
       CAST(actual_crew AS INTEGER) AS actual_crew,
       CAST(NULLIF(delay_min, '') AS INTEGER) AS delay_min,
       NULLIF(delay_reason, '') AS delay_reason
FROM raw_flights f
JOIN base_map m ON m.raw = UPPER(TRIM(f.base));

-- One row per flight: a duplicate that disagrees on any value fails the load here.
CREATE UNIQUE INDEX ux_flight ON fact_flight(flight_id);

CREATE TABLE fact_training AS
SELECT crew_id, base AS base_code, fleet AS fleet_code, course, expiry_date
FROM raw_training;

CREATE TABLE dim_date AS
WITH RECURSIVE d(day) AS (
  SELECT MIN(duty_date) FROM fact_roster
  UNION ALL
  SELECT DATE(day, '+1 day') FROM d WHERE day < (SELECT MAX(duty_date) FROM fact_roster)
)
SELECT day AS date,
       CAST(STRFTIME('%Y', day) AS INTEGER) AS year,
       CAST(STRFTIME('%m', day) AS INTEGER) AS month_no,
       STRFTIME('%Y-%m', day) AS year_month,
       CAST(STRFTIME('%w', day) AS INTEGER) AS weekday_no
FROM d;
