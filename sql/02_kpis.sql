-- KPI definitions. powerbi/measures.dax must match these.
CREATE VIEW v_roster_monthly AS
SELECT STRFTIME('%Y-%m', duty_date) AS year_month, base_code, fleet_code,
       SUM(sick_calls) * 1.0 / SUM(rostered_crew) AS sick_rate,
       SUM(overtime_hours) * 1.0 / SUM(duty_hours) AS overtime_ratio,
       SUM(standby_used) * 1.0 / SUM(standby_available) AS standby_utilisation,
       SUM(sick_calls - standby_used) AS uncovered_positions,
       SUM(sick_calls) AS sick_calls,
       SUM(rostered_crew) AS rostered_crew,
       SUM(overtime_hours) AS overtime_hours,
       SUM(duty_hours) AS duty_hours
FROM fact_roster
GROUP BY 1, 2, 3;

CREATE VIEW v_flight_monthly AS
SELECT STRFTIME('%Y-%m', flight_date) AS year_month, base_code, fleet_code,
       COUNT(*) AS flights,
       AVG(CASE WHEN delay_min IS NULL THEN NULL
                WHEN delay_min <= 15 THEN 1.0 ELSE 0.0 END) AS on_time_rate,
       SUM(actual_crew < required_crew) * 1.0 / COUNT(*) AS short_crew_rate,
       COALESCE(SUM(CASE WHEN delay_reason = 'Crew' THEN delay_min END), 0) AS crew_delay_min,
       COALESCE(SUM(delay_min <= 15), 0) AS on_time_flights,
       COUNT(delay_min) AS known_delay_flights
FROM fact_flight
GROUP BY 1, 2, 3;

-- Training expiring within 90 days of the latest data date.
CREATE VIEW v_training_due AS
SELECT t.base_code, t.fleet_code, t.course,
       STRFTIME('%Y-%m', t.expiry_date) AS expiry_month, COUNT(*) AS crew_due
FROM fact_training t,
     (SELECT MAX(duty_date) AS as_at FROM fact_roster) a
WHERE t.expiry_date > a.as_at AND t.expiry_date <= DATE(a.as_at, '+90 day')
GROUP BY 1, 2, 3, 4;

-- Exception rule, shared by the CSV export and the dashboard.
CREATE VIEW v_exceptions AS
SELECT year_month, base_code, fleet_code, ROUND(sick_rate, 4) AS sick_rate,
       ROUND(overtime_ratio, 4) AS overtime_ratio, uncovered_positions
FROM v_roster_monthly
WHERE year_month = (SELECT MAX(year_month) FROM v_roster_monthly)
  AND (sick_rate > 0.065 OR uncovered_positions > 10);
