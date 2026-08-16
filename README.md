
## Project Structure

```
smart_entry_system/
├── app.py                      # Main Flask application
├── config.py                   # All configuration settings
├── requirements.txt
├── create_demo_data.py         # Script to generate demo data
├── modules/
│   ├── face_recognition_module.py   # LBPH face recognition
│   ├── state_manager.py             # IN/OUT state + logging
│   ├── camera_manager.py            # Camera streams + overlay
│   └── tracking_engine.py           # Core orchestration engine
├── templates/
│   ├── base.html               # Shared layout + nav
│   ├── login.html
│   ├── dashboard.html          # Overview with live stats
│   ├── live.html               # Dual camera live feed
│   ├── entry_view.html         # Entry camera + logs
│   ├── exit_view.html          # Exit camera + logs
│   ├── database.html           # Registered users
│   ├── logs.html               # Entry & exit event logs
│   └── register.html           # Register new users
├── static/                     # CSS/JS/images (served by Flask)
├── dataset/                    # Auto-created, stores face images
│   └── <person_name>/
│       ├── img_1.jpg
│       └── ...
└── logs/                       # Auto-created
    ├── entry_log.csv
    └── exit_log.csv
```

---

## Prerequisites

- Python 3.8+
- A laptop with a webcam
- (Optional) Mobile IP camera for the exit camera

---

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

If you get errors with `opencv-contrib-python`, install it explicitly:

```bash
pip install opencv-contrib-python
```

> **Note**: The system requires `opencv-contrib-python` (not just `opencv-python`) for the LBPH face recognizer.

### 2. Configure Cameras (optional)

Edit `config.py`:

```python
ENTRY_CAMERA_SOURCE = 0            # Laptop webcam
EXIT_CAMERA_SOURCE = None          # Disabled, or set IP URL:
# EXIT_CAMERA_SOURCE = "http://192.168.1.100:8080/video"
```

**Using DroidCam (Android) as exit camera:**
1. Install DroidCam on your phone
2. Connect phone and PC to same WiFi
3. Note the IP address shown in DroidCam app
4. Set: `EXIT_CAMERA_SOURCE = "http://<phone-ip>:4747/video"`

**Using IP Webcam (Android):**
1. Install "IP Webcam" app
2. Start server in app
3. Set: `EXIT_CAMERA_SOURCE = "http://<phone-ip>:8080/video"`

---

## Running the System

### Option A: Quick Start with Demo Data

```bash
# Generate sample users and logs first
python create_demo_data.py

# Then start the server
python app.py
```

### Option B: Fresh Start

```bash
python app.py
```

Open your browser: **http://localhost:5000**

Login credentials:
- **Username:** `admin`
- **Password:** `admin123`

---

## Registering Users

### Method 1: Live Camera Capture (Recommended)
1. Go to **Register User** in the sidebar
2. Position the person in front of the Entry Camera
3. Enter their name
4. Click **CAPTURE & REGISTER**
5. 8 frames are captured automatically over 2.4 seconds (slight pose variation)

### Method 2: Upload Images
1. Go to **Register User** → Method 2
2. Enter the person's name
3. Select 5–10 face photos (front, left, right angles)
4. Click **UPLOAD & REGISTER**

---

## How It Works

### Face Recognition
- Uses **OpenCV's LBPH (Local Binary Pattern Histogram)** recognizer
- No deep learning required — runs on standard hardware
- Confidence threshold: lower LBPH score = better match (threshold ~80)

### State Logic
```
Person detected at ENTRY CAM:
  → If state is OUT → Set IN, log entry
  → If state is IN  → Ignore (already inside)

Person detected at EXIT CAM:
  → If state is IN  → Set OUT, log exit
  → If state is OUT → Ignore (already outside)

Cooldown: 8 seconds between events per person (prevents rapid duplicates)
```

### Logging
- `logs/entry_log.csv` — All entry events
- `logs/exit_log.csv` — All exit events
- Columns: `Name, Status, Timestamp, Camera`

---

## Dashboard Sections

| Page | Description |
|------|-------------|
| **Overview** | Stats, mini camera feeds, recent events |
| **Live Feed** | Full dual-camera view with real-time detection overlay |
| **Entry Camera** | Entry cam + recent entry log |
| **Exit Camera** | Exit cam + recent exit log |
| **User Database** | All registered users with thumbnails |
| **Event Logs** | Full searchable entry/exit logs |
| **Register User** | Camera capture or image upload registration |

---

## Camera Overlay Features

The processed camera feed shows:
- **Bracket-style bounding boxes** (green = IN, orange = OUT, red = unknown)
- **Name + confidence + state** labels
- **"ENTRY LOGGED" / "EXIT LOGGED"** flash on new events
- **Timestamp** and **REC indicator**
- **Scanline effect** for CCTV aesthetics

---

## Troubleshooting

**Camera not opening:**
```bash
# Test camera access
python -c "import cv2; cap=cv2.VideoCapture(0); print(cap.isOpened())"
```

**LBPH recognizer not found:**
```bash
pip install opencv-contrib-python
```

**Poor recognition accuracy:**
- Register more images (10–15 recommended)
- Ensure good lighting during registration
- Cover multiple angles (front, left tilt, right tilt)

**IP camera not connecting:**
- Ensure phone and laptop are on the same WiFi network
- Test URL in browser first: `http://<phone-ip>:8080/video`
- Check firewall settings

---

## Optional Enhancements (Bonus Features)

### WhatsApp Alerts
```bash
pip install pywhatkit
```
Add to `tracking_engine.py`:
```python
import pywhatkit
pywhatkit.sendwhatmsg_instantly("+91XXXXXXXXXX", f"{name} just {status}", wait_time=10)
```

### Upgrade to Deep Learning
Replace `FaceRecognizer` with a FaceNet or InsightFace model for significantly better accuracy in challenging conditions.

### AWS Cloud Integration
- Store logs in DynamoDB
- Upload face dataset to S3
- Use AWS Rekognition for cloud-side recognition

---

## Security Notes

- Change the default admin password in `config.py` before deployment
- The Flask secret key in `app.py` should be changed to a strong random value
- For production, use HTTPS and proper session management
- Camera streams are protected by session authentication

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python 3 + Flask |
| Face Detection | OpenCV Haar Cascade |
| Face Recognition | OpenCV LBPH Recognizer |
| State Management | Thread-safe Python dict |
| Logging | CSV files |
| UI | Jinja2 templates + vanilla JS |
| Camera Streaming | MJPEG via Flask Response |
