from src.vision.occupancy import OccupancyManager
from src.reporting.event_logger import EventLogger


def create_manager(tmp_path):
    return OccupancyManager(
        table_ids=["T1"],
        occupied_after_seconds=5,
        free_after_seconds=10,
        event_logger=EventLogger(
            tmp_path / "events.jsonl"
        )
    )


def test_pending_occupancy_resets_after_reconnection(tmp_path):

    manager = create_manager(tmp_path)

    # Person detected before disconnection.
    manager.update({"T1": {1}}, now=0)

    result = manager.update({"T1": {1}}, now=3)
    assert result["T1"]["state"] == "free"

    # Camera reconnects after an interruption.
    manager.reset_observation(now=23)

    result = manager.update({"T1": {1}}, now=23)
    assert result["T1"]["state"] == "free"

    # Person must qualify again for 5 seconds.
    result = manager.update({"T1": {1}}, now=28)
    assert result["T1"]["state"] == "occupied"


def test_occupied_table_preserved_after_reconnection(tmp_path):

    manager = create_manager(tmp_path)

    manager.update({"T1": {1}}, now=0)

    result = manager.update({"T1": {1}}, now=5)
    assert result["T1"]["state"] == "occupied"

    # Camera reconnects.
    manager.reset_observation(now=30)

    # No person detected immediately after recovery.
    result = manager.update({"T1": set()}, now=30)
    assert result["T1"]["state"] == "occupied"

    # Free threshold has not been reached.
    result = manager.update({"T1": set()}, now=39)
    assert result["T1"]["state"] == "occupied"

    # Table becomes free after 10 seconds.
    result = manager.update({"T1": set()}, now=40)
    assert result["T1"]["state"] == "free"