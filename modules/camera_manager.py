import cv2
import numpy as np
import threading
import time
from datetime import datetime


class CameraStream:
    """Thread-safe camera stream with buffered frame access."""

    def __init__(self, source, name="Camera", width=640, height=480):
        self.source = source
        self.name = name
        self.width = width
        self.height = height
        self.cap = None
        self.frame = None
        self.running = False
        self.lock = threading.Lock()
        self.last_frame_time = 0
        self._connect()

    def _connect(self):
        """Attempt to connect to camera source."""
        try:
            # 🔥 SIMPLIFIED (REMOVED BACKEND ISSUES)
            self.cap = cv2.VideoCapture(self.source)

            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            if self.cap.isOpened():
                print(f"[CameraStream] {self.name} connected: {self.source}")
            else:
                print(f"[CameraStream] {self.name} FAILED to connect: {self.source}")

        except Exception as e:
            print(f"[CameraStream] Error connecting {self.name}: {e}")

    def start(self):
        """Start background frame capture thread."""
        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

    def _capture_loop(self):
        """Continuously capture frames from camera."""
        while self.running:
            if self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()

                # 🔥 DEBUG OUTPUT
                if not ret:
                    print(f"[ERROR] {self.name} frame not received")

                if ret and frame is not None:
                    with self.lock:
                        self.frame = frame.copy()
                        self.last_frame_time = time.time()
                else:
                    print(f"[RECONNECT] {self.name} trying to reconnect...")
                    time.sleep(1)
                    self._connect()
            else:
                print(f"[DISCONNECTED] {self.name} not opened, reconnecting...")
                time.sleep(1)
                self._connect()

            time.sleep(0.03)

    def get_frame(self):
        """Get the latest captured frame."""
        with self.lock:
            if self.frame is not None:
                return self.frame.copy()
        return None

    def is_connected(self):
        """Check if camera is connected and producing frames."""
        if time.time() - self.last_frame_time > 5:
            return False
        return self.cap is not None and self.cap.isOpened()

    def stop(self):
        """Stop the capture thread."""
        self.running = False
        if self.cap:
            self.cap.release()


def create_placeholder_frame(width=640, height=480, message="Camera Offline"):
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:] = (20, 20, 30)

    for i in range(0, width, 40):
        cv2.line(frame, (i, 0), (i, height), (30, 30, 40), 1)
    for i in range(0, height, 40):
        cv2.line(frame, (0, i), (width, i), (30, 30, 40), 1)

    font = cv2.FONT_HERSHEY_SIMPLEX
    text_size = cv2.getTextSize(message, font, 0.8, 2)[0]
    text_x = (width - text_size[0]) // 2
    text_y = height // 2

    cv2.putText(frame, message, (text_x, text_y), font, 0.8, (0, 100, 200), 2)
    cv2.putText(frame, "NO SIGNAL", (width // 2 - 55, height // 2 + 35),
                font, 0.6, (0, 60, 120), 1)

    return frame


def draw_detection_overlay(frame, detections, camera_label=""):
    height, width = frame.shape[:2]

    ts = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
    cv2.putText(frame, ts, (10, height - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 200, 100), 1)

    if camera_label:
        cv2.putText(frame, camera_label, (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)

    for det in detections:
        x, y, w, h = det["face_rect"]
        name = det["name"]
        state = det.get("state", "")

        if name == "Unknown":
            color = (0, 80, 220)
        elif state == "IN":
            color = (50, 220, 50)
        else:
            color = (200, 200, 50)

        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)

    return frame


def frame_to_jpeg(frame, quality=85):
    ret, buffer = cv2.imencode('.jpg', frame,
                               [cv2.IMWRITE_JPEG_QUALITY, quality])
    if ret:
        return buffer.tobytes()
    return None