
import cv2
import time

RTSP_URL = "rtsp://localhost:8554/cafe"

def connect_to_stream():
    """Connect to the RTSP video stream."""

    print("Connecting to RTSP stream...")

    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

    # Set a short buffer to reduce video delay
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if cap.isOpened():
        print("RTSP connection successful!")
        return cap

    print("Connection failed.")
    return None

def main():

    cap = None

    frame_count = 0
    start_time = time.time()
    fps = 0

    while True:

        # Connect if disconnected
        if cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()

            cap = connect_to_stream()

            if cap is None:
                print("Retrying in 3 seconds...")
                time.sleep(3)
                continue

        ret, frame = cap.read()

        # Handle stream interruption
        if not ret:
            print("Stream interrupted. Reconnecting...")
            cap.release()
            cap = None
            time.sleep(2)
            continue

        frame_count += 1

        # Calculate FPS every second
        elapsed = time.time() - start_time

        if elapsed >= 1:
            fps = frame_count / elapsed
            frame_count = 0
            start_time = time.time()

        # Display FPS
        cv2.putText(
            frame,
            f"FPS: {fps:.2f}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.imshow("Cafe CCTV - RTSP Feed", frame)

        # Press Q to exit
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    if cap is not None:
        cap.release()

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()