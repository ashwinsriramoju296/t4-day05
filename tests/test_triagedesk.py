import contextlib
import csv
import io
import json
import os
import tempfile
import unittest

from t4d5 import triagedesk, cli
from t4d5.store import DecisionStore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CXR = os.path.join(ROOT, "data", "cxr_slice_features.csv")


def base_image(**over):
    img = {
        "file_name": "SYN-0001.jpeg",
        "width": 1500,
        "height": 1200,
        "components": 1,
        "precision": 8,
        "file_bytes": 200000,
        "bytes_per_pixel": 0.10,
    }
    img.update(over)
    return img


class TriageDeskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = triagedesk.TriageDeskModel.from_csv(CXR)

    def test_trains_on_real_slice(self):
        self.assertEqual(self.model.n_rows, 24)
        self.assertGreater(self.model.median_bpp, 0)

    def test_real_slice_is_routed_without_diagnosis(self):
        with open(CXR, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        for row in rows:
            rec = {
                "file_name": row["file_name"], "width": int(row["width"]),
                "height": int(row["height"]), "components": int(row["components"]),
                "precision": int(row["precision"]), "file_bytes": int(row["file_bytes"]),
                "bytes_per_pixel": float(row["bytes_per_pixel"]),
            }
            out = self.model.decide(rec)
            self.assertIn(out["band"], {"PASS", "REVIEW", "REFUSE"})
            self.assertIn("NO_DIAGNOSIS", out["refusal_band"])
            self.assertEqual(out["band"], "PASS")
            self.assertEqual(out["decision"], "ROUTE_TO_RADIOLOGY_QUEUE")

    def test_non_grayscale_or_16bit_refuses(self):
        rgb = self.model.decide(base_image(components=3))
        self.assertEqual(rgb["band"], "REFUSE")
        self.assertEqual(rgb["decision"], "REJECT_AND_RESEND_ACQUISITION")
        self.assertIn("components_not_grayscale", rgb["hard_findings"])
        deep = self.model.decide(base_image(precision=16))
        self.assertEqual(deep["band"], "REFUSE")
        self.assertIn("precision_not_8_bit", deep["hard_findings"])

    def test_bpp_outlier_goes_to_review(self):
        out = self.model.decide(base_image(bytes_per_pixel=0.9))
        self.assertEqual(out["band"], "REVIEW")
        self.assertEqual(out["decision"], "HOLD_FOR_QC_REVIEW")

    def test_invalid_input_is_rejected(self):
        with self.assertRaises(ValueError):
            self.model.decide(base_image(width=-1))
        with self.assertRaises(ValueError):
            self.model.decide(base_image(components=2))
        with self.assertRaises(ValueError):
            self.model.decide({"file_name": "x.jpeg"})
        with self.assertRaises(ValueError):
            self.model.decide(base_image(bytes_per_pixel="big"))

    def test_roi_is_a_formula_on_assumptions(self):
        out = triagedesk.compute_roi(
            {"manual_qc_hours_saved_per_week": 5, "weeks_per_year": 46, "loaded_hourly_cost_eur": 32}
        )
        self.assertEqual(out["annual_value_eur"], 7360.0)
        with self.assertRaises(ValueError):
            triagedesk.compute_roi({"manual_qc_hours_saved_per_week": 5})

    def test_cli_writes_to_json_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "decisions.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cli.main(
                    ["triagedesk", "--data", CXR, "--record", json.dumps(base_image()), "--store", store]
                )
            self.assertEqual(code, 0)
            rows = DecisionStore(store).load()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["record"]["deployment"], "TRIAGEDESK")


if __name__ == "__main__":
    unittest.main()
