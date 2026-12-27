
import cv2

from src.vision.video_stream import VideoStream
from src.vision.person_detector import PersonDetector

RTSP_URL = "rtsp://127.0.0.1:8554/cafe"

def main():
    stream = VideoStream(RTSP_URL)
    detector = PersonDetector()

    try:
        stream.open()
        print("RTSP connected!")
        print("YOLO + ByteTrack tracking started!")

        while True:
            success, frame = stream.read()

            if not success:
                print("Unable to read frame")
                break

            detections = detector.detect(frame)

            for person in detections:
                x1, y1, x2, y2 = person["bbox"]

                track_id = person["track_id"]
                confidence = person["confidence"]

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                display_id = (
                    track_id if track_id is not None else "Pending"
                )

                label = f"ID: {display_id} | {confidence:.2f}"

                cv2.putText(
                    frame,
                    label,
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )

            cv2.imshow("Cafe - YOLO + ByteTrack", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        stream.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()