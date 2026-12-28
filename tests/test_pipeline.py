import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from build_dashboard import dashboard_data  # noqa: E402
from pipeline import run, scalar  # noqa: E402


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.db = run(root / "data", root / "output")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def test_duplicates_removed(self):
        self.assertEqual(scalar(self.db, "SELECT COUNT(*) FROM fact_flight"),
                         scalar(self.db, "SELECT COUNT(DISTINCT flight_id) FROM raw_flights"))

    def test_no_roster_rows_lost(self):
        self.assertEqual(scalar(self.db, "SELECT COUNT(*) FROM fact_roster"),
                         scalar(self.db, "SELECT COUNT(*) FROM raw_roster_daily"))

    def test_values_are_plausible(self):
        self.assertEqual(scalar(self.db, """SELECT COUNT(*) FROM fact_roster
            WHERE overtime_hours < 0 OR standby_used > standby_available
               OR sick_calls > rostered_crew"""), 0)

    def test_unknown_delay_stays_unknown(self):
        self.assertGreater(scalar(self.db, "SELECT COUNT(*) FROM fact_flight WHERE delay_min IS NULL"), 0)

    def test_dashboard_totals_match_the_facts(self):
        data = dashboard_data(self.db)
        for view, column, fact_sql in [
            ("roster", "sick_calls", "SELECT SUM(sick_calls) FROM fact_roster"),
            ("roster", "rostered_crew", "SELECT SUM(rostered_crew) FROM fact_roster"),
            ("flights", "flights", "SELECT COUNT(*) FROM fact_flight"),
            ("flights", "on_time_flights", "SELECT SUM(delay_min <= 15) FROM fact_flight"),
        ]:
            self.assertEqual(sum(r[column] for r in data[view]), scalar(self.db, fact_sql), column)


if __name__ == "__main__":
    unittest.main()
