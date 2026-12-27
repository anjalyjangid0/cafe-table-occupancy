# Cafe Table Occupancy from a CCTV Feed

**Author:** Anjaly Jangid  
**Assignment:** iKorex Intelligent Process Automation  

## 1. Project Overview

A lightweight, CPU-only computer vision service that monitors cafe table occupancy using a fixed RTSP camera feed.

The system detects and tracks people, identifies occupied and free tables, calculates people counts and occupancy durations, records state transitions, and exposes real-time information through a REST API.

## 2. Features

- RTSP video streaming with automatic reconnection.
- Person detection using YOLOv8n.
- Person tracking using ByteTrack.
- Configurable polygon-based table zones.
- Per-table occupancy status and people count.
- Occupancy duration tracking.
- Threaded video capture with latest-frame processing.
- JSON Lines event logging.
- FastAPI REST endpoints.
- CPU-only Linux deployment using Docker.
- Automated unit tests.

## 3. System Architecture

```text
RTSP Video Feed
       |
Threaded Video Capture
       |
Latest Frame Buffer
       |
YOLOv8n Person Detection
       |
ByteTrack Person Tracking
       |
Polygon-Based Table Assignment
       |
Occupancy Manager
       |
       +------------------+
       |                  |
JSONL Event Logger    FastAPI REST API
```

## 4. Technology Stack

- Python 3.11
- OpenCV
- YOLOv8n (Ultralytics)
- ByteTrack
- PyTorch (CPU)
- NumPy
- FastAPI
- Uvicorn
- Pydantic
- LAP
- FFmpeg
- MediaMTX
- Docker and Docker Compose
- pytest

## 5. Setup and Execution

### Prerequisites

- Docker
- Docker Compose
- FFmpeg
- Git
### Clone the Repository

```bash
git clone https://github.com/anjalyjangid0/cafe-table-occupancy.git
cd cafe-table-occupancy
```

### Prepare Sample Video

Download the sample restaurant video from Mixkit:

https://mixkit.co/free-stock-video/customers-in-a-minimalist-style-restaurant-4385/

Create a `videos` directory and save the video as:

```text
videos/cafe.mp4
```

### Model Weights

The YOLOv8n model weights (`yolov8n.pt`) are automatically downloaded during the Docker build.

An internet connection is required for the initial build. Model weights are not included in the Git repository.

### Start Docker Containers

```bash
docker compose up -d --build
```

### Start RTSP Streaming

Run the following command in a separate terminal:

```bash
ffmpeg -re -stream_loop -1 -i "videos/cafe.mp4" -an -vf "fps=8" -c:v libx264 -preset ultrafast -tune zerolatency -crf 18 -pix_fmt yuv420p -g 16 -threads 2 -rtsp_transport tcp -f rtsp rtsp://127.0.0.1:8554/cafe
```

The application connects to MediaMTX through the internal Docker network.

### Stop the Application

Stop FFmpeg using Ctrl+C and run:

```bash
docker compose down
```

## 6. REST API

Base URL: http://localhost:8000

| Endpoint | Description |
|----------|-------------|
| GET / | Service information |
| GET /health | Application health, RTSP connectivity and FPS |
| GET /tables | Current table occupancy information |
| GET /docs | Swagger API documentation |

### Example Table Response

```json
{
    "T1": {
        "state": "free",
        "people": 0,
        "occupied_for_s": 0
    },
    "T3": {
        "state": "occupied",
        "people": 2,
        "occupied_for_s": 57.99
    }
}
```

## 7. Configuration

Table polygons are defined in:

```text
config/zones.json
```

Occupancy thresholds are defined in:

```text
config/settings.json
```

Current configuration:

```json
{
    "occupied_after_seconds": 3,
    "free_after_seconds": 5
}
```

| Parameter | Value |
|-----------|-------|
| Occupied threshold | 3 seconds |
| Free threshold | 5 seconds |
| Detection gap tolerance | 2 seconds |
| Detection confidence | 0.45 |
| Inference image size | 640 |
| Input video FPS | 8 |
| Processing device | CPU |

