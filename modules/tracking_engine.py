import cv2
import numpy as np
import threading
import time

from modules.face_recognition_module import FaceRecognizer
from modules.state_manager import StateManager
from modules.camera_manager import (
    CameraStream,
    draw_detection_overlay,
    frame_to_jpeg,
    create_placeholder_frame
)


class TrackingEngine:

    def __init__(
        self,
        entry_source=0,
        exit_source=None,
        dataset_path="dataset",
        log_dir="logs"
    ):

        self.entry_source = entry_source
        self.exit_source = exit_source
        self.dataset_path = dataset_path

        self.recognizer = FaceRecognizer(
            dataset_path=dataset_path
        )

        self.state_manager = StateManager(
            log_dir=log_dir
        )

        self.entry_cam = CameraStream(
            entry_source,
            name="Entry Camera"
        )

        self.exit_cam = (
            CameraStream(
                exit_source,
                name="Exit Camera"
            )
            if exit_source else None
        )

        self.running = False

        self.lock = threading.Lock()

        self._entry_frame_bytes = None
        self._exit_frame_bytes = None

        self.entry_detections = []
        self.exit_detections = []

        self.recent_events = []

        print("[TrackingEngine] Initialized.")

    # ---------------------------------------------------------
    # START ENGINE
    # ---------------------------------------------------------
    def start(self):

        if self.running:
            return

        self.running = True

        self.entry_cam.start()

        if self.exit_cam:
            self.exit_cam.start()

        threading.Thread(
            target=self._process_entry_loop,
            daemon=True
        ).start()

        threading.Thread(
            target=self._process_exit_loop,
            daemon=True
        ).start()

        print("[TrackingEngine] Started.")

    # ---------------------------------------------------------
    # ENTRY LOOP
    # ---------------------------------------------------------
    def _process_entry_loop(self):

        while self.running:

            frame = self.entry_cam.get_frame()

            if frame is None:

                frame = create_placeholder_frame(
                    message="Entry Camera Offline"
                )

                with self.lock:
                    self._entry_frame_bytes = frame_to_jpeg(frame)

                time.sleep(0.1)
                continue

            detections = []

            faces = self.recognizer.detect_faces(frame)

            for face_rect in faces:

                name, confidence = self.recognizer.recognize_face(
                    frame,
                    face_rect
                )

                print(f"[ENTRY CAMERA] Detected Name = {name}")

                event = False
                state = self.state_manager.get_state(name)

                # -------------------------------------------------
                # ENTRY LOGIC
                # -------------------------------------------------
                if name != "Unknown":

                    print(f"[ENTRY PROCESS] Trying entry for: {name}")

                    current_state = self.state_manager.get_state(name)

                    print(f"[ENTRY PROCESS] Current State = {current_state}")

                    # Allow entry only if currently OUT
                    triggered, new_state = self.state_manager.process_entry(name)

                    print(f"[ENTRY PROCESS] Triggered = {triggered}")

                    if triggered:

                        event = True
                        state = new_state

                        print(f"[ENTRY SUCCESS] {name} entered")

                        self._add_event(
                            name,
                            "IN",
                            "Entry Camera"
                        )

                detections.append({
                    "face_rect": face_rect,
                    "name": name,
                    "confidence": confidence,
                    "state": state,
                    "event": event
                })

            with self.lock:

                self.entry_detections = detections

                self._entry_frame_bytes = frame_to_jpeg(
                    draw_detection_overlay(
                        frame.copy(),
                        detections,
                        "ENTRY CAM"
                    )
                )

            time.sleep(0.04)

    # ---------------------------------------------------------
    # EXIT LOOP
    # ---------------------------------------------------------
    def _process_exit_loop(self):

        while self.running:

            if not self.exit_cam:
                time.sleep(0.5)
                continue

            frame = self.exit_cam.get_frame()

            if frame is None:

                frame = create_placeholder_frame(
                    message="Exit Camera Offline"
                )

                with self.lock:
                    self._exit_frame_bytes = frame_to_jpeg(frame)

                time.sleep(0.1)
                continue

            detections = []

            faces = self.recognizer.detect_faces(frame)

            for face_rect in faces:

                name, confidence = self.recognizer.recognize_face(
                    frame,
                    face_rect
                )

                print(f"[EXIT CAMERA] Detected Name = {name}")

                event = False
                state = self.state_manager.get_state(name)

                # -------------------------------------------------
                # EXIT LOGIC
                # -------------------------------------------------
                if name != "Unknown":

                    print(f"[EXIT PROCESS] Trying exit for: {name}")

                    current_state = self.state_manager.get_state(name)

                    print(f"[EXIT PROCESS] Current State = {current_state}")

                    # Allow exit only if currently IN
                    triggered, new_state = self.state_manager.process_exit(name)

                    print(f"[EXIT PROCESS] Triggered = {triggered}")

                    if triggered:

                        event = True
                        state = new_state

                        print(f"[EXIT SUCCESS] {name} exited")

                        self._add_event(
                            name,
                            "OUT",
                            "Exit Camera"
                        )

                detections.append({
                    "face_rect": face_rect,
                    "name": name,
                    "confidence": confidence,
                    "state": state,
                    "event": event
                })

            with self.lock:

                self.exit_detections = detections

                self._exit_frame_bytes = frame_to_jpeg(
                    draw_detection_overlay(
                        frame.copy(),
                        detections,
                        "EXIT CAM"
                    )
                )

            time.sleep(0.04)

    # ---------------------------------------------------------
    # REGISTRATION
    # ---------------------------------------------------------
    def capture_registration_frames(self, name, count=8):

        images = []

        try:

            for i in range(count):

                frame = self.entry_cam.get_frame()

                if frame is None:
                    print("[REGISTER ERROR] No frame")
                    time.sleep(0.3)
                    continue

                faces = self.recognizer.detect_faces(frame)

                # EXACTLY ONE FACE REQUIRED
                if len(faces) != 1:
                    print("[REGISTER] Ensure exactly ONE face visible")
                    time.sleep(0.3)
                    continue

                x, y, w, h = faces[0]

                face = frame[y:y+h, x:x+w]

                if face.size == 0:
                    continue

                face = cv2.resize(face, (100, 100))

                images.append(face)

                print(f"[REGISTER] Captured {len(images)}/{count}")

                time.sleep(0.3)

            if len(images) < 3:
                print("[REGISTER ERROR] Not enough images")
                return False, 0

            success = self.recognizer.register_person(
                name,
                images
            )

            if success:

                self.reload_recognizer()

                print(f"[REGISTER SUCCESS] {name}")

                return True, len(images)

            return False, 0

        except Exception as e:

            print(f"[REGISTER ERROR] {e}")

            return False, 0

    # ---------------------------------------------------------
    # RELOAD RECOGNIZER
    # ---------------------------------------------------------
    def reload_recognizer(self):

        self.recognizer = FaceRecognizer(
            dataset_path=self.dataset_path
        )

        print("[TrackingEngine] Recognizer Reloaded")

    # ---------------------------------------------------------
    # RECENT EVENTS
    # ---------------------------------------------------------
    def _add_event(self, name, status, camera):

        from datetime import datetime

        event = {
            "name": name,
            "status": status,
            "camera": camera,
            "time": datetime.now().strftime("%H:%M:%S")
        }

        with self.lock:

            self.recent_events.insert(0, event)

            if len(self.recent_events) > 50:
                self.recent_events = self.recent_events[:50]

    # ---------------------------------------------------------
    # ENTRY STREAM
    # ---------------------------------------------------------
    def get_entry_stream(self):

        while self.running:

            with self.lock:
                data = self._entry_frame_bytes

            if data:

                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n'
                    + data +
                    b'\r\n'
                )

            time.sleep(0.04)

    # ---------------------------------------------------------
    # EXIT STREAM
    # ---------------------------------------------------------
    def get_exit_stream(self):

        while self.running:

            with self.lock:
                data = self._exit_frame_bytes

            if data:

                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n'
                    + data +
                    b'\r\n'
                )

            time.sleep(0.04)

    # ---------------------------------------------------------
    # DASHBOARD DATA
    # ---------------------------------------------------------
    def get_dashboard_data(self):

        with self.lock:

            recent = list(self.recent_events[:10])

            entry_dets = list(self.entry_detections)

            exit_dets = list(self.exit_detections)

        summary = self.state_manager.get_summary()

        users = self.recognizer.get_registered_users()

        return {
            "summary": summary,
            "recent_events": recent,
            "registered_users": users,

            "entry_detections": [
                {
                    "name": d["name"],
                    "state": d["state"]
                }
                for d in entry_dets
            ],

            "exit_detections": [
                {
                    "name": d["name"],
                    "state": d["state"]
                }
                for d in exit_dets
            ],

            "entry_cam_online": self.entry_cam.is_connected(),

            "exit_cam_online": (
                self.exit_cam.is_connected()
                if self.exit_cam else False
            ),
        }