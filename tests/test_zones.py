
from pathlib import Path

from src.vision.zone_utils import (
    load_zones,
    find_table_for_point
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ZONES_PATH = PROJECT_ROOT / "config" / "zones.json"

def test_zones_load_successfully():
    zones = load_zones(ZONES_PATH)

    assert zones is not None
    assert len(zones) > 0

def test_point_inside_table():
    zones = load_zones(ZONES_PATH)

    test_points = [
        (1150, 344),
        (1170, 485),
        (1226, 630),
        (1250, 868)
    ]

    for point in test_points:
        table_id = find_table_for_point(point, zones)

        assert table_id is not None, (
            f"Point {point} was not assigned to a table"
        )

def test_point_outside_tables():
    zones = load_zones(ZONES_PATH)

    table_id = find_table_for_point((100, 100), zones)

    assert table_id is None