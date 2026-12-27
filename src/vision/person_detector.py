
from ultralytics import YOLO


class PersonDetector:
    """Detect and track people using YOLO and ByteTrack."""

    def __init__(self, model_path="yolov8n.pt"):
        self.model = YOLO(model_path)

    def detect(self, frame):
        """Return detected people with tracking IDs."""

        results = self.model.track(
            source=frame,
            persist=True,
            tracker="bytetrack.yaml",
            classes=[0],
            conf=0.45,
            imgsz=640,
            device="cpu",
            verbose=False
        )

        detections = []

        for result in results:
            if result.boxes is None:
                continue

            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().tolist()

                track_id = (
                    int(box.id[0].item())
                    if box.id is not None
                    else None
                )

                detections.append({
                    "class": "person",
                    "track_id": track_id,
                    "confidence": float(box.conf[0]),
                    "bbox": [
                        int(x1),
                        int(y1),
                        int(x2),
                        int(y2)
                    ]
                })

        return detections
