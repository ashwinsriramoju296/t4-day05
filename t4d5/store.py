"""JSON decision store: append-only list with event ids and UTC timestamps."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone


class DecisionStore:
    def __init__(self, path: str):
        self.path = path

    def load(self) -> list:
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as handle:
            return json.load(handle)

    def append(self, record: dict) -> dict:
        event = {
            "event_id": str(uuid.uuid4()),
            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "record": record,
        }
        rows = self.load()
        rows.append(event)
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(rows, handle, indent=2)
        os.replace(tmp, self.path)
        return event
