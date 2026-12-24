"""TOURGUARD: tour booking cancellation advisory for a Bahrain tour operator.

Archetype: Bahrain tour operator (simulated). Industry: Travel / Tourism.
Dataset: Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019,
119,390 rows, 32 columns. Model: smoothed naive-Bayes additive log-odds scorecard.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field

DEPLOYMENT = "TOURGUARD"
ARCHETYPE_CLIENT = "Bahrain tour operator"
INDUSTRY = "Travel / Tourism"
COUNTRY = "Bahrain"
CURRENCY = "BHD"
DATASET = "Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019, 119,390 rows, 32 columns"

ROI_FORMULA = (
    "annual_protected_nights = flagged_bookings_per_month * share_reconfirmed * months_per_year; "
    "annual_value_bhd = annual_protected_nights * average_tour_margin_bhd_per_night"
)
ROI_KEYS = (
    "flagged_bookings_per_month",
    "share_reconfirmed",
    "months_per_year",
    "average_tour_margin_bhd_per_night",
)
ROI_NOTE = "Assumptions are inputs, not claims about any client. No client figure is asserted."

CATEGORICAL_ALLOWED = {
    "market_segment": {
        "Online TA", "Offline TA/TO", "Groups", "Direct", "Corporate",
        "Complementary", "Aviation", "Undefined",
    },
    "deposit_type": {"No Deposit", "Non Refund", "Refundable"},
    "customer_type": {"Transient", "Transient-Party", "Contract", "Group"},
}
NUMERIC_RANGES = {
    "lead_time": (0, 1000),
    "total_of_special_requests": (0, 10),
    "previous_cancellations": (0, 50),
}
LEAD_BANDS = ((7, "0-7"), (30, "8-30"), (90, "31-90"), (180, "91-180"), (10**9, "181+"))
HIGH_BAND = 0.35
WATCH_BAND = 0.20


def lead_band(days: float) -> str:
    for upper, label in LEAD_BANDS:
        if days <= upper:
            return label
    return "181+"


def _logit(p: float) -> float:
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1 / (1 + z)
    z = math.exp(x)
    return z / (1 + z)


def validate_booking(booking: dict) -> dict:
    if not isinstance(booking, dict):
        raise ValueError("booking must be a JSON object")
    required = list(CATEGORICAL_ALLOWED) + list(NUMERIC_RANGES) + ["booking_ref"]
    missing = [k for k in required if k not in booking]
    if missing:
        raise ValueError("missing required field(s): " + ", ".join(sorted(missing)))
    ref = booking["booking_ref"]
    if not isinstance(ref, str) or not ref.strip():
        raise ValueError("booking_ref must be a non-empty string")
    clean = {"booking_ref": ref.strip()}
    for name, allowed in CATEGORICAL_ALLOWED.items():
        if booking[name] not in allowed:
            raise ValueError(f"invalid {name}={booking[name]!r}; allowed: {', '.join(sorted(allowed))}")
        clean[name] = booking[name]
    for name, (low, high) in NUMERIC_RANGES.items():
        value = booking[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
            raise ValueError(f"{name} must be a number")
        if value < low or value > high or value != int(value):
            raise ValueError(f"{name} must be an integer between {low} and {high}")
        clean[name] = int(value)
    return clean


def _buckets(clean: dict) -> dict:
    out = {name: clean[name] for name in CATEGORICAL_ALLOWED}
    out["lead_band"] = lead_band(clean["lead_time"])
    out["special_requests_band"] = "0" if clean["total_of_special_requests"] == 0 else "1+"
    out["previous_cancellations_band"] = "0" if clean["previous_cancellations"] == 0 else "1+"
    return out


@dataclass
class TourGuardModel:
    alpha: float = 1.0
    n_rows: int = 0
    cancelled_rows: int = 0
    base_rate: float = 0.0
    tables: dict = field(default_factory=dict)

    def train(self, rows: list[dict]) -> "TourGuardModel":
        if not rows:
            raise ValueError("cannot train on zero rows")
        required = list(CATEGORICAL_ALLOWED) + list(NUMERIC_RANGES) + ["is_canceled"]
        missing = [c for c in required if c not in rows[0]]
        if missing:
            raise ValueError("dataset missing column(s): " + ", ".join(missing))
        tables: dict = {}
        cancelled = 0
        for row in rows:
            label = str(row["is_canceled"]).strip() == "1"
            cancelled += int(label)
            clean = {name: row[name] for name in CATEGORICAL_ALLOWED}
            for name in NUMERIC_RANGES:
                clean[name] = float(row[name])
            for name, bucket in _buckets(clean).items():
                cell = tables.setdefault(name, {}).setdefault(bucket, [0, 0])
                cell[0] += 1
                cell[1] += int(label)
        self.n_rows = len(rows)
        self.cancelled_rows = cancelled
        self.base_rate = (cancelled + self.alpha) / (len(rows) + 2 * self.alpha)
        self.tables = tables
        return self

    @classmethod
    def from_csv(cls, path: str, limit: int | None = None) -> "TourGuardModel":
        with open(path, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        if limit is not None:
            rows = rows[:limit]
        return cls().train(rows)

    def decide(self, booking: dict) -> dict:
        if self.n_rows == 0:
            raise ValueError("model is not trained")
        clean = validate_booking(booking)
        base_logit = _logit(self.base_rate)
        score = base_logit
        drivers = []
        for name, bucket in _buckets(clean).items():
            cell = self.tables.get(name, {}).get(bucket)
            if cell is None:
                continue
            rate = (cell[1] + self.alpha) / (cell[0] + 2 * self.alpha)
            contribution = _logit(rate) - base_logit
            score += contribution
            drivers.append({"field": name, "bucket": bucket, "log_odds_contribution": round(contribution, 4)})
        probability = round(min(max(_sigmoid(score), 0.001), 0.999), 4)
        if probability >= HIGH_BAND:
            band = "HIGH"
            decision = "OFFER_ALTERNATIVE_DATE_AND_RECONFIRM"
        elif probability >= WATCH_BAND:
            band = "WATCH"
            decision = "SEND_AGENCY_RECONFIRMATION"
        else:
            band = "LOW"
            decision = "CONFIRM_AS_BOOKED"
        drivers.sort(key=lambda d: d["log_odds_contribution"], reverse=True)
        return {
            "deployment": DEPLOYMENT,
            "simulated": True,
            "archetype_client": ARCHETYPE_CLIENT,
            "booking_ref": clean["booking_ref"],
            "cancel_probability": probability,
            "band": band,
            "decision": decision,
            "top_drivers": drivers[:3],
            "dataset": DATASET,
            "rows_used": self.n_rows,
            "base_cancel_rate": round(self.cancelled_rows / self.n_rows, 4),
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
    if values["share_reconfirmed"] > 1:
        raise ValueError("share_reconfirmed must be between 0 and 1")
    nights = values["flagged_bookings_per_month"] * values["share_reconfirmed"] * values["months_per_year"]
    value = nights * values["average_tour_margin_bhd_per_night"]
    return {
        "deployment": DEPLOYMENT,
        "currency": CURRENCY,
        "formula": ROI_FORMULA,
        "assumptions": values,
        "annual_protected_nights": round(nights, 2),
        "annual_value_bhd": round(value, 2),
        "note": ROI_NOTE,
    }
