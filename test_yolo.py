
import cv2
import time
from ultralytics import YOLO

# Load pretrained YOLO model
model = YOLO("yolo11n.pt")

# Connect to RTSP stream
RTSP_URL = "rtsp://localhost:8554/cafe"

cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("Error: Could not connect to RTSP stream")
    exit()

print("Connected to RTSP stream")
print("Starting YOLO person detection...")

prev_time = time.time()

while True:

    ret, frame = cap.read()

    if not ret:
        print("Failed to read frame")
        break

    # Run YOLO on CPU
    results = model.predict(
        source=frame,
        classes=[0],       # Person class only
        device="cpu",
        conf=0.35,
        verbose=False
    )

    # Get detections
    annotated_frame = results[0].plot()

    person_count = len(results[0].boxes)

    # Calculate FPS
    current_time = time.time()
    fps = 1 / max(current_time - prev_time, 0.001)
    prev_time = current_time

    # Display person count and FPS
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

    cv2.imshow("Cafe - YOLO Person Detection", annotated_frame)

    # Press Q to exit
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()

print("YOLO detection stopped")