"""
Configuration file for Smart Entry-Exit Management System
Edit this file to customize the system.
"""

# ─── Camera Configuration ─────────────────────────────────────────────────────

# Entry Camera: laptop webcam = 0, external USB = 1
ENTRY_CAMERA_SOURCE = 0

# Exit Camera: set to None to disable, or:
#   - IP Camera URL: "http://192.168.1.100:8080/video"
#   - DroidCam URL:  "http://192.168.1.100:4747/video"
#   - USB cam index: 1
EXIT_CAMERA_SOURCE = None

# ─── Admin Credentials ────────────────────────────────────────────────────────

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

# ─── Tracking Parameters ──────────────────────────────────────────────────────

# Cooldown in seconds between events for the same person (prevents duplicates)
COOLDOWN_SECONDS = 8

# Face recognition confidence threshold (0.0 to 1.0)
# Higher = stricter (fewer false positives, may miss some matches)
RECOGNITION_THRESHOLD = 0.55

# Number of images to capture during live registration
REGISTRATION_FRAME_COUNT = 8

# ─── File Paths ───────────────────────────────────────────────────────────────

DATASET_PATH = "dataset"
LOG_DIR = "logs"

# ─── Server ───────────────────────────────────────────────────────────────────

HOST = "0.0.0.0"
PORT = 5000
DEBUG = False
