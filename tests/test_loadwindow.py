import contextlib
import io
import json
import os
import tempfile
import unittest

from t4d5 import loadwindow, cli
from t4d5.store import DecisionStore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "loadwindow_synthetic.json")


def load_fixture(**over):
    with open(FIXTURE, encoding="utf-8") as handle:
        rec = json.load(handle)
    rec.update(over)
    return rec


class LoadWindowTests(unittest.TestCase):
    def test_fixture_is_marked_synthetic(self):
        rec = load_fixture()
        self.assertIs(rec["synthetic"], True)
        self.assertEqual(rec["_note"], "synthetic test fixture; not real client data")

    def test_low_reserve_with_critical_customers_is_red(self):
        out = loadwindow.decide(load_fixture())
        self.assertEqual(out["exception_level"], "RED")
        self.assertEqual(out["action"], "DENY_WINDOW_AND_RAISE_RESERVE")
        self.assertEqual(out["archetype_client"], "Kuwait transmission operator")

    def test_low_reserve_without_critical_customers_is_amber(self):
        out = loadwindow.decide(load_fixture(critical_customers=0))
        self.assertEqual(out["exception_level"], "AMBER")
        self.assertEqual(out["action"], "RESCHEDULE_TO_OFF_PEAK")

    def test_no_crew_is_amber(self):
        out = loadwindow.decide(load_fixture(reserve_margin_pct=25, crew_available=False))
        self.assertEqual(out["exception_level"], "AMBER")
        self.assertEqual(out["action"], "RESCHEDULE_AWAITING_CREW")

    def test_window_with_margin_is_green(self):
        out = loadwindow.decide(load_fixture(reserve_margin_pct=25, crew_available=True, forecast_peak_load_mw=120))
        self.assertEqual(out["exception_level"], "GREEN")
        self.assertEqual(out["action"], "APPROVE_WINDOW")

    def test_synthetic_flag_is_required(self):
        rec = load_fixture()
        rec["synthetic"] = False
        with self.assertRaises(ValueError):
            loadwindow.decide(rec)

    def test_invalid_input_is_rejected(self):
        with self.assertRaises(ValueError):
            loadwindow.decide(load_fixture(feeder_class="orbital"))
        with self.assertRaises(ValueError):
            loadwindow.decide(load_fixture(reserve_margin_pct=150))
        with self.assertRaises(ValueError):
            loadwindow.decide(load_fixture(critical_customers=-1))
        with self.assertRaises(ValueError):
            loadwindow.decide(load_fixture(record_ref=""))

    def test_roi_is_a_formula_on_assumptions(self):
        out = loadwindow.compute_roi(
            {"outage_planning_hours_saved_per_week": 6, "weeks_per_year": 50, "loaded_hourly_cost_kwd": 20}
        )
        self.assertEqual(out["annual_value_kwd"], 6000.0)
        self.assertEqual(out["currency"], "KWD")
        with self.assertRaises(ValueError):
            loadwindow.compute_roi({"outage_planning_hours_saved_per_week": 6})

    def test_cli_writes_to_json_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "decisions.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cli.main(["loadwindow", "--record", FIXTURE, "--store", store])
            self.assertEqual(code, 0)
            rows = DecisionStore(store).load()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["record"]["deployment"], "LOADWINDOW")


if __name__ == "__main__":
    unittest.main()
