
import json

from src.reporting.event_logger import EventLogger


def test_event_logger_writes_jsonl(tmp_path):
    log_file = tmp_path / "occupancy_events.jsonl"

    logger = EventLogger(log_file)

    event = logger.log_event(
        table_id="T1",
        state="occupied",
        people=2,
        occupied_for_s=120
    )

    assert event["table"] == "T1"
    assert event["state"] == "occupied"
    assert event["people"] == 2
    assert event["occupied_for_s"] == 120

    lines = log_file.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 1

    saved_event = json.loads(lines[0])

    assert saved_event["table"] == "T1"
    assert saved_event["state"] == "occupied"


def test_event_logger_appends_events(tmp_path):
    log_file = tmp_path / "occupancy_events.jsonl"

    logger = EventLogger(log_file)

    logger.log_event("T1", "occupied", 2, 120)
    logger.log_event("T1", "free", 0, 120)

    lines = log_file.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 2

    assert json.loads(lines[0])["state"] == "occupied"
    assert json.loads(lines[1])["state"] == "free"
