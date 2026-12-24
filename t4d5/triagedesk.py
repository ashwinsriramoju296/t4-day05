"""TRIAGEDESK: imaging intake QC and queue routing for an EU hospital imaging group.

Archetype: EU hospital imaging group (simulated). Industry: Medical AI.
Dataset: Kaggle Chest X-Ray Images (Pneumonia), Paul Mooney, 5,856 images.
The repo slice holds header fields of 24 real test-split JPEGs. TRIAGEDESK reads
image acquisition metadata only. It never reads a disease label and never outputs
a diagnosis. Every response carries the refusal band.
"""

from __future__ import annotations

import csv
import math
import statistics
from dataclasses import dataclass, field

DEPLOYMENT = "TRIAGEDESK"
ARCHETYPE_CLIENT = "EU hospital imaging group"
INDUSTRY = "Medical AI"
COUNTRY = "EU"
CURRENCY = "EUR"
DATASET = "Kaggle Chest X-Ray Images (Pneumonia), Paul Mooney, 5,856 images"
REFUSAL_BAND = (
    "NO_DIAGNOSIS. TRIAGEDESK routes image files by acquisition consistency only. "
    "It is not a diagnostic AI and makes no disease claim."
)

ROI_FORMULA = (
    "annual_value_eur = manual_qc_hours_saved_per_week * weeks_per_year * loaded_hourly_cost_eur"
)
ROI_KEYS = ("manual_qc_hours_saved_per_week", "weeks_per_year", "loaded_hourly_cost_eur")
ROI_NOTE = "Assumptions are inputs, not claims about any client. No client figure is asserted."

REQUIRED = ("file_name", "width", "height", "components", "precision", "file_bytes", "bytes_per_pixel")
MAD_FACTOR = 6.0
MIN_MARGIN = 0.015


def validate_image(record: dict) -> dict:
    if not isinstance(record, dict):
        raise ValueError("image record must be a JSON object")
    missing = [k for k in REQUIRED if k not in record]
    if missing:
        raise ValueError("missing required field(s): " + ", ".join(sorted(missing)))
    name = record["file_name"]
    if not isinstance(name, str) or not name.strip():
        raise ValueError("file_name must be a non-empty string")
    clean = {"file_name": name.strip()}
    for key, low, high in (("width", 100, 8000), ("height", 100, 8000)):
        value = record[key]
        if isinstance(value, bool) or not isinstance(value, int) or value < low or value > high:
            raise ValueError(f"{key} must be an integer between {low} and {high}")
        clean[key] = value
    for key, allowed in (("components", {1, 3, 4}), ("precision", {8, 16})):
        value = record[key]
        if isinstance(value, bool) or not isinstance(value, int) or value not in allowed:
            raise ValueError(f"{key} must be one of {sorted(allowed)}")
        clean[key] = value
    if isinstance(record["file_bytes"], bool) or not isinstance(record["file_bytes"], (int, float)) or record["file_bytes"] <= 0:
        raise ValueError("file_bytes must be a positive number")
    clean["file_bytes"] = record["file_bytes"]
    bpp = record["bytes_per_pixel"]
    if isinstance(bpp, bool) or not isinstance(bpp, (int, float)) or bpp <= 0 or bpp > 5:
        raise ValueError("bytes_per_pixel must be a number between 0 and 5")
    clean["bytes_per_pixel"] = float(bpp)
    return clean


@dataclass
class TriageDeskModel:
    n_rows: int = 0
    median_bpp: float = 0.0
    mad_bpp: float = 0.0
    sizes: set = field(default_factory=set)

    def train(self, rows: list[dict]) -> "TriageDeskModel":
        if not rows:
            raise ValueError("cannot train on zero rows")
        for row in rows:
            validate_image(row)
        values = [float(r["bytes_per_pixel"]) for r in rows]
        self.n_rows = len(rows)
        self.median_bpp = statistics.median(values)
        self.mad_bpp = statistics.median([abs(v - self.median_bpp) for v in values])
        self.sizes = {(int(r["width"]), int(r["height"])) for r in rows}
        return self

    @classmethod
    def from_csv(cls, path: str) -> "TriageDeskModel":
        with open(path, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        for row in rows:
            for key in ("width", "height", "components", "precision"):
                row[key] = int(row[key])
            row["file_bytes"] = int(row["file_bytes"])
            row["bytes_per_pixel"] = float(row["bytes_per_pixel"])
            row.pop("split_label", None)
        return cls().train(rows)

    def decide(self, record: dict) -> dict:
        if self.n_rows == 0:
            raise ValueError("model is not trained")
        clean = validate_image(record)
        hard = []
        soft = []
        if clean["precision"] != 8:
            hard.append("precision_not_8_bit")
        if clean["components"] != 1:
            hard.append("components_not_grayscale")
        if clean["width"] < 300 or clean["height"] < 300:
            hard.append("dimension_below_300px")
        tolerance = max(MAD_FACTOR * self.mad_bpp, MIN_MARGIN)
        bpp = clean["bytes_per_pixel"]
        if abs(bpp - self.median_bpp) > tolerance:
            soft.append("bytes_per_pixel_outside_reference_band")
        if (clean["width"], clean["height"]) not in self.sizes:
            soft.append("dimension_not_seen_in_reference")
        if hard:
            band = "REFUSE"
            decision = "REJECT_AND_RESEND_ACQUISITION"
        elif soft:
            band = "REVIEW"
            decision = "HOLD_FOR_QC_REVIEW"
        else:
            band = "PASS"
            decision = "ROUTE_TO_RADIOLOGY_QUEUE"
        return {
            "deployment": DEPLOYMENT,
            "simulated": True,
            "archetype_client": ARCHETYPE_CLIENT,
            "file_name": clean["file_name"],
            "band": band,
            "decision": decision,
            "hard_findings": hard,
            "soft_findings": soft,
            "refusal_band": REFUSAL_BAND,
            "dataset": DATASET,
            "rows_used": self.n_rows,
        }


def compute_roi(assumptions: dict) -> dict:
    if not isinstance(assumptions, dict):
        raise ValueError("assumptions must be a JSON object")
    missing = [k for k in ROI_KEYS if k not in assumptions]
    if missing:
        raise ValueError("missing assumption(s): " + ", ".join(missing))
    values = {}
    for k in ROI_KEYS:
        v = assumptions[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
            raise ValueError(f"assumption {k} must be a non-negative number")
        values[k] = float(v)
    value = values["manual_qc_hours_saved_per_week"] * values["weeks_per_year"] * values["loaded_hourly_cost_eur"]
    return {
        "deployment": DEPLOYMENT,
        "currency": CURRENCY,
        "formula": ROI_FORMULA,
        "assumptions": values,
        "annual_value_eur": round(value, 2),
        "note": ROI_NOTE,
    }
