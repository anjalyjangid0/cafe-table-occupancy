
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


def test_same_person_occupies_table(tmp_path):

    manager = create_manager(tmp_path)

    result = manager.update({"T1": {1}}, now=0)
    assert result["T1"]["state"] == "free"

    result = manager.update({"T1": {1}}, now=4)
    assert result["T1"]["state"] == "free"

    result = manager.update({"T1": {1}}, now=5)
    assert result["T1"]["state"] == "occupied"
    assert result["T1"]["people"] == 1
    assert result["T1"]["occupied_for_s"] == 5


def test_different_people_do_not_share_timer(tmp_path):

    manager = create_manager(tmp_path)

    manager.update({"T1": {1}}, now=0)
    manager.update({"T1": {2}}, now=3)

    result = manager.update({"T1": {2}}, now=5)
    assert result["T1"]["state"] == "free"

    result = manager.update({"T1": {2}}, now=8)
    assert result["T1"]["state"] == "occupied"


def test_table_becomes_free(tmp_path):

    manager = create_manager(tmp_path)

    manager.update({"T1": {1}}, now=0)
    manager.update({"T1": {1}}, now=5)

    result = manager.update({"T1": set()}, now=10)
    assert result["T1"]["state"] == "occupied"

    result = manager.update({"T1": set()}, now=15)
    assert result["T1"]["state"] == "free"
    assert result["T1"]["people"] == 0
    assert result["T1"]["occupied_for_s"] == 0


def test_multiple_people(tmp_path):

    manager = create_manager(tmp_path)

    manager.update({"T1": {1, 2}}, now=0)

    result = manager.update({"T1": {1, 2}}, now=5)
    assert result["T1"]["state"] == "occupied"
    assert result["T1"]["people"] == 2

    result = manager.update({"T1": {2}}, now=6)
    assert result["T1"]["state"] == "occupied"
    assert result["T1"]["people"] == 1
