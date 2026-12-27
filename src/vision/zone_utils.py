
import json
import cv2
import numpy as np
from pathlib import Path

def load_zones(config_path):
    """Load table polygons from zones.json."""

    with open(config_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    zones = data["tables"]

    for table in zones:
        table["polygon"] = np.array(
            table["polygon"],
            dtype=np.int32
        )

    return zones

def is_point_inside_polygon(point, polygon):
    """
    Check whether a point is inside a polygon.

    Returns:
        True  - inside or on boundary
        False - outside
    """

    result = cv2.pointPolygonTest(
        polygon,
        (float(point[0]), float(point[1])),
        False
    )

    return result >= 0

def find_table_for_point(point, zones):
    """
    Find which table contains the given point.

    Returns table ID or None.
    """

    for table in zones:

        polygon = table["polygon"]

        if is_point_inside_polygon(point, polygon):
            return table["id"]

    return None