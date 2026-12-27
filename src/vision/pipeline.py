
import json
import time
import logging
from pathlib import Path
from threading import Event, Lock

from src.vision.video_stream import VideoStream
from src.vision.person_detector import PersonDetector
from src.vision.occupancy import OccupancyManager
from src.vision.zone_utils import (
    load_zones,
    find_table_for_point
)


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class OccupancyPipeline:

    def __init__(
        self,
        rtsp_url="rtsp://127.0.0.1:8554/cafe"
    ):

        self.rtsp_url = rtsp_url

        self.zones = load_zones(
            PROJECT_ROOT / "config" / "zones.json"
        )

        with open(
            PROJECT_ROOT / "config" / "settings.json",
            "r",
            encoding="utf-8"
        ) as file:
            settings = json.load(file)

        self.manager = OccupancyManager(
            table_ids=[
                table["id"] for table in self.zones
            ],
            occupied_after_seconds=settings[
                "occupied_after_seconds"
            ],
            free_after_seconds=settings[
                "free_after_seconds"
            ]
        )

        self.lock = Lock()
        self.stop_event = Event()

        self.table_states = self.manager.get_all()

        self.running = False
        self.connected = False
        self.fps = 0.0
        self.last_error = None

    def run(self):

        stream = None

        with self.lock:
            self.running = True
            self.last_error = None

        try:

            detector = PersonDetector()
            stream = VideoStream(self.rtsp_url)

            stream.open()

            frame_count = 0
            start_time = time.monotonic()
            stream_interrupted = False

            while not self.stop_event.is_set():

                success, frame = stream.read()

                if not success:
                    stream_interrupted = True

                    with self.lock:
                        self.connected = False
                        self.fps = 0.0

                    self.stop_event.wait(1)
                    continue

                if stream_interrupted:
                    self.manager.reset_observation()

                    # Reset ByteTrack tracking state.
                    predictor = getattr(detector.model, "predictor", None)

                    for tracker in getattr(predictor, "trackers", []):
                        tracker.reset()

                    frame_count = 0
                    start_time = time.monotonic()
                    stream_interrupted = False

                    logger.info("Observation timers reset after reconnection")

                detections = detector.detect(frame)

                table_people = {
                    table["id"]: set()
                    for table in self.zones
                }

                for person in detections:

                    x1, y1, x2, y2 = person["bbox"]

                    track_id = person["track_id"]

                    if track_id is None:
                        continue

                    point = (
                        (x1 + x2) // 2,
                        (y1 + y2) // 2
                    )

                    table_id = find_table_for_point(
                        point,
                        self.zones
                    )

                    if table_id is not None:
                        table_people[table_id].add(
                            track_id
                        )

                states = self.manager.update(
                    table_people
                )

                frame_count += 1

                elapsed = (
                    time.monotonic() - start_time
                )

                with self.lock:

                    self.connected = True
                    self.table_states = states

                    if elapsed >= 1:

                        self.fps = round(
                            frame_count / elapsed,
                            2
                        )

                        frame_count = 0
                        start_time = time.monotonic()

        except Exception as exc:

            logger.exception("Pipeline failed")

            with self.lock:
                self.last_error = str(exc)

        finally:

            if stream is not None:
                stream.release()

            with self.lock:
                self.running = False
                self.connected = False
                self.fps = 0.0

    def get_tables(self):

        with self.lock:

            return {
                table_id: status.copy()
                for table_id, status
                in self.table_states.items()
            }

    def get_health(self):

        with self.lock:

            return {
                "running": self.running,
                "connected": self.connected,
                "fps": self.fps if self.connected else 0.0,
                "error": self.last_error
            }

    def stop(self):

        self.stop_event.set()
