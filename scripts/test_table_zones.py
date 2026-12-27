
import cv2
import json
from pathlib import Path

from src.vision.video_stream import VideoStream
from src.vision.person_detector import PersonDetector
from src.vision.occupancy import OccupancyManager
from src.vision.zone_utils import (
    load_zones,
    find_table_for_point
)


RTSP_URL = "rtsp://127.0.0.1:8554/cafe"

PROJECT_ROOT = Path(__file__).resolve().parents[1]

ZONES_PATH = PROJECT_ROOT / "config" / "zones.json"
SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.json"


def main():

    stream = VideoStream(RTSP_URL)
    detector = PersonDetector()

    zones = load_zones(ZONES_PATH)

    # Load occupancy settings.
    with open(SETTINGS_PATH, "r", encoding="utf-8") as file:
        settings = json.load(file)

    # Initialize occupancy manager.
    manager = OccupancyManager(
        table_ids=[table["id"] for table in zones],
        occupied_after_seconds=settings["occupied_after_seconds"],
        free_after_seconds=settings["free_after_seconds"]
    )

    print(f"Loaded {len(zones)} table zones")

    try:

        stream.open()

        print("RTSP connected!")
        print("Live occupancy monitoring started!")

        while True:

            success, frame = stream.read()

            if not success:
                print("Unable to read frame")
                break

            detections = detector.detect(frame)

            table_people = {
                table["id"]: set()
                for table in zones
            }

            # Assign tracked people to tables.
            for person in detections:

                x1, y1, x2, y2 = person["bbox"]

                track_id = person["track_id"]
                confidence = person["confidence"]

                point = (
                    (x1 + x2) // 2,
                    (y1 + y2) // 2
                )

                table_id = find_table_for_point(
                    point,
                    zones
                )

                if table_id is not None and track_id is not None:
                    table_people[table_id].add(track_id)

                # Draw person bounding box.
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                cv2.circle(
                    frame,
                    point,
                    6,
                    (0, 0, 255),
                    -1
                )

                assigned_table = table_id or "Outside"

                label = (
                    f"ID:{track_id} | "
                    f"{confidence:.2f} | "
                    f"{assigned_table}"
                )

                cv2.putText(
                    frame,
                    label,
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )

            # Update occupancy states.
            table_states = manager.update(table_people)

            # Draw table states.
            for table in zones:

                table_id = table["id"]
                polygon = table["polygon"]

                status = table_states[table_id]

                state = status["state"]
                people = status["people"]
                duration = status["occupied_for_s"]

                # Select polygon color.
                if state == "occupied":
                    color = (0, 0, 255)

                elif people > 0:
                    color = (0, 255, 255)

                else:
                    color = (0, 255, 0)

                cv2.polylines(
                    frame,
                    [polygon],
                    isClosed=True,
                    color=color,
                    thickness=3
                )

                x, y = polygon[0]

                display_state = state.upper()

                if state == "free" and people > 0:
                    display_state = "PENDING"

                label = f"{table_id} | {display_state} | P:{people} | {duration:.1f}s"

                cv2.putText(
                    frame,
                    label,
                    (int(x), max(int(y) - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    color,
                    2
                )

            # Resize only for display.
            display_frame = cv2.resize(
                frame,
                (1280, 720),
                interpolation=cv2.INTER_AREA
            )
            cv2.imshow(
                "Cafe - Live Table Occupancy",
                display_frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        stream.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
