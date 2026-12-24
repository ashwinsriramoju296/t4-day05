import contextlib
import io
import json
import os
import tempfile
import unittest

from t4d5 import tourguard, cli
from t4d5.store import DecisionStore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOTEL = os.path.join(ROOT, "data", "hotel_slice.csv")


def base_booking(**over):
    b = {
        "booking_ref": "SYN-1",
        "market_segment": "Online TA",
        "deposit_type": "No Deposit",
        "customer_type": "Transient",
        "lead_time": 200,
        "total_of_special_requests": 0,
        "previous_cancellations": 0,
    }
    b.update(over)
    return b


class TourGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = tourguard.TourGuardModel.from_csv(HOTEL)

    def test_trains_on_real_slice(self):
        self.assertEqual(self.model.n_rows, 30)
        self.assertGreater(self.model.cancelled_rows, 0)

    def test_high_and_low_decisions(self):
        hot = self.model.decide(base_booking())
        calm = self.model.decide(
            base_booking(market_segment="Direct", lead_time=5, total_of_special_requests=2)
        )
        self.assertEqual(hot["band"], "HIGH")
        self.assertEqual(hot["decision"], "OFFER_ALTERNATIVE_DATE_AND_RECONFIRM")
        self.assertEqual(calm["band"], "LOW")
        self.assertEqual(calm["decision"], "CONFIRM_AS_BOOKED")
        self.assertIs(hot["simulated"], True)
        self.assertEqual(hot["archetype_client"], "Bahrain tour operator")

    def test_invalid_input_is_rejected(self):
        with self.assertRaises(ValueError):
            self.model.decide(base_booking(deposit_type="Crypto"))
        with self.assertRaises(ValueError):
            self.model.decide(base_booking(lead_time=-1))
        with self.assertRaises(ValueError):
            self.model.decide(base_booking(booking_ref=""))
        with self.assertRaises(ValueError):
            self.model.decide({"booking_ref": "X"})

    def test_roi_is_a_formula_on_assumptions(self):
        out = tourguard.compute_roi(
            {
                "flagged_bookings_per_month": 30,
                "share_reconfirmed": 0.4,
                "months_per_year": 12,
                "average_tour_margin_bhd_per_night": 45,
            }
        )
        self.assertEqual(out["annual_protected_nights"], 144.0)
        self.assertEqual(out["annual_value_bhd"], 6480.0)
        self.assertEqual(out["currency"], "BHD")
        with self.assertRaises(ValueError):
            tourguard.compute_roi({"flagged_bookings_per_month": 30})
        with self.assertRaises(ValueError):
            tourguard.compute_roi(
                {
                    "flagged_bookings_per_month": 30,
                    "share_reconfirmed": 1.5,
                    "months_per_year": 12,
                    "average_tour_margin_bhd_per_night": 45,
                }
            )

    def test_cli_writes_to_json_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "decisions.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cli.main(
                    ["tourguard", "--data", HOTEL, "--record", json.dumps(base_booking()), "--store", store]
                )
            self.assertEqual(code, 0)
            rows = DecisionStore(store).load()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["record"]["deployment"], "TOURGUARD")


if __name__ == "__main__":
    unittest.main()
