
import cv2
import time
from ultralytics import YOLO

# Load YOLO model
model = YOLO("yolo11n.pt")

# RTSP stream
RTSP_URL = "rtsp://localhost:8554/cafe"

cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("Cannot connect to RTSP stream")
    exit()

print("Connected to RTSP")
print("Starting YOLO + ByteTrack tracking...")

prev_time = time.time()

while True:

    ret, frame = cap.read()

    if not ret:
        print("Failed to read frame")
        break

    # YOLO detection + ByteTrack tracking
    results = model.track(
        source=frame,
        persist=True,
        tracker="bytetrack.yaml",
        classes=[0],
        device="cpu",
        conf=0.35,
        verbose=False
    )

    result = results[0]

    # Draw bounding boxes and tracking IDs
    annotated_frame = result.plot()

    # Count tracked people in this frame
    person_count = len(result.boxes)

    # FPS calculation
    current_time = time.time()
    fps = 1 / max(current_time - prev_time, 0.001)
    prev_time = current_time

    # Display count
    cv2.putText(
        annotated_frame,
        f"People: {person_count}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    cv2.putText(
        annotated_frame,
        f"FPS: {fps:.2f}",
        (20, 80),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 255),
        2
    )

    cv2.imshow("Cafe - YOLO + ByteTrack", annotated_frame)

    # Press Q to exit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()

print("Tracking stopped")