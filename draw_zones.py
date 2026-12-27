
import cv2
import json

RTSP_URL = "rtsp://localhost:8554/cafe"
DISPLAY_WIDTH = 960

cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    raise RuntimeError("Cannot connect to RTSP stream")

print("Capturing one frame for zone selection...")

ret, frame = cap.read()
cap.release()

if not ret:
    raise RuntimeError("Could not read RTSP frame")

height, width = frame.shape[:2]

scale = min(DISPLAY_WIDTH / width, 1.0)
display_width = int(width * scale)
display_height = int(height * scale)

display_frame = cv2.resize(
    frame,
    (display_width, display_height)
)

points = []
tables = []
current_table = 1

def mouse_callback(event, x, y, flags, param):
    global points

    if event == cv2.EVENT_LBUTTONDOWN:
        original_x = int(x / scale)
        original_y = int(y / scale)

        points.append([original_x, original_y])

        print(f"Point added: ({original_x}, {original_y})")

cv2.namedWindow("Table Zone Selector")
cv2.setMouseCallback("Table Zone Selector", mouse_callback)

print("\nINSTRUCTIONS")
print("Click at least 3 corners of a table.")
print("N = Finish current table")
print("U = Undo last point")
print("R = Reset current polygon")
print("S = Save zones.json")
print("Q = Quit without saving")

while True:

    canvas = display_frame.copy()

    # Draw completed table polygons
    for table in tables:
        polygon = [
            (int(x * scale), int(y * scale))
            for x, y in table["polygon"]
        ]

        cv2.polylines(
            canvas,
            [__import__("numpy").array(polygon)],
            True,
            (0, 255, 0),
            2
        )

        cv2.putText(
            canvas,
            table["id"],
            polygon[0],
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

    # Draw current polygon points
    for x, y in points:
        px = int(x * scale)
        py = int(y * scale)
        cv2.circle(canvas, (px, py), 5, (0, 0, 255), -1)

    if len(points) >= 2:
        current_polygon = [
            (int(x * scale), int(y * scale))
            for x, y in points
        ]

        for i in range(len(current_polygon) - 1):
            cv2.line(
                canvas,
                current_polygon[i],
                current_polygon[i + 1],
                (0, 0, 255),
                2
            )

    cv2.putText(
        canvas,
        f"Selecting: T{current_table} | Points: {len(points)}",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 0),
        2
    )

    cv2.imshow("Table Zone Selector", canvas)

    key = cv2.waitKey(20) & 0xFF

    if key == ord("n"):

        if len(points) < 3:
            print("A polygon needs at least 3 points")
            continue

        tables.append({
            "id": f"T{current_table}",
            "polygon": points.copy()
        })

        print(f"T{current_table} saved temporarily")

        points.clear()
        current_table += 1

    elif key == ord("u"):

        if points:
            points.pop()
            print("Last point removed")

    elif key == ord("r"):

        points.clear()
        print("Current polygon reset")

    elif key == ord("s"):

        if points:
            print("Finish the current polygon by pressing N first")
            continue

        if not tables:
            print("No table zones selected")
            continue

        with open("zones.json", "w") as file:
            json.dump(
                {"tables": tables},
                file,
                indent=4
            )

        print("zones.json created successfully")
        break

    elif key == ord("q"):
        print("Exited without saving")
        break

cv2.destroyAllWindows()