from src.vision.occupancy import OccupancyManager
from src.reporting.event_logger import EventLogger


def create_manager(tmp_path):
    return OccupancyManager(
        table_ids=["T4"],
        occupied_after_seconds=5,
        free_after_seconds=10,
        detection_tolerance_seconds=2,
        event_logger=EventLogger(
            tmp_path / "events.jsonl"
        )
    )


def test_short_detection_gap(tmp_path):

    manager = create_manager(tmp_path)

    manager.update({"T4": {24}}, now=0)
    manager.update({"T4": {24}}, now=1)
    manager.update({"T4": {24}}, now=2)

    # Temporary missed detection.
    manager.update({"T4": set()}, now=3)

    # Same person detected again.
    manager.update({"T4": {24}}, now=4)

    result = manager.update({"T4": {24}}, now=5)

    assert result["T4"]["state"] == "occupied"
    assert result["T4"]["people"] == 1


def test_long_detection_gap(tmp_path):

    manager = create_manager(tmp_path)

    manager.update({"T4": {24}}, now=0)
    manager.update({"T4": {24}}, now=1)

    manager.update({"T4": set()}, now=2)

    # Person returns after tolerance expires.
    manager.update({"T4": {24}}, now=5)

    result = manager.update({"T4": {24}}, now=6)

    assert result["T4"]["state"] == "free"

    result = manager.update({"T4": {24}}, now=10)

    assert result["T4"]["state"] == "occupied"


def test_different_id_does_not_inherit_timer(tmp_path):

    manager = create_manager(tmp_path)

    manager.update({"T4": {24}}, now=0)
    manager.update({"T4": {24}}, now=3)

    # Different person appears.
    manager.update({"T4": {25}}, now=4)

    result = manager.update({"T4": {25}}, now=5)

    assert result["T4"]["state"] == "free"

    result = manager.update({"T4": {25}}, now=9)

    assert result["T4"]["state"] == "occupied"
    