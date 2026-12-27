
import cv2
from src.vision.video_stream import VideoStream

RTSP_URL = "rtsp://127.0.0.1:8554/cafe"

def main():
    stream = VideoStream(RTSP_URL)

    try:
        stream.open()
        print("RTSP connection successful!")

        frame_count = 0

        while True:
            success, frame = stream.read()

            if not success:
                print("Unable to read frame. Stream may have stopped.")
                break

            frame_count += 1

            if frame_count % 30 == 0:
                height, width = frame.shape[:2]
                print(
                    f"Frames received: {frame_count}, "
                    f"Resolution: {width}x{height}"
                )

            cv2.imshow("Cafe CCTV Stream", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except RuntimeError as error:
        print("Stream error:", error)

    finally:
        stream.release()
        cv2.destroyAllWindows()
        print("Video stream closed.")

if __name__ == "__main__":
    main()