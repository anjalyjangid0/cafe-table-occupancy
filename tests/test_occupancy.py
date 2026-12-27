
import json
from pathlib import Path

from src.vision.occupancy import OccupancyManager


PROJECT_ROOT = Path(__file__).resolve().parents[1]

with open(
    PROJECT_ROOT / "config" / "settings.json",
    "r",
    encoding="utf-8"
) as file:
    settings = json.load(file)


def create_manager():
    return OccupancyManager(
        table_ids=["T1", "T2", "T3", "T4"],
        occupied_after_seconds=settings["occupied_after_seconds"],
        free_after_seconds=settings["free_after_seconds"]
    )


def test_table_becomes_occupied():
    manager = create_manager()

    manager.update({"T1": [1]}, now=1000)
    manager.update({"T1": [1]}, now=1003)

    result = manager.update({"T1": [1]}, now=1005)

    assert result["T1"]["state"] == "occupied"
    assert result["T1"]["people"] == 1


def test_table_becomes_free_after_grace_period():
    manager = create_manager()

    manager.update({"T1": [1]}, now=1000)
    manager.update({"T1": [1]}, now=1005)

    manager.update({"T1": []}, now=1008)
    manager.update({"T1": []}, now=1014)

    result = manager.update({"T1": []}, now=1015)

    assert result["T1"]["state"] == "free"


def test_table_remains_occupied_during_grace_period():
    manager = create_manager()

    manager.update({"T1": [1]}, now=1000)
    manager.update({"T1": [1]}, now=1005)

    result = manager.update({"T1": []}, now=1008)

    assert result["T1"]["state"] == "occupied"
