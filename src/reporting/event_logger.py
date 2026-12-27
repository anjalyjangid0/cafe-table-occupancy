
import json
from datetime import datetime, timezone
from pathlib import Path


class EventLogger:
    def __init__(self, log_file="logs/occupancy_events.jsonl"):
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def log_event(
        self,
        table_id,
        state,
        people,
        occupied_for_s
    ):
        event = {
            "ts": datetime.now(timezone.utc).isoformat(
                timespec="seconds"
            ).replace("+00:00", "Z"),
            "table": table_id,
            "state": state,
            "people": people,
            "occupied_for_s": round(occupied_for_s)
        }

        with self.log_file.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event) + "\n")

        return event
