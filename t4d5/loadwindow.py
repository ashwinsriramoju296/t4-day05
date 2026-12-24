"""LOADWINDOW: grid maintenance window advisement for a Kuwait transmission operator.

Archetype: Kuwait transmission operator (simulated). Industry: Energy Storage / Transmission.
No dataset. Deterministic rule service. Input records must be marked
synthetic: true so the module cannot be mistaken for live client data.
"""

from __future__ import annotations

import math

DEPLOYMENT = "LOADWINDOW"
ARCHETYPE_CLIENT = "Kuwait transmission operator"
INDUSTRY = "Energy Storage / Transmission"
COUNTRY = "Kuwait"
CURRENCY = "KWD"
DATASET = "none (deterministic rules; synthetic test fixture only)"

ROI_FORMULA = (
    "annual_value_kwd = outage_planning_hours_saved_per_week * weeks_per_year * loaded_hourly_cost_kwd"
)
ROI_KEYS = ("outage_planning_hours_saved_per_week", "weeks_per_year", "loaded_hourly_cost_kwd")
ROI_NOTE = "Assumptions are inputs, not claims about any client. No client figure is asserted."

FEEDER_CLASSES = {"residential", "industrial", "mixed"}


def validate_record(record: dict) -> dict:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    if record.get("synthetic") is not True:
        raise ValueError("rule-based deployment accepts only records marked synthetic: true")
    required = [
        "record_ref", "feeder_class", "forecast_peak_load_mw", "reserve_margin_pct",
        "crew_available", "critical_customers",
    ]
    missing = [k for k in required if k not in record]
    if missing:
        raise ValueError("missing required field(s): " + ", ".join(sorted(missing)))
    ref = record["record_ref"]
    if not isinstance(ref, str) or not ref.strip():
        raise ValueError("record_ref must be a non-empty string")
    clean = {"synthetic": True, "record_ref": ref.strip()}
    if record["feeder_class"] not in FEEDER_CLASSES:
        raise ValueError(f"invalid feeder_class={record['feeder_class']!r}; allowed: {', '.join(sorted(FEEDER_CLASSES))}")
    clean["feeder_class"] = record["feeder_class"]
    for name, low, high in (("forecast_peak_load_mw", 0, 500), ("reserve_margin_pct", 0, 100)):
        value = record[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
            raise ValueError(f"{name} must be a number")
        if value < low or value > high:
            raise ValueError(f"{name} must be between {low} and {high}")
        clean[name] = float(value)
    if not isinstance(record["crew_available"], bool):
        raise ValueError("crew_available must be true or false")
    clean["crew_available"] = record["crew_available"]
    value = record["critical_customers"]
    if isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > 1000:
        raise ValueError("critical_customers must be an integer between 0 and 1000")
    clean["critical_customers"] = value
    return clean


def decide(record: dict) -> dict:
    clean = validate_record(record)
    if clean["reserve_margin_pct"] < 10 and clean["critical_customers"] > 0:
        level, action = "RED", "DENY_WINDOW_AND_RAISE_RESERVE"
    elif clean["reserve_margin_pct"] < 15:
        level, action = "AMBER", "RESCHEDULE_TO_OFF_PEAK"
    elif not clean["crew_available"]:
        level, action = "AMBER", "RESCHEDULE_AWAITING_CREW"
    elif clean["forecast_peak_load_mw"] > 150 and clean["reserve_margin_pct"] < 20:
        level, action = "AMBER", "REQUIRE_EXTRA_GENERATION_CHECK"
    else:
        level, action = "GREEN", "APPROVE_WINDOW"
    return {
        "deployment": DEPLOYMENT,
        "record_ref": clean["record_ref"],
        "synthetic": True,
        "exception_level": level,
        "action": action,
        "simulated": True,
        "archetype_client": ARCHETYPE_CLIENT,
        "dataset": DATASET,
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
    value = values["outage_planning_hours_saved_per_week"] * values["weeks_per_year"] * values["loaded_hourly_cost_kwd"]
    return {
        "deployment": DEPLOYMENT,
        "currency": CURRENCY,
        "formula": ROI_FORMULA,
        "assumptions": values,
        "annual_value_kwd": round(value, 2),
        "note": ROI_NOTE,
    }
