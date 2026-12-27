import os
import cv2
import time
import logging

from threading import Thread, Event, Condition


logger = logging.getLogger(__name__)


class VideoStream:
    """Threaded video capture with automatic RTSP reconnection."""

    def __init__(
        self,
        source,
        reconnect_interval=2,
        timeout_ms=5000
    ):
        self.source = source
        self.cap = None

        self.reconnect_interval = reconnect_interval
        self.timeout_ms = timeout_ms

        self.is_rtsp = str(source).lower().startswith(
            ("rtsp://", "rtsps://")
        )

        self.stop_event = Event()
        self.condition = Condition()

        self.thread = None
        self.latest_frame = None

        self.frame_id = 0
        self.last_read_id = 0

        self.connected = False
        self.interrupted = False

    def _create_capture(self):
        """Create the OpenCV video capture."""

        if self.is_rtsp:

            os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
                "rtsp_transport;tcp"
            )

            return cv2.VideoCapture(
                self.source,
                cv2.CAP_FFMPEG,
                [
                    cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
                    self.timeout_ms,

                    cv2.CAP_PROP_READ_TIMEOUT_MSEC,
                    self.timeout_ms
                ]
            )

        return cv2.VideoCapture(
            self.source,
            cv2.CAP_FFMPEG
        )

    def open(self):
        """Start the background capture thread."""

        if self.thread is not None:
            if self.thread.is_alive():
                return not self.stop_event.is_set()

        self.stop_event.clear()

        with self.condition:
            self.latest_frame = None
            self.frame_id = 0
            self.last_read_id = 0
            self.connected = False
            self.interrupted = False

        # Preserve sequential reading for local video files.
        if not self.is_rtsp:

            self.cap = self._create_capture()

            if not self.cap.isOpened():
                self.release()
                return False

            return True

        self.thread = Thread(
            target=self._capture_loop,
            name="rtsp-capture",
            daemon=True
        )

        self.thread.start()

        return True

    def _capture_loop(self):
        """Continuously capture the latest RTSP frame."""

        try:

            while not self.stop_event.is_set():

                cap = None

                try:

                    cap = self._create_capture()

                    if not cap.isOpened():

                        logger.warning(
                            "Unable to open video source"
                        )

                    else:

                        logger.info(
                            "Video source connected"
                        )

                        while not self.stop_event.is_set():

                            success, frame = cap.read()

                            if not success or frame is None:

                                logger.warning(
                                    "Video frame read failed"
                                )

                                break

                            with self.condition:

                                self.latest_frame = frame
                                self.frame_id += 1
                                self.connected = True

                                self.condition.notify_all()

                except Exception:

                    logger.exception(
                        "Video capture error"
                    )

                finally:

                    with self.condition:

                        if self.connected:
                            self.interrupted = True

                        self.connected = False
                        self.latest_frame = None

                        self.condition.notify_all()

                    if cap is not None:
                        cap.release()

                if not self.stop_event.is_set():

                    logger.info(
                        "Waiting to reconnect to RTSP"
                    )

                    self.stop_event.wait(
                        self.reconnect_interval
                    )

        finally:

            with self.condition:

                self.connected = False
                self.latest_frame = None

                self.condition.notify_all()

    def read(self):
        """Return the newest unprocessed frame."""

        if not self.is_rtsp:

            if self.cap is None:
                return False, None

            return self.cap.read()

        with self.condition:

            self.condition.wait_for(
                lambda: (
                    self.stop_event.is_set()
                    or self.interrupted
                    or (
                        self.connected
                        and self.latest_frame is not None
                        and self.frame_id != self.last_read_id
                    )
                ),
                timeout=(self.timeout_ms / 1000) + 1
            )

            if self.stop_event.is_set():
                return False, None

            if self.interrupted:

                self.interrupted = False

                return False, None

            if (
                not self.connected
                or self.latest_frame is None
                or self.frame_id == self.last_read_id
            ):
                return False, None

            self.last_read_id = self.frame_id

            return True, self.latest_frame.copy()

    def release(self):
        """Stop capture and release video resources."""

        self.stop_event.set()

        with self.condition:
            self.condition.notify_all()

        if self.thread is not None:

            self.thread.join(
                timeout=(self.timeout_ms / 1000) * 2 + 2
            )

            if self.thread.is_alive():

                logger.warning(
                    "Capture thread did not stop in time"
                )

            else:
                self.thread = None

        if self.cap is not None:

            self.cap.release()
            self.cap = None

        with self.condition:

            self.latest_frame = None
            self.connected = False

            self.condition.notify_all()