A table becomes occupied when the same tracked person remains inside its zone for the configured duration.

A table becomes free when no people are detected inside its zone for the configured free threshold.

Short detection gaps are tolerated to reduce incorrect occupancy transitions.

## 8. Event Logging

Table state transitions are recorded in:

```text
logs/occupancy_events.jsonl
```

Example event:

```json
{
    "ts": "2026-12-27T05:30:00Z",
    "table": "T3",
    "state": "occupied",
    "people": 2,
    "occupied_for_s": 3
}
```

Each event contains a UTC timestamp, table ID, occupancy state, people count and occupancy duration.

## 9. Technical Decisions

- YOLOv8n was selected for lightweight CPU-based person detection.
- ByteTrack provides temporary tracking IDs without facial recognition.
- Bounding-box centre points are used for polygon-based table assignment.
- Configurable time thresholds reduce false occupancy transitions caused by people walking through table zones.
- A dedicated background thread continuously captures RTSP frames.
- A single latest-frame buffer reduces processing latency and avoids accumulating outdated frames.
- Automatic reconnection handles temporary RTSP interruptions.
- FastAPI provides lightweight access to current occupancy information.
- Docker provides a reproducible Linux deployment environment.

## 10. CPU Performance

| Parameter | Value |
|-----------|-------|
| Hardware | Laptop CPU |
| System RAM | Approximately 8 GB |
| Input resolution | 1920 x 1080 |
| Input stream FPS | 8 |
| Inference image size | 640 |
| Observed processing FPS | 4.39 |
| Deployment environment | Linux Docker container |
| GPU requirement | None |

The reported 4.39 FPS is a single observed live Docker measurement. Actual processing throughput varies depending on scene complexity and available CPU resources.

Threaded video capture was implemented to address slow-reader warnings, video buffering and decoding issues observed during integration testing.

## 11. Testing

Run unit tests locally:

```bash
python -m pytest tests -v
```

Run unit tests inside Docker:

```bash
docker compose run --rm --no-deps cafe-app python -m pytest tests -v
```

Tests cover:

- Occupancy state transitions.
- Tracking-based dwell time.
- Polygon membership.
- JSONL event logging.
- Detection gap tolerance.
- Occupancy timer reset after reconnection.

## 12. Limitations and Assumptions

- The camera is fixed and table zones require manual calibration.
- Zone membership approximates seating rather than explicitly classifying sitting posture.
- Standing customers or staff may be counted if they remain inside a table zone.
- Occlusion, poor lighting and tracking ID changes may affect accuracy.
- Intermediate frames are intentionally skipped when inference is slower than video capture.
- The demonstration uses prerecorded sample footage streamed through RTSP instead of a physical CCTV camera.
- During RTSP interruptions, the API may retain the last known table states. Clients should check the health endpoint for connectivity.
- Performance depends on available CPU and memory resources.

## 13. Deployment on NVIDIA Jetson

1. Use a JetPack-compatible ARM64 deployment environment.
2. Export YOLOv8n to ONNX or TensorRT.
3. Enable FP16 inference where supported.
4. Use GStreamer with hardware-accelerated video decoding.
5. Benchmark FPS, latency, memory usage and thermal performance.

## 14. Privacy and Data Handling

- No face recognition or biometric identification is performed.
- No video frames or faces are stored during normal service operation.
- Temporary tracking IDs are used internally for occupancy calculations.
- API responses expose table-level counts, states and durations.
- Event logs contain occupancy information rather than personal identities.
- Visual debugging is performed separately from the normal service.

## 15. Acknowledgements

- Ultralytics YOLO
- ByteTrack
- OpenCV
- PyTorch
- NumPy
- FastAPI
- Uvicorn
- Pydantic
- LAP
- FFmpeg
- MediaMTX
- Docker
- pytest
- Mixkit for sample restaurant footage

OpenAI ChatGPT was used as an AI coding assistant for implementation guidance, debugging, testing and documentation.

## Author

Anjaly Jangid

Developed as part of the Junior Developer technical assignment for iKorex Intelligent Process Automation